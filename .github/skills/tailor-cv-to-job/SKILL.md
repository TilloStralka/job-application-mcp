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
- `data/input/company_research.md` (if present, verify the related job URL)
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

Apply the instructions' precedence and conservative transfer rules for
experience durations. Before writing the final CV, inspect every selected
skill in every category and actively resolve its duration in this
order: exact skill duration; directly related skill/technology duration; then
the closest broader competency or technology-category duration. Related skills
do not need identical names, but the relationship must be supported by the
sources. When multiple durations apply, choose the most relevant conservative
value, never above the supporting source duration. Do not add durations or
infer them from unrelated job dates. Do not leave a dash simply because the
exact skill name is absent; use `—` only when no sufficiently close,
evidence-based relationship can be established.

Apply this review to all categories, including data engineering, cloud
platforms, programming, databases, data science, BI/tools, business domains,
and scientific/laboratory expertise. For this profile, use SAP's 2 years for
SAP BW where supported; Azure Databricks/cloud data analytics' 3 years for
documented related Azure/Fabric/lakehouse skills; Python's 8 years for
documented Python libraries such as pandas, NumPy, and SciPy; and the stated
8 years of scientific/laboratory experience for related documented
measurement-analysis and experimental techniques. Retain a shorter explicit
duration, such as 5 years for automated XRD/TEM, instead of the broader
8-year value. Keep machine-learning skills tied to their separate documented
3-year duration. Do not copy plus ratings or claim unsupported job
requirements.

Use the language requested for the application; if none is specified, use the
job posting's language. Preserve confirmed chronology and use the skill-entry
format `- Competency | 3` or `- Competency | —` under `## Core Skills` and
role-relevant `###` categories. Use a simple single-column layout and show
durations inline after each skill; never use a sidebar or separate duration
column. Check every assigned duration against the sources before saving the
CV.

Whenever `data/input/additional_information.md` exists, read it for every
generation and apply relevant additional skills, achievements, content
priorities, exclusions, and layout preferences. Avoid duplicating information;
the file does not justify unsupported claims. Preserve compact inline
green-highlighted Contact links labeled LinkedIn, GitHub, and ORCID, using the
source LinkedIn/GitHub destinations and
`https://orcid.org/0000-0002-7984-7399`; display only the ORCID label.

Write the complete ready-to-review CV directly to `data/output/cv_output.md`.
Do not modify source files or analysis reports, and do not generate
recommendation reports. Update the LaTeX template/style or renderer only when
needed to preserve the required single-column CV layout. After editing, check
that the skills reflect this job description, all claims have source evidence,
and the CV still builds. Follow the layout verification procedure in the
CV authoring instructions. Use `fit_cv_layout` for a bounded, layout-first fit on the frozen Markdown.
The tool returns geometry and status only; it adjusts spacing while preserving
the selected content. Use at most three technical builds per call and do not
repeat the fit automatically if the budget is exhausted. If the technical
checks fail, review layout metrics first, then propose minimally shortening
low-priority supported details only when necessary. Use the optional named
local photo, preserve original files, and check photo warnings. Visually
inspect every final PDF page once after the technical pass (including photo
framing, balance, readability, links and intact entries). If the final visual
check fails, describe the issue before another bounded fit.
