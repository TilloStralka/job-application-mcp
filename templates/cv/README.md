# CV LaTeX build

This template converts `data/output/cv_output.md` to a reusable LaTeX
document and, when a compiler is installed, a selectable-text PDF.

The build script consumes the prepared `data/output/cv_output.md` and an
optional named local photograph; it does not merge evidence sources. For the source
hierarchy used to prepare that file, see the repository's main README:
`cv_main.md` controls chronology, `other_input.md` supplements skills and
self-reported experience durations, other CVs and LinkedIn provide supporting
details, `data/input/additional_information.md` optionally provides further
skills, achievements, content priorities, exclusions, and layout preferences,
and the job description guides targeting. Copilot reads the optional file
whenever it exists; its absence does not interrupt the workflow. Copilot performs this
source review interactively; the build script does not read or merge those
source files.

## Prerequisites

- Python 3.12 or newer with the installed project dependencies (including
  Pillow and the offline OpenCV face locator).
- XeLaTeX. Install a TeX distribution such as MacTeX or TeX Live yourself;
  the build script does not download or install software.
- Arial if available, or Liberation Sans as a compatible fallback.

The template uses XeLaTeX for Unicode support, including accented characters,
en dashes and typographic punctuation. The compiler can be overridden with
`--compiler` or the `CV_LATEX_COMPILER` environment variable if you have a
compatible XeLaTeX executable under a different name.

The output uses a simple single-column layout with standard page margins,
clear section headings, compact contact details and ordinary bulleted lists.
Skill durations appear inline after each skill; no sidebar or separate
duration column is used. The renderer keeps profile, skill categories, jobs and education entries
intact and reports any group that exceeds a page. An optional image occupies
only the top-right header. Skill
selection and ordering are prepared interactively by Copilot from the job
description; the renderer preserves the Markdown order.

## Build

From any working directory:

```sh
python /path/to/job-application-mcp/scripts/build_cv.py
```

Or, from the repository root:

```sh
python scripts/build_cv.py
```

Generated files:

- `data/output/cv_output.tex`
- `data/output/cv_output.pdf`
- `data/output/cv_photo_render.jpg` when a local photo is derived

The LaTeX intermediate files are kept in a temporary build directory and
removed after compilation. To generate only the `.tex` file, even when
XeLaTeX is unavailable, run:

```sh
python scripts/build_cv.py --no-compile
```

The converter supports the Markdown constructs currently used by the CV:
headings through level three, paragraphs, unordered lists, bold, italic, and
HTTP(S) links. Unsupported or misplaced headings produce an error rather than
being interpreted as LaTeX. Source text is escaped before it is inserted into
the template.

## Troubleshooting

- **Compiler not found:** install MacTeX or TeX Live with XeLaTeX, or set
  `CV_LATEX_COMPILER`/pass `--compiler`. The `.tex` file is retained if
  compilation cannot start.
- **Missing LaTeX package:** install the exact package named by the build
  error with `tlmgr install <package>`. The script does not install packages
  automatically.
- **Font not found:** ensure Arial or Liberation Sans is installed and visible to XeLaTeX, or
  change the font declaration in `cv_style.sty` to an installed system font.
- **Compilation error:** inspect the compiler output shown by the script.
  Correct the source Markdown or template; the generated `.tex` remains at
  `data/output/cv_output.tex` for diagnosis.
- **Markdown parse error:** the converter intentionally supports only the
  Markdown features listed above. Keep the CV to those constructs or extend
  and test the parser before adding new syntax.

No PDF build is considered successful unless XeLaTeX exits successfully and
produces the expected PDF.

Use the MCP tool `fit_cv_layout` for a bounded, layout-only search before
final visual inspection. See [the full workflow](../../docs/cv-layout-workflow.md).
