"""Downstream MCP gateway endpoints."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from ..core.multiplexer import Multiplexer


def create_http_app(multiplexer: Multiplexer) -> Any:
    """Create a Starlette app exposing the MCP endpoint at ``/mcp``.

    Starlette is imported lazily so the base SDK remains lightweight; install
    ``mcplex-gateway[server]`` for this function.
    """
    try:
        from starlette.applications import Starlette
        from starlette.requests import Request
        from starlette.responses import JSONResponse, Response
        from starlette.routing import Route
    except ImportError as exc:
        raise RuntimeError("install mcplex-gateway[server] to use the HTTP gateway") from exc

    async def mcp_endpoint(request: Request) -> Response:
        message: dict[str, Any] = {}
        try:
            message = await request.json()
            method = message.get("method")
            request_id = message.get("id")
            params = message.get("params") or {}
            if method == "initialize":
                result = {
                    "protocolVersion": params.get("protocolVersion", "2025-11-25"),
                    "capabilities": {"tools": {"listChanged": False}},
                    "serverInfo": {"name": "mcplex", "version": "0.1.0"},
                }
            elif method == "notifications/initialized":
                return Response(status_code=202)
            elif method == "tools/list":
                result = {
                    "tools": [
                        {
                            "name": capability.name,
                            "description": capability.description,
                            "inputSchema": capability.input_schema or {"type": "object"},
                        }
                        for capability in multiplexer.tools()
                    ]
                }
            elif method == "tools/call":
                result = await multiplexer.call(params["name"], params.get("arguments", {}))
            else:
                return JSONResponse(
                    {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "Method not found"}},
                    status_code=404,
                )
            return JSONResponse({"jsonrpc": "2.0", "id": request_id, "result": result})
        except (KeyError, TypeError, ValueError) as exc:
            return JSONResponse(
                {"jsonrpc": "2.0", "id": message.get("id"), "error": {"code": -32602, "message": str(exc)}},
                status_code=400,
            )
        except Exception as exc:
            return JSONResponse(
                {"jsonrpc": "2.0", "id": message.get("id"), "error": {"code": -32000, "message": str(exc)}},
                status_code=500,
            )

    @asynccontextmanager
    async def lifespan(_app: Any) -> AsyncIterator[None]:
        await multiplexer.start()
        try:
            yield
        finally:
            await multiplexer.close()

    return Starlette(routes=[Route("/mcp", mcp_endpoint, methods=["POST"])], lifespan=lifespan)

