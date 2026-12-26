"""MCP handshake and capability negotiation state machine."""

from enum import StrEnum


class LifecycleState(StrEnum):
    NEW = "new"
    INITIALIZED = "initialized"
    CLOSED = "closed"


class Lifecycle:
    """Track the legal initialization lifecycle for one MCP session."""

    def __init__(self) -> None:
        self.state = LifecycleState.NEW

    def initialize(self) -> None:
        if self.state is not LifecycleState.NEW:
            raise RuntimeError(f"cannot initialize session in {self.state} state")
        self.state = LifecycleState.INITIALIZED

    def close(self) -> None:
        self.state = LifecycleState.CLOSED

