"""MCP server entry point."""

from mcp.server.fastmcp import FastMCP

from job_application_mcp.tools.cv import parse_cv

mcp = FastMCP("job-application-mcp")
mcp.tool()(parse_cv)


def main() -> None:
    """Run the MCP server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
