"""MCPlex command-line interface."""

import typer

from .config import load_config

app = typer.Typer(help="Run and inspect an MCPlex gateway.")


@app.command()
def serve(config: str = "mcplex.toml") -> None:
    """Start a gateway from CONFIG."""
    settings = load_config(config)
    typer.echo(
        f"Validated MCPlex gateway config: {settings.server.host}:{settings.server.port} "
        f"({len(settings.upstreams)} upstreams)"
    )


@app.command()
def inspect(config: str = "mcplex.toml", query: str = "") -> None:
    """Inspect routed capabilities."""
    typer.echo(f"Inspecting {config}: {query}")


@app.command()
def bench() -> None:
    """Run MCPlex benchmarks."""
    typer.echo("Use pytest tests/benchmarks for benchmark runs.")

