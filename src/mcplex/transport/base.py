"""Transport protocols shared by upstreams and downstream listeners."""

from collections.abc import Mapping
from typing import Any, Protocol


class UpstreamTransport(Protocol):
    """Minimal lifecycle and request contract for an MCP upstream."""

    async def start(self) -> None: ...

    async def close(self) -> None: ...

    async def request(self, message: Mapping[str, Any]) -> dict[str, Any]: ...

    async def notify(self, message: Mapping[str, Any]) -> None: ...

