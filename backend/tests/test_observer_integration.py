
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from application.alerts.wiring import build_event_bus
from application.readings.service import ReadingIngest
from domain.events.bus import EventBus
from domain.events.events import CommandFailed, ReadingCreated
from domain.sensors.reading import Reading
from infrastructure.persistence.models import (
    ActuatorStateRow,
    AlertRow,
    DeviceRow,
    LocationRow,
    ZoneRow,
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


@pytest.fixture
def pump_id(db):
    device = DeviceRow(
        id=uuid4(),
        device_type="water_pump",
        role="actuator",
        device_family="simulation",
        display_name="Observer Test Pump",
        default_config={"protocol": "simulation"},
    )

    db.add(device)
    db.flush()
    return device.id


@pytest.fixture
def greenhouse(db):
    location = LocationRow(
        id=uuid4(),
        name="Observer Test Greenhouse",
    )

    db.add(location)
    db.flush()

    zone = ZoneRow(
        id=uuid4(),
        location_id=location.id,
        name="Bench 1",
        moisture_threshold_low=0.20,
        moisture_threshold_high=0.70,
        schedule={},
    )

    db.add(zone)
    db.flush()

    sensor = DeviceRow(
        id=uuid4(),
        device_type="moisture_sensor",
        role="sensor",
        device_family="simulation",
        display_name="Observer Test Moisture Sensor",
        default_config={"protocol": "simulation"},
        location_id=location.id,
        zone_id=zone.id,
        tracking_enabled=True,
    )

    db.add(sensor)
    db.flush()

    return location, zone, sensor


# ---------------------------------------------------------
# Test 1: EventBus publishes to subscribers in order.
# ---------------------------------------------------------

def test_event_bus_subscription_order():
    bus = EventBus()
    received = []

    bus.subscribe(
        CommandFailed,
        lambda event: received.append("first"),
    )

    bus.subscribe(
        CommandFailed,
        lambda event: received.append("second"),
    )

    bus.publish(
        CommandFailed(
            device_id=None,
            location_id=None,
            zone_id=None,
            message="Test failure",
        )
    )

    assert received == ["first", "second"]


# ---------------------------------------------------------
# Test 2: Subscriber saves an alert.
# ---------------------------------------------------------

def test_alert_subscriber_saves_command_failure(db):
    bus = build_event_bus(db)
    message = "Observer subscriber test"

    bus.publish(
        CommandFailed(
            device_id=None,
            location_id=None,
            zone_id=None,
            message=message,
        )
    )

    alert = db.scalar(
        select(AlertRow).where(AlertRow.message == message)
    )

    assert alert is not None
    assert alert.event_type == "command.failed"
    assert alert.severity == "warning"
    assert alert.status == "active"
    assert alert.location_id is None
    assert alert.zone_id is None


# ---------------------------------------------------------
# Tests 3-4: Tracking on publishes, tracking off does not.
# The fake repository confirms that the reading was saved.
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "tracking_enabled, expected_events",
    [
        (True, 1),
        (False, 0),
    ],
)
def test_reading_ingest_respects_tracking(
    tracking_enabled,
    expected_events,
):
    device_id = uuid4()

    device = SimpleNamespace(
        id=device_id,
        role="sensor",
        tracking_enabled=tracking_enabled,
        location_id=None,
        zone_id=None,
    )

    class FakeDeviceRepository:
        def get_device(self, requested_id):
            assert requested_id == device_id
            return device

    class FakeReadingRepository:
        def __init__(self):
            self.saved = []

        def add(self, reading):
            self.saved.append(reading)
            return reading

    readings = FakeReadingRepository()
    bus = EventBus()
    received = []

    bus.subscribe(
        ReadingCreated,
        lambda event: received.append(event),
    )

    ingest = ReadingIngest(
        FakeDeviceRepository(),
        readings,
        event_bus=bus,
    )

    reading = Reading(
        device_id=device_id,
        value=0.10,
        unit="vwc",
        source="mqtt",
        recorded_at=datetime.now(timezone.utc),
    )

    result = ingest.record_translated(reading)

    assert result.value == 0.10

    # Even with tracking off, the reading must be stored.
    assert len(readings.saved) == 1
    assert len(received) == expected_events

    if tracking_enabled:
        assert received[0].device_id == device_id
        assert received[0].source == "mqtt"


# ---------------------------------------------------------
# Test 5: Moisture below the zone limit creates an alert.
# ---------------------------------------------------------

def test_low_moisture_creates_alert_and_api_filters(
    db,
    client,
    greenhouse,
):
    location, zone, sensor = greenhouse
    bus = build_event_bus(db)

    bus.publish(
        ReadingCreated(
            device_id=sensor.id,
            location_id=location.id,
            zone_id=zone.id,
            value=0.10,
            unit="vwc",
            source="simulation",
            recorded_at=datetime.now(timezone.utc),
        )
    )

    alerts = db.scalars(
        select(AlertRow).where(
            AlertRow.device_id == sensor.id
        )
    ).all()

    assert len(alerts) == 1

    alert = alerts[0]
    assert alert.event_type == "threshold.crossed"
    assert alert.severity == "warning"
    assert alert.message == "Moisture below zone low"
    assert alert.location_id == location.id
    assert alert.zone_id == zone.id

    response = client.get(
        "/api/alerts",
        params={"zone_id": str(zone.id)},
    )

    assert response.status_code == 200

    ids = [item["id"] for item in response.json()]
    assert str(alert.id) in ids

    # A different zone must not return the same alert.
    other_response = client.get(
        "/api/alerts",
        params={"zone_id": str(uuid4())},
    )

    assert other_response.status_code == 200
    assert other_response.json() == []


# ---------------------------------------------------------
# Test 6: Exactly at the low threshold is not an alert.
# ---------------------------------------------------------

def test_moisture_equal_to_low_does_not_alert(
    db,
    greenhouse,
):
    location, zone, sensor = greenhouse
    bus = build_event_bus(db)

    bus.publish(
        ReadingCreated(
            device_id=sensor.id,
            location_id=location.id,
            zone_id=zone.id,
            value=0.20,
            unit="vwc",
            source="simulation",
            recorded_at=datetime.now(timezone.utc),
        )
    )

    alerts = db.scalars(
        select(AlertRow).where(
            AlertRow.device_id == sensor.id
        )
    ).all()

    assert len(alerts) == 0


# ---------------------------------------------------------
# Test 7: An unassigned reading creates no threshold alert.
# ---------------------------------------------------------

def test_unassigned_reading_creates_no_threshold_alert(db):
    bus = build_event_bus(db)
    device_id = uuid4()

    bus.publish(
        ReadingCreated(
            device_id=device_id,
            location_id=None,
            zone_id=None,
            value=0.10,
            unit="vwc",
            source="simulation",
            recorded_at=datetime.now(timezone.utc),
        )
    )

    alerts = db.scalars(
        select(AlertRow).where(
            AlertRow.device_id == device_id
        )
    ).all()

    assert len(alerts) == 0


# ---------------------------------------------------------
# Test 8: A failed command creates an Observer alert.
# ---------------------------------------------------------

def test_failed_command_creates_alert(
    client,
    db,
    pump_id,
):
    db.add(
        ActuatorStateRow(
            device_id=pump_id,
            state="running",
            updated_at=(
                datetime.now(timezone.utc)
                - timedelta(minutes=31)
            ),
        )
    )
    db.flush()

    response = client.post(
        "/api/commands",
        json={
            "command_type": "stop_pump",
            "device_id": str(pump_id),
        },
    )

    assert response.status_code == 200
    assert response.json()["status"] == "failed"

    db.expire_all()

    alerts = db.scalars(
        select(AlertRow).where(
            AlertRow.device_id == pump_id
        )
    ).all()

    assert len(alerts) == 1
    assert alerts[0].event_type == "command.failed"
    assert alerts[0].severity == "warning"
    assert alerts[0].message == "Max run time exceeded"
    assert alerts[0].location_id is None
    assert alerts[0].zone_id is None


# ---------------------------------------------------------
# Test 9: Entering error creates a critical alert.
# ---------------------------------------------------------

def test_error_transition_creates_critical_alert(
    client,
    db,
    pump_id,
):
    response = client.post(
        f"/api/devices/{pump_id}/transition",
        json={"target": "error"},
    )

    assert response.status_code == 200
    assert response.json()["state"] == "error"

    db.expire_all()

    alerts = db.scalars(
        select(AlertRow).where(
            AlertRow.device_id == pump_id
        )
    ).all()

    assert len(alerts) == 1
    assert alerts[0].event_type == "state.changed"
    assert alerts[0].severity == "critical"
    assert alerts[0].message == "Actuator entered error"


# ---------------------------------------------------------
# Test 10: An illegal transition creates no alert.
# ---------------------------------------------------------

def test_illegal_transition_does_not_create_alert(
    client,
    db,
    pump_id,
):
    response = client.post(
        f"/api/devices/{pump_id}/transition",
        json={"target": "idle"},
    )

    assert response.status_code == 409

    alerts = db.scalars(
        select(AlertRow).where(
            AlertRow.device_id == pump_id
        )
    ).all()

    assert len(alerts) == 0


# ---------------------------------------------------------
# Test 11: A rejected command creates no failure alert.
# ---------------------------------------------------------

def test_rejected_command_does_not_create_alert(
    client,
    db,
    pump_id,
):
    response = client.post(
        "/api/commands",
        json={
            "command_type": "stop_pump",
            "device_id": str(pump_id),
        },
    )

    assert response.status_code == 409
    assert response.json()["status"] == "rejected"

    alerts = db.scalars(
        select(AlertRow).where(
            AlertRow.device_id == pump_id
        )
    ).all()

    assert len(alerts) == 0


# ---------------------------------------------------------
# Test 12: Invalid alert filters are rejected.
# ---------------------------------------------------------

def test_alert_api_rejects_invalid_filters(client):
    invalid_status = client.get(
        "/api/alerts",
        params={"status": "unknown"},
    )

    assert invalid_status.status_code == 400

    invalid_limit = client.get(
        "/api/alerts",
        params={"limit": 0},
    )

    assert invalid_limit.status_code == 422
