from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Ball, Innings, Match, Prediction, PredictionScore, User
from app.services.match_service import cycle_innings


class PredictionError(Exception):
    """A prediction that the rules do not allow."""


def place_prediction(db: Session, match_id: str, user: User,
                     innings_number: int, over: int, bucket: str) -> tuple[Prediction, int]:
    # A shared lock on the match: fans do not block each other, but no ball can be
    # saved between checking the lock and saving the prediction.
    match = db.scalar(select(Match).where(Match.id == match_id)
                      .with_for_update(read=True).execution_options(populate_existing=True))
    innings = next((i for i in cycle_innings(db, match) if i.number == innings_number), None)
    started = innings is None or innings.completed or db.scalar(
        select(Ball.id).where(Ball.innings_id == innings.id, Ball.over_number >= over).limit(1))
    if started:
        db.rollback()
        raise PredictionError("Predictions for this over are locked")
    prediction = Prediction(user_id=user.id, innings_id=innings.id,
                            over_number=over, bucket=bucket)
    db.add(prediction)
    cycle = match.cycle
    try:
        db.commit()
    except IntegrityError:  # unique(user, innings, over) also stops double clicks
        db.rollback()
        raise PredictionError("You already predicted this over")
    return prediction, cycle


def leaderboard(db: Session, match_id: str, limit: int = 50) -> list[dict]:
    points = func.sum(PredictionScore.points)
    exact = func.count().filter(PredictionScore.points == 10)
    query = (select(User.id, User.name, points, exact, func.count())
             .join(Prediction, Prediction.user_id == User.id)
             .join(PredictionScore, PredictionScore.prediction_id == Prediction.id)
             .join(Innings, Innings.id == Prediction.innings_id)
             .where(Innings.match_id == match_id)
             .group_by(User.id, User.name)
             .order_by(points.desc(), exact.desc(), User.id)
             .limit(limit))
    return [{"rank": rank, "userId": user_id, "name": name, "points": total,
             "exact": hits, "scored": count}
            for rank, (user_id, name, total, hits, count) in enumerate(db.execute(query), 1)]


def my_predictions(db: Session, match: Match, user: User) -> list[dict]:
    query = (select(Prediction, Innings.number, PredictionScore)
             .join(Innings, Innings.id == Prediction.innings_id)
             .outerjoin(PredictionScore, PredictionScore.prediction_id == Prediction.id)
             .where(Prediction.user_id == user.id, Innings.match_id == match.id,
                    Innings.cycle == match.cycle)
             .order_by(Innings.number, Prediction.over_number))
    return [{"innings": number, "over": p.over_number, "bucket": p.bucket,
             "points": score.points if score else None,
             "actualRuns": score.actual_runs if score else None}
            for p, number, score in db.execute(query)]
