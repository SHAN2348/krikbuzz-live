import uuid

import pytest

from app.scoring import Delivery, bucket_for, prediction_points
from app.services.match_service import cycle_innings, ensure_match, record_ball

ONE, DOT = Delivery(runs_bat=1), Delivery()
WIDE = Delivery(extra_type="wide", extra_runs=1)


def test_buckets_and_points():
    assert [bucket_for(r) for r in (0, 5, 6, 10, 11, 36)] == ["0-5", "0-5", "6-10", "6-10", "11+", "11+"]
    assert [prediction_points(b, 7) for b in ("0-5", "6-10", "11+")] == [3, 10, 3]
    assert [prediction_points(b, 2) for b in ("0-5", "6-10", "11+")] == [10, 3, 0]
    assert [prediction_points(b, 14) for b in ("0-5", "6-10", "11+")] == [0, 3, 10]


@pytest.fixture
def match(session):
    return ensure_match(session, f"test-{uuid.uuid4().hex[:8]}", ("A", "B"))


def bowl(session, match, *deliveries):
    for delivery in deliveries:
        record_ball(session, match.id, delivery, "s", "n", "b")


def fan(client, name):
    data = client.post("/api/auth/signup", json={
        "email": f"{uuid.uuid4().hex[:8]}@example.com", "password": "password-123",
        "name": name}).json()
    return {"Authorization": f"Bearer {data['token']}"}


def predict(client, match, headers, over=1, bucket="6-10", innings=1):
    return client.post(f"/api/matches/{match.id}/predictions", headers=headers,
                       json={"innings": innings, "over": over, "bucket": bucket})


def board(client, match):
    rows = client.get(f"/api/matches/{match.id}/leaderboard").json()["leaderboard"]
    return [(r["name"], r["points"]) for r in rows]


def test_one_prediction_per_over(client, match):
    headers = fan(client, "A")
    assert predict(client, match, headers).status_code == 200
    assert predict(client, match, headers, bucket="0-5").status_code == 409
    assert predict(client, match, headers, over=2).status_code == 200


def test_locked_once_the_over_starts(client, session, match):
    headers = fan(client, "A")
    bowl(session, match, WIDE)  # even a wide starts the over
    assert predict(client, match, headers, over=1).status_code == 409
    assert predict(client, match, headers, over=2).status_code == 200
    bowl(session, match, *[DOT] * 6, ONE)  # over 2 has now started
    assert predict(client, match, fan(client, "B"), over=2).status_code == 409


def test_scored_once_after_the_over(client, session, match):
    for name, bucket in (("exact", "6-10"), ("near", "0-5"), ("far", "11+")):
        assert predict(client, match, fan(client, name), bucket=bucket).status_code == 200
    bowl(session, match, WIDE, ONE, ONE, ONE, ONE, ONE)
    assert board(client, match) == []  # only five legal balls
    bowl(session, match, ONE)  # 7 runs
    assert board(client, match) == [("exact", 10), ("near", 3), ("far", 3)]
    bowl(session, match, *[Delivery(runs_bat=6)] * 6)
    assert board(client, match) == [("exact", 10), ("near", 3), ("far", 3)]


def test_over_cut_short_is_scored_but_unbowled_overs_are_not(client, session, match):
    headers = fan(client, "A")
    for over in (2, 3, 4):
        predict(client, match, headers, over=over, bucket="0-5")
    out = Delivery(is_wicket=True, dismissal="bowled")
    bowl(session, match, *[DOT] * 6, *[out] * 10)  # all out: over 3 ends after 4 balls
    assert cycle_innings(session, match)[0].completed
    mine = client.get(f"/api/matches/{match.id}/predictions/me", headers=headers).json()
    assert [p["points"] for p in mine["predictions"]] == [10, 10, None]
    assert predict(client, match, headers, over=10).status_code == 409
    assert predict(client, match, headers, over=10, innings=2).status_code == 200


def test_bad_requests(client, match):
    headers = fan(client, "A")
    assert predict(client, match, {}).status_code == 401
    assert predict(client, match, headers, bucket="7").status_code == 422
    assert predict(client, match, headers, over=21).status_code == 422
    assert client.get("/api/matches/nope/leaderboard").status_code == 404
