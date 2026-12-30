"""CV rendering module."""

from mcp.server.fastmcp import FastMCP

from .tools import build_cv_pdf, check_cv_layout, fit_cv_layout


def register(server: FastMCP) -> None:
    """Expose the CV module's MCP tools."""
    server.tool()(build_cv_pdf)
    server.tool()(check_cv_layout)
    server.tool()(fit_cv_layout)
