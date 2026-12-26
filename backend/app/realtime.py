"""WebSocket hub: live fan-out and reconnect replay.

Balls are always published by reading the database in seq order, never by
passing objects from whoever saved them. So two writers cannot publish out of order.
(seq is assigned under a row lock: if ball N+1 is visible, ball N is too.)
"""
import asyncio
import json
import logging
from collections.abc import Awaitable, Callable

from sqlalchemy.orm import Session

from app.database import get_engine
from app.models import Match
from app.services.match_service import balls_since

log = logging.getLogger("uvicorn.error")
Send = Callable[[str], Awaitable[None]]


def fetch_since(match_id: str, since: int) -> list[dict]:
    with Session(get_engine()) as db:
        return balls_since(db, match_id, since)


def fetch_last_seq(match_id: str) -> int | None:
    with Session(get_engine()) as db:
        match = db.get(Match, match_id)
        return None if match is None else match.last_seq


class Client:
    def __init__(self, size: int) -> None:
        self.queue: asyncio.Queue[tuple[int | None, str] | None] = asyncio.Queue(size)


class Hub:
    def __init__(self, fetch_since=fetch_since, fetch_last_seq=fetch_last_seq,
                 queue_size: int = 1000, poll_seconds: float = 1.0) -> None:
        self.fetch_since, self.fetch_last_seq = fetch_since, fetch_last_seq
        self.queue_size, self.poll_seconds = queue_size, poll_seconds
        self.rooms: dict[str, set[Client]] = {}
        self.cursors: dict[str, int] = {}  # last seq published, per match
        self._task: asyncio.Task | None = None
        self._loop: asyncio.AbstractEventLoop | None = None

    def start(self) -> None:
        self._loop = asyncio.get_running_loop()
        self._wake = asyncio.Event()
        self._lock = asyncio.Lock()
        self._task = asyncio.create_task(self._pump())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            await asyncio.gather(self._task, return_exceptions=True)
        self._task = self._loop = None

    def notify(self) -> None:
        """A ball was saved. Safe to call from any thread."""
        if self._loop and not self._loop.is_closed():
            self._loop.call_soon_threadsafe(self._wake.set)

    def broadcast(self, match_id: str, message: dict) -> None:
        """Events without a seq (chat, commentary). Call from the event loop."""
        self._deliver(match_id, (None, json.dumps(message)))

    def broadcast_threadsafe(self, match_id: str, message: dict) -> None:
        """broadcast() for code running outside the event loop."""
        if self._loop and not self._loop.is_closed():
            self._loop.call_soon_threadsafe(self.broadcast, match_id, message)

    def _deliver(self, match_id: str, item: tuple[int | None, str]) -> None:
        room = self.rooms.get(match_id, set())
        for client in list(room):
            try:
                client.queue.put_nowait(item)  # never wait for a slow client
            except asyncio.QueueFull:
                room.discard(client)
                while not client.queue.empty():
                    client.queue.get_nowait()
                client.queue.put_nowait(None)  # tells its sender to close

    async def publish_new_balls(self, match_id: str) -> None:
        if match_id not in self.cursors:
            return
        messages = await asyncio.to_thread(self.fetch_since, match_id, self.cursors[match_id])
        for message in messages:
            if match_id in self.cursors and message["seq"] > self.cursors[match_id]:
                self._deliver(match_id, (message["seq"], json.dumps(message)))
                self.cursors[match_id] = message["seq"]

    async def _pump(self) -> None:
        while True:
            try:  # also poll, in case another process saved a ball
                await asyncio.wait_for(self._wake.wait(), self.poll_seconds)
            except TimeoutError:
                pass
            self._wake.clear()
            for match_id in list(self.rooms):
                try:
                    await self.publish_new_balls(match_id)
                except Exception as exc:
                    log.error("Publish failed: %s", type(exc).__name__)

    async def subscribe(self, match_id: str) -> tuple[Client, int]:
        """Join a room. Only the first fan of a match needs a database query."""
        async with self._lock:
            latest = self.cursors.get(match_id)
            if latest is None:
                latest = await asyncio.to_thread(self.fetch_last_seq, match_id)
                if latest is None:
                    raise LookupError(match_id)
                self.cursors[match_id] = latest
            client = Client(self.queue_size)
            self.rooms.setdefault(match_id, set()).add(client)
            return client, latest

    def unsubscribe(self, match_id: str, client: Client) -> None:
        room = self.rooms.get(match_id)
        if room is None:
            return
        room.discard(client)
        if not room:
            del self.rooms[match_id]
            self.cursors.pop(match_id, None)

    async def stream(self, match_id: str, since: int | None, send: Send) -> None:
        """Replay missed balls, then stream live. Returns if the client is too slow."""
        # 1. Join first, so balls saved from now on are queued for this client.
        client, latest = await self.subscribe(match_id)
        try:
            sent = latest if since is None else since
            if sent > latest:  # ahead of what we published: check the database
                sent = min(sent, await asyncio.to_thread(self.fetch_last_seq, match_id))
            # 2. Replay from the database. Not needed if nothing was missed:
            #    everything after `latest` arrives through the queue.
            if since is not None and sent <= latest:
                for message in await asyncio.to_thread(self.fetch_since, match_id, sent):
                    await send(json.dumps(message))
                    sent = message["seq"]
            # 3. Live, skipping anything the replay already covered.
            while (item := await client.queue.get()) is not None:
                seq, text = item
                if seq is not None:
                    if seq <= sent:
                        continue
                    sent = seq
                await send(text)
        finally:
            self.unsubscribe(match_id, client)


hub = Hub()
