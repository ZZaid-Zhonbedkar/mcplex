"""Supervised newline-delimited JSON-RPC stdio transport."""

import asyncio
import os
from typing import Any

from ..errors import TransportError
from ..protocol.jsonrpc import decode_payload, encode_message


class StdioTransport:
    """Run one MCP server as a child process.

    Requests are serialized per child process because stdio has one response
    stream. The multiplexer still runs separate upstream processes concurrently.
    """

    def __init__(
        self,
        command: str,
        args: list[str] | None = None,
        *,
        env: dict[str, str] | None = None,
        cwd: str | None = None,
        timeout: float = 30.0,
    ) -> None:
        self.command = command
        self.args = args or []
        self.env = env
        self.cwd = cwd
        self.timeout = timeout
        self._process: asyncio.subprocess.Process | None = None
        self._lock = asyncio.Lock()
        self._stderr_task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        if self._process is not None:
            return
        environment = None if self.env is None else {**os.environ, **self.env}
        self._process = await asyncio.create_subprocess_exec(
            self.command,
            *self.args,
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=environment,
            cwd=self.cwd,
        )
        if self._process.stderr is not None:
            self._stderr_task = asyncio.create_task(self._drain_stderr(self._process.stderr))

    @staticmethod
    async def _drain_stderr(stream: asyncio.StreamReader) -> None:
        while await stream.readline():
            pass

    async def close(self) -> None:
        process = self._process
        self._process = None
        if self._stderr_task is not None:
            self._stderr_task.cancel()
            self._stderr_task = None
        if process is None:
            return
        if process.returncode is None:
            process.terminate()
            try:
                await asyncio.wait_for(process.wait(), timeout=2.0)
            except TimeoutError:
                process.kill()
                await process.wait()

    async def request(self, message: dict[str, Any]) -> dict[str, Any]:
        if self._process is None or self._process.stdin is None or self._process.stdout is None:
            raise TransportError("stdio transport is not started")
        async with self._lock:
            try:
                self._process.stdin.write(encode_message(message) + b"\n")
                await self._process.stdin.drain()
                line = await asyncio.wait_for(self._process.stdout.readline(), self.timeout)
            except (BrokenPipeError, ConnectionError, TimeoutError) as exc:
                raise TransportError("stdio request failed") from exc
            if not line:
                raise TransportError("stdio upstream closed its output")
            response = decode_payload(line)
            if "error" in response:
                error = response["error"]
                raise TransportError(str(error.get("message", error)))
            return response

    async def notify(self, message: dict[str, Any]) -> None:
        if self._process is None or self._process.stdin is None:
            raise TransportError("stdio transport is not started")
        self._process.stdin.write(encode_message(message) + b"\n")
        await self._process.stdin.drain()

def stdio(command: str, args: list[str] | None = None, **options: Any) -> dict[str, Any]:
    """Describe a stdio upstream."""
    return {"transport": "stdio", "command": command, "args": args or [], **options}

