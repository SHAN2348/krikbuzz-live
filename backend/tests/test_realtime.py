"""Hub tests with an in-memory ball store: fast, and race conditions can be forced."""
import asyncio
import json
import time
from contextlib import asynccontextmanager

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.realtime import Hub
from app.routes import ws


class Store:
    def __init__(self, count=0):
        self.balls = {"demo": [], "other": []}
        for _ in range(count):
            self.bowl()

    def bowl(self, match_id="demo"):
        balls = self.balls[match_id]
        balls.append({"type": "ball", "seq": len(balls) + 1, "matchId": match_id})

    def since(self, match_id, seq):
        return [b for b in self.balls[match_id] if b["seq"] > seq]

    def last(self, match_id):
        return len(self.balls[match_id]) if match_id in self.balls else None


class Fan:
    def __init__(self):
        self.seqs = []

    async def send(self, text):
        self.seqs.append(json.loads(text)["seq"])


def run(store, scenario, **options):
    async def main():
        hub = Hub(store.since, store.last, poll_seconds=0.01, **options)
        hub.start()
        try:
            await asyncio.wait_for(scenario(hub), 5)
        finally:
            await hub.stop()
    asyncio.run(main())


async def settle():
    await asyncio.sleep(0.1)


def join(hub, fan, since=None, match_id="demo"):
    return asyncio.create_task(hub.stream(match_id, since, fan.send))


def test_many_fans_get_every_live_ball():
    store = Store(3)

    async def scenario(hub):
        fans = [Fan() for _ in range(50)]
        tasks = [join(hub, f) for f in fans]
        await settle()
        for _ in range(5):
            store.bowl()
            hub.notify()
        await settle()
        assert all(f.seqs == [4, 5, 6, 7, 8] for f in fans)
        [t.cancel() for t in tasks]

    run(store, scenario)


def test_reconnect_gets_missed_balls_in_order():
    store = Store(2)

    async def scenario(hub):
        fan = Fan()
        task = join(hub, fan, since=0)
        await settle()
        task.cancel()
        await settle()
        for _ in range(6):
            store.bowl()
        again = Fan()
        task = join(hub, again, since=fan.seqs[-1])
        await settle()
        store.bowl()
        await settle()
        assert again.seqs == list(range(3, 10))
        task.cancel()

    run(store, scenario)


def test_balls_bowled_during_replay_are_neither_lost_nor_repeated():
    store = Store(20)

    async def scenario(hub):
        fan = Fan()

        async def slow_send(text):
            await fan.send(text)
            if len(fan.seqs) <= 5:  # new balls arrive while the replay is running
                store.bowl()
                hub.notify()
            await asyncio.sleep(0.005)

        task = asyncio.create_task(hub.stream("demo", 0, slow_send))
        await asyncio.sleep(0.5)
        assert fan.seqs == list(range(1, 26))
        task.cancel()

    run(store, scenario)


def test_matches_are_isolated_and_unknown_rejected():
    store = Store()

    async def scenario(hub):
        fan = Fan()
        task = join(hub, fan, match_id="other")
        await settle()
        store.bowl("demo")
        await settle()
        assert fan.seqs == []
        with pytest.raises(LookupError):
            await hub.stream("nope", None, fan.send)
        task.cancel()

    run(store, scenario)


def test_slow_fan_is_dropped_without_delaying_others():
    store = Store()

    async def scenario(hub):
        fast = Fan()
        stuck = asyncio.Event()

        async def never_finishes(text):
            await stuck.wait()

        slow = asyncio.create_task(hub.stream("demo", None, never_finishes))
        ok = join(hub, fast)
        await settle()
        for _ in range(12):
            store.bowl()
            await asyncio.sleep(0.02)
        assert fast.seqs == list(range(1, 13))
        assert len(hub.rooms["demo"]) == 1
        stuck.set()
        await asyncio.wait_for(slow, 1)  # its stream ends, so the socket is closed
        ok.cancel()

    run(store, scenario, queue_size=5)


def test_websocket_route(monkeypatch):
    store = Store(3)
    hub = Hub(store.since, store.last, poll_seconds=0.01)
    monkeypatch.setattr(ws, "hub", hub)

    @asynccontextmanager
    async def lifespan(_):
        hub.start()
        yield
        await hub.stop()

    app = FastAPI(lifespan=lifespan)
    app.include_router(ws.router)
    with TestClient(app) as client:
        with client.websocket_connect("/ws?matchId=demo&since=1") as socket:
            assert [socket.receive_json()["seq"] for _ in range(2)] == [2, 3]
            store.bowl()
            assert socket.receive_json()["seq"] == 4
        with client.websocket_connect("/ws?matchId=nope") as socket:
            with pytest.raises(WebSocketDisconnect) as closed:
                socket.receive_json()
            assert closed.value.code == 1008


def test_fifty_joins_need_only_one_database_query():
    store = Store(3)
    calls = []

    def slow_last(match_id):  # a distant database
        calls.append(1)
        time.sleep(0.2)
        return store.last(match_id)

    async def main():
        hub = Hub(store.since, slow_last, poll_seconds=0.01)
        hub.start()
        fans = [Fan() for _ in range(50)]
        tasks = [join(hub, f) for f in fans]
        await asyncio.sleep(0.5)
        assert len(hub.rooms["demo"]) == 50 and len(calls) == 1
        store.bowl()
        await asyncio.sleep(0.1)
        assert all(f.seqs == [4] for f in fans)
        [t.cancel() for t in tasks]
        await hub.stop()

    asyncio.run(main())
