"""Tests for saving synthetic CV Markdown without personal documents."""

import pytest

from job_application_mcp.modules.documents.cv_models import CVDocument
from job_application_mcp.modules.documents.cv_tools import parse_cv, save_cv_markdown


def test_save_cv_markdown_writes_parser_result(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "job_application_mcp.modules.documents.cv_tools.parse_cv_pdf",
        lambda _: CVDocument(
            text="Synthetic test content",
            markdown="# CV\n\nSynthetic test content",
            page_count=2,
        ),
    )

    result = save_cv_markdown("synthetic-cv.pdf")

    saved_markdown = tmp_path / "data/input/cv.md"
    assert saved_markdown.read_text(encoding="utf-8") == (
        "# CV\n\nSynthetic test content"
    )
    assert "data/input/cv.md" in result
    assert "Seiten: 2" in result
    assert "extrahierte Zeichen: 22" in result


def test_save_cv_markdown_discovers_pdf_when_path_is_omitted(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    input_dir = tmp_path / "data/input"
    input_dir.mkdir(parents=True)
    source_paths = [
        input_dir / "CV_main.PDF",
        input_dir / "Stralka_CV_ASML.pdf",
        input_dir / "Stralka_CV_BetaSystems.pdf",
        input_dir / "LinkedIn_Profile.pdf",
        input_dir / "notes.pdf",
    ]
    for source_path in source_paths:
        source_path.touch()
    parsed_paths = []
    monkeypatch.setattr(
        "job_application_mcp.modules.documents.cv_tools.parse_cv_pdf",
        lambda path: (
            parsed_paths.append(path)
            or CVDocument(
                text=f"Synthetic {path.name}",
                markdown=f"# {path.name}",
                page_count=1,
            )
        ),
    )

    result = save_cv_markdown()

    assert parsed_paths == [
        source_paths[0].relative_to(tmp_path),
        source_paths[1].relative_to(tmp_path),
        source_paths[2].relative_to(tmp_path),
    ]
    assert (input_dir / "cv_main.md").read_text(encoding="utf-8") == "# CV_main.PDF"
    assert (input_dir / "cv_1.md").read_text(encoding="utf-8") == (
        "# Stralka_CV_ASML.pdf"
    )
    assert (input_dir / "cv_2.md").read_text(encoding="utf-8") == (
        "# Stralka_CV_BetaSystems.pdf"
    )
    assert "cv_main.md" in result
    assert "cv_1.md" in result
    assert "cv_2.md" in result


def test_save_cv_markdown_requires_named_main_cv(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    input_dir = tmp_path / "data/input"
    input_dir.mkdir(parents=True)
    (input_dir / "Another_CV.pdf").touch()

    with pytest.raises(FileNotFoundError, match="cv_main.pdf"):
        save_cv_markdown()


def test_parse_cv_defaults_to_named_main_pdf(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    input_dir = tmp_path / "data/input"
    input_dir.mkdir(parents=True)
    main_pdf = input_dir / "CV_main.pdf"
    main_pdf.touch()
    (input_dir / "Second_CV.pdf").touch()
    parsed_paths = []
    monkeypatch.setattr(
        "job_application_mcp.modules.documents.cv_tools.parse_cv_pdf",
        lambda path: (
            parsed_paths.append(path)
            or CVDocument(text="main", markdown="# Main CV", page_count=1)
        ),
    )

    assert parse_cv() == "# Main CV"
    assert parsed_paths == [main_pdf.relative_to(tmp_path)]
