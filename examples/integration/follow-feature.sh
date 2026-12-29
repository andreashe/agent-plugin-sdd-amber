#!/bin/sh
# Follow a wish or a feature to "done" through the audit index (recipe 2, part 2).
#
# usage: follow-feature.sh PROJECT_DIR (--event E00002 | --note <inbox file name>) [--max-polls N] [--interval SECONDS]
# env:   SDD_AMBER  the sdd-amber command (default: sdd-amber)
# A note shows up in the audit index once /sdd-amber:resolve has turned it into a feature event: the
# event lists the archived note under "sources".
# exit:  0 done, 3 not done after --max-polls, 4 dropped, 2 cannot run
set -eu
SDD_AMBER=${SDD_AMBER:-sdd-amber}
[ $# -ge 3 ] || { echo "usage: $0 PROJECT_DIR (--event ID | --note NAME) [--max-polls N] [--interval S]" >&2; exit 2; }
project=$1; shift
event=""; note=""; max=20; interval=60
while [ $# -gt 0 ]; do
  case $1 in
    --event) event=$2; shift 2 ;;
    --note) note=$2; shift 2 ;;
    --max-polls) max=$2; shift 2 ;;
    --interval) interval=$2; shift 2 ;;
    *) echo "unknown argument $1" >&2; exit 2 ;;
  esac
done
[ -n "$event$note" ] || { echo "give --event or --note" >&2; exit 2; }

poll=1
while [ "$poll" -le "$max" ]; do
  doc=$($SDD_AMBER -C "$project" audit status --json) || { echo "cannot read the audit status: $doc"; exit 2; }
  line=$(printf '%s' "$doc" | jq -r --arg e "$event" --arg n "$note" '
    [ .features[] | select(.event == $e or ($n != "" and any(.sources[]; (.path | split("/") | last) == $n))) ]
    | if length == 0 then "none"
      else .[-1] | "\(.status)\t\(.event)\t\(.title)\t" + ([.requirements[] | "\(.id | split(".")[1]) \(.status)"] | join(", "))
      end' | tr -d '\r')
  if [ "$line" = "none" ]; then
    echo "poll $poll/$max: not processed yet: ${event:-$note}"
  else
    status=$(printf '%s' "$line" | cut -f1); ev=$(printf '%s' "$line" | cut -f2)
    title=$(printf '%s' "$line" | cut -f3); reqs=$(printf '%s' "$line" | cut -f4)
    echo "poll $poll/$max: $ev \"$title\" status=$status requirements: $reqs"
    [ "$status" != "done" ] || exit 0
    [ "$status" != "dropped" ] || exit 4
  fi
  [ "$poll" -ge "$max" ] || sleep "$interval"
  poll=$((poll + 1))
done
exit 3
