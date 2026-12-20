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
            f"- Location: {self.location or 'Unknown'}",
            "",
            "## Extracted content",
            self.content_markdown or self.text or "Unknown",
        ]
        return "\n".join(sections).rstrip() + "\n"
