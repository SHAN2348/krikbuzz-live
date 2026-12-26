"""50 fans against a running server.  Usage: python scripts/ws_check.py [base_url]"""
import asyncio
import json
import sys
import time

from websockets.asyncio.client import connect

BASE = (sys.argv[1] if len(sys.argv) > 1 else "ws://localhost:8000").replace("http", "ws", 1).rstrip("/")
FANS, SECONDS = 50, 30


def socket_url(since=None):
    return f"{BASE}/ws?matchId=demo" + ("" if since is None else f"&since={since}")


async def listen(socket, seconds):
    got = []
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
    started = time.monotonic()
    sockets = await asyncio.gather(*[connect(socket_url(), open_timeout=90) for _ in range(FANS)])
    print(f"{FANS} fans connected in {time.monotonic() - started:.1f} s")
    results = await asyncio.gather(*[listen(s, SECONDS) for s in sockets])
    await asyncio.gather(*[s.close() for s in sockets])

    arrivals = {}
    for got in results:
        for seq, at in got:
            arrivals.setdefault(seq, []).append(at)
    seqs = sorted(arrivals)
    inner = seqs[1:-1]  # balls at the edges of the window may be cut off
    full = [s for s in inner if len(arrivals[s]) == FANS]
    spread = max((max(arrivals[s]) - min(arrivals[s]) for s in full), default=0)
    print(f"balls that reached every fan: {len(full)} of {len(inner)}")
    if len(seqs) > 1:
        gap = (min(arrivals[seqs[-1]]) - min(arrivals[seqs[0]])) / (seqs[-1] - seqs[0])
        print(f"average time between balls: {gap:.2f} s (must be 3 or less)")
    print("no gaps or duplicates:", all(contiguous([s for s, _ in got]) for got in results))
    print(f"slowest fan behind the fastest: {spread * 1000:.0f} ms")

    last = results[0][-1][0]
    print(f"disconnected at seq {last}; waiting 10 s ...")
    await asyncio.sleep(10)
    async with connect(socket_url(last), open_timeout=90) as socket:
        replay = [s for s, _ in await listen(socket, 8)]
    print("replay starts at next seq:", replay[:1] == [last + 1],
          "| in order, none missing:", contiguous(replay), "| balls:", len(replay))


asyncio.run(main())
