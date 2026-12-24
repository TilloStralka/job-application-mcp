"""LinkedIn PDF transformation tools."""

from pathlib import Path

from job_application_mcp.modules.documents.pdf import find_pdf_by_name
from job_application_mcp.modules.documents.linkedin_pdf import parse_linkedin_pdf
from .quality import require_extracted_text, write_markdown


def save_linkedin_markdown(pdf_path: str | None = None, overwrite: bool = False) -> str:
    """Extract a LinkedIn PDF and save its Markdown representation locally."""
    source_path = (
        Path(pdf_path)
        if pdf_path
        else find_pdf_by_name(Path("data/input"), "linkedin")
    )
    profile = parse_linkedin_pdf(source_path)
    require_extracted_text(profile.text, source_path.name)
    output_path = Path("data/input/linkedin_profile.md")
    write_markdown(output_path, profile.markdown, overwrite=overwrite)
    return (
        f"LinkedIn-Markdown gespeichert: {output_path.as_posix()}\n"
        f"Seiten: {profile.page_count}; "
        f"extrahierte Zeichen: {len(profile.text)}; "
        f"erkannte Abschnitte: {', '.join(profile.sections) or 'keine'}; "
        f"unklare Zuordnungen: {len(profile.uncertain_sections)}"
    )
