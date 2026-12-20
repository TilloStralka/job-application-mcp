"""Synthetic Wikidata and Wikipedia discovery tests."""

import httpx

from job_application_mcp.modules.web import discovery, tools
from job_application_mcp.modules.web.models import CompanyDiscovery, CompanyResearch, JobDescription
from job_application_mcp.modules.web.parser import parse_job_page


def entity(label="Example Systems", website="https://example.test/"):
    return {
        "labels": {"de": {"value": label}},
        "descriptions": {"de": {"value": "deutsches Unternehmen"}},
        "claims": {
            "P31": [{"mainsnak": {"datavalue": {"value": {"id": "Q783794"}}}}],
            "P856": [{"mainsnak": {"datavalue": {"value": website}}}],
        },
        "sitelinks": {"dewiki": {"title": label}},
    }


def test_discovery_follows_website_and_wikipedia(monkeypatch):
    def api(endpoint, **params):
        if params["action"] == "wbsearchentities":
            return {"search": [{"id": "Q123"}]}
        if params["action"] == "wbgetentities":
            return {"entities": {"Q123": entity()}}
        return {"query": {"pages": {"1": {
            "fullurl": "https://de.wikipedia.org/wiki/Example_Systems",
            "extract": "Example Systems is a company.",
        }}}}

    monkeypatch.setattr(discovery, "_api", api)
    result = discovery.discover_company("Example Systems GmbH – careers")
    assert result.website == "https://example.test/"
    assert result.entity_url == "https://www.wikidata.org/wiki/Q123"
    assert result.wikipedia_extract == "Example Systems is a company."


def test_ambiguous_names_do_not_select_a_website(monkeypatch):
    def api(endpoint, **params):
        if params["action"] == "wbsearchentities":
            return {"search": [{"id": "Q123"}, {"id": "Q456"}]}
        return {"entities": {"Q123": entity(), "Q456": entity(website="https://other.test/")}}

    monkeypatch.setattr(discovery, "_api", api)
    result = discovery.discover_company("Example Systems")
    assert result.website is None
    assert result.warnings


def test_api_failure_is_reported(monkeypatch):
    def fail(*args, **kwargs):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(discovery, "_api", fail)
    assert "fehlgeschlagen" in discovery.discover_company("Example Systems").warnings[0]


def test_wikipedia_failure_keeps_website(monkeypatch):
    def api(endpoint, **params):
        if params["action"] == "wbsearchentities":
            return {"search": [{"id": "Q123"}]}
        if params["action"] == "wbgetentities":
            return {"entities": {"Q123": entity()}}
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(discovery, "_api", api)
    result = discovery.discover_company("Example Systems")
    assert result.website == "https://example.test/"
    assert result.warnings


def test_employer_can_be_read_from_job_text_without_schema():
    job = parse_job_page(
        "<main><h1>Engineer</h1><p>Example Systems GmbH – careers</p>"
        "<p>Build pipelines.</p></main>",
        "https://jobs.example.test/1", "today",
    )
    assert job.company == "Example Systems GmbH"


def test_job_import_prefers_discovered_website_and_saves_references(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    job = JobDescription(
        "https://jobs.example.test/1", "Engineer", "today", "Build pipelines",
        company="Example Systems", company_url="https://careers.example.test/",
    )
    match = CompanyDiscovery(
        entity_url="https://www.wikidata.org/wiki/Q123",
        website="https://example.test/",
        wikipedia_url="https://de.wikipedia.org/wiki/Example",
        wikipedia_extract="Example Systems is a company.",
    )
    monkeypatch.setattr(tools, "fetch_job_description", lambda url: job)
    monkeypatch.setattr(tools, "discover_company", lambda name: match)

    def research(url, name, job_url):
        assert url == match.website
        return CompanyResearch(name, "today", (), job_url=job_url)

    monkeypatch.setattr(tools, "research_company_pages", research)
    tools.read_job_url(job.source_url)
    markdown = (tmp_path / "data/input/company_research.md").read_text(encoding="utf-8")
    assert match.entity_url in markdown
    assert match.wikipedia_url in markdown
    assert "Kununu" in markdown
