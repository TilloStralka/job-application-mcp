# CV LaTeX build

This template converts `data/output/cv_output.md` to a reusable LaTeX
document and, when a compiler is installed, a selectable-text PDF.

The build script consumes `data/output/cv_output.md` and an optional local photo. For the source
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

- Python 3.12 or newer with the project dependencies installed.
- XeLaTeX. Install a TeX distribution such as MacTeX or TeX Live yourself;
  the build script does not download or install software.
- Bundled DejaVu Sans fonts under `templates/cv/fonts/`.

The template uses XeLaTeX for Unicode support, including accented characters,
en dashes and typographic punctuation. The compiler can be overridden with
`--compiler` or the `CV_LATEX_COMPILER` environment variable if you have a
compatible XeLaTeX executable under a different name.

The output uses a simple single-column layout with standard page margins,
clear section headings, compact contact details and ordinary bulleted lists.
Skill categories appear without durations. The fit tool can place titles on
separate lines when first-page space permits. Complete
entries stay together across page breaks. The optional local photo appears
only in the header. Use `fit_cv_layout` for bounded spacing adjustments
and inspect the final PDF visually.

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
- **Font not found:** ensure the bundled fonts are present, or
  change the `\setmainfont` declaration in `cv_style.sty` to an installed
  system font.
- **Compilation error:** inspect the compiler output shown by the script.
  Correct the source Markdown or template; the generated `.tex` remains at
  `data/output/cv_output.tex` for diagnosis.
- **Markdown parse error:** the converter intentionally supports only the
  Markdown features listed above. Keep the CV to those constructs or extend
  and test the parser before adding new syntax.

No PDF build is considered successful unless XeLaTeX exits successfully and
produces the expected PDF.
