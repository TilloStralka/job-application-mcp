"""Synthetic regressions for the bounded layout-only fit tool."""
from pathlib import Path

import pytest

from job_application_mcp.modules.cv import build, fit
from job_application_mcp.modules.cv.build import convert_markdown


def setup_paths(tmp_path, monkeypatch):
    source = tmp_path / "cv_output.md"
    source.write_text("# Example Candidate\n\n## Profile\nEvidence.\n")
    output_tex = tmp_path / "cv_output.tex"
    output_pdf = tmp_path / "cv_output.pdf"
    output_tex.write_text("Old TeX")
    output_pdf.write_bytes(b"old PDF")
    monkeypatch.setattr(build, "SOURCE", source)
    monkeypatch.setattr(build, "OUTPUT_TEX", output_tex)
    monkeypatch.setattr(build, "OUTPUT_PDF", output_pdf)
    return source, output_tex, output_pdf


def fake_render(calls):
    def render(**kwargs):
        profile = kwargs["layout_profile"]
        calls.append(profile)
        folder = kwargs["candidate_dir"]
        tex, pdf = folder / "cv.tex", folder / "cv.pdf"
        tex.write_text(profile)
        pdf.write_bytes(profile.encode())
        kwargs["diagnostics"].append(profile)
        kwargs["photo_diagnostics"].append({"status": "missing", "warnings": []})
        return tex, pdf
    return render


def report(target, *, passes, gap, page_count=1):
    return {
        "technical_pass": passes,
        "target_pages": target,
        "page_count": page_count,
        "issues": [] if passes else ["page_count_mismatch"],
        "warnings": ["underfilled_page_1"] if gap > .30 else [],
        "max_overfull_pt": 0.0,
        "pages": [{"bottom_gap_ratio": gap}],
    }


def test_fit_publishes_best_profile_and_keeps_source(tmp_path, monkeypatch):
    source, tex, pdf = setup_paths(tmp_path, monkeypatch)
    before = source.read_bytes()
    calls = []
    monkeypatch.setattr(build, "render_cv", fake_render(calls))
    monkeypatch.setattr(fit, "inspect_layout", lambda p, profile, target:
        report(target, passes=True, gap={"balanced": .40, "airy": .12, "compact": .48}[profile]))
    result = fit.fit_cv_layout(1)
    assert calls == ["balanced", "airy"]
    assert result["selected_profile"] == "airy"
    assert result["published"] and result["visual_review_required"]
    assert tex.read_text() == "airy" and pdf.read_bytes() == b"airy"
    assert source.read_bytes() == before


def test_fit_exhaustion_preserves_existing_artifacts(tmp_path, monkeypatch):
    source, tex, pdf = setup_paths(tmp_path, monkeypatch)
    before = source.read_bytes()
    calls = []
    monkeypatch.setattr(build, "render_cv", fake_render(calls))
    monkeypatch.setattr(fit, "inspect_layout", lambda p, profile, target:
        report(target, passes=False, gap=.1, page_count=2))
    result = fit.fit_cv_layout(1)
    assert calls == ["balanced", "compact", "airy"]
    assert not result["published"]
    assert result["next_action"] == "review_diagnostics_and_content_triage"
    assert tex.read_text() == "Old TeX" and pdf.read_bytes() == b"old PDF"
    assert source.read_bytes() == before


def test_fit_rejects_excessive_budget_and_invalid_target():
    with pytest.raises(ValueError):
        fit.fit_cv_layout(2, max_attempts=4)
    with pytest.raises(ValueError):
        fit.fit_cv_layout(3)
    with pytest.raises(ValueError):
        fit.fit_cv_layout(2, skill_layout="unknown")


@pytest.mark.parametrize("stacked_gap,passes,expected", [
    (.04, True, "stacked"),
    (.20, True, "inline"),
    (.02, False, "inline"),
])
def test_auto_skills_use_first_page_space(tmp_path, monkeypatch, stacked_gap, passes, expected):
    source, _, _ = setup_paths(tmp_path, monkeypatch)
    source.write_text("# Example\n\n## Core Skills\n### Engineering\n- Python\n")
    calls = []

    def render(**kwargs):
        layout = kwargs["skill_layout"]
        calls.append(layout)
        tex, pdf = fake_render([])(**kwargs)
        kwargs["diagnostics"][-1] = layout
        return tex, pdf

    monkeypatch.setattr(build, "render_cv", render)
    monkeypatch.setattr(fit, "inspect_layout", lambda p, layout, target:
        report(target, passes=passes if layout == "stacked" else True,
               gap=stacked_gap if layout == "stacked" else .12, page_count=target))
    result = fit.fit_cv_layout(2, max_attempts=2)
    assert calls == ["inline", "stacked"]
    assert result["selected_skill_layout"] == expected


def test_auto_skills_skip_stacking_when_space_is_low(tmp_path, monkeypatch):
    source, _, _ = setup_paths(tmp_path, monkeypatch)
    source.write_text("# Example\n\n## Core Skills\n### Engineering\n- Python\n")
    calls = []
    monkeypatch.setattr(build, "render_cv", fake_render(calls))
    monkeypatch.setattr(fit, "inspect_layout", lambda p, profile, target:
        report(target, passes=True, gap=.01))
    result = fit.fit_cv_layout(2)
    assert calls == ["balanced"]
    assert result["selected_skill_layout"] == "inline"


def test_stacked_skill_setting_reaches_latex():
    template = (Path(__file__).resolve().parents[1] / "templates/cv/main.tex").read_text()
    result = convert_markdown("# Example\n## Core Skills\n### Engineering\n- Python", template,
                              skill_layout="stacked")
    assert r"\renewcommand{\CVSkillStacked}{ 1 }" in result


def test_semantic_groups_have_their_own_keep_block():
    source = """# Candidate
## Contact
[Link](https://example.test)
## Professional Profile
Example profile.
## Core Skills
### Category 1
- Skill A | 2
### Category 2
- Skill B | —
## Professional Experience
### Role 1
**2021 – 2022**
- Example work.
### Role 2
**2020 – 2021**
- Other work.
## Education
### School
- Degree.
"""
    template = (Path(__file__).resolve().parents[1] / "templates/cv/main.tex").read_text()
    result = convert_markdown(source, template, layout_profile="compact", with_photo=True)
    assert r"\CVHeader{Candidate}" in result
    assert r"\href{https://example.test}{Link}" in result
    assert "{1}" in result
    assert r"\renewcommand{\CVSpacingScale}{ 0.82 }" in result
    assert result.count(r"\begin{CVBlock}") == 6
    assert result.count(r"\end{CVBlock}") == 6
    assert result.index(r"\CVEntryDate{Role 1}") < result.index(r"\CVEntryDate{Role 2}")


def test_fit_rejects_symlinked_output_before_compilation(tmp_path, monkeypatch):
    _, tex, pdf = setup_paths(tmp_path, monkeypatch)
    protected = tmp_path / "source-evidence.md"
    protected.write_text("Protected")
    pdf.unlink()
    pdf.symlink_to(protected)
    with pytest.raises(build.BuildError, match="symbolic-link"):
        fit.fit_cv_layout(1)
    assert protected.read_text() == "Protected"
    assert tex.read_text() == "Old TeX"
