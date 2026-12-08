#!/bin/bash
# Watchdog for the P0-01 wrapper: restarts the wrapper if it dies or the
# heartbeat goes stale (>20 min). Relies on the wrapper's pid file so only
# one wrapper instance runs at any time. Restart is safe: the SICC runner
# resumes from existing CSV checkpoints.
#
# Usage: watchdog_p001.sh <OUT_DIR> <wrapper_script>
set -u
OUT="${1:?set OUT_DIR}"
WRAP="${2:?set wrapper script path}"
HEARTBEAT="$OUT/heartbeat.txt"
PIDFILE="$OUT/wrapper.pid"
STALE_SEC=1200

while true; do
  sleep 300
  now=$(date +%s)
  if [ -f "$PIDFILE" ]; then
    wpid=$(cat "$PIDFILE" 2>/dev/null)
    if [ -n "$wpid" ] && kill -0 "$wpid" 2>/dev/null; then
      if [ -f "$HEARTBEAT" ]; then
        hbts=$(head -1 "$HEARTBEAT" | awk '{print $1}')
        age=$((now - hbts))
        if [ "$age" -gt "$STALE_SEC" ]; then
          echo "$(date '+%F %T') [watchdog] heartbeat stale ${age}s, killing wrapper $wpid" >> "$OUT/watchdog.log"
          kill -9 "$wpid" 2>/dev/null; sleep 5
        else
          continue
        fi
      else
        continue
      fi
    fi
  fi
  oldpid=$(cat "$PIDFILE" 2>/dev/null)
  [ -n "$oldpid" ] && kill -0 "$oldpid" 2>/dev/null && kill -9 "$oldpid" 2>/dev/null; sleep 2
  echo "$(date '+%F %T') [watchdog] restarting wrapper" >> "$OUT/watchdog.log"
  nohup bash "$WRAP" >> "$OUT/wrapper_stdout.log" 2>&1 &
done