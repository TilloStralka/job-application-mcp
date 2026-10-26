"""Tests for checking input availability for Copilot-led analysis."""

import pytest

from job_application_mcp.tools.analysis import check_analysis_inputs


def test_check_analysis_inputs_confirms_files_without_reading_or_writing(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    input_dir = tmp_path / "data/input"
    input_dir.mkdir(parents=True)
    for filename in ("cv.md", "job_description.md", "linkedin_profile.md"):
        (input_dir / filename).write_text("synthetic", encoding="utf-8")

    result = check_analysis_inputs()

    assert "Alle Quelldateien sind vorhanden" in result
    assert "Copilot" in result
    assert not (tmp_path / "data/processed/analysis").exists()


def test_check_analysis_inputs_reports_missing_files(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    with pytest.raises(FileNotFoundError, match="cv.md"):
        check_analysis_inputs()

    assert not (tmp_path / "data/processed/analysis").exists()
