"""CV-related MCP tool implementations."""

from pathlib import Path

from job_application_mcp.parsers.pdf import find_pdf_by_name, parse_cv_pdf


def parse_cv(pdf_path: str | None = None) -> str:
    """Extract the text of a local CV PDF and return it as Markdown."""
    source_path = (
        Path(pdf_path)
        if pdf_path
        else find_pdf_by_name(Path("data/input"), "cv")
    )
    return parse_cv_pdf(source_path).markdown


def save_cv_markdown(pdf_path: str | None = None) -> str:
    """Extract a local CV PDF and save its Markdown representation locally."""
    source_path = (
        Path(pdf_path)
        if pdf_path
        else find_pdf_by_name(Path("data/input"), "cv")
    )
    cv = parse_cv_pdf(source_path)
    output_path = Path("data/input/cv.md")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(cv.markdown, encoding="utf-8")
    return (
        f"CV-Markdown gespeichert: {output_path.as_posix()}\n"
        f"Seiten: {cv.page_count}; extrahierte Zeichen: {len(cv.text)}"
    )
