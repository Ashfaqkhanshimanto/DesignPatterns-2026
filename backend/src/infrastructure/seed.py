"""Idempotent demo data for the Smart Greenhouse dashboard."""

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from infrastructure.persistence.models import (
    DeviceRow,
    LocationRow,
    ReadingRow,
    ZoneRow,
)
from infrastructure.persistence.session import SessionLocal


DEMO_LOCATION_NAME = "Demo Greenhouse"
DEMO_ZONE_NAME = "Tomato Zone"
DEMO_SENSOR_NAME = "Demo Moisture Sensor"
DEMO_PUMP_NAME = "Demo Water Pump"


def _get_or_create_device(
    db: Session,
    display_name: str,
    device_type: str,
    role: str,
    default_config: dict[str, object],
    location_id,
    zone_id,
) -> DeviceRow:
    device = db.scalar(
        select(DeviceRow).where(
            DeviceRow.display_name == display_name
        )
    )

    if device is not None:
        return device

    device = DeviceRow(
        device_type=device_type,
        role=role,
        device_family="simulation",
        display_name=display_name,
        default_config=default_config,
        location_id=location_id,
        zone_id=zone_id,
        sampling_interval_seconds=300,
        tracking_enabled=True,
    )

    db.add(device)
    db.flush()

    return device


def seed_demo_data(db: Session) -> dict[str, str]:
    """
    Create one demo greenhouse, two devices, and one reading.

    Safe to run repeatedly: existing rows are reused by name.
    """

    location = db.scalar(
        select(LocationRow).where(
            LocationRow.name == DEMO_LOCATION_NAME
        )
    )

    if location is None:
        location = LocationRow(name=DEMO_LOCATION_NAME)
        db.add(location)
        db.flush()

    zone = db.scalar(
        select(ZoneRow).where(
            ZoneRow.location_id == location.id,
            ZoneRow.name == DEMO_ZONE_NAME,
        )
    )

    if zone is None:
        zone = ZoneRow(
            location_id=location.id,
            name=DEMO_ZONE_NAME,
            moisture_threshold_low=0.30,
            moisture_threshold_high=0.70,
            schedule={},
        )
        db.add(zone)
        db.flush()

    sensor = _get_or_create_device(
        db,
        display_name=DEMO_SENSOR_NAME,
        device_type="moisture_sensor",
        role="sensor",
        default_config={
            "protocol": "simulation",
            "unit": "vwc",
        },
        location_id=location.id,
        zone_id=zone.id,
    )

    pump = _get_or_create_device(
        db,
        display_name=DEMO_PUMP_NAME,
        device_type="water_pump",
        role="actuator",
        default_config={"protocol": "simulation"},
        location_id=location.id,
        zone_id=zone.id,
    )

    existing_reading = db.scalar(
        select(ReadingRow.id)
        .where(ReadingRow.device_id == sensor.id)
        .limit(1)
    )

    if existing_reading is None:
        db.add(
            ReadingRow(
                device_id=sensor.id,
                value=0.45,
                unit="vwc",
                source="seed",
                recorded_at=datetime.now(timezone.utc),
            )
        )

    db.commit()

    return {
        "location": f"{location.name} ({location.id})",
        "zone": f"{zone.name} ({zone.id})",
        "sensor": f"{sensor.display_name} ({sensor.id})",
        "actuator": f"{pump.display_name} ({pump.id})",
    }


def main() -> None:
    with SessionLocal() as db:
        summary = seed_demo_data(db)

    print("Demo seed ready:")

    for name, value in summary.items():
        print(f"  {name}: {value}")


if __name__ == "__main__":
    main()
