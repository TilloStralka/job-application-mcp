"""CV-related MCP tool implementations."""

from pathlib import Path

from job_application_mcp.modules.documents.pdf import (
    find_cv_pdfs,
    find_pdf_by_name,
    parse_cv_pdf,
)


def parse_cv(pdf_path: str | None = None) -> str:
    """Extract the text of a local CV PDF and return it as Markdown."""
    source_path = (
        Path(pdf_path)
        if pdf_path
        else find_cv_pdfs(Path("data/input"))[0]
    )
    return parse_cv_pdf(source_path).markdown


def save_cv_markdown(pdf_path: str | None = None) -> str:
    """Convert the named main CV and all other CV PDFs to Markdown.

    When an explicit PDF path is provided, retain the previous single-file
    behavior and write its result to data/input/cv.md.
    """
    if pdf_path:
        cv = parse_cv_pdf(Path(pdf_path))
        output_path = Path("data/input/cv.md")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(cv.markdown, encoding="utf-8")
        return (
            f"CV-Markdown gespeichert: {output_path.as_posix()}\n"
            f"Seiten: {cv.page_count}; extrahierte Zeichen: {len(cv.text)}"
        )

    source_paths = find_cv_pdfs(Path("data/input"))
    parsed_documents = [
        (source_path, parse_cv_pdf(source_path))
        for source_path in source_paths
    ]
    output_dir = Path("data/input")
    output_dir.mkdir(parents=True, exist_ok=True)

    converted: list[str] = []
    for index, (source_path, cv) in enumerate(parsed_documents):
        output_name = "cv_main.md" if index == 0 else f"cv_{index}.md"
        output_path = output_dir / output_name
        output_path.write_text(cv.markdown, encoding="utf-8")
        converted.append(
            f"{source_path.name} → {output_path.as_posix()} "
            f"({cv.page_count} Seiten, {len(cv.text)} Zeichen)"
        )
    return "CV-Markdown-Dateien gespeichert:\n" + "\n".join(converted)
