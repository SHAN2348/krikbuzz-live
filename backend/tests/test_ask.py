import uuid

import pytest

from app.ratelimit import RateLimiter
from app.routes import ask
from app.scoring import Delivery
from app.services import ask_service
from app.services.match_service import ensure_match, record_ball


@pytest.fixture
def match(session):
    match = ensure_match(session, f"test-{uuid.uuid4().hex[:8]}", ("Mumbai Mavericks",
                                                                   "Chennai Chargers"))
    for delivery, batter in [
        (Delivery(runs_bat=4), "A. Rane"), (Delivery(runs_bat=6), "A. Rane"),
        (Delivery(extra_type="wide", extra_runs=1), "A. Rane"),
        (Delivery(runs_bat=1), "K. Iyer"),
        (Delivery(is_wicket=True, dismissal="bowled", player_out="A. Rane"), "A. Rane"),
    ]:
        record_ball(session, match.id, delivery, batter, "K. Iyer", "J. Arul")
    return match


@pytest.fixture(autouse=True)
def fresh_limiter(monkeypatch):
    monkeypatch.setattr(ask, "limiter", RateLimiter(100, 10))


def answer(client, match, question):
    response = client.post(f"/api/matches/{match.id}/ask", json={"question": question})
    assert response.status_code == 200
    return response.json()["answer"]


@pytest.mark.parametrize("question, expected", [
    ("Who is the top scorer?", "Top scorer in this match: A. Rane (3 balls) with 10 runs."),
    ("What is the score?", "Mumbai Mavericks 12/1 in 0.4 overs (run rate 18.0)."),
    ("Who has taken the most wickets?",
     "Most wickets in this match: J. Arul (12 runs conceded) with 1 wicket."),
    ("How many runs did Rane score?",
     "A. Rane in this match: 10 runs from 3 balls (1 four, 1 six, out, strike rate 333.3)."),
    ("How many extras?", "Extras in this match: 1 (wide 1)."),
    ("How many sixes?", "1 six in this match. Most: A. Rane with 1."),
])
def test_answers_come_from_stored_balls(client, match, question, expected):
    assert answer(client, match, question) == expected


@pytest.mark.parametrize("question", [
    "Who will win?", "Who is the worst bowler?", "What is Rane's career average?",
    "How many runs did Kohli score?", "What did you eat for lunch?",
])
def test_refuses_what_the_data_cannot_answer(client, match, question):
    assert answer(client, match, question) == ask_service.REFUSAL


def test_ai_only_chooses_the_fact_never_writes_it(client, match, monkeypatch):
    monkeypatch.setattr(ask_service, "ask_ai", lambda *a, **k: "top_scorer")
    text = answer(client, match, "Which player is smashing it around today?")
    assert text.startswith("Top scorer in this match: A. Rane")
    monkeypatch.setattr(ask_service, "ask_ai", lambda *a, **k: "A. Rane has 500 runs")
    assert answer(client, match, "Which player is smashing it?") == ask_service.REFUSAL


def test_question_limits(client, match, monkeypatch):
    url = f"/api/matches/{match.id}/ask"
    assert client.post(url, json={"question": "   "}).status_code == 422
    assert client.post("/api/matches/nope/ask", json={"question": "score"}).status_code == 404
    monkeypatch.setattr(ask, "limiter", RateLimiter(1, 60))
    assert client.post(url, json={"question": "score"}).status_code == 200
    assert client.post(url, json={"question": "score"}).status_code == 429


def test_ai_cannot_answer_about_a_stranger(client, match, monkeypatch):
    monkeypatch.setattr(ask_service, "ask_ai", lambda *a, **k: "score")
    assert answer(client, match, "Tell me how Kohli is doing") == ask_service.REFUSAL


@pytest.mark.parametrize("question", ["Top scorer in the last match?", "Who is going to win?"])
def test_refuses_other_matches_and_predictions(client, match, question):
    assert answer(client, match, question) == ask_service.REFUSAL


def test_runs_needed_to_win_is_answered(client, match):
    assert answer(client, match, "How many runs to win?").startswith("There is no target yet")
