"""Tests for safe conversion of the CV's supported Markdown to LaTeX."""

from pathlib import Path

from job_application_mcp.modules.cv import build as build_cv

ROOT = Path(__file__).resolve().parents[1]


def test_convert_markdown_renders_single_column_and_escapes_text():
    source = """# Name & 50% ready

Contact [GitHub](https://example.test/a_b).

## Core Skills
### Data Engineering
- Python_3 | 3

## Professional Profile
An *analyst* with $100 experience and a # focus.

### Example Role
**2020–Present**
"""
    template = r"\CVName{{{CV_TITLE}}}" + "\n{{{CV_CONTENT}}}\n"

    result = build_cv.convert_markdown(source, template)

    assert r"\CVName{Name \& 50\% ready}" in result
    assert r"\href{https://example.test/a\_b}{GitHub}" in result
    assert r"\CVContact{Contact" in result
    assert r"\CVSection{Profil}" in result
    assert r"\CVSection{Kernkompetenzen}" in result
    assert r"\CVSection{Profil}" in result
    assert r"\CVSkillCategory{Data Engineering}" in result
    assert r"\CVSkillItems{Python\_3}" in result
    assert "3 Jahre" not in result
    assert r"\textit{analyst}" in result
    assert r"\$100" in result
    assert r"\# focus" in result
    assert r"CO\textsubscript{2}" in build_cv.escape_latex("CO₂")
    assert r"\CVEntryDate{Example Role}{2020–Present}" in result
    assert r"\CVPageLayout" not in result
    assert r"\begin{minipage}" not in result
    assert "{{" not in result


def test_single_column_template_keeps_entries_together():
    template = (ROOT / "templates/cv/main.tex").read_text(
        encoding="utf-8"
    )
    style = (ROOT / "templates/cv/cv_style.sty").read_text(
        encoding="utf-8"
    )

    assert "{{{CV_CONTENT}}}" in template
    assert "CVPageLayout" not in template + style
    assert r"\begin{minipage}{\linewidth}" in style
    assert r"\newenvironment{CVBlock}" in style
    assert "CV block exceeds one page" in style
    assert "CVSkillTable" not in style
    assert r"\newcommand{\CVSkillItems}" in style


def test_core_skills_reject_non_numeric_experience_values():
    source = """# Name

## Core Skills
### Data Engineering
- Python | about 3 years
"""

    try:
        build_cv._parse_markdown(source)
    except build_cv.BuildError as error:
        assert "number of years" in str(error)
    else:
        raise AssertionError("Expected malformed experience value to fail")


def test_convert_markdown_rejects_misplaced_heading():
    source = "# Name\n\n#### Unsupported"

    try:
        build_cv.convert_markdown(source, "{{CV_TITLE}}")
    except build_cv.BuildError as error:
        assert "Unsupported or misplaced" in str(error)
    else:
        raise AssertionError("Expected unsupported heading to fail")


def test_core_skills_allow_omitting_experience_values():
    source = """# Name

## Core Skills
### Data Engineering
- Python
"""

    _, _, sections = build_cv._parse_markdown(source)
    assert r"\CVSkillItems{Python}" in sections[0].content


def test_missing_latex_package_diagnostic_names_manual_install_command(
    tmp_path, monkeypatch
):
    class CompilerResult:
        returncode = 1
        stdout = "! LaTeX Error: File `paracol.sty' not found."
        stderr = ""

    def fake_run(*args, **kwargs):
        return CompilerResult()

    monkeypatch.setattr(build_cv.shutil, "which", lambda compiler: compiler)
    monkeypatch.setattr(build_cv.subprocess, "run", fake_run)
    tex_path = tmp_path / "cv.tex"
    tex_path.write_text("\\documentclass{article}", encoding="utf-8")

    try:
        build_cv._compile_pdf("xelatex", tex_path)
    except build_cv.BuildError as error:
        assert "LaTeX package 'paracol' is missing" in str(error)
        assert "tlmgr install paracol" in str(error)
    else:
        raise AssertionError("Expected missing package to fail compilation")


def test_convert_synthetic_cv_source():
    source = """# Example Candidate

[LinkedIn](https://example.test/profile)

## Core Skills
### Data Engineering
- Python | 3

### Scientific & Laboratory Expertise
- Measurement analysis | 5

## Professional Experience
### Example Role
**2020–Present**
"""
    template = (ROOT / "templates/cv/main.tex").read_text(encoding="utf-8")
    result = build_cv.convert_markdown(source, template)

    assert r"\href{https://example.test/profile}{LinkedIn}" in result
    assert r"\CVSkillItems{Python}" in result
    assert "Jahre" not in result
    assert r"\CVSkillCategory{Data Engineering}" in result
    assert result.index("Data Engineering") < result.index("Scientific")
    assert "{{" not in result
    assert r"\CVPageLayout" not in result


def test_skill_categories_are_compact_without_duration_columns():
    style = (ROOT / "templates/cv/cv_style.sty").read_text(
        encoding="utf-8"
    )

    assert r"\newcommand{\CVSkillItems}" in style
    assert r"\CVSkillItem}" not in style
    assert "EXPERIENCE" not in style
    assert r"\makebox[1.3cm]" not in style


def test_plain_page_numbers_are_muted_and_right_aligned():
    style = (ROOT / "templates/cv/cv_style.sty").read_text(
        encoding="utf-8"
    )

    assert r"\renewcommand{\ps@plain}" in style
    assert r"\CVFooterName\space|\space Lebenslauf\hfill Seite \thepage" in style
    assert r"\rlap{\raisebox" in style


def test_reference_layout_groups_entries_and_breaks_after_first_role():
    source = """# Example

*Data Engineer*

## Contact
Berlin

example@example.test

[GitHub](https://example.test/github)

## Professional Experience
### First role
**2020–2022**

- First bullet

### Second role
**2022–Present**

- Second bullet
"""
    result = build_cv.convert_markdown(source, "{{CV_TITLE}}\n{{CV_CONTENT}}")
    assert r"\CVSubtitle{Data Engineer}" in result
    assert r"\href{https://example.test/github}{GitHub}" in result
    assert result.count(r"\begin{CVBlock}") == 2
    assert result.index(r"\end{CVBlock}") < result.index(r"\CVExperienceContinuation")
    assert result.index(r"\CVExperienceContinuation") < result.index("Second role")
    compact = build_cv.convert_markdown(
        source, "{{CV_TITLE}}\n{{CV_CONTENT}}", page_layout=1
    )
    assert r"\CVExperienceContinuation" not in compact
