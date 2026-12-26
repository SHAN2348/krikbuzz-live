"""50 fans against a running server.  Usage: python scripts/ws_check.py [base_url]"""
import asyncio
import json
import sys
import time

from websockets.asyncio.client import connect

BASE = (sys.argv[1] if len(sys.argv) > 1 else "ws://localhost:8000").replace("http", "ws", 1)
FANS, SECONDS = 50, 30


async def fan(seconds, since=None):
    url = f"{BASE}/ws?matchId=demo" + ("" if since is None else f"&since={since}")
    got = []
    async with connect(url, open_timeout=60) as socket:
        end = time.monotonic() + seconds
        while (left := end - time.monotonic()) > 0:
            try:
                message = json.loads(await asyncio.wait_for(socket.recv(), left))
            except TimeoutError:
                break
            if message["type"] == "ball":
                got.append((message["seq"], time.monotonic()))
    return got


def contiguous(seqs):
    return bool(seqs) and seqs == list(range(seqs[0], seqs[0] + len(seqs)))


async def main():
    results = await asyncio.gather(*[fan(SECONDS) for _ in range(FANS)])
    arrivals = {}
    for got in results:
        for seq, at in got:
            arrivals.setdefault(seq, []).append(at)
    full = {s: t for s, t in arrivals.items() if len(t) == FANS}
    spread = max((max(t) - min(t) for t in full.values()), default=0)
    print(f"{FANS} fans, {len(arrivals)} balls seen, {len(full)} reached every fan")
    print("no gaps or duplicates:", all(contiguous([s for s, _ in got]) for got in results))
    print(f"slowest fan behind the fastest: {spread * 1000:.0f} ms")

    last = results[0][-1][0]
    print(f"disconnected at seq {last}; waiting 10 s ...")
    await asyncio.sleep(10)
    replay = [s for s, _ in await fan(8, since=last)]
    print("replay starts at next seq:", replay[:1] == [last + 1],
          "| in order, none missing:", contiguous(replay), "| balls:", len(replay))


asyncio.run(main())
