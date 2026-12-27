from app import commentary
from app.config import get_settings


def test_demo_pauses_without_visitors_and_resumes_on_a_visit(monkeypatch):
    monkeypatch.setattr(commentary, "_viewed", {})
    assert not commentary.has_audience("demo", rooms={})
    assert commentary.has_audience("demo", rooms={"demo": {object()}})  # a live fan
    commentary.mark_viewed("demo")
    assert commentary.has_audience("demo", rooms={})


def test_pausing_can_be_switched_off(monkeypatch):
    monkeypatch.setattr(commentary, "_viewed", {})
    monkeypatch.setenv("SIM_IDLE_SECONDS", "0")
    get_settings.cache_clear()
    assert commentary.has_audience("demo", rooms={})
