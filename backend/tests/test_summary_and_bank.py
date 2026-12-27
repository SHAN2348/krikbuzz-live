import json
import uuid

import pytest

from app import commentary
from app.services import ask_service, summary_service
from app.services.match_service import balls_since, ensure_match
from app.simulator import step


@pytest.fixture
def match(session):
    return ensure_match(session, f"test-{uuid.uuid4().hex[:8]}", ("Alphas", "Betas"))


def play_first_innings(client, session, match):
    while not balls_since(session, match.id, 0) or \
            client.get(f"/api/matches/{match.id}").json()["innings"][0]["completed"] is False:
        step(session, match.id)


def test_bank_line_is_used_when_live_ai_is_off(session, match, tmp_path, monkeypatch):
    file = tmp_path / "phrases.json"
    lines = ["{batter} and the bowler share a quiet moment here.",
             "{batter} moves to 99 runs in style."]  # second one is never usable
    keys = ["run0", "run1", "run2", "run3", "run4", "run6"]
    file.write_text(json.dumps({key: lines for key in keys}))
    monkeypatch.setattr(commentary, "PHRASES_FILE", file)
    for _ in range(commentary.BATCH + 10):
        step(session, match.id)
    events = commentary.narrate(session, match.id, use_ai=False)
    assert "bank" in {e["source"] for e in events}
    assert not any("99" in e["text"] for e in events)


def test_second_model_is_tried_when_the_first_fails(monkeypatch):
    asked = []
    monkeypatch.setattr(commentary, "ask_ai",
                        lambda *a, model, **k: asked.append(model))
    assert commentary.ai_lines([]) == {} and len(asked) == 2


def test_summary_has_three_highlights_without_ai(client, session, match):
    play_first_innings(client, session, match)
    summary_service.summarise(session, match.id, [])
    [summary] = client.get(f"/api/matches/{match.id}/summaries").json()["summaries"]
    assert summary["source"] == "template" and len(summary["highlights"]) == 3


def test_summary_rejects_changed_numbers():
    fact = "A. Rane top scored with 41 from 30 balls."
    assert summary_service.is_grounded("A superb 41 from 30 balls by A. Rane.", fact)
    assert not summary_service.is_grounded("A. Rane smashed 50 from 30 balls.", fact)
    assert not summary_service.is_grounded("Brilliant 41 from 30, says Kohli.", fact)


@pytest.mark.parametrize("question", [
    "Who is batting now?", "Who is bowling?", "Which over is it?"])
def test_ask_answers_about_now(client, session, match, question):
    for _ in range(9):
        step(session, match.id)
    data = client.post(f"/api/matches/{match.id}/ask", json={"question": question}).json()
    assert data["answerable"] and data["understoodBy"] == "rules"


def test_ask_gives_strike_rate_and_economy(client, session, match):
    for _ in range(9):
        step(session, match.id)
    first = balls_since(session, match.id, 0)[0]
    for name, word, expected in ((first["batter"], "strike rate", "strike rate"),
                                 (first["bowler"], "economy", "economy")):
        answer = ask_service.answer_question(session, match, f"What is {name}'s {word}?")
        assert expected in answer["answer"]


def test_unwatched_summary_is_upgraded_once_someone_watches(client, session, match, monkeypatch):
    play_first_innings(client, session, match)
    summary_service.summarise(session, match.id, [])
    calls = []

    def reply(system, user, **kwargs):
        calls.append(1)
        facts = json.loads(user)
        return json.dumps({"highlights": [{"fact": i, "text": f} for i, f in enumerate(facts)]})

    monkeypatch.setattr(summary_service, "ask_ai", reply)
    summary_service.summarise(session, match.id, ["model"])
    summary_service.summarise(session, match.id, ["model"])
    [summary] = client.get(f"/api/matches/{match.id}/summaries").json()["summaries"]
    assert summary["source"] == "ai" and len(summary["highlights"]) == 3 and len(calls) == 1
    assert "aiTried" not in summary
