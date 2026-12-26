"""Example policy, SQL guardrail, and pagination middleware hooks."""

from typing import Any


async def policy_middleware(context: Any, call_next: Any) -> Any:
    if getattr(context, "tool_name", "") == "db.query":
        sql = str(getattr(context, "arguments", {}).get("sql", ""))
        if "DROP TABLE" in sql.upper():
            raise PermissionError("Destructive SQL is not allowed")
    return await call_next(context)

