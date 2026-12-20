"""Tests for public job webpage extraction using synthetic HTML."""

from unittest.mock import MagicMock

import httpx
import pytest

from job_application_mcp.modules.web.parser import fetch_job_description, parse_job_page
from job_application_mcp.modules.web.tools import read_job_url
from job_application_mcp.modules.web.models import JobDescription

JOB_URL = "https://jobs.example.test/data-engineer"
FETCHED_AT = "2026-10-17T10:00:00+00:00"
JOB_HTML = """
<html>
  <head>
    <title>Data Engineer | Example Careers</title>
    <meta property="og:title" content="Data Engineer at Example">
    <meta property="og:site_name" content="Example Company">
    <script type="application/ld+json">
      {"@type":"JobPosting","title":"Data Engineer","hiringOrganization":{"name":"Example Company","url":"https://company.example.test"},"jobLocation":{"address":{"addressLocality":"Berlin"}}}
    </script>
  </head>
  <body>
    <nav>Navigation links</nav>
    <main>
      <h1>Data Engineer</h1>
      <p>Location: Berlin</p>
      <h2>Responsibilities</h2>
      <ul><li>Build sample data pipelines.</li></ul>
      <h2>Qualifications</h2>
      <p>Experience with Python is required.</p>
      <h2>Technologies</h2>
      <p>Python and SQL.</p>
    </main>
    <footer>Footer links</footer>
  </body>
</html>
"""


def test_parse_job_page_returns_metadata_content_and_markdown():
    job = parse_job_page(JOB_HTML, JOB_URL, FETCHED_AT)

    assert job.source_url == JOB_URL
    assert job.page_title == "Data Engineer at Example"
    assert job.job_title == "Data Engineer"
    assert job.company == "Example Company"
    assert job.company_url == "https://company.example.test"
    assert job.location == "Berlin"
    assert job.retrieved_at == FETCHED_AT
    assert "Navigation links" not in job.text
    assert "Footer links" not in job.text
    assert job.sections == {
        "tasks": "Build sample data pipelines.",
        "qualifications": "Experience with Python is required.",
        "technologies": "Python and SQL.",
    }
    assert "# Data Engineer" in job.markdown
    assert f"- URL: {JOB_URL}" in job.markdown
    assert "- Company: Example Company" in job.markdown
    assert "## Responsibilities" in job.markdown


def test_fetch_job_description_uses_http_response(monkeypatch):
    monkeypatch.setattr("job_application_mcp.modules.web.http.validate_public_url", lambda url: None)
    response = MagicMock()
    response.is_redirect = False
    response.content = JOB_HTML.encode()
    response.text = JOB_HTML
    response.url = JOB_URL
    response.raise_for_status.return_value = None
    monkeypatch.setattr("httpx.get", MagicMock(return_value=response))

    result = fetch_job_description(JOB_URL)

    assert result.job_title == "Data Engineer"
    assert result.source_url == JOB_URL
    assert result.retrieved_at
    response.raise_for_status.assert_called_once()


def test_fetch_job_description_reports_http_errors(monkeypatch):
    monkeypatch.setattr("job_application_mcp.modules.web.http.validate_public_url", lambda url: None)
    monkeypatch.setattr(
        "httpx.get",
        MagicMock(side_effect=httpx.ConnectError("connection refused")),
    )

    with pytest.raises(RuntimeError, match="konnte nicht abgerufen werden"):
        fetch_job_description(JOB_URL)


def test_parse_job_page_reports_missing_main_content():
    html = "<html><body><nav>Only navigation</nav></body></html>"

    with pytest.raises(ValueError, match="Kein Hauptinhalt"):
        parse_job_page(html, JOB_URL, FETCHED_AT)


def test_parse_job_page_reports_empty_main_content():
    html = "<html><body><main><nav>Navigation only</nav></main></body></html>"

    with pytest.raises(ValueError, match="keinen lesbaren"):
        parse_job_page(html, JOB_URL, FETCHED_AT)


def test_standalone_paragraph_headings_are_recognized():
    html = """<main><h1>Platform Engineer</h1>
    <p>Meine Aufgaben</p><p>Build pipelines.</p>
    <p>Meine Kompetenzen</p><p>Python experience.</p>
    <p>Kein Muss, aber von Vorteil</p><p>Grid experience.</p></main>"""
    job = parse_job_page(html, JOB_URL, FETCHED_AT)
    assert job.sections == {
        "tasks": "Build pipelines.",
        "qualifications": "Python experience.",
        "preferred": "Grid experience.",
    }


def test_read_job_url_saves_markdown_and_reports_summary(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    job = JobDescription(
        source_url=JOB_URL,
        page_title="Data Engineer",
        retrieved_at=FETCHED_AT,
        text="Synthetic posting",
        job_title="Data Engineer",
        sections={"tasks": "Synthetic task"},
    )
    monkeypatch.setattr(
        "job_application_mcp.modules.web.tools.fetch_job_description",
        lambda url: job,
    )

    result = read_job_url(JOB_URL)

    saved_markdown = tmp_path / "data/input/job_description.md"
    assert saved_markdown.read_text(encoding="utf-8") == job.markdown
    assert "data/input/job_description.md" in result
    assert "Erkannte Abschnitte: tasks" in result
    assert "Extrahierte Zeichen: 17" in result
