from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Match
from app.services import match_service

router = APIRouter(prefix="/api/matches", tags=["matches"])


def find_match(match_id: str, db: Session = Depends(get_db)) -> Match:
    match = db.get(Match, match_id)
    if match is None:
        raise HTTPException(404, "Match not found")
    return match


@router.get("")
def list_matches(db: Session = Depends(get_db)) -> dict:
    matches = db.scalars(select(Match).order_by(Match.created_at))
    return {"matches": [match_service.match_summary(db, m) for m in matches]}


@router.get("/{match_id}")
def get_match(match: Match = Depends(find_match), db: Session = Depends(get_db)) -> dict:
    return match_service.match_summary(db, match)


@router.get("/{match_id}/balls")
def get_balls(since: int = Query(0, ge=0), match: Match = Depends(find_match),
              db: Session = Depends(get_db)) -> dict:
    return {"balls": match_service.balls_since(db, match.id, since)}
