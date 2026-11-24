
from sqlalchemy.orm import Session

from domain.events.bus import EventBus
from domain.events.events import (
    ActuatorStateChanged,
    CommandFailed,
    ReadingCreated,
    ThresholdCrossed,
)
from infrastructure.persistence.alert_repository import AlertRepository
from infrastructure.persistence.models import ZoneRow


class MoistureThresholdSubscriber:
    """Checks whether a moisture reading is below its zone limit."""

    def __init__(self, db: Session, bus: EventBus) -> None:
        self._db = db
        self._bus = bus

        bus.subscribe(ReadingCreated, self.handle)

    def handle(self, event: ReadingCreated) -> None:
        # Only moisture readings with an assigned zone are relevant.
        if event.unit != "vwc" or event.zone_id is None:
            return

        zone = self._db.get(ZoneRow, event.zone_id)

        if zone is None:
            return

        # The threshold is strictly below, not equal to.
        if event.value >= float(zone.moisture_threshold_low):
            return

        self._bus.publish(
            ThresholdCrossed(
                device_id=event.device_id,
                location_id=event.location_id,
                zone_id=event.zone_id,
                value=event.value,
            )
        )


class AlertPersistenceSubscriber:
    """Converts relevant domain events into database alerts."""

    def __init__(self, db: Session, bus: EventBus) -> None:
        self._repository = AlertRepository(db)

        bus.subscribe(ThresholdCrossed, self.on_threshold_crossed)
        bus.subscribe(CommandFailed, self.on_command_failed)
        bus.subscribe(ActuatorStateChanged, self.on_state_changed)

    def on_threshold_crossed(self, event: ThresholdCrossed) -> None:
        self._repository.add(
            severity="warning",
            message="Moisture below zone low",
            event_type=event.event_type,
            device_id=event.device_id,
            location_id=event.location_id,
            zone_id=event.zone_id,
        )

    def on_command_failed(self, event: CommandFailed) -> None:
        self._repository.add(
            severity="warning",
            message=event.message,
            event_type=event.event_type,
            device_id=event.device_id,
            location_id=event.location_id,
            zone_id=event.zone_id,
        )

    def on_state_changed(self, event: ActuatorStateChanged) -> None:
        # Only entering the error state creates an alert.
        if event.state != "error":
            return

        self._repository.add(
            severity="critical",
            message="Actuator entered error",
            event_type=event.event_type,
            device_id=event.device_id,
            location_id=event.location_id,
            zone_id=event.zone_id,
        )
