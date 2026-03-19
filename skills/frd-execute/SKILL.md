---
name: frd-execute
description: Execute an FRD Jira plan by implementing code for each story - writing code, running tests, expert review, developer review, and creating PRs in parallel
---

## What I Do

Take an executed Jira plan (with issue keys) and implement the actual code for each story. For each story/sub-task: write the code, write tests, run tests locally, perform expert self-review, present to developer for review, fix any issues, then create a PR. Work is parallelized at the leaf level (sub-tasks within a story, or stories if no sub-tasks).

## Step 0: Discover Project Context

**CRITICAL**: Before any implementation, establish project conventions.

### 0a: Load or Run Repo Discovery

Check for `./plans/repo-conventions.json`. If it exists:
- Load it and use the cached conventions (test/lint/build/typecheck/format commands, languages, frameworks, expert personas)
- Present a quick summary to the developer and confirm: "Use these conventions? [yes/re-discover]"

If it doesn't exist, load the `frd-discover` skill and run it. This will scan project config files, detect commands/languages/frameworks, and persist results to `./plans/repo-conventions.json`.

### 0b: Read Additional Context

Also read and internalize these files (if they exist) for project-specific conventions beyond what frd-discover captures:

- `CLAUDE.md` or `AGENTS.md` in the project root or parent directories
- `context.md` in the project root
- `.opencode/` or `.claude/` config directories for project-specific experts/skills
- Existing test files to understand testing patterns

This context is essential for:
- Following existing code patterns and conventions
- Using the correct test framework and patterns
- Running the right test/lint commands
- Selecting the right expert personas for review

## Step 1: Load the Plan

1. If the user specifies an FRD ID or plan file, load it from `./plans/frds/`.
2. If not, list available executed plans (`*-jira-plan.json` with `executed_at`) and ask which one.
3. Verify the plan has been executed (has issue keys).
4. Check Jira status of each issue to know what's already done vs. to-do.

## Step 2: Developer Configuration

Ask the developer (skip any already provided):

1. **Parallelism level** - how many stories/sub-tasks to work on simultaneously? Default: 3
2. **Branch naming** - convention for branches? Default: `feat/<frd-id>/<story-key>-<kebab-summary>`
3. **Base branch** - branch to create feature branches from? Default: `main`
4. **Test command** - command to run tests? Auto-detect if possible from project config.
5. **Lint command** - command to run linters? Auto-detect if possible.
6. **Stories to work on** - all remaining, or specific story keys? Default: all remaining (status != Done)
7. **PR target branch** - where should PRs target? Default: same as base branch
8. **Additional expert reviewers** - any project-specific expert personas to add? (beyond auto-detected ones)

## Step 3: Implementation Loop (Per Story)

For each story (or sub-task if stories have sub-tasks), execute this loop. Parallelize up to the developer's configured parallelism level using subagents.

### Subagent Context Scoping (CRITICAL)

When spawning a subagent for a story/sub-task, provide ONLY the context it needs. Do NOT pass the full FRD or the entire Jira plan. The orchestrator reads the Jira issue first, then passes a focused prompt to the subagent containing:

1. **The Jira issue details** — the orchestrator reads the issue from Jira (by key) and extracts: summary, full description, acceptance criteria, priority, and any relevant comments. This is passed directly into the subagent prompt so the subagent doesn't need Jira access.
2. **Project conventions** — extracted from Step 0 (test command, lint command, branch naming, coding patterns). Summarize these into a compact conventions block, do not pass raw config files.
3. **Relevant file paths** — only the files/directories the story is likely to touch, based on the story description and your understanding of the codebase. List specific paths, not "the whole src/ directory".
4. **The branch to work on** — pre-created by the orchestrator before spawning
5. **Expert personas to use** — the list of expert skill names auto-detected in Step 0
6. **Verification commands** — the exact test/lint/build/typecheck commands to run

Do NOT include in the subagent prompt:
- The full FRD document
- The full Jira plan JSON
- Other stories' details
- Unrelated project context
- History of previous stories' implementation

The orchestrator (this skill) manages the overall plan, coordinates dependencies between stories, and tracks progress. Each subagent is a focused worker that implements ONE story and reports back.

### 3a: Preparation (Orchestrator does this BEFORE spawning the subagent)

1. Create a feature branch: `git checkout -b <branch-name> <base-branch>`
2. Read the Jira issue by its key to get the latest summary, description, acceptance criteria, status, and comments
3. Identify which files/directories the story will likely touch based on the issue description and your understanding of the codebase
4. Assemble the scoped context payload: issue details from Jira, project conventions, relevant file paths, branch name, expert personas, verification commands
5. Spawn the subagent with the scoped prompt

### 3b-3d: Implement, Verify, Review Loop (Subagent)

The subagent works from the Jira issue details passed to it by the orchestrator. Steps 3b through 3d form a loop that repeats until all expert reviews pass.

**3b: Implementation**

1. Write the code changes needed to fulfill the story requirements
2. Follow project conventions passed in the prompt
3. Write/update tests that cover the acceptance criteria
4. Ensure tests are meaningful, not just boilerplate

**3c: Local Verification**

Run ALL of these and fix any failures before proceeding:

1. **Tests**: Run the project's test command. ALL tests must pass (not just new ones).
2. **Linting**: Run the project's lint command. Zero warnings/errors.
3. **Build**: If the project has a build step, run it. Must succeed.
4. **Type checking**: If applicable (TypeScript, mypy, etc.), run it. Must pass.

If any step fails:
- Fix the issue
- Re-run ALL verification steps
- Repeat until everything passes
- Track what was fixed in the review summary

**3d: Expert Self-Review**

Load the `expert-review` skill. The review will:

1. Auto-select relevant expert personas based on:
   - Project language(s) detected in Step 0
   - Files changed in this implementation
   - Project-specific experts from CLAUDE.md/context.md if defined
2. Run the implementation through each expert persona's review
3. Check for:
   - Code correctness and edge cases
   - Test coverage and test quality
   - Security implications
   - Performance considerations
   - Adherence to project conventions
   - Clean git diff (no debug code, no commented-out code, no TODO hacks)

If any expert review finds issues:
- Fix the code (back to 3b)
- Re-run verification (3c)
- Re-run expert review (3d)
- **Repeat this loop until ALL expert checks pass. Do not proceed to developer review with unresolved findings.**

Track each iteration: what was found, what was fixed, how many passes it took.

### 3e: Developer Review (Orchestrator resumes)

The subagent returns its results to the orchestrator. The orchestrator presents to the developer:

1. **Story**: key, title, and acceptance criteria
2. **Changes made**: summary of files changed and what was done
3. **Test results**: which tests were added/modified, all passing
4. **Expert review summary**:
   - Which expert personas reviewed (e.g., "go-expert, distributed-systems-expert")
   - Issues found and fixed during self-review
   - Final assessment from each expert
5. **Open questions**: anything the developer should weigh in on
6. **Diff**: key sections of the diff for developer to review

**Ask the developer**: "Approve these changes to create a PR? [approve/request-changes/skip]"

- If **request-changes**: developer provides feedback, go back to 3b with that feedback
- If **skip**: move to next story, leave this one as-is on the branch
- If **approve**: proceed to 3f

### 3f: Create PR

1. Stage and commit all changes with a meaningful commit message
2. Push the branch
3. Create a PR with:
   - Title: `[<FRD-ID>] <Story summary>` (e.g., `[FRD-0001] Implement OAuth login flow`)
   - Body:
     - Link to Jira story
     - Summary of changes
     - Acceptance criteria checklist
     - Test coverage summary
     - Expert review summary
   - Labels: `frd:<FRD-ID>`
   - DO NOT merge. Only a human merges.
4. Update the Jira story status (transition to "In Review" or equivalent)
5. Add a comment on the Jira story with the PR link

### 3g: Record Results

Update the plan JSON with:
- PR URL for this story
- Branch name
- Implementation status
- Review summary

## Step 4: Progress Dashboard

After each story completes (or on request), show:

```
FRD-0001 Execution Progress
============================

| Story Key  | Summary              | Status       | PR          | Expert Review |
|------------|---------------------|--------------|-------------|---------------|
| PROJ-101   | Implement login     | PR Created   | #42         | Passed        |
| PROJ-102   | Add OAuth           | In Review    | -           | In Progress   |
| PROJ-103   | Rate limiting       | Queued       | -           | -             |
| PROJ-104   | Session management  | Skipped      | -           | -             |

Completed: 1/4 | In Progress: 1/4 | Queued: 2/4
```

## Step 5: Final Summary

When all stories are processed, present:

1. **Overall status**: how many stories completed, skipped, failed
2. **PRs created**: list with links
3. **Stories needing attention**: any that were skipped or had issues
4. **Jira board link**: direct link to the epic board
5. **Test summary**: overall test pass/fail across all stories
6. **Expert review summary**: aggregate of all expert reviews

## Rules

- NEVER merge PRs. Only create them. Humans merge.
- NEVER push to main/master directly. Always use feature branches.
- ALL tests must pass locally before a PR is created. No exceptions.
- ALL expert reviews must pass before presenting to developer. No shortcuts.
- NEVER create a PR without developer approval.
- If tests fail and cannot be fixed after 3 attempts, flag to the developer and skip.
- Each story gets its own branch and PR. Do not bundle stories.
- Commit messages must reference the Jira story key (e.g., `PROJ-101: implement login endpoint`).
- If a story depends on another story's code, note the dependency and suggest ordering.
