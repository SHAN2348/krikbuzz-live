from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.cluster import cluster
from app.database import get_db
from app.deps import get_current_user
from app.models import ChatMessage, Match, User
from app.moderation import moderate
from app.ratelimit import RateLimiter
from app.routes.matches import find_match
from app.schemas import ChatIn

router = APIRouter(prefix="/api/matches/{match_id}/chat", tags=["chat"])
limiter = RateLimiter(limit=5, window=10, name="chat")


def chat_message(message: ChatMessage, name: str) -> dict:
    return {"type": "chat", "id": message.id, "matchId": message.match_id,
            "userId": message.user_id, "name": name, "text": message.body,
            "createdAt": message.created_at.isoformat()}


@router.post("")
def post_message(body: ChatIn, user: User = Depends(get_current_user),
                 match: Match = Depends(find_match), db: Session = Depends(get_db)) -> dict:
    user_id, name, match_id = user.id, user.name, match.id
    if not limiter.allow(user_id):  # blocked messages count too
        raise HTTPException(429, "Too many messages: 5 per 10 seconds",
                            headers={"Retry-After": "10"})
    db.commit()  # do not hold a database connection while the AI thinks
    allowed, moderated_by = moderate(body.text)
    if not allowed:
        raise HTTPException(422, "Message blocked by moderation")
    message = ChatMessage(match_id=match_id, user_id=user_id, body=body.text)
    db.add(message)
    db.commit()
    data = chat_message(message, name)
    cluster.broadcast_threadsafe(match_id, data)
    return {**data, "moderation": moderated_by}


@router.get("")
def history(limit: int = Query(50, ge=1, le=100), match: Match = Depends(find_match),
            db: Session = Depends(get_db)) -> dict:
    rows = db.execute(select(ChatMessage, User.name).join(User, User.id == ChatMessage.user_id)
                      .where(ChatMessage.match_id == match.id)
                      .order_by(ChatMessage.id.desc()).limit(limit)).all()
    return {"messages": [chat_message(m, name) for m, name in reversed(rows)]}
