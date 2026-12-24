# Backlog

This directory is outside the runtime package. Archived code is retained for
reference and is not registered as an MCP tool or included in the test suite.

## Legacy analysis

`legacy-analysis/` contains the former `check_analysis_inputs` tool and its
test. It checks the legacy `cv.md` workflow and does not analyze content.
The current workflow uses `cv_main.md` and supplementary sources. Revisit
input validation when defining the new workflow.

## Planned work

- Web module: improve employer disambiguation and independent source discovery
  when job postings lack organization metadata. Review Kununu manually unless
  an authorized integration becomes available.
- Documents module: evaluate LinkedIn recommendation quality with real,
  user-approved source material in an LLM client.
- CV module: evaluate layout diagnostics and final visual review on
  representative, user-approved CVs. Technical checks and separate
  one- and two-page builds are available.
- Add path and network restrictions and tests as the tools expand.
