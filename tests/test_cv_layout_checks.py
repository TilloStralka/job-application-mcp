"""Use synthetic PDFs to exercise layout diagnostics without personal data."""

import pymupdf
import pytest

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


def test_layout_reports_underfill_and_block_geometry_without_text(tmp_path):
    path = tmp_path / "sparse.pdf"
    make_pdf(path, [(60, 80, "Private candidate text")])
    report = inspect_layout(path, "", 1)
    page = report["pages"][0]
    assert report["technical_pass"]
    assert report["warnings"] == ["underfilled_page_1"]
    assert page["bottom_gap_ratio"] > 0.8
    assert page["occupied_height_ratio"] < 0.1
    assert page["text_blocks"][0]["height_pt"] > 0
    assert "Private candidate text" not in str(report)


def test_layout_flags_image_overflow_and_text_collision(tmp_path):
    path = tmp_path / "collision.pdf"
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 20, 20), False)
    pix.clear_with(180)
    with pymupdf.open() as document:
        page = document.new_page(width=595, height=842)
        page.insert_image(pymupdf.Rect(5, 65, 150, 210), pixmap=pix)
        page.insert_text((60, 90), "Synthetic overlap")
        document.save(path)
    report = inspect_layout(path, "CVLAYOUT_OVERSIZED_BLOCK", 1)
    assert {"image_outside_content_bounds", "text_image_overlap",
            "cv_block_exceeds_page"} <= set(report["issues"])
    assert report["pages"][0]["image_count"] == 1
    assert not report["technical_pass"]
