import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.realtime import hub
from app.routes import auth, chat, matches, predictions, ws
from app.simulator import run_simulator

@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    stop = asyncio.Event()
    task = None
    hub.start()
    if settings.simulator_enabled:
        task = asyncio.create_task(run_simulator(stop, settings.sim_ball_interval_seconds, hub.notify))
    yield
    stop.set()
    if task:
        await task  # let the current ball finish saving
    await hub.stop()


app = FastAPI(title="Krikbuzz Live", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(matches.router)
app.include_router(ws.router)
app.include_router(predictions.router)
app.include_router(chat.router)


@app.get("/api/health")
def health() -> dict[str, str]:
    # No database call: keep-alive pings must not keep Neon awake.
    return {"status": "ok"}
