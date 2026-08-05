"""ASGI entry point, for running the server under your own uvicorn/gunicorn.

    uvicorn cleanjobdata_mcp.app:app --host 0.0.0.0 --port 8000 --workers 4

Multiple workers are safe because the app is built stateless by default; each
request carries its own CleanJobData key, so no worker holds user state.
`cleanjobdata-mcp --transport http` is the simpler single-process path.
"""

import os
from typing import List, Optional

from starlette.applications import Starlette

from cleanjobdata_mcp.server import mcp


def _env_flag(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in ("1", "true", "yes", "on")


def _env_list(name: str) -> List[str]:
    return [item.strip() for item in os.getenv(name, "").split(",") if item.strip()]


def create_app(
    *,
    path: Optional[str] = None,
    json_response: Optional[bool] = None,
    stateless: Optional[bool] = None,
    allowed_hosts: Optional[List[str]] = None,
    allowed_origins: Optional[List[str]] = None,
) -> Starlette:
    """Build the streamable-HTTP ASGI app. Unset arguments fall back to env vars."""
    hosts = allowed_hosts if allowed_hosts is not None else _env_list("MCP_ALLOWED_HOSTS")
    origins = allowed_origins if allowed_origins is not None else _env_list("MCP_ALLOWED_ORIGINS")

    transport_security = None
    if hosts or origins:
        from mcp.server.transport_security import TransportSecuritySettings

        transport_security = TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=hosts,
            allowed_origins=origins,
        )

    return mcp.streamable_http_app(
        streamable_http_path=path if path is not None else os.getenv("MCP_PATH", "/mcp"),
        json_response=json_response
        if json_response is not None
        else _env_flag("MCP_JSON_RESPONSE"),
        stateless_http=(not _env_flag("MCP_STATEFUL")) if stateless is None else stateless,
        transport_security=transport_security,
        host=os.getenv("HOST", "127.0.0.1"),
    )


app = create_app()
