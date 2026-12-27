"""One line of commentary for every ball, written after the ball is already live.

Free-tier quotas are small (about 100 requests a day per model), so one request
narrates a whole batch of balls, and only while someone is watching. The model
never sees names or scores: it writes {batter} and {bowler}, we fill them in,
and any line that states something the ball data does not say is replaced by a
plain template line marked "template".
"""
import asyncio
import json
import logging
import re
import time
from pathlib import Path

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.ai import ask_ai
from app.cluster import cluster
from app.config import get_settings
from app.database import get_engine
from app.models import Ball
from app.services.summary_service import summarise

log = logging.getLogger("uvicorn.error")

PHRASES_FILE = Path(__file__).with_name("phrases.json")
BATCH = 15          # newest balls sent to the AI in one request
WATCH_SECONDS = 60  # a REST reader counts as watching for this long

SYSTEM = (
    "You are a lively cricket commentator. The input is a JSON list of deliveries. "
    "Write one excited sentence of 8 to 18 words for each, naming {batter} or {dismissed}, "
    "and vary the wording (never just the runs, for example "
    "'{batter} works it away and they hurry through for one.'). Return only a JSON object "
    'that maps each "id" (as a string) to its sentence. Name players only with the '
    "placeholders {batter}, {bowler} and {dismissed}, with no 'the' before them. "
    "The data does not say who fielded: for caught, run out or stumped, mention "
    "the bowler only as 'off {bowler}'. Write no digits, names, scores, "
    "totals or milestones. State only what the delivery data says: never mention "
    "shot type, leg or off side, field position, fielders, the pitch, pace, spin, "
    "length, crowd or weather."
)

_viewed: dict[str, float] = {}  # match id -> last time its balls were requested

# Things a line may not claim unless the ball data says so.
_ALWAYS_BANNED = (
    r"cover|covers|mid-?wicket|mid-?off|mid-?on|square|point|long-?on|long-?off|fine leg|"
    r"third man|slips?|gully|yorker|bouncer|full toss|spin|seam|swing|googly|drive[sn]?|"
    r"pull(?:s|ed)?|sweep(?:s)?|hook(?:s)?|crowd|weather|fifty|century|hundred|hat-?trick|"
    r"field(?:s|er|ers|ed)?|wicket-?keeper|keeper|(?:leg|off|on)[- ]side|flick\w*|fine|"
    r"edge[ds]?|pitch|crease|fence|rope|stands|deep|infield|outfield|midfield|"
    r"down the ground|total|chase|target|score(?:card|board)?|partnership|maiden|milestone|boundaries"
)
_DISMISSAL_WORDS = {
    "bowled": r"bowled|stumps?", "caught": r"caught|catch", "lbw": r"lbw|leg before",
    "run out": r"run[- ]out", "stumped": r"stumped",
}


def mark_viewed(match_id: str) -> None:
    _viewed[match_id] = time.monotonic()


def recently_viewed(match_id: str) -> bool:
    return time.monotonic() - _viewed.get(match_id, -WATCH_SECONDS) < WATCH_SECONDS


def has_audience(match_id: str, rooms) -> bool:
    """Is anyone using the match? When nobody is, the demo pauses so the database can sleep."""
    idle = get_settings().sim_idle_seconds
    if not idle or match_id in rooms or cluster.remote_watched:
        return True
    return time.monotonic() - _viewed.get(match_id, -idle) < idle


def facts(ball: Ball) -> dict:
    data = {"id": str(ball.seq), "runsOffBat": ball.runs_bat, "extra": ball.extra_type,
            "extraRuns": ball.extra_runs, "wicket": ball.is_wicket}
    if ball.is_wicket:
        data["dismissal"] = ball.dismissal
    return data


def is_faithful(line: str, ball: Ball) -> bool:
    """Reject anything the ball data does not support."""
    if not line or len(line) > 200 or "\n" in line:
        return False
    # "four runs" alone is not commentary: a line must be a sentence about a player
    players = ["{batter}", "{dismissed}"]
    if ball.extra_type in ("wide", "noball"):
        players.append("{bowler}")  # these are the bowler's doing
    if not any(p in line for p in players) or len(line.split()) < 4:
        return False
    # on a wicket {dismissed} must read as a person: "{dismissed} is caught", once
    if ball.is_wicket and ("{batter}" in line and "{dismissed}" in line or "{dismissed}" in line
                           and not re.search(r"\{dismissed\}(?:'s| is| has| was| must| departs|"
                                             r" goes| walks| falls)", line)):
        return False
    bare = re.sub(r"\{(?:batter|bowler|dismissed)\}", "", line)
    if re.search(r"[\d{}]", bare) or ("{dismissed}" in line and not ball.is_wicket):
        return False
    # a capital letter in the middle of a sentence is almost always an invented name
    if re.search(r"[a-z,;:] +[A-Z]", bare):
        return False
    # no fielder is recorded, so never credit the bowler with a catch, run out or stumping
    if ball.dismissal in ("caught", "run out", "stumped"):
        if len(re.findall(r"\{bowler\}", line)) != len(re.findall(r"\boff \{bowler\}", line, re.I)):
            return False
    low = bare.lower()
    banned = [_ALWAYS_BANNED]
    if ball.runs_bat != 4:
        banned.append(r"four|boundary")
    if ball.runs_bat != 6:
        banned.append(r"six|maximum")
    if ball.runs_bat != 1 and ball.extra_runs != 1:
        banned.append(r"single|one run")
    if ball.runs_bat != 2:
        banned.append(r"two|double|couple|brace")
    if ball.runs_bat != 3:
        banned.append(r"three|triple")
    banned.append(r"five|seven|eight|nine|ten")
    if ball.runs_bat or ball.extra_runs:
        banned.append(r"dot|no runs?|scoreless")
    if not ball.is_wicket:
        banned.append(r"wicket|dismiss\w*|departs?|gone|appeal\w*|" + "|".join(
            words for kind, words in _DISMISSAL_WORDS.items() if kind != "bowled"))
    else:
        banned += [words for kind, words in _DISMISSAL_WORDS.items() if kind != ball.dismissal]
    for extra, words in (("wide", r"wide"), ("noball", r"no[- ]?ball"), ("legbye", r"leg[- ]?bye")):
        if ball.extra_type != extra:
            banned.append(words)
    return re.search(r"\b(?:" + "|".join(banned) + r")\b", low) is None


def fill(line: str, ball: Ball) -> str:
    line = re.sub(r"\b[Tt]he (?=\{(?:batter|bowler|dismissed)\})", "", line)  # not "The A. Rane"
    return (line.replace("{batter}", ball.batter).replace("{bowler}", ball.bowler)
            .replace("{dismissed}", ball.player_out or ball.batter))[:300]


def template_line(ball: Ball) -> str:
    """Built only from the stored ball, so it cannot be wrong."""
    start = f"{ball.bowler} to {ball.batter}"
    if ball.is_wicket:
        return f"{start}: OUT! {ball.player_out} is {ball.dismissal}."
    if ball.extra_type == "wide":
        return f"{start}: wide, {ball.extra_runs} extra."
    if ball.extra_type == "noball":
        return f"{start}: no-ball, {ball.runs_bat} off the bat plus {ball.extra_runs} extra."
    if ball.extra_type in ("bye", "legbye"):
        name = "leg bye" if ball.extra_type == "legbye" else "bye"
        return f"{start}: {ball.extra_runs} {name}{'s' if ball.extra_runs != 1 else ''}."
    words = {0: "no run.", 1: "1 run.", 4: "FOUR!", 6: "SIX!"}
    return f"{start}: {words.get(ball.runs_bat, f'{ball.runs_bat} runs.')}"


def models() -> list[str]:
    return [m.strip() for m in get_settings().groq_commentary_model.split(",") if m.strip()]


def outcome_key(ball: Ball) -> str:
    if ball.is_wicket:
        return f"wicket-{ball.dismissal}"
    return ball.extra_type or f"run{ball.runs_bat}"


def load_phrases() -> dict[str, list[str]]:
    """Lines the AI wrote earlier (python -m app.make_phrases). Missing file = none."""
    try:
        return json.loads(PHRASES_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def bank_line(ball: Ball, phrases: dict[str, list[str]]) -> str | None:
    lines = phrases.get(outcome_key(ball), [])
    for offset in range(len(lines)):  # first one that is true for this exact ball
        line = lines[(ball.seq + offset) % len(lines)]
        if is_faithful(line, ball):
            return fill(line, ball)
    return None


def ai_lines(balls: list[Ball]) -> dict[int, str]:
    """seq -> checked line. Empty if the AI is unavailable or answers badly."""
    payload = json.dumps([facts(b) for b in balls])
    for model in models():
        reply = ask_ai(SYSTEM, payload, model=model, max_tokens=1500, timeout=20)
        if reply is not None:
            break
    else:
        return {}
    try:
        # tolerate code fences or chatter around the JSON object
        data = json.loads(reply[reply.index("{"):reply.rindex("}") + 1])
    except ValueError:
        log.warning("AI commentary reply was not valid JSON")
        return {}
    lines = {}
    for ball in balls:
        line = data.get(str(ball.seq)) if isinstance(data, dict) else None
        if isinstance(line, str) and is_faithful(line.strip(), ball):
            lines[ball.seq] = fill(line.strip(), ball)
    return lines


def pending_balls(db: Session, match_id: str) -> list[Ball]:
    query = (select(Ball).where(Ball.match_id == match_id, Ball.commentary_status == "pending")
             .order_by(Ball.seq.desc()).limit(200))
    return list(db.scalars(query))


def save(db: Session, ball: Ball, text: str, source: str) -> dict | None:
    """Store a line once. Returns the event to publish, or None if already done."""
    done = db.execute(update(Ball).where(Ball.id == ball.id, Ball.commentary_status == "pending")
                      .values(commentary=text, commentary_status=source)
                      .execution_options(synchronize_session=False)).rowcount
    if not done:
        return None
    return {"type": "commentary", "matchId": ball.match_id, "ballSeq": ball.seq,
            "text": text, "source": source}


def narrate(db: Session, match_id: str, use_ai: bool) -> list[dict]:
    """Comment on pending balls. Older ones get templates; the newest wait for the AI."""
    pending = pending_balls(db, match_id)
    fresh, backlog = pending[:BATCH], pending[BATCH:]
    lines = {}
    if use_ai and fresh:
        db.commit()  # end the read transaction before the slow call
        lines = ai_lines(fresh)
        work = fresh + backlog
    else:
        work = backlog
    events = []
    phrases = load_phrases()
    for ball in sorted(work, key=lambda b: b.seq):
        if line := lines.get(ball.seq):
            source = "ai"  # written for this ball just now
        elif line := bank_line(ball, phrases):
            source = "bank"  # written by the AI earlier, picked by the ball data
        else:
            line, source = template_line(ball), "template"
        event = save(db, ball, line, source)
        if event:
            events.append(event)
    db.commit()
    return events


def _tick(match_id: str, use_ai: bool, watched: bool) -> list[dict]:
    with Session(get_engine(), expire_on_commit=False) as db:
        events = narrate(db, match_id, use_ai)
        summarise(db, match_id, models() if watched else [])
        return events


async def run_commentary(stop: asyncio.Event, hub, match_id: str) -> None:
    """Runs beside the simulator; the live feed never waits for it."""
    loop = asyncio.get_running_loop()
    interval = get_settings().commentary_interval_seconds
    next_ai = 0.0
    while not stop.is_set():
        try:
            if cluster.is_leader and has_audience(match_id, hub.rooms):
                watched = (match_id in hub.rooms or recently_viewed(match_id)
                           or cluster.remote_watched)
                use_ai = watched and loop.time() >= next_ai
                if use_ai:
                    next_ai = loop.time() + interval
                for event in await asyncio.to_thread(_tick, match_id, use_ai, watched):
                    cluster.broadcast(event["matchId"], event)
        except Exception as exc:  # commentary must never take the server down
            log.error("Commentary failed: %s", type(exc).__name__)
        try:
            await asyncio.wait_for(stop.wait(), timeout=3)
        except TimeoutError:
            pass
