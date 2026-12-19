"""A tiny publish/subscribe event bus (observer pattern, callbacks, closures)."""

from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any, Callable

logger = logging.getLogger(__name__)

Handler = Callable[..., None]


class EventBus:
    """Lets components react to things happening elsewhere without importing each other."""

    def __init__(self) -> None:
        self._handlers: defaultdict[str, list[Handler]] = defaultdict(list)

    def subscribe(self, event: str, handler: Handler) -> Callable[[], None]:
        """Register a handler and return a function that unsubscribes it (a closure)."""
        self._handlers[event].append(handler)

        def unsubscribe() -> None:
            self._handlers[event].remove(handler)

        return unsubscribe

    def on(self, event: str) -> Callable[[Handler], Handler]:
        """Decorator form of :meth:`subscribe`."""

        def decorator(handler: Handler) -> Handler:
            self.subscribe(event, handler)
            return handler

        return decorator

    def emit(self, event: str, **payload: Any) -> int:
        """Call every handler for ``event``; return how many were called."""
        handlers = self._handlers.get(event, [])
        for handler in handlers:
            try:
                handler(**payload)
            except Exception:  # one broken listener must not break the others
                logger.exception("Handler %r failed for event %s", handler, event)
        return len(handlers)


# Module-level singleton shared across the app
bus = EventBus()
