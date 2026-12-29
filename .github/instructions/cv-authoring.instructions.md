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

## Experience durations

Keep supporting duration evidence in the source documents. Do not display
years or placeholder dashes in the CV's Core Skills section. The renderer
accepts legacy `Skill | N` entries and omits the duration from the PDF.
New entries may simply use `- Skill`.

## Output

- Write the CV in the language requested for the application; if no language
  is specified, use the job posting's language. Tailor profile and experience
  emphasis to the target role without changing facts.
- Use `## Contact` for separate contact lines, followed by `## Core Skills`
  with role-specific `###` skill categories.
- Keep skills free of Markdown tables and nested bullets. Use one skill per
  Markdown bullet under each category. The renderer combines the skills into
  compact inline category paragraphs without durations or placeholder dashes.
- Leave professional-experience bullets intact where useful.
- Update only `data/output/cv_output.md` for CV content. Do not edit input
  sources or generated LaTeX/PDF files manually; run
  `python scripts/build_cv.py` to regenerate those artifacts.
- Use a simple single-column layout throughout; do not place contact,
  competencies, or other content in a sidebar or separate column.
- Keep the Contact section compact, with inline dark-blue links
  labeled LinkedIn, GitHub, and ORCID. Use the source LinkedIn and GitHub URLs
  and `https://orcid.org/0000-0002-7984-7399` for ORCID; show only the ORCID
  label, not its identifier.

## Layout verification

- Follow the reference layout with a first-page name, optional italic role
  subtitle, a contact line and a separate linked GitHub, LinkedIn and ORCID
  line. Preserve Markdown link destinations.
- Keep each employment and education entry together as a complete block.
  Never split an entry across pages. Shorten supported wording if a block
  exceeds a page. For the two-page layout, put the profile, skills and first
  employment entry on page one. Start the remaining entries on page two.
- Use thin section rules and a footer with the name, Lebenslauf and page
  number. Do not repeat the large name or subtitle on subsequent pages.

- Prefer two pages when relevant evidence supports them. Use one page when
  content is insufficient. Offer both when requested by preparing
  `data/output/cv_output_1page.md` and `cv_output_2page.md` separately.
- Call `check_cv_layout` with the desired `target_pages`. Use `variant=true`
  for the separately prepared variant. Inspect only the technical report
  during iterations to save tokens.
- If issues remain, adjust supported wording or content grouping in the
  relevant Markdown and repeat up to three times. Do not invent content to
  fill pages. Stop and report unresolved issues if the limit is reached.
- Visually inspect all final PDF pages for overlaps, margins, readability and
  working contact links. Technical checks cannot replace this review.
- Summarize the important job requirements, what was shortened and why the
  chosen groupings and layout fit the role.
