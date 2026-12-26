"""Collision-free O(1) bidirectional request ID remapping."""

from threading import Lock

from .jsonrpc import JSONRPCID


class IDRemapper:
    """Map downstream IDs to unique upstream integer IDs.

    The two dictionaries make lookup and release constant time. A lock protects
    allocation and cleanup when transports complete on different threads.
    """

    def __init__(self) -> None:
        self._next_id = 1
        self._downstream_to_upstream: dict[tuple[str, JSONRPCID], int] = {}
        self._upstream_to_downstream: dict[int, tuple[str, JSONRPCID]] = {}
        self._lock = Lock()

    def allocate(self, upstream: str, downstream_id: JSONRPCID) -> int:
        """Reserve an upstream ID for a downstream request."""
        with self._lock:
            key = (upstream, downstream_id)
            if key in self._downstream_to_upstream:
                raise ValueError(f"request already mapped: {key!r}")
            while self._next_id in self._upstream_to_downstream:
                self._next_id += 1
            upstream_id = self._next_id
            self._next_id += 1
            self._downstream_to_upstream[key] = upstream_id
            self._upstream_to_downstream[upstream_id] = key
            return upstream_id

    def resolve(self, upstream_id: int) -> tuple[str, JSONRPCID]:
        """Resolve an upstream ID without releasing it."""
        with self._lock:
            try:
                return self._upstream_to_downstream[upstream_id]
            except KeyError as exc:
                raise KeyError(f"unknown upstream request ID: {upstream_id}") from exc

    def release(self, upstream_id: int) -> tuple[str, JSONRPCID]:
        """Resolve and remove a completed request mapping."""
        with self._lock:
            key = self._upstream_to_downstream.pop(upstream_id)
            del self._downstream_to_upstream[key]
            return key

    def __len__(self) -> int:
        return len(self._upstream_to_downstream)

