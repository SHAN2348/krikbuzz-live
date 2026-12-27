from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    database_url: str = ""
    cors_origins: str = "http://localhost:5173"
    jwt_secret: str = ""
    jwt_expire_minutes: int = 120
    admin_email: str = ""
    admin_password: str = ""
    groq_api_key: str = ""  # empty = AI off, local rules only
    groq_model: str = "openai/gpt-oss-20b"
    # a different model, so commentary does not use up the chat moderation quota
    # tried in order; each model has its own free daily quota
    groq_commentary_model: str = "openai/gpt-oss-120b,qwen/qwen3.8-27b"
    commentary_interval_seconds: float = Field(30, ge=6)
    redis_url: str = ""  # set it to run several instances; empty = one instance
    simulator_enabled: bool = True
    # pause the demo after this long with no visitor; 0 = never pause
    sim_idle_seconds: float = Field(300, ge=0)
    sim_ball_interval_seconds: float = Field(2.5, gt=0, le=3)  # at least one ball per 3 s
    sim_keep_cycles: int = Field(100, ge=1)  # ball history kept for this many demo loops

    @field_validator("database_url")
    @classmethod
    def use_psycopg_driver(cls, value: str) -> str:
        """Neon gives postgresql://; SQLAlchemy needs the driver named."""
        value = value.strip()
        for prefix in ("postgresql://", "postgres://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value[len(prefix):]
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
