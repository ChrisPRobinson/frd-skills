---
name: frd-status
description: Show status of all FRDs including Jira progress, open questions, and review state
---

## What I Do

Provide a comprehensive status overview of FRDs in the current project. Shows document status, Jira execution progress, implementation progress, and highlights items needing attention.

## Step 0: Discover Project Context

Check for and read these files if they exist (do not fail if missing):

- `CLAUDE.md` or `AGENTS.md` in the project root or parent directories
- `context.md` in the project root

## Step 1: Discover FRDs

1. Scan `./plans/frds/` for all FRD markdown files.
2. Scan for associated Jira plan files (`*-jira-plan.json`).
3. If no FRDs found, inform the developer and suggest using `/frd-create`.

## Step 2: Gather Status

For each FRD:

1. **Document status**: read the Status field from the FRD
2. **Jira plan status**:
   - Does a plan exist? (yes/no)
   - Has it been executed? (check `executed_at`)
   - How many stories by priority?
   - Total story points?
3. **Jira issue status** (if executed and `frd-jira` tool is available):
   ```bash
   python3 <frd-skills-path>/tools/frd-jira.py status --plan ./plans/frds/FRD-XXXX-jira-plan.json
   ```
   This returns current status of each issue from Jira.
4. **Implementation status** (if frd-execute has been run):
   - PRs created: count and links
   - PRs merged vs. open vs. needs changes
   - Stories implemented vs. remaining
5. **Open questions**: count of unresolved open questions in the FRD
6. **Last updated**: from the changelog

## Step 3: Present Dashboard

If a specific FRD is requested, show detailed view. If no FRD specified, show summary of all.

**Summary View** (all FRDs):

```
FRD Status Dashboard
====================

| FRD ID    | Feature Name        | Status      | Jira | Stories | Points | PRs    | Open Qs |
|-----------|---------------------|-------------|------|---------|--------|--------|---------|
| FRD-0001  | User Auth           | In Progress | Yes  | 6/8     | 26/34  | 6 open | 0       |
| FRD-0002  | Payment Gateway     | Planned     | Yes  | 0/12    | 0/55   | -      | 3       |
| FRD-0003  | Notifications       | Draft       | No   | -       | -      | -      | 5       |
```

**Detailed View** (single FRD):

```
FRD-0001: User Authentication
=============================
Status: In Progress
Last Updated: 2024-01-15

Jira Progress:
  Epic: PROJ-100 (In Progress)
  Stories: 6/8 Done | 1 In Progress | 1 To Do
  Sub-tasks: 14/18 Done
  Story Points: 26/34 Completed (76%)

  | Key       | Summary              | Status      | Points | PR     | Expert Review |
  |-----------|---------------------|-------------|--------|--------|---------------|
  | PROJ-101  | Implement login     | Done        | 5      | #42    | Passed        |
  | PROJ-102  | Add OAuth           | In Progress | 8      | #43    | Passed        |
  | PROJ-103  | Rate limiting       | To Do       | 3      | -      | -             |
  | ...       | ...                 | ...         | ...    | ...    | ...           |

Open Questions: None

Recent Changes:
  2024-01-15: Added NFR for rate limiting
  2024-01-10: Initial draft
```

## Step 4: Highlight Action Items

After the dashboard, surface:

1. **FRDs with open questions** - these need developer attention
2. **Plans not yet executed** - remind to run `/frd-execute`
3. **FRDs in Draft with no recent updates** - may be stale
4. **PRs needing review** - open PRs from frd-execute
5. **Jira issues blocked or overdue** (if status available from Jira)
6. **Stories ready for implementation** - planned but not started

## Rules

- This is a READ-ONLY skill. It never modifies FRDs, plans, or Jira issues.
- If the `frd-jira` tool is not available or Jira credentials are not set, show document-level status only and note that Jira status is unavailable.
- Always show the dashboard in a clean table format.
- Sort FRDs by status: In Progress > In Review > Draft > Approved > Complete.
