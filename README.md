
# MCPlex Gateway

High-throughput Model Context Protocol (MCP) multiplexer, semantic tool router, and programmable proxy engine for Python.


MCPlex aggregates dozens of local (stdio) and remote (Streamable HTTP / SSE) MCP servers behind a single unified endpoint—solving context window explosion, stateful session fragmentation, and lack of centralized observability in production agent systems.

---

## Why MCPlex?

Connecting an LLM agent to 15+ MCP servers introduces immediate production bottlenecks:

• Context Window Bloat: Dumping 300+ tool schemas into tools/list consumes tens of thousands of tokens per turn and degrades model tool-selection accuracy.
• Connection & Process Chaos: Spawning unmanaged child processes per agent session leaks memory, crashes without recovery, and breaks horizontal scaling.
• Zero Middleware Control: Standard MCP clients lack a unified layer for RBAC policy 
enforcement, PII redaction, token-budget truncation, or OpenTelemetry tracing.

> MCPlex sits between your MCP clients and upstream servers, acting as an intelligent data and control plane.

---

## Architecture

```ASCI
                    ┌─────────────────────────┐
                    │   MCP Client / Agent    │
                    │ (Claude, Cursor, SDK)   │
                    └────────────┬────────────┘
                                 │ Single stdio / Streamable HTTP
                                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                           MCPlex Core                           │
│                                                                 │
│  ┌─────────────────────┐   ┌─────────────────────────────────┐  │
│  │  Middleware Chain   │   │      Semantic Tool Router       │  │
│  │ (Auth, Audit, Diet) │   │ (ONNX + BM25 Top-K Filtering)   │  │
│  └──────────┬──────────┘   └────────────────┬────────────────┘  │
│             └──────────────┬────────────────┘                   │
│                            ▼                                    │
│  ┌───────────────────────────────────────────────────────────┐  │
│  │         Wire Multiplexer & Session State Machine          │  │
│  │    (O(1) JSON-RPC ID Remapping, Process Supervision)      │  │
│  └──────┬──────────────────────┬──────────────────────┬──────┘  │
└─────────┼──────────────────────┼──────────────────────┼─────────┘
          │ stdio                │ Streamable HTTP      │ SSE
          ▼                      ▼                      ▼
   ┌─────────────┐        ┌─────────────┐        ┌─────────────┐
   │  Postgres   │        │   GitHub    │        │   Custom    │
   │ MCP Server  │        │ MCP Server  │        │ MCP Server  │
   └─────────────┘        └─────────────┘        └─────────────┘

```

---

## Core Capabilities

• Wire-Level JSON-RPC Multiplexing: Remaps outbound request IDs into collision-free (upstream_id, client_id) tuples and routes responses in O(1) time without full payload re-serialization.

• Semantic Tool Routing: Indexes all upstream tool schemas locally using quantized ONNX embeddings + BM25 hybrid scoring, dynamically mutating tools/list (and emitting notifications/tools/list_changed) so only the top-K relevant tools enter the model's context.

• Supervised Upstream Pools: Manages persistent stdio child processes and pooled HTTP connections with health checks, circuit breakers, and automatic crash resurrection.

• Composable ASGI-Style Middleware: Intercept, mutate, cache, or block tools/call and resources/read payloads before execution or before large outputs hit the LLM.

• Dual-Mode Operation: Embed directly inside Python agent frameworks via mcplex.Multiplexer or deploy standalone as an infrastructure proxy via mcplex serve.

---

## Installation

```bash
pip install mcplex-gateway
```
With local ONNX semantic routing and OpenTelemetry extras:
bash

```bash
pip install "mcplex-gateway[routing,otel]"
```
---

## Quickstart



### 1. Programmable Python SDK

Mount multiple heterogeneous MCP servers, attach middleware, and expose a unified router inside your Python application:
```python
import anyio
from mcplex import Multiplexer, SemanticRouter, stdio, http
from mcplex.middleware import TokenDietMiddleware, AuditLogMiddleware

async def main() -> None:
    mux = Multiplexer(
        router=SemanticRouter(top_k=12, hybrid_alpha=0.7),
    )

    # Mount upstream MCP servers across different transports
    mux.mount("db", stdio("uvx", ["mcp-server-postgres", "postgresql://localhost/app"]))
    mux.mount("github", http("https://githubcopilot.com", headers={"Authorization": "Bearer ..."}))
    mux.mount("fs", stdio("npx", ["-y", "@modelcontextprotocol/server-filesystem", "/workspace"]))

    # Attach composable middleware
    mux.use(AuditLogMiddleware())
    mux.use(TokenDietMiddleware(max_output_tokens=4000))

    # Custom inline policy hook
    @mux.middleware
    async def block_destructive_sql(ctx, call_next):
        if ctx.tool_name == "db.query" and "DROP TABLE" in ctx.arguments.get("sql", "").upper():
            raise PermissionError("Destructive SQL statements are blocked by MCPlex policy.")
        return await call_next(ctx)

    # Serve downstream over Streamable HTTP or stdio
    async with mux:
        await mux.serve_http(host="0.0.0.0", port=8080)

if __name__ == "__main__":
    anyio.run(main)
```

### 2. Standalone CLI Proxy (mcplex.toml)

Define your upstream fleet declaratively and run MCPlex as a sidecar or gateway:
toml

```toml
[server]
transport = "http"
host = "127.0.0.1"
port = 8080

[routing]
strategy = "hybrid"
top_k = 10
hot_reload_tools = true

[upstreams.postgres]
transport = "stdio"
command = "uvx"
args = ["mcp-server-postgres", "${DATABASE_URL}"]
restart_policy = "always"

[upstreams.linear]
transport = "http"
url = "https://linear.app"
timeout_ms = 5000
Use code with caution.
Start the gateway or inspect active routed tools:
bash
mcplex serve --config mcplex.toml
mcplex inspect --config mcplex.toml --query "find recent failed database migrations"
```
---

## Project Layout

```text
mcplex/
├── pyproject.toml
└── src/mcplex/
    ├── protocol/        # Zero-overhead JSON-RPC 2.0 framing, ID remapping, capability negotiation
    ├── transport/       # Supervised stdio pools, Streamable HTTP/SSE clients & listeners
    ├── routing/         # NumPy/ONNX dense + BM25 sparse schema indexing & dynamic selection
    ├── middleware/      # Async call-chain hooks, token truncation, RBAC, OTEL instrumentation
    └── cli.py           # `mcplex serve`, `mcplex inspect`, `mcplex bench`
Use code with caution.
```
---

## License

Apache-2.0. See LICENSE for details.
## Project status

The package is designed as a production-oriented foundation: strict protocol
primitives, deterministic routing, composable middleware, validated
configuration, and an embedded SDK are available in the core install. HTTP/SSE
gateway supervision, dense ONNX indexing, Redis state, and OpenTelemetry are
optional production layers and are kept behind extras so the base package stays
small and reliable.

The PyPI distribution name is `mcplex-gateway`; the Python import remains
`mcplex`.
