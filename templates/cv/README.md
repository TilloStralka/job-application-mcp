# CV LaTeX build

This template converts `data/output/cv_output.md` to a reusable LaTeX
document and, when a compiler is installed, a selectable-text PDF.

The build script consumes only `data/output/cv_output.md`. For the source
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

- Python 3.12 or newer; the converter uses only the Python standard library.
- XeLaTeX. Install a TeX distribution such as MacTeX or TeX Live yourself;
  the build script does not download or install software.
- The Arial system font (included with macOS).

The template uses XeLaTeX for Unicode support, including accented characters,
en dashes and typographic punctuation. The compiler can be overridden with
`--compiler` or the `CV_LATEX_COMPILER` environment variable if you have a
compatible XeLaTeX executable under a different name.

The layout uses standard LaTeX `minipage` environments, so no `paracol`
package is required. The 34% sidebar has a pale teal background and a wider
gutter, with no vertical separator. Skill categories use borderless tables
with left-aligned skills, right-aligned numeric durations, and dividers only
between categories. `EXPERIENCE` and `(YEARS)` appear on separate,
right-aligned lines directly above the numeric column. Contact links remain
compact inline green-highlighted labels. The main column uses 10.5 pt body
text with more generous baseline and block spacing. Page numbers are small,
muted, and right-aligned within the text margins. The two-page content split
follows complete experience entries rather than breaking an employer block
across pages. Skill selection is performed interactively by Copilot using the
job description; the renderer preserves the Markdown category order and
distributes complete skill categories across the two sidebar pages. The
tables use standard LaTeX `tabular` and the
`array` package included with the BasicTeX distribution used for development.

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
- **Font not found:** ensure Arial is installed and visible to XeLaTeX, or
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
