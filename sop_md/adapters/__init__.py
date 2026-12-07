"""Host adapters (CLI & stdio MCP) bridging external agents/shells onto sop_md.core."""

from __future__ import annotations

from .cli import main
from .mcp_server import (
    MCP_SERVER_INSTRUCTIONS,
    MCP_TOOLS_SPEC,
    cmd_mcp,
    handle_mcp_request,
)

__all__ = [
    "MCP_SERVER_INSTRUCTIONS",
    "MCP_TOOLS_SPEC",
    "cmd_mcp",
    "handle_mcp_request",
    "main",
]
