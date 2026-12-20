"""Webpage-related MCP tool implementations."""

from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import httpx

from .company import research_company_pages
from .discovery import discover_company
from .models import CompanyResearch
from job_application_mcp.modules.web.parser import fetch_job_description


def research_company(
    company_url: str, company_name: str | None = None, job_url: str | None = None
) -> str:
    """Collect public company source excerpts in company_research.md."""
    research = research_company_pages(company_url, company_name, job_url)
    return _save_research(research)


def _save_research(research: CompanyResearch) -> str:
    output_path = Path("data/input/company_research.md")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(research.markdown, encoding="utf-8")
    warnings = len(research.warnings) + (
        len(research.discovery.warnings) if research.discovery else 0
    )
    return (
        f"Unternehmensrecherche gespeichert: {output_path.as_posix()}\n"
        f"Quellseiten: {len(research.pages)}; Hinweise: {warnings}"
    )


def read_job_url(url: str, company_url: str | None = None) -> str:
    """Save a public job posting and, when available, company source excerpts."""
    job = fetch_job_description(url)
    output_path = Path("data/input/job_description.md")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(job.markdown, encoding="utf-8")

    recognized = ", ".join(sorted(job.sections)) or "keine benannten Abschnitte"
    summary = (
        f"Stellenanzeige gespeichert: {output_path.as_posix()}\n"
        f"Titel: {job.job_title or job.page_title or 'Unbekannt'}\n"
        f"Erkannte Abschnitte: {recognized}\n"
        f"Extrahierte Zeichen: {len(job.text)}"
    )
    discovery = discover_company(job.company) if job.company else None
    website = company_url or (discovery.website if discovery else None) or job.company_url
    if not website and not discovery:
        return summary + "\nKeine Firmenwebsite erkannt. Mit research_company ergänzen."
    name = job.company or "Unknown"
    try:
        if website:
            research = research_company_pages(website, name, job.source_url)
        else:
            research = CompanyResearch(
                name=name, retrieved_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                pages=(), job_url=job.source_url,
                warnings=("Keine Unternehmenswebsite gefunden.",),
            )
    except (ValueError, RuntimeError, httpx.HTTPError, OSError) as error:
        if not discovery:
            return summary + f"\nUnternehmensrecherche fehlgeschlagen: {error}"
        research = CompanyResearch(
            name=name, retrieved_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            pages=(), job_url=job.source_url,
            warnings=(f"Unternehmenswebsite konnte nicht gelesen werden: {error}",),
        )
    return summary + "\n" + _save_research(replace(research, discovery=discovery))
