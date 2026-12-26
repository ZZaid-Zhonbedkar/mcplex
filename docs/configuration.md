# Configuration

`mcplex.toml` is loaded by `mcplex.config`. Values may reference environment
variables using `${NAME}` interpolation. Keep secrets in the environment rather
than committing them to the configuration file.

The main sections are `[server]`, `[routing]`, and `[upstreams.<name>]`.

```toml
[server]
transport = "http"
host = "127.0.0.1"
port = 8080

[routing]
strategy = "hybrid"
top_k = 10

[upstreams.database]
transport = "stdio"
command = "uvx"
args = ["mcp-server-postgres", "${DATABASE_URL}"]
```

