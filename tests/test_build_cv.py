"""Tests for safe conversion of the CV's supported Markdown to LaTeX."""

import importlib.util
from pathlib import Path
import sys


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/build_cv.py"
SPEC = importlib.util.spec_from_file_location("build_cv", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
build_cv = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = build_cv
SPEC.loader.exec_module(build_cv)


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
    assert r"\begin{CVSkillList}" in result
    assert r"\CVSkillItem{Python\_3}{3 Jahre}" in result
    assert r"\textit{analyst}" in result
    assert r"\$100" in result
    assert r"\# focus" in result
    assert r"CO\textsubscript{2}" in build_cv.escape_latex("CO₂")
    assert r"\CVEntry{Example Role}" in result
    assert r"\CVDate{2020–Present}" in result
    assert r"\CVPageLayout" not in result
    assert r"\begin{minipage}" not in result
    assert "{{" not in result


def test_single_column_template_has_no_sidebar_or_fixed_page_split():
    template = (SCRIPT.parents[1] / "templates/cv/main.tex").read_text(
        encoding="utf-8"
    )
    style = (SCRIPT.parents[1] / "templates/cv/cv_style.sty").read_text(
        encoding="utf-8"
    )

    assert "{{{CV_CONTENT}}}" in template
    assert "CVPageLayout" not in template + style
    assert "minipage" not in template + style
    assert "CVSkillTable" not in style
    assert r"\newenvironment{CVSkillList}" in style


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


def test_core_skills_require_an_explicit_experience_value():
    source = """# Name

## Core Skills
### Data Engineering
- Python
"""

    try:
        build_cv._parse_markdown(source)
    except build_cv.BuildError as error:
        assert "Skill | Experience" in str(error)
    else:
        raise AssertionError("Expected a missing experience value to fail")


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


def test_convert_actual_cv_source(tmp_path):
    source = (SCRIPT.parents[1] / "data/output/cv_output.md").read_text(
        encoding="utf-8"
    )
    template = (SCRIPT.parents[1] / "templates/cv/main.tex").read_text(
        encoding="utf-8"
    )

    result = build_cv.convert_markdown(source, template)
    rendered_path = tmp_path / "cv.tex"
    rendered_path.write_text(result, encoding="utf-8")

    assert r"\CVSection{Profil}" in result
    assert r"\CVSection{Kernkompetenzen}" in result
    assert r"\CVSkillItem{ETL-Entwicklung}{5 Jahre}" in result
    assert r"\CVSkillItem{PostgreSQL}{3 Jahre}" in result
    assert r"\CVSkillItem{Microsoft Fabric}{3 Jahre}" in result
    assert result.count(r"\CVContactTitle") == 1
    assert (
        r"\href{https://www.linkedin.com/in/tillmannstralka}{LinkedIn}"
        in result
    )
    assert r"\href{https://github.com/TilloStralka}{GitHub}" in result
    assert (
        r"\href{https://orcid.org/0000-0002-7984-7399}{ORCID}" in result
    )
    assert "Experience durations above are self-reported" not in source
    assert r"\CVSection{Berufserfahrung}" in result
    assert r"\CVSection{Ausbildung}" in result
    category_order = [
        "Data Engineering",
        "Cloud & Datenplattformen",
        "Programmierung & Datenbanken",
        "BI & Reporting",
        "Data Science & Machine Learning",
        "Beratung & Zusammenarbeit",
        "Wissenschaftliche & Labor-Expertise",
    ]
    positions = [
        result.index(
            r"\CVSkillCategory{" + build_cv._inline_markdown(category) + "}"
        )
        for category in category_order
    ]
    assert positions == sorted(positions)
    for category in category_order:
        rendered_category = (
            r"\CVSkillCategory{" + build_cv._inline_markdown(category) + "}"
        )
        assert rendered_category in result
    skills_source = source.split("## Core Skills", 1)[1].split(
        "## Professional Experience", 1
    )[0]
    for excluded_skill in (
        "Kafka",
        "Palantir Foundry",
        "LabVIEW",
        "Optical microscopy",
    ):
        assert excluded_skill not in skills_source
    assert "{{" not in result
    assert "TeX Gyre" not in result
    assert r"\CVPageLayout" not in result
    assert rendered_path.is_file()


def test_skill_duration_is_rendered_inline_without_a_duration_column():
    style = (SCRIPT.parents[1] / "templates/cv/cv_style.sty").read_text(
        encoding="utf-8"
    )

    assert r"\newcommand{\CVSkillItem}" in style
    assert "EXPERIENCE" not in style
    assert r"\makebox[1.3cm]" not in style


def test_plain_page_numbers_are_muted_and_right_aligned():
    style = (SCRIPT.parents[1] / "templates/cv/cv_style.sty").read_text(
        encoding="utf-8"
    )

    assert r"\renewcommand{\ps@plain}" in style
    assert r"\hfil{\color{CVMuted}" in style
    assert r"\hspace{0.25cm}" in style
