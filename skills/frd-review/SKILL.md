---
name: frd-review
description: Run expert code review on a branch diff or pull request - auto-detects language and domain experts, produces a structured review report
---

## What I Do

Run a standalone expert code review on a branch diff or pull request. Auto-detect which expert personas are relevant based on the changed files, run each expert's structured review checklist, and produce a unified review report with findings, severity, and actionable suggestions.

This skill works independently of the FRD workflow -- you can use it to review any branch or PR.

## Step 1: Determine What to Review

The developer provides one of:

1. **A PR number or URL** — e.g., `#42`, `https://github.com/org/repo/pull/42`
2. **A branch name** — e.g., `feat/add-auth`. Compared against the base branch (default: `main`).
3. **Nothing** — review the current branch against its base.

### Resolve the diff

- **PR**: Use `gh pr diff <number>` to get the diff and `gh pr view <number>` for title/description/comments.
- **Branch**: Use `git diff <base>...<branch>` to get the diff. Auto-detect the base branch from the PR target or default to `main`.

If the diff is empty, tell the developer and stop.

## Step 2: Analyze Changed Files

From the diff, extract:

1. **Changed file paths** — the full list of files added, modified, or deleted
2. **File extensions** — to determine language experts
3. **Change categories** — to determine domain experts:
   - Database: migration files, schema changes, query files, ORM model changes
   - API: controller/handler files, route definitions, API specs, serializers
   - Security: auth modules, encryption, secrets config, input validation
   - Infrastructure: Terraform files, Dockerfiles, CI config, deploy scripts
   - Distributed systems: message queue producers/consumers, gRPC protos, service clients

## Step 3: Select Expert Personas

### Language Experts

Based on file extensions in the diff:

| Extensions | Expert |
|---|---|
| `.go`, `go.mod`, `go.sum` | `go-expert` |
| `.rb`, `Gemfile`, `.gemspec`, `.rake` | `ruby-expert` |
| `.py`, `pyproject.toml`, `Pipfile` | `python-expert` |
| `.sh`, `.bash`, `Makefile`, `Taskfile` | `bash-expert` |
| `.tf`, `.tfvars` | `terraform-expert` |

### Domain Experts

Based on change categories detected in Step 2. Multiple domain experts can be selected.

### Project-Specific Experts

Check for custom expert definitions in:
- `CLAUDE.md` or `AGENTS.md`
- `.opencode/skills/` or `.claude/skills/`

### Present Selection

Show the developer which experts will review:

```
Review Plan
===========

Reviewing: PR #42 "Add user authentication endpoint"
Files changed: 12 (8 .go, 2 .rb, 1 .yaml, 1 .sql)
Base: main

Experts selected:
  Language: go-expert, ruby-expert
  Domain:   security-expert, api-design-expert, db-engineer-expert

Proceed? [yes/adjust]
```

If **adjust**: developer can add or remove experts before proceeding.

## Step 4: Run Expert Reviews

For each selected expert, load that skill and run its review checklist against the changed files. For each file in the diff that matches the expert's scope:

1. Read the full file (not just the diff) for context
2. Focus review on the changed lines but consider surrounding code
3. Evaluate against every item in the expert's review checklist
4. Classify each finding by severity: **critical**, **warning**, **info**

Each expert reviews independently — experts don't see each other's findings.

## Step 5: Produce Review Report

Aggregate all findings and present a structured report:

```
Code Review Report
==================

PR #42: Add user authentication endpoint
Branch: feat/add-auth -> main
Files reviewed: 12
Experts: go-expert, ruby-expert, security-expert, api-design-expert, db-engineer-expert

Summary:
  Critical: 2
  Warning:  5
  Info:     3

Critical Findings:
  1. [security-expert] SQL injection risk in app/models/user.rb:45
     User.where("email = '#{params[:email]}'") — use parameterized query
     Fix: User.where(email: params[:email])

  2. [go-expert] Data race in internal/auth/session.go:78
     Shared map accessed without mutex in concurrent handler
     Fix: Use sync.RWMutex or sync.Map

Warnings:
  3. [go-expert] Error not wrapped with context in internal/auth/handler.go:34
     `return err` should be `return fmt.Errorf("authenticate user: %w", err)`

  4. [ruby-expert] N+1 query in app/controllers/sessions_controller.rb:22
     User.find(id).roles loads roles per-user in a loop
     Fix: User.includes(:roles).find(id)

  5. [api-design-expert] Inconsistent error response format in handler.go:56
     Returns plain text error but other endpoints return JSON error objects

  6. [db-engineer-expert] Missing index on users.email in migration
     Querying by email without an index will cause full table scans

  7. [security-expert] Auth token expiry not configurable
     Hardcoded 24h expiry — should be configurable via environment variable

Info:
  8. [go-expert] Consider table-driven tests for handler_test.go
  9. [ruby-expert] Prefer `let(:user)` over `@user` in specs
  10. [api-design-expert] Consider adding rate limiting to auth endpoint

Open Questions:
  1. [security-expert] Should failed login attempts be rate-limited per-IP or per-account?
  2. [db-engineer-expert] Is the users.email column intended to be unique? No unique constraint found.
```

## Step 6: Offer Next Steps

After presenting the report, offer:

1. **Fix critical/warning issues** — "Want me to fix the critical and warning findings? I'll create commits on the branch."
2. **Re-review after fixes** — if fixes were applied, re-run affected experts to verify
3. **Done** — developer will address findings manually

If the developer asks to fix issues:
- Fix each finding on the current branch
- Run the project's test/lint commands to verify fixes don't break anything
- Re-run the affected expert reviews
- Present an updated report showing what was fixed

## Rules

- This is primarily a READ-ONLY skill. It reviews code and reports findings. Only modify code if the developer explicitly asks for fixes.
- NEVER push to the branch unless the developer approves.
- NEVER merge PRs. Review only.
- Read full files for context, not just diff hunks. Changed lines need surrounding context to review properly.
- Each expert reviews independently — no cross-contamination of findings during review.
- Critical findings should include a concrete fix suggestion, not just "this is bad."
- If a file type has no matching language expert, still run domain experts on it.
- If no experts match at all (e.g., only markdown changes), say so and skip the review.
