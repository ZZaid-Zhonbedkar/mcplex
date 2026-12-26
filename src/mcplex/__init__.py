"""Public MCPlex API."""

from .core.multiplexer import Multiplexer
from .core.registry import Capability
from .errors import JSONRPCError, MCPlexError, RoutingError, TransportError
from .routing.semantic import SemanticRouter
from .transport.http import http
from .transport.stdio import stdio

__all__ = [
    "Capability",
    "JSONRPCError",
    "MCPlexError",
    "Multiplexer",
    "RoutingError",
    "SemanticRouter",
    "TransportError",
    "http",
    "stdio",
]

