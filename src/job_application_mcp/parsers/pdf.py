"""PDF parsing helpers for CV documents."""

from pathlib import Path

import pymupdf

from job_application_mcp.models.cv import CVDocument


def parse_cv_pdf(pdf_path: Path) -> CVDocument:
    """Extract page text from a PDF and return a clean Markdown representation."""
    with pymupdf.open(pdf_path) as document:
        page_text = [page.get_text("text").strip() for page in document]
        text = "\n\n".join(content for content in page_text if content)

    markdown = f"# CV\n\n{text}" if text else "# CV\n"
    return CVDocument(text=text, markdown=markdown, page_count=len(page_text))
