#!/bin/sh
# Mirror the whole blueprint for a dashboard and refresh it when log.jsonl grows (recipe 4).
#
# usage: dashboard-mirror.sh PROJECT_DIR OUT_DIR [--max-polls N] [--interval SECONDS]
# env:   SDD_AMBER  the sdd-amber command (default: sdd-amber)
# Writes OUT_DIR/export.json (the output of `sdd-amber export --json`) on the first poll and after every
# poll that found new lines in .amber/.state/log.jsonl. The byte offset already read is kept in
# OUT_DIR/log.offset, so a second run only reports what happened since the first.
# exit:  0 done, 2 cannot run
set -eu
SDD_AMBER=${SDD_AMBER:-sdd-amber}
[ $# -ge 2 ] || { echo "usage: $0 PROJECT_DIR OUT_DIR [--max-polls N] [--interval S]" >&2; exit 2; }
project=$1; out=$2; shift 2
max=1; interval=10
while [ $# -gt 0 ]; do
  case $1 in
    --max-polls) max=$2; shift 2 ;;
    --interval) interval=$2; shift 2 ;;
    *) echo "unknown argument $1" >&2; exit 2 ;;
  esac
done
mkdir -p "$out"
log="$project/.amber/.state/log.jsonl"
first=0; offset=0
if [ -f "$out/log.offset" ]; then offset=$(cat "$out/log.offset"); else first=1; fi

do_export() {
  rc=0
  $SDD_AMBER -C "$project" export --json > "$out/export.json.tmp" || rc=$?
  if [ "$rc" -ne 0 ]; then echo "export failed: $(cat "$out/export.json.tmp")"; return 1; fi
  mv "$out/export.json.tmp" "$out/export.json"
  jq -r '"exported rules=\(.rules | length) decisions=\(.decisions | length) events=\(.events | length) questions=\(.questions | length)"' \
    "$out/export.json" | tr -d '\r'
}

poll=1
while [ "$poll" -le "$max" ]; do
  size=0
  [ ! -f "$log" ] || size=$(wc -c < "$log" | tr -d ' ')
  new=""
  if [ "$size" -lt "$offset" ]; then offset=0; first=1; fi   # rotated: start again
  if [ "$size" -gt "$offset" ]; then new=$(tail -c +$((offset + 1)) "$log" | tr -d '\r'); fi
  if [ "$first" -eq 1 ] || [ -n "$new" ]; then
    if [ -n "$new" ] && [ "$first" -eq 0 ]; then
      echo "poll $poll: $(printf '%s\n' "$new" | wc -l | tr -d ' ') new log line(s)"
      printf '%s\n' "$new" | jq -r '"change: \(.command) \(.changed | join(" "))"' | tr -d '\r'
    fi
    do_export || exit 2
  else
    echo "poll $poll: no change"
  fi
  first=0
  offset=$size
  printf '%s' "$offset" > "$out/log.offset"
  [ "$poll" -ge "$max" ] || sleep "$interval"
  poll=$((poll + 1))
done
