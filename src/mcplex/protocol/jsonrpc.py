"""Strict JSON-RPC 2.0 models and newline-delimited framing."""

from collections.abc import Iterable
from typing import Any

import msgspec

from ..errors import JSONRPCError

JSONRPCID = int | str


class Request(msgspec.Struct, kw_only=True, frozen=True):
    """A JSON-RPC request or notification."""

    method: str
    params: dict[str, Any] | list[Any] | None = None
    id: JSONRPCID | None = None
    jsonrpc: str = "2.0"


class Response(msgspec.Struct, kw_only=True, frozen=True):
    """A successful JSON-RPC response."""

    result: Any = None
    id: JSONRPCID | None = None
    jsonrpc: str = "2.0"


class ErrorResponse(msgspec.Struct, kw_only=True, frozen=True):
    """A JSON-RPC error response."""

    error: dict[str, Any]
    id: JSONRPCID | None = None
    jsonrpc: str = "2.0"


_decoder = msgspec.json.Decoder(dict[str, Any])
_encoder = msgspec.json.Encoder()


def decode_message(payload: bytes | str) -> dict[str, Any]:
    """Decode one JSON-RPC object and validate its protocol version."""
    message = decode_payload(payload)
    if message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
        raise JSONRPCError(-32600, "Invalid Request")
    return message


def decode_payload(payload: bytes | str) -> dict[str, Any]:
    """Decode one JSON object without assuming request or response shape."""
    try:
        message = _decoder.decode(payload)
    except msgspec.DecodeError as exc:
        raise JSONRPCError(-32700, "Parse error") from exc
    if not isinstance(message, dict):
        raise JSONRPCError(-32600, "Invalid Request")
    return message


def encode_message(message: Request | Response | ErrorResponse | dict[str, Any]) -> bytes:
    """Encode one JSON-RPC object without a trailing newline."""
    return _encoder.encode(message)


def encode_ndjson(messages: Iterable[Request | Response | ErrorResponse]) -> bytes:
    """Encode a sequence of messages as newline-delimited JSON."""
    return b"".join(encode_message(message) + b"\n" for message in messages)

