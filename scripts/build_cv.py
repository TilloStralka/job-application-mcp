#!/usr/bin/env python3
"""Convert the prepared CV Markdown to LaTeX and optionally compile a PDF."""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/output/cv_output.md"
TEMPLATE = ROOT / "templates/cv/main.tex"
STYLE = ROOT / "templates/cv/cv_style.sty"
OUTPUT_TEX = ROOT / "data/output/cv_output.tex"
OUTPUT_PDF = ROOT / "data/output/cv_output.pdf"

_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
_LIST_ITEM = re.compile(r"^\s*[-+*]\s+(.+?)\s*$")


class BuildError(Exception):
    """A user-actionable CV build error."""


@dataclass
class Section:
    title: str
    content: list[str] = field(default_factory=list)


def escape_latex(text: str) -> str:
    """Escape plain source text for XeLaTeX."""
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}",
        "₂": r"\textsubscript{2}",
    }
    return "".join(replacements.get(character, character) for character in text)


def _inline_markdown(text: str) -> str:
    """Convert supported bold, italic and HTTP(S) links after escaping text."""
    output: list[str] = []
    position = 0
    pattern = re.compile(
        r"\*\*(.+?)\*\*|\*(.+?)\*|\[([^\]]+)\]\((https?://[^)\s]+)\)"
    )
    for match in pattern.finditer(text):
        output.append(escape_latex(text[position : match.start()]))
        if match.group(1) is not None:
            output.append(r"\textbf{" + _inline_markdown(match.group(1)) + "}")
        elif match.group(2) is not None:
            output.append(r"\textit{" + _inline_markdown(match.group(2)) + "}")
        else:
            label, url = match.group(3), match.group(4)
            output.append(
                r"\href{" + escape_latex(url) + "}{" + _inline_markdown(label) + "}"
            )
        position = match.end()
    output.append(escape_latex(text[position:]))
    return "".join(output)


def _parse_markdown(markdown: str) -> tuple[str, list[str], list[Section]]:
    """Parse the CV's supported Markdown blocks into a title and sections."""
    title: str | None = None
    contact: list[str] = []
    sections: list[Section] = []
    current: Section | None = None
    paragraph: list[str] = []
    list_items: list[str] = []

    def flush_paragraph() -> None:
        nonlocal paragraph
        if paragraph:
            text = " ".join(line.strip() for line in paragraph)
            if current is None:
                contact.append(r"\CVContact{" + _inline_markdown(text) + "}")
            elif current.title == "Contact":
                current.content.append(
                    r"\CVContact{" + _inline_markdown(text) + "}"
                )
            elif re.fullmatch(r"\*\*.+\*\*", text):
                current.content.append(
                    r"\CVDate{"
                    + _inline_markdown(text[2:-2].strip())
                    + "}"
                )
            else:
                current.content.append(
                    r"\CVParagraph{" + _inline_markdown(text) + "}"
                )
            paragraph = []

    def flush_list() -> None:
        nonlocal list_items
        if list_items:
            if current is None:
                raise BuildError("Found a list before the first CV section.")
            if current.title == "Core Skills":
                rows: list[str] = []
                for item in list_items:
                    skill, separator, experience = item.partition("|")
                    if not separator:
                        raise BuildError(
                            "Core Skills entries must use 'Skill | Experience' "
                            "format; use a number or an em dash when experience "
                            "is unspecified."
                        )
                    experience = experience.strip()
                    if not re.fullmatch(r"\d+|—", experience):
                        raise BuildError(
                            "Core Skills experience must be a number of years "
                            "or an em dash when unspecified."
                        )
                    rows.append(
                        r"\CVSkillRow{"
                        + _inline_markdown(skill.strip())
                        + "}{"
                        + _inline_markdown(experience)
                        + "}"
                    )
                current.content.append(
                    r"\begin{CVSkillTable}"
                    + "\n"
                    + "\n".join(rows)
                    + "\n"
                    + r"\end{CVSkillTable}"
                )
            elif current.title in {
                "Certifications",
                "Languages",
                "Additional Information",
            }:
                current.content.extend(
                    r"\CVSidebarLine{" + _inline_markdown(item) + "}"
                    for item in list_items
                )
            else:
                items = "\n".join(
                    r"\item " + _inline_markdown(item) for item in list_items
                )
                current.content.append(
                    r"\begin{CVList}"
                    + "\n"
                    + items
                    + "\n"
                    + r"\end{CVList}"
                )
            list_items = []

    for line in markdown.splitlines():
        heading = _HEADING.match(line)
        if heading:
            flush_paragraph()
            flush_list()
            level = len(heading.group(1))
            heading_text = heading.group(2).strip()
            if level == 1 and title is None:
                title = heading_text
                continue
            if level == 2:
                current = Section(heading_text)
                sections.append(current)
            elif level == 3 and current is not None:
                if current.title == "Core Skills":
                    current.content.append(
                        r"\CVSkillCategory{"
                        + _inline_markdown(heading_text)
                        + "}"
                    )
                else:
                    current.content.append(
                        r"\CVEntry{" + _inline_markdown(heading_text) + "}"
                    )
            else:
                raise BuildError(
                    f"Unsupported or misplaced Markdown heading: {line}"
                )
            continue

        if not line.strip():
            flush_paragraph()
            flush_list()
            continue

        item = _LIST_ITEM.match(line)
        if item:
            flush_paragraph()
            list_items.append(item.group(1))
        else:
            flush_list()
            paragraph.append(line)

    flush_paragraph()
    flush_list()
    if title is None:
        raise BuildError("The Markdown source must start with a level-one title.")
    if not sections:
        raise BuildError("The Markdown source contains no level-two sections.")
    return title, contact, sections


def _render_sections(sections: list[Section], *, sidebar: bool) -> str:
    sidebar_titles = {
        "Contact",
        "Core Skills",
        "Certifications",
        "Languages",
        "Additional Information",
    }
    selected = [
        section
        for section in sections
        if (section.title in sidebar_titles) == sidebar
        and section.title != "Core Skills"
    ]
    rendered: list[str] = []
    for section in selected:
        content = "\n".join(section.content)
        heading = (
            r"\CVContactTitle"
            if section.title == "Contact"
            else r"\CVSection{" + _inline_markdown(section.title) + "}"
        )
        rendered.append(
            heading + "\n" + content
        )
    return "\n\n".join(rendered)


def _render_core_skills(sections: list[Section]) -> tuple[str, str]:
    core_skills = next(
        (section for section in sections if section.title == "Core Skills"),
        None,
    )
    if core_skills is None:
        return "", ""

    groups: list[list[str]] = []
    for block in core_skills.content:
        if block.startswith(r"\CVSkillCategory{") or not groups:
            groups.append([block])
        else:
            groups[-1].append(block)

    def group_weight(group: list[str]) -> int:
        weight = 2
        for block in group:
            for skill in re.findall(r"\\CVSkillRow\{([^{}]*)\}", block):
                weight += max(1, (len(skill) + 43) // 44)
        return weight

    first_page: list[str] = []
    second_page: list[str] = []
    if len(groups) > 1:
        weights = [group_weight(group) for group in groups]
        split_index = min(
            range(1, len(groups)),
            key=lambda index: abs(
                sum(weights[:index]) - 0.53 * sum(weights)
            ),
        )
        first_page = [block for group in groups[:split_index] for block in group]
        second_page = [block for group in groups[split_index:] for block in group]
    elif groups:
        first_page = groups[0]
    first = (
        r"\CVSkillsHeader" + "\n" + "\n".join(first_page)
        if first_page
        else ""
    )
    second = (
        r"\CVSkillsContinuation" + "\n" + "\n".join(second_page)
        if second_page
        else ""
    )
    return first, second


def _render_main_pages(sections: list[Section]) -> tuple[str, str]:
    page_one: list[str] = []
    page_two: list[str] = []

    for section in sections:
        if section.title in {
            "Contact",
            "Core Skills",
            "Certifications",
            "Languages",
            "Additional Information",
        }:
            continue

        if section.title == "Professional Profile":
            page_one.extend(
                [
                    r"\CVSection{" + _inline_markdown(section.title) + "}",
                    *section.content,
                ]
            )
        elif section.title == "Professional Experience":
            entries: list[list[str]] = []
            for block in section.content:
                if block.startswith(r"\CVEntry{"):
                    entries.append([block])
                elif entries:
                    entries[-1].append(block)
                else:
                    entries.append([block])

            first_entries = entries[:2]
            remaining_entries = entries[2:]
            if first_entries:
                page_one.append(r"\CVSection{Professional Experience}")
                for entry in first_entries:
                    page_one.extend(entry)
                    page_one.append(r"\CVEntryDivider")
            if remaining_entries:
                page_two.append(r"\CVSection{Professional Experience (continued)}")
                for entry in remaining_entries:
                    page_two.extend(entry)
                    page_two.append(r"\CVEntryDivider")
        else:
            page_two.extend(
                [
                    r"\CVSection{" + _inline_markdown(section.title) + "}",
                    *section.content,
                ]
            )

    return "\n".join(page_one), "\n".join(page_two)


def convert_markdown(markdown: str, template: str) -> str:
    """Render the supported Markdown content into the reusable LaTeX template."""
    title, contact, sections = _parse_markdown(markdown)
    main_page_one, main_page_two = _render_main_pages(sections)
    sidebar_page_one, continued_skills = _render_core_skills(sections)
    contact_section = [
        section for section in sections if section.title == "Contact"
    ]
    contact_content = _render_sections(contact_section, sidebar=True)
    sidebar_page_one = "\n\n".join(
        part for part in (contact_content, sidebar_page_one) if part
    )
    sidebar_sections = [
        section
        for section in sections
        if section.title
        in {"Certifications", "Languages", "Additional Information"}
    ]
    sidebar_page_two = "\n\n".join(
        part
        for part in (
            continued_skills,
            _render_sections(sidebar_sections, sidebar=True),
        )
        if part
    )
    replacements = {
        "{{CV_TITLE}}": _inline_markdown(title),
        "{{CONTACT_CONTENT}}": "\n".join(contact),
        "{{SIDEBAR_PAGE_ONE}}": sidebar_page_one,
        "{{MAIN_PAGE_ONE}}": main_page_one,
        "{{SIDEBAR_PAGE_TWO}}": sidebar_page_two,
        "{{MAIN_PAGE_TWO}}": main_page_two,
    }
    rendered = template
    for placeholder, content in replacements.items():
        rendered = rendered.replace(placeholder, content)
    if any(placeholder in rendered for placeholder in replacements):
        raise BuildError("The LaTeX template has unresolved content placeholders.")
    return rendered


def _compile_pdf(compiler: str, tex_path: Path) -> None:
    compiler_path = shutil.which(compiler)
    if compiler_path is None:
        raise BuildError(
            f"LaTeX compiler '{compiler}' was not found. Install XeLaTeX "
            "(for example, MacTeX or TeX Live) or pass --compiler with an "
            "installed compatible compiler. The generated .tex file is retained."
        )

    with tempfile.TemporaryDirectory(prefix="cv-build-") as build_dir_name:
        build_dir = Path(build_dir_name)
        command = [
            compiler_path,
            "-interaction=nonstopmode",
            "-halt-on-error",
            "-file-line-error",
            f"-output-directory={build_dir}",
            f"-jobname={OUTPUT_PDF.stem}",
            str(tex_path),
        ]
        environment = os.environ.copy()
        tex_inputs = str(STYLE.parent) + os.pathsep
        environment["TEXINPUTS"] = tex_inputs + environment.get("TEXINPUTS", "")
        try:
            result = subprocess.run(
                command,
                cwd=build_dir,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
            )
        except OSError as error:
            raise BuildError(f"Could not run LaTeX compiler '{compiler}': {error}") from error

        generated_pdf = build_dir / OUTPUT_PDF.name
        if result.returncode != 0 or not generated_pdf.is_file():
            diagnostic = (result.stdout + "\n" + result.stderr).strip()
            missing_package = re.search(
                r"File [`'](?P<package>[^`']+\.sty)[`'] not found",
                diagnostic,
            )
            if missing_package:
                package_name = Path(missing_package.group("package")).stem
                raise BuildError(
                    f"LaTeX package '{package_name}' is missing. Install it "
                    f"manually with 'tlmgr install {package_name}' (use sudo "
                    "if required by your TeX installation). "
                    f"The generated .tex file is retained at {tex_path}."
                )
            excerpt = "\n".join(diagnostic.splitlines()[-25:])
            raise BuildError(
                f"LaTeX compilation failed (exit code {result.returncode}).\n"
                f"Compiler output:\n{excerpt}\n"
                f"Generated .tex retained at {tex_path}."
            )
        shutil.copy2(generated_pdf, OUTPUT_PDF)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--compiler",
        default=os.environ.get("CV_LATEX_COMPILER", "xelatex"),
        help="LaTeX compiler executable (default: xelatex; also CV_LATEX_COMPILER).",
    )
    parser.add_argument(
        "--no-compile",
        action="store_true",
        help="Generate the .tex file without invoking a LaTeX compiler.",
    )
    args = parser.parse_args(argv)

    try:
        if not SOURCE.is_file():
            raise BuildError(f"CV Markdown source not found: {SOURCE}")
        if not TEMPLATE.is_file():
            raise BuildError(f"LaTeX template not found: {TEMPLATE}")
        try:
            markdown = SOURCE.read_text(encoding="utf-8")
            template = TEMPLATE.read_text(encoding="utf-8")
        except OSError as error:
            raise BuildError(f"Could not read CV source/template: {error}") from error

        try:
            latex = convert_markdown(markdown, template)
        except BuildError:
            raise
        except (UnicodeError, ValueError) as error:
            raise BuildError(f"Could not parse CV Markdown: {error}") from error

        OUTPUT_TEX.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT_TEX.write_text(latex, encoding="utf-8")
        print(f"Generated LaTeX: {OUTPUT_TEX}")
        if args.no_compile:
            return 0
        _compile_pdf(args.compiler, OUTPUT_TEX)
        print(f"Generated PDF: {OUTPUT_PDF}")
        return 0
    except BuildError as error:
        print(f"CV build error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
