"""Namespaced tool, resource, and prompt catalog."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class Capability:
    """A namespaced upstream capability."""

    name: str
    upstream: str
    kind: str = "tool"
    description: str = ""
    input_schema: dict[str, Any] | None = None


class Registry:
    """Store capabilities under names such as ``db.query``."""

    def __init__(self) -> None:
        self.items: dict[str, Capability] = {}

    def register(self, capability: Capability) -> None:
        """Register or replace a capability by its fully-qualified name."""
        self.items[capability.name] = capability

    def remove_upstream(self, upstream: str) -> None:
        """Remove every capability owned by an upstream."""
        self.items = {
            name: item for name, item in self.items.items() if item.upstream != upstream
        }

    def tools(self) -> list[Capability]:
        """Return registered tools in deterministic name order."""
        return sorted((item for item in self.items.values() if item.kind == "tool"), key=lambda x: x.name)

