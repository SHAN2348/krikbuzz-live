from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import commentary, simulator
from app.cluster import cluster
from app.database import get_db
from app.deps import require_admin
from app.models import Innings, Match, User
from app.services import match_service
from app.services.summary_service import latest_summaries

router = APIRouter(prefix="/api/matches", tags=["matches"])


def find_match(match_id: str, db: Session = Depends(get_db)) -> Match:
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(404, "Match not found")
    commentary.mark_viewed(match.id)  # someone is here: keep the match playing
    return match


@router.get("")
def list_matches(db: Session = Depends(get_db)) -> dict:
    matches = list(db.scalars(select(Match).order_by(Match.created_at)))
    for match in matches:
        commentary.mark_viewed(match.id)
    return {"matches": [match_service.match_summary(db, m) for m in matches]}


@router.get("/{match_id}")
def get_match(match: Match = Depends(find_match), db: Session = Depends(get_db)) -> dict:
    return match_service.match_summary(db, match)


@router.get("/{match_id}/balls")
def get_balls(since: int = Query(0, ge=0), match: Match = Depends(find_match),
              db: Session = Depends(get_db)) -> dict:
    return {"balls": match_service.balls_since(db, match.id, since)}


class SimulateIn(BaseModel):
    balls: int = Field(1, ge=1, le=36)


@router.post("/{match_id}/simulate")
def simulate(body: SimulateIn | None = None, match: Match = Depends(find_match),
             db: Session = Depends(get_db), _: User = Depends(require_admin)) -> dict:
    """Admin only: bowl one or more balls now."""
    messages = []
    for _ball in range(body.balls if body else 1):
        ball = simulator.step(db, match.id)
        messages.append(match_service.ball_message(ball, db.get(Innings, ball.innings_id)))
    cluster.wake()
    return {"balls": messages}


@router.get("/{match_id}/summaries")
def get_summaries(match: Match = Depends(find_match), db: Session = Depends(get_db)) -> dict:
    """Highlights of finished innings, newest first."""
    return {"summaries": latest_summaries(db, match.id)}
