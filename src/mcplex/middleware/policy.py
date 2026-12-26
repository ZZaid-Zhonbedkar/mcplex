"""Tool allowlists and regular-expression argument guards."""

import re
from collections.abc import Awaitable, Callable, Mapping
from typing import Any

from .base import CallContext


class ToolPolicyMiddleware:
    """Enforce an allowlist and optional regex guards before a tool call."""

    def __init__(
        self,
        allowed_tools: set[str] | None = None,
        argument_guards: Mapping[str, str] | None = None,
    ) -> None:
        self.allowed_tools = allowed_tools
        self.argument_guards = {
            name: re.compile(pattern) for name, pattern in (argument_guards or {}).items()
        }

    async def __call__(
        self,
        context: CallContext,
        call_next: Callable[[CallContext], Awaitable[Any]],
    ) -> Any:
        if self.allowed_tools is not None and context.tool_name not in self.allowed_tools:
            raise PermissionError(f"tool is not allowed: {context.tool_name}")
        for argument_name, pattern in self.argument_guards.items():
            value = str(context.arguments.get(argument_name, ""))
            if pattern.search(value):
                raise PermissionError(f"argument rejected by policy: {argument_name}")
        return await call_next(context)

