"""Several server instances behaving as one (REDIS_URL set). Without it: one instance, no Redis.

- Chat and commentary events are delivered to local fans at once, then relayed to the
  other instances through Redis pub/sub.
- Balls are read from the database by every instance; a pub/sub "wake" means the
  others do not wait for their next poll.
- A Redis lock picks one leader to run the simulator and the commentary loop.
If Redis is unreachable every instance acts alone, so the match never stops
(row locks still keep seq numbers correct).
"""
import asyncio
import json
import logging
import time
import uuid

from app.realtime import hub

log = logging.getLogger("uvicorn.error")
CHANNEL, LEADER, WATCHED = "krikbuzz:events", "krikbuzz:leader", "krikbuzz:watched"
# renew or release the lock only if it is still ours
RENEW = ("if redis.call('get', KEYS[1]) == ARGV[1] then "
         "return redis.call('expire', KEYS[1], ARGV[2]) else return 0 end")
RELEASE = ("if redis.call('get', KEYS[1]) == ARGV[1] then "
           "return redis.call('del', KEYS[1]) else return 0 end")
ALONE_SECONDS = 30  # nobody else listening: stop sending wake-ups for this long


class Cluster:
    def __init__(self, hub, tick: float = 20.0, ttl: int = 60) -> None:
        self.hub, self.tick, self.ttl = hub, tick, ttl
        self.id = uuid.uuid4().hex
        self.redis = None
        self.is_leader = True  # alone until start() says otherwise
        self.remote_watched = False
        self._alone_until = 0.0
        self._tasks: list[asyncio.Task] = []
        self._sends: set[asyncio.Task] = set()
        self._loop: asyncio.AbstractEventLoop | None = None

    async def start(self, url: str, client=None, watched=lambda: False) -> None:
        if client is None:
            if not url:
                return
            from redis.asyncio import from_url
            client = from_url(url, decode_responses=True, socket_connect_timeout=5,
                              health_check_interval=120)
        self.redis, self._watched = client, watched
        self._loop = asyncio.get_running_loop()
        self.is_leader = False
        await self.elect()
        self._tasks = [asyncio.create_task(self._lead()), asyncio.create_task(self._listen())]

    async def stop(self) -> None:
        for task in self._tasks:
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        if self.redis:
            try:  # hand over at once instead of after the lock expires
                await self.redis.eval(RELEASE, 1, LEADER, self.id)
                await self.redis.aclose()
            except Exception:
                pass
        self.redis, self._tasks, self._loop, self.is_leader = None, [], None, True

    async def elect(self) -> None:
        was = self.is_leader
        try:
            mine = bool(await self.redis.eval(RENEW, 1, LEADER, self.id, self.ttl))
            if not mine:
                mine = bool(await self.redis.set(LEADER, self.id, nx=True, ex=self.ttl))
            watched = self._watched()
            if mine:
                self.remote_watched = not watched and bool(await self.redis.exists(WATCHED))
            elif watched:
                await self.redis.set(WATCHED, "1", ex=self.ttl)
            self.is_leader = mine
        except Exception as exc:  # never log the URL
            log.warning("Redis unavailable: %s", type(exc).__name__)
            self.is_leader = True
        if self.is_leader != was:
            log.info("This instance is now the %s", "leader" if self.is_leader else "follower")

    async def _lead(self) -> None:
        while True:
            await asyncio.sleep(self.tick)
            await self.elect()

    async def _listen(self) -> None:
        while True:
            try:
                async with self.redis.pubsub(ignore_subscribe_messages=True) as channel:
                    await channel.subscribe(CHANNEL)
                    while True:
                        item = await channel.get_message(timeout=5)
                        if item:
                            self.receive(item["data"])
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                log.warning("Redis subscribe failed: %s", type(exc).__name__)
                await asyncio.sleep(3)

    def receive(self, data: str) -> None:
        try:
            event = json.loads(data)
            if event["from"] == self.id:
                return  # already delivered here
            if "message" in event:
                self.hub.broadcast(event["match"], event["message"])
            else:
                self.hub.notify()
        except (ValueError, KeyError, TypeError):
            log.warning("Ignored a malformed cluster event")

    async def _send(self, event: dict) -> None:
        try:
            listeners = await self.redis.publish(CHANNEL, json.dumps({**event, "from": self.id}))
            self._alone_until = time.monotonic() + ALONE_SECONDS if listeners <= 1 else 0.0
        except Exception as exc:
            log.warning("Redis publish failed: %s", type(exc).__name__)

    def _publish(self, event: dict) -> None:
        if self.redis:
            task = asyncio.create_task(self._send(event))
            self._sends.add(task)  # keep a reference until it finishes
            task.add_done_callback(self._sends.discard)

    def broadcast(self, match_id: str, message: dict) -> None:
        """Chat or commentary, from the event loop."""
        self.hub.broadcast(match_id, message)
        self._publish({"match": match_id, "message": message})

    def wake(self) -> None:
        """A ball was saved. Safe to call from any thread."""
        self.hub.notify()
        if self._loop and time.monotonic() >= self._alone_until:
            self._loop.call_soon_threadsafe(self._publish, {})

    def broadcast_threadsafe(self, match_id: str, message: dict) -> None:
        if self._loop and self.redis:
            self._loop.call_soon_threadsafe(self.broadcast, match_id, message)
        else:
            self.hub.broadcast_threadsafe(match_id, message)


cluster = Cluster(hub)
