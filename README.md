# job-application-mcp

A Python-based MCP showcase intended to help users tailor their CV and
LinkedIn profile to a public job description. It is designed to identify
evidence-backed strengths, gaps, and improvement opportunities without
inventing a user's experience or qualifications.

## Architecture

![Job application MCP target workflow: local evidence, external LLM, bounded PDF fitting and final visual review](docs/architecture.png)

See [CV layout and verification workflow](docs/cv-layout-workflow.md) for the Step 5 implementation and review boundaries.

The server exposes three modules under `src/job_application_mcp/modules/`.

- `web/` imports public job URLs using HTTPX and Beautiful Soup.
- `documents/` extracts local CV and LinkedIn PDFs into Markdown.
- `cv/` renders the prepared CV Markdown through LaTeX to PDF.
- `server.py` registers the modules' tools with MCP.
- `backlog/` at the repository root holds deferred work and archived code.
- `data/` is reserved for local input, processed, and output files and is
  excluded from Git.

MCP-specific code should remain thin; reusable business logic belongs in
Python modules. GitHub Copilot performs the semantic comparison of the
provided Markdown documents interactively. The MCP server does not perform
LLM-based analysis or generate analysis reports.

## Current status

The MCP server currently provides:

- `build_cv_pdf`: render `data/output/cv_output.md` to LaTeX and PDF using
  XeLaTeX. The CLI remains available via `scripts/build_cv.py`.
- `check_cv_layout`: render the CV and return compact technical diagnostics.
  Set `target_pages` to 1 or 2 (default 2). Set `variant=true` to render
  the separately prepared `cv_output_1page.md` or `cv_output_2page.md`
  in `data/output/` without replacing the master CV.
- `fit_cv_layout`: try up to three deterministic spacing profiles on the frozen
  CV Markdown, report geometry and publish the best technically passing PDF.
  The optional local photo is derived without changing the source. A final
  visual review remains mandatory.
- `parse_cv`: extract the named main CV PDF and return its text as Markdown.
  When no path is provided, it selects `cv_main.pdf`, case-insensitively.
- `save_cv_markdown`: when called without a path, convert `cv_main.pdf` to
  `data/input/cv_main.md` and every other PDF whose filename contains `cv`
  to `data/input/cv_1.md`, `cv_2.md`, and so on. Other CVs are ordered by
  filename, case-insensitively. Passing an explicit path preserves the
  previous single-file behavior and writes `data/input/cv.md`.
- `save_linkedin_markdown`: extract a local LinkedIn profile PDF and save it
  to `data/input/linkedin_profile.md`. When called without a path, it finds
  the only PDF in `data/input/` whose filename contains `linkedin`,
  case-insensitively.
- `read_job_url`: retrieve a public job posting and save its extracted content
  and source metadata to `data/input/job_description.md`.

LinkedIn scraping and automatic account editing are not implemented.
Semantic profile/job analysis and recommendations are prepared interactively
by the LLM client using the review tools. The LinkedIn PDF converter
uses word coordinates to separate columns and organize
recognizable profile headings. It preserves original wording, but does not
reliably distinguish employer, title, and location fields. Recognized
experience date lines are labeled; other station details remain grouped in
their original wording and order for manual verification.

The CV PDF converter also reads word coordinates and reconstructs text by
column before organizing recognized German or English section headings in
their observed order. Dates in experience and education sections identify
neutral station groups; the converter does not guess employer, role, or
location labels. Repeated marginal lines and page numbers are omitted.
Unrecognized headings and any uncertain groupings should be reviewed
manually; the converter does not perform OCR on scanned PDFs.

## CV sources and preparation

The Markdown files in `data/input/` serve different purposes when preparing
the final CV:

- `cv_main.md` is the authoritative source for employment and education
  chronology, dates, roles, and the overall career timeline.
- `other_input.md` is a supplementary, user-provided profile inventory. It
  contains technical and professional competencies, technologies, self-reported
  experience durations, specialisations, industry experience, certifications,
  and language information. Its plus-sign ratings are subjective and should
  not be copied into the CV. Explicit experience durations take priority.
  Before saving the final CV, Copilot must check every selected skill for a
  supportable duration, using this order: exact skill duration, directly
  related skill/technology duration, then the closest reasonable broader
  competency/category duration. A related skill need not have the same name,
  but the source documents must support the relationship. Choose the most
  relevant conservative value when several durations could apply, never exceed
  its supporting source duration, and never add durations together. Do not
  leave a dash just because the exact technology name is absent. For example,
  SAP's 2 years may cover documented SAP BW experience; the stated 3 years in
  Azure Databricks/cloud data analytics may cover documented related Azure,
  Fabric, and lakehouse skills; Python's 8 years may cover documented Python
  libraries such as pandas, NumPy, and SciPy; and the 8 years of scientific
  and laboratory experience may cover closely related documented measurement
  analysis and experimental techniques. Retain a shorter explicit value such
  as the 5 years for automated XRD/TEM measurements. Use a dash only after
  checking exact, related, and broader evidence and finding no sufficiently
  close basis. Machine-learning skills retain their separate 3-year duration.
  The detailed transfer rules are in the linked CV-authoring instructions.
- `additional_information.md` is an optional user-maintained source for
  supplementary skills and technologies, projects and achievements, CV
  content priorities, layout preferences, and other future-generation
  instructions. Whenever it exists, Copilot reads it for each CV generation
  and applies relevant priorities or exclusions without duplicating existing
  information. Its absence does not interrupt the workflow, and its contents
  do not justify unsupported qualifications, achievements, or experience.
- `cv_1.md`, `cv_2.md`, and any further numbered CV Markdown files are
  supplementary evidence for relevant projects, methods, tools, and detailed
  responsibilities. They do not override the chronology in `cv_main.md`.
- `linkedin_profile.md` is supplementary for professional details and
  descriptions; conflicting dates or claims must not override the main CV.
- `job_description.md` defines the target role and guides which supported
  qualifications and experience are emphasized. It is not evidence that the
  candidate has a requested skill.

GitHub Copilot is used interactively to review these sources and prepare or
update `data/output/cv_output.md`. Use the workspace skill
[`tailor-cv-to-job`](./.github/skills/tailor-cv-to-job/SKILL.md); detailed rules
are in
[`cv-authoring.instructions.md`](./.github/instructions/cv-authoring.instructions.md).
The skill requires job-specific skill selection, ordering, grouping, and
detail, reads the optional `additional_information.md` when present, and
preserves a distinct scientific and laboratory expertise category. Source
files are a knowledge base, not a checklist: the tailored single-column skills list includes only
skills explicitly requested, closely related, or useful supporting evidence
for the target role, and omits unrelated or marginal items.
The MCP does not perform this semantic prioritisation: it is an interactive
Copilot workflow, not a Python analysis feature. The LaTeX build script reads the prepared
`data/output/cv_output.md` and an optional photo; it does not merge any CV
evidence sources.
Therefore source evidence must be verified and incorporated into that Markdown
CV before running the build. The generated `.tex` and `.pdf` are renderings of
that file, not independent sources of CV facts.

## Requirements

- Python 3.12+
- Python's standard `venv` module

## Setup

Create the standard virtual environment and install the project plus
development dependencies with pip:

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -e ".[dev]"
```

The environment is local to this repository and is excluded from Git.

## Tests

Run the tests with:

```sh
.venv/bin/python -m pytest
```

PDF parser tests use mocked synthetic page content and contain no personal CV
data.

## Running as an MCP server

Start the stdio MCP server with:

```sh
.venv/bin/job-application-mcp
```

Configure an MCP client to launch that command from this project directory.
The job URL is supplied at runtime as the `url` argument of `read_job_url`.
It does not need to be added to the Python source or configuration.

### Connect a local Codex client

After installing the project in `.venv`, add the following to
`~/.codex/config.toml`, replacing both paths with the absolute path to your
checkout. A trusted project can also use `.codex/config.toml`.

```toml
[mcp_servers.job-application]
command = "/absolute/path/to/job-application-mcp/.venv/bin/job-application-mcp"
cwd = "/absolute/path/to/job-application-mcp"
```

The working directory determines where the server reads and writes `data/`.
Restart or reload Codex and check the connection with `codex mcp list`.
Open the checkout in Codex and ask, for example,
“Import this job posting with the job-application MCP: <job URL>.”
The client can ask for the URL when the request omits it. The server itself
does not display a form or start a conversation. Importing writes to
`data/input/job_description.md` and may overwrite existing files there.

See the [Codex configuration reference](https://developers.openai.com/codex/config-reference/).

### Available tools

In Copilot, connect the MCP client to the stdio server and call:

- For the CV workflow, ask Copilot to read `cv_main.md`,
  `other_input.md`, relevant numbered CV files, `linkedin_profile.md`, and
  `job_description.md`, then prepare or update `data/output/cv_output.md`
  using the source hierarchy in "CV sources and preparation". For semantic
  job-analysis reports, Copilot can also create `job_requirements.md`,
  `evidence_map.md`, `gap_analysis.md`, and `job_fit_analysis.md` under
  `data/processed/analysis/`; the MCP tool does not create these reports.
- `parse_cv` with an optional local PDF path to return its Markdown text. If
  omitted, it reads `data/input/cv_main.pdf`.
- `save_cv_markdown` with no path to convert `cv_main.pdf` and all other CV
  PDFs in `data/input/` to `cv_main.md`, `cv_1.md`, `cv_2.md`, and so on. An
  explicit PDF path retains the single-file `data/input/cv.md` behavior.
  Existing Markdown files are protected unless `overwrite=true` is supplied.
- `save_linkedin_markdown` with an optional local PDF path to write
  `data/input/linkedin_profile.md`. If omitted, it searches `data/input/` for
  a single PDF with `linkedin` in its filename. Set `overwrite=true` to
  replace an existing `linkedin_profile.md` after reviewing it.
- `prepare_linkedin_review` returns the imported profile, main CV, available
  supplementary sources and review instructions to the LLM client. A job
  description is optional for general reviews. Ask the client to draft
  evidence-based suggestions for the headline, About, experience and skills.
- `save_linkedin_recommendations` saves the client's Markdown to
  `data/output/linkedin_recommendations.md`. Existing reviews are protected
  unless `overwrite` is explicitly enabled.
- `read_job_url` with the public job posting URL to write
  `data/input/job_description.md`. The file contains the source URL, page
  title, retrieval timestamp, any reliably identified company and location,
  and the extracted job content. Unknown fields are marked as unknown.
  When an employer can be identified, the tool searches Wikidata for a
  matching organization and its listed website. It follows the linked German
  or English Wikipedia article when available and attempts to write
  `data/input/company_research.md`. An optional `company_url` overrides the
  discovered or declared website.
- `research_company` with a public `company_url` and optional
  `company_name` and `job_url` to collect company source excerpts separately.
  Use this when the posting has no company website metadata. The tool reads
  the supplied page and up to three linked pages about the business, customers,
  and careers. The job import includes a Kununu search link for manual review.
  Kununu ratings are not retrieved automatically. Check source URLs and the
  related job URL before using the file.
  A failed or skipped import can leave an earlier research file in place.

Place the CV and LinkedIn profile as PDF files in `data/input/`. Name the main
CV PDF `cv_main.pdf` (matching ignores case). Other CV PDFs must contain `cv`
in their filename and are converted to numbered Markdown files. The LinkedIn
PDF's filename must contain `linkedin`; matching ignores case and requires
exactly one matching PDF. The LinkedIn conversion protects
`data/input/linkedin_profile.md` by default. To regenerate it, explicitly
enable `overwrite` after checking the existing Markdown.
The converter handles common English and German headings, groups experience
content using page layout and date cues, and reports missing or uncertain
sections. PDFs with different layouts may still need manual review.
Image-only PDFs require OCR before import. Empty extractions are rejected
before existing Markdown is replaced. LinkedIn recommendations are prepared
by the external LLM client using the imported sources. No LinkedIn account
changes are made.

### Export your LinkedIn profile as a PDF

1. Open LinkedIn in a desktop browser and select **Me → View Profile**
   (German: **Für Sie → Profil anzeigen**).
2. In the profile introduction, select **Resources** or **More**
   (German: **Ressourcen** or **Mehr**).
3. Select **Save to PDF** (**Als PDF speichern**).
4. Save the file as `data/input/linkedin_profile.pdf` and run
   `save_linkedin_markdown` through the MCP client.

LinkedIn notes that this option may not be available to everyone and that
English profile language is needed for reliable rendering. Check the exported
PDF for missing or incorrectly rendered text. The mobile app does not offer
this export. See [LinkedIn Help](https://www.linkedin.com/help/linkedin/answer/a541960/).

### Job URL import

The webpage parser uses the page's semantic main/article or job-content area.
Pages that require JavaScript, block access, or expose no identifiable main
content may not be extractable; the parser reports these cases rather than
inventing missing details. It does not bypass access restrictions.

## Planned workflow

The intended architecture is one MCP server with three modules for web and
job import, local document import, and CV/PDF generation. An external LLM
client coordinates them. The web module collects public company excerpts,
Wikidata references and linked Wikipedia summaries. Ambiguous organization
matches are left unresolved. Employer names, matching entity IDs and article
titles are sent to Wikimedia.
Set `WIKIMEDIA_USER_AGENT` to a descriptive agent string with your contact
URL or email if you operate your own installation.
The client can summarize business areas, documented customers and cultural
signals from these sources, citing each source and marking uncertainty.
The tool does not infer a company's culture or verify ownership of a website.
Kununu restricts automated access, so the generated search link is intended
for manual review. [Kununu terms](https://www.kununu.com/de/info/agb)
LinkedIn recommendations can be drafted from the imported PDF and supporting
sources with the review tools.

The planned CV workflow prefers two pages when relevant content supports
them and allows one page or both variants. The layout is single-column with
clickable contact links. The client may shorten supported content and reorder
skill groups to fit the role. During rendering iterations, technical checks
such as page count and overflow warnings keep token use low. A final visual
review checks the rendered pages. The client works autonomously and reports
its content and layout decisions at the end.

Call `fit_cv_layout(target_pages=2, variant=false, max_attempts=3)` after
preparing the Markdown. For separate page variants, use `variant=true`.
Each candidate is built from unchanged Markdown; the report contains numeric
page metrics, margins, overflow, images, occupied height and block geometry,
but no CV text or page images. The renderer protects semantic entries from
page splitting and tries bounded spacing profiles before any content triage.
The best technically passing candidate is published; failures preserve
existing output. Whitespace warnings are advisory. The client must visually
inspect every final PDF page and report any unresolved issues. Do not
automatically repeat the loop after its budget is exhausted.
`check_cv_layout` remains a single-render diagnostic tool.

Optionally place exactly one `cv_photo.jpg`, `cv_photo.jpeg` or
`cv_photo.png` in `data/input/`. The local face-aware crop is derived without
editing the original. Ambiguous, unsafe or multi-face inputs are omitted and
flagged; a no-face centre crop requires visual review. The body stays
single-column, with the optional photo in the header only.

## Privacy model

Files placed in `data/input/`, `data/processed/`, and `data/output/` are
ignored by Git, except for placeholder `.gitkeep` files. PDF and DOCX files,
environment files, virtual environments, and Python caches are also ignored.
CV parsing runs locally. Job postings are fetched from the supplied public URL;
personal profile data is not sent with that request.
Never add real CVs, LinkedIn data, credentials, or API keys to tests or
fixtures.

All future recommendations must be based on user-provided evidence. The
system must never fabricate experience, skills, qualifications, employers,
technologies, or achievements.
