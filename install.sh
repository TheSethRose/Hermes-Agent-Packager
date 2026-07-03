#!/usr/bin/env bash
set -euo pipefail

HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
DEST="$HERMES_HOME/skills/autonomous-ai-agents/package-agent"
mkdir -p "$DEST"
cp SKILL.md "$DEST/SKILL.md"
mkdir -p "$DEST/scripts"
cp scripts/package_agent.py "$DEST/scripts/package_agent.py"
chmod +x "$DEST/scripts/package_agent.py"
printf 'Installed package-agent skill to %s\n' "$DEST"
