#!/bin/bash
# Watchdog for run_batch_gen: restarts the runner if it dies or the output
# JSONL sees no new completed records for >20 min. Runner resume is built-in
# (completed primary keys are skipped), so restarts are idempotent.
#
# Usage: watchdog.sh <runner_pid_file> <output_jsonl> <run_cmd_file>
#   run_cmd_file: shell snippet (one command) to re-launch the runner.
set -u
PIDFILE="${1:?pid file}"
OUT="${2:?output jsonl}"
CMD_FILE="${3:?command file}"
STALE_SEC=1200

while true; do
  sleep 300
  now=$(date +%s)
  rpid=$(cat "$PIDFILE" 2>/dev/null || true)
  alive=false
  [ -n "$rpid" ] && kill -0 "$rpid" 2>/dev/null && alive=true

  # staleness = mtime of the output JSONL
  stale=true
  if [ -f "$OUT" ]; then
    age=$((now - $(stat -c %Y "$OUT")))
    [ "$age" -le "$STALE_SEC" ] && stale=false
  fi

  if $alive && ! $stale; then
    continue
  fi

  echo "$(date '+%F %T') [watchdog] alive=$alive stale=$stale -> restarting" >> "$PIDFILE.watchdog.log"
  if $alive; then
    kill -9 "$rpid" 2>/dev/null; sleep 5
  fi
  nohup bash -c "$(cat "$CMD_FILE")" >> "$PIDFILE.stdout.log" 2>&1 &
  echo $! > "$PIDFILE"
done