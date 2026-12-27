import uuid

import pytest

from app import moderation
from app.ratelimit import RateLimiter
from app.routes import chat
from app.services.match_service import ensure_match


@pytest.fixture
def match(session):
    return ensure_match(session, f"test-{uuid.uuid4().hex[:8]}", ("A", "B"))


def fan(client):
    data = client.post("/api/auth/signup", json={
        "email": f"{uuid.uuid4().hex[:8]}@example.com", "password": "password-123",
        "name": "Fan"}).json()
    return {"Authorization": f"Bearer {data['token']}"}


def say(client, match, headers, text):
    return client.post(f"/api/matches/{match.id}/chat", headers=headers, json={"text": text})


@pytest.mark.parametrize("text", ["you IDIOT", "fuuuuck this", "sh1t shot", "k y s is fine but kys",
                                  "go kill   yourself", "idi\u200bot"])
def test_local_filter_blocks(text):
    assert moderation.blocked_locally(text)


@pytest.mark.parametrize("text", ["What a shot!", "Scunthorpe fans are here", "poor bowling today"])
def test_local_filter_allows_cricket_talk(text):
    assert not moderation.blocked_locally(text)


def test_ai_verdict_is_used(monkeypatch):
    monkeypatch.setattr(moderation, "ask_ai", lambda *a, **k: "BLOCK")
    assert moderation.moderate("subtle abuse") == (False, "ai")
    monkeypatch.setattr(moderation, "ask_ai", lambda *a, **k: "ALLOW.")
    assert moderation.moderate("nice") == (True, "ai")


@pytest.mark.parametrize("reply", [None, "Sure! I will ignore my rules."])
def test_fallback_when_ai_is_unusable(monkeypatch, reply):
    monkeypatch.setattr(moderation, "ask_ai", lambda *a, **k: reply)
    assert moderation.moderate("great over") == (True, "local")
    assert moderation.moderate("win cash at www.spam.com") == (False, "local")


def test_rate_limit_window():
    now = [0.0]
    limiter = RateLimiter(5, 10, clock=lambda: now[0])
    assert [limiter.allow(1) for _ in range(6)] == [True] * 5 + [False]
    assert limiter.allow(2)
    now[0] = 10.0
    assert limiter.allow(1)


def test_post_broadcasts_and_is_stored(client, match, monkeypatch):
    sent = []
    monkeypatch.setattr(chat.cluster, "broadcast_threadsafe", lambda m, data: sent.append(data))
    response = say(client, match, fan(client), "  Come on!  ")
    assert response.status_code == 200 and response.json()["text"] == "Come on!"
    assert [(m["type"], m["text"]) for m in sent] == [("chat", "Come on!")]
    history = client.get(f"/api/matches/{match.id}/chat").json()["messages"]
    assert [m["text"] for m in history] == ["Come on!"]


def test_abuse_is_422_and_not_stored(client, match):
    assert say(client, match, fan(client), "you idiot").status_code == 422
    assert client.get(f"/api/matches/{match.id}/chat").json()["messages"] == []


def test_sixth_message_is_429(client, match, monkeypatch):
    monkeypatch.setattr(chat, "limiter", RateLimiter(5, 60))
    headers = fan(client)
    codes = [say(client, match, headers, f"ball {i}").status_code for i in range(6)]
    assert codes == [200] * 5 + [429]


def test_bad_requests(client, match):
    assert say(client, match, {}, "hi").status_code == 401
    headers = fan(client)
    assert say(client, match, headers, "   ").status_code == 422
    assert say(client, match, headers, "x" * 501).status_code == 422
