"""PDF parsing helpers for CV documents."""

from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
import re
from typing import Iterable

import pymupdf

from job_application_mcp.modules.documents.cv_models import CVDocument


def find_pdf_by_name(directory: Path, keyword: str) -> Path:
    """Find the single PDF whose filename contains a keyword, ignoring case."""
    if not directory.is_dir():
        raise FileNotFoundError(
            f"Der Ordner {directory.as_posix()} wurde nicht gefunden."
        )
    matches = sorted(
        path
        for path in directory.iterdir()
        if path.is_file()
        and path.suffix.casefold() == ".pdf"
        and keyword.casefold() in path.name.casefold()
    )
    if not matches:
        raise FileNotFoundError(
            f"Kein PDF mit „{keyword}“ im Dateinamen in {directory.as_posix()} gefunden."
        )
    if len(matches) > 1:
        raise ValueError(
            f"Mehrere PDFs enthalten „{keyword}“ im Dateinamen. "
            "Bitte nur ein passendes PDF in data/input/ ablegen."
        )
    return matches[0]


def find_cv_pdfs(directory: Path) -> tuple[Path, ...]:
    """Find the named main CV followed by other CV PDFs in stable order."""
    if not directory.is_dir():
        raise FileNotFoundError(
            f"Der Ordner {directory.as_posix()} wurde nicht gefunden."
        )

    pdfs = sorted(
        (
            path
            for path in directory.iterdir()
            if path.is_file()
            and path.suffix.casefold() == ".pdf"
            and "cv" in path.stem.casefold()
        ),
        key=lambda path: (path.name.casefold(), path.name),
    )
    main_pdfs = [path for path in pdfs if path.stem.casefold() == "cv_main"]
    if not main_pdfs:
        raise FileNotFoundError(
            f"Keine CV-Hauptdatei cv_main.pdf in {directory.as_posix()} gefunden."
        )
    if len(main_pdfs) > 1:
        raise ValueError(
            f"Mehrere Dateien entsprechen cv_main.pdf in {directory.as_posix()}."
        )

    main_pdf = main_pdfs[0]
    return (main_pdf, *(path for path in pdfs if path != main_pdf))


def parse_cv_pdf(pdf_path: Path) -> CVDocument:
    """Extract a CV PDF in reading order and organize recognized sections."""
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
    return parse_cv_word_pages(pages)


_CV_SECTION_NAMES = {
    "profile": "Profil",
    "contact": "Persönliche Angaben und Kontakt",
    "summary": "Kurzprofil und Zusammenfassung",
    "experience": "Berufserfahrung",
    "education": "Ausbildung und Studium",
    "skills": "Kenntnisse und Technologien",
    "certifications": "Zertifizierungen",
    "projects": "Projekte",
    "languages": "Sprachen",
    "publications": "Veröffentlichungen",
    "qualifications": "Weitere Qualifikationen",
    "unclear": "Nicht eindeutig zugeordnet",
}
_CV_SECTION_HEADINGS = {
    "contact": {
        "contact",
        "contact information",
        "personal details",
        "personal information",
        "persönliche angaben",
        "kontakt",
        "kontaktdaten",
    },
    "summary": {
        "about",
        "about me",
        "career profile",
        "executive summary",
        "Kurzprofil",
        "profil",
        "profile",
        "professional summary",
        "summary",
        "über mich",
        "zusammenfassung",
    },
    "experience": {
        "berufserfahrung",
        "beruflicher werdegang",
        "career history",
        "employment history",
        "experience",
        "professional experience",
        "work experience",
        "werdegang",
    },
    "education": {
        "academic background",
        "ausbildung",
        "education",
        "education and training",
        "studium",
        "studium und ausbildung",
    },
    "skills": {
        "core competencies",
        "expertise",
        "kenntnisse",
        "kenntnisse und fähigkeiten",
        "kompetenzen",
        "skills",
        "technical skills",
        "technologies",
        "technologien",
    },
    "certifications": {
        "certificates",
        "certifications",
        "licenses and certifications",
        "licenses & certifications",
        "zertifikate",
        "zertifizierungen",
    },
    "projects": {"projects", "projekte"},
    "languages": {"languages", "sprachen"},
    "publications": {"publications", "veröffentlichungen"},
    "qualifications": {
        "additional qualifications",
        "further qualifications",
        "weitere qualifikationen",
        "weiterbildungen",
    },
}
_OTHER_CV_HEADINGS = {
    "awards",
    "ehrenamt",
    "hobbies",
    "interests",
    "preise",
    "volunteering",
}
_DATE_PATTERN = re.compile(
    r"^(?:(?:from|since|seit|ab)\s+)?"
    r"(?:(?:(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|"
    r"dec(?:ember)?|jan\.|feb\.|märz|mai|juni|juli|okt\.?|dez\.?)\s+)?"
    r"(?:19|20)\d{2}\b|(?:0?[1-9]|1[0-2])[/.-](?:19|20)\d{2})"
    r"\s*(?:[-–—]|to|bis)\s*"
    r"(?:(?:(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
    r"jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|"
    r"dec(?:ember)?|jan\.|feb\.|märz|mai|juni|juli|okt\.?|dez\.?)\s+)?"
    r"(?:19|20)\d{2}|present|current|today|heute|jetzt)$",
    re.IGNORECASE,
)
_PAGE_NUMBER = re.compile(
    r"^(?:(?:page|seite)\s*)?\d{1,3}(?:\s*(?:/|of|von)\s*\d{1,3})?$",
    re.IGNORECASE,
)
_BULLET = re.compile(r"^(?:[•●▪◦‣⁃*-]\s+)")
_TERMINAL = re.compile(r"""[.!?;:。！？]$""")


@dataclass(frozen=True)
class _CVWord:
    text: str
    x0: float
    y0: float
    x1: float
    y1: float


@dataclass(frozen=True)
class _CVLine:
    text: str
    page: int
    column: int
    x0: float
    y0: float
    x1: float
    y1: float
    page_height: float


def parse_cv_word_pages(
    pages: Iterable[tuple[float, float, list[tuple[float, ...]]]],
) -> CVDocument:
    """Structure CV pages from word coordinates; useful for synthetic tests."""
    section_lines: dict[str, list[_CVLine]] = defaultdict(list)
    section_order: list[str] = []
    page_line_groups: list[list[_CVLine]] = []
    page_column_counts: list[int] = []
    page_count = 0

    for page_number, (width, height, raw_words) in enumerate(pages, 1):
        page_count = page_number
        words = [
            _CVWord(str(word[4]), float(word[0]), float(word[1]), float(word[2]), float(word[3]))
            for word in raw_words
            if len(word) >= 5 and str(word[4]).strip()
        ]
        split_points = _find_cv_columns(words, width)
        columns: dict[int, list[_CVWord]] = defaultdict(list)
        for word in words:
            center_x = (word.x0 + word.x1) / 2
            column = sum(center_x > split for split in split_points)
            columns[column].append(word)

        page_lines = []
        for column_number, column_words in sorted(columns.items()):
            page_lines.extend(
                _make_cv_lines(column_words, page_number, column_number, height)
            )
        page_line_groups.append(
            sorted(page_lines, key=lambda line: (line.column, line.y0, line.x0))
        )
        page_column_counts.append(len(columns))

    recurring_lines = _find_repeated_marginal_lines(page_line_groups)
    source_headings: dict[str, list[str]] = defaultdict(list)
    extracted_lines: list[str] = []
    main_section: str | None = None
    sidebar_section: str | None = None
    other_column_sections: dict[int, str | None] = {}

    for page_lines, column_count in zip(page_line_groups, page_column_counts):
        for line in page_lines:
            normalized_line = _normalize_match_text(line.text)
            if not normalized_line or _is_cv_page_number(line):
                continue
            if normalized_line in recurring_lines:
                continue
            extracted_lines.append(line.text)

            heading = _cv_heading_section(line.text)
            if heading:
                if heading not in section_order:
                    section_order.append(heading)
                source_headings[heading].append(line.text)
                if column_count > 1 and line.column == 0:
                    sidebar_section = heading
                elif column_count == 1 or line.column == column_count - 1:
                    main_section = heading
                else:
                    other_column_sections[line.column] = heading
                continue

            if normalized_line in _OTHER_CV_HEADINGS:
                section = "unclear"
                if section not in section_order:
                    section_order.append(section)
                section_lines[section].append(line)
                if column_count > 1 and line.column == 0:
                    sidebar_section = section
                elif column_count == 1 or line.column == column_count - 1:
                    main_section = section
                else:
                    other_column_sections[line.column] = section
                continue

            if column_count == 1:
                section = main_section or "profile"
            elif line.column == 0:
                section = sidebar_section or "contact"
            elif line.column == column_count - 1:
                section = main_section or "profile"
            else:
                section = other_column_sections.get(line.column, "profile")
            if section not in section_order:
                section_order.append(section)
            section_lines[section].append(line)

    rendered_sections: dict[str, str] = {}
    for section in section_order:
        lines = section_lines[section]
        if not lines:
            continue
        rendered_sections[section] = _render_cv_section(lines, section)

    markdown_sections = [
        f"## {_CV_SECTION_NAMES.get(section, _CV_SECTION_NAMES['unclear'])}\n\n"
        f"{_render_source_heading(source_headings.get(section, []), section)}"
        f"{rendered_sections[section]}"
        for section in section_order
        if rendered_sections.get(section)
    ]
    markdown = "# Lebenslauf\n\n" + "\n\n".join(markdown_sections)
    uncertainties = list(rendered_sections.get("unclear", "").splitlines())
    for section, label in (
        ("experience", "Berufserfahrung"),
        ("education", "Ausbildung"),
    ):
        lines = section_lines.get(section, [])
        if lines:
            uncertainties.append(
                f"{label}: Arbeitgeber/Einrichtung, Rolle/Abschluss und Standort "
                "wurden nicht separat interpretiert; Quellzeilen manuell prüfen."
            )
            if not any(_is_cv_period_line(line.text) for line in lines):
                uncertainties.append(
                    f"{label}: Kein eigenständiger Zeitraum sicher erkannt."
                )
    uncertain_sections = tuple(uncertainties)
    if uncertain_sections:
        markdown += (
            "\n\n> Hinweis: Unklare Rubriken und Zuordnungen bleiben im "
            "Originalwortlaut erhalten. Prüfe die folgenden Punkte manuell:\n"
            + "\n".join(f"> - {item}" for item in uncertain_sections)
        )
    if page_count == 0:
        markdown = "# Lebenslauf\n\n> Keine auslesbaren PDF-Seiten gefunden.\n"

    text = "\n".join(extracted_lines)
    return CVDocument(
        text=text,
        markdown=markdown.rstrip() + "\n",
        page_count=page_count,
        sections=rendered_sections,
        uncertain_sections=uncertain_sections,
    )


def _render_source_heading(headings: list[str], section: str) -> str:
    if not headings:
        return ""
    canonical_heading = _CV_SECTION_NAMES.get(section, "").casefold()
    source_headings = list(dict.fromkeys(
        heading
        for heading in headings
        if heading.casefold().strip(" :：") != canonical_heading
    ))
    return "".join(
        f"*Quellüberschrift: {heading}*\n\n"
        for heading in source_headings
    )


def _find_cv_columns(words: list[_CVWord], width: float) -> list[float]:
    if len(words) < 16:
        return []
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
        return []

    candidates: list[tuple[int, int]] = []
    start: int | None = None
    first_bin = int(width * 0.12 / x_step)
    final_bin = int(width * 0.88 / x_step)
    for x_bin in range(first_bin, final_bin):
        occupied_rows = sum((x_bin, y_bin) in occupied for y_bin in active_rows)
        is_gutter = occupied_rows / len(active_rows) <= 0.07
        if is_gutter and start is None:
            start = x_bin
        elif not is_gutter and start is not None:
            if (x_bin - start) * x_step >= max(15.0, width * 0.025):
                candidates.append((start, x_bin))
            start = None
    if start is not None and (final_bin - start) * x_step >= max(15.0, width * 0.025):
        candidates.append((start, final_bin))

    split_points = []
    remaining = words
    for start_bin, end_bin in sorted(candidates, key=lambda span: span[1] - span[0], reverse=True):
        split = (start_bin + end_bin) * x_step / 2
        left = sum((word.x0 + word.x1) / 2 <= split for word in remaining)
        right = len(remaining) - left
        minimum_words = max(6, int(len(words) * 0.06))
        if left < minimum_words or right < minimum_words:
            continue
        split_points.append(split)
        if len(split_points) == 2:
            break
    return sorted(split_points)


def _make_cv_lines(
    words: list[_CVWord], page: int, column: int, page_height: float
) -> list[_CVLine]:
    rows: list[list[_CVWord]] = []
    for word in sorted(words, key=lambda item: ((item.y0 + item.y1) / 2, item.x0)):
        center_y = (word.y0 + word.y1) / 2
        matching_row = next(
            (
                row
                for row in reversed(rows)
                if abs((row[0].y0 + row[0].y1) / 2 - center_y) <= 3.5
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
        text = _join_cv_words(word.text for word in row)
        if text:
            lines.append(
                _CVLine(
                    text=text,
                    page=page,
                    column=column,
                    x0=min(word.x0 for word in row),
                    y0=min(word.y0 for word in row),
                    x1=max(word.x1 for word in row),
                    y1=max(word.y1 for word in row),
                    page_height=page_height,
                )
            )
    return sorted(lines, key=lambda line: (line.y0, line.x0))


def _join_cv_words(words: Iterable[str]) -> str:
    text = ""
    no_space_before = set(",.;:!?%)]}»”’")
    no_space_after = set("([{«“‘")
    for word in words:
        if not text or word[:1] in no_space_before or text[-1:] in no_space_after:
            text += word
        else:
            text += " " + word
    return text.strip()


def _normalize_match_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.casefold()).strip(" :：-–—")


def _cv_heading_section(text: str) -> str | None:
    normalized = _normalize_match_text(text)
    if normalized in {"profile", "profil"}:
        return "summary"
    for section, headings in _CV_SECTION_HEADINGS.items():
        if normalized in {_normalize_match_text(heading) for heading in headings}:
            return section
    return None


def _is_cv_page_number(line: _CVLine) -> bool:
    return (
        (
            line.y0 < line.page_height * 0.1
            or line.y0 > line.page_height * 0.9
        )
        and bool(_PAGE_NUMBER.fullmatch(line.text.strip()))
    )


def _find_repeated_marginal_lines(page_lines: list[list[_CVLine]]) -> set[str]:
    if len(page_lines) < 2:
        return set()
    occurrences: Counter[str] = Counter()
    for lines in page_lines:
        seen_on_page = set()
        for line in lines:
            if line.y0 <= line.page_height * 0.12 or line.y1 >= line.page_height * 0.9:
                normalized = _normalize_match_text(line.text)
                if normalized and len(normalized) <= 100:
                    seen_on_page.add(normalized)
        occurrences.update(seen_on_page)
    return {line for line, count in occurrences.items() if count >= 2}


def _render_cv_section(lines: list[_CVLine], section: str) -> str:
    ordered = sorted(lines, key=lambda line: (line.page, line.column, line.y0, line.x0))
    if section in {"experience", "education"}:
        groups = _group_cv_entries(ordered, section)
        rendered = []
        for index, group in enumerate(groups, 1):
            text_lines = _normalize_cv_line_wraps(group)
            if not text_lines:
                continue
            heading = (
                "Berufliche Station"
                if section == "experience"
                else "Ausbildungsstation"
            )
            content = "\n".join(
                f"- **Zeitraum:** {line}"
                if _is_cv_period_line(line)
                else _markdown_cv_line(line)
                for line in text_lines
            )
            rendered.append(f"### {heading} {index}\n\n{content}")
        return "\n\n".join(rendered)
    return "\n".join(
        _markdown_cv_line(line) for line in _normalize_cv_line_wraps(ordered)
    )


def _group_cv_entries(lines: list[_CVLine], section: str) -> list[list[_CVLine]]:
    groups: list[list[_CVLine]] = []
    current: list[_CVLine] = []
    previous: _CVLine | None = None
    has_date = False
    for line in lines:
        starts_entry = _starts_cv_entry(line.text)
        large_gap = bool(
            previous
            and line.page == previous.page
            and line.column == previous.column
            and line.y0 - previous.y1 > 30
            and not _BULLET.match(line.text.strip())
            and not starts_entry
        )
        if current and starts_entry and has_date:
            groups.append(current)
            current = [line]
            has_date = True
        elif current and large_gap:
            groups.append(current)
            current = [line]
            has_date = starts_entry
        else:
            current.append(line)
            has_date = has_date or starts_entry
        previous = line
    if current:
        groups.append(current)
    return groups


def _starts_cv_entry(text: str) -> bool:
    return _is_cv_period_line(text)


def _is_cv_period_line(text: str) -> bool:
    clean = _BULLET.sub("", text.strip())
    clean = re.sub(r"^(?:zeitraum|period|dates?)\s*:\s*", "", clean, flags=re.I)
    return len(clean) <= 80 and bool(_DATE_PATTERN.fullmatch(clean))


def _markdown_cv_line(text: str) -> str:
    bullet = _BULLET.match(text)
    if bullet:
        return f"- {text[bullet.end():].strip()}"
    return text


def _normalize_cv_line_wraps(lines: list[_CVLine]) -> list[str]:
    result: list[str] = []
    previous_line: _CVLine | None = None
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
                and previous_line.column == line.column
                and (
                    (
                        previous_line.page == line.page
                        and 0 <= line.y0 - previous_line.y1 <= 18
                    )
                    or (
                        line.page == previous_line.page + 1
                        and previous_line.y1 > previous_line.page_height * 0.85
                        and line.y0 < line.page_height * 0.15
                    )
                )
            ):
                result[-1] = previous + " " + text
                previous_line = line
                continue
        result.append(text)
        previous_line = line
    return result
