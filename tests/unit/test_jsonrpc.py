"""JSON-RPC framing and msgspec edge-case tests."""

import pytest

from mcplex.errors import JSONRPCError
from mcplex.protocol.jsonrpc import Request, decode_message, encode_message


def test_request_round_trip() -> None:
    request = Request(id=7, method="tools/list")
    assert decode_message(encode_message(request))["id"] == 7


def test_invalid_json_is_protocol_error() -> None:
    with pytest.raises(JSONRPCError) as error:
        decode_message(b"{")
    assert error.value.code == -32700

