#!/bin/sh
# Move a blueprint into a new project and prepare a rebuild there (recipe 6).
#
# usage: rebuild-from-json.sh PROJECT_DIR NEW_DIR [ANSWERS.json]
# env:   SDD_AMBER  the sdd-amber command (default: sdd-amber)
# Export in PROJECT_DIR, blueprint in NEW_DIR, copy export -> import, import. Without ANSWERS.json (schema
# answers-rebuild-import) everything stays as it was. PROJECT_DIR only gets .amber/rebuild/export/. A NEW_DIR with
# rules of its own is refused. The rebuild itself is a skill; this script only prints how to start it.
# exit:  0 done, 1 refused by sdd-amber (the reason is printed), 2 cannot run
set -eu
SDD_AMBER=${SDD_AMBER:-sdd-amber}
[ $# -ge 2 ] || { echo "usage: $0 PROJECT_DIR NEW_DIR [ANSWERS.json]" >&2; exit 2; }
project=$1; target=$2; answers=${3:-}
[ -z "$answers" ] || answers=$(cd "$(dirname "$answers")" && pwd)/$(basename "$answers")

# runs sdd-amber, leaves its JSON in $out, ends the script when it refuses
amber() {
  rc=0
  out=$($SDD_AMBER -C "$@" --json) || rc=$?
  [ "$rc" -ne 0 ] || return 0
  printf '%s' "$out" | jq -r '"refused: " + (.error.message // .stop),
    ((.errors // [])[] | "  " + (.path // "") + ": " + .message)' | tr -d '\r'
  [ "$rc" -eq 1 ] && exit 1 || exit 2
}

amber "$project" rebuild export
echo "exported: $(printf '%s' "$out" | jq -r '.folder' | tr -d '\r')"
mkdir -p "$target"
amber "$target" init-blueprint
cp -R "$project/.amber/rebuild/export/." "$target/.amber/rebuild/import/"
if [ -n "$answers" ]; then
  amber "$target" rebuild import --answers "$answers"
else
  amber "$target" rebuild import
fi
rules=$(printf '%s' "$out" | jq -r '.toBuild' | tr -d '\r')
free=$(printf '%s' "$out" | jq -r '[.layers | to_entries[] | select(.value == "free") | .key] | join(", ")' | tr -d '\r')
echo "imported: $rules rules to build, free layers: ${free:-none}"
echo "start: cd $(cd "$target" && pwd) && claude -p \"/sdd-amber:rebuild\""
