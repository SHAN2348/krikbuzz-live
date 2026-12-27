"""The required API contract from the problem statement, checked end to end."""
import uuid
from contextlib import asynccontextmanager

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.models import User
from app.realtime import Hub
from app.routes import ws
from app.services.match_service import balls_since, ensure_match


@pytest.fixture
def match_id(session):
    return ensure_match(session, f"test-{uuid.uuid4().hex[:8]}", ("A", "B")).id


def signup(client):
    email = f"{uuid.uuid4().hex[:8]}@example.com"
    body = {"email": email, "password": "password-123", "name": "Fan"}
    response = client.post("/api/auth/signup", json=body)
    assert response.status_code == 200
    return body, response.json()


def bearer(data):
    return {"Authorization": f"Bearer {data['token']}"}


def make_admin(client, session):
    _, data = signup(client)
    session.get(User, data["user"]["id"]).role = "admin"
    session.commit()
    return bearer(data)


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_signup_and_login_return_token_and_user(client):
    body, created = signup(client)
    assert created["token"] and created["user"]["role"] == "fan"
    login = client.post("/api/auth/login",
                        json={"email": body["email"], "password": body["password"]})
    assert login.status_code == 200 and login.json()["user"] == created["user"]
    assert "password" not in login.text


def test_simulate_is_admin_only_and_feeds_balls_since(client, session, match_id):
    url = f"/api/matches/{match_id}/simulate"
    assert client.post(url).status_code == 401
    assert client.post(url, headers=bearer(signup(client)[1])).status_code == 403
    assert client.post(url, headers=make_admin(client, session),
                       json={"balls": 8}).status_code == 200

    assert match_id in [m["id"] for m in client.get("/api/matches").json()["matches"]]
    balls = client.get(f"/api/matches/{match_id}/balls?since=3").json()["balls"]
    assert [b["seq"] for b in balls] == [4, 5, 6, 7, 8]
    assert {b["type"] for b in balls} == {"ball"}


def test_websocket_replays_then_streams(client, session, match_id, monkeypatch):
    headers = make_admin(client, session)
    url = f"/api/matches/{match_id}/simulate"
    client.post(url, headers=headers, json={"balls": 3})
    hub = Hub(lambda m, since: balls_since(session, m, since), lambda m: 3, poll_seconds=60)
    monkeypatch.setattr(ws, "hub", hub)

    @asynccontextmanager
    async def lifespan(_):
        hub.start()
        yield
        await hub.stop()

    app = FastAPI(lifespan=lifespan)
    app.include_router(ws.router)
    with TestClient(app) as socket_client:
        with socket_client.websocket_connect(f"/ws?matchId={match_id}&since=1") as socket:
            replay = [socket.receive_json() for _ in range(2)]
    assert [(m["type"], m["seq"]) for m in replay] == [("ball", 2), ("ball", 3)]


def test_predictions_and_leaderboard(client, match_id):
    url = f"/api/matches/{match_id}/predictions"
    body = {"innings": 1, "over": 2, "bucket": "6-10"}
    assert client.post(url, json=body).status_code == 401
    fan = bearer(signup(client)[1])
    assert client.post(url, json=body, headers=fan).status_code == 200
    assert client.post(url, json=body, headers=fan).status_code == 409  # one per over
    assert client.post(url, json=body | {"bucket": "12"}, headers=fan).status_code == 422
    assert "leaderboard" in client.get(f"/api/matches/{match_id}/leaderboard").json()


def test_chat_accepts_talk_and_blocks_abuse(client, match_id):
    url = f"/api/matches/{match_id}/chat"
    fan = bearer(signup(client)[1])
    assert client.post(url, json={"text": "What a match!"}, headers=fan).status_code == 200
    assert client.post(url, json={"text": "you idiot"}, headers=fan).status_code == 422


def test_ask_returns_an_answer(client, match_id):
    response = client.post(f"/api/matches/{match_id}/ask",
                           json={"question": "who is the top scorer?"})
    assert response.status_code == 200 and isinstance(response.json()["answer"], str)
