"""A summary with three highlights when an innings ends.

The facts are computed from the stored balls. The AI may choose and reword them;
a rewording is kept only if every number and name in it is in the original fact.
"""
import json
import re
from collections import defaultdict

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.ai import ask_ai
from app.models import Ball, Innings, Match
from app.services.ask_service import batting, bowling, plural

SYSTEM = (
    "You are a cricket reporter. You get facts about one innings. Pick the three most "
    "interesting and reword each as one lively sentence. Return only JSON: "
    '{"highlights": [{"fact": <index>, "text": "..."}]}. Keep every name and number '
    "exactly as written in that fact and add none."
)


def candidate_facts(innings: Innings, balls: list[Ball]) -> list[str]:
    facts = [f"{innings.batting_team} scored {innings.runs} for {innings.wickets}."]
    bat = batting(balls)
    name, row = max(bat.items(), key=lambda item: item[1]["runs"])
    facts.append(f"{name} top scored with {row['runs']} from {row['balls']} balls.")
    bowl = bowling(balls)
    name, row = max(bowl.items(), key=lambda item: (item[1]["wickets"], -item[1]["runs"]))
    if row["wickets"]:
        facts.append(f"{name} took {plural(row['wickets'], 'wicket')} for {row['runs']} runs.")
    overs = defaultdict(int)
    for b in balls:
        overs[b.over_number] += b.runs_bat + b.extra_runs
    over, runs = max(overs.items(), key=lambda item: item[1])
    facts.append(f"Over {over} was the biggest, with {plural(runs, 'run')}.")
    facts.append(f"The innings had {plural(sum(b.runs_bat == 4 for b in balls), 'four')} "
                 f"and {plural(sum(b.runs_bat == 6 for b in balls), 'six')}.")
    return facts


def is_grounded(text: str, fact: str) -> bool:
    """No number or capitalised name that the fact itself does not contain."""
    if not text or len(text) > 220:
        return False
    if not set(re.findall(r"\d+", text)) <= set(re.findall(r"\d+", fact)):
        return False
    if re.search(r"\b(hundred|fifty|century|double|triple|dozen|hat-?trick|record|won|win)\b",
                 text, re.I):
        return False
    mid_sentence = re.findall(r"(?<=[a-z0-9,;:] )[A-Z][a-z]+", text)
    return all(word in fact for word in mid_sentence)


def ai_highlights(facts: list[str], models: list[str]) -> list[str]:
    for model in models:
        reply = ask_ai(SYSTEM, json.dumps(facts), model=model, max_tokens=900, timeout=20)
        if reply is None:
            continue
        try:
            data = json.loads(reply[reply.index("{"):reply.rindex("}") + 1])
            chosen = {int(h["fact"]): str(h["text"]).strip() for h in data["highlights"]}
        except (ValueError, KeyError, TypeError):
            return []
        return [text for index, text in chosen.items()
                if 0 <= index < len(facts) and is_grounded(text, facts[index])][:3]
    return []


def build_summary(innings: Innings, balls: list[Ball], models: list[str]) -> dict:
    facts = candidate_facts(innings, balls)
    written = ai_highlights(facts, models) if models else []
    if len(written) == 3:
        return {"highlights": written, "source": "ai"}
    return {"highlights": facts[:3], "source": "template"}


def summarise(db: Session, match_id: str, models: list[str]) -> None:
    """Write any missing summary for the current or previous loop. Commits."""
    match = db.get(Match, match_id)
    if match is None:
        return
    pending = list(db.scalars(select(Innings).where(
        Innings.match_id == match_id, Innings.completed.is_(True), Innings.summary.is_(None),
        Innings.cycle >= match.cycle - 1)))
    for innings in pending:
        balls = list(db.scalars(select(Ball).where(Ball.innings_id == innings.id)
                                .order_by(Ball.seq)))
        if not balls:
            continue
        db.commit()  # do not hold a transaction open while the AI writes
        summary = build_summary(innings, balls, models)
        db.execute(update(Innings).where(Innings.id == innings.id, Innings.summary.is_(None))
                   .values(summary=summary).execution_options(synchronize_session=False))
        db.commit()


def latest_summaries(db: Session, match_id: str, limit: int = 4) -> list[dict]:
    rows = db.scalars(select(Innings)
                      .where(Innings.match_id == match_id, Innings.summary.is_not(None))
                      .order_by(Innings.cycle.desc(), Innings.number.desc()).limit(limit))
    return [{"cycle": i.cycle, "innings": i.number, "battingTeam": i.batting_team,
             "runs": i.runs, "wickets": i.wickets, **i.summary} for i in rows]
