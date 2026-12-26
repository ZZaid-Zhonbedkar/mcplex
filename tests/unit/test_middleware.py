"""Middleware ordering, short-circuit, and token diet tests."""

import pytest

from mcplex.middleware import (
    CallContext,
    MiddlewarePipeline,
    TokenDietMiddleware,
    ToolPolicyMiddleware,
)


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


@pytest.mark.asyncio
async def test_policy_blocks_disallowed_tools() -> None:
    middleware = ToolPolicyMiddleware(allowed_tools={"safe.tool"})
    with pytest.raises(PermissionError):
        await middleware(CallContext("unsafe.tool"), lambda _: _ok())


@pytest.mark.asyncio
async def test_token_diet_truncates_strings() -> None:
    middleware = TokenDietMiddleware(max_output_tokens=1)
    result = await middleware(CallContext("safe.tool"), lambda _: _text())
    assert result == "abcd…"


async def _ok() -> None:
    return None


async def _text() -> str:
    return "abcdefgh"

