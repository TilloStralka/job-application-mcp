"""Web and job import module."""

from mcp.server.fastmcp import FastMCP

from .tools import read_job_url, research_company


def register(server: FastMCP) -> None:
    """Expose the web module's MCP tools."""
    server.tool()(read_job_url)
    server.tool()(research_company)
