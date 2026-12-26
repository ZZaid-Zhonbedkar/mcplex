# Middleware

Middleware is an async, ASGI-style call pipeline. A hook receives a
`CallContext` and a `call_next` continuation. It may mutate the context, return
early, or raise a policy exception.

Recommended middleware responsibilities include authorization, argument
guardrails, output pagination, token-budget enforcement, and telemetry.

