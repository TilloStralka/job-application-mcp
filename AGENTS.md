# Project workspace guidance

## Local project documentation

- Keep user-provided project context in `.project-notes/context.md`.
- After each meaningful workspace task, append a dated entry to
  `.project-notes/changes.md` describing what changed, why, and any checks run.
  Include relevant file paths and note unfinished work or checks not run.
- Read these local notes when starting work if they exist. They are intentionally
  ignored by Git and should remain local. Avoid recording secrets or unnecessary
  personal data.
- Keep project context separate from the change history. Record only work actually
  performed and distinguish user-provided context from verified repository facts.

## Existing project guidance

- Follow the relevant instructions in `.github/copilot-instructions.md` and
  `.github/instructions/` for the work at hand.
- Use `.venv/bin/python -m pytest` for the test suite when relevant.

## Job application workflow

- When asked to import or tailor a job application and no job URL is provided,
  ask for the URL unless it is already available in the conversation.
- Use `read_job_url` with the supplied URL when the MCP server is connected.
  Check existing input files before overwriting them. Verify that
  `company_research.md` belongs to the current posting.

## LinkedIn reviews

- For LinkedIn improvement requests, use `prepare_linkedin_review` when
  connected and follow `.github/instructions/linkedin-review.instructions.md`.
- Save the client's evidence-based recommendations with
  `save_linkedin_recommendations`. Ask before replacing an existing review.
  Never change the LinkedIn account or original source files.
- CV and LinkedIn imports protect existing Markdown by default. Enable
  `overwrite` only with the user's authorization.
