"""Webpage-related MCP tool implementations."""

from pathlib import Path

from job_application_mcp.modules.web.parser import fetch_job_description


def read_job_url(url: str) -> str:
    """Fetch a public job posting and save it as local Markdown."""
    job = fetch_job_description(url)
    output_path = Path("data/input/job_description.md")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(job.markdown, encoding="utf-8")

    recognized = ", ".join(sorted(job.sections)) or "keine benannten Abschnitte"
    return (
        f"Stellenanzeige gespeichert: {output_path.as_posix()}\n"
        f"Titel: {job.job_title or job.page_title or 'Unbekannt'}\n"
        f"Erkannte Abschnitte: {recognized}\n"
        f"Extrahierte Zeichen: {len(job.text)}"
    )
