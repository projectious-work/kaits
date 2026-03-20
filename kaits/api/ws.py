"""WebSocket endpoint for the kaits API (BACK-070).

Maintains a set of connected clients and provides a broadcast function
for pushing events to all connected subscribers.
"""

import json
import logging
from typing import Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

router = APIRouter(tags=["websocket"])

# Set of currently connected WebSocket clients
_connected: set[WebSocket] = set()


async def broadcast(event_data: dict[str, Any]) -> None:
    """Send a JSON event to all connected WebSocket clients.

    Disconnected clients are silently removed from the connection set.

    Args:
        event_data: Dict to serialize and send as JSON to each client.
    """
    disconnected: set[WebSocket] = set()
    for ws in list(_connected):
        try:
            await ws.send_text(json.dumps(event_data))
        except Exception:
            disconnected.add(ws)
    _connected.difference_update(disconnected)
    if disconnected:
        logger.debug("Removed %d disconnected WebSocket clients", len(disconnected))


@router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket) -> None:
    """Accept WebSocket connections and keep them alive until disconnect."""
    await ws.accept()
    _connected.add(ws)
    logger.debug("WebSocket client connected; total=%d", len(_connected))
    try:
        await ws.send_text(json.dumps({"type": "connected", "message": "kaits WebSocket ready"}))
        while True:
            # Keep connection open; clients may send pings or messages
            data = await ws.receive_text()
            logger.debug("WebSocket received: %s", data)
    except WebSocketDisconnect:
        logger.debug("WebSocket client disconnected")
    finally:
        _connected.discard(ws)
