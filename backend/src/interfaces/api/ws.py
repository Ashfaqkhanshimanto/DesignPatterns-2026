from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from application.realtime.connection_manager import connection_manager


router = APIRouter(tags=["realtime"])


@router.websocket("/api/ws")
async def realtime_socket(websocket: WebSocket) -> None:
    await connection_manager.connect(websocket)

    try:
        # The browser sends a small heartbeat; reads also detect
        # disconnects so stale clients can be removed.
        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        pass

    finally:
        connection_manager.disconnect(websocket)
