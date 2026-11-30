"""Phase 14 end-to-end HTTP + PostgreSQL coverage.

These tests exercise the seams that the demo narrative follows:
Builder (location config), Adapter (sensor read), Strategy (automation),
and Command + State (pump control). Every row is rolled back by the
shared ``db`` fixture in conftest.py.
"""

from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from infrastructure.persistence.models import (
    ActuatorStateRow,
    CommandLogRow,
    DeviceRow,
    LocationRow,
    ReadingRow,
    ZoneRow,
)


@pytest.fixture
def greenhouse(db):
    location = LocationRow(
        id=uuid4(),
        name="Phase 14 Test Greenhouse",
    )

    db.add(location)
    db.flush()

    zone = ZoneRow(
        id=uuid4(),
        location_id=location.id,
        name="Tomato Bench",
        moisture_threshold_low=0.30,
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
        display_name="Phase 14 Moisture Sensor",
        default_config={
            "protocol": "simulation",
            "unit": "vwc",
        },
        location_id=location.id,
        zone_id=zone.id,
        sampling_interval_seconds=300,
        tracking_enabled=True,
    )

    pump = DeviceRow(
        id=uuid4(),
        device_type="water_pump",
        role="actuator",
        device_family="simulation",
        display_name="Phase 14 Water Pump",
        default_config={"protocol": "simulation"},
        location_id=location.id,
        zone_id=zone.id,
        sampling_interval_seconds=300,
        tracking_enabled=True,
    )

    db.add_all([sensor, pump])
    db.flush()

    return location, zone, sensor, pump


def test_create_location_config_is_built_and_persisted(client, db):
    response = client.post(
        "/api/locations/config",
        json={
            "location_name": "Phase 14 Built Greenhouse",
            "zones": [
                {
                    "name": "Tomato Bench",
                    "moisture_threshold_low": 0.30,
                    "moisture_threshold_high": 0.70,
                    "schedule": {"watering_time": "07:00"},
                },
                {
                    "name": "Herb Bench",
                    "moisture_threshold_low": 0.25,
                    "moisture_threshold_high": 0.60,
                    "schedule": {},
                },
            ],
        },
    )

    assert response.status_code == 201

    body = response.json()
    location_id = UUID(body["location"]["id"])

    assert body["location"]["name"] == "Phase 14 Built Greenhouse"
    assert [zone["name"] for zone in body["zones"]] == [
        "Tomato Bench",
        "Herb Bench",
    ]

    saved = client.get(f"/api/locations/{location_id}/config")

    assert saved.status_code == 200

    saved_body = saved.json()

    assert saved_body["location"] == body["location"]
    # The repository returns zones ordered by name.
    assert [
        zone["name"] for zone in saved_body["zones"]
    ] == [
        "Herb Bench",
        "Tomato Bench",
    ]
    assert saved_body["zones"][1]["schedule"] == {
        "watering_time": "07:00",
    }

    db.expire_all()

    location = db.get(LocationRow, location_id)

    assert location is not None
    assert location.name == "Phase 14 Built Greenhouse"

    zones = db.scalars(
        select(ZoneRow)
        .where(ZoneRow.location_id == location_id)
        .order_by(ZoneRow.name)
    ).all()

    assert [zone.name for zone in zones] == [
        "Herb Bench",
        "Tomato Bench",
    ]
    assert zones[1].schedule == {"watering_time": "07:00"}


def test_create_location_config_rejects_invalid_thresholds(client):
    response = client.post(
        "/api/locations/config",
        json={
            "location_name": "Invalid Greenhouse",
            "zones": [
                {
                    "name": "Broken Bench",
                    "moisture_threshold_low": 0.80,
                    "moisture_threshold_high": 0.30,
                }
            ],
        },
    )

    assert response.status_code == 400
    assert "less than high" in response.json()["detail"]


def test_sensor_read_is_translated_and_persisted(
    client,
    db,
    greenhouse,
):
    _, _, sensor, _ = greenhouse

    response = client.post(f"/api/sensors/{sensor.id}/read")

    assert response.status_code == 200

    body = response.json()

    assert body["device_id"] == str(sensor.id)
    assert 0.2 <= body["value"] <= 0.6
    assert body["unit"] == "vwc"
    assert body["source"] == "simulation"

    db.expire_all()

    saved = db.scalars(
        select(ReadingRow).where(
            ReadingRow.device_id == sensor.id
        )
    ).all()

    assert len(saved) == 1
    assert float(saved[0].value) == pytest.approx(body["value"])
    assert saved[0].unit == "vwc"
    assert saved[0].source == "simulation"


def test_strategy_swap_changes_automation_recommendation(
    client,
    db,
    greenhouse,
):
    location, _, sensor, _ = greenhouse

    # 0.40 is above the conservative low threshold (0.30)
    # but below the aggressive trigger (0.50).
    db.add(
        ReadingRow(
            id=uuid4(),
            device_id=sensor.id,
            value=0.40,
            unit="vwc",
            source="manual",
            recorded_at=datetime.now(UTC),
        )
    )
    db.flush()

    aggressive = client.put(
        f"/api/locations/{location.id}/automation/strategy",
        json={"strategy_key": "aggressive"},
    )

    assert aggressive.status_code == 200
    assert aggressive.json()["strategy_key"] == "aggressive"

    evaluation = client.post(
        f"/api/locations/{location.id}/automation/evaluate"
    )

    assert evaluation.status_code == 200

    aggressive_body = evaluation.json()

    assert aggressive_body["strategy_key"] == "aggressive"
    assert aggressive_body["action"] == "irrigate"
    assert aggressive_body["zones"][0]["action"] == "irrigate"

    conservative = client.put(
        f"/api/locations/{location.id}/automation/strategy",
        json={"strategy_key": "conservative"},
    )

    assert conservative.status_code == 200

    evaluation = client.post(
        f"/api/locations/{location.id}/automation/evaluate"
    )

    assert evaluation.status_code == 200

    conservative_body = evaluation.json()

    assert conservative_body["strategy_key"] == "conservative"
    assert conservative_body["action"] == "wait"
    assert conservative_body["zones"][0]["action"] == "wait"


def test_command_start_and_stop_updates_state_and_log(
    client,
    db,
    greenhouse,
):
    _, _, _, pump = greenhouse

    start = client.post(
        "/api/commands",
        json={
            "command_type": "start_pump",
            "device_id": str(pump.id),
            "payload": {},
        },
    )

    assert start.status_code == 200
    assert start.json()["status"] == "success"

    db.expire_all()

    state = db.get(ActuatorStateRow, pump.id)

    assert state is not None
    assert state.state == "running"

    stop = client.post(
        "/api/commands",
        json={
            "command_type": "stop_pump",
            "device_id": str(pump.id),
        },
    )

    assert stop.status_code == 200
    assert stop.json()["status"] == "success"

    db.expire_all()

    state = db.get(ActuatorStateRow, pump.id)

    assert state is not None
    assert state.state == "idle"

    logs = db.scalars(
        select(CommandLogRow)
        .where(CommandLogRow.device_id == pump.id)
        .order_by(CommandLogRow.created_at)
    ).all()

    assert [log.status for log in logs] == [
        "success",
        "success",
    ]
