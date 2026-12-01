#!/bin/bash
# Stop the run if its dollars pass $1 before round 4 has reached its search (the fourth
# "searched" event of the log): until then up to 10 sessions of writers can be on their way.
# After that only reviews and skills are asked, and the limit of the setup holds.
cd /home/mcpu/GitHub/scl_v7/scl_plugins/a2_mfc/runs
L=/home/mcpu/GitHub/scl_v7/measurements/a2/budget_guard.log
while true; do
  N=$(grep -c '"event": "searched"' run_1/log.jsonl)
  [ "$N" -ge 4 ] && { echo "$(date +%F_%T) round 4 reached its search; guard ends" >> $L; exit 0; }
  if python3 -c "
import json,sys
u=json.load(open('run_1/usage.json')); sys.exit(0 if sum(e['dollars'] for e in u.values())>=$1 else 1)"; then
    PGID=$(ps -o pgid= -p $(cat run_1.pid) | tr -d ' ')
    echo "$(date +%F_%T) dollars passed $1: stopping the run (group $PGID)" >> $L
    [ -n "$PGID" ] && kill -TERM -- -$PGID
    exit 0
  fi
  sleep 10
done
