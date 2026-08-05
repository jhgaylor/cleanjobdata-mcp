"""CleanJobData MCP Server package."""

from cleanjobdata_mcp.cli import main
from cleanjobdata_mcp.server import __version__

__all__ = ["__version__", "main"]

if __name__ == "__main__":
    main()
