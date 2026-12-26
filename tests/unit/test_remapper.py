"""Concurrent ID remapping and leak tests."""

from mcplex.protocol.remapper import IDRemapper


def test_allocate_resolve_release() -> None:
    remapper = IDRemapper()
    upstream_id = remapper.allocate("db", "request-1")
    assert remapper.resolve(upstream_id) == ("db", "request-1")
    assert remapper.release(upstream_id) == ("db", "request-1")
    assert len(remapper) == 0

