import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db, get_engine
from app.main import app


@pytest.fixture(autouse=True)
def no_real_ai(monkeypatch, tmp_path):
    """Tests never call the AI provider, spend quota or touch the real Redis."""
    # tests must not depend on the phrase bank committed to the repo
    monkeypatch.setattr("app.commentary.PHRASES_FILE", tmp_path / "phrases.json")
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("REDIS_URL", "")  # nor the real Redis
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture
def session(monkeypatch):
    """A real database session whose changes are all rolled back."""
    if not get_settings().database_url:
        pytest.skip("no DATABASE_URL")
    monkeypatch.setenv("JWT_SECRET", "test-only-secret-that-is-long-enough-123456")
    get_settings.cache_clear()
    with get_engine().connect() as conn:
        outer = conn.begin()
        with Session(conn, join_transaction_mode="create_savepoint") as db:
            yield db
        outer.rollback()
    get_settings.cache_clear()


@pytest.fixture
def client(session):
    app.dependency_overrides[get_db] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()
