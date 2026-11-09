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


def test_convert_markdown_places_sections_in_columns_and_escapes_text():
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
    template = (
        r"\CVName{{{CV_TITLE}}}"
        "\n{{CONTACT_CONTENT}}\n{{SIDEBAR_PAGE_ONE}}\n{{MAIN_PAGE_ONE}}"
        "\n{{SIDEBAR_PAGE_TWO}}\n{{MAIN_PAGE_TWO}}\n"
    )

    result = build_cv.convert_markdown(source, template)

    assert r"\CVName{Name \& 50\% ready}" in result
    assert r"\href{https://example.test/a\_b}{GitHub}" in result
    assert r"\CVContact{Contact" in result
    assert r"\CVSkillsHeader" in result
    assert result.count(r"\CVSkillsHeader") == 1
    assert r"\CVSection{Professional Profile}" in result
    assert r"\CVSkillCategory{Data Engineering}" in result
    assert r"\begin{CVSkillTable}" in result
    assert r"\CVSkillRow{Python\_3}{3}" in result
    assert r"\textit{analyst}" in result
    assert r"\$100" in result
    assert r"\# focus" in result
    assert r"CO\textsubscript{2}" in build_cv.escape_latex("CO₂")
    assert r"\CVEntry{Example Role}" in result
    assert r"\CVDate{2020–Present}" in result
    assert r"\item " not in result.split(r"\CVSection{Professional Profile}")[0]
    assert "{{" not in result


def test_core_skills_split_balances_arbitrary_categories_without_repeated_headers():
    sections = build_cv._parse_markdown(
        """# Name

## Core Skills
### Cloud Platforms
- Azure | 3

### Scientific Analysis
- Measurement data | 8

### Programming
- Python | 8

### Data Engineering
- ETL | 5
"""
    )[2]

    first_page, second_page = build_cv._render_core_skills(sections)

    assert "Cloud Platforms" in first_page
    assert "Scientific Analysis" in first_page
    assert "Programming" in second_page
    assert "Data Engineering" in second_page
    assert first_page.count("Experience (years)") == 0
    assert second_page.count("Experience (years)") == 0
    assert first_page.startswith(r"\CVSkillsHeader")
    assert second_page.startswith(r"\CVSkillsContinuation")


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

    assert r"\CVSection{Professional Profile}" in result
    assert r"\CVSkillsHeader" in result
    assert r"\CVSkillsContinuation" in result
    assert r"\CVSkillRow{ETL development}{5}" in result
    assert r"\CVSkillRow{PostgreSQL}{3}" in result
    assert r"\CVSkillRow{Microsoft Fabric}{3}" in result
    assert result.count(r"\CVSkillsHeader") == 1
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
    assert r"\CVSection{Professional Experience}" in result
    assert r"\CVSection{Professional Experience (continued)}" in result
    category_order = [
        "Data Engineering",
        "Cloud & Data Platforms",
        "Programming & Databases",
        "BI & Supporting Tools",
        "Data Science & Machine Learning",
        "Consulting & Industry Experience",
        "Scientific & Laboratory Expertise",
    ]
    positions = [
        result.index(
            r"\CVSkillCategory{" + build_cv._inline_markdown(category) + "}"
        )
        for category in category_order
    ]
    assert positions == sorted(positions)
    page_one_sidebar = result.split(r"\CVSection{Professional Profile}", 1)[0]
    page_two_sidebar = result.split(r"\CVSkillsContinuation", 1)[1].split(
        r"\CVSection{Professional Experience (continued)}", 1
    )[0]
    for category in category_order[:4]:
        rendered_category = (
            r"\CVSkillCategory{" + build_cv._inline_markdown(category) + "}"
        )
        assert rendered_category in page_one_sidebar
        assert rendered_category not in page_two_sidebar
    for category in category_order[4:]:
        rendered_category = (
            r"\CVSkillCategory{" + build_cv._inline_markdown(category) + "}"
        )
        assert rendered_category in page_two_sidebar
    sidebar_source = source.split("## Core Skills", 1)[1].split(
        "## Professional Experience", 1
    )[0]
    for excluded_skill in (
        "Kafka",
        "Palantir Foundry",
        "SAP BW",
        "LabVIEW",
        "Optical microscopy",
    ):
        assert excluded_skill not in sidebar_source
    assert "{{" not in result
    assert "TeX Gyre" not in result
    assert rendered_path.is_file()


def test_skill_experience_heading_is_two_lines_aligned_to_duration_column():
    style = (SCRIPT.parents[1] / "templates/cv/cv_style.sty").read_text(
        encoding="utf-8"
    )
    header = style.split(r"\newcommand{\CVSkillsHeader}", maxsplit=1)[1]
    header = header.split(r"\newcommand{\CVSkillsContinuation}", maxsplit=1)[0]

    assert r"\makebox[1.3cm][r]" in header
    assert r"\shortstack[r]{EXPERIENCE\\(YEARS)}" in header
    assert "Experience (years)" not in header


def test_plain_page_numbers_are_muted_and_right_aligned():
    style = (SCRIPT.parents[1] / "templates/cv/cv_style.sty").read_text(
        encoding="utf-8"
    )

    assert r"\renewcommand{\ps@plain}" in style
    assert r"\hfil{\color{CVMuted}" in style
    assert r"\hspace{0.25cm}" in style
