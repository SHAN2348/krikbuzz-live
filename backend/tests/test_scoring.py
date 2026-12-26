import pytest

from app.scoring import Delivery, innings_finished, overs_text, run_rate


def test_wides_and_no_balls_are_not_legal():
    assert not Delivery(extra_type="wide", extra_runs=1).is_legal
    assert not Delivery(runs_bat=4, extra_type="noball", extra_runs=1).is_legal
    assert Delivery(extra_type="legbye", extra_runs=1).is_legal
    assert Delivery(runs_bat=4, extra_type="noball", extra_runs=1).total == 5


def test_overs_and_run_rate():
    assert [overs_text(n) for n in (0, 5, 6, 13)] == ["0.0", "0.5", "1.0", "2.1"]
    assert run_rate(9, 6) == 9.0
    assert run_rate(1, 0) == 0.0


def test_innings_end_conditions():
    assert innings_finished(50, 10, 30)
    assert innings_finished(150, 2, 120)
    assert innings_finished(101, 2, 30, target=101)
    assert not innings_finished(100, 9, 119, target=101)


@pytest.mark.parametrize("bad", [
    {"extra_type": "wide"},
    {"extra_runs": 1},
    {"runs_bat": 1, "extra_type": "bye", "extra_runs": 1},
    {"extra_type": "noball", "extra_runs": 1, "is_wicket": True, "dismissal": "bowled"},
])
def test_impossible_deliveries_rejected(bad):
    with pytest.raises(ValueError):
        Delivery(**bad)
