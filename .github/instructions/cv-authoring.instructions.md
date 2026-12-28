---
description: "Use when creating or tailoring data/output/cv_output.md, especially when prioritising skills for a job, grouping scientific expertise, or assigning experience durations."
applyTo: "data/output/cv_output.md"
---

# CV authoring rules

## Evidence and source priority

- Read `data/input/job_description.md`, `data/input/other_input.md`,
  `data/input/cv_main.md`, every available supplementary `data/input/cv_*.md`,
  `data/input/linkedin_profile.md`, and any relevant existing analysis reports
  before changing the CV. Also read `data/input/additional_information.md`
  whenever it exists; this supplementary file is optional, and its absence
  must not interrupt CV generation.
- For each target job, consider relevant skills, achievements, explicit
  content priorities, exclusions, and layout preferences from
  `additional_information.md`. Follow supported priorities without
  duplicating existing information. The file is not evidence for unsupported
  qualifications, achievements, or experience.
- Use `cv_main.md` as the authority for employment and education chronology.
  Other sources can add supported details but must not silently override its
  dates.
- Treat the job description as targeting guidance, never as evidence that the
  candidate has a requested skill.
- Never invent a skill, technology, role, responsibility, achievement,
  qualification, or experience duration. Do not copy plus-sign ratings.
- Keep the full competency inventory in its source file. The tailored CV
  skills list is a job-specific selection, not a replacement for that
  inventory.

## Job-specific skill prioritisation

1. Extract the job's technologies, data lifecycle activities, domain needs,
   consulting responsibilities, and other explicit requirements.
2. Compare those needs with the complete supported competency inventory and
   the detailed experience in the source CVs.
3. Treat the source files as a knowledge base, not as a list of skills to copy
   wholesale into the CV. For every candidate skill, classify its value for
   this application as explicitly requested, closely related, relevant
   supporting evidence, or unrelated/marginal. Include and prioritize the
   first three groups; omit unrelated or merely marginal skills.
4. Order the selected skill categories and skills by direct relevance, then
   by supported transferable relevance. Use concise names and merge only
   genuinely related items. Do not retain a skill simply because it appears
   in the source inventory.
5. Change category order, selection, and length for each target role. Do not
   reuse a fixed skills list unchanged for every application.
6. Always retain a distinct scientific and laboratory expertise category
   containing only relevant, source-supported scientific and experimental
   skills. Its detail may be compact and lower priority for a non-scientific
   role, but do not drop the category merely to save space.
7. Preserve the complete inventory in its source files, not in every tailored
   CV. Never add unsupported requirements such as Kafka or Palantir Foundry as
   candidate skills.

## Experience-duration attribution

- Before writing the final CV, review every skill in every category and
  actively resolve each missing duration from the source evidence. Do not use
  an em dash merely because the source does not repeat the skill's exact name.
- Apply this evidence hierarchy for each skill:
  1. Use a duration explicitly stated for that exact skill.
  2. Otherwise, use an explicitly stated duration for a directly related skill
     or technology.
  3. Otherwise, use the closest broader competency or technology category
     that reasonably covers the skill.
  4. If multiple related durations could apply, choose the most relevant and
     conservative supported value.
- A related skill need not have the same name. The semantic relationship must
  be supported by the source documents, and the assigned duration must never
  exceed the duration of its supporting evidence. Never add separate durations
  together, infer durations from unrelated job dates, or assign a duration
  based only on superficial similarity.
- Apply the relationship rule consistently across data engineering, cloud
  platforms, programming, databases, data science, BI/tools, business domains,
  and scientific/laboratory skills. In particular:
  - SAP's stated 2 years also covers SAP BW where the documented SAP experience
    supports it.
  - The stated 3 years for Azure Databricks and cloud data analytics can cover
    Microsoft Fabric, Azure DevOps, and related lakehouse technologies where
    the CV sources document that work.
  - Python's stated 8 years can cover pandas, NumPy, and SciPy when documented
    as Python libraries; it does not replace the separate 3-year machine
    learning duration for the named ML frameworks and methods.
  - The stated 8 years of scientific/industrial data analysis and laboratory
    experience can cover closely related measurement-data analysis and
    experimental techniques when those techniques are also documented in the
    CV sources. Use a shorter explicit duration instead where available, such
    as the 5 years stated for automated XRD/TEM measurements.
- Use an em dash (`—`) only after checking the exact skill, directly related
  skills, and the closest reasonable broader competency and finding no
  sufficiently close, evidence-based duration. Record only the resulting
  duration in the CV; do not copy plus ratings or add a disclaimer.
- In the Markdown `Core Skills` section, write each entry as
  `- Skill or technology | N` using digits only for years, or
  `- Skill or technology | —` when no supported duration is available. The
  single-column renderer displays the duration inline after each skill.

## Output

- Write the CV in the language requested for the application; if no language
  is specified, use the job posting's language. Tailor profile and experience
  emphasis to the target role without changing facts.
- Use `## Contact` for separate contact lines, followed by `## Core Skills`
  with role-specific `###` skill categories.
- Keep the skills free of Markdown tables and nested bullets: one
  `Skill | duration` item per line. The PDF renderer presents them as a simple
  single-column bulleted list with the duration inline.
- Leave professional-experience bullets intact where useful. Do not add a
  duration disclaimer; the numeric values belong directly in the skills list.
- Update only `data/output/cv_output.md` for CV content. Do not edit input
  sources or generated LaTeX/PDF files manually; run
  `python scripts/build_cv.py` to regenerate those artifacts.
- Use a simple single-column layout throughout; do not place contact,
  competencies, or other content in a sidebar or separate column.
- Keep the Contact section compact, with inline green-highlighted links
  labeled LinkedIn, GitHub, and ORCID. Use the source LinkedIn and GitHub URLs
  and `https://orcid.org/0000-0002-7984-7399` for ORCID; show only the ORCID
  label, not its identifier.

## Layout verification

- Prefer two pages when relevant evidence supports them. Use one page when
  evidence is insufficient. Offer both when requested by preparing
  `data/output/cv_output_1page.md` and `cv_output_2page.md` separately.
- Once the tailored Markdown is ready, freeze the selected content.
  Call `fit_cv_layout` with the desired `target_pages`; use `variant=true`
  for a separate variant. The tool tries at most three layout-only
  candidates, preserves the Markdown and returns compact technical metrics.
- Check page count, margins, overflow, oversized blocks, image/text
  collisions, occupied height, bottom whitespace and advisory warnings.
  Keep contact/header, profile, skill categories, jobs and education
  entries together. Do not change body font size or margins merely to fit.
- Prefer spacing, line wrapping and page-break adjustments before edits to
  the tailored text. If no candidate fits, review the numeric diagnostics.
  Without inventing facts or altering chronology, propose regrouping or
  shortening redundant/lowest-priority supported content only. Do not
  repeat the three-attempt loop without a user decision.
- When a single optional `data/input/cv_photo.jpg`, `cv_photo.jpeg` or
  `cv_photo.png` exists, use the local face-aware derived portrait in
  the top-right header. Never modify originals; check fallback warnings.
  A photo is not required.
- After the technical pass, visually inspect every final page once for
  balance, readability, photo framing, alignment, links and sensible
  page breaks. The compact reports are not a substitute for this final
  inspection. If the visual check fails, explain the issue and ask before
  another bounded fit. Do not read page images during intermediate checks.
- Summarize important job requirements, any changes and reasons, layout
  choice, and outstanding technical or visual warnings. Never submit the
  CV or mark it visually approved without actually inspecting it.
