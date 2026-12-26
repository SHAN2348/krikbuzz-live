"""Pure cricket rules: no database, no network, easy to test."""
from dataclasses import dataclass

MAX_OVERS = 20
MAX_WICKETS = 10
ILLEGAL = {"wide", "noball"}  # these do not count towards the over


@dataclass(frozen=True)
class Delivery:
    runs_bat: int = 0
    extra_type: str | None = None  # wide, noball, bye, legbye
    extra_runs: int = 0
    is_wicket: bool = False
    dismissal: str | None = None
    player_out: str | None = None

    def __post_init__(self) -> None:
        if self.runs_bat < 0 or self.extra_runs < 0:
            raise ValueError("runs cannot be negative")
        if self.extra_type not in (None, "wide", "noball", "bye", "legbye"):
            raise ValueError("unknown extra type")
        if (self.extra_type is None) != (self.extra_runs == 0):
            raise ValueError("extra type and extra runs must go together")
        if self.extra_type in ("wide", "bye", "legbye") and self.runs_bat:
            raise ValueError("no runs off the bat for wides, byes or leg byes")
        if self.is_wicket:
            allowed = {"noball": {"run out"}, "wide": {"run out", "stumped"}}
            if self.extra_type in allowed and self.dismissal not in allowed[self.extra_type]:
                raise ValueError(f"{self.dismissal} is not possible on a {self.extra_type}")

    @property
    def total(self) -> int:
        return self.runs_bat + self.extra_runs

    @property
    def is_legal(self) -> bool:
        return self.extra_type not in ILLEGAL


def overs_text(legal_balls: int) -> str:
    return f"{legal_balls // 6}.{legal_balls % 6}"


def run_rate(runs: int, legal_balls: int) -> float:
    return round(runs * 6 / legal_balls, 2) if legal_balls else 0.0


def innings_finished(runs: int, wickets: int, legal_balls: int, target: int | None = None) -> bool:
    chased = target is not None and runs >= target
    return chased or wickets >= MAX_WICKETS or legal_balls >= MAX_OVERS * 6


BUCKETS = ("0-5", "6-10", "11+")


def bucket_for(runs: int) -> str:
    return "0-5" if runs <= 5 else "6-10" if runs <= 10 else "11+"


def prediction_points(predicted: str, runs: int) -> int:
    """10 for the right bucket, 3 for the one next to it, otherwise 0."""
    distance = abs(BUCKETS.index(predicted) - BUCKETS.index(bucket_for(runs)))
    return {0: 10, 1: 3}.get(distance, 0)
