"""Mixed stdio and HTTP fan-out tests."""

import pytest

from mcplex import Capability, Multiplexer


@pytest.mark.asyncio
async def test_embedded_tool_call() -> None:
    mux = Multiplexer()
    mux.register_tool(Capability("math.add", "math"), lambda args: _result(args))
    assert await mux.call("math.add", {"a": 2, "b": 3}) == 5


async def _result(args: dict[str, int]) -> int:
    return args["a"] + args["b"]

