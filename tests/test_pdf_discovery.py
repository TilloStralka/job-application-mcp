"""Tests for case-insensitive PDF discovery."""

import pytest

from job_application_mcp.modules.documents.pdf import find_pdf_by_name


def test_find_pdf_by_name_matches_filename_and_extension_case_insensitively(
    tmp_path,
):
    matching_pdf = tmp_path / "My_CV.PDF"
    matching_pdf.touch()
    (tmp_path / "unrelated.pdf").touch()
    (tmp_path / "cv-not-a-pdf.txt").touch()

    assert find_pdf_by_name(tmp_path, "cv") == matching_pdf


def test_find_pdf_by_name_requires_a_match(tmp_path):
    with pytest.raises(FileNotFoundError, match="Kein PDF mit"):
        find_pdf_by_name(tmp_path, "linkedin")


def test_find_pdf_by_name_rejects_ambiguous_matches(tmp_path):
    (tmp_path / "cv-one.pdf").touch()
    (tmp_path / "CV-two.PDF").touch()

    with pytest.raises(ValueError, match="Mehrere PDFs"):
        find_pdf_by_name(tmp_path, "cv")
