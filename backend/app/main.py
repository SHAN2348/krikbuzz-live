from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routes import auth, matches

app = FastAPI(title="Krikbuzz Live")

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(matches.router)


@app.get("/api/health")
def health() -> dict[str, str]:
    # No database call: keep-alive pings must not keep Neon awake.
    return {"status": "ok"}
