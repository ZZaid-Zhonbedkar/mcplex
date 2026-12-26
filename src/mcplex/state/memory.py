"""In-process session backend."""

import asyncio
from typing import Any


class MemorySessionStore:
    """Async-safe session store for single-process deployments and tests."""

    def __init__(self) -> None:
        self._sessions: dict[str, dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    async def get(self, session_id: str) -> dict[str, Any] | None:
        async with self._lock:
            session = self._sessions.get(session_id)
            return None if session is None else dict(session)

    async def put(self, session_id: str, state: dict[str, Any]) -> None:
        async with self._lock:
            self._sessions[session_id] = dict(state)

    async def delete(self, session_id: str) -> None:
        async with self._lock:
            self._sessions.pop(session_id, None)

