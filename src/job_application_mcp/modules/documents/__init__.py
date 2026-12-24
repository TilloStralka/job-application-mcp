"""Local CV and LinkedIn document import module."""

from mcp.server.fastmcp import FastMCP

from .cv_tools import parse_cv, save_cv_markdown
from .linkedin_tools import save_linkedin_markdown
from .linkedin_review import prepare_linkedin_review, save_linkedin_recommendations


def register(server: FastMCP) -> None:
    """Expose the document module's MCP tools."""
    for tool in (
        parse_cv, save_cv_markdown, save_linkedin_markdown,
        prepare_linkedin_review, save_linkedin_recommendations,
    ):
        server.tool()(tool)
