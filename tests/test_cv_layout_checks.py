"""Use synthetic PDFs to exercise layout diagnostics without personal data."""

import pymupdf
import pytest
from PIL import Image
from io import BytesIO

from job_application_mcp.modules.cv import build, tools
from job_application_mcp.modules.cv.layout import inspect_layout


def make_pdf(path, positions):
    with pymupdf.open() as document:
        for x, y, text in positions:
            page = document.new_page(width=595, height=842)
            if text:
                page.insert_text((x, y), text)
        document.save(path)


def test_layout_passes_without_exposing_text(tmp_path):
    path = tmp_path / "cv.pdf"
    make_pdf(path, [(60, 80, "Synthetic content"), (60, 80, "More content")])
    report = inspect_layout(path, "Normal log", 2)
    assert report["technical_pass"]
    assert report["page_count"] == 2
    assert report["visual_review_required"]
    assert "Synthetic" not in str(report)


def test_layout_flags_overflow_page_count_and_empty_pages(tmp_path):
    path = tmp_path / "cv.pdf"
    make_pdf(path, [(5, 80, "Outside"), (60, 80, "")])
    report = inspect_layout(path, r"Overfull \hbox (12.5pt too wide)", 1)
    assert set(report["issues"]) == {
        "page_count_mismatch", "latex_overfull_box",
        "text_outside_content_bounds", "page_without_detectable_text",
    }
    assert report["max_overfull_pt"] == 12.5
    assert not report["technical_pass"]


def test_check_validates_before_build_and_selects_variant(tmp_path, monkeypatch):
    calls = []
    path = tmp_path / "cv.pdf"
    make_pdf(path, [(60, 80, "Example")])

    def render(**kwargs):
        calls.append(kwargs["variant_pages"])
        kwargs["diagnostics"].append("")
        return tmp_path / "cv.tex", path

    monkeypatch.setattr(tools, "render_cv", render)
    with pytest.raises(ValueError):
        tools.check_cv_layout(3)
    assert not calls
    assert tools.check_cv_layout(1, variant=True)["technical_pass"]
    assert calls == [1]


def test_variant_uses_separate_files(tmp_path, monkeypatch):
    monkeypatch.setattr(build, "SOURCE", tmp_path / "cv_output.md")
    monkeypatch.setattr(build, "OUTPUT_TEX", tmp_path / "cv_output.tex")
    monkeypatch.setattr(build, "OUTPUT_PDF", tmp_path / "cv_output.pdf")
    template = tmp_path / "main.tex"
    template.write_text("{{CV_TITLE}}\n{{CV_CONTENT}}", encoding="utf-8")
    monkeypatch.setattr(build, "TEMPLATE", template)
    (tmp_path / "cv_output_1page.md").write_text(
        "# Example\n\n## Profile\nText.", encoding="utf-8"
    )
    tex, pdf = build.render_cv(compile_pdf=False, variant_pages=1)
    assert tex == tmp_path / "cv_output_1page.tex"
    assert pdf is None
    assert not (tmp_path / "cv_output.tex").exists()


def test_geometry_reports_image_overlap_and_whitespace(tmp_path):
    path = tmp_path / "layout.pdf"
    image = BytesIO()
    Image.new("RGB", (40, 50), "white").save(image, format="PNG")
    with pymupdf.open() as document:
        page = document.new_page(width=595, height=842)
        page.insert_text((60, 90), "Synthetic overlap")
        page.insert_image(pymupdf.Rect(60, 75, 180, 110), stream=image.getvalue())
        document.save(path)
    report = inspect_layout(path, "", 1)
    assert "text_image_overlap" in report["issues"]
    assert "underfilled_page_1" in report["warnings"]
    assert report["pages"][0]["bottom_gap_pt"] > 0
    assert "Synthetic" not in str(report)
