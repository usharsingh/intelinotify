"""WebSocket manager for real-time updates."""
import json
import logging
from typing import Set
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

router = APIRouter(tags=["websocket"])


class ConnectionManager:
    """Manages active WebSocket connections."""

    def __init__(self):
        self.active: Set[WebSocket] = set()

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.add(ws)
        logger.info(f"WebSocket connected. Total: {len(self.active)}")

    def disconnect(self, ws: WebSocket):
        self.active.discard(ws)
        logger.info(f"WebSocket disconnected. Total: {len(self.active)}")

    async def broadcast(self, event: str, data: dict):
        """Broadcast a typed event to all connected clients."""
        message = json.dumps({"event": event, "data": data})
        dead = set()
        for ws in self.active:
            try:
                await ws.send_text(message)
            except Exception:
                dead.add(ws)
        for ws in dead:
            self.active.discard(ws)


# Singleton used across the app
manager = ConnectionManager()


@router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await manager.connect(ws)
    try:
        # Send initial connection confirmation
        await ws.send_text(json.dumps({"event": "connected", "data": {"message": "Connected to IntelliNotify"}}))
        # Keep alive — just wait for disconnect
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(ws)
