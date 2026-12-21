#!/bin/sh
# CI gate: fail when the blueprint is invalid or a feature is not done (recipe 5).
#
# usage: ci-gate.sh PROJECT_DIR
# env:   SDD_AMBER  the sdd-amber command (default: sdd-amber)
# exit:  0 valid and every feature done, 1 validation errors, 4 features not done, 2 cannot run
set -eu
SDD_AMBER=${SDD_AMBER:-sdd-amber}
[ $# -eq 1 ] || { echo "usage: $0 PROJECT_DIR" >&2; exit 2; }
project=$1

rc=0
doc=$($SDD_AMBER -C "$project" validate --json) || rc=$?
case $rc in 0|1) ;; *) echo "validate could not run"; exit 2 ;; esac
printf '%s' "$doc" | jq -r '"validate: \(.result) (\(.counts.errors) errors, \(.counts.warnings) warnings)",
  (.errors[] | "  error \(.code): \(.message)")' | tr -d '\r'
[ "$rc" -eq 0 ] || exit 1

audit=$($SDD_AMBER -C "$project" audit status --json --open) || { echo "audit status could not run"; exit 2; }
n=$(printf '%s' "$audit" | jq '.features | length' | tr -d '\r')
if [ "$n" -gt 0 ]; then
  echo "features: $n not done"
  printf '%s' "$audit" | jq -r '.features[] | "  \(.event) \"\(.title)\" (\(.status))"' | tr -d '\r'
  exit 4
fi
echo "features: all done"
