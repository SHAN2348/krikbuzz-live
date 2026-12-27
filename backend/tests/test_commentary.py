import json
import uuid

import pytest

from app import commentary
from app.models import Ball
from app.scoring import Delivery
from app.services.match_service import balls_since, ensure_match, record_ball


def ball(**values):
    base = {"seq": 1, "batter": "A. Rane", "bowler": "J. Arul", "runs_bat": 0,
            "extra_runs": 0, "extra_type": None, "is_wicket": False,
            "dismissal": None, "player_out": None}
    return Ball(**(base | values))


@pytest.mark.parametrize("line", [
    "{batter} finds the boundary off {bowler}!",
    "Four runs for {batter}, lovely stuff.",
])
def test_accepts_lines_that_match_the_ball(line):
    assert commentary.is_faithful(line, ball(runs_bat=4))


@pytest.mark.parametrize("line", [
    "{batter} launches a six!",           # it was a four
    "{batter} moves to 54 runs.",         # invented number
    "{batter} brings up a fifty.",        # invented milestone
    "A lovely shot, says Virat.",         # invented name
    "{batter} drives through the cover.", # not in the ball data
    "{bowler} takes the wicket!",         # no wicket fell
    "{batter} is {unknown}.",
])
def test_rejects_invented_facts(line):
    assert not commentary.is_faithful(line, ball(runs_bat=4))


def test_wicket_line_must_use_the_right_dismissal():
    out = ball(is_wicket=True, dismissal="caught", player_out="A. Rane")
    assert commentary.is_faithful("Caught! {dismissed} has to go.", out)
    assert not commentary.is_faithful("{dismissed} is stumped!", out)


def test_template_uses_only_ball_data():
    assert commentary.template_line(ball(runs_bat=4)) == "J. Arul to A. Rane: FOUR!"
    assert commentary.template_line(ball()) == "J. Arul to A. Rane: no run."


def test_bad_ai_replies_give_no_lines(monkeypatch):
    for reply in (None, "I cannot help", "{broken", json.dumps({"1": "{batter} hits 99!"})):
        monkeypatch.setattr(commentary, "ask_ai", lambda *a, reply=reply, **k: reply)
        assert commentary.ai_lines([ball()]) == {}


def test_model_never_sees_player_names():
    assert "Rane" not in json.dumps(commentary.facts(ball()))


@pytest.fixture
def match(session):
    return ensure_match(session, f"test-{uuid.uuid4().hex[:8]}", ("A", "B"))


def bowl(session, match, count):
    for _ in range(count):
        record_ball(session, match.id, Delivery(), "A. Rane", "K. Iyer", "J. Arul")


def test_unwatched_match_only_templates_the_backlog(session, match, monkeypatch):
    monkeypatch.setattr(commentary, "ask_ai", lambda *a, **k: pytest.fail("AI called"))
    bowl(session, match, commentary.BATCH + 3)
    events = commentary.narrate(session, match.id, use_ai=False)
    assert [e["ballSeq"] for e in events] == [1, 2, 3]
    assert {e["source"] for e in events} == {"template"}


def test_every_ball_gets_a_line_once(session, match, monkeypatch):
    monkeypatch.setattr(commentary, "ask_ai",
                        lambda *a, **k: json.dumps({"2": "{batter} defends that one calmly."}))
    bowl(session, match, 3)
    events = commentary.narrate(session, match.id, use_ai=True)
    assert [(e["ballSeq"], e["source"]) for e in events] == [
        (1, "template"), (2, "ai"), (3, "template")]
    assert commentary.narrate(session, match.id, use_ai=True) == []
    stored = balls_since(session, match.id, 0)
    assert stored[1]["commentary"] == "A. Rane defends that one calmly."
    assert [b["commentarySource"] for b in stored] == ["template", "ai", "template"]


@pytest.mark.parametrize("line", [
    "{dismissed} is caught by the {bowler}.",
    "{bowler} takes a sharp catch to remove {dismissed}.",
    "{dismissed} is caught by the keeper.",
])
def test_never_names_a_fielder(line):
    out = ball(is_wicket=True, dismissal="caught", player_out="A. Rane")
    assert not commentary.is_faithful(line, out)


def test_bowler_may_be_mentioned_as_off():
    out = ball(is_wicket=True, dismissal="caught", player_out="A. Rane")
    assert commentary.is_faithful("{dismissed} is caught off {bowler}.", out)


def test_no_article_before_a_name():
    assert commentary.fill("The {batter} hits a boundary.", ball()) == "A. Rane hits a boundary."


@pytest.mark.parametrize("line", ["four runs", "one run", "{batter} scores."])
def test_rejects_flat_lines(line):
    assert not commentary.is_faithful(line, ball(runs_bat=4))


@pytest.mark.parametrize("line", [
    "Wide sails down the leg side past {batter}.",
    "{batter} flicks it fine for a good result.",
    "{batter} pushes it past the fielders there.",
    "{batter} plays out another dot ball here.",
])
def test_rejects_details_the_data_does_not_have(line):
    assert not commentary.is_faithful(line, ball(runs_bat=4))


def test_placeholder_is_not_read_as_the_word_out():
    out = ball(is_wicket=True, dismissal="bowled", player_out="A. Rane")
    assert commentary.is_faithful("{dismissed} is bowled by {bowler}, what a moment.", out)
    for broken in ("{batter} swings and misses, {dismissed} to {bowler}.",
                   "A lovely ball from {bowler} leads to {dismissed} today."):
        assert not commentary.is_faithful(broken, out)


def test_a_wide_may_name_only_the_bowler():
    wide = ball(extra_type="wide", extra_runs=1)
    assert commentary.is_faithful("{bowler} sends down a wide, one extra added.", wide)
