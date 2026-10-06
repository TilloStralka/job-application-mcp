"""CV-related MCP tool implementations."""

from pathlib import Path

from job_application_mcp.parsers.pdf import parse_cv_pdf


def parse_cv(pdf_path: str) -> str:
    """Extract the text of a local CV PDF and return it as Markdown."""
    return parse_cv_pdf(Path(pdf_path)).markdown
