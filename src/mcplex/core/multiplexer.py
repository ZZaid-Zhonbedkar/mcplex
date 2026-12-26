"""Main MCPlex orchestrator and embedded SDK entry point."""

from collections.abc import Awaitable, Callable
from typing import Any

from ..core.registry import Capability, Registry
from ..middleware.base import CallContext, Middleware, MiddlewarePipeline
from ..routing.semantic import SemanticRouter
from ..transport.http import HTTPTransport
from ..transport.stdio import StdioTransport

Handler = Callable[[dict[str, Any]], Awaitable[Any]]


class Multiplexer:
    """Coordinate upstream descriptors, routing, middleware, and calls.

    Transport supervision is deliberately kept behind the descriptor boundary:
    applications can construct a multiplexer now and attach a concrete gateway
    server without coupling the public SDK to one event-loop implementation.
    """

    def __init__(self, router: SemanticRouter | None = None) -> None:
        self.router = router or SemanticRouter()
        self.registry = Registry()
        self.middleware = MiddlewarePipeline()
        self._upstreams: dict[str, dict[str, Any]] = {}
        self._clients: dict[str, StdioTransport | HTTPTransport] = {}
        self._handlers: dict[str, Handler] = {}
        self._request_id = 0

    def mount(self, name: str, transport: dict[str, Any]) -> None:
        """Mount an upstream descriptor under a stable namespace."""
        if not name or "." in name:
            raise ValueError("upstream names must be non-empty and contain no dots")
        if name in self._upstreams:
            raise ValueError(f"upstream already mounted: {name}")
        self._upstreams[name] = dict(transport)

    def register_tool(self, capability: Capability, handler: Handler | None = None) -> None:
        """Register a tool and optionally an embedded Python handler."""
        if capability.name.split(".", 1)[0] != capability.upstream:
            raise ValueError("capability name must start with its upstream namespace")
        self.registry.register(capability)
        if handler is not None:
            self._handlers[capability.name] = handler

    def use(self, middleware: Middleware) -> None:
        """Append a middleware hook to the invocation pipeline."""
        self.middleware.add(middleware)

    def tools(self, query: str | None = None) -> list[Capability]:
        """Return all tools or the top-K tools relevant to a query."""
        tools = self.registry.tools()
        return tools if not query else self.router.rank(query, tools)

    async def call(self, tool_name: str, arguments: dict[str, Any] | None = None) -> Any:
        """Invoke an embedded or mounted upstream tool through middleware."""
        handler = self._handlers.get(tool_name)
        context = CallContext(tool_name=tool_name, arguments=dict(arguments or {}))
        if handler is not None:
            return await self.middleware.run(context, lambda current: handler(current.arguments))
        try:
            capability = self.registry.items[tool_name]
            client = self._clients[capability.upstream]
        except KeyError as exc:
            raise KeyError(f"unknown or unavailable tool: {tool_name}") from exc

        async def invoke(current: CallContext) -> Any:
            self._request_id += 1
            response = await client.request(
                {
                    "jsonrpc": "2.0",
                    "id": self._request_id,
                    "method": "tools/call",
                    "params": {"name": capability.name.split(".", 1)[1], "arguments": current.arguments},
                }
            )
            return response.get("result")

        return await self.middleware.run(context, invoke)

    async def start(self) -> None:
        """Start mounted transports, initialize MCP, and discover tools."""
        for name, descriptor in self._upstreams.items():
            if name in self._clients:
                continue
            transport = descriptor.get("transport")
            if transport == "stdio":
                client: StdioTransport | HTTPTransport = StdioTransport(
                    descriptor["command"],
                    descriptor.get("args", []),
                    env=descriptor.get("env"),
                    cwd=descriptor.get("cwd"),
                    timeout=float(descriptor.get("timeout", 30.0)),
                )
            elif transport == "http":
                client = HTTPTransport(
                    descriptor["url"],
                    timeout=float(descriptor.get("timeout", 30.0)),
                    headers=descriptor.get("headers"),
                )
            else:
                raise ValueError(f"unsupported upstream transport: {transport}")
            await client.start()
            self._clients[name] = client
            await self._initialize(name, client)

    async def _initialize(self, name: str, client: StdioTransport | HTTPTransport) -> None:
        self._request_id += 1
        await client.request(
            {
                "jsonrpc": "2.0",
                "id": self._request_id,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-11-25",
                    "capabilities": {},
                    "clientInfo": {"name": "mcplex", "version": "0.1.0"},
                },
            }
        )
        await client.notify({"jsonrpc": "2.0", "method": "notifications/initialized", "params": {}})
        self._request_id += 1
        tools_response = await client.request(
            {"jsonrpc": "2.0", "id": self._request_id, "method": "tools/list", "params": {}}
        )
        for tool in tools_response.get("result", {}).get("tools", []):
            self.register_tool(
                Capability(
                    name=f"{name}.{tool['name']}",
                    upstream=name,
                    description=tool.get("description", ""),
                    input_schema=tool.get("inputSchema"),
                )
            )

    async def close(self) -> None:
        """Close all mounted upstream transports."""
        clients = list(self._clients.values())
        self._clients.clear()
        for client in clients:
            await client.close()

    async def __aenter__(self) -> "Multiplexer":
        await self.start()
        return self

    async def __aexit__(self, *_args: object) -> None:
        await self.close()

