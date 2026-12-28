#!/usr/bin/env bash
# Hands-free loop: the ceo decides after each step whether to run rounds,
# wait, or stop. Usage: bash run.sh [max_steps]   (default 30)
# Stop it yourself with Ctrl-C, or kill the run.sh process.
set -euo pipefail
cd "$(dirname "$0")"
MAX=${1:-30}

for step in $(seq 1 "$MAX"); do
  echo "== $(date '+%F %T') step $step/$MAX: asking the ceo"
  out=$(bash ceo.sh)
  d=$(printf '%s\n' "$out" | grep -oE 'DECISION: (run [0-9]+|wait [0-9]+|stop)' | tail -1 || true)
  echo "   $d"
  case "$d" in
    "DECISION: run "*)
      n=${d##* }; [ "$n" -lt 1 ] && n=1; [ "$n" -gt 3 ] && n=3
      bash talk.sh "$n" ;;
    "DECISION: wait "*)
      s=${d##* }; [ "$s" -lt 600 ] && s=600; [ "$s" -gt 7200 ] && s=7200
      echo "   sleeping ${s}s"; sleep "$s" ;;
    "DECISION: stop")
      echo "The ceo stopped the loop. See ceo-log.md."; exit 0 ;;
    *)
      echo "No DECISION line from the ceo; stopping. See ceo-log.md."; exit 1 ;;
  esac
done
echo "Reached $MAX steps. Run bash run.sh again to continue."
