import uuid

import pytest

from app.scoring import Delivery, overs_text
from app.services.match_service import cycle_innings, ensure_match, record_ball


@pytest.fixture
def match(session):
    return ensure_match(session, f"test-{uuid.uuid4().hex[:8]}", ("A", "B"))


def play(session, match, *deliveries):
    return [record_ball(session, match.id, d, "Striker", "Other", "Bowler") for d in deliveries]


def test_scoreboard_matches_ball_history(client, session, match):
    play(session, match,
         Delivery(runs_bat=4), Delivery(extra_type="wide", extra_runs=1),
         Delivery(runs_bat=1, extra_type="noball", extra_runs=1),
         Delivery(is_wicket=True, dismissal="bowled", player_out="Striker"),
         Delivery(extra_type="legbye", extra_runs=2))
    balls = client.get(f"/api/matches/{match.id}/balls").json()["balls"]
    assert [b["seq"] for b in balls] == [1, 2, 3, 4, 5]
    assert all(b["type"] == "ball" for b in balls)
    innings = client.get(f"/api/matches/{match.id}").json()["innings"][0]
    assert (innings["runs"], innings["wickets"], innings["overs"]) == (9, 1, "0.3")
    assert innings["runs"] == sum(b["runs"] for b in balls)
    assert balls[-1]["score"]["runs"] == innings["runs"]


def test_since_returns_only_newer_balls(client, session, match):
    play(session, match, *[Delivery(runs_bat=1)] * 8)
    balls = client.get(f"/api/matches/{match.id}/balls?since=6").json()["balls"]
    assert [(b["seq"], b["over"], b["ball"]) for b in balls] == [(7, 2, 1), (8, 2, 2)]


def test_innings_change_and_chase(session, match):
    out = Delivery(is_wicket=True, dismissal="bowled")
    play(session, match, Delivery(runs_bat=6), *[out] * 10)
    first, second = cycle_innings(session, match)
    assert first.completed and overs_text(first.legal_balls) == "1.5"
    play(session, match, Delivery(runs_bat=4), Delivery(runs_bat=4))
    assert second.runs == 8 and second.completed  # target was 7
    with pytest.raises(ValueError):
        play(session, match, Delivery())


def test_unknown_match_and_bad_since(client, match):
    assert client.get("/api/matches/nope/balls").status_code == 404
    assert client.get(f"/api/matches/{match.id}/balls?since=-1").status_code == 422
    assert match.id in [m["id"] for m in client.get("/api/matches").json()["matches"]]
