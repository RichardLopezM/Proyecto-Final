# src/orders_platform/application/event_bus.py
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TypeVar

from orders_platform.domain.events import DomainEvent

E = TypeVar("E", bound=DomainEvent)


@dataclass
class ApplicationEventBus:
    _handlers: dict[type[DomainEvent], list[Callable[[DomainEvent], None]]] = field(
        default_factory=dict
    )

    def subscribe(self, event_type: type[E], handler: Callable[[E], None]) -> None:
        self._handlers.setdefault(event_type, []).append(handler)  # type: ignore[arg-type]

    def publish_all(self, events: list[DomainEvent]) -> None:
        for event in events:
            for handler in self._handlers.get(type(event), []):
                handler(event)