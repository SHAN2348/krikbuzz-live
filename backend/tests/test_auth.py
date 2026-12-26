import uuid

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.database import get_db
from app.deps import require_admin
from app.models import User


def new_user(**extra):
    return {"email": f"{uuid.uuid4().hex[:10]}@example.com",
            "password": "correct-horse-1", "name": "Fan", **extra}


def test_signup_returns_token_and_fan_user(client, session):
    body = new_user(role="admin")  # an attempt to self-promote
    response = client.post("/api/auth/signup", json=body)
    assert response.status_code == 200
    data = response.json()
    assert data["token"] and data["user"]["role"] == "fan"
    assert "password_hash" not in data["user"]
    stored = session.get(User, data["user"]["id"])
    assert stored.password_hash.startswith("$argon2id$")


def test_duplicate_email_rejected(client):
    body = new_user()
    client.post("/api/auth/signup", json=body)
    again = client.post("/api/auth/signup", json={**body, "email": body["email"].upper()})
    assert again.status_code == 409


def test_login_success_and_failure(client):
    body = new_user()
    client.post("/api/auth/signup", json=body)
    good = client.post("/api/auth/login", json={"email": body["email"], "password": body["password"]})
    assert good.status_code == 200 and good.json()["token"]
    wrong = client.post("/api/auth/login", json={"email": body["email"], "password": "nope-nope"})
    unknown = client.post("/api/auth/login", json={"email": "x@example.com", "password": "nope-nope"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_weak_password_rejected(client):
    assert client.post("/api/auth/signup", json=new_user(password="short")).status_code == 422


def test_admin_guard(client, session):
    probe = FastAPI()
    probe.get("/admin")(lambda user=Depends(require_admin): {"ok": True})
    probe.dependency_overrides[get_db] = lambda: session
    guard = TestClient(probe)

    data = client.post("/api/auth/signup", json=new_user()).json()
    headers = {"Authorization": f"Bearer {data['token']}"}
    assert guard.get("/admin").status_code == 401
    assert guard.get("/admin", headers={"Authorization": "Bearer junk"}).status_code == 401
    assert guard.get("/admin", headers=headers).status_code == 403
    session.get(User, data["user"]["id"]).role = "admin"
    session.commit()
    assert guard.get("/admin", headers=headers).status_code == 200
