#!/bin/sh
# Keep a project moving: read nextAction, act on it, repeat (recipe 1).
#
# usage: poll-next-action.sh PROJECT_DIR [--max-iterations N] [--interval SECONDS] [--dry-run] [--implement]
# env:   SDD_AMBER  the sdd-amber command (default: sdd-amber), may hold several words
#        CLAUDE     the claude command (default: claude)
# exit:  0 nothing left to do (or --dry-run printed the next step)
#        10 a human has to act   3 --max-iterations reached   1 a headless run failed
#        2 cannot run (no blueprint, bad arguments)
set -eu
SDD_AMBER=${SDD_AMBER:-sdd-amber}
CLAUDE=${CLAUDE:-claude}
ALLOWED='Bash(sdd-amber *),Edit,Write,Read,Glob,Grep,Agent'

[ $# -ge 1 ] || { echo "usage: $0 PROJECT_DIR [--max-iterations N] [--interval S] [--dry-run] [--implement]" >&2; exit 2; }
project=$1; shift
max=10; interval=30; dry=0; implement=0
while [ $# -gt 0 ]; do
  case $1 in
    --max-iterations) max=$2; shift 2 ;;
    --interval) interval=$2; shift 2 ;;
    --dry-run) dry=1; shift ;;
    --implement) implement=1; shift ;;
    *) echo "unknown argument $1" >&2; exit 2 ;;
  esac
done

i=1
while [ "$i" -le "$max" ]; do
  # SDD_AMBER is split into words on purpose (it may be "python -m sdd_amber")
  doc=$($SDD_AMBER -C "$project" status --json) || { echo "cannot read the status: $doc"; exit 2; }
  what=$(printf '%s' "$doc" | jq -r '.nextAction.what' | tr -d '\r')
  command=$(printf '%s' "$doc" | jq -r '.nextAction.command // ""' | tr -d '\r')
  hint=$(printf '%s' "$doc" | jq -r '.nextAction.hint // ""' | tr -d '\r')
  case $what in
    none) echo "[$i] nextAction=none: nothing to do"; exit 0 ;;
    answer-questions|fix-blocked|fix-validation|run-migrate|update-plugin|trust-commands)
      echo "[$i] nextAction=$what: a human is needed: $hint"; exit 10 ;;
    run-implement)
      if [ "$implement" -eq 0 ]; then echo "[$i] nextAction=$what: a human is needed: $hint"; exit 10; fi ;;
  esac
  if [ "$what" = "resume-run" ] && [ "$(printf '%s' "$doc" | jq -r '.runs[0].state' | tr -d '\r')" = "running" ]; then
    echo "[$i] nextAction=$what: a run is in progress, waiting"
    [ "$i" -ge "$max" ] || sleep "$interval"
    i=$((i + 1))
    continue
  fi
  if [ "$dry" -eq 1 ]; then
    echo "[$i] nextAction=$what: would run: $CLAUDE -p $command --output-format json --permission-mode dontAsk --allowedTools '$ALLOWED'"
    exit 0
  fi
  echo "[$i] nextAction=$what: running $command"
  reply=$(cd "$project" && CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0 $CLAUDE -p "$command" --output-format json \
    --permission-mode dontAsk --allowedTools "$ALLOWED") || reply='{"is_error":true,"result":"claude exited with an error"}'
  if [ "$(printf '%s' "$reply" | jq -r '.is_error | tostring')" != "false" ]; then
    echo "[$i] the headless run failed: $(printf '%s' "$reply" | jq -r '.result // "no output"' | cut -c1-300)"
    exit 1
  fi
  skill=${command##*:}
  last="$project/.amber/.state/last-run/$skill.json"
  if [ -f "$last" ]; then
    echo "[$i] $skill finished: $(jq -r '.result + " - " + .summary' "$last" | tr -d '\r')"
  fi
  sleep "$interval"
  i=$((i + 1))
done
echo "iteration limit reached"
exit 3
