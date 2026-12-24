"""Exercise real synthetic PDFs and protect existing Markdown on empty input."""

import pymupdf
import pytest

from job_application_mcp.modules.documents.cv_tools import save_cv_markdown
from job_application_mcp.modules.documents.linkedin_tools import save_linkedin_markdown


def test_text_pdfs_are_converted_locally(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    inputs = tmp_path / "data/input"
    inputs.mkdir(parents=True)
    for filename, lines in (
        ("cv_main.pdf", ["Example Candidate", "Experience", "Built sample pipelines"]),
        ("linkedin.pdf", ["Example Candidate", "Summary", "Data analyst"]),
    ):
        with pymupdf.open() as document:
            page = document.new_page()
            page.insert_text((50, 50), "\n".join(lines))
            document.save(inputs / filename)
    save_cv_markdown()
    save_linkedin_markdown()
    assert "sample pipelines" in (inputs / "cv_main.md").read_text()
    assert "Data analyst" in (inputs / "linkedin_profile.md").read_text()


@pytest.mark.parametrize("filename,tool,output", [
    ("cv_main.pdf", save_cv_markdown, "cv_main.md"),
    ("linkedin.pdf", save_linkedin_markdown, "linkedin_profile.md"),
])
def test_empty_pdf_does_not_replace_existing_markdown(
    tmp_path, monkeypatch, filename, tool, output
):
    monkeypatch.chdir(tmp_path)
    inputs = tmp_path / "data/input"
    inputs.mkdir(parents=True)
    with pymupdf.open() as document:
        document.new_page()
        document.save(inputs / filename)
    (inputs / output).write_text("Existing content")
    with pytest.raises(ValueError, match="OCR"):
        tool()
    assert (inputs / output).read_text() == "Existing content"


def test_batch_import_checks_all_outputs_before_writing(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    inputs = tmp_path / "data/input"
    inputs.mkdir(parents=True)
    for filename in ("cv_main.pdf", "second_cv.pdf"):
        with pymupdf.open() as document:
            page = document.new_page()
            page.insert_text((50, 50), "Example Candidate")
            document.save(inputs / filename)
    (inputs / "cv_1.md").write_text("Existing supplementary CV")
    with pytest.raises(FileExistsError, match="overwrite"):
        save_cv_markdown()
    assert not (inputs / "cv_main.md").exists()
    assert (inputs / "cv_1.md").read_text() == "Existing supplementary CV"
    save_cv_markdown(overwrite=True)
    assert (inputs / "cv_main.md").exists()
    assert "Example Candidate" in (inputs / "cv_1.md").read_text()


def test_linkedin_import_requires_explicit_overwrite(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    inputs = tmp_path / "data/input"
    inputs.mkdir(parents=True)
    with pymupdf.open() as document:
        page = document.new_page()
        page.insert_text((50, 50), "Example Candidate")
        document.save(inputs / "linkedin.pdf")
    (inputs / "linkedin_profile.md").write_text("Existing profile")
    with pytest.raises(FileExistsError):
        save_linkedin_markdown()
    assert (inputs / "linkedin_profile.md").read_text() == "Existing profile"
    save_linkedin_markdown(overwrite=True)
    assert "Example Candidate" in (inputs / "linkedin_profile.md").read_text()
