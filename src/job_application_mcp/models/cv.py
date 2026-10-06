"""Structured CV data models."""

from dataclasses import dataclass


@dataclass(frozen=True)
class CVDocument:
    """Extracted CV content and its Markdown representation."""

    text: str
    markdown: str
    page_count: int
