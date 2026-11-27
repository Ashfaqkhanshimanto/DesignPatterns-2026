
from sqlalchemy.orm import Session

from application.alerts.subscribers import (
    AlertPersistenceSubscriber,
    MoistureThresholdSubscriber,
)
from application.realtime.ws_subscriber import websocket_subscriber
from domain.events.bus import EventBus


def build_event_bus(db: Session) -> EventBus:
    """
    Create an EventBus with the Phase 11 subscribers.

    The subscribers use the same database session
    as the current request or sampler operation.
    """

    bus = EventBus()

    # Checks moisture readings against zone thresholds.
    MoistureThresholdSubscriber(db, bus)

    # Saves threshold, command failure, and error alerts.
    AlertPersistenceSubscriber(db, bus)

    # Phase 12: forward the same events to dashboard WebSocket clients.
    websocket_subscriber.register(bus)

    return bus
