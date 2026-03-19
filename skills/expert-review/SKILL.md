---
name: expert-review
description: Orchestrate expert reviews by auto-detecting relevant personas from project context and running structured review checklists
---

## What I Do

I am the review orchestrator. I determine which expert personas are relevant for a given piece of work, run structured reviews through each, aggregate findings, and produce a unified review report.

## Step 1: Determine Relevant Experts

### Auto-Detection

Analyze the project context and changed files to select experts:

1. **Language experts** - based on file extensions and project config:
   - `.go` files, `go.mod` -> load `go-expert`
   - `.rb` files, `Gemfile` -> load `ruby-expert`
   - `.py` files, `pyproject.toml`, `requirements.txt` -> load `python-expert`
   - `.sh`, `.bash` files, `Makefile` -> load `bash-expert`
   - `.tf`, `.tfvars` files -> load `terraform-expert`

2. **Domain experts** - based on the nature of changes:
   - Networking, message queues, microservices, gRPC, multi-service -> load `distributed-systems-expert`
   - Database migrations, queries, ORM models, schema changes -> load `db-engineer-expert`
   - Auth, encryption, secrets, input validation, API keys -> load `security-expert`
   - REST/GraphQL endpoints, API contracts, versioning -> load `api-design-expert`

3. **Project-specific experts** - check for custom expert definitions in:
   - `CLAUDE.md` or `AGENTS.md` (look for sections defining review personas)
   - `context.md` (look for team-specific review criteria)
   - `.opencode/skills/` or `.claude/skills/` (custom expert skills in the project)

If project context defines custom experts, use those IN ADDITION TO the auto-detected base experts.

### Override

If the developer has specified additional experts or excluded some, honor that.

## Step 2: Run Reviews

For each selected expert persona, load that skill and run its review checklist against the work product. Each expert returns:

- **Pass/Fail status** for each checklist item
- **Issues found** with severity (critical/warning/info)
- **Fixes applied** (if the expert persona's instructions say to fix)
- **Open questions** for the developer

## Step 3: Aggregate and Fix

1. Collect all findings from all experts
2. Prioritize by severity: critical > warning > info
3. Fix all critical and warning issues
4. Re-run affected expert reviews after fixes
5. Iterate until all critical and warning items pass
6. Info items are surfaced but don't block

## Step 4: Produce Review Report

Generate a structured report:

```
Expert Review Summary
=====================

Experts consulted: go-expert, distributed-systems-expert, security-expert
Review iterations: 2 (fixed 3 issues in iteration 1)

Findings:
  Critical: 0 (0 remaining)
  Warning:  3 (0 remaining, all fixed)
  Info:     2 (2 noted, non-blocking)

Details:
  [FIXED] go-expert: Error not wrapped with %w in handler.go:45
  [FIXED] security-expert: SQL query uses string concatenation in repo.go:23
  [FIXED] distributed-systems-expert: No timeout on HTTP client call in client.go:67
  [INFO] go-expert: Consider using table-driven tests for handler_test.go
  [INFO] api-design-expert: Endpoint naming could be more RESTful (/getUser -> /users/:id)

Open Questions:
  1. security-expert: Should rate limiting be per-user or per-IP? (not specified in requirements)
  2. distributed-systems-expert: Is eventual consistency acceptable for this read? (no SLA specified)
```

## Rules

- Always run at least ONE language expert if code is being reviewed.
- Never skip critical findings. They must be fixed or explicitly acknowledged by the developer.
- If no experts are auto-detected (e.g., reviewing an FRD document), run domain experts only based on the content.
- Custom project experts supplement, never replace, the base experts.
- Each expert review is independent -- experts don't see each other's findings during their review (prevents bias).
