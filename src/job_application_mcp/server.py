"""MCP server entry point."""

from mcp.server.fastmcp import FastMCP

from job_application_mcp.tools.analysis import check_analysis_inputs
from job_application_mcp.tools.cv import parse_cv, save_cv_markdown
from job_application_mcp.tools.linkedin import save_linkedin_markdown
from job_application_mcp.tools.web import read_job_url

mcp = FastMCP("job-application-mcp")
mcp.tool()(check_analysis_inputs)
mcp.tool()(parse_cv)
mcp.tool()(save_cv_markdown)
mcp.tool()(save_linkedin_markdown)
mcp.tool()(read_job_url)


def main() -> None:
    """Run the MCP server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
