"""Tests for preparing and saving an evidence-based LinkedIn review."""

import pytest

from job_application_mcp.modules.documents.linkedin_review import (
    prepare_linkedin_review,
    save_linkedin_recommendations,
)


def test_review_requires_profile_and_main_cv(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(FileNotFoundError, match="linkedin_profile.md"):
        prepare_linkedin_review()


def test_review_returns_sources_and_distinguishes_job_requirements(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    inputs = tmp_path / "data/input"
    inputs.mkdir(parents=True)
    for name, content in {
        "linkedin_profile.md": "# Profile\nData analyst",
        "cv_main.md": "# CV\nBuilt sample pipelines",
        "cv_10.md": "# Extra\nSQL",
        "cv_2.md": "# Extra\nPython",
        "job_description.md": "# Job\nRequires cloud experience",
        "other_input.md": "# Skills\nPython",
    }.items():
        (inputs / name).write_text(content, encoding="utf-8")
    review = prepare_linkedin_review()
    assert "job posting is" in review
    assert "Requires cloud experience" in review
    assert review.index("cv_2.md") < review.index("cv_10.md")
    assert "data/input/linkedin_profile.md" in review
    assert not (tmp_path / "data/output").exists()
    assert (inputs / "cv_main.md").read_text() == "# CV\nBuilt sample pipelines"


def test_general_review_without_job_is_supported(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    inputs = tmp_path / "data/input"
    inputs.mkdir(parents=True)
    (inputs / "linkedin_profile.md").write_text("Profile")
    (inputs / "cv_main.md").write_text("CV")
    assert "No job description available" in prepare_linkedin_review()


def test_save_review_protects_existing_output(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    save_linkedin_recommendations("# Review\nSuggestion")
    output = tmp_path / "data/output/linkedin_recommendations.md"
    with pytest.raises(FileExistsError):
        save_linkedin_recommendations("# Replacement")
    assert output.read_text() == "# Review\nSuggestion\n"
    save_linkedin_recommendations("# Replacement", overwrite=True)
    assert output.read_text() == "# Replacement\n"
    with pytest.raises(ValueError):
        save_linkedin_recommendations("   ")
