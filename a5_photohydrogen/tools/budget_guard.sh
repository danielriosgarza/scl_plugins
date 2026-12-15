#!/bin/bash
# Stop the run if its dollars pass $1 at any time: the last stop below the maintainer's limit
# for everything, behind the limit of the setup, at which the loop itself asks no agent any more.
cd /home/mcpu/GitHub/scl_v7/scl_plugins/a5_photohydrogen/runs
L=/home/mcpu/GitHub/scl_v7/scl_plugins/a5_photohydrogen/runs/budget_guard.log
while true; do
  if [ -f run_1/usage.json ] && python3 -c "
import json,sys
u=json.load(open('run_1/usage.json')); sys.exit(0 if sum(e['dollars'] for e in u.values())>=$1 else 1)"; then
    PGID=$(ps -o pgid= -p $(cat run_1.pid) | tr -d ' ')
    echo "$(date +%F_%T) dollars passed $1: stopping the run (group $PGID)" >> $L
    [ -n "$PGID" ] && kill -TERM -- -$PGID
    exit 0
  fi
  sleep 10
done
