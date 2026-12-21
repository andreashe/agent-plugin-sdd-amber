#!/bin/sh
# Show where a run stands and raise an alarm when it needs attention (recipe 7).
#
# usage: progress-monitor.sh (PROGRESS_JSON | PROJECT_DIR) [--now ISO8601]
# Reads .amber/progress.json only (no sdd-amber call). "stalled" is computed as the specification says:
# the run is `running`, but `updatedAt` is older than the longest step duration of the run plus 15 minutes.
# --now fixes the clock (for tests); the default is the current time.
# exit:  0 running normally or done, 20 paused, 21 blocked, 22 stalled, 23 aborted, 2 file not found
set -eu
[ $# -ge 1 ] || { echo "usage: $0 (PROGRESS_JSON | PROJECT_DIR) [--now ISO8601]" >&2; exit 2; }
path=$1; shift
now=""
[ "${1:-}" != "--now" ] || now=$2
[ ! -d "$path" ] || path="$path/.amber/progress.json"
[ -f "$path" ] || { echo "no progress file: $path"; exit 2; }

# ISO 8601 with an offset ("2026-12-21T09:41:12+01:00") to epoch seconds
epoch='def epoch: if endswith("Z") then fromdate
  else capture("^(?<t>[0-9T:-]{19})(?<s>[+-])(?<h>[0-9]{2}):(?<m>[0-9]{2})$")
       | (.t + "Z" | fromdate) - (if .s == "+" then 1 else -1 end) * ((.h | tonumber) * 3600 + (.m | tonumber) * 60) end;'

jq -r --arg now "$now" "$epoch"'
  . as $d | $d.run as $run | $d.counts as $c |
  ($d.steps | map(.durationSeconds // 0) | max // 0) as $longest |
  (if $now == "" then now | floor else ($now | epoch) end) as $t |
  ($t - ($run.updatedAt | epoch)) as $age |
  ($d.estimate) as $e |
  "\($run.kind) \($run.state) \($d.percent.steps)% phase=\($d.current.phase // "-") area=\($d.current.area.ref // "-") steps \($c.steps.done)/\($c.steps.total) rules \($c.rules.done)/\($c.rules.total)"
  + (if $e then " estimate \($e.remainingSeconds)s finish \($e.finishAt) (\($e.confidence) confidence)" else " estimate none" end),
  (if $run.state == "paused" then "ALARM paused: \($run.reason)"
   elif $run.state == "blocked" then "ALARM blocked: \($run.reason)"
   elif $run.state == "aborted" then "ALARM aborted: \($run.reason)"
   elif $run.state == "running" and $age > $longest + 900 then "ALARM stalled: no update for \($age) s (limit \($longest + 900) s)"
   else empty end)' "$path" | tr -d '\r' > "${TMPDIR:-/tmp}/progress-monitor.$$"
cat "${TMPDIR:-/tmp}/progress-monitor.$$"
alarm=$(sed -n 's/^ALARM \([a-z]*\):.*/\1/p' "${TMPDIR:-/tmp}/progress-monitor.$$")
rm -f "${TMPDIR:-/tmp}/progress-monitor.$$"
case $alarm in
  paused) exit 20 ;;
  blocked) exit 21 ;;
  stalled) exit 22 ;;
  aborted) exit 23 ;;
esac
