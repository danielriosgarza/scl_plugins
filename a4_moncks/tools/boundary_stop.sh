#!/bin/bash
# At the checkpoint of round $1: stop the run and keep a copy; do not resume. Waits up to $2
# minutes. The next round is then begun by hand, after its setup is made from what the round
# showed: uv run scl run setup.json --workdir runs/run_1 --resume
ROUND=$1; MINUTES=$2
P=/home/mcpu/GitHub/scl_v7/scl_plugins/a4_moncks
cd $P/runs
for i in $(seq 1 $((MINUTES * 12))); do
  if ! kill -0 $(cat run_1.pid) 2>/dev/null; then echo "RUN PROCESS GONE before the checkpoint"; date; grep -v NVIDIA run_1.out | tail -5 | cut -c1-300; exit 1; fi
  if [ -f run_1/checkpoint.json ] && python3 -c "
import json,sys; sys.exit(0 if json.load(open('run_1/checkpoint.json'))['rounds']>=$ROUND else 1)"; then
    echo "checkpoint of round $ROUND found"; date
    PGID=$(ps -o pgid= -p $(cat run_1.pid) | tr -d ' ')
    kill -TERM -- -$PGID
    for j in $(seq 1 30); do kill -0 $(cat run_1.pid) 2>/dev/null || break; sleep 1; done
    kill -0 $(cat run_1.pid) 2>/dev/null && kill -KILL -- -$PGID
    sleep 2
    STAMP=$(date +%Y%m%d_%H%M)
    mkdir -p /home/mcpu/GitHub/scl_v7/backups && cp -a run_1 /home/mcpu/GitHub/scl_v7/backups/a4_run_1_round${ROUND}_$STAMP
    echo "stopped and copied to backups/a4_run_1_round${ROUND}_$STAMP"; date
    python3 $P/tools/status.py run_1 | grep -E "DOLLARS|calls|searched|selection|weigh|effect|FAILED 2026-12-02T1[0-9]" | cut -c1-600 | tail -40
    grep -v NVIDIA run_1.out | tail -30 | cut -c1-300
    exit 0
  fi
  sleep 5
done
echo "no checkpoint of round $ROUND after $MINUTES minutes"; date
grep -v NVIDIA run_1.out | tail -8 | cut -c1-260
