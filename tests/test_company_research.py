"""Tests for public company excerpts and the job import workflow."""

from types import SimpleNamespace

import httpx
import pytest

from job_application_mcp.modules.web import company, tools
from job_application_mcp.modules.web.models import CompanyDiscovery, JobDescription
from job_application_mcp.modules.web.parser import parse_job_page


HOME = "https://company.example.test/"
JOB = "https://jobs.example.test/42"
HOME_HTML = """
<html><title>Example Systems</title><body>
<nav><a href="/about">About us</a><a href="/customers">Customers</a>
<a href="/careers">Careers</a><a href="https://other.example.test/about">Other</a></nav>
<main><p>We build data platforms for industrial customers.</p></main>
</body></html>
"""


def test_job_uses_hiring_organization_not_job_board_name():
    html = """
    <meta property="og:site_name" content="Job Board">
    <script type="application/ld+json">
    {"@type":"JobPosting","hiringOrganization":{"name":"Example Systems",
    "url":"https://company.example.test/"}}
    </script><main><h1>Engineer</h1><p>Build pipelines.</p></main>
    """
    job = parse_job_page(html, JOB, "today")
    assert job.company == "Example Systems"
    assert job.company_url == HOME


def test_research_collects_sources_and_reports_missing_pages(monkeypatch):
    calls = []

    def fetch(url, *, allowed_host=None):
        calls.append((url, allowed_host))
        if url.endswith("/customers"):
            raise httpx.ConnectError("unavailable")
        html = HOME_HTML if url == HOME else (
            "<title>Details</title><main><p>Our teams build open data tools together.</p></main>"
        )
        return SimpleNamespace(url=url, text=html)

    monkeypatch.setattr(company, "fetch_public_page", fetch)
    result = company.research_company_pages(HOME, "Example Systems", JOB)
    assert len(result.pages) == 3
    assert calls[1:] == [
        (HOME + "about", "company.example.test"),
        (HOME + "customers", "company.example.test"),
        (HOME + "careers", "company.example.test"),
    ]
    assert "Related job posting: " + JOB in result.markdown
    assert "Source: " + HOME in result.markdown
    assert "Could not read" in result.markdown
    assert "other.example.test" not in result.markdown


def test_job_import_saves_both_files(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    job = JobDescription(
        JOB, "Engineer", "today", "Build pipelines.",
        company="Example Systems", company_url=HOME,
    )
    monkeypatch.setattr(tools, "fetch_job_description", lambda url: job)
    monkeypatch.setattr(tools, "discover_company", lambda name: CompanyDiscovery())
    monkeypatch.setattr(company, "fetch_public_page", lambda url, **kw: SimpleNamespace(url=url, text=HOME_HTML))
    result = tools.read_job_url(JOB)
    assert (tmp_path / "data/input/job_description.md").is_file()
    research = (tmp_path / "data/input/company_research.md").read_text()
    assert "Example Systems" in research and JOB in research
    assert "Unternehmensrecherche gespeichert" in result


def test_failed_research_preserves_job(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    job = JobDescription(JOB, "Engineer", "today", "Build pipelines.", company_url=HOME)
    monkeypatch.setattr(tools, "fetch_job_description", lambda url: job)

    def fail(*args):
        raise ValueError("blocked")

    monkeypatch.setattr(tools, "research_company_pages", fail)
    result = tools.read_job_url(JOB)
    assert (tmp_path / "data/input/job_description.md").is_file()
    assert not (tmp_path / "data/input/company_research.md").exists()
    assert "fehlgeschlagen" in result


def test_job_without_company_website_requests_url(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    job = JobDescription(JOB, "Engineer", "today", "Build pipelines.")
    monkeypatch.setattr(tools, "fetch_job_description", lambda url: job)
    assert "research_company" in tools.read_job_url(JOB)


def test_rejects_non_public_redirect(monkeypatch):
    from job_application_mcp.modules.web import http

    def resolve(host, port, **kwargs):
        address = "127.0.0.1" if host == "localhost" else "8.8.8.8"
        return [(None, None, None, None, (address, port))]

    monkeypatch.setattr(http.socket, "getaddrinfo", resolve)
    requests = []

    def get(url, **kwargs):
        requests.append(url)
        return httpx.Response(302, headers={"location": "http://localhost/private"})

    monkeypatch.setattr(http.httpx, "get", get)
    with pytest.raises(ValueError, match="nicht öffentliche"):
        http.fetch_public_page("https://public.example.test/")
    assert len(requests) == 1


@pytest.mark.parametrize("url", [
    "file:///etc/passwd", "http://user:password@example.test/", "http://example.test:8080/",
])
def test_rejects_invalid_public_urls(url):
    from job_application_mcp.modules.web.http import validate_public_url

    with pytest.raises(ValueError):
        validate_public_url(url)
