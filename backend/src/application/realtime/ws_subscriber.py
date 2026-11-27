import asyncio
from uuid import UUID

from application.realtime.connection_manager import (
    ConnectionManager,
    connection_manager,
)
from domain.events.bus import EventBus
from domain.events.events import (
    ActuatorStateChanged,
    AlertCreated,
    ReadingCreated,
)


def _uuid(value: UUID | None) -> str | None:
    return str(value) if value is not None else None


class WebSocketSubscriber:
    """
    Observer that forwards domain events to WebSocket clients.

    The business rules stay in the Phase 11 subscribers; this class only
    translates events that already happened into the realtime envelope.
    """

    def __init__(self, manager: ConnectionManager) -> None:
        self._manager = manager
        self._loop: asyncio.AbstractEventLoop | None = None

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        """Remember the server loop so request threads can schedule sends."""
        self._loop = loop

    def register(self, bus: EventBus) -> None:
        bus.subscribe(ReadingCreated, self.on_reading_created)
        bus.subscribe(
            ActuatorStateChanged,
            self.on_actuator_state_changed,
        )
        bus.subscribe(AlertCreated, self.on_alert_created)

    def on_reading_created(self, event: ReadingCreated) -> None:
        self._broadcast(
            event.wire_type,
            {
                "device_id": _uuid(event.device_id),
                "location_id": _uuid(event.location_id),
                "zone_id": _uuid(event.zone_id),
                "value": event.value,
                "unit": event.unit,
                "source": event.source,
                "recorded_at": event.recorded_at.isoformat(),
            },
        )

    def on_actuator_state_changed(
        self,
        event: ActuatorStateChanged,
    ) -> None:
        self._broadcast(
            event.wire_type,
            {
                "device_id": _uuid(event.device_id),
                "location_id": _uuid(event.location_id),
                "zone_id": _uuid(event.zone_id),
                "state": event.state,
            },
        )

    def on_alert_created(self, event: AlertCreated) -> None:
        self._broadcast(
            event.wire_type,
            {
                "id": _uuid(event.id),
                "location_id": _uuid(event.location_id),
                "zone_id": _uuid(event.zone_id),
                "device_id": _uuid(event.device_id),
                "severity": event.severity,
                "message": event.message,
                "event_type": event.source_event_type,
                "status": event.status,
                "created_at": event.created_at.isoformat(),
            },
        )

    def _broadcast(
        self,
        event_type: str,
        payload: dict[str, object],
    ) -> None:
        loop = self._loop

        if (
            loop is None
            or loop.is_closed()
            or not self._manager.has_connections
        ):
            return

        try:
            asyncio.run_coroutine_threadsafe(
                self._manager.broadcast(
                    {
                        "type": event_type,
                        "payload": payload,
                    }
                ),
                loop,
            )
        except RuntimeError:
            # The server loop is shutting down.
            return


websocket_subscriber = WebSocketSubscriber(connection_manager)
