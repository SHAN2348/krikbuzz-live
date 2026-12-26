import asyncio
import random
import uuid

from sqlalchemy import select

from app import simulator
from app.models import Ball, User
from app.services.match_service import cycle_innings, ensure_match

ORDER = simulator.SQUADS[0]


def last_ball(**values):
    base = dict(batter="s", non_striker="n", runs_bat=0, extra_runs=0, extra_type=None,
                is_wicket=False, player_out=None, score_wickets=0, score_legal_balls=1)
    return Ball(**{**base, **values})


def test_strike_rotation():
    assert simulator.next_batters(ORDER, None) == (ORDER[0], ORDER[1])
    assert simulator.next_batters(ORDER, last_ball(runs_bat=1)) == ("n", "s")
    assert simulator.next_batters(ORDER, last_ball(score_legal_balls=6)) == ("n", "s")
    assert simulator.next_batters(ORDER, last_ball(runs_bat=1, score_legal_balls=6)) == ("s", "n")
    wide = last_ball(extra_type="wide", extra_runs=1, score_legal_balls=6)
    assert simulator.next_batters(ORDER, wide) == ("s", "n")


def test_new_batter_after_wicket():
    out = last_ball(is_wicket=True, player_out="s", score_wickets=1)
    assert simulator.next_batters(ORDER, out) == (ORDER[2], "n")


def test_same_seed_same_deliveries():
    first, second = random.Random(7), random.Random(7)
    assert ([simulator.random_delivery(first, "x") for _ in range(50)]
            == [simulator.random_delivery(second, "x") for _ in range(50)])


def make_match(session):
    return ensure_match(session, f"test-{uuid.uuid4().hex[:8]}", ("A", "B"))


def test_loop_restarts_with_increasing_seq(session, monkeypatch):
    monkeypatch.setenv("SIM_KEEP_CYCLES", "1")
    simulator.get_settings.cache_clear()
    match = make_match(session)
    rng = random.Random(1)
    first_seq = simulator.step(session, match.id, rng).seq  # this ball gets trimmed
    for innings in cycle_innings(session, match):
        innings.completed = True
    session.commit()
    second = simulator.step(session, match.id, rng)
    assert (match.cycle, first_seq, second.seq) == (2, 1, 2)
    seqs = list(session.scalars(select(Ball.seq).where(Ball.match_id == match.id)))
    assert seqs == [2]  # the old loop's balls were trimmed


def test_simulate_is_admin_only(client, session):
    match = make_match(session)
    url = f"/api/matches/{match.id}/simulate"
    data = client.post("/api/auth/signup", json={
        "email": f"{uuid.uuid4().hex[:8]}@example.com", "password": "password-123", "name": "F"}).json()
    headers = {"Authorization": f"Bearer {data['token']}"}
    assert client.post(url).status_code == 401
    assert client.post(url, headers=headers).status_code == 403
    session.get(User, data["user"]["id"]).role = "admin"
    session.commit()
    response = client.post(url, headers=headers, json={"balls": 3})
    assert [b["seq"] for b in response.json()["balls"]] == [1, 2, 3]


def test_runner_survives_errors_and_stops(monkeypatch):
    calls = []

    def flaky():
        calls.append(1)
        if len(calls) == 1:
            raise ConnectionError

    async def scenario():
        stop = asyncio.Event()
        task = asyncio.create_task(simulator.run_simulator(stop, 0.02))
        await asyncio.sleep(0.2)
        stop.set()
        await asyncio.wait_for(task, 1)

    monkeypatch.setattr(simulator, "_demo_step", flaky)
    asyncio.run(scenario())
    assert len(calls) >= 3
