"""MCPlex command-line interface."""

import typer

from .config import load_config

app = typer.Typer(help="Run and inspect an MCPlex gateway.")


@app.command()
def serve(config: str = "mcplex.toml") -> None:
    """Start a gateway from CONFIG."""
    settings = load_config(config)
    if settings.server.transport != "http":
        raise typer.BadParameter("the gateway server currently supports transport='http'")
    from .core.multiplexer import Multiplexer
    from .transport.server import create_http_app

    multiplexer = Multiplexer()
    for name, upstream in settings.upstreams.items():
        multiplexer.mount(name, upstream.model_dump(exclude_none=True))
    try:
        import uvicorn
    except ImportError as exc:
        raise typer.BadParameter("install mcplex-gateway[server] to run the HTTP gateway") from exc
    uvicorn.run(
        create_http_app(multiplexer),
        host=settings.server.host,
        port=settings.server.port,
        log_level="info",
    )


@app.command()
def inspect(config: str = "mcplex.toml", query: str = "") -> None:
    """Inspect routed capabilities."""
    typer.echo(f"Inspecting {config}: {query}")


@app.command()
def bench() -> None:
    """Run MCPlex benchmarks."""
    typer.echo("Use pytest tests/benchmarks for benchmark runs.")


if __name__ == "__main__":
    app()

