"""Public job webpage retrieval and content extraction."""

from datetime import datetime, timezone
import json
import re
from urllib.parse import urlparse

from bs4 import BeautifulSoup, Tag
import httpx

from job_application_mcp.modules.web.http import fetch_public_page
from job_application_mcp.modules.web.models import JobDescription

_MAIN_CONTENT_SELECTORS = (
    ".description-widget",
    '[class*="job-description" i]',
    "main",
    "article",
    '[role="main"]',
    '[itemtype*="JobPosting"]',
    '[id*="job-detail" i]',
    '[class*="job-detail" i]',
    '[id*="job-content" i]',
    '[class*="job-content" i]',
)
_REMOVE_SELECTORS = (
    "script",
    "style",
    "noscript",
    "nav",
    "footer",
    "header",
    "aside",
    "form",
    "button",
    '[role="navigation"]',
)
_SECTION_PATTERNS = {
    "tasks": re.compile(
        r"aufgaben|tätigkeiten|responsibilit|your role|the role|"
        r"stellenbeschreibung|job description"
    ),
    "qualifications": re.compile(
        r"qualifications?|qualifikation(?:en)?|requirements?|dein profil|meine kompetenzen|anforderungen|"
        r"was bringst du mit|your profile|what you bring"
    ),
    "technologies": re.compile(
        r"technolog|tech stack|technical skills|technische kenntnisse"
    ),
}
_STANDALONE_HEADINGS = {
    "meine aufgaben": "tasks",
    "deine aufgaben": "tasks",
    "responsibilities": "tasks",
    "meine kompetenzen": "qualifications",
    "dein profil": "qualifications",
    "your profile": "qualifications",
    "kein muss, aber von vorteil": "preferred",
    "nice to have": "preferred",
}


def parse_job_page(html: str, source_url: str, retrieved_at: str) -> JobDescription:
    """Extract a job posting from HTML without retaining page navigation."""
    soup = BeautifulSoup(html, "html.parser")
    job_posting = _job_posting_data(soup)
    page_title = _meta_content(soup, "og:title") or (
        soup.title.get_text(" ", strip=True) if soup.title else ""
    )
    job_title = soup.find("h1")
    job_title_text = (
        job_title.get_text(" ", strip=True)
        if job_title
        else _nonempty_string(job_posting.get("title")) if job_posting else None
    )
    company = (
        _organization_name(job_posting.get("hiringOrganization"))
        if job_posting
        else None
    )
    location = _job_location(job_posting.get("jobLocation")) if job_posting else None

    content = _find_main_content(soup)
    if content is None:
        description = job_posting.get("description") if job_posting else None
        if isinstance(description, str) and description.strip():
            content = BeautifulSoup(description, "html.parser")
            content = content.body or content
    if content is None:
        raise ValueError(
            "Kein Hauptinhalt der Stellenanzeige gefunden. "
            "Die Seite ist möglicherweise JavaScript-abhängig oder nicht zugänglich."
        )

    text, markdown_body, sections = _extract_content(content)
    if not text:
        raise ValueError(
            "Die Seite wurde abgerufen, enthält aber keinen lesbaren "
            "Stellenanzeigeninhalt."
        )
    if not page_title:
        page_title = job_title_text or ""
    if not company:
        company = _employer_from_text(text)

    return JobDescription(
        source_url=source_url,
        page_title=page_title,
        retrieved_at=retrieved_at,
        text=text,
        content_markdown=markdown_body,
        job_title=job_title_text,
        company=company,
        company_url=_organization_url(job_posting.get("hiringOrganization")) if job_posting else None,
        location=location,
        sections=sections,
    )


def fetch_job_description(url: str) -> JobDescription:
    """Fetch and parse a public HTTP(S) job posting."""
    try:
        response = fetch_public_page(url)
    except httpx.HTTPError as error:
        raise RuntimeError(
            f"Die Stellenanzeigen-URL konnte nicht abgerufen werden: {error}"
        ) from error

    retrieved_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    return parse_job_page(response.text, str(response.url), retrieved_at)


def _meta_content(soup: BeautifulSoup, property_name: str) -> str | None:
    meta = soup.find("meta", attrs={"property": property_name})
    if not meta:
        meta = soup.find("meta", attrs={"name": property_name})
    content = meta.get("content", "").strip() if meta else ""
    return content or None


def _find_main_content(soup: BeautifulSoup) -> Tag | None:
    for selector in _MAIN_CONTENT_SELECTORS:
        candidates = soup.select(selector)
        if candidates:
            return max(candidates, key=lambda candidate: len(candidate.get_text(" ", strip=True)))
    return None


def _extract_content(content: Tag) -> tuple[str, str, dict[str, str]]:
    for element in content.select(", ".join(_REMOVE_SELECTORS)):
        element.decompose()

    plain_parts: list[str] = []
    markdown_parts: list[str] = []
    section_parts: dict[str, list[str]] = {}
    active_section: str | None = None
    seen_blocks: set[str] = set()

    for element in content.find_all(["h1", "h2", "h3", "h4", "p", "li", "div"]):
        if element.name == "div" and not any(
            class_name.startswith("jobad-")
            for class_name in element.get("class", [])
        ):
            continue
        if element.name == "p" and element.find_parent("li"):
            continue
        if element.name == "div":
            value = " ".join(
                text.strip()
                for text in element.find_all(string=True, recursive=False)
                if text.strip()
            )
        else:
            value = element.get_text(" ", strip=True)
        if not value or value in seen_blocks:
            continue
        seen_blocks.add(value)

        standalone_section = _STANDALONE_HEADINGS.get(value.casefold().rstrip(":"))
        if element.name == "p" and standalone_section:
            plain_parts.append(value)
            markdown_parts.append(f"## {value}")
            active_section = standalone_section
            continue

        if element.name in {"h1", "h2", "h3", "h4", "div"}:
            plain_parts.append(value)
            heading_level = (
                int(element.name[1]) if element.name.startswith("h") else 2
            )
            markdown_parts.append(f"{'#' * heading_level} {value}")
            active_section = _section_name(value)
            continue

        plain_parts.append(value)
        markdown_parts.append(f"- {value}" if element.name == "li" else value)
        if active_section:
            section_parts.setdefault(active_section, []).append(value)

    sections = {
        name: "\n".join(values)
        for name, values in section_parts.items()
    }
    return "\n".join(plain_parts), "\n\n".join(markdown_parts), sections


def _section_name(heading: str) -> str | None:
    normalized = heading.casefold()
    for name, pattern in _SECTION_PATTERNS.items():
        if pattern.search(normalized):
            return name
    return None


def _job_posting_data(soup: BeautifulSoup) -> dict[str, object] | None:
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            data = json.loads(script.string or script.get_text())
        except (json.JSONDecodeError, TypeError):
            continue

        records = data if isinstance(data, list) else [data]
        while records:
            record = records.pop()
            if not isinstance(record, dict):
                continue
            graph = record.get("@graph")
            if isinstance(graph, list):
                records.extend(graph)
            record_type = record.get("@type")
            if record_type == "JobPosting" or (
                isinstance(record_type, list) and "JobPosting" in record_type
            ):
                return record
    return None


def _nonempty_string(value: object) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def _organization_name(value: object) -> str | None:
    if isinstance(value, dict):
        return _nonempty_string(value.get("name"))
    if isinstance(value, list):
        for organization in value:
            name = _organization_name(organization)
            if name:
                return name
    return None


def _employer_from_text(text: str) -> str | None:
    """Recognize explicitly labelled employers or an early legal company name."""
    for line in text.splitlines()[:8]:
        labelled = re.match(r"^(?:Arbeitgeber|Employer|Company|Unternehmen)\s*:\s*(.+)$", line, re.I)
        if labelled:
            return labelled.group(1).strip()[:150]
        legal_name = re.match(
            r"^(.{2,100}?\b(?:GmbH|AG|SE|Ltd\.?|Inc\.?|LLC))(?=\s|$|[–—,])",
            line, re.I,
        )
        if legal_name:
            return legal_name.group(1).strip()
    return None


def _organization_url(value: object) -> str | None:
    """Use only the hiring organization's declared website."""
    if isinstance(value, dict):
        url = _nonempty_string(value.get("url"))
        if url and urlparse(url).scheme in {"http", "https"} and urlparse(url).hostname:
            return url
    if isinstance(value, list):
        for organization in value:
            url = _organization_url(organization)
            if url:
                return url
    return None


def _job_location(value: object) -> str | None:
    if isinstance(value, list):
        locations = [_job_location(location) for location in value]
        return ", ".join(location for location in locations if location) or None
    if not isinstance(value, dict):
        return None
    address = value.get("address")
    if not isinstance(address, dict):
        return _nonempty_string(value.get("name"))
    parts = [
        _nonempty_string(address.get(key))
        for key in ("addressLocality", "addressRegion", "addressCountry")
    ]
    return ", ".join(part for part in parts if part) or None
