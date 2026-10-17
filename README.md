# job-application-mcp

A Python-based MCP showcase intended to help users tailor their CV and
LinkedIn profile to a public job description. It is designed to identify
evidence-backed strengths, gaps, and improvement opportunities without
inventing a user's experience or qualifications.

## Intended architecture

- `parsers/` contains reusable PDF and webpage extraction logic.
- `models/` contains structured representations of CV, LinkedIn, and job data.
- `tools/` contains business capabilities that can be tested independently.
- `server.py` exposes those capabilities over the MCP protocol with thin tool
  wrappers.
- `data/` is reserved for local input, processed, and output files and is
  excluded from Git.

MCP-specific code should remain thin; reusable business logic belongs in
Python modules. Profile comparison and recommendations are future work.

## Current status

The MCP server currently provides:

- `parse_cv`: extract a local CV PDF and return its text as Markdown.
- `save_cv_markdown`: extract a local CV PDF and save it to
  `data/input/cv.md`.
- `read_job_url`: retrieve a public job posting and save its extracted content
  and source metadata to `data/input/job_description.md`.

LinkedIn profile scraping, profile comparison, job matching, ATS analysis,
recommendations, and automatic text editing are not implemented.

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
In Copilot, connect the MCP client to the stdio server and call:

- `parse_cv` with the local PDF path to return its Markdown text.
- `save_cv_markdown` with the local PDF path to write `data/input/cv.md`
  without replacing the original PDF.
- `read_job_url` with the public job posting URL to write
  `data/input/job_description.md`. The file contains the source URL, page
  title, retrieval timestamp, any reliably identified company and location,
  and the extracted job content. Unknown fields are marked as unknown.

Maintain the LinkedIn input manually in `data/input/linkedin_profile.md` using
the included Headline, About, Berufserfahrung, Ausbildung, and Skills sections.

The webpage parser uses the page's semantic main/article or job-content area.
Pages that require JavaScript, block access, or expose no identifiable main
content may not be extractable; the parser reports these cases rather than
inventing missing details. It does not bypass access restrictions.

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
