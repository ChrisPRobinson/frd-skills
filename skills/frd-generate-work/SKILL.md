---
name: frd-generate-work
description: Generate a Jira plan from an FRD, review it, and create all Jira issues (epics, stories, sub-tasks) upon developer approval
---

## What I Do

Read an existing FRD document, generate a structured Jira plan with epics, stories, and sub-tasks, get developer approval, then create all the issues in Jira.

## Step 0: Discover Project Context

Before starting, check for and read these files if they exist (do not fail if missing):

- `CLAUDE.md` or `AGENTS.md` in the project root or parent directories
- `context.md` in the project root
- `.opencode/` or `.claude/` config directories for project-specific skills/agents
- `README.md` for project overview

Use discovered context to inform story decomposition, technical terminology, and component naming.

## Step 1: Load the FRD

1. If the user specifies an FRD ID or filename, load that file from `./plans/frds/`.
2. If not specified, list available FRDs in `./plans/frds/` and ask which one.
3. Parse the FRD completely -- requirements, acceptance criteria, priorities, and technical notes.

## Step 2: Ask Configuration Questions

Ask the developer (skip any already provided):

1. **Jira project key** - which project to create issues in (e.g., `PROJ`)
2. **Epic due date** - when should this epic be completed? Format: `YYYY-MM-DD`. This is set on the epic only (stories and sub-tasks do NOT get due dates).
3. **Story point scale** - Fibonacci (1,2,3,5,8,13) or T-shirt (XS,S,M,L,XL)? Default: Fibonacci
4. **Sprint assignment** - assign to a specific sprint or leave unassigned?
5. **Labels** - any labels to apply to all issues?
6. **Component(s)** - any Jira components to assign?
7. **Should sub-tasks be created** - break stories into sub-tasks? Default: yes for P0, no for P1/P2

## Step 3: Generate the Jira Plan

Map FRD structure to Jira hierarchy:

- **Epic**: One epic per FRD (title = FRD feature name)
  - Link back to FRD file path in epic description
- **Stories**: One story per functional requirement
  - Title: requirement description (must start with an action verb)
  - Description: includes acceptance criteria mapped from FRD
  - Priority: mapped from FRD priority (P0=Highest, P1=High, P2=Medium)
  - Story points: estimated based on complexity
  - Labels: from config + `frd:<FRD-ID>`
- **Sub-tasks** (if enabled): Break complex stories into implementation sub-tasks
  - Include: implementation, testing, documentation sub-tasks where appropriate
- **Non-functional stories**: One story per NFR, labeled `nfr`

Save the plan to `./plans/frds/FRD-XXXX-jira-plan.json` with this structure:

```json
{
  "frd_id": "FRD-0001",
  "frd_file": "./plans/frds/FRD-0001-feature-name.md",
  "project_key": "PROJ",
  "created_at": "2024-01-01T00:00:00Z",
  "epic": {
    "summary": "Epic title",
    "description": "Epic description with FRD link",
    "labels": ["frd:FRD-0001"],
    "priority": "High",
    "due_date": "2025-03-31"
  },
  "stories": [
    {
      "requirement_id": "FR-001",
      "summary": "Story title",
      "description": "Full description with ACs",
      "priority": "Highest",
      "story_points": 5,
      "labels": ["frd:FRD-0001"],
      "subtasks": [
        {
          "summary": "Sub-task title",
          "description": "Sub-task description"
        }
      ]
    }
  ]
}
```

## Step 4: Expert Review Loop

Load the `expert-review` skill to review the plan. Additionally perform these plan-specific checks:

**Coverage Review**:
- [ ] Every functional requirement (FR-XXX) in the FRD has a corresponding story
- [ ] Every non-functional requirement (NFR-XXX) has a corresponding story
- [ ] Acceptance criteria from the FRD are included in story descriptions
- [ ] No orphaned stories (every story traces back to a requirement)

**Quality Review**:
- [ ] Story titles are clear and actionable (start with a verb)
- [ ] Story descriptions contain enough context to be worked independently
- [ ] Story points are reasonable (no story > 13 points; split if so)
- [ ] **MUST**: Every story and sub-task represents a single, reviewable PR. If a story would require multiple PRs to implement, it MUST be split into smaller stories or sub-tasks. Each unit of work should be mergeable on its own without breaking anything.
- [ ] Priorities correctly map from FRD priorities
- [ ] Sub-tasks are granular enough to be completed in < 1 day
- [ ] Stories and sub-tasks do NOT have due dates (only the epic has a due date)

**Dependency Review**:
- [ ] Stories that depend on each other are noted in descriptions
- [ ] No circular dependencies
- [ ] P0 stories don't depend on P2 stories

If any items fail, fix them and re-review. Iterate until all pass.

## Step 5: Present Plan for Approval

Present to the developer:

1. **Plan file created**: path to JSON plan file
2. **Plan overview**:
   - Number of stories by priority
   - Total estimated story points
   - Sub-task breakdown
3. **Review summary**: what was checked, what was fixed
4. **Open questions**: anything needing developer input
5. **Traceability matrix**: table mapping FR/NFR IDs to Jira story summaries

**Ask the developer explicitly**: "Approve this plan to create all Jira issues? [yes/no/modify]"

- If **modify**: ask what to change, apply changes, re-review, re-present
- If **no**: save the plan file only, do not create issues
- If **yes**: proceed to Step 6

## Step 6: Create Jira Issues

Upon approval, use the `frd-jira` CLI tool to create all issues:

```bash
python3 <frd-skills-path>/tools/frd-jira.py create --plan ./plans/frds/FRD-XXXX-jira-plan.json
```

The tool will:
1. Create the Epic first
2. Create all Stories linked to the Epic (in parallel batches)
3. Create Sub-tasks under their parent Stories (in parallel batches)
4. Update the plan JSON with issue keys and URLs

## Step 7: Present Creation Summary

After Jira issues are created, present:

1. **Issues created**: count by type (epic/story/sub-task)
2. **Epic link**: direct URL to the epic in Jira
3. **Story list**: table with issue key, title, priority, points, link
4. **Any failures**: if some issues failed to create, list them with errors
5. **Plan file updated**: confirmation the plan JSON now has issue keys
6. **Next steps**: suggest running `/frd-execute` to begin implementation

## Rules

- Every story MUST trace back to an FRD requirement.
- **Every story and sub-task MUST be PR-sized** -- a single, reviewable pull request. If it can't be implemented and reviewed as one PR, split it further. This is non-negotiable.
- Story titles must start with an action verb (Implement, Add, Create, Configure, etc.).
- If a requirement is too large for a single story (> 13 points), split it and explain why.
- **Only epics get due dates.** Stories and sub-tasks do NOT have due dates.
- The plan JSON must be valid JSON parseable by the execution scripts.
- NEVER create Jira issues without explicit developer approval.
- If execution is partially complete, provide clear status of what was created vs. what failed.
- Jira issues are NEVER deleted. If stories need to be removed during sync, they are transitioned to "Won't Fix" with a reason.
