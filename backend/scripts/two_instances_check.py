"""Are two running instances acting as one?  Both need the same REDIS_URL and database.

Usage: python scripts/two_instances_check.py http://localhost:8000 http://localhost:8001
Signs up a throwaway fan and posts one chat message.
"""
import asyncio
import json
import sys
import time
import uuid

import httpx2
from websockets.asyncio.client import connect

A, B = (url.rstrip("/") for url in (sys.argv[1:3] if len(sys.argv) > 2 else
                                    ("http://localhost:8000", "http://localhost:8001")))
TEXT = "What a match this is!"


async def listen(socket, seconds, balls, chats):
    end = time.monotonic() + seconds
    while (left := end - time.monotonic()) > 0:
        try:
            message = json.loads(await asyncio.wait_for(socket.recv(), left))
        except TimeoutError:
            break
        if message["type"] == "ball":
            balls[message["seq"]] = time.monotonic()
        elif message["type"] == "chat" and message["text"] == TEXT:
            chats.append(time.monotonic())


async def main():
    async with httpx2.AsyncClient(timeout=90) as http:
        fan = {"email": f"check-{uuid.uuid4().hex[:8]}@example.com",
               "password": uuid.uuid4().hex, "name": "Two Instance Check"}
        token = (await http.post(f"{A}/api/auth/signup", json=fan)).json()["token"]
        async with (connect(A.replace("http", "ws", 1) + "/ws?matchId=demo") as on_a,
                    connect(B.replace("http", "ws", 1) + "/ws?matchId=demo") as on_b):
            balls_a, balls_b, chats_a, chats_b = {}, {}, [], []
            listening = asyncio.gather(listen(on_a, 30, balls_a, chats_a),
                                       listen(on_b, 30, balls_b, chats_b))
            await asyncio.sleep(12)
            posted = await http.post(f"{A}/api/matches/demo/chat", json={"text": TEXT},
                                     headers={"Authorization": f"Bearer {token}"})
            await listening
    shared = sorted(set(balls_a) & set(balls_b))[1:-1]
    if len(shared) < 2:
        sys.exit("FAIL: the two instances did not send the same balls")
    gap = (balls_a[shared[-1]] - balls_a[shared[0]]) / (shared[-1] - shared[0])
    apart = max(abs(balls_a[s] - balls_b[s]) for s in shared) * 1000
    print(f"balls seen on both: {len(shared)}")
    print(f"average time between balls: {gap:.2f} s (one simulator: close to 2.5)")
    print(f"furthest apart between instances: {apart:.0f} ms (must be under 1000)")
    print(f"chat sent to A: status {posted.status_code}, "
          f"received on A {len(chats_a)} time(s), on B {len(chats_b)} time(s)")
    ok = gap > 2 and apart < 1000 and len(chats_a) == len(chats_b) == 1
    print("PASS" if ok else "FAIL")


asyncio.run(main())
