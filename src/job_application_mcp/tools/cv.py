"""CV-related MCP tool implementations."""

from pathlib import Path

from job_application_mcp.parsers.pdf import parse_cv_pdf


def parse_cv(pdf_path: str) -> str:
    """Extract the text of a local CV PDF and return it as Markdown."""
    return parse_cv_pdf(Path(pdf_path)).markdown


def save_cv_markdown(pdf_path: str) -> str:
    """Extract a local CV PDF and save its Markdown representation locally."""
    cv = parse_cv_pdf(Path(pdf_path))
    output_path = Path("data/input/cv.md")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(cv.markdown, encoding="utf-8")
    return (
        f"CV-Markdown gespeichert: {output_path.as_posix()}\n"
        f"Seiten: {cv.page_count}; extrahierte Zeichen: {len(cv.text)}"
    )
