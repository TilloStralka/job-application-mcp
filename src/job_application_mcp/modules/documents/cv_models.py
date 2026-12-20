"""Structured CV data models."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class CVDocument:
    """Extracted CV content and its Markdown representation."""

    text: str
    markdown: str
    page_count: int
    sections: dict[str, str] = field(default_factory=dict)
    uncertain_sections: tuple[str, ...] = ()
