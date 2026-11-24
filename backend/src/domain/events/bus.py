
from collections import defaultdict
from collections.abc import Callable
from typing import Any


class EventBus:
    """A simple in-process publish/subscribe event bus."""

    def __init__(self) -> None:
        self._handlers: dict[type, list[Callable[[Any], None]]] = defaultdict(list)

    def subscribe(
        self,
        event_type: type,
        handler: Callable[[Any], None],
    ) -> None:
        self._handlers[event_type].append(handler)

    def publish(self, event: Any) -> None:
        event_type = type(event)

        for handler in self._handlers.get(event_type, []):
            handler(event)
