"""CV-related MCP tool implementations."""

from pathlib import Path

from job_application_mcp.modules.documents.pdf import (
    find_cv_pdfs,
    find_pdf_by_name,
    parse_cv_pdf,
)
from .quality import check_output_paths, require_extracted_text, write_markdown


def parse_cv(pdf_path: str | None = None) -> str:
    """Extract the text of a local CV PDF and return it as Markdown."""
    source_path = (
        Path(pdf_path)
        if pdf_path
        else find_cv_pdfs(Path("data/input"))[0]
    )
    cv = parse_cv_pdf(source_path)
    require_extracted_text(cv.text, source_path.name)
    return cv.markdown


def save_cv_markdown(pdf_path: str | None = None, overwrite: bool = False) -> str:
    """Convert the named main CV and all other CV PDFs to Markdown.

    When an explicit PDF path is provided, retain the previous single-file
    behavior and write its result to data/input/cv.md.
    """
    if pdf_path:
        cv = parse_cv_pdf(Path(pdf_path))
        require_extracted_text(cv.text, Path(pdf_path).name)
        output_path = Path("data/input/cv.md")
        write_markdown(output_path, cv.markdown, overwrite=overwrite)
        return (
            f"CV-Markdown gespeichert: {output_path.as_posix()}\n"
            f"Seiten: {cv.page_count}; extrahierte Zeichen: {len(cv.text)}"
        )

    source_paths = find_cv_pdfs(Path("data/input"))
    parsed_documents = [
        (source_path, parse_cv_pdf(source_path))
        for source_path in source_paths
    ]
    for source_path, cv in parsed_documents:
        require_extracted_text(cv.text, source_path.name)
    output_dir = Path("data/input")
    output_paths = [
        output_dir / ("cv_main.md" if index == 0 else f"cv_{index}.md")
        for index in range(len(parsed_documents))
    ]
    check_output_paths(output_paths, overwrite=overwrite)

    converted: list[str] = []
    for index, (source_path, cv) in enumerate(parsed_documents):
        output_path = output_paths[index]
        write_markdown(output_path, cv.markdown, overwrite=overwrite)
        converted.append(
            f"{source_path.name} → {output_path.as_posix()} "
            f"({cv.page_count} Seiten, {len(cv.text)} Zeichen)"
        )
    return "CV-Markdown-Dateien gespeichert:\n" + "\n".join(converted)
