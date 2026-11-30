from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from application.alerts.wiring import build_event_bus
from application.readings.dto import ReadingDto
from application.readings.service import (
    AdapterSelectionError,
    DeviceNotFoundError,
    ReadingIngest,
)
from application.sensors.service import SensorService
from domain.sensors.entity import Sensor
from infrastructure.persistence.device_repository import DeviceRepository
from infrastructure.persistence.reading_repository import ReadingRepository
from infrastructure.persistence.session import get_db


router = APIRouter(
    prefix="/api/sensors",
    tags=["sensors"],
)


class SensorCreateRequest(BaseModel):
    type: str
    display_name: str | None = None


class SensorResponse(BaseModel):
    id: UUID
    device_type: str
    display_name: str
    default_config: dict[str, object]


def to_response(sensor: Sensor) -> SensorResponse:
    if sensor.id is None:
        raise RuntimeError("Persisted sensor has no id")

    return SensorResponse(
        id=sensor.id,
        device_type=sensor.device_type,
        display_name=sensor.display_name,
        default_config=sensor.default_config,
    )


@router.get(
    "",
    response_model=list[SensorResponse],
)
def list_sensors(
    db: Session = Depends(get_db),
) -> list[SensorResponse]:
    service = SensorService(DeviceRepository(db))

    return [
        to_response(sensor)
        for sensor in service.list_sensors()
    ]


@router.post(
    "",
    response_model=SensorResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_sensor(
    request: SensorCreateRequest,
    db: Session = Depends(get_db),
) -> SensorResponse:
    service = SensorService(DeviceRepository(db))

    try:
        sensor = service.create_sensor(
            sensor_type=request.type,
            display_name=request.display_name,
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    return to_response(sensor)


@router.post(
    "/{device_id}/read",
    response_model=ReadingDto,
)
def read_sensor(
    device_id: UUID,
    db: Session = Depends(get_db),
) -> ReadingDto:
    device_repository = DeviceRepository(db)
    reading_repository = ReadingRepository(db)

    # Phase 11: Connect the Observer Pattern EventBus.
    service = ReadingIngest(
        device_repository,
        reading_repository,
        event_bus=build_event_bus(db),
    )

    try:
        return service.record(device_id)

    except DeviceNotFoundError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error

    except AdapterSelectionError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error


@router.get(
    "/{device_id}/readings",
    response_model=list[ReadingDto],
    summary="List sensor readings",
    description=(
        "Returns readings oldest-to-newest. Pass ISO-8601 `from` and `to` "
        "timestamps to chart a historical window. When omitted, the most "
        "recent `limit` readings are returned."
    ),
)
def list_sensor_readings(
    device_id: UUID,
    from_time: datetime | None = Query(
        default=None,
        alias="from",
        description="ISO-8601 inclusive start of the reading window.",
    ),
    to_time: datetime | None = Query(
        default=None,
        alias="to",
        description="ISO-8601 inclusive end of the reading window.",
    ),
    limit: int = Query(
        default=500,
        ge=1,
        le=2000,
    ),
    db: Session = Depends(get_db),
) -> list[ReadingDto]:
    if (
        from_time is not None
        and to_time is not None
        and from_time > to_time
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="`from` must be before or equal to `to`.",
        )

    device_repository = DeviceRepository(db)

    device = device_repository.get_device(device_id)

    if device is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Device {device_id} was not found.",
        )

    if device.role != "sensor":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Device {device_id} is not a sensor.",
        )

    reading_repository = ReadingRepository(db)

    readings = reading_repository.list_range(
        device_id=device_id,
        from_time=from_time,
        to_time=to_time,
        limit=limit,
    )

    return [
        ReadingDto(
            device_id=reading.device_id,
            value=reading.value,
            unit=reading.unit,
            source=reading.source,
            recorded_at=reading.recorded_at,
        )
        for reading in readings
    ]
