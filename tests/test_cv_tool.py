"""Tests for saving synthetic CV Markdown without personal documents."""

from job_application_mcp.models.cv import CVDocument
from job_application_mcp.tools.cv import save_cv_markdown


def test_save_cv_markdown_writes_parser_result(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        "job_application_mcp.tools.cv.parse_cv_pdf",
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
    source_path = tmp_path / "data/input/MY_CV_2026.PDF"
    source_path.parent.mkdir(parents=True)
    source_path.touch()
    parsed_paths = []
    monkeypatch.setattr(
        "job_application_mcp.tools.cv.parse_cv_pdf",
        lambda path: (
            parsed_paths.append(path)
            or CVDocument(
                text="Synthetic test content",
                markdown="# CV\n\nSynthetic test content",
                page_count=1,
            )
        ),
    )

    save_cv_markdown()

    assert parsed_paths == [source_path.relative_to(tmp_path)]
