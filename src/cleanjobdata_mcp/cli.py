"""Command line entry point for the CleanJobData MCP server."""

import argparse
import os
from typing import List, Optional

from cleanjobdata_mcp.server import __version__, mcp


def _env_flag(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in ("1", "true", "yes", "on")


def _env_list(name: str) -> List[str]:
    return [item.strip() for item in os.getenv(name, "").split(",") if item.strip()]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cleanjobdata-mcp",
        description="MCP server for the CleanJobData Job API.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument(
        "--transport",
        choices=["stdio", "http"],
        default=os.getenv("MCP_TRANSPORT", "stdio"),
        help=(
            "stdio for a local client-launched server (default); "
            "http for a remote streamable-HTTP server serving many users."
        ),
    )
    parser.add_argument(
        "--host",
        default=os.getenv("HOST", "127.0.0.1"),
        help="Bind address for --transport http (default: 127.0.0.1; use 0.0.0.0 in a container).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=int(os.getenv("PORT", "8000")),
        help="Bind port for --transport http (default: 8000).",
    )
    parser.add_argument(
        "--path",
        default=os.getenv("MCP_PATH", "/mcp"),
        help="URL path the MCP endpoint is served on (default: /mcp).",
    )
    parser.add_argument(
        "--json-response",
        action="store_true",
        default=_env_flag("MCP_JSON_RESPONSE"),
        help="Return plain JSON instead of SSE for responses. Useful behind proxies that buffer.",
    )
    parser.add_argument(
        "--stateful",
        action="store_true",
        default=_env_flag("MCP_STATEFUL"),
        help=(
            "Keep per-session state in memory. Off by default: stateless requests "
            "let you run several replicas behind a load balancer."
        ),
    )
    parser.add_argument(
        "--allowed-host",
        action="append",
        default=None,
        metavar="HOST",
        help=(
            "Allowed Host header value; repeatable. Setting any --allowed-host or "
            "--allowed-origin turns on DNS-rebinding protection."
        ),
    )
    parser.add_argument(
        "--allowed-origin",
        action="append",
        default=None,
        metavar="ORIGIN",
        help="Allowed Origin header value; repeatable.",
    )
    return parser


def _transport_security(args: argparse.Namespace):
    hosts = args.allowed_host if args.allowed_host is not None else _env_list("MCP_ALLOWED_HOSTS")
    origins = (
        args.allowed_origin if args.allowed_origin is not None else _env_list("MCP_ALLOWED_ORIGINS")
    )
    if not hosts and not origins:
        return None
    from mcp.server.transport_security import TransportSecuritySettings

    return TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=hosts,
        allowed_origins=origins,
    )


def main(argv: Optional[List[str]] = None) -> None:
    args = build_parser().parse_args(argv)

    if args.transport == "stdio":
        mcp.run()
        return

    mcp.run(
        transport="streamable-http",
        host=args.host,
        port=args.port,
        streamable_http_path=args.path,
        json_response=args.json_response,
        stateless_http=not args.stateful,
        transport_security=_transport_security(args),
    )


if __name__ == "__main__":
    main()
