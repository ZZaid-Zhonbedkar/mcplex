"""Hybrid BM25 and dense ranking tests."""

from mcplex.core.registry import Capability
from mcplex.routing.semantic import SemanticRouter


def test_router_returns_relevant_tools() -> None:
    router = SemanticRouter(top_k=1)
    tools = [
        Capability("db.query", "db", description="run a SQL query"),
        Capability("github.issue", "github", description="create an issue"),
    ]
    assert [tool.name for tool in router.rank("SQL", tools)] == ["db.query"]

