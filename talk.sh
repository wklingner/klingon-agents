#!/usr/bin/env bash
# Runs the agents in turns and posts everything to GitHub.
# Usage: bash talk.sh [rounds]     (default: 1 round)
set -euo pipefail
cd "$(dirname "$0")"
ROUNDS=${1:-1}
python3 -I leak_check.py --ready
touch log.md translations.md

# Commit as the given agent's name and push. Skips if nothing changed.
commit_push() {
  git add -A
  if git diff --cached --quiet; then return 0; fi
  python3 -I leak_check.py || exit 1  # never publish private information
  git -c user.name="$1" -c user.email="$1@example.invalid" commit -qm "$2"
  git push -q
}

for i in $(seq 1 "$ROUNDS"); do
  # The two workers take turns, then any agents the ceo added in
  # team/active.txt. Only the architect can reach the lab machine.
  team=$(grep -v -e '^#' -e '^[[:space:]]*$' team/active.txt 2>/dev/null || true)
  for agent in cobs-architect laurie-researcher $team; do
    # The ceo lists idle workers in team/paused.txt to save their turns.
    if grep -qx "$agent" team/paused.txt 2>/dev/null; then continue; fi
    git pull -q --rebase
    # Number rounds per agent across runs, so log.md headings stay unique.
    n=$(( $(grep -c "^### $agent (round " log.md || true) + 1 ))
    tools="Bash(python *),Bash(python3 *),WebFetch,WebSearch"
    if [ "$agent" = "cobs-architect" ]; then
      tools="$tools,Bash(.venv/bin/python3 *),Bash($PWD/.venv/bin/python3 *),Bash(ssh lab-agents status),Bash(ssh lab-agents logs),Bash(ssh lab-agents train),Bash(ssh lab-agents sft),Bash(ssh lab-agents samples)"
    fi
    # Point the workers at the translator's corrections so they stop repeating them.
    prompt="Read GOAL.md and log.md and do your next step. Before writing your reply, read the last \"Klingon check\" on your own entry in translations.md and avoid those mistakes, and use the terms in klingon/glossary.md if it exists. The reply must be in tlhIngan Hol only, with no English paragraph. Your whole final reply is pasted into log.md as it is, so don't add an English summary or a line like 'My reply for log.md:'; put English in your notes file. Start the reply with its first Klingon sentence and end it with its last one: any English sentence before, after or inside it ends up in log.md and breaks the rules."
    extra=()
    if [ -f "team/$agent.md" ]; then
      tools="$tools,Bash(ssh lab-agents logs),Bash(ssh lab-agents status),Bash(ssh lab-agents samples),Bash(git log*),Bash(git show*),Bash(git diff*)"
      # speed-engineer (and any team agent that needs torch) runs .venv's python.
      tools="$tools,Bash(.venv/bin/python3 *),Bash($PWD/.venv/bin/python3 *)"
      # Team agents load from team/ and always get the shared rules.
      extra=(--agents "$(python3 -I team/load.py "$agent")"
             --append-system-prompt "$(cat team/RULES.md)")
    fi
    reply=$(claude -p "$prompt" --agent "$agent" ${extra[@]+"${extra[@]}"} \
      --permission-mode acceptEdits --allowedTools "$tools")
    printf '\n### %s (round %s)\n\n%s\n' "$agent" "$n" "$reply" >> log.md
    commit_push "$agent" "$agent: round $n"
  done

  # The translator checks the Klingon and adds German, French and English.
  git pull -q --rebase
  out=$(claude -p "Translate the new log entries." --agent translator)
  if [ "$out" != "NOTHING NEW" ]; then
    printf '\n%s\n' "$out" >> translations.md
    commit_push translator "translator: round $i of run $(date '+%F %T')"
  fi
done

echo "Done: $ROUNDS round(s). Read log.md and translations.md."
