# frd-skills

Agent skills for managing Feature Requirements Documents (FRDs) and Jira integration. Works with [OpenCode](https://opencode.ai) and Claude Code.

## What is an FRD?

A **Feature Requirements Document (FRD)** is a lightweight markdown document that captures what you're building and why — problem statement, goals, functional and non-functional requirements, acceptance criteria, services involved, and open questions. It's the single source of truth that drives Jira planning and code implementation through these skills.

## What's Included

### Workflow Skills

| Skill | Description |
|-------|-------------|
| `frd-create` | Create a new FRD with structured requirements, services & dependencies, and expert review |
| `frd-generate-work` | Generate a Jira work breakdown (epic with due date, PR-sized stories, sub-tasks) from an FRD and create issues |
| `frd-execute` | Implement code for each story via scoped subagents -- write code, test, expert review, create PRs |
| `frd-change` | Change an FRD and cascade updates to Jira plan/issues |
| `frd-status` | Dashboard showing FRD status, Jira progress, and action items |
| `frd-discover` | Discover repo conventions, commands, and tooling -- persists to `repo-conventions.json` |
| `frd-review` | Review code changes (branch diff or PR) using auto-detected expert personas |

### Expert Personas

Expert personas are auto-detected based on your project's language and domain. They run structured reviews before you ever see the output.

**Language experts** (selected by file extensions / project config):

| Skill | Triggers |
|-------|----------|
| `go-expert` | `.go` files, `go.mod` |
| `ruby-expert` | `.rb` files, `Gemfile` |
| `python-expert` | `.py` files, `pyproject.toml`, `requirements.txt` |
| `bash-expert` | `.sh` files, `Makefile` |
| `terraform-expert` | `.tf`, `.tfvars` files |

**Domain experts** (selected by the nature of changes):

| Skill | Triggers |
|-------|----------|
| `distributed-systems-expert` | Networking, message queues, microservices, gRPC |
| `db-engineer-expert` | Database migrations, queries, ORM models, schema changes |
| `security-expert` | Auth, encryption, secrets, input validation |
| `api-design-expert` | REST/GraphQL endpoints, API contracts, versioning |

The `expert-review` skill orchestrates all of this -- you don't need to invoke individual experts manually.

Projects can define additional custom expert personas in `CLAUDE.md`, `AGENTS.md`, or `.opencode/skills/`.

### Commands (slash commands in OpenCode TUI)

| Command | Description |
|---------|-------------|
| `/frd-create` | Create a new FRD |
| `/frd-generate-work` | Generate Jira work breakdown from an FRD |
| `/frd-execute` | Implement code for each story |
| `/frd-change` | Change an FRD and cascade to Jira |
| `/frd-status` | Show the status dashboard |
| `/frd-discover` | Discover repo conventions and tooling |
| `/frd-review` | Review code changes with expert personas |

### Tools

| Tool | Description |
|------|-------------|
| `frd-jira.py` | Python CLI for bulk Jira operations (create, sync, status, wontfix) |

## Install

```bash
git clone https://github.com/chrisprobinson/frd-skills.git
cd frd-skills
./install.sh
```

The installer:
- Symlinks all skills (workflow + expert personas) into `~/.config/opencode/skills/`
- Symlinks commands into `~/.config/opencode/commands/`
- Optionally symlinks skills into `~/.claude/skills/` for Claude Code
- Installs Python dependencies (`jira` library)
- **Never overwrites** existing files (backs them up with `.bak.*` suffix)

## Uninstall

```bash
cd frd-skills
./uninstall.sh
```

Only removes symlinks that point to this repo. Restores any backups that were created during install.

## Jira Setup

Set these environment variables for Jira integration:

```bash
export JIRA_URL=https://yoursite.atlassian.net
export JIRA_USER=your-email@example.com
export JIRA_API_TOKEN=your-api-token
```

Generate an API token at: https://id.atlassian.com/manage-profile/security/api-tokens

## Workflow

The typical flow is:

```
/frd-create "User authentication with OAuth"
    |
    v
./plans/frds/FRD-0001-user-authentication-with-oauth.md  (reviewed & created)
    |
    v
/frd-generate-work FRD-0001
    |
    v
./plans/frds/FRD-0001-jira-plan.json  (reviewed, approved, issues created in Jira)
    |
    v
/frd-execute FRD-0001
    |
    v
Code implemented per story (subagents -> expert review -> developer review -> PRs)
    |
    v
/frd-status                    /frd-change FRD-0001       /frd-review
(check progress)               (modify requirements,      (review any branch
                                sync Jira)                 or PR with experts)
```

### How Execution Works

When you run `/frd-execute`, the orchestrator:

1. Reads the plan and checks Jira status for each story
2. For each story, creates a feature branch and reads the Jira issue
3. Spawns a **scoped subagent** with only the context it needs:
   - Jira issue details (read by the orchestrator, passed in)
   - Project conventions (test/lint commands, coding patterns)
   - Relevant file paths (not the whole codebase)
   - Expert personas to use
4. The subagent implements the code, runs tests, and enters an expert self-review loop — fixing issues and re-reviewing until all expert checks pass
5. The orchestrator presents results to you for approval
6. On approval, creates a PR (never merges)

Subagents never see the full FRD, the full Jira plan, or other stories' details. This keeps them fast and focused.

### Expert Review

Every skill includes a built-in expert review loop:

1. The agent performs the work (creating FRD, generating plan, writing code)
2. Auto-detects which expert personas are relevant (language + domain)
3. Runs structured review checklists through each expert
4. Fixes issues found, re-reviews until all pass
5. Surfaces open questions that need your input
6. Presents a summary of what was reviewed and what was fixed

You always have final say. The agent surfaces questions rather than making silent assumptions.

### Key Rules

- **Issues are NEVER deleted** -- unwanted issues are transitioned to "Won't Fix" with a required reason
- **Stories must be PR-sized** -- every story and sub-task must represent a single, reviewable pull request
- **Only epics get due dates** -- stories and sub-tasks do not have due dates
- **No merging** -- only creates PRs, never merges
- **All tests must pass** -- locally, before any PR is created
- **No silent modifications** -- all changes are surfaced and confirmed
- **Jira sync is preview-first** -- `--dry-run` by default, you confirm before execution
- **Non-destructive install** -- backs up existing files, symlinks only
- **Clean uninstall** -- only removes what it created, restores backups

## Project Structure

```
frd-skills/
  skills/
    frd-create/SKILL.md                    # FRD creation skill
    frd-generate-work/SKILL.md             # Jira work breakdown skill
    frd-execute/SKILL.md                   # Code implementation skill
    frd-change/SKILL.md                    # FRD change + Jira sync skill
    frd-status/SKILL.md                    # Status dashboard skill
    frd-discover/SKILL.md                  # Repo discovery skill
    frd-review/SKILL.md                    # Standalone code review skill
    expert-review/SKILL.md                 # Review orchestrator
    go-expert/SKILL.md                     # Go language expert
    ruby-expert/SKILL.md                   # Ruby language expert
    python-expert/SKILL.md                 # Python language expert
    bash-expert/SKILL.md                   # Bash/shell expert
    terraform-expert/SKILL.md              # Terraform IaC expert
    distributed-systems-expert/SKILL.md    # Distributed systems expert
    db-engineer-expert/SKILL.md            # Database expert
    security-expert/SKILL.md               # Security expert
    api-design-expert/SKILL.md             # API design expert
  commands/
    frd-create.md                          # /frd-create command
    frd-generate-work.md                   # /frd-generate-work command
    frd-execute.md                         # /frd-execute command
    frd-change.md                          # /frd-change command
    frd-status.md                          # /frd-status command
    frd-discover.md                        # /frd-discover command
    frd-review.md                          # /frd-review command
  tools/
    frd-jira.py                            # Jira CLI tool
    requirements.txt                       # Python dependencies
  templates/
    frd-template.md                        # FRD markdown template
  install.sh                               # Non-destructive installer
  uninstall.sh                             # Clean uninstaller
```

## Requirements

- Python 3.8+
- [OpenCode](https://opencode.ai) or Claude Code
- Jira Cloud instance (for Jira features)

## License

MIT
