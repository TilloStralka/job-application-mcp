"""CV rendering module."""

from mcp.server.fastmcp import FastMCP

from .tools import build_cv_pdf


def register(server: FastMCP) -> None:
    """Expose the CV module's MCP tools."""
    server.tool()(build_cv_pdf)
