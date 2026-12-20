"""MCP server entry point."""

from mcp.server.fastmcp import FastMCP

from job_application_mcp.modules import cv, documents, web

mcp = FastMCP("job-application-mcp")
for module in (web, documents, cv):
    module.register(mcp)


def main() -> None:
    """Run the MCP server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
