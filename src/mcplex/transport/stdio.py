"""Supervised child-process stdio transport."""

from typing import Any


def stdio(command: str, args: list[str] | None = None, **options: Any) -> dict[str, Any]:
    """Describe a stdio upstream."""
    return {"transport": "stdio", "command": command, "args": args or [], **options}

