from datetime import datetime

from sqlalchemy import (
    JSON, CheckConstraint, DateTime, ForeignKey, Index, MetaData, String, UniqueConstraint, func, text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    # Predictable constraint names keep future migrations simple.
    metadata = MetaData(naming_convention={
        "ix": "ix_%(column_0_label)s",
        "uq": "uq_%(table_name)s_%(column_0_N_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s",
        "pk": "pk_%(table_name)s",
    })


def created_column() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now())


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("email"),
        CheckConstraint("role in ('fan','admin')", name="role"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254))
    name: Mapped[str] = mapped_column(String(80))
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(10), server_default="fan")
    created_at: Mapped[datetime] = created_column()


class Match(Base):
    __tablename__ = "matches"
    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    team_a: Mapped[str] = mapped_column(String(60))
    team_b: Mapped[str] = mapped_column(String(60))
    status: Mapped[str] = mapped_column(String(20), server_default="live")
    cycle: Mapped[int] = mapped_column(server_default=text("1"))  # demo loop number
    last_seq: Mapped[int] = mapped_column(server_default=text("0"))
    created_at: Mapped[datetime] = created_column()


class Innings(Base):
    __tablename__ = "innings"
    __table_args__ = (
        UniqueConstraint("match_id", "cycle", "number"),
        CheckConstraint("number in (1,2)", name="number"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[str] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"))
    cycle: Mapped[int]
    number: Mapped[int]
    batting_team: Mapped[str] = mapped_column(String(60))
    runs: Mapped[int] = mapped_column(server_default=text("0"))
    wickets: Mapped[int] = mapped_column(server_default=text("0"))
    legal_balls: Mapped[int] = mapped_column(server_default=text("0"))
    completed: Mapped[bool] = mapped_column(server_default=text("false"))
    summary: Mapped[dict | None] = mapped_column(JSON(none_as_null=True))  # written when completed


class Ball(Base):
    __tablename__ = "balls"
    __table_args__ = (
        UniqueConstraint("match_id", "seq"),  # also the replay index
        Index("ix_balls_innings_over", "innings_id", "over_number"),
        CheckConstraint("extra_type in ('wide','noball','bye','legbye')", name="extra_type"),
        CheckConstraint("runs_bat >= 0 and extra_runs >= 0", name="runs"),
        CheckConstraint("commentary_status in ('pending','ai','bank','template')", name="commentary_status"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[str] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"))
    innings_id: Mapped[int] = mapped_column(ForeignKey("innings.id", ondelete="CASCADE"))
    seq: Mapped[int]
    over_number: Mapped[int]  # 1-based
    ball_in_over: Mapped[int]
    batter: Mapped[str] = mapped_column(String(80))
    non_striker: Mapped[str] = mapped_column(String(80))
    bowler: Mapped[str] = mapped_column(String(80))
    runs_bat: Mapped[int] = mapped_column(server_default=text("0"))
    extra_runs: Mapped[int] = mapped_column(server_default=text("0"))
    extra_type: Mapped[str | None] = mapped_column(String(10))
    is_wicket: Mapped[bool] = mapped_column(server_default=text("false"))
    dismissal: Mapped[str | None] = mapped_column(String(30))
    player_out: Mapped[str | None] = mapped_column(String(80))
    # Innings score just after this ball, so every message and replay is self-contained.
    score_runs: Mapped[int] = mapped_column(server_default=text("0"))
    score_wickets: Mapped[int] = mapped_column(server_default=text("0"))
    score_legal_balls: Mapped[int] = mapped_column(server_default=text("0"))
    commentary: Mapped[str | None] = mapped_column(String(300))
    commentary_status: Mapped[str] = mapped_column(String(10), server_default="pending")
    created_at: Mapped[datetime] = created_column()


class Prediction(Base):
    __tablename__ = "predictions"
    __table_args__ = (
        UniqueConstraint("user_id", "innings_id", "over_number"),
        Index("ix_predictions_innings_over", "innings_id", "over_number"),
        CheckConstraint("bucket in ('0-5','6-10','11+')", name="bucket"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    innings_id: Mapped[int] = mapped_column(ForeignKey("innings.id", ondelete="CASCADE"))
    over_number: Mapped[int]
    bucket: Mapped[str] = mapped_column(String(5))
    created_at: Mapped[datetime] = created_column()


class PredictionScore(Base):
    __tablename__ = "prediction_scores"
    __table_args__ = (
        UniqueConstraint("prediction_id"),  # a prediction can be scored once
        CheckConstraint("points in (0,3,10)", name="points"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    prediction_id: Mapped[int] = mapped_column(ForeignKey("predictions.id", ondelete="CASCADE"))
    actual_runs: Mapped[int]
    points: Mapped[int]
    scored_at: Mapped[datetime] = created_column()


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    __table_args__ = (
        Index("ix_chat_match_created", "match_id", "created_at"),
        Index("ix_chat_user_created", "user_id", "created_at"),  # rate limit lookups
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    match_id: Mapped[str] = mapped_column(ForeignKey("matches.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    body: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = created_column()
