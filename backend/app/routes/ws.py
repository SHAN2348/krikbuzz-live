import asyncio

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.realtime import hub

router = APIRouter()


async def wait_for_disconnect(websocket: WebSocket) -> None:
    try:
        while (await websocket.receive())["type"] != "websocket.disconnect":
            pass  # fans only listen; incoming messages are ignored
    except WebSocketDisconnect:
        pass


@router.websocket("/ws")
async def match_socket(websocket: WebSocket, match_id: str = Query("", alias="matchId"),
                       since: int | None = Query(None, ge=0)) -> None:
    await websocket.accept()
    sender = asyncio.create_task(hub.stream(match_id, since, websocket.send_text))
    receiver = asyncio.create_task(wait_for_disconnect(websocket))
    try:
        done, _ = await asyncio.wait({sender, receiver}, return_when=asyncio.FIRST_COMPLETED)
    finally:  # also runs if this handler itself is cancelled
        sender.cancel()
        receiver.cancel()
        # wait(), not gather(): it keeps our own cancellation intact
        await asyncio.wait({sender, receiver})
    error = sender.exception() if sender in done else None  # always collect it
    if receiver in done:
        return  # the fan has gone
    if isinstance(error, LookupError):
        await websocket.close(1008, "match not found")
    elif error is None:
        await websocket.close(1013, "too slow, reconnect with since")
    elif not isinstance(error, (WebSocketDisconnect, RuntimeError)):
        await websocket.close(1011, "server error")
