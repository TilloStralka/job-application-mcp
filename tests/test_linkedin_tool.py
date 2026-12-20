"""Tests for extracting synthetic LinkedIn PDF content."""

from job_application_mcp.modules.documents.linkedin_models import LinkedInDocument
from job_application_mcp.modules.documents.linkedin_tools import save_linkedin_markdown


def test_save_linkedin_markdown_discovers_pdf_and_writes_output(
    tmp_path, monkeypatch
):
    monkeypatch.chdir(tmp_path)
    source_path = tmp_path / "data/input/LinkedIn-Export.PDF"
    source_path.parent.mkdir(parents=True)
    source_path.touch()
    parsed_paths = []
    monkeypatch.setattr(
        "job_application_mcp.modules.documents.linkedin_tools.parse_linkedin_pdf",
        lambda path: (
            parsed_paths.append(path)
            or LinkedInDocument(
                text="Synthetic profile content",
                markdown="# LinkedIn-Profil\n\nSynthetic profile content",
                page_count=2,
            )
        ),
    )

    result = save_linkedin_markdown()

    saved_markdown = tmp_path / "data/input/linkedin_profile.md"
    assert parsed_paths == [source_path.relative_to(tmp_path)]
    assert saved_markdown.read_text(encoding="utf-8") == (
        "# LinkedIn-Profil\n\nSynthetic profile content"
    )
    assert "data/input/linkedin_profile.md" in result
    assert "extrahierte Zeichen: 25" in result
