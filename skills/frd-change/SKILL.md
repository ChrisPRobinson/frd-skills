---
name: frd-change
description: Update an existing FRD and synchronize changes to the Jira plan and issues
---

## What I Do

Update an existing Feature Requirements Document and cascade changes to the associated Jira plan. If Jira issues have already been created, generate update commands to sync them.

## Step 0: Discover Project Context

Before starting, check for and read these files if they exist (do not fail if missing):

- `CLAUDE.md` or `AGENTS.md` in the project root or parent directories
- `context.md` in the project root
- `.opencode/` or `.claude/` config directories for project-specific skills/agents

Use discovered context to inform the update review.

## Step 1: Load the FRD

1. If the user specifies an FRD ID or filename, load it from `./plans/frds/`.
2. If not specified, list available FRDs and ask which one.
3. Also check for an associated Jira plan file (`FRD-XXXX-jira-plan.json`).

## Step 2: Gather Changes

Ask the developer:

1. **What is changing?** - new requirements, modified requirements, removed requirements, scope changes
2. **Why?** - brief rationale (this goes into the FRD changelog)

Present the current FRD content for reference.

## Step 3: Apply FRD Changes

1. Apply the requested changes to the FRD markdown file.
2. Update the `Status` field if appropriate.
3. Add an entry to the Changelog table with date, author, and description of change.
4. Increment any affected requirement IDs if new ones are added.

## Step 4: Expert Review Loop

Load the `expert-review` skill to review the updated FRD. Additionally check:

**Change Impact Review**:
- [ ] New requirements don't conflict with existing requirements
- [ ] Removed requirements don't orphan acceptance criteria
- [ ] Modified requirements still have valid acceptance criteria
- [ ] Priority changes are reflected consistently
- [ ] Non-goals are updated if scope changed
- [ ] Open questions reflect any new ambiguities from changes

**Consistency Review**:
- [ ] Requirement IDs are sequential with no gaps (or gaps are intentional)
- [ ] All acceptance criteria still map to a requirement
- [ ] Technical notes are updated if changes affect architecture

If any items fail, fix and re-review.

## Step 5: Update Jira Plan (if exists)

If a Jira plan JSON exists:

1. **New requirements** -> add new stories to the plan
2. **Removed requirements** -> mark stories for Won't Fix in plan (set `"action": "delete"` and `"wontfix_reason": "<reason>"`)
3. **Modified requirements** -> mark stories for update (set `"action": "update"` with changed fields)
4. Save updated plan file

If Jira issues have already been created (`executed_at` exists in plan):

Generate the sync commands but DO NOT execute them automatically:

```bash
# Preview changes
python3 <frd-skills-path>/tools/frd-jira.py sync --plan ./plans/frds/FRD-XXXX-jira-plan.json --dry-run

# Apply changes (after developer review)
python3 <frd-skills-path>/tools/frd-jira.py sync --plan ./plans/frds/FRD-XXXX-jira-plan.json
```

## Step 6: Present Summary

1. **FRD changes made**: list of what changed (additions, modifications, removals)
2. **Changelog updated**: show the new changelog entry
3. **Jira plan impact**:
   - New stories to create
   - Stories to update
   - Stories to transition to Won't Fix (with reasons)
4. **Review summary**: what was checked during expert review, which experts reviewed, what was fixed
5. **Open questions**: any new questions for the developer
6. **Sync commands**: if Jira issues exist, provide the commands to run

## Rules

- NEVER delete content silently. Always show what is being removed and confirm.
- Jira issues are NEVER deleted. Removed requirements are transitioned to "Won't Fix" with a reason.
- Always update the changelog.
- Jira sync commands are PRESENTED, not executed, unless the developer explicitly asks.
- Requirement ID gaps from deletions should be noted but IDs are NOT renumbered (to preserve traceability).
