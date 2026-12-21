#!/bin/sh
# Show the open questions to a person and write the answers back (recipe 3).
#
# usage: answer-questions.sh PROJECT_DIR                    list the open questions
#        answer-questions.sh PROJECT_DIR --all              list every question, answered ones too
#        answer-questions.sh PROJECT_DIR --answers FILE     write the answers of FILE (format of answers-resolve)
# env:   SDD_AMBER  the sdd-amber command (default: sdd-amber)
# FILE example: {"schema": "sdd-amber/answers-resolve", "schemaVersion": 1,
#                "answers": [{"question": "Q1", "keys": ["b"]}, {"question": "Q3", "text": "..."}]}
# Each answer holds one of: keys (list of option keys, several for multi-select), none, text, other,
# skip, drop. Texts must be single-line.
# exit:  listing: 10 when questions wait for a person, 0 when not; answering: 0 written, 1 refused, 2 cannot run
set -eu
SDD_AMBER=${SDD_AMBER:-sdd-amber}
[ $# -ge 1 ] || { echo "usage: $0 PROJECT_DIR [--all | --answers FILE]" >&2; exit 2; }
project=$1; shift
all=0; answers=""
while [ $# -gt 0 ]; do
  case $1 in
    --all) all=1; shift ;;
    --answers) answers=$2; shift 2 ;;
    *) echo "unknown argument $1" >&2; exit 2 ;;
  esac
done

if [ -n "$answers" ]; then
  tmp=$(mktemp)
  trap 'rm -f "$tmp"' EXIT
  # one argument per line: Q1 / --select / b ...
  jq -r '.answers[] | .question as $q |
    if has("keys") then ($q, "--select", (.keys | join(",")))
    elif .none == true then ($q, "--none")
    elif .skip == true then ($q, "--skip")
    elif .drop == true then ($q, "--drop")
    elif has("text") then ($q, "--text", (.text | gsub("\n"; " ")))
    elif has("other") then ($q, "--other", (.other | gsub("\n"; " ")))
    else error("no answer given for " + $q) end' "$answers" | tr -d '\r' > "$tmp"
  set --
  while IFS= read -r line; do set -- "$@" "$line"; done < "$tmp"
  rc=0
  out=$($SDD_AMBER -C "$project" inbox answer "$@" --json) || rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "refused: $(printf '%s' "$out" | jq -r '.error.message' | tr -d '\r')"
    [ "$rc" -eq 1 ] && exit 1 || exit 2
  fi
  echo "answered $(printf '%s' "$out" | jq '.questions | length' | tr -d '\r') question(s)"
fi

rc=0
doc=$($SDD_AMBER -C "$project" inbox status --json) || rc=$?
case $rc in 0|10|11) ;; *) echo "cannot read the inbox: $doc"; exit 2 ;; esac
if [ -n "$answers" ]; then
  printf '%s' "$doc" | jq -r '"state=\(.state) unanswered=\(.counts.questionsUnanswered)"' | tr -d '\r'
  exit 0
fi
printf '%s' "$doc" | jq -r --argjson all "$all" '
  .questions[] | select($all == 1 or (.answerState != "answered" and .answerState != "skipped")) |
  "\(.id) [\(.area)] \(.select): \(.title)",
  (. as $q | .options[] | .key as $k | "   \($k)) \(.label)" + (if ($q.suggested | index($k)) != null then " (suggested)" else "" end)),
  (if .answer != null then "   answer: \(.answer | tojson)" else empty end)' | tr -d '\r'
[ "$(printf '%s' "$doc" | jq -r '.state' | tr -d '\r')" = "needs-user" ] && exit 10
exit 0
