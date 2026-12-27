import asyncio
import json

from app.cluster import LEADER, RENEW, Cluster


class FakeHub:
    def __init__(self):
        self.sent, self.wakes = [], 0

    def broadcast(self, match_id, message):
        self.sent.append((match_id, message))

    def notify(self):
        self.wakes += 1


class FakeRedis:
    def __init__(self):
        self.keys, self.published = {}, []

    async def eval(self, script, _, key, owner, *args):
        mine = self.keys.get(key) == owner
        if mine and script != RENEW:
            del self.keys[key]
        return int(mine)

    async def set(self, key, value, nx=False, ex=None):
        if nx and key in self.keys:
            return None
        self.keys[key] = value
        return True

    async def exists(self, key):
        return int(key in self.keys)

    async def publish(self, channel, data):
        self.published.append(data)
        return 2


def member(redis, watching=False):
    instance = Cluster(FakeHub())
    instance.redis, instance.is_leader = redis, False
    instance._watched = lambda: watching
    return instance


def test_only_one_instance_leads_and_the_other_takes_over():
    async def run():
        redis = FakeRedis()
        first, second = member(redis), member(redis, watching=True)
        await first.elect()
        await second.elect()
        assert first.is_leader and not second.is_leader
        await first.elect()
        assert first.is_leader and first.remote_watched  # the follower has fans
        del redis.keys[LEADER]  # the leader died and its lock expired
        await second.elect()
        assert second.is_leader

    asyncio.run(run())


def test_events_reach_the_other_instance_once():
    async def run():
        redis = FakeRedis()
        first, second = member(redis), member(redis)
        first.broadcast("demo", {"type": "chat", "text": "hi"})
        await asyncio.sleep(0)
        [data] = redis.published
        first.receive(data)   # its own echo is ignored
        second.receive(data)
        second.receive(json.dumps({"from": "someone"}))  # a ball wake-up
        assert len(first.hub.sent) == len(second.hub.sent) == 1
        assert second.hub.wakes == 1

    asyncio.run(run())


def test_redis_outage_never_stops_the_match():
    class Broken:
        async def eval(self, *args):
            raise ConnectionError

    async def run():
        instance = member(Broken())
        await instance.elect()
        assert instance.is_leader

    asyncio.run(run())
