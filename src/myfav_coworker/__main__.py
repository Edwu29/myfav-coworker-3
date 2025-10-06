"""CLI entry point for myfav-coworker."""

import sys
from .mcp_service.server import mcp

if __name__ == "__main__":
    mcp.run()
