"""Structured LinkedIn profile document models."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class LinkedInDocument:
    """Text extracted from a LinkedIn profile PDF."""

    text: str
    markdown: str
    page_count: int
    sections: dict[str, str] = field(default_factory=dict)
    uncertain_sections: tuple[str, ...] = ()
