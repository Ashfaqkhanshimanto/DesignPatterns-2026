
from dataclasses import dataclass
from datetime import datetime
from typing import ClassVar
from uuid import UUID


@dataclass(frozen=True)
class ReadingCreated:
    device_id: UUID | None
    location_id: UUID | None
    zone_id: UUID | None
    value: float
    unit: str
    source: str
    recorded_at: datetime

    event_type: ClassVar[str] = "reading.created"
    wire_type: ClassVar[str] = "reading.created"


@dataclass(frozen=True)
class ThresholdCrossed:
    device_id: UUID | None
    location_id: UUID | None
    zone_id: UUID | None
    value: float

    event_type: ClassVar[str] = "threshold.crossed"


@dataclass(frozen=True)
class CommandFailed:
    device_id: UUID | None
    location_id: UUID | None
    zone_id: UUID | None
    message: str

    event_type: ClassVar[str] = "command.failed"


@dataclass(frozen=True)
class AlertCreated:
    id: UUID
    location_id: UUID | None
    zone_id: UUID | None
    device_id: UUID | None
    severity: str
    message: str
    source_event_type: str
    status: str
    created_at: datetime

    event_type: ClassVar[str] = "alert.created"
    wire_type: ClassVar[str] = "alert.created"


@dataclass(frozen=True)
class ActuatorStateChanged:
    device_id: UUID | None
    location_id: UUID | None
    zone_id: UUID | None
    state: str

    event_type: ClassVar[str] = "state.changed"
    wire_type: ClassVar[str] = "actuator.state_changed"
