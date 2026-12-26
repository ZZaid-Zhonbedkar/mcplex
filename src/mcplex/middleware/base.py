"""Composable async middleware pipeline and call context."""

from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

CallNext = Callable[["CallContext"], Awaitable[Any]]
Middleware = Callable[["CallContext", CallNext], Awaitable[Any]]


@dataclass(slots=True)
class CallContext:
    """Mutable metadata and arguments for one tool invocation."""

    tool_name: str
    arguments: dict[str, Any] = field(default_factory=dict)
    session_id: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)


class MiddlewarePipeline:
    """Execute middleware in registration order with a terminal handler."""

    def __init__(self, middleware: list[Middleware] | None = None) -> None:
        self._middleware = list(middleware or [])

    def add(self, middleware: Middleware) -> None:
        self._middleware.append(middleware)

    async def run(self, context: CallContext, terminal: CallNext) -> Any:
        async def invoke(index: int, current: CallContext) -> Any:
            if index == len(self._middleware):
                return await terminal(current)
            return await self._middleware[index](current, lambda next_context: invoke(index + 1, next_context))

        return await invoke(0, context)

