"""Tests for PDF text extraction without personal data or external files."""

from unittest.mock import MagicMock

import pymupdf

from job_application_mcp.modules.documents.pdf import parse_cv_pdf
from job_application_mcp.modules.documents.linkedin_pdf import parse_linkedin_pdf


def _page_words(lines):
    words = []
    for line_number, text in enumerate(lines):
        cursor = 40
        for word_number, token in enumerate(text.split()):
            token_width = max(5, len(token) * 5.5)
            words.append(
                (
                    cursor,
                    40 + line_number * 18,
                    cursor + token_width,
                    49 + line_number * 18,
                    token,
                    0,
                    line_number,
                    word_number,
                )
            )
            cursor += token_width + 3
    return words


def test_parse_cv_pdf_extracts_and_formats_page_text(tmp_path, monkeypatch):
    pdf_path = tmp_path / "synthetic-cv.pdf"
    pdf_path.write_bytes(b"synthetic PDF placeholder")

    page_one = MagicMock()
    page_one.rect.width = 600
    page_one.rect.height = 800
    page_one.get_text.return_value = _page_words(
        ["Example Candidate", "Python developer"]
    )
    page_two = MagicMock()
    page_two.rect.width = 600
    page_two.rect.height = 800
    page_two.get_text.return_value = _page_words(
        ["Experience", "Built sample tools."]
    )
    document = MagicMock()
    document.__enter__.return_value = [page_one, page_two]
    document.__exit__.return_value = None
    open_document = MagicMock(return_value=document)
    monkeypatch.setattr(pymupdf, "open", open_document)

    result = parse_cv_pdf(pdf_path)

    open_document.assert_called_once_with(pdf_path)
    page_one.get_text.assert_called_once_with("words", sort=False)
    assert result.page_count == 2
    assert result.text == (
        "Example Candidate\nPython developer\nExperience\nBuilt sample tools."
    )
    assert result.markdown.startswith("# Lebenslauf\n\n## Profil\n")
    assert "Example Candidate" in result.markdown
    assert "Experience" in result.markdown
    assert "Built sample tools." in result.markdown


def test_parse_cv_pdf_handles_empty_pages(tmp_path, monkeypatch):
    pdf_path = tmp_path / "empty-synthetic.pdf"
    pdf_path.write_bytes(b"synthetic PDF placeholder")

    page = MagicMock()
    page.rect.width = 600
    page.rect.height = 800
    page.get_text.return_value = []
    document = MagicMock()
    document.__enter__.return_value = [page]
    document.__exit__.return_value = None
    monkeypatch.setattr(pymupdf, "open", MagicMock(return_value=document))

    result = parse_cv_pdf(pdf_path)

    assert result.page_count == 1
    assert result.text == ""
    assert result.markdown == "# Lebenslauf\n"


def test_parse_linkedin_pdf_uses_layout_aware_extractor(tmp_path, monkeypatch):
    pdf_path = tmp_path / "synthetic-linkedin.pdf"
    pdf_path.write_bytes(b"synthetic PDF placeholder")

    page = MagicMock()
    page.rect.width = 600
    page.rect.height = 800
    page.get_text.return_value = []
    document = MagicMock()
    document.__enter__.return_value = [page]
    document.__exit__.return_value = None
    monkeypatch.setattr(pymupdf, "open", MagicMock(return_value=document))

    result = parse_linkedin_pdf(pdf_path)

    assert result.page_count == 1
    assert result.markdown.startswith("# LinkedIn-Profil\n")
