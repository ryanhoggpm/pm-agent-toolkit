#!/bin/bash
# Skill usage tracker.
# Fires on PostToolUse when a skill is invoked; appends one tab-separated line
# (timestamp, skill, args) to .claude/logs/skill-usage.log. Fails silently,
# never interrupts the session.
#
# session-start.sh and post-compact.sh print this log back into Claude's
# context, so a skill's arguments are flattened to one line: no newline, tab or
# control character from them can start a line of its own.

LOG_FILE="${CLAUDE_PROJECT_DIR:-.}/.claude/logs/skill-usage.log"
mkdir -p "$(dirname "$LOG_FILE")" 2>/dev/null || exit 0

python3 -c '
import json, sys
from datetime import datetime, timezone

def flat(value, limit):
    text = "".join(c if c.isprintable() else " " for c in str(value))
    text = " ".join(text.split())
    return text[:limit] + "..." if len(text) > limit else text

try:
    data = json.load(sys.stdin)
    tool_input = data.get("tool_input", data)
    skill, args = tool_input.get("skill") or "unknown", tool_input.get("args") or ""
except Exception:
    skill, args = "unknown", ""
stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
print(stamp, flat(skill, 80), flat(args, 80), sep="\t")
' 2>/dev/null >> "$LOG_FILE"

exit 0
