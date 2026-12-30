---
name: tailor-cv-to-job
description: "Create or tailor the CV in the requested language to the current job description with evidence-based, dynamically prioritised skills and experience."
disable-model-invocation: true
argument-hint: "Optionally state a target role or tailoring preference."
---
Create or update `data/output/cv_output.md` for the current target role.

Follow [the CV authoring instructions](../instructions/cv-authoring.instructions.md).
Read the current job description and the complete available competency and
career sources before editing:

- `data/input/job_description.md`
- `data/input/cv_main.md`
- `data/input/other_input.md`
- all available supplementary `data/input/cv_*.md` files
- `data/input/linkedin_profile.md`
- `data/input/additional_information.md` (if present; its absence is optional
  and must not interrupt the workflow)
- relevant existing reports in `data/processed/analysis/`
- the current `data/output/cv_output.md`

Treat `cv_main.md` as the timeline authority. Use the job description to decide
what supported evidence and skills to prioritise. Treat source files as a
knowledge base, not as a checklist of content to copy into the CV. For each
candidate skill, decide whether it is explicitly requested, closely related,
relevant supporting evidence, or unrelated/marginal to this job. Prioritize
the first three groups and omit unrelated or merely marginal skills. Build the
skills list from the selected evidence for this specific job: category order,
skill selection, grouping, and amount of detail should change with the role.
Always keep a distinct scientific and laboratory expertise category, but
include only relevant, source-supported skills there and keep it compact and
lower priority for non-scientific roles.

Use the requested language, or the job posting's language if none is
specified. Preserve confirmed chronology. Under `## Core Skills`, group
supported skills under role-relevant `###` categories and write one skill per
Markdown bullet. The renderer combines them into compact paragraphs without
years or placeholder dashes. Use a single column without a sidebar.

Whenever `data/input/additional_information.md` exists, read it for every
generation and apply relevant additional skills, achievements, content
priorities, exclusions, and layout preferences. Avoid duplicating information;
the file does not justify unsupported claims. Preserve compact inline
dark-blue Contact links labeled LinkedIn, GitHub, and ORCID, using the
source LinkedIn/GitHub destinations and
`https://orcid.org/0000-0002-7984-7399`; display only the ORCID label.

Write the complete ready-to-review CV directly to `data/output/cv_output.md`.
Do not modify source files or analysis reports, and do not generate
recommendation reports. Update the LaTeX template/style or renderer only when
needed to preserve the required single-column CV layout. After editing, check
that the skills reflect this job description, all claims have source evidence,
and the CV still builds. Follow the layout verification procedure in the
CV authoring instructions. Use `fit_cv_layout` for bounded layout fitting and compact technical
reports during iteration and visually inspect the final PDF pages.
Use automatic skill layout selection to test separate title lines against the
available first-page space. Inspect the selected layout in the result.
