#!/usr/bin/env bash
#
# frd-skills installer
#
# Creates symlinks from this repo into ~/.config/opencode/ (and optionally ~/.claude/)
# so skills and commands are available globally.
#
# Non-destructive: backs up existing files/dirs before symlinking.
# Idempotent: safe to run multiple times.
#

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

info()  { echo -e "${GREEN}[OK]${NC} $*"; }
warn()  { echo -e "${YELLOW}[WARN]${NC} $*"; }
error() { echo -e "${RED}[ERROR]${NC} $*" >&2; }

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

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

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

backup_if_exists() {
    local target="$1"
    if [ -e "$target" ] && [ ! -L "$target" ]; then
        local backup="${target}.bak.$(date +%Y%m%d%H%M%S)"
        warn "Backing up existing $target -> $backup"
        mv "$target" "$backup"
    elif [ -L "$target" ]; then
        # Remove existing symlink (we'll recreate it)
        rm "$target"
    fi
}

create_symlink() {
    local source="$1"
    local target="$2"

    backup_if_exists "$target"

    ln -s "$source" "$target"
    info "Linked: $target -> $source"
}

# ---------------------------------------------------------------------------
# Install
# ---------------------------------------------------------------------------

echo ""
echo "frd-skills installer"
echo "===================="
echo ""
echo "Source: $SCRIPT_DIR"
echo ""

# 1. Install skills to ~/.config/opencode/skills/
echo "--- Installing skills to OpenCode ---"
mkdir -p "${OPENCODE_CONFIG_DIR}/skills"

for skill in "${SKILL_NAMES[@]}"; do
    create_symlink \
        "${SCRIPT_DIR}/skills/${skill}" \
        "${OPENCODE_CONFIG_DIR}/skills/${skill}"
done
echo ""

# 2. Install commands to ~/.config/opencode/commands/
echo "--- Installing commands to OpenCode ---"
mkdir -p "${OPENCODE_CONFIG_DIR}/commands"

for cmd in "${COMMAND_NAMES[@]}"; do
    create_symlink \
        "${SCRIPT_DIR}/commands/${cmd}.md" \
        "${OPENCODE_CONFIG_DIR}/commands/${cmd}.md"
done
echo ""

# 3. Optionally install to ~/.claude/skills/ for Claude Code compatibility
read -rp "Also install skills for Claude Code compatibility (~/.claude/skills/)? [y/N] " claude_answer
if [[ "${claude_answer,,}" == "y" ]]; then
    echo ""
    echo "--- Installing skills for Claude Code ---"
    mkdir -p "${CLAUDE_CONFIG_DIR}/skills"

    for skill in "${SKILL_NAMES[@]}"; do
        create_symlink \
            "${SCRIPT_DIR}/skills/${skill}" \
            "${CLAUDE_CONFIG_DIR}/skills/${skill}"
    done
    echo ""
fi

# 4. Install Python dependencies
echo "--- Installing Python dependencies ---"
if command -v python3 &>/dev/null; then
    pip3 install -r "${SCRIPT_DIR}/tools/requirements.txt" --quiet 2>/dev/null \
        && info "Python dependencies installed" \
        || warn "Failed to install Python deps. Run manually: pip3 install -r ${SCRIPT_DIR}/tools/requirements.txt"
else
    warn "python3 not found. Install Python 3 and run: pip3 install -r ${SCRIPT_DIR}/tools/requirements.txt"
fi

# 5. Make tools executable
chmod +x "${SCRIPT_DIR}/tools/frd-jira.py"
info "Made frd-jira.py executable"

echo ""
echo "===================="
echo -e "${GREEN}Installation complete!${NC}"
echo ""
echo "Available commands in OpenCode:"
echo "  /frd-create         - Create a new Feature Requirements Document"
echo "  /frd-generate-work  - Generate Jira work breakdown from an FRD"
echo "  /frd-execute        - Implement code for each story"
echo "  /frd-change         - Change an FRD and cascade to Jira"
echo "  /frd-status         - Show FRD status dashboard"
echo "  /frd-discover       - Discover repo conventions and tooling"
echo "  /frd-review         - Review code changes with expert personas"
echo ""
echo "Set Jira credentials (for Jira integration):"
echo "  export JIRA_URL=https://yoursite.atlassian.net"
echo "  export JIRA_USER=your-email@example.com"
echo "  export JIRA_API_TOKEN=your-api-token"
echo ""
echo "To uninstall: ./uninstall.sh"
echo ""
