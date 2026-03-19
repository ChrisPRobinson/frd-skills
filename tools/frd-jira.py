#!/usr/bin/env python3
"""
frd-jira: CLI tool for managing Jira issues from FRD plans.

Commands:
    create  - Create all issues from a Jira plan JSON file
    sync    - Synchronize Jira issues with an updated plan
    status  - Show current status of all Jira issues in a plan
    wontfix - Transition issues to "Won't Fix" with a reason (issues are NEVER deleted)

Requires:
    pip install jira

Environment variables:
    JIRA_URL       - Jira instance URL (e.g., https://yoursite.atlassian.net)
    JIRA_USER      - Jira user email
    JIRA_API_TOKEN - Jira API token
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

try:
    from jira import JIRA
except ImportError:
    print("Error: 'jira' package not installed. Run: pip install jira", file=sys.stderr)
    sys.exit(1)


def get_jira_client():
    """Create and return an authenticated Jira client."""
    url = os.environ.get("JIRA_URL")
    user = os.environ.get("JIRA_USER")
    token = os.environ.get("JIRA_API_TOKEN")

    missing = []
    if not url:
        missing.append("JIRA_URL")
    if not user:
        missing.append("JIRA_USER")
    if not token:
        missing.append("JIRA_API_TOKEN")

    if missing:
        print(
            f"Error: Missing environment variables: {', '.join(missing)}",
            file=sys.stderr,
        )
        print("\nSet them with:", file=sys.stderr)
        print("  export JIRA_URL=https://yoursite.atlassian.net", file=sys.stderr)
        print("  export JIRA_USER=your-email@example.com", file=sys.stderr)
        print("  export JIRA_API_TOKEN=your-api-token", file=sys.stderr)
        sys.exit(1)

    return JIRA(server=url, basic_auth=(user, token))


def load_plan(plan_path):
    """Load and validate a Jira plan JSON file."""
    path = Path(plan_path)
    if not path.exists():
        print(f"Error: Plan file not found: {plan_path}", file=sys.stderr)
        sys.exit(1)

    with open(path) as f:
        plan = json.load(f)

    required_keys = ["frd_id", "project_key", "epic", "stories"]
    for key in required_keys:
        if key not in plan:
            print(f"Error: Plan missing required key: {key}", file=sys.stderr)
            sys.exit(1)

    return plan


def save_plan(plan, plan_path):
    """Save the plan JSON back to disk."""
    with open(plan_path, "w") as f:
        json.dump(plan, f, indent=2, default=str)


# ---------------------------------------------------------------------------
# CREATE command
# ---------------------------------------------------------------------------


def cmd_create(args):
    """Create all Jira issues from a plan file."""
    plan = load_plan(args.plan)

    if plan.get("executed_at") and not args.force:
        print(
            f"Error: Plan was already executed at {plan['executed_at']}",
            file=sys.stderr,
        )
        print(
            "Use --force to re-execute (will create duplicate issues)", file=sys.stderr
        )
        sys.exit(1)

    jira = get_jira_client()
    project_key = plan["project_key"]
    results = {"epic": None, "stories": [], "errors": []}

    # 1. Create the Epic
    print(f"Creating epic in {project_key}...")
    try:
        epic_fields = {
            "project": {"key": project_key},
            "summary": plan["epic"]["summary"],
            "description": plan["epic"].get("description", ""),
            "issuetype": {"name": "Epic"},
        }
        if plan["epic"].get("labels"):
            epic_fields["labels"] = plan["epic"]["labels"]
        if plan["epic"].get("priority"):
            epic_fields["priority"] = {"name": plan["epic"]["priority"]}
        if plan["epic"].get("due_date"):
            epic_fields["duedate"] = plan["epic"]["due_date"]

        epic = jira.create_issue(fields=epic_fields)
        plan["epic"]["issue_key"] = epic.key
        plan["epic"]["issue_url"] = f"{os.environ['JIRA_URL']}/browse/{epic.key}"
        results["epic"] = epic.key
        print(f"  Created epic: {epic.key}")
    except Exception as e:
        error_msg = f"Failed to create epic: {e}"
        print(f"  ERROR: {error_msg}", file=sys.stderr)
        results["errors"].append(error_msg)
        # Can't continue without the epic
        print(json.dumps(results, indent=2))
        sys.exit(1)

    # 2. Create Stories (in parallel batches)
    print(f"Creating {len(plan['stories'])} stories...")

    def create_story(story):
        fields = {
            "project": {"key": project_key},
            "summary": story["summary"],
            "description": story.get("description", ""),
            "issuetype": {"name": "Story"},
        }
        if story.get("priority"):
            fields["priority"] = {"name": story["priority"]}
        if story.get("story_points"):
            # Story points field varies by Jira instance; try common ones
            try:
                fields["story_points"] = story["story_points"]
            except Exception:
                pass
        if story.get("labels"):
            fields["labels"] = story["labels"]

        issue = jira.create_issue(fields=fields)

        # Link to epic
        try:
            jira.add_issues_to_epic(epic.id, [issue.key])
        except Exception:
            # Fallback: try issue link
            try:
                jira.create_issue_link("Epic-Story Link", epic.key, issue.key)
            except Exception:
                pass

        return issue

    max_workers = min(5, len(plan["stories"]))
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_story = {}
        for i, story in enumerate(plan["stories"]):
            future = executor.submit(create_story, story)
            future_to_story[future] = (i, story)

        for future in as_completed(future_to_story):
            idx, story = future_to_story[future]
            try:
                issue = future.result()
                plan["stories"][idx]["issue_key"] = issue.key
                plan["stories"][idx]["issue_url"] = (
                    f"{os.environ['JIRA_URL']}/browse/{issue.key}"
                )
                results["stories"].append(
                    {"key": issue.key, "summary": story["summary"]}
                )
                print(f"  Created story: {issue.key} - {story['summary']}")
            except Exception as e:
                error_msg = f"Failed to create story '{story['summary']}': {e}"
                print(f"  ERROR: {error_msg}", file=sys.stderr)
                results["errors"].append(error_msg)

    # 3. Create Sub-tasks (in parallel batches)
    subtask_count = 0
    for story in plan["stories"]:
        if not story.get("subtasks") or not story.get("issue_key"):
            continue

        parent_key = story["issue_key"]
        print(f"Creating {len(story['subtasks'])} sub-tasks for {parent_key}...")

        def create_subtask(subtask, parent):
            fields = {
                "project": {"key": project_key},
                "summary": subtask["summary"],
                "description": subtask.get("description", ""),
                "issuetype": {"name": "Sub-task"},
                "parent": {"key": parent},
            }
            return jira.create_issue(fields=fields)

        with ThreadPoolExecutor(max_workers=3) as executor:
            future_to_subtask = {}
            for j, subtask in enumerate(story["subtasks"]):
                future = executor.submit(create_subtask, subtask, parent_key)
                future_to_subtask[future] = (j, subtask)

            for future in as_completed(future_to_subtask):
                j, subtask = future_to_subtask[future]
                try:
                    issue = future.result()
                    story["subtasks"][j]["issue_key"] = issue.key
                    subtask_count += 1
                    print(f"    Created sub-task: {issue.key} - {subtask['summary']}")
                except Exception as e:
                    error_msg = f"Failed to create sub-task '{subtask['summary']}': {e}"
                    print(f"    ERROR: {error_msg}", file=sys.stderr)
                    results["errors"].append(error_msg)

    # 4. Save results
    plan["executed_at"] = datetime.now(timezone.utc).isoformat()
    save_plan(plan, args.plan)

    # 5. Summary
    print(f"\n{'=' * 50}")
    print(f"Execution complete!")
    print(f"  Epic: {results['epic']}")
    print(f"  Stories created: {len(results['stories'])}")
    print(f"  Sub-tasks created: {subtask_count}")
    if results["errors"]:
        print(f"  Errors: {len(results['errors'])}")
        for err in results["errors"]:
            print(f"    - {err}")
    print(f"\nPlan updated: {args.plan}")

    # Output JSON results to stdout for programmatic use
    if args.json:
        print(json.dumps(results, indent=2))


# ---------------------------------------------------------------------------
# STATUS command
# ---------------------------------------------------------------------------


def cmd_status(args):
    """Show current Jira status of all issues in a plan."""
    plan = load_plan(args.plan)

    if not plan.get("executed_at"):
        print(f"Plan has not been executed yet (no issues created).")
        print(f"FRD: {plan['frd_id']}")
        print(f"Stories planned: {len(plan['stories'])}")
        total_points = sum(s.get("story_points", 0) for s in plan["stories"])
        print(f"Total story points: {total_points}")
        return

    jira = get_jira_client()
    epic_key = plan["epic"].get("issue_key", "N/A")

    print(f"FRD: {plan['frd_id']}")
    print(f"Epic: {epic_key}")
    print(f"Executed at: {plan['executed_at']}")
    print()

    status_counts = {}
    total_points = 0
    done_points = 0

    print(f"{'Key':<12} {'Status':<16} {'Points':<8} {'Summary'}")
    print("-" * 80)

    for story in plan["stories"]:
        key = story.get("issue_key")
        if not key:
            print(f"{'N/A':<12} {'NOT CREATED':<16} {'':<8} {story['summary']}")
            continue

        try:
            issue = jira.issue(key)
            status = str(issue.fields.status)
            points = story.get("story_points", 0)
            total_points += points

            if status.lower() in ("done", "closed", "resolved"):
                done_points += points

            status_counts[status] = status_counts.get(status, 0) + 1
            print(f"{key:<12} {status:<16} {points:<8} {story['summary']}")

            # Show sub-tasks
            for subtask in story.get("subtasks", []):
                st_key = subtask.get("issue_key")
                if st_key:
                    try:
                        st_issue = jira.issue(st_key)
                        st_status = str(st_issue.fields.status)
                        print(
                            f"  {st_key:<10} {st_status:<16} {'':<8} {subtask['summary']}"
                        )
                    except Exception:
                        print(
                            f"  {st_key:<10} {'ERROR':<16} {'':<8} {subtask['summary']}"
                        )

        except Exception as e:
            print(f"{key:<12} {'ERROR':<16} {'':<8} {story['summary']} ({e})")

    print()
    print(f"Status breakdown:")
    for status, count in sorted(status_counts.items()):
        print(f"  {status}: {count}")
    if total_points > 0:
        pct = int((done_points / total_points) * 100)
        print(f"\nProgress: {done_points}/{total_points} story points ({pct}%)")

    if args.json:
        print(
            json.dumps(
                {
                    "frd_id": plan["frd_id"],
                    "epic_key": epic_key,
                    "status_counts": status_counts,
                    "total_points": total_points,
                    "done_points": done_points,
                },
                indent=2,
            )
        )


# ---------------------------------------------------------------------------
# SYNC command
# ---------------------------------------------------------------------------


def cmd_sync(args):
    """Synchronize Jira issues with an updated plan."""
    plan = load_plan(args.plan)

    if not plan.get("executed_at"):
        print(
            "Error: Plan has not been executed yet. Run 'create' first.",
            file=sys.stderr,
        )
        sys.exit(1)

    jira = get_jira_client() if not args.dry_run else None
    project_key = plan["project_key"]
    epic_key = plan["epic"].get("issue_key")

    actions = {"create": [], "update": [], "delete": []}

    for i, story in enumerate(plan["stories"]):
        action = story.get("action")
        if not action:
            continue

        if action == "create":
            actions["create"].append((i, story))
        elif action == "update":
            actions["update"].append((i, story))
        elif action == "delete":
            actions["delete"].append((i, story))

    if not any(actions.values()):
        print("No sync actions found in the plan. Nothing to do.")
        return

    print(f"Sync plan for {plan['frd_id']}:")
    print(f"  Create: {len(actions['create'])} stories")
    print(f"  Update: {len(actions['update'])} stories")
    print(f"  Won't Fix: {len(actions['delete'])} stories")

    if args.dry_run:
        print("\n[DRY RUN] No changes will be made.\n")
        for action_type, items in actions.items():
            if items:
                print(f"\n{action_type.upper()}:")
                for _, story in items:
                    key = story.get("issue_key", "NEW")
                    print(f"  {key}: {story['summary']}")
        return

    # Execute creates
    for i, story in actions["create"]:
        try:
            fields = {
                "project": {"key": project_key},
                "summary": story["summary"],
                "description": story.get("description", ""),
                "issuetype": {"name": "Story"},
            }
            if story.get("priority"):
                fields["priority"] = {"name": story["priority"]}
            if story.get("labels"):
                fields["labels"] = story["labels"]

            issue = jira.create_issue(fields=fields)
            if epic_key:
                try:
                    jira.add_issues_to_epic(epic_key, [issue.key])
                except Exception:
                    pass

            plan["stories"][i]["issue_key"] = issue.key
            plan["stories"][i]["issue_url"] = (
                f"{os.environ['JIRA_URL']}/browse/{issue.key}"
            )
            del plan["stories"][i]["action"]
            print(f"  Created: {issue.key} - {story['summary']}")
        except Exception as e:
            print(f"  ERROR creating '{story['summary']}': {e}", file=sys.stderr)

    # Execute updates
    for i, story in actions["update"]:
        key = story.get("issue_key")
        if not key:
            print(
                f"  SKIP update: no issue key for '{story['summary']}'", file=sys.stderr
            )
            continue
        try:
            update_fields = {}
            if "summary" in story:
                update_fields["summary"] = story["summary"]
            if "description" in story:
                update_fields["description"] = story["description"]
            if "priority" in story:
                update_fields["priority"] = {"name": story["priority"]}

            issue = jira.issue(key)
            issue.update(fields=update_fields)
            del plan["stories"][i]["action"]
            print(f"  Updated: {key} - {story['summary']}")
        except Exception as e:
            print(f"  ERROR updating {key}: {e}", file=sys.stderr)

    # Execute deletes (transition to Won't Fix -- issues are NEVER deleted)
    for i, story in actions["delete"]:
        key = story.get("issue_key")
        if not key:
            continue

        reason = story.get("wontfix_reason", "Removed during FRD sync")
        if transition_to_wontfix(jira, key, reason):
            plan["stories"][i]["action"] = "wontfixed"
        else:
            print(f"  ERROR: Could not transition {key} to Won't Fix", file=sys.stderr)

    # Save updated plan
    plan["last_synced_at"] = datetime.now(timezone.utc).isoformat()
    save_plan(plan, args.plan)
    print(f"\nPlan updated: {args.plan}")


# ---------------------------------------------------------------------------
# DELETE command
# ---------------------------------------------------------------------------


def transition_to_wontfix(jira, issue_key, reason):
    """Transition a single issue to Won't Fix / Won't Do with a reason comment.

    Tries common resolution transition names across Jira configurations.
    Adds a comment with the reason before transitioning.
    Returns True on success, False on failure.
    """
    try:
        issue = jira.issue(issue_key)
        transitions = jira.transitions(issue)

        # Look for Won't Fix / Won't Do transitions first, then fall back to
        # Done/Closed with resolution fields
        wontfix_names = (
            "won't fix",
            "wont fix",
            "won't do",
            "wont do",
            "reject",
            "rejected",
            "cancel",
            "cancelled",
            "canceled",
        )
        close_names = ("done", "close", "closed", "resolve", "resolved")

        target_transition = None
        for t in transitions:
            if t["name"].lower() in wontfix_names:
                target_transition = t
                break

        # Fall back to close/done transitions -- we'll set resolution via comment
        if not target_transition:
            for t in transitions:
                if t["name"].lower() in close_names:
                    target_transition = t
                    break

        if not target_transition:
            print(
                f"  WARN: No suitable transition found for {issue_key}. "
                f"Available: {[t['name'] for t in transitions]}",
                file=sys.stderr,
            )
            return False

        # Add reason as a comment BEFORE transitioning
        jira.add_comment(issue, f"Won't Fix — {reason}")

        # Try to set resolution to "Won't Fix" / "Won't Do" if the transition
        # supports a resolution field
        transition_fields = {}
        try:
            # Some Jira instances require resolution to be set during transition
            transition_fields["resolution"] = {"name": "Won't Do"}
        except Exception:
            pass

        try:
            jira.transition_issue(
                issue, target_transition["id"], fields=transition_fields
            )
        except Exception:
            # Retry without resolution field (some workflows don't allow it)
            jira.transition_issue(issue, target_transition["id"])

        print(f"  Won't Fix: {issue_key} (reason: {reason})")
        return True

    except Exception as e:
        print(f"  ERROR transitioning {issue_key}: {e}", file=sys.stderr)
        return False


def cmd_wontfix(args):
    """Transition all issues in a plan to Won't Fix with a reason.

    Jira issues are NEVER deleted. They are transitioned to Won't Fix / Won't Do
    with a required reason string added as a comment.
    """
    plan = load_plan(args.plan)

    if not plan.get("executed_at"):
        print(
            "Error: Plan has not been executed yet. Nothing to transition.",
            file=sys.stderr,
        )
        sys.exit(1)

    if not args.reason:
        print(
            "Error: --reason is required. Explain why these issues are being closed.",
            file=sys.stderr,
        )
        sys.exit(1)

    if not args.confirm:
        print(
            "WARNING: This will transition ALL issues to Won't Fix:",
            file=sys.stderr,
        )
        print(f"  Epic: {plan['epic'].get('issue_key', 'N/A')}", file=sys.stderr)
        print(f"  Stories: {len(plan['stories'])}", file=sys.stderr)
        print(f"  Reason: {args.reason}", file=sys.stderr)
        print(f"\nRe-run with --confirm to proceed.", file=sys.stderr)
        sys.exit(1)

    jira = get_jira_client()
    transitioned = 0
    errors = 0

    all_keys = []
    # Collect all issue keys (sub-tasks first, then stories, then epic)
    for story in plan["stories"]:
        for subtask in story.get("subtasks", []):
            if subtask.get("issue_key"):
                all_keys.append(subtask["issue_key"])
        if story.get("issue_key"):
            all_keys.append(story["issue_key"])
    if plan["epic"].get("issue_key"):
        all_keys.append(plan["epic"]["issue_key"])

    for key in all_keys:
        if transition_to_wontfix(jira, key, args.reason):
            transitioned += 1
        else:
            errors += 1

    print(f"\nWon't Fix: {transitioned} | Errors: {errors}")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(
        description="FRD Jira CLI - Manage Jira issues from FRD plans",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # create
    p_create = subparsers.add_parser("create", help="Create all issues from a plan")
    p_create.add_argument("--plan", required=True, help="Path to Jira plan JSON file")
    p_create.add_argument("--force", action="store_true", help="Force re-execution")
    p_create.add_argument("--json", action="store_true", help="Output results as JSON")
    p_create.set_defaults(func=cmd_create)

    # status
    p_status = subparsers.add_parser("status", help="Show issue status from a plan")
    p_status.add_argument("--plan", required=True, help="Path to Jira plan JSON file")
    p_status.add_argument("--json", action="store_true", help="Output as JSON")
    p_status.set_defaults(func=cmd_status)

    # sync
    p_sync = subparsers.add_parser("sync", help="Sync Jira issues with updated plan")
    p_sync.add_argument("--plan", required=True, help="Path to Jira plan JSON file")
    p_sync.add_argument("--dry-run", action="store_true", help="Preview changes only")
    p_sync.set_defaults(func=cmd_sync)

    # wontfix
    p_wontfix = subparsers.add_parser(
        "wontfix", help="Transition all issues to Won't Fix (issues are NEVER deleted)"
    )
    p_wontfix.add_argument("--plan", required=True, help="Path to Jira plan JSON file")
    p_wontfix.add_argument(
        "--reason", required=True, help="Why these issues are being closed (required)"
    )
    p_wontfix.add_argument(
        "--confirm", action="store_true", help="Confirm the transition"
    )
    p_wontfix.set_defaults(func=cmd_wontfix)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
