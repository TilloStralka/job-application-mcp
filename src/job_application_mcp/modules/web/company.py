"""Collect attributable public company excerpts for the external LLM."""

from datetime import datetime, timezone
import re
from urllib.parse import urldefrag, urljoin, urlsplit

from bs4 import BeautifulSoup
import httpx

from .http import fetch_public_page
from .models import CompanyPage, CompanyResearch

_CATEGORIES = (
    ("Business", re.compile(r"about|company|unternehmen|über uns|ueber uns|leistungen|services|solutions|lösungen|products|produkte", re.I)),
    ("Customers", re.compile(r"customers|clients|references|referenzen|kunden|case studies|success stories", re.I)),
    ("Culture", re.compile(r"careers|career|karriere|culture|kultur|working at|arbeiten bei|team", re.I)),
)


def parse_company_page(html: str, url: str, category: str) -> tuple[CompanyPage, list[tuple[str, str]]]:
    """Extract short source excerpts and candidate same-host links."""
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(" ", strip=True) if soup.title else ""
    links: list[tuple[str, str]] = []
    for anchor in soup.select("a[href]"):
        target = urldefrag(urljoin(url, anchor["href"]))[0]
        parsed = urlsplit(target)
        if parsed.scheme not in {"http", "https"} or parsed.hostname != urlsplit(url).hostname:
            continue
        label = anchor.get_text(" ", strip=True) + " " + parsed.path
        for name, pattern in _CATEGORIES:
            if pattern.search(label):
                links.append((name, target))
                break

    for element in soup.select("script, style, nav, header, footer, aside, form, noscript"):
        element.decompose()
    content = soup.find("main") or soup.find("article") or soup.body or soup
    excerpts: list[str] = []
    for element in content.select("p, li"):
        if element.name == "p" and element.find_parent("li"):
            continue
        text = " ".join(element.get_text(" ", strip=True).split())
        if len(text) >= 30:
            excerpt = text[:400].rstrip()
            if excerpt not in excerpts:
                excerpts.append(excerpt)
        if len(excerpts) >= 12:
            break
    if not excerpts:
        text = " ".join(content.get_text(" ", strip=True).split())
        if text:
            excerpts.append(text[:400])
    return CompanyPage(url, title or urlsplit(url).hostname or url, category, tuple(excerpts)), links


def research_company_pages(
    company_url: str, company_name: str | None = None, job_url: str | None = None
) -> CompanyResearch:
    """Read the homepage and up to three relevant same-host pages."""
    response = fetch_public_page(company_url)
    home_url = str(response.url)
    home, links = parse_company_page(response.text, home_url, "Homepage")
    pages = [home]
    warnings: list[str] = []
    visited = {home_url}
    for category, _ in _CATEGORIES:
        target = next((url for kind, url in links if kind == category and url not in visited), None)
        if not target:
            warnings.append(f"No linked {category.lower()} page found.")
            continue
        visited.add(target)
        try:
            result = fetch_public_page(target, allowed_host=urlsplit(home_url).hostname)
            page, _ = parse_company_page(result.text, str(result.url), category)
            pages.append(page)
        except (ValueError, httpx.HTTPError) as error:
            warnings.append(f"Could not read {target}: {error}")
    return CompanyResearch(
        name=company_name or urlsplit(home_url).hostname or "Unknown",
        retrieved_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        pages=tuple(pages),
        warnings=tuple(warnings),
        job_url=job_url,
    )
