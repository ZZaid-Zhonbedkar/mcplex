"""Mixed stdio and HTTP fan-out tests."""

import sys

import pytest

from mcplex import Capability, Multiplexer
from mcplex.transport.server import create_http_app
from mcplex.transport.stdio import stdio


@pytest.mark.asyncio
async def test_embedded_tool_call() -> None:
    mux = Multiplexer()
    mux.register_tool(Capability("math.add", "math"), lambda args: _result(args))
    assert await mux.call("math.add", {"a": 2, "b": 3}) == 5


async def _result(args: dict[str, int]) -> int:
    return args["a"] + args["b"]


@pytest.mark.asyncio
async def test_stdio_upstream_discovery_and_call() -> None:
    server = """
import json
import sys
for line in sys.stdin:
    message = json.loads(line)
    method = message.get('method')
    if method == 'initialize':
        result = {'protocolVersion': '2025-11-25', 'capabilities': {}, 'serverInfo': {'name': 'fake', 'version': '1'}}
    elif method == 'tools/list':
        result = {'tools': [{'name': 'add', 'description': 'add two numbers', 'inputSchema': {'type': 'object'}}]}
    elif method == 'tools/call':
        args = message['params']['arguments']
        result = {'content': [{'type': 'text', 'text': str(args['a'] + args['b'])}]}
    else:
        continue
    print(json.dumps({'jsonrpc': '2.0', 'id': message['id'], 'result': result}), flush=True)
"""
    mux = Multiplexer()
    mux.mount("math", stdio(sys.executable, ["-u", "-c", server]))
    async with mux:
        assert [tool.name for tool in mux.tools()] == ["math.add"]
        result = await mux.call("math.add", {"a": 2, "b": 3})
    assert result["content"][0]["text"] == "5"


@pytest.mark.asyncio
async def test_http_gateway_lists_embedded_tools() -> None:
    from httpx import ASGITransport, AsyncClient

    mux = Multiplexer()
    mux.register_tool(Capability("math.add", "math", description="add numbers"), _result)
    app = create_http_app(mux)
    async with app.router.lifespan_context(app), AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
            response = await client.post(
                "/mcp",
                json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
            )
    assert response.status_code == 200
    assert response.json()["result"]["tools"][0]["name"] == "math.add"

