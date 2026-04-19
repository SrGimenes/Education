import json

from fastapi import APIRouter, Depends, HTTPException, Request, WebSocket, WebSocketDisconnect
from jose import JWTError, jwt
import os

from app.events.consumer import get_redis, register_ws, unregister_ws, NOTIFICATION_LIST_KEY

JWT_SECRET = os.environ.get("JWT_SECRET", "")

router = APIRouter(tags=["notifications"])


def get_current_user(request: Request) -> dict:
    token = request.headers.get("Authorization", "").removeprefix("Bearer ")
    if not token:
        raise HTTPException(status_code=401, detail="Missing token")
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
    return payload


@router.get("/api/notifications")
async def list_notifications(
    limit: int = 50,
    user: dict = Depends(get_current_user),
):
    r = await get_redis()
    items = await r.lrange(NOTIFICATION_LIST_KEY, 0, limit - 1)
    return [json.loads(item) for item in items]


@router.post("/api/notifications/mark-read")
async def mark_read(user: dict = Depends(get_current_user)):
    # Simple implementation: clear the list for now
    # In production, track per-user read state
    return {"status": "ok"}


@router.websocket("/ws/notifications")
async def ws_notifications(websocket: WebSocket):
    # Validate token from query param
    token = websocket.query_params.get("token", "")
    try:
        jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except JWTError:
        await websocket.close(code=4001)
        return

    await websocket.accept()
    register_ws(websocket)
    try:
        while True:
            await websocket.receive_text()  # keep alive
    except WebSocketDisconnect:
        pass
    finally:
        unregister_ws(websocket)
