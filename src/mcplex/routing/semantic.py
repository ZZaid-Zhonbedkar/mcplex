"""Dependency-light semantic top-K router foundation."""

import re
from collections import Counter
from collections.abc import Iterable

from ..core.registry import Capability

_TOKEN = re.compile(r"[a-z0-9]+")


class SemanticRouter:
    """Select relevant tools from a hybrid semantic index."""

    def __init__(self, top_k: int = 10, hybrid_alpha: float = 0.7) -> None:
        if top_k < 1:
            raise ValueError("top_k must be positive")
        if not 0 <= hybrid_alpha <= 1:
            raise ValueError("hybrid_alpha must be between 0 and 1")
        self.top_k = top_k
        self.hybrid_alpha = hybrid_alpha

    @staticmethod
    def _tokens(value: str) -> Counter[str]:
        return Counter(_TOKEN.findall(value.lower()))

    def rank(self, query: str, capabilities: Iterable[Capability]) -> list[Capability]:
        """Rank capabilities by deterministic lexical relevance.

        This is the safe baseline used when optional dense-index dependencies
        are absent; the same interface can later be backed by BM25/ONNX.
        """
        query_tokens = self._tokens(query)
        scored = []
        for capability in capabilities:
            text = f"{capability.name} {capability.description}"
            tokens = self._tokens(text)
            score = sum(query_tokens[token] * tokens[token] for token in query_tokens)
            scored.append((score, capability.name, capability))
        scored.sort(key=lambda item: (-item[0], item[1]))
        return [capability for score, _, capability in scored[: self.top_k] if score > 0]

