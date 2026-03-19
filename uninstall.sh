#!/usr/bin/env bash
#
# frd-skills uninstaller
#
# Removes symlinks created by install.sh. Only removes symlinks that point
# back to this repo -- never deletes files that don't belong to frd-skills.
#

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

info()  { echo -e "${GREEN}[OK]${NC} $*"; }
warn()  { echo -e "${YELLOW}[SKIP]${NC} $*"; }

OPENCODE_CONFIG_DIR="${HOME}/.config/opencode"
CLAUDE_CONFIG_DIR="${HOME}/.claude"

SKILL_NAMES=(
    "frd-create"
    "frd-generate-work"
    "frd-execute"
    "frd-change"
    "frd-status"
    "frd-discover"
    "frd-review"
    "expert-review"
    "go-expert"
    "ruby-expert"
    "python-expert"
    "bash-expert"
    "terraform-expert"
    "distributed-systems-expert"
    "db-engineer-expert"
    "security-expert"
    "api-design-expert"
)

COMMAND_NAMES=(
    "frd-create"
    "frd-generate-work"
    "frd-execute"
    "frd-change"
    "frd-status"
    "frd-discover"
    "frd-review"
)

safe_remove_symlink() {
    local target="$1"

    if [ -L "$target" ]; then
        local link_target
        link_target="$(readlink "$target")"
        # Only remove if it points into our repo
        if [[ "$link_target" == "${SCRIPT_DIR}"* ]]; then
            rm "$target"
            info "Removed: $target"
        else
            warn "Skipping $target (points to $link_target, not this repo)"
        fi
    elif [ -e "$target" ]; then
        warn "Skipping $target (not a symlink, won't touch it)"
    fi
}

echo ""
echo "frd-skills uninstaller"
echo "======================"
echo ""

# 1. Remove OpenCode skills
echo "--- Removing OpenCode skills ---"
for skill in "${SKILL_NAMES[@]}"; do
    safe_remove_symlink "${OPENCODE_CONFIG_DIR}/skills/${skill}"
done
echo ""

# 2. Remove OpenCode commands
echo "--- Removing OpenCode commands ---"
for cmd in "${COMMAND_NAMES[@]}"; do
    safe_remove_symlink "${OPENCODE_CONFIG_DIR}/commands/${cmd}.md"
done
echo ""

# 3. Remove Claude Code skills
echo "--- Removing Claude Code skills ---"
for skill in "${SKILL_NAMES[@]}"; do
    safe_remove_symlink "${CLAUDE_CONFIG_DIR}/skills/${skill}"
done
echo ""

# 4. Restore backups if they exist
echo "--- Checking for backups ---"
for dir in "${OPENCODE_CONFIG_DIR}/skills" "${OPENCODE_CONFIG_DIR}/commands" "${CLAUDE_CONFIG_DIR}/skills"; do
    if [ -d "$dir" ]; then
        for backup in "$dir"/*.bak.*; do
            if [ -e "$backup" ]; then
                original="${backup%.bak.*}"
                if [ ! -e "$original" ]; then
                    mv "$backup" "$original"
                    info "Restored backup: $backup -> $original"
                else
                    warn "Backup exists but original also exists: $backup"
                fi
            fi
        done
    fi
done

echo ""
echo "======================"
echo -e "${GREEN}Uninstall complete!${NC}"
echo ""
echo "Note: Python dependencies (jira) were NOT removed."
echo "To remove: pip3 uninstall jira"
echo ""
