#!/usr/bin/env bash
# Runs the ceo agent once and commits its changes as ceo-bot.
# Usage: bash ceo.sh
# Walter approves destructive actions by adding a line to ceo-approvals.md.
set -euo pipefail
cd "$(dirname "$0")"
python3 -I leak_check.py --ready
touch ceo-log.md ceo-approvals.md
git pull -q --rebase

# Read-only git, lab status and logs, and file edits. No commit, push, rm,
# reset, or ssh stop: those are denied, so the ceo has to ask for them.
tools="Read,Glob,Grep,Edit,Write"
tools="$tools,Bash(git status*),Bash(git log*),Bash(git diff*),Bash(git show*)"
tools="$tools,Bash(ls *),Bash(ssh lab-agents status),Bash(ssh lab-agents logs),Bash(ssh lab-agents samples)"

reply=$(claude -p "Do your run. Today is $(date +%F)." --agent ceo \
  --permission-mode acceptEdits --allowedTools "$tools")
printf '\n%s\n' "$reply" >> ceo-log.md
printf '%s\n' "$reply"

git add -A
if ! git diff --cached --quiet; then
  python3 -I leak_check.py || exit 1  # never publish private information
  git -c user.name="ceo-bot" -c user.email="ceo-bot@example.invalid" \
    commit -qm "ceo-bot: admin run $(date +%F)" \
    -m "Added by the ceo bot (ceo.sh), not by Walter. See ceo-log.md."
  git push -q
fi
