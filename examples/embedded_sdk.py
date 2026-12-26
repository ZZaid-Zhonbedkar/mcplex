"""Embed MCPlex directly in a Python agent."""

from mcplex import Multiplexer, SemanticRouter


async def build_multiplexer() -> Multiplexer:
    return Multiplexer(router=SemanticRouter(top_k=12))

