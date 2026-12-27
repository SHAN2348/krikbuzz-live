import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.cluster import cluster
from app.commentary import has_audience, mark_viewed, recently_viewed, run_commentary
from app.config import get_settings
from app.realtime import hub
from app.routes import ask, auth, chat, matches, predictions, ws
from app.services.match_service import DEMO_ID
from app.simulator import run_simulator

@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    stop = asyncio.Event()
    task = None
    hub.start()
    mark_viewed(DEMO_ID)  # play straight after a start, until the idle time passes
    await cluster.start(settings.redis_url,
                        watched=lambda: DEMO_ID in hub.rooms or recently_viewed(DEMO_ID))
    if settings.simulator_enabled:
        task = asyncio.create_task(run_simulator(
            stop, settings.sim_ball_interval_seconds, cluster.wake,
            lambda: cluster.is_leader and has_audience(DEMO_ID, hub.rooms)))
    narrator = asyncio.create_task(run_commentary(stop, hub, DEMO_ID))
    yield
    stop.set()
    if task:
        await task  # let the current ball finish saving
    narrator.cancel()  # never delay shutdown for an AI reply
    await asyncio.gather(narrator, return_exceptions=True)
    await cluster.stop()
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
app.include_router(ask.router)


@app.get("/api/health")
def health() -> dict[str, str]:
    # No database call: keep-alive pings must not keep Neon awake.
    return {"status": "ok"}
