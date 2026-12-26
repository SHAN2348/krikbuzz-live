from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Match, User
from app.routes.matches import find_match
from app.schemas import PredictionIn
from app.services import prediction_service

router = APIRouter(prefix="/api/matches/{match_id}", tags=["predictions"])


@router.post("/predictions")
def predict(body: PredictionIn, user: User = Depends(get_current_user),
            match: Match = Depends(find_match), db: Session = Depends(get_db)) -> dict:
    try:
        prediction, cycle = prediction_service.place_prediction(
            db, match.id, user, body.innings, body.over, body.bucket)
    except prediction_service.PredictionError as error:
        raise HTTPException(409, str(error))
    return {"id": prediction.id, "innings": body.innings, "over": body.over,
            "bucket": body.bucket, "cycle": cycle}


@router.get("/predictions/me")
def mine(user: User = Depends(get_current_user), match: Match = Depends(find_match),
         db: Session = Depends(get_db)) -> dict:
    return {"predictions": prediction_service.my_predictions(db, match, user)}


@router.get("/leaderboard")
def leaderboard(match: Match = Depends(find_match), db: Session = Depends(get_db)) -> dict:
    return {"leaderboard": prediction_service.leaderboard(db, match.id)}
