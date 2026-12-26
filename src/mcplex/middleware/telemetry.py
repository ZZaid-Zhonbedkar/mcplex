"""Dependency-free audit middleware with an OpenTelemetry extension point."""

from collections.abc import Awaitable, Callable
from typing import Any

from .base import CallContext


class AuditLogMiddleware:
    """Record successful and failed calls through a caller-provided callback."""

    def __init__(self, sink: Callable[[dict[str, Any]], None] | None = None) -> None:
        self.sink = sink or (lambda _event: None)

    async def __call__(
        self,
        context: CallContext,
        call_next: Callable[[CallContext], Awaitable[Any]],
    ) -> Any:
        event: dict[str, Any] = {"tool": context.tool_name, "session_id": context.session_id}
        try:
            result = await call_next(context)
        except Exception as exc:
            event.update(status="error", error=type(exc).__name__)
            self.sink(event)
            raise
        event["status"] = "ok"
        self.sink(event)
        return result

