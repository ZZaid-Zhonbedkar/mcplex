# Architecture

MCPlex is organized around a downstream session, a registry of namespaced
upstream capabilities, and transport-specific upstream connections.

## Request flow

1. A downstream JSON-RPC message is decoded by the protocol layer.
2. The router selects the relevant namespaced tool or resource.
3. Middleware can inspect, reject, or transform the call.
4. The multiplexer forwards the request through the selected transport.
5. The remapper translates the upstream response back to the downstream ID.

The remapper keeps `(upstream, id)` ownership explicit so concurrent upstreams
cannot collide. Session state is isolated at the downstream session boundary;
distributed deployments can use the Redis/Valkey state backend.

