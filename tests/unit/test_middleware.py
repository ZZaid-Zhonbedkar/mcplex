"""Middleware ordering, short-circuit, and token diet tests."""

import pytest

from mcplex.middleware import CallContext, MiddlewarePipeline


@pytest.mark.asyncio
async def test_middleware_wraps_terminal() -> None:
    events: list[str] = []

    async def middleware(context: CallContext, call_next: object) -> str:
        events.append("before")
        result = await call_next(context)  # type: ignore[operator]
        events.append("after")
        return result

    async def terminal(context: CallContext) -> str:
        events.append(context.tool_name)
        return "ok"

    result = await MiddlewarePipeline([middleware]).run(CallContext("db.query"), terminal)
    assert result == "ok"
    assert events == ["before", "db.query", "after"]

