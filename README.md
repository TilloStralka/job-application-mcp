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

The planned tools include `parse_cv`, `read_webpage`,
`extract_linkedin_profile`, `analyze_job`, `compare_profile`, and
`generate_recommendations`. MCP-specific code should remain thin; reusable
business logic belongs in Python modules.

## Current status

The first milestone implements just one vertical slice:

> CV PDF → PyMuPDF text extraction → Markdown/structured result → MCP tool

The `parse_cv` tool reads the PDF path supplied by the caller and returns
extracted text as Markdown. It does not save the extracted result. LinkedIn
scraping, webpage/job-description analysis, profile comparison, and
recommendation generation are not implemented yet.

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
The `parse_cv` tool accepts a local PDF path and returns Markdown text. MCP
client setup details depend on the client and are intentionally not committed
as machine-specific configuration.

## Privacy model

Files placed in `data/input/`, `data/processed/`, and `data/output/` are
ignored by Git. PDF and DOCX files, environment files, virtual environments,
and Python caches are also ignored. The current parser processes a PDF locally,
returns extracted text through the MCP tool, and does not upload or persist it.
Never add real CVs, LinkedIn data, credentials, or API keys to tests or
fixtures.

All future recommendations must be based on user-provided evidence. The
system must never fabricate experience, skills, qualifications, employers,
technologies, or achievements.
