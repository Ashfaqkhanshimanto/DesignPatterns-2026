import asyncio
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from application.alerts.wiring import build_event_bus
from application.realtime.connection_manager import ConnectionManager
from application.realtime.ws_subscriber import WebSocketSubscriber
from domain.events.bus import EventBus
from domain.events.events import (
    ActuatorStateChanged,
    AlertCreated,
    CommandFailed,
    ReadingCreated,
)
from infrastructure.persistence.session import engine, get_db
from main import app


# ---------------------------------------------------------
# Test database: all changes are rolled back afterwards.
# ---------------------------------------------------------

@pytest.fixture
def db():
    with engine.connect() as connection:
        transaction = connection.begin()

        session = Session(
            bind=connection,
            join_transaction_mode="create_savepoint",
        )

        try:
            yield session
        finally:
            session.close()
            transaction.rollback()


@pytest.fixture
def client(db):
    previous_override = app.dependency_overrides.get(get_db)

    def test_get_db():
        yield db

    app.dependency_overrides[get_db] = test_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        if previous_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_override


# ---------------------------------------------------------
# A fake hub records the JSON that would be sent to browsers.
# ---------------------------------------------------------

class FakeManager:
    def __init__(self) -> None:
        self.messages: list[dict] = []

    @property
    def has_connections(self) -> bool:
        return True

    async def broadcast(self, message: dict) -> None:
        self.messages.append(message)


def test_subscriber_forwards_reading_and_state_events():
    async def run() -> list[dict]:
        manager = FakeManager()
        subscriber = WebSocketSubscriber(manager)
        subscriber.bind_loop(asyncio.get_running_loop())

        bus = EventBus()
        subscriber.register(bus)

        device_id = uuid4()

        bus.publish(
            ReadingCreated(
                device_id=device_id,
                location_id=None,
                zone_id=None,
                value=0.45,
                unit="vwc",
                source="simulation",
                recorded_at=datetime.now(timezone.utc),
            )
        )

        bus.publish(
            ActuatorStateChanged(
                device_id=device_id,
                location_id=None,
                zone_id=None,
                state="running",
            )
        )

        # Let the scheduled broadcasts run.
        await asyncio.sleep(0)

        return manager.messages

    messages = asyncio.run(run())

    assert [message["type"] for message in messages] == [
        "reading.created",
        "actuator.state_changed",
    ]
    assert messages[0]["payload"]["device_id"] is not None
    assert messages[0]["payload"]["value"] == 0.45
    assert messages[1]["payload"]["state"] == "running"


def test_subscriber_forwards_alert_created():
    alert_id = uuid4()
    created_at = datetime.now(timezone.utc)

    async def run() -> dict:
        manager = FakeManager()
        subscriber = WebSocketSubscriber(manager)
        subscriber.bind_loop(asyncio.get_running_loop())

        bus = EventBus()
        subscriber.register(bus)

        bus.publish(
            AlertCreated(
                id=alert_id,
                location_id=None,
                zone_id=None,
                device_id=None,
                severity="critical",
                message="Realtime subscriber test",
                source_event_type="state.changed",
                status="active",
                created_at=created_at,
            )
        )

        # Let the broadcast task scheduled on the loop run.
        await asyncio.sleep(0.01)

        return manager.messages[-1]

    message = asyncio.run(run())

    assert message["type"] == "alert.created"
    assert message["payload"]["id"] == str(alert_id)
    assert message["payload"]["severity"] == "critical"
    assert message["payload"]["message"] == "Realtime subscriber test"
    assert message["payload"]["event_type"] == "state.changed"
    assert message["payload"]["status"] == "active"


def test_connection_manager_drops_clients_that_fail_to_send():
    async def run() -> tuple[int, list[dict]]:
        manager = ConnectionManager()

        class GoodSocket:
            def __init__(self) -> None:
                self.sent: list[dict] = []

            async def accept(self) -> None:
                pass

            async def send_json(self, message: dict) -> None:
                self.sent.append(message)

        class BadSocket:
            async def accept(self) -> None:
                pass

            async def send_json(self, message: dict) -> None:
                raise RuntimeError("closed")

        good = GoodSocket()
        bad = BadSocket()

        await manager.connect(good)
        await manager.connect(bad)
        await manager.broadcast({"type": "alert.created", "payload": {}})

        return len(manager._clients), good.sent

    remaining, sent = asyncio.run(run())

    assert remaining == 1
    assert sent[0]["type"] == "alert.created"


# ---------------------------------------------------------
# End-to-end: the endpoint pushes an alert over /api/ws.
# ---------------------------------------------------------

def test_websocket_receives_alert_created(client, db):
    with client.websocket_connect("/api/ws") as websocket:
        bus = build_event_bus(db)
        message = "WebSocket endpoint test"

        bus.publish(
            CommandFailed(
                device_id=None,
                location_id=None,
                zone_id=None,
                message=message,
            )
        )

        # The sampler may emit unrelated readings; wait for ours.
        for _ in range(20):
            pushed = websocket.receive_json()

            if (
                pushed.get("type") == "alert.created"
                and pushed["payload"].get("message") == message
            ):
                break
        else:
            raise AssertionError(
                "alert.created was not pushed over the WebSocket"
            )

    assert pushed["payload"]["severity"] == "warning"
    assert pushed["payload"]["status"] == "active"
