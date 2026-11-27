import asyncio

from fastapi import WebSocket


class ConnectionManager:
    """Tracks open dashboard WebSocket clients and broadcasts JSON."""

    def __init__(self) -> None:
        self._clients: set[WebSocket] = set()
        self._lock: asyncio.Lock | None = None
        self._lock_loop: asyncio.AbstractEventLoop | None = None

    @property
    def has_connections(self) -> bool:
        return bool(self._clients)

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self._clients.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self._clients.discard(websocket)

    def _lock_for_current_loop(self) -> asyncio.Lock:
        # The app normally has one loop; tests create a new one per client.
        loop = asyncio.get_running_loop()

        if self._lock is None or self._lock_loop is not loop:
            self._lock = asyncio.Lock()
            self._lock_loop = loop

        return self._lock

    async def broadcast(self, message: dict) -> None:
        if not self._clients:
            return

        # A send can fail when a browser tab closes between broadcasts.
        stale: list[WebSocket] = []

        async with self._lock_for_current_loop():
            for websocket in list(self._clients):
                try:
                    await websocket.send_json(message)
                except Exception:
                    stale.append(websocket)

            for websocket in stale:
                self._clients.discard(websocket)


connection_manager = ConnectionManager()
