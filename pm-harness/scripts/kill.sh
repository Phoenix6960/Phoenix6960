#!/usr/bin/env bash
# Stop every shift with one command.
# 1) Creates STOP so no new shift starts.
# 2) Ends the running shift (and its child processes) using the PID file.
# Undo: delete pm-harness/STOP
HARNESS="$(cd "$(dirname "$0")/.." && pwd)"
date -Is > "$HARNESS/STOP"
PIDFILE="$HARNESS/.shift.pid"
if [ -f "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; then
  PID="$(cat "$PIDFILE")"
  pkill -TERM -P "$PID" 2>/dev/null
  kill -TERM "$PID" 2>/dev/null
  rm -f "$PIDFILE"
  echo "Running shift (PID $PID) stopped."
else
  echo "No running shift found."
fi
echo "STOP file created. No shift will start until $HARNESS/STOP is deleted."
