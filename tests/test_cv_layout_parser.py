"""CV layout parser tests using synthetic word coordinates."""

from collections import Counter
import re

from job_application_mcp.modules.documents.pdf import parse_cv_word_pages


def _add_line(words, text, x, y, *, block=0, line=0):
    cursor = x
    for index, token in enumerate(text.split()):
        token_width = max(5, len(token) * 5.5)
        words.append(
            (
                cursor,
                y,
                cursor + token_width,
                y + 9,
                token,
                block,
                line,
                index,
            )
        )
        cursor += token_width + 3


def _two_column_page():
    words = []
    _add_line(words, "Jordan Example", 30, 24, block=1, line=0)
    _add_line(words, "Contact", 34, 55, block=2, line=0)
    _add_line(words, "jordan@example.test", 34, 73, block=2, line=1)
    _add_line(words, "Skills", 34, 105, block=2, line=2)
    _add_line(words, "Python SQL Spark", 34, 123, block=2, line=3)
    _add_line(words, "Git Docker Linux", 34, 141, block=2, line=4)
    _add_line(words, "Profile", 280, 55, block=2, line=0)
    _add_line(words, "Builds data products for research teams.", 280, 73, block=2, line=1)
    _add_line(words, "Experience", 280, 105, block=2, line=2)
    _add_line(words, "Example GmbH — Data Engineer", 280, 123, block=2, line=3)
    _add_line(words, "2022 - Present", 280, 141, block=2, line=4)
    _add_line(words, "• Built pipelines for 12 teams", 280, 159, block=2, line=5)
    _add_line(words, "Reduced processing time by 35%.", 280, 177, block=2, line=6)
    _add_line(words, "Education", 280, 215, block=2, line=7)
    _add_line(words, "Example University — MSc Physics", 280, 233, block=2, line=8)
    _add_line(words, "2018 - 2020", 280, 251, block=2, line=9)
    return words


def test_two_columns_in_one_pdf_block_are_separated_and_ordered():
    result = parse_cv_word_pages([(600, 800, _two_column_page())])

    assert "jordan@example.test" in result.sections["contact"]
    assert "Python SQL Spark" in result.sections["skills"]
    assert "Jordan Example" in result.sections["contact"]
    assert "Builds data products for research teams." in result.sections["summary"]
    assert result.markdown.index("## Kurzprofil und Zusammenfassung") < (
        result.markdown.index("## Berufserfahrung")
    )
    assert "Example GmbH — Data Engineer" in result.sections["experience"]
    assert "Example University — MSc Physics" in result.sections["education"]


def test_single_column_output_has_ordered_sections_and_preserves_detail():
    words = []
    _add_line(words, "Alex Example", 42, 30, line=0)
    _add_line(words, "Kurzprofil", 42, 58, line=1)
    _add_line(words, "Erfahrene Entwicklerin mit Fokus auf Daten.", 42, 76, line=2)
    _add_line(words, "Berufserfahrung", 42, 112, line=3)
    _add_line(words, "Sample Systems — Software Engineer", 42, 130, line=4)
    _add_line(words, "Jan 2021 - Present", 42, 148, line=5)
    _add_line(words, "• Entwickelte APIs für 40 Kunden", 42, 166, line=6)
    _add_line(words, "Nutzte Python, PostgreSQL und Kafka.", 42, 184, line=7)
    _add_line(words, "Ausbildung", 42, 220, line=8)
    _add_line(words, "Example University — BSc Computer Science", 42, 238, line=9)
    _add_line(words, "2017 - 2020", 42, 256, line=10)
    _add_line(words, "Sprachen", 42, 292, line=11)
    _add_line(words, "Deutsch C2, Englisch C1", 42, 310, line=12)

    result = parse_cv_word_pages([(600, 800, words)])

    assert result.page_count == 1
    assert list(result.sections) == ["profile", "summary", "experience", "education", "languages"]
    assert "• Entwickelte APIs für 40 Kunden" not in result.markdown
    assert "- Entwickelte APIs für 40 Kunden" in result.markdown
    assert "Python, PostgreSQL und Kafka." in result.sections["experience"]
    assert "40 Kunden" in result.markdown
    assert result.markdown.index("## Kurzprofil und Zusammenfassung") < (
        result.markdown.index("## Berufserfahrung")
    )
    assert "Example University — BSc Computer Science" in result.sections["education"]


def test_experience_entries_keep_dates_roles_tasks_and_cross_page_continuation():
    first_page = []
    _add_line(first_page, "Berufserfahrung", 280, 30, line=0)
    _add_line(first_page, "Example GmbH — Data Engineer", 280, 52, line=1)
    _add_line(first_page, "2022 - Present", 280, 70, line=2)
    _add_line(first_page, "• Built event pipelines", 280, 720, line=3)
    _add_line(first_page, "Improved throughput by 20%", 280, 746, line=4)

    second_page = []
    _add_line(second_page, "for distributed services.", 280, 32, line=0)
    _add_line(second_page, "Sample Analytics — Data Scientist", 280, 82, line=1)
    _add_line(second_page, "2019 - 2022", 280, 100, line=2)
    _add_line(second_page, "• Delivered 8 forecasting models", 280, 118, line=3)

    result = parse_cv_word_pages(
        [(600, 800, first_page), (600, 800, second_page)]
    )
    experience = result.markdown.split("## Berufserfahrung", 1)[1]

    assert result.page_count == 2
    assert "### Berufliche Station 1" in experience
    assert "Example GmbH — Data Engineer" in experience
    assert "- **Zeitraum:** 2022 - Present" in experience
    assert "Improved throughput by 20% for distributed services." in experience
    assert "### Berufliche Station 2" in experience
    assert "Sample Analytics — Data Scientist" in experience
    assert "- **Zeitraum:** 2019 - 2022" in experience
    assert "- Delivered 8 forecasting models" in experience


def test_page_numbers_and_repeated_marginal_lines_are_removed():
    first_page = []
    second_page = []
    _add_line(first_page, "Page 1", 42, 8, line=4)
    _add_line(first_page, "Confidential CV", 42, 20, line=0)
    _add_line(first_page, "Berufserfahrung", 42, 60, line=1)
    _add_line(first_page, "Sample role 2020 - 2022", 42, 80, line=2)
    _add_line(first_page, "1", 300, 785, line=3)
    _add_line(second_page, "Page 2", 42, 8, line=4)
    _add_line(second_page, "Confidential CV", 42, 20, line=0)
    _add_line(second_page, "• Managed 15 projects", 42, 60, line=1)
    _add_line(second_page, "2 / 2", 300, 785, line=2)

    result = parse_cv_word_pages(
        [(600, 800, first_page), (600, 800, second_page)]
    )

    assert "Confidential CV" not in result.markdown
    assert "Page 1" not in result.markdown
    assert "Page 2" not in result.markdown
    assert "\n1\n" not in result.markdown
    assert "2 / 2" not in result.markdown
    assert "Managed 15 projects" in result.markdown


def test_unknown_rubric_is_preserved_and_reported_as_uncertain():
    words = []
    _add_line(words, "Awards", 42, 30, line=0)
    _add_line(words, "Regional research prize", 42, 48, line=1)

    result = parse_cv_word_pages([(600, 800, words)])

    assert "Awards" in result.sections["unclear"]
    assert "Regional research prize" in result.sections["unclear"]
    assert result.uncertain_sections == ("Awards", "Regional research prize")
    assert "## Nicht eindeutig zugeordnet" in result.markdown
    assert "Regional research prize" in result.markdown


def test_empty_and_unreadable_pages_produce_explicit_empty_documents():
    no_pages = parse_cv_word_pages([])
    blank_page = parse_cv_word_pages([(600, 800, [])])

    assert no_pages.page_count == 0
    assert "Keine auslesbaren PDF-Seiten" in no_pages.markdown
    assert blank_page.page_count == 1
    assert blank_page.sections == {}
    assert blank_page.markdown == "# Lebenslauf\n"


def test_missing_sections_are_not_invented_and_task_years_are_not_dates():
    words = []
    _add_line(words, "Taylor Example", 42, 30, line=0)
    _add_line(words, "Berufserfahrung", 42, 54, line=1)
    _add_line(words, "Example Labs — Engineer", 42, 78, line=2)
    _add_line(words, "2021 - 2024", 42, 96, line=3)
    _add_line(words, "• Maintained software released in 2022 and 2023", 42, 114, line=4)

    result = parse_cv_word_pages([(600, 800, words)])

    assert set(result.sections) == {"profile", "experience"}
    assert "## Kenntnisse und Technologien" not in result.markdown
    assert "• Maintained software released in 2022 and 2023" not in result.markdown
    assert "- Maintained software released in 2022 and 2023" in result.markdown
    assert result.markdown.count("**Zeitraum:**") == 1


def test_source_word_coverage_excludes_only_page_numbers_and_repeat_headers():
    words = []
    _add_line(words, "Experience", 280, 30, block=7, line=0)
    _add_line(words, "Acme Data — Analyst", 280, 50, block=7, line=1)
    _add_line(words, "2020 - 2024", 280, 68, block=7, line=2)
    _add_line(words, "• Saved $2.5M with Python tools.", 280, 86, block=7, line=3)
    _add_line(words, "1", 300, 785, block=7, line=4)

    result = parse_cv_word_pages([(600, 800, words)])
    source_tokens = Counter(
        token.casefold()
        for token in re.findall(r"[\w+#.$%-]+", " ".join(word[4] for word in words[:-1]))
    )
    output_tokens = Counter(
        token.casefold()
        for token in re.findall(r"[\w+#.$%-]+", result.markdown)
    )
    missing = source_tokens - output_tokens

    assert missing == Counter()
    assert "2.5M" in result.markdown
    assert "$" in result.markdown
