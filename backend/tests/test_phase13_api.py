from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi.testclient import TestClient

from domain.devices.entity import Device
from domain.sensors.reading import Reading
from infrastructure.persistence.alert_repository import AlertRepository
from infrastructure.persistence.device_repository import DeviceRepository
from infrastructure.persistence.models import AlertRow
from infrastructure.persistence.reading_repository import ReadingRepository
from infrastructure.persistence.session import get_db
from main import app


class FakeDb:
    pass


def override_get_db():
    yield FakeDb()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


def make_sensor() -> Device:
    return Device(
        id=uuid4(),
        device_type="moisture_sensor",
        role="sensor",
        device_family="simulation",
        display_name="Test Moisture Sensor",
        default_config={"protocol": "simulation", "unit": "vwc"},
    )


def make_alert(status: str = "active") -> AlertRow:
    alert = AlertRow(
        id=uuid4(),
        severity="warning",
        message="Moisture below zone low",
        event_type="threshold.crossed",
        status=status,
        location_id=None,
        zone_id=None,
        device_id=None,
    )
    alert.created_at = datetime.now(timezone.utc)

    return alert


def test_readings_range_passes_window_and_returns_oldest_first(
    monkeypatch,
):
    sensor = make_sensor()
    now = datetime.now(timezone.utc)
    captured: dict[str, object] = {}

    def fake_get_device(self, device_id):
        return sensor

    def fake_list_range(
        self,
        device_id,
        from_time=None,
        to_time=None,
        limit=500,
    ):
        captured.update(
            {
                "device_id": device_id,
                "from_time": from_time,
                "to_time": to_time,
                "limit": limit,
            }
        )

        return [
            Reading(
                device_id=device_id,
                value=21.5,
                unit="vwc",
                source="simulation",
                recorded_at=now - timedelta(minutes=10),
            ),
            Reading(
                device_id=device_id,
                value=25.0,
                unit="vwc",
                source="simulation",
                recorded_at=now,
            ),
        ]

    monkeypatch.setattr(
        DeviceRepository,
        "get_device",
        fake_get_device,
    )
    monkeypatch.setattr(
        ReadingRepository,
        "list_range",
        fake_list_range,
    )

    from_time = now - timedelta(hours=1)

    response = client.get(
        f"/api/sensors/{sensor.id}/readings",
        params={
            "from": from_time.isoformat(),
            "to": now.isoformat(),
            "limit": 100,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert [reading["value"] for reading in data] == [21.5, 25.0]
    assert data[0]["unit"] == "vwc"
    assert captured["device_id"] == sensor.id
    assert captured["limit"] == 100
    assert captured["from_time"] is not None
    assert captured["to_time"] is not None


def test_readings_range_rejects_inverted_window():
    sensor_id = uuid4()
    now = datetime.now(timezone.utc)

    response = client.get(
        f"/api/sensors/{sensor_id}/readings",
        params={
            "from": now.isoformat(),
            "to": (now - timedelta(hours=1)).isoformat(),
        },
    )

    assert response.status_code == 400
    assert "before or equal" in response.json()["detail"]


def test_alert_patch_resolves_and_persists_status(monkeypatch):
    alert = make_alert()

    def fake_get(self, alert_id):
        return alert if alert_id == alert.id else None

    def fake_set_status(self, item, status):
        item.status = status
        item.acknowledged_at = datetime.now(timezone.utc)

        return item

    monkeypatch.setattr(AlertRepository, "get", fake_get)
    monkeypatch.setattr(
        AlertRepository,
        "set_status",
        fake_set_status,
    )

    response = client.patch(
        f"/api/alerts/{alert.id}",
        json={"status": "resolved"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == str(alert.id)
    assert data["status"] == "resolved"
    assert alert.status == "resolved"
    assert alert.acknowledged_at is not None


def test_alert_patch_returns_404_for_missing_alert(monkeypatch):
    def fake_get(self, alert_id):
        return None

    monkeypatch.setattr(AlertRepository, "get", fake_get)

    response = client.patch(
        f"/api/alerts/{uuid4()}",
        json={"status": "resolved"},
    )

    assert response.status_code == 404
    assert "was not found" in response.json()["detail"]


def test_alert_patch_rejects_unknown_status():
    response = client.patch(
        f"/api/alerts/{uuid4()}",
        json={"status": "archived"},
    )

    assert response.status_code == 422
