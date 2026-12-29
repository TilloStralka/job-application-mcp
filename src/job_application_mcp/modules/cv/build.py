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


ROOT = Path(__file__).resolve().parents[4]
SOURCE = ROOT / "data/output/cv_output.md"
TEMPLATE = ROOT / "templates/cv/main.tex"
STYLE = ROOT / "templates/cv/cv_style.sty"
OUTPUT_TEX = ROOT / "data/output/cv_output.tex"
OUTPUT_PDF = ROOT / "data/output/cv_output.pdf"

_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
_LIST_ITEM = re.compile(r"^\s*[-+*]\s+(.+?)\s*$")
_SECTION_LABELS = {
    "Contact": "Kontakt",
    "Professional Profile": "Profil",
    "Core Skills": "Kernkompetenzen",
    "Professional Experience": "Berufserfahrung",
    "Education": "Ausbildung",
    "Certifications": "Zertifikate",
    "Languages": "Sprachen",
    "Additional Information": "Weitere Angaben",
}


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
                if re.fullmatch(r"\*[^*]+\*", text) and not contact:
                    contact.append(r"\CVSubtitle{" + _inline_markdown(text[1:-1]) + "}")
                else:
                    contact.append(r"\CVContact{" + _inline_markdown(text) + "}")
            elif current.title in {"Contact", "Kontakt"}:
                current.content.append(
                    r"\CVContact{" + _inline_markdown(text) + "}"
                )
            elif re.fullmatch(r"\*\*.+\*\*", text):
                date = _inline_markdown(text[2:-2].strip())
                if current.content and current.content[-1].startswith(r"\CVEntry{"):
                    entry = current.content.pop().removeprefix(r"\CVEntry{").removesuffix("}")
                    current.content.append(r"\CVEntryDate{" + entry + "}{" + date + "}")
                else:
                    current.content.append(r"\CVDate{" + date + "}")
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
            if current.title in {"Core Skills", "Kernkompetenzen"}:
                rows: list[str] = []
                for item in list_items:
                    skill, separator, experience = item.partition("|")
                    experience = experience.strip()
                    if separator and not re.fullmatch(r"\d+|—", experience):
                        raise BuildError(
                            "Core Skills experience must be a number of years "
                            "or an em dash when unspecified."
                        )
                    rows.append(_inline_markdown(skill.strip()))
                current.content.append(
                    r"\CVSkillItems{" + ", ".join(rows) + "}"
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
                if current.title in {"Core Skills", "Kernkompetenzen"}:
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


def _render_document(contact: list[str], sections: list[Section], page_layout: int = 2) -> str:
    rendered: list[str] = list(contact)
    for section in sections:
        if section.title in {"Contact", "Kontakt"}:
            lines = [
                line.removeprefix(r"\CVContact{").removesuffix("}")
                for line in section.content
            ]
            # Keep contact details compact while retaining clickable links.
            plain = [line for line in lines if r"\href{" not in line]
            linked = [line for line in lines if r"\href{" in line]
            for group in (plain, linked):
                if group:
                    rendered.append(r"\CVContact{" + r" \enspace\textbullet\enspace ".join(group) + "}")
            rendered.append(r"\CVContactRule")
            continue
        else:
            label = _SECTION_LABELS.get(section.title, section.title)
            rendered.append(
                r"\CVSection{" + _inline_markdown(label) + "}"
            )
        if section.title in {"Professional Experience", "Berufserfahrung", "Education", "Ausbildung"}:
            block: list[str] = []
            block_count = 0
            for line in section.content:
                if line.startswith((r"\CVEntry{", r"\CVEntryDate{")):
                    if block:
                        rendered.extend([r"\begin{CVBlock}", *block, r"\end{CVBlock}"])
                        block = []
                    if page_layout == 2 and block_count == 1 and section.title in {"Professional Experience", "Berufserfahrung"}:
                        rendered.append(r"\CVExperienceContinuation")
                    block_count += 1
                block.append(line)
            if block:
                rendered.extend([r"\begin{CVBlock}", *block, r"\end{CVBlock}"])
        else:
            rendered.extend(section.content)
    return "\n".join(rendered)


def convert_markdown(markdown: str, template: str, *, page_layout: int = 2) -> str:
    """Render the supported Markdown content into the reusable LaTeX template."""
    title, contact, sections = _parse_markdown(markdown)
    replacements = {
        "{{CV_TITLE}}": _inline_markdown(title),
        "{{CV_CONTENT}}": _render_document(contact, sections, page_layout),
    }
    rendered = template
    for placeholder, content in replacements.items():
        rendered = rendered.replace(placeholder, content)
    if any(placeholder in rendered for placeholder in replacements):
        raise BuildError("The LaTeX template has unresolved content placeholders.")
    return rendered


def _compile_pdf(compiler: str, tex_path: Path, pdf_path: Path | None = None) -> str:
    pdf_path = pdf_path or OUTPUT_PDF
    compiler_path = shutil.which(compiler)
    if compiler_path is None:
        raise BuildError(
            f"LaTeX compiler '{compiler}' was not found. Install XeLaTeX "
            "(for example, MacTeX or TeX Live) or pass --compiler with an "
            "installed compatible compiler. The generated .tex file is retained."
        )

    with tempfile.TemporaryDirectory(prefix="cv-build-") as build_dir_name:
        build_dir = Path(build_dir_name)
        font_dir = STYLE.parent / "fonts"
        if font_dir.is_dir():
            for font in font_dir.glob("*.ttf"):
                shutil.copy2(font, build_dir / font.name)
        command = [
            compiler_path,
            "-interaction=nonstopmode",
            "-halt-on-error",
            "-file-line-error",
            "-no-shell-escape",
            f"-output-directory={build_dir}",
            f"-jobname={pdf_path.stem}",
            str(tex_path),
        ]
        environment = os.environ.copy()
        tex_inputs = os.pathsep.join((str(STYLE.parent), str(STYLE.parent / "fonts"), ""))
        environment["TEXINPUTS"] = tex_inputs + environment.get("TEXINPUTS", "")
        try:
            result = subprocess.run(
                command,
                cwd=build_dir,
                env=environment,
                capture_output=True,
                text=True,
                check=False,
                timeout=120,
            )
        except subprocess.TimeoutExpired as error:
            raise BuildError("LaTeX compilation exceeded 120 seconds.") from error
        except OSError as error:
            raise BuildError(f"Could not run LaTeX compiler '{compiler}': {error}") from error

        generated_pdf = build_dir / pdf_path.name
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
        shutil.copy2(generated_pdf, pdf_path)
        log_path = build_dir / f"{pdf_path.stem}.log"
        return (
            log_path.read_text(encoding="utf-8", errors="replace")
            if log_path.is_file()
            else result.stdout + "\n" + result.stderr
        )


def render_cv(
    *, compile_pdf: bool = True, compiler: str = "xelatex",
    diagnostics: list[str] | None = None, variant_pages: int | None = None,
    layout_pages: int = 2,
) -> tuple[Path, Path | None]:
    """Render the prepared Markdown CV using the project templates."""
    try:
        if variant_pages not in (None, 1, 2):
            raise BuildError("variant_pages must be 1, 2 or None.")
        if layout_pages not in (1, 2):
            raise BuildError("layout_pages must be 1 or 2.")
        source, tex_path, pdf_path = SOURCE, OUTPUT_TEX, OUTPUT_PDF
        if variant_pages is not None:
            stem = f"cv_output_{variant_pages}page"
            source = SOURCE.with_name(stem + ".md")
            tex_path = OUTPUT_TEX.with_name(stem + ".tex")
            pdf_path = OUTPUT_PDF.with_name(stem + ".pdf")
        if not source.is_file():
            raise BuildError(f"CV Markdown source not found: {source}")
        if not TEMPLATE.is_file():
            raise BuildError(f"LaTeX template not found: {TEMPLATE}")
        try:
            markdown = source.read_text(encoding="utf-8")
            template = TEMPLATE.read_text(encoding="utf-8")
        except OSError as error:
            raise BuildError(f"Could not read CV source/template: {error}") from error

        try:
            latex = convert_markdown(markdown, template, page_layout=variant_pages or layout_pages)
        except BuildError:
            raise
        except (UnicodeError, ValueError) as error:
            raise BuildError(f"Could not parse CV Markdown: {error}") from error

        tex_path.parent.mkdir(parents=True, exist_ok=True)
        tex_path.write_text(latex, encoding="utf-8")
        if not compile_pdf:
            return tex_path, None
        log = _compile_pdf(compiler, tex_path, pdf_path)
        if diagnostics is not None:
            diagnostics.append(log)
        return tex_path, pdf_path
    except OSError as error:
        raise BuildError(f"Could not write CV output: {error}") from error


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
        tex_path, pdf_path = render_cv(
            compile_pdf=not args.no_compile, compiler=args.compiler
        )
        print(f"Generated LaTeX: {tex_path}")
        if pdf_path is not None:
            print(f"Generated PDF: {pdf_path}")
        return 0
    except BuildError as error:
        print(f"CV build error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
