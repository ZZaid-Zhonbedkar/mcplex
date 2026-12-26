"""Validated configuration models and TOML loading."""

import os
import re
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

_ENV = re.compile(r"\$\{([A-Z_][A-Z0-9_]*)\}")


class ServerConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    transport: str = "stdio"
    host: str = "127.0.0.1"
    port: int = Field(default=8080, ge=1, le=65535)


class RoutingConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    strategy: str = "hybrid"
    top_k: int = Field(default=10, ge=1)
    hot_reload_tools: bool = False


class UpstreamConfig(BaseModel):
    model_config = ConfigDict(extra="allow")
    transport: str
    command: str | None = None
    args: list[str] = Field(default_factory=list)
    url: str | None = None

    @field_validator("transport")
    @classmethod
    def supported_transport(cls, value: str) -> str:
        if value not in {"stdio", "http"}:
            raise ValueError("transport must be 'stdio' or 'http'")
        return value

    @model_validator(mode="after")
    def requires_endpoint(self) -> "UpstreamConfig":
        if self.transport == "stdio" and not self.command:
            raise ValueError("stdio upstreams require command")
        if self.transport == "http" and not self.url:
            raise ValueError("http upstreams require url")
        return self


class MCPlexConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")
    server: ServerConfig = Field(default_factory=ServerConfig)
    routing: RoutingConfig = Field(default_factory=RoutingConfig)
    upstreams: dict[str, UpstreamConfig] = Field(default_factory=dict)


def _interpolate(value: Any) -> Any:
    if isinstance(value, str):
        return _ENV.sub(lambda match: os.environ.get(match.group(1), match.group(0)), value)
    if isinstance(value, dict):
        return {key: _interpolate(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_interpolate(item) for item in value]
    return value


def load_config(path: str | Path) -> MCPlexConfig:
    """Load, interpolate, and validate a TOML configuration file."""
    import tomllib

    with Path(path).open("rb") as config_file:
        return MCPlexConfig.model_validate(_interpolate(tomllib.load(config_file)))

