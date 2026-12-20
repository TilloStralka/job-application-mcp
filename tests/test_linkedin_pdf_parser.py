"""Layout-aware LinkedIn PDF parser tests using synthetic word coordinates."""

from job_application_mcp.modules.documents.linkedin_pdf import parse_linkedin_word_pages


def _add_line(words, text, x, y, *, block=0, line=0):
    cursor = x
    for index, token in enumerate(text.split()):
        width = max(5, len(token) * 5.5)
        words.append((cursor, y, cursor + width, y + 9, token, block, line, index))
        cursor += width + 3


def _synthetic_pages():
    first_page = []
    _add_line(first_page, "Contact", 36, 30, block=1, line=0)
    _add_line(first_page, "sample@example.test", 36, 48, block=1, line=1)
    _add_line(first_page, "Top Skills", 36, 90, block=1, line=2)
    _add_line(first_page, "Data Analysis Git", 36, 108, block=1, line=3)
    _add_line(first_page, "Certifications", 36, 150, block=1, line=4)
    _add_line(first_page, "Python for Data Science", 36, 168, block=1, line=5)
    _add_line(first_page, "Dr Example", 240, 30, block=1, line=0)
    _add_line(first_page, "Data Engineer Consultant", 240, 48, block=1, line=1)
    _add_line(first_page, "Summary", 240, 84, block=1, line=2)
    _add_line(first_page, "Builds reliable data systems", 240, 102, block=1, line=3)
    _add_line(first_page, "Experience", 240, 138, block=1, line=4)
    _add_line(first_page, "Senior Analyst", 240, 156, block=1, line=5)
    _add_line(first_page, "Example Organization", 240, 174, block=1, line=6)
    _add_line(first_page, "Jan 2022 - Present", 240, 192, block=1, line=7)
    _add_line(first_page, "• Built data pipelines", 240, 210, block=1, line=8)
    _add_line(first_page, "1", 300, 785)

    second_page = []
    _add_line(second_page, "Improved accuracy by 20%", 240, 48, block=1)
    _add_line(second_page, "2020 - 2021", 240, 96, block=1, line=1)
    _add_line(second_page, "Data Analyst", 240, 114, block=1, line=2)
    _add_line(second_page, "Sample Company", 240, 132, block=1, line=3)
    _add_line(second_page, "Berlin", 240, 150, block=1, line=4)
    _add_line(second_page, "• Delivered monthly reports", 240, 168, block=1, line=5)
    _add_line(second_page, "Education", 240, 210, block=1, line=6)
    _add_line(second_page, "BSc Physics", 240, 228, block=1, line=7)
    _add_line(second_page, "2 of 3", 300, 785, block=1, line=8)

    third_page = []
    _add_line(third_page, "MSc Applied Physics", 240, 48, block=1)
    _add_line(third_page, "Awards", 240, 96, block=1, line=1)
    _add_line(third_page, "Synthetic award entry", 240, 114, block=1, line=2)
    _add_line(third_page, "3", 300, 785, block=1, line=3)
    return [
        (600, 800, first_page),
        (600, 800, second_page),
        (600, 800, third_page),
    ]


def test_parser_separates_columns_and_maps_expected_sections():
    result = parse_linkedin_word_pages(_synthetic_pages())

    assert result.page_count == 3
    assert "sample@example.test" in result.sections["contact"]
    assert "Data Analysis Git" in result.sections["skills"]
    assert "Python for Data Science" in result.sections["certifications"]
    assert "Dr Example" in result.sections["profile"]
    assert "Builds reliable data systems" in result.sections["summary"]
    assert "Senior Analyst" in result.sections["experience"]
    assert "Data Analysis Git" not in result.sections["profile"]
    assert "Python for Data Science" not in result.sections["skills"]


def test_parser_keeps_multi_page_experience_details_together():
    result = parse_linkedin_word_pages(_synthetic_pages())
    experience = result.markdown.split("## Berufserfahrung", 1)[1].split(
        "## Ausbildung", 1
    )[0]

    assert "### Berufsstation 1" in experience
    assert "Senior Analyst" in experience
    assert "Example Organization" in experience
    assert "Jan 2022 - Present" in experience
    assert "Improved accuracy by 20%" in experience
    assert "### Berufsstation 2" in experience
    assert "Data Analyst" in experience
    assert "Sample Company" in experience
    assert "Berlin" in experience
    assert "• Delivered monthly reports" in experience


def test_parser_removes_page_numbers_and_preserves_unclear_sections():
    result = parse_linkedin_word_pages(_synthetic_pages())

    assert "\n1\n" not in result.markdown
    assert "2 of 3" not in result.markdown
    assert "\n3\n" not in result.markdown
    assert "Synthetic award entry" in result.sections["unclear"]
    assert result.uncertain_sections == ("Awards",)


def test_parser_warns_about_missing_sections_without_inventing_them():
    words = []
    _add_line(words, "Dr Sample", 240, 30)
    result = parse_linkedin_word_pages([(600, 800, words)])

    assert set(result.sections) == {"profile"}
    assert "Fehlende erwartete Rubriken werden nicht ergänzt." in result.markdown
