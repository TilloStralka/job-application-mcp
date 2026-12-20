"""Layout-aware text extraction for LinkedIn profile PDFs."""

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
import re
from typing import Iterable

import pymupdf

from job_application_mcp.modules.documents.linkedin_models import LinkedInDocument

_SECTION_NAMES = {
    "profile": "Profil und berufliche Position",
    "contact": "Kontakt",
    "summary": "Zusammenfassung",
    "skills": "Top-Kenntnisse",
    "certifications": "Zertifizierungen",
    "experience": "Berufserfahrung",
    "education": "Ausbildung",
    "unclear": "Nicht eindeutig zugeordnet",
}
_SECTION_HEADINGS = {
    "contact": {"contact", "contact information", "kontakt", "kontaktdaten"},
    "summary": {"summary", "about", "about me", "zusammenfassung", "über mich"},
    "skills": {"top skills", "top-skills", "top kenntnisse", "top-kenntnisse"},
    "certifications": {
        "certifications",
        "licenses & certifications",
        "licenses and certifications",
        "zertifikate",
        "zertifizierungen",
    },
    "experience": {"experience", "berufserfahrung", "professional experience"},
    "education": {"education", "ausbildung"},
}
_DATE_LINE = re.compile(
    r"(?:\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|"
    r"dec(?:ember)?|jan\.|feb\.|märz|mai|juni|juli|okt\.?|dez\.?)\b.*\b20\d{2}\b"
    r"|\b(?:19|20)\d{2}\s*(?:[-–—]|to|bis)\s*"
    r"(?:(?:19|20)\d{2}|present|current|heute|jetzt)\b"
    r"|\b(?:19|20)\d{2}\s*[-–—]\s*(?:present|current|heute|jetzt)\b)",
    re.IGNORECASE,
)
_PAGE_NUMBER = re.compile(
    r"^(?:(?:page|seite)\s*)?\d{1,2}(?:\s*(?:/|of|von)\s*\d{1,2})?$",
    re.IGNORECASE,
)
_BULLET = re.compile(r"^(?:[•●▪◦‣⁃*-]\s+)")
_TERMINAL = re.compile(r"""[.!?;:。！？]$""")
_OTHER_HEADING_NAMES = {
    "awards",
    "honors & awards",
    "honours & awards",
    "languages",
    "projects",
    "publications",
    "volunteering",
}


@dataclass(frozen=True)
class _Word:
    text: str
    x0: float
    y0: float
    x1: float
    y1: float


@dataclass(frozen=True)
class _Line:
    text: str
    page: int
    column: int
    x0: float
    y0: float
    x1: float
    y1: float


def parse_linkedin_pdf(pdf_path: Path) -> LinkedInDocument:
    """Extract and structure a LinkedIn PDF while preserving original wording."""
    pages: list[tuple[float, float, list[tuple[float, ...]]]] = []
    with pymupdf.open(pdf_path) as document:
        for page in document:
            pages.append(
                (
                    page.rect.width,
                    page.rect.height,
                    page.get_text("words", sort=False),
                )
            )
    return parse_linkedin_word_pages(pages)


def parse_linkedin_word_pages(
    pages: Iterable[tuple[float, float, list[tuple[float, ...]]]],
) -> LinkedInDocument:
    """Structure page dimensions and word boxes; also used with synthetic tests."""
    sections: dict[str, list[_Line]] = defaultdict(list)
    uncertain_sections: list[str] = []
    main_column_section: str | None = None
    page_count = 0

    for page_number, (width, height, raw_words) in enumerate(pages, 1):
        page_count = page_number
        words = [
            _Word(str(word[4]), float(word[0]), float(word[1]), float(word[2]), float(word[3]))
            for word in raw_words
            if len(word) >= 5 and str(word[4]).strip()
        ]
        if not words:
            continue

        split_x = _find_column_split(words, width)
        columns: dict[int, list[_Word]] = defaultdict(list)
        for word in words:
            column = int(split_x is not None and (word.x0 + word.x1) / 2 > split_x)
            columns[column].append(word)

        column_ids = sorted(columns)
        multi_column = len(column_ids) > 1
        for column_position, column_id in enumerate(column_ids):
            column_words = columns[column_id]
            is_main = (
                column_position == len(column_ids) - 1
                and (
                    multi_column
                    or min(word.x0 for word in column_words) >= width * 0.18
                )
            )
            active_section = main_column_section if is_main else None
            for line in _make_lines(column_words, page_number, column_id):
                if _is_page_number(line, height):
                    continue
                heading_section = _section_for_heading(line.text)
                if heading_section:
                    active_section = heading_section
                    continue
                if _is_other_heading(line.text):
                    active_section = "unclear"
                    uncertain_sections.append(line.text)
                    continue
                section = active_section or ("profile" if is_main else "unclear")
                sections[section].append(line)
            if is_main:
                main_column_section = active_section

    rendered_sections = {
        key: _render_lines(lines, key)
        for key, lines in sections.items()
        if lines
    }
    markdown_sections = []
    for key in _SECTION_NAMES:
        body = rendered_sections.get(key)
        if body:
            markdown_sections.append(f"## {_SECTION_NAMES[key]}\n\n{body}")

    markdown = "# LinkedIn-Profil\n\n" + "\n\n".join(markdown_sections)
    missing_sections = set(_SECTION_NAMES) - {"unclear"} - set(rendered_sections)
    if uncertain_sections or missing_sections:
        markdown += (
            "\n\n> Hinweis: Nicht eindeutig zugeordnete Inhalte werden "
            "gekennzeichnet. Fehlende erwartete Rubriken werden nicht ergänzt."
        )
    if rendered_sections.get("experience"):
        markdown += (
            "\n\n> Hinweis: Innerhalb der Berufsstationen werden erkannte "
            "Zeiträume markiert. Andere Originalangaben bleiben zusammen, "
            "werden aber nicht automatisch Arbeitgeber, Position oder Standort "
            "zugeordnet."
        )
    if page_count == 0:
        markdown = "# LinkedIn-Profil\n\n> Keine auslesbaren PDF-Seiten gefunden.\n"

    return LinkedInDocument(
        text="\n".join(
            line.text for lines in sections.values() for line in lines
        ),
        markdown=markdown.rstrip() + "\n",
        page_count=page_count,
        sections=rendered_sections,
        uncertain_sections=tuple(dict.fromkeys(uncertain_sections)),
    )


def _find_column_split(words: list[_Word], width: float) -> float | None:
    x_step = 3.0
    y_step = 6.0
    x_bins = int(width / x_step) + 1
    active_rows: set[int] = set()
    occupied: set[tuple[int, int]] = set()
    for word in words:
        first_y = max(0, int(word.y0 / y_step))
        last_y = max(first_y, int(word.y1 / y_step))
        first_x = max(0, int(word.x0 / x_step))
        last_x = min(x_bins - 1, int(word.x1 / x_step))
        for y_bin in range(first_y, last_y + 1):
            active_rows.add(y_bin)
            for x_bin in range(first_x, last_x + 1):
                occupied.add((x_bin, y_bin))

    if len(active_rows) < 2:
        return None
    min_side_words = max(8, int(len(words) * 0.08))
    candidates: list[tuple[int, int, int]] = []
    start = None
    for x_bin in range(int(width * 0.15 / x_step), int(width * 0.85 / x_step)):
        row_occupancy = sum((x_bin, y_bin) in occupied for y_bin in active_rows)
        is_gutter = row_occupancy / len(active_rows) <= 0.08
        if is_gutter and start is None:
            start = x_bin
        elif not is_gutter and start is not None:
            if (x_bin - start) * x_step >= max(18.0, width * 0.03):
                candidates.append((start, x_bin, row_occupancy))
            start = None
    end_bin = int(width * 0.85 / x_step)
    if start is not None and (end_bin - start) * x_step >= max(18.0, width * 0.03):
        candidates.append((start, end_bin, 0))

    valid = []
    for start, end, _ in candidates:
        split_x = (start + end) * x_step / 2
        left_count = sum((word.x0 + word.x1) / 2 <= split_x for word in words)
        right_count = len(words) - left_count
        if left_count >= min_side_words and right_count >= min_side_words:
            valid.append((end - start, split_x))
    return max(valid)[1] if valid else None


def _make_lines(words: list[_Word], page: int, column: int) -> list[_Line]:
    rows: list[list[_Word]] = []
    for word in sorted(words, key=lambda item: ((item.y0 + item.y1) / 2, item.x0)):
        center_y = (word.y0 + word.y1) / 2
        matching_row = next(
            (
                row
                for row in reversed(rows)
                if abs((row[0].y0 + row[0].y1) / 2 - center_y) <= 3.0
            ),
            None,
        )
        if matching_row is None:
            rows.append([word])
        else:
            matching_row.append(word)

    lines = []
    for row in rows:
        row.sort(key=lambda item: item.x0)
        text = _join_words(word.text for word in row)
        if text:
            lines.append(
                _Line(
                    text=text,
                    page=page,
                    column=column,
                    x0=min(word.x0 for word in row),
                    y0=min(word.y0 for word in row),
                    x1=max(word.x1 for word in row),
                    y1=max(word.y1 for word in row),
                )
            )
    return sorted(lines, key=lambda line: (line.y0, line.x0))


def _join_words(words: Iterable[str]) -> str:
    text = ""
    no_space_before = set(",.;:!?%)]}»”’")
    no_space_after = set("([{«“‘")
    for word in words:
        if not text or word[:1] in no_space_before or text[-1:] in no_space_after:
            text += word
        else:
            text += " " + word
    return text.strip()


def _section_for_heading(text: str) -> str | None:
    normalized = re.sub(r"[\s:：]+$", "", text.casefold().strip())
    if normalized in {"profile", "profil"}:
        return "profile"
    for section, names in _SECTION_HEADINGS.items():
        if normalized in names:
            return section
    return None


def _is_other_heading(text: str) -> bool:
    normalized = re.sub(r"[\s:：]+$", "", text.casefold().strip())
    return normalized in _OTHER_HEADING_NAMES


def _is_page_number(line: _Line, page_height: float) -> bool:
    return line.y0 > page_height * 0.9 and bool(_PAGE_NUMBER.fullmatch(line.text.strip()))


def _render_lines(lines: list[_Line], section: str) -> str:
    ordered = sorted(lines, key=lambda line: (line.page, line.column, line.y0, line.x0))
    if section != "experience":
        return "\n".join(_normalize_line_wraps(ordered))

    groups = _group_experience_lines(ordered)
    rendered = []
    for index, group in enumerate(groups, 1):
        normalized_lines = _normalize_line_wraps(group)
        content = "\n".join(
            f"- Zeitraum: {line}" if _DATE_LINE.search(line) else line
            for line in normalized_lines
        )
        if content:
            rendered.append(f"### Berufsstation {index}\n\n{content}")
    return "\n\n".join(rendered)


def _normalize_line_wraps(lines: list[_Line]) -> list[str]:
    result: list[str] = []
    previous_line: _Line | None = None
    for line in lines:
        text = line.text.strip()
        if not text:
            continue
        if result:
            previous = result[-1]
            if (
                not _BULLET.match(text)
                and not _BULLET.match(previous)
                and not _TERMINAL.search(previous)
                and text[:1].islower()
                and previous_line
                and previous_line.page == line.page
                and previous_line.column == line.column
                and line.y0 - previous_line.y1 <= 18
            ):
                result[-1] = previous + " " + text
                previous_line = line
                continue
        result.append(text)
        previous_line = line
    return result


def _group_experience_lines(lines: list[_Line]) -> list[list[_Line]]:
    groups: list[list[_Line]] = []
    current: list[_Line] = []
    previous: _Line | None = None
    for line in lines:
        starts_station = bool(_DATE_LINE.search(line.text))
        large_gap = bool(
            previous
            and line.page == previous.page
            and line.column == previous.column
            and line.y0 - previous.y1 > 22
        )
        if current and starts_station and any(_DATE_LINE.search(item.text) for item in current):
            groups.append(current)
            current = [line]
        elif current and large_gap and any(_DATE_LINE.search(item.text) for item in current):
            groups.append(current)
            current = [line]
        else:
            current.append(line)
        previous = line
    if current:
        groups.append(current)
    return groups
