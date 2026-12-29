#!/bin/sh
# Hand a wish from a ticket system to the project (recipe 2, part 1).
#
# usage: submit-wish.sh PROJECT_DIR "<text>" [--areas fees,members] [--kind feature|note] [--source ticketsystem]
# env:   SDD_AMBER  the sdd-amber command (default: sdd-amber)
# prints: "submitted <ref>" and "note <file name>"; the file name is what follow-feature.sh looks for
# exit:  0 submitted, 1 refused by sdd-amber (the error is printed), 2 cannot run
set -eu
SDD_AMBER=${SDD_AMBER:-sdd-amber}
[ $# -ge 2 ] || { echo "usage: $0 PROJECT_DIR \"<text>\" [--areas a,b] [--kind feature|note] [--source name]" >&2; exit 2; }
project=$1; text=$2; shift 2
areas=""; kind=feature; source=ticketsystem
while [ $# -gt 0 ]; do
  case $1 in
    --areas) areas=$2; shift 2 ;;
    --kind) kind=$2; shift 2 ;;
    --source) source=$2; shift 2 ;;
    *) echo "unknown argument $1" >&2; exit 2 ;;
  esac
done
set -- --text "$text" --kind "$kind" --source "$source"
[ -z "$areas" ] || set -- "$@" --areas "$areas"

rc=0
out=$($SDD_AMBER -C "$project" inbox add "$@" --json) || rc=$?
if [ "$rc" -ne 0 ]; then
  echo "refused: $(printf '%s' "$out" | jq -r '.error.message' | tr -d '\r')"
  exit 1
fi
ref=$(printf '%s' "$out" | jq -r '.note.ref' | tr -d '\r')
echo "submitted $ref"
echo "note ${ref##*/}"
