#!/bin/sh
# Configure a rebuild from a JSON file and prepare its target (recipe 6).
#
# usage: rebuild-from-json.sh PROJECT_DIR CONFIG.json [--scaffold]
# env:   SDD_AMBER  the sdd-amber command (default: sdd-amber)
# Writes .amber/rebuild.md (`rebuild config --from`). With --scaffold it also creates the target folder
# (`rebuild scaffold`), which is where "options.target" of CONFIG points: use a relative path next to the
# project, and run this against a copy while you are trying it out. The rebuild itself is a skill and is
# started by hand or headless in the target (see headless-skills.md); this script only prints the command.
# exit:  0 done, 1 refused by sdd-amber (the error is printed), 2 cannot run
set -eu
SDD_AMBER=${SDD_AMBER:-sdd-amber}
[ $# -ge 2 ] || { echo "usage: $0 PROJECT_DIR CONFIG.json [--scaffold]" >&2; exit 2; }
project=$1; config=$2; shift 2
scaffold=0
[ "${1:-}" != "--scaffold" ] || scaffold=1
config=$(cd "$(dirname "$config")" && pwd)/$(basename "$config")

rc=0
out=$($SDD_AMBER -C "$project" rebuild config --from "$config" --json) || rc=$?
if [ "$rc" -ne 0 ]; then
  echo "refused: $(printf '%s' "$out" | jq -r '.error.message' | tr -d '\r')"
  [ "$rc" -eq 1 ] && exit 1 || exit 2
fi
echo "rebuild.md written: $(printf '%s' "$out" | jq -r '.changed | join(", ")' | tr -d '\r')"
echo "preconditions: $(printf '%s' "$out" | jq -r '.preconditions.result' | tr -d '\r')"
echo "target: $(printf '%s' "$out" | jq -r '.options.target' | tr -d '\r')"
if [ "$scaffold" -eq 1 ]; then
  rc=0
  out=$($SDD_AMBER -C "$project" rebuild scaffold --json) || rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "refused: $(printf '%s' "$out" | jq -r '.error.message' | tr -d '\r')"
    [ "$rc" -eq 1 ] && exit 1 || exit 2
  fi
  target=$(printf '%s' "$out" | jq -r '.target' | tr -d '\r')
  echo "scaffolded: $target"
  echo "start: cd $target && claude -p \"/sdd-amber:rebuild\""
fi
