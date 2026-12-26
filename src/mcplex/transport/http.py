"""Streamable HTTP and SSE upstream transport."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..errors import TransportError
from ..protocol.jsonrpc import decode_payload, encode_message


class HTTPTransport:
    """MCP Streamable HTTP client with one-shot SSE response support."""

    def __init__(self, url: str, *, timeout: float = 30.0, headers: Mapping[str, str] | None = None) -> None:
        self.url = url
        self.timeout = timeout
        self.headers = {
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": "2025-11-25",
            **(headers or {}),
        }
        self._client: Any = None

    async def start(self) -> None:
        if self._client is None:
            import httpx

            self._client = httpx.AsyncClient(timeout=self.timeout)

    async def close(self) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def request(self, message: dict[str, Any]) -> dict[str, Any]:
        import httpx

        if self._client is None:
            raise TransportError("HTTP transport is not started")
        headers = {**self.headers, "Content-Type": "application/json"}
        try:
            response = await self._client.post(self.url, content=encode_message(message), headers=headers)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise TransportError(f"HTTP request failed: {exc}") from exc
        if "text/event-stream" in response.headers.get("content-type", ""):
            for line in response.text.splitlines():
                if line.startswith("data:"):
                    payload = line[5:].strip()
                    if payload:
                        result = decode_payload(payload)
                        if "error" in result:
                            raise TransportError(str(result["error"]))
                        return result
            raise TransportError("HTTP SSE response contained no JSON-RPC message")
        result = decode_payload(response.content)
        if "error" in result:
            raise TransportError(str(result["error"]))
        return result

    async def notify(self, message: dict[str, Any]) -> None:
        import httpx

        if self._client is None:
            raise TransportError("HTTP transport is not started")
        headers = {**self.headers, "Content-Type": "application/json"}
        try:
            response = await self._client.post(self.url, content=encode_message(message), headers=headers)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise TransportError(f"HTTP notification failed: {exc}") from exc

def http(url: str, **options: Any) -> dict[str, Any]:
    """Describe an HTTP upstream."""
    return {"transport": "http", "url": url, **options}

