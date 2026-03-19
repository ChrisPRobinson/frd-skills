---
name: frd-discover
description: Discover repo conventions, commands, and tooling by reading config files and README, then persist findings for other skills to consume
---

## What I Do

Analyze a repository to discover its build, test, lint, and development commands, language stack, frameworks, and conventions. Output a compact conventions block for other skills (especially `frd-execute`) and persist the results to `./plans/repo-conventions.json`.

This skill should be loaded early — before planning or execution — so that all downstream skills have accurate project context.

## Step 1: Check for Existing Conventions File

Look for `./plans/repo-conventions.json`. If it exists and is recent (check `discovered_at` timestamp):
- Load it and present a summary to the developer
- Ask: "Use these conventions or re-discover? [use/re-discover]"
- If **use**: return the cached conventions
- If **re-discover**: proceed to Step 2

If it doesn't exist, proceed to Step 2.

## Step 2: Read Project Config Files

Scan for and read these files (do not fail if missing — most projects will only have a subset):

### Build / Task Systems
- `Makefile` — look for targets like `test`, `lint`, `build`, `fmt`, `check`, `verify`
- `Taskfile.yml` / `Taskfile.yaml` — look for task definitions
- `justfile` — look for recipes
- `package.json` — look at `scripts` section
- `pyproject.toml` — look at `[tool.pytest]`, `[tool.ruff]`, `[tool.mypy]`, `[project.scripts]`
- `Cargo.toml` — Rust project
- `build.gradle` / `build.gradle.kts` — Java/Kotlin project
- `pom.xml` — Maven project
- `CMakeLists.txt` — C/C++ project

### CI/CD
- `.github/workflows/*.yml` — look for test/lint/build steps
- `.gitlab-ci.yml`
- `.circleci/config.yml`
- `Jenkinsfile`
- `cloudbuild.yaml`

### Linting / Formatting
- `.golangci.yml` / `.golangci.yaml` — Go linting
- `.rubocop.yml` — Ruby linting
- `.eslintrc.*` / `eslint.config.*` — JS/TS linting
- `.prettierrc.*` — JS/TS formatting
- `ruff.toml` / `pyproject.toml [tool.ruff]` — Python linting
- `.flake8` / `setup.cfg [flake8]` — Python linting
- `tflint.hcl` — Terraform linting
- `.editorconfig`

### Type Checking
- `tsconfig.json` — TypeScript
- `mypy.ini` / `pyproject.toml [tool.mypy]` — Python
- `pyrightconfig.json` — Python

### Project Metadata
- `README.md` — look for "Getting Started", "Development", "Contributing", "How to run" sections
- `CONTRIBUTING.md`
- `CLAUDE.md` / `AGENTS.md` / `context.md` — existing agent context files
- `docker-compose.yml` / `docker-compose.yaml` — containerized development
- `.env.example` / `.env.sample` — environment setup

### Language Detection
- File extensions present in the project (`.go`, `.py`, `.rb`, `.ts`, `.js`, `.rs`, `.tf`, `.sh`, etc.)
- `go.mod`, `Gemfile`, `requirements.txt`, `Pipfile`, `poetry.lock`, `package-lock.json`, `yarn.lock`, `Cargo.lock`

## Step 3: Derive Commands

From the files found, determine:

1. **test_command** — how to run the full test suite (e.g., `make test`, `go test ./...`, `pytest`, `npm test`)
2. **lint_command** — how to run linters (e.g., `make lint`, `golangci-lint run`, `rubocop`, `ruff check .`)
3. **build_command** — how to build the project (e.g., `make build`, `go build ./...`, `npm run build`). May be null for interpreted languages.
4. **typecheck_command** — how to run type checking (e.g., `npx tsc --noEmit`, `mypy .`). May be null.
5. **format_command** — how to format code (e.g., `make fmt`, `gofmt -w .`, `prettier --write .`). May be null.
6. **primary_languages** — list of languages detected (e.g., `["go", "bash"]`)
7. **frameworks** — list of frameworks detected (e.g., `["gin", "gorm"]`, `["rails", "rspec"]`, `["fastapi", "sqlalchemy"]`)
8. **expert_personas** — which expert skills should be loaded for review, based on languages and frameworks detected

### Priority Order for Command Discovery

When multiple sources define a command (e.g., both `Makefile` and CI config mention tests):

1. `Makefile` / `Taskfile` / `justfile` targets (developers' primary interface)
2. `package.json` scripts / `pyproject.toml` scripts
3. README "Development" section instructions
4. CI/CD pipeline steps (may be more elaborate than needed locally)
5. Raw tool commands as fallback (e.g., `go test ./...`)

## Step 4: Validate Commands (Optional)

If possible, do a quick validation:

- Check that the test/lint/build binaries exist (`which go`, `which pytest`, etc.)
- Do NOT actually run the full test suite — just confirm the tools are installed
- Note any missing tools so the developer can install them

## Step 5: Ask the Developer

Present what was discovered and ask the developer to confirm or correct:

```
Repo Discovery Results
=========================

Primary languages: Go, Bash
Frameworks: Gin, GORM

Commands detected:
  Test:       make test
  Lint:       make lint
  Build:      make build
  Typecheck:  (none detected)
  Format:     make fmt

Expert personas: go-expert, bash-expert, api-design-expert, db-engineer-expert

Source files scanned: Makefile, .golangci.yml, go.mod, README.md
```

**Ask**: "Are these correct? Anything to add or change?"

If the developer corrects anything, update the results.

If discovery couldn't determine a command (e.g., no test command found), explicitly ask:
- "How do you run tests in this project?"
- "How do you run linters?"

## Step 6: Persist Conventions

Write the results to `./plans/repo-conventions.json`:

```json
{
  "discovered_at": "2025-01-15T10:30:00Z",
  "primary_languages": ["go", "bash"],
  "frameworks": ["gin", "gorm"],
  "commands": {
    "test": "make test",
    "lint": "make lint",
    "build": "make build",
    "typecheck": null,
    "format": "make fmt"
  },
  "expert_personas": [
    "go-expert",
    "bash-expert",
    "api-design-expert",
    "db-engineer-expert"
  ],
  "sources_scanned": [
    "Makefile",
    ".golangci.yml",
    "go.mod",
    "README.md"
  ],
  "developer_overrides": {
    "lint": "make lint-strict"
  },
  "notes": "Developer confirmed make targets are the primary interface"
}
```

Also return the conventions inline so the calling skill can use them immediately without re-reading the file.

## Rules

- NEVER run the test suite, build, or linters during discovery. Only check that tools exist.
- If a command can't be discovered, ASK the developer. Do not guess.
- The conventions file is informational — it can be checked into the repo or gitignored, developer's choice.
- Always prefer the developer's answer over auto-detection if they conflict.
- This skill is idempotent — safe to re-run. Re-running overwrites the conventions file with fresh results.
