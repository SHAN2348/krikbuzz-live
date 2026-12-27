"""Sliding-window limit. Shared through Redis when REDIS_URL is set, else in memory."""
import logging
import threading
import time
import uuid
from collections import defaultdict, deque
from functools import lru_cache

from app.config import get_settings

log = logging.getLogger("uvicorn.error")
# one atomic step, timed by the Redis clock so instances agree
SLIDING = """
local t = redis.call('time')
local now = t[1] * 1000 + math.floor(t[2] / 1000)
redis.call('zremrangebyscore', KEYS[1], 0, now - ARGV[1])
if redis.call('zcard', KEYS[1]) >= tonumber(ARGV[2]) then return 0 end
redis.call('zadd', KEYS[1], now, ARGV[3])
redis.call('pexpire', KEYS[1], ARGV[1])
return 1
"""


@lru_cache
def _redis(url: str):
    from redis import Redis
    return Redis.from_url(url, socket_timeout=1, socket_connect_timeout=2)


class RateLimiter:
    def __init__(self, limit: int = 5, window: float = 10.0, clock=time.monotonic,
                 name: str = "") -> None:
        self.limit, self.window, self.clock, self.name = limit, window, clock, name
        self._hits: dict[int, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: int) -> bool:
        url = get_settings().redis_url
        if url and self.name:
            try:
                return bool(_redis(url).eval(SLIDING, 1, f"krikbuzz:rate:{self.name}:{key}",
                                             int(self.window * 1000), self.limit,
                                             uuid.uuid4().hex))
            except Exception as exc:  # fall back to this instance's own count
                log.warning("Redis rate limit failed: %s", type(exc).__name__)
        with self._lock:  # simultaneous requests cannot both take the last slot
            now = self.clock()
            hits = self._hits[key]
            while hits and now - hits[0] >= self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                return False
            hits.append(now)
            return True
