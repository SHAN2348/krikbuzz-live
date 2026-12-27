from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Match
from app.ratelimit import RateLimiter
from app.routes.matches import find_match
from app.schemas import AskIn
from app.services.ask_service import answer_question

router = APIRouter(prefix="/api/matches/{match_id}/ask", tags=["ask"])
limiter = RateLimiter(limit=10, window=10)


@router.post("")
def ask(body: AskIn, request: Request, match: Match = Depends(find_match),
        db: Session = Depends(get_db)) -> dict:
    # Public, so limited per address (Render puts the caller in X-Forwarded-For).
    forwarded = request.headers.get("x-forwarded-for", "")
    caller = forwarded.split(",")[0].strip() or (request.client.host if request.client else "?")
    if not limiter.allow(caller):
        raise HTTPException(429, "Too many questions: 10 per 10 seconds",
                            headers={"Retry-After": "10"})
    return answer_question(db, match, body.question)
