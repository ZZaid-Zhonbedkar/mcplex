"""Main MCPlex orchestrator and embedded SDK entry point."""

from collections.abc import Awaitable, Callable
from typing import Any

from ..core.registry import Capability, Registry
from ..middleware.base import CallContext, Middleware, MiddlewarePipeline
from ..routing.semantic import SemanticRouter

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
        self._handlers: dict[str, Handler] = {}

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
        """Invoke a registered embedded tool through middleware."""
        try:
            handler = self._handlers[tool_name]
        except KeyError as exc:
            raise KeyError(f"no embedded handler for tool: {tool_name}") from exc
        context = CallContext(tool_name=tool_name, arguments=dict(arguments or {}))
        return await self.middleware.run(context, lambda current: handler(current.arguments))

    async def __aenter__(self) -> "Multiplexer":
        return self

    async def __aexit__(self, *_args: object) -> None:
        return None

