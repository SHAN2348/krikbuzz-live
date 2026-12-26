from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Ball, Prediction, PredictionScore
from app.scoring import prediction_points


def score_over(db: Session, innings_id: int, over_number: int) -> None:
    """Award points for one finished over. The caller commits."""
    runs = db.scalar(select(func.coalesce(func.sum(Ball.runs_bat + Ball.extra_runs), 0))
                     .where(Ball.innings_id == innings_id, Ball.over_number == over_number))
    unscored = db.scalars(
        select(Prediction)
        .outerjoin(PredictionScore, PredictionScore.prediction_id == Prediction.id)
        .where(Prediction.innings_id == innings_id, Prediction.over_number == over_number,
               PredictionScore.id.is_(None)))
    for p in unscored:
        db.add(PredictionScore(prediction_id=p.id, actual_runs=runs,
                               points=prediction_points(p.bucket, runs)))
