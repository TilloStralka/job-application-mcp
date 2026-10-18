"""PDF parsing helpers for CV documents."""

from pathlib import Path

import pymupdf

from job_application_mcp.models.cv import CVDocument
from job_application_mcp.models.linkedin import LinkedInDocument


def find_pdf_by_name(directory: Path, keyword: str) -> Path:
    """Find the single PDF whose filename contains a keyword, ignoring case."""
    if not directory.is_dir():
        raise FileNotFoundError(
            f"Der Ordner {directory.as_posix()} wurde nicht gefunden."
        )
    matches = sorted(
        path
        for path in directory.iterdir()
        if path.is_file()
        and path.suffix.casefold() == ".pdf"
        and keyword.casefold() in path.name.casefold()
    )
    if not matches:
        raise FileNotFoundError(
            f"Kein PDF mit „{keyword}“ im Dateinamen in {directory.as_posix()} gefunden."
        )
    if len(matches) > 1:
        raise ValueError(
            f"Mehrere PDFs enthalten „{keyword}“ im Dateinamen. "
            "Bitte nur ein passendes PDF in data/input/ ablegen."
        )
    return matches[0]


def parse_cv_pdf(pdf_path: Path) -> CVDocument:
    """Extract page text from a PDF and return a clean Markdown representation."""
    text, page_count = _extract_pdf_text(pdf_path)
    markdown = f"# CV\n\n{text}" if text else "# CV\n"
    return CVDocument(text=text, markdown=markdown, page_count=page_count)


def parse_linkedin_pdf(pdf_path: Path) -> LinkedInDocument:
    """Extract a LinkedIn profile PDF and return its text as Markdown."""
    text, page_count = _extract_pdf_text(pdf_path)
    markdown = f"# LinkedIn-Profil\n\n{text}" if text else "# LinkedIn-Profil\n"
    return LinkedInDocument(text=text, markdown=markdown, page_count=page_count)


def _extract_pdf_text(pdf_path: Path) -> tuple[str, int]:
    with pymupdf.open(pdf_path) as document:
        page_text = [page.get_text("text").strip() for page in document]
    text = "\n\n".join(content for content in page_text if content)
    return text, len(page_text)
