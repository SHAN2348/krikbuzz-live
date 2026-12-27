"""The always-live demo match.

No match state is kept in memory: who bats and bowls is worked out from the
last stored ball, so a restart continues exactly where it stopped.
"""
import asyncio
import logging
import random
from collections.abc import Callable

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_engine
from app.models import Ball, Innings, Match
from app.scoring import Delivery
from app.services import match_service

log = logging.getLogger("uvicorn.error")

SQUADS = (
    ["A. Rane", "K. Iyer", "S. Mehta", "D. Kulkarni", "R. Nair", "V. Shetty",
     "P. Joshi", "M. Fernandes", "T. Sawant", "H. Gill", "N. Pillai"],
    ["R. Subramanian", "J. Arul", "V. Karthik", "S. Raghavan", "M. Selvam", "A. Balaji",
     "K. Prasad", "D. Murugan", "L. Anand", "G. Suresh", "B. Vignesh"],
)

# outcome: weight (out of 100)
OUTCOMES = {
    "0": 32, "1": 32, "2": 8, "3": 1, "4": 11, "6": 5,
    "wicket": 5, "wide": 4, "noball": 1, "legbye": 1,
}
DISMISSALS = ["bowled", "caught", "lbw", "run out", "stumped"]


def random_delivery(rng: random.Random, striker: str) -> Delivery:
    outcome = rng.choices(list(OUTCOMES), weights=list(OUTCOMES.values()))[0]
    if outcome == "wicket":
        return Delivery(is_wicket=True, dismissal=rng.choice(DISMISSALS), player_out=striker)
    if outcome in ("wide", "legbye"):
        return Delivery(extra_type=outcome, extra_runs=1)
    if outcome == "noball":
        return Delivery(runs_bat=rng.choice([0, 1, 4]), extra_type="noball", extra_runs=1)
    return Delivery(runs_bat=int(outcome))


def next_batters(order: list[str], last: Ball | None) -> tuple[str, str]:
    """Striker and non-striker for the next delivery."""
    if last is None:
        return order[0], order[1]
    striker, other = last.batter, last.non_striker
    # Runs actually run: the wide/no-ball penalty run does not change ends.
    ran = last.runs_bat
    if last.extra_type in ("bye", "legbye"):
        ran = last.extra_runs
    elif last.extra_type == "wide":
        ran = last.extra_runs - 1
    if ran % 2:
        striker, other = other, striker
    if last.is_wicket and last.score_wickets < 10:
        incoming = order[last.score_wickets + 1]
        striker = incoming if striker == last.player_out else striker
        other = incoming if other == last.player_out else other
    over_ended = (last.extra_type not in ("wide", "noball")
                  and last.score_legal_balls % 6 == 0)
    if over_ended:
        striker, other = other, striker
    return striker, other


def bowler_for(bowling_order: list[str], legal_balls: int) -> str:
    """Five bowlers, the last five names in the squad, rotating each over."""
    return bowling_order[-5:][(legal_balls // 6) % 5]


def _start_next_cycle(db: Session, match: Match, keep: int) -> None:
    match.cycle += 1
    match_service.start_cycle(db, match)
    # Trim old balls only. Innings, predictions and points are kept.
    old = select(Innings.id).where(Innings.match_id == match.id,
                                   Innings.cycle <= match.cycle - keep)
    db.execute(delete(Ball).where(Ball.innings_id.in_(old)))


def step(db: Session, match_id: str = match_service.DEMO_ID,
         rng: random.Random | None = None) -> Ball:
    """Bowl and store exactly one delivery."""
    rng = rng or random.SystemRandom()
    match = db.scalar(select(Match).where(Match.id == match_id)
                      .with_for_update().execution_options(populate_existing=True))
    if match is None:
        raise LookupError("match not found")
    innings_list = match_service.cycle_innings(db, match)
    innings = next((i for i in innings_list if not i.completed), None)
    if innings is None:
        _start_next_cycle(db, match, get_settings().sim_keep_cycles)
        innings = match_service.cycle_innings(db, match)[0]
    batting = SQUADS[innings.number - 1]
    bowling = SQUADS[2 - innings.number]
    last = db.scalar(select(Ball).where(Ball.innings_id == innings.id)
                     .order_by(Ball.seq.desc()).limit(1))
    striker, non_striker = next_batters(batting, last)
    delivery = random_delivery(rng, striker)
    return match_service.record_ball(db, match_id, delivery, striker, non_striker,
                                     bowler_for(bowling, innings.legal_balls))


def _demo_step() -> Ball:
    with Session(get_engine(), expire_on_commit=False) as db:
        match_service.ensure_match(db)
        return step(db)


async def run_simulator(stop: asyncio.Event, interval: float,
                        on_ball: Callable[[], None] = lambda: None,
                        should_run: Callable[[], bool] = lambda: True) -> None:
    """One ball every `interval` seconds until asked to stop."""
    loop = asyncio.get_running_loop()
    next_at = loop.time()
    log.info("Simulator started: one ball every %ss", interval)
    while not stop.is_set():
        try:
            if should_run():  # with several instances, only the leader bowls
                await asyncio.to_thread(_demo_step)  # keeps the event loop free
                on_ball()  # tell the WebSocket hub there is something to send
        except Exception as exc:  # a database blip must not end the match
            log.error("Simulator step failed: %s", type(exc).__name__)
        next_at = max(next_at + interval, loop.time())
        try:
            await asyncio.wait_for(stop.wait(), timeout=next_at - loop.time())
        except TimeoutError:
            pass
    log.info("Simulator stopped")
