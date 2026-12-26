"""Small, deterministic output-budget middleware."""

from collections.abc import Awaitable, Callable
from typing import Any

from .base import CallContext


class TokenDietMiddleware:
    """Truncate oversized string results to a conservative character budget.

    Character budgets are intentionally used as a dependency-free lower bound
    for tokens. A production tokenizer can be layered on top without changing
    the middleware contract.
    """

    def __init__(self, max_output_tokens: int = 4000) -> None:
        if max_output_tokens < 1:
            raise ValueError("max_output_tokens must be positive")
        self.max_output_tokens = max_output_tokens

    async def __call__(
        self,
        context: CallContext,
        call_next: Callable[[CallContext], Awaitable[Any]],
    ) -> Any:
        result = await call_next(context)
        if isinstance(result, str):
            limit = self.max_output_tokens * 4
            return result if len(result) <= limit else result[:limit] + "…"
        return result

