"""Constraint tests on the real database. Everything is rolled back."""
import uuid

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_engine
from app.models import Ball, Innings, Match, Prediction, PredictionScore, User

pytestmark = pytest.mark.skipif(not get_settings().database_url, reason="no DATABASE_URL")


@pytest.fixture
def db():
    with get_engine().connect() as conn:
        outer = conn.begin()
        with Session(conn, join_transaction_mode="create_savepoint") as session:
            yield session
        outer.rollback()


def make(db):
    tag = uuid.uuid4().hex[:8]
    user = User(email=f"{tag}@test.local", name="T", password_hash="x")
    match = Match(id=f"test-{tag}", team_a="A", team_b="B")
    db.add_all([user, match])
    db.flush()
    innings = Innings(match_id=match.id, cycle=1, number=1, batting_team="A")
    db.add(innings)
    db.flush()
    return user, match, innings


def ball(match, innings, seq):
    return Ball(match_id=match.id, innings_id=innings.id, seq=seq, over_number=1,
                ball_in_over=1, batter="a", non_striker="b", bowler="c")


def rejected(db, row):
    with pytest.raises(IntegrityError):
        with db.begin_nested():
            db.add(row)


def test_duplicate_seq_rejected(db):
    _, match, innings = make(db)
    db.add(ball(match, innings, 1))
    db.flush()
    rejected(db, ball(match, innings, 1))


def test_one_prediction_per_over_and_one_score(db):
    user, _, innings = make(db)
    first = Prediction(user_id=user.id, innings_id=innings.id, over_number=5, bucket="6-10")
    db.add(first)
    db.flush()
    rejected(db, Prediction(user_id=user.id, innings_id=innings.id, over_number=5, bucket="0-5"))
    db.add(PredictionScore(prediction_id=first.id, actual_runs=7, points=10))
    db.flush()
    rejected(db, PredictionScore(prediction_id=first.id, actual_runs=7, points=10))


def test_bad_values_rejected(db):
    user, _, innings = make(db)
    rejected(db, User(email="r@test.local", name="R", password_hash="x", role="root"))
    rejected(db, Prediction(user_id=user.id, innings_id=innings.id, over_number=1, bucket="99"))
