"""Typed MCPlex exception hierarchy."""


class MCPlexError(Exception):
    """Base exception for MCPlex."""


class JSONRPCError(MCPlexError):
    """A JSON-RPC protocol error."""

    def __init__(self, code: int, message: str, data: object | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data


class TransportError(MCPlexError):
    """An upstream or downstream transport failure."""


class RoutingError(MCPlexError):
    """A capability routing failure."""

