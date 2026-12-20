"""Structured job description data models."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class JobDescription:
    """Job posting content extracted from a public webpage."""

    source_url: str
    page_title: str
    retrieved_at: str
    text: str
    content_markdown: str = ""
    job_title: str | None = None
    company: str | None = None
    company_url: str | None = None
    location: str | None = None
    sections: dict[str, str] = field(default_factory=dict)

    @property
    def markdown(self) -> str:
        """Return the job posting and its source metadata as Markdown."""
        title = self.job_title or self.page_title or "Job description"
        sections = [
            f"# {title}",
            "",
            "## Source",
            f"- URL: {self.source_url}",
            f"- Page title: {self.page_title or 'Unknown'}",
            f"- Retrieved at: {self.retrieved_at}",
            f"- Company: {self.company or 'Unknown'}",
            f"- Company website: {self.company_url or 'Unknown'}",
            f"- Location: {self.location or 'Unknown'}",
            "",
            "## Extracted content",
            self.content_markdown or self.text or "Unknown",
        ]
        return "\n".join(sections).rstrip() + "\n"


@dataclass(frozen=True)
class CompanyPage:
    """Public company page content, retained with its source."""

    url: str
    title: str
    category: str
    excerpts: tuple[str, ...]


@dataclass(frozen=True)
class CompanyDiscovery:
    """A matched Wikidata entity and its linked public sources."""

    entity_url: str | None = None
    website: str | None = None
    wikipedia_url: str | None = None
    wikipedia_extract: str | None = None
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class CompanyResearch:
    """Source material for the external client's company assessment."""

    name: str
    retrieved_at: str
    pages: tuple[CompanyPage, ...]
    warnings: tuple[str, ...] = ()
    job_url: str | None = None
    discovery: CompanyDiscovery | None = None

    @property
    def markdown(self) -> str:
        lines = [
            f"# Company research: {self.name}",
            "",
            f"- Retrieved at: {self.retrieved_at}",
            "",
            "## Public source excerpts",
            "",
            "These excerpts are source material. Assess culture and positioning "
            "with the external LLM, citing the sources and marking uncertainty.",
        ]
        if self.job_url:
            lines.insert(3, f"- Related job posting: {self.job_url}")
        for page in self.pages:
            lines.extend([
                "",
                f"### {page.category}: {page.title}",
                f"- Source: {page.url}",
                "",
                *[f"- {excerpt}" for excerpt in page.excerpts],
            ])
        if self.discovery:
            if self.discovery.entity_url:
                lines.extend(["", "## Wikidata", f"- Source: {self.discovery.entity_url}"])
            if self.discovery.website:
                lines.append(f"- Listed website: {self.discovery.website}")
            if self.discovery.wikipedia_url:
                lines.extend([
                    "", "## Wikipedia",
                    f"- Source: {self.discovery.wikipedia_url}",
                    "- Text license: [CC BY-SA](https://creativecommons.org/licenses/by-sa/4.0/) "
                    "(see article for attribution and terms).",
                    "", self.discovery.wikipedia_extract or "Article extract unavailable.",
                ])
            if self.discovery.warnings:
                lines.extend(["", "## Discovery limitations", *[f"- {w}" for w in self.discovery.warnings]])
        from urllib.parse import urlencode
        search_name = self.name.split(" – ", 1)[0].split(" — ", 1)[0]
        query = urlencode({"q": f"site:kununu.com/de/ {search_name}"})
        lines.extend([
            "", "## Kununu",
            f"- [Search for {self.name} on Kununu via web search](https://www.google.com/search?{query})",
            "- Verify the employer and location manually. Ratings were not retrieved.",
        ])
        if self.warnings:
            lines.extend(["", "## Limitations", *[f"- {w}" for w in self.warnings]])
        return "\n".join(lines).rstrip() + "\n"
