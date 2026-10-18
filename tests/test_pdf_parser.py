"""Tests for PDF text extraction without personal data or external files."""

from unittest.mock import MagicMock

import pymupdf

from job_application_mcp.parsers.pdf import parse_cv_pdf, parse_linkedin_pdf


def test_parse_cv_pdf_extracts_and_formats_page_text(tmp_path, monkeypatch):
    pdf_path = tmp_path / "synthetic-cv.pdf"
    pdf_path.write_bytes(b"synthetic PDF placeholder")

    page_one = MagicMock()
    page_one.get_text.return_value = "  Example Candidate\nPython developer  "
    page_two = MagicMock()
    page_two.get_text.return_value = "Experience\nBuilt sample tools."
    document = MagicMock()
    document.__enter__.return_value = [page_one, page_two]
    document.__exit__.return_value = None
    open_document = MagicMock(return_value=document)
    monkeypatch.setattr(pymupdf, "open", open_document)

    result = parse_cv_pdf(pdf_path)

    open_document.assert_called_once_with(pdf_path)
    assert result.page_count == 2
    assert result.text == (
        "Example Candidate\nPython developer\n\nExperience\nBuilt sample tools."
    )
    assert result.markdown == f"# CV\n\n{result.text}"


def test_parse_cv_pdf_handles_empty_pages(tmp_path, monkeypatch):
    pdf_path = tmp_path / "empty-synthetic.pdf"
    pdf_path.write_bytes(b"synthetic PDF placeholder")

    page = MagicMock()
    page.get_text.return_value = " \n "
    document = MagicMock()
    document.__enter__.return_value = [page]
    document.__exit__.return_value = None
    monkeypatch.setattr(pymupdf, "open", MagicMock(return_value=document))

    result = parse_cv_pdf(pdf_path)

    assert result.page_count == 1
    assert result.text == ""
    assert result.markdown == "# CV\n"


def test_parse_linkedin_pdf_extracts_and_formats_page_text(tmp_path, monkeypatch):
    pdf_path = tmp_path / "synthetic-linkedin.pdf"
    pdf_path.write_bytes(b"synthetic PDF placeholder")

    page = MagicMock()
    page.get_text.return_value = "  Synthetic profile\nSample headline  "
    document = MagicMock()
    document.__enter__.return_value = [page]
    document.__exit__.return_value = None
    monkeypatch.setattr(pymupdf, "open", MagicMock(return_value=document))

    result = parse_linkedin_pdf(pdf_path)

    assert result.page_count == 1
    assert result.text == "Synthetic profile\nSample headline"
    assert result.markdown == (
        "# LinkedIn-Profil\n\nSynthetic profile\nSample headline"
    )
