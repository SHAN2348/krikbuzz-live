from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Ball, Innings, Match
from app.scoring import Delivery, innings_finished, overs_text, run_rate
from app.services.over_scoring import score_over

DEMO_ID = "demo"
DEMO_TEAMS = ("Mumbai Mavericks", "Chennai Chargers")


def start_cycle(db: Session, match: Match) -> None:
    """Create both innings for the match's current loop."""
    for number, team in enumerate((match.team_a, match.team_b), start=1):
        db.add(Innings(match_id=match.id, cycle=match.cycle, number=number, batting_team=team))
    db.flush()


def ensure_match(db: Session, match_id: str = DEMO_ID, teams=DEMO_TEAMS) -> Match:
    match = db.get(Match, match_id)
    if match is None:
        match = Match(id=match_id, team_a=teams[0], team_b=teams[1], cycle=1, last_seq=0)
        db.add(match)
        db.flush()
        start_cycle(db, match)
        db.commit()
    return match


def cycle_innings(db: Session, match: Match) -> list[Innings]:
    query = (select(Innings)
             .where(Innings.match_id == match.id, Innings.cycle == match.cycle)
             .order_by(Innings.number))
    return list(db.scalars(query))


def record_ball(db: Session, match_id: str, delivery: Delivery,
                batter: str, non_striker: str, bowler: str) -> Ball:
    """Store one delivery and update the score in a single transaction."""
    # Locking the match row makes seq unique even with simultaneous callers.
    match = db.scalar(select(Match).where(Match.id == match_id)
                      .with_for_update().execution_options(populate_existing=True))
    if match is None:
        raise LookupError("match not found")
    innings_list = cycle_innings(db, match)
    innings = next((i for i in innings_list if not i.completed), None)
    if innings is None:
        db.rollback()
        raise ValueError("this loop of the match is finished")

    over_number = innings.legal_balls // 6 + 1
    ball_in_over = innings.legal_balls % 6 + 1
    innings.runs += delivery.total
    innings.wickets += int(delivery.is_wicket)
    innings.legal_balls += int(delivery.is_legal)
    target = innings_list[0].runs + 1 if innings.number == 2 else None
    innings.completed = innings_finished(innings.runs, innings.wickets, innings.legal_balls, target)
    match.last_seq += 1

    ball = Ball(
        match_id=match.id, innings_id=innings.id, seq=match.last_seq,
        over_number=over_number, ball_in_over=ball_in_over,
        batter=batter, non_striker=non_striker, bowler=bowler,
        runs_bat=delivery.runs_bat, extra_runs=delivery.extra_runs,
        extra_type=delivery.extra_type, is_wicket=delivery.is_wicket,
        dismissal=delivery.dismissal, player_out=delivery.player_out,
        score_runs=innings.runs, score_wickets=innings.wickets,
        score_legal_balls=innings.legal_balls,
    )
    db.add(ball)
    over_done = delivery.is_legal and innings.legal_balls % 6 == 0
    if over_done or innings.completed:  # same transaction as the ball: exactly once
        score_over(db, innings.id, over_number)
    db.commit()
    return ball


def ball_message(ball: Ball, innings: Innings) -> dict:
    """The one JSON shape for a ball, used by REST now and the WebSocket later."""
    return {
        "type": "ball", "seq": ball.seq, "matchId": ball.match_id,
        "cycle": innings.cycle, "innings": innings.number, "battingTeam": innings.batting_team,
        "over": ball.over_number, "ball": ball.ball_in_over,
        "batter": ball.batter, "nonStriker": ball.non_striker, "bowler": ball.bowler,
        "runs": ball.runs_bat + ball.extra_runs, "runsBat": ball.runs_bat,
        "extraRuns": ball.extra_runs, "extraType": ball.extra_type,
        "wicket": ball.is_wicket, "dismissal": ball.dismissal, "playerOut": ball.player_out,
        "commentary": ball.commentary,
        "commentarySource": None if ball.commentary is None else ball.commentary_status,
        "score": {"runs": ball.score_runs, "wickets": ball.score_wickets,
                  "overs": overs_text(ball.score_legal_balls),
                  "runRate": run_rate(ball.score_runs, ball.score_legal_balls)},
    }


def balls_since(db: Session, match_id: str, since: int) -> list[dict]:
    query = (select(Ball, Innings).join(Innings, Ball.innings_id == Innings.id)
             .where(Ball.match_id == match_id, Ball.seq > since).order_by(Ball.seq))
    return [ball_message(ball, innings) for ball, innings in db.execute(query)]


def match_summary(db: Session, match: Match) -> dict:
    innings_list = cycle_innings(db, match)
    return {
        "id": match.id, "teams": [match.team_a, match.team_b], "status": match.status,
        "cycle": match.cycle, "lastSeq": match.last_seq,
        "innings": [{
            "number": i.number, "battingTeam": i.batting_team, "runs": i.runs,
            "wickets": i.wickets, "overs": overs_text(i.legal_balls),
            "runRate": run_rate(i.runs, i.legal_balls), "completed": i.completed,
        } for i in innings_list],
    }
