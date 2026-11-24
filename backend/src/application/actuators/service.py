
from uuid import UUID

from domain.actuators.context import ActuatorContext
from domain.events.bus import EventBus
from domain.events.events import ActuatorStateChanged
from infrastructure.persistence.actuator_state_repository import (
    ActuatorStateRepository,
)


class ActuatorNotFoundError(Exception):
    """Raised when a device is missing or is not an actuator."""


class ActuatorStateService:
    def __init__(
        self,
        repository: ActuatorStateRepository,
        event_bus: EventBus | None = None,
    ) -> None:
        self._repository = repository
        self._event_bus = event_bus

    def get_state(self, device_id: UUID) -> ActuatorContext:
        actuator = self._repository.get_actuator(device_id)

        if actuator is None:
            raise ActuatorNotFoundError(
                f"Actuator {device_id} was not found."
            )

        current_state = self._repository.ensure_state(
            device_id
        )

        if current_state is None:
            raise ActuatorNotFoundError(
                f"Actuator {device_id} was not found."
            )

        return ActuatorContext(
            device_id=device_id,
            state=current_state,
        )

    def transition(
        self,
        device_id: UUID,
        target: str,
    ) -> ActuatorContext:
        # Phase 8: Load the current actuator state.
        context = self.get_state(device_id)

        # Phase 8: Validate the requested transition.
        # Illegal transitions raise an error here.
        context.change_state(target)

        # Save only after the transition is accepted.
        self._repository.save_state(
            device_id,
            context.state,
        )

        # Phase 11: Publish only after a successful save.
        if self._event_bus is not None:
            device = self._repository.get_actuator(device_id)

            self._event_bus.publish(
                ActuatorStateChanged(
                    device_id=device_id,
                    location_id=(
                        device.location_id if device else None
                    ),
                    zone_id=(
                        device.zone_id if device else None
                    ),
                    state=context.state,
                )
            )

        return context
