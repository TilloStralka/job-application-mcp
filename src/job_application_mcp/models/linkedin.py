"""Structured LinkedIn profile document models."""

from dataclasses import dataclass


@dataclass(frozen=True)
class LinkedInDocument:
    """Text extracted from a LinkedIn profile PDF."""

    text: str
    markdown: str
    page_count: int
