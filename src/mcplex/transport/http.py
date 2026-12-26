"""Streamable HTTP and SSE upstream transport."""

from typing import Any


def http(url: str, **options: Any) -> dict[str, Any]:
    """Describe an HTTP upstream."""
    return {"transport": "http", "url": url, **options}

