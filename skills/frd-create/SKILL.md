---
name: frd-create
description: Create a new Feature Requirements Document (FRD) in ./plans/frds with structured requirements and expert review
---

## What I Do

Create a new Feature Requirements Document (FRD) markdown file in the `./plans/frds/` directory of the current project.

## Step 0: Discover Project Context

Before starting, check for and read these files if they exist (do not fail if missing):

- `CLAUDE.md` or `AGENTS.md` in the project root or parent directories
- `context.md` in the project root
- `.opencode/` or `.claude/` config directories for project-specific skills/agents
- `README.md` for project overview

Use any discovered context to inform:
- Technology stack and language conventions
- Project structure and patterns
- Team conventions and standards
- Which expert personas are relevant for review

## Step 1: Gather Requirements

Ask the developer the following questions (skip any they've already provided):

1. **Feature name** - short descriptive name
2. **Problem statement** - what problem does this solve?
3. **Goals** - what are the measurable goals?
4. **Out of scope** - what is explicitly NOT included?
5. **Key requirements** - functional requirements with priorities (P0/P1/P2)
6. **Non-functional requirements** - performance, security, scalability constraints
7. **Acceptance criteria** - how do we know this is done?
8. **Technical notes** - any known constraints or dependencies
9. **Services & dependencies** - what other services, teams, or external systems are involved? Any outreach needed? (upstream dependencies, downstream consumers, shared infrastructure)

## Step 2: Generate the FRD

1. If `./plans/frds/` does not exist, create it.
2. Generate an FRD ID by checking existing FRDs in `./plans/frds/` and incrementing. Format: `FRD-XXXX` (zero-padded).
3. Fill in the template with the gathered information.
4. Save to `./plans/frds/FRD-XXXX-<kebab-case-name>.md`

## Step 3: Expert Review Loop

Load the `expert-review` skill to perform a structured review of the FRD. The expert review skill will:

1. Auto-detect which expert personas are relevant based on project context
2. Run the FRD through each relevant expert persona's review checklist
3. Fix issues found and re-review until all checks pass
4. Surface open questions that need developer input

Additionally, perform these FRD-specific checks:

**Completeness Review**:
- [ ] Problem statement is clear and specific (not vague)
- [ ] Goals are measurable and achievable
- [ ] Non-goals explicitly call out common assumptions
- [ ] Every functional requirement has a priority
- [ ] Acceptance criteria are testable (not subjective)
- [ ] Technical notes address known risks

**Quality Review**:
- [ ] No ambiguous language ("should", "might", "could" -> use "must", "will")
- [ ] Requirements are atomic (one thing per requirement, not compound)
- [ ] No conflicting requirements
- [ ] Acceptance criteria map to requirements (traceability)

If any review items fail, fix them and re-review. Iterate until all pass.

## Step 4: Present Summary

After the review loop passes, present:

1. **File created**: path to the new FRD
2. **Review summary**: what was checked, what was fixed during review, which expert personas reviewed
3. **Open questions**: any items needing developer input (table format)
4. **Next steps**: suggest running `/frd-generate-work` to create the Jira plan

## Rules

- NEVER use vague language in requirements. Every requirement must be specific and testable.
- FRD files are markdown only. No other formats.
- Always check for existing FRDs to avoid ID collisions.
- The developer has final say on all content. Surface questions, don't make assumptions silently.
