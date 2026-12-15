#!/bin/bash
# At the checkpoint of round $1: stop the run, keep a copy, put the setup file $2 in place and
# resume. Waits up to $3 minutes for the checkpoint. The setup may change only what a resume
# allows (roles, prices, budgets, tuning, experiments).
ROUND=$1; NEXT=$2; MINUTES=$3
P=/home/mcpu/GitHub/scl_v7/scl_plugins/a5_photohydrogen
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
    mkdir -p /home/mcpu/GitHub/scl_v7/backups && cp -a run_1 /home/mcpu/GitHub/scl_v7/backups/a5_run_1_round${ROUND}_$STAMP
    cp $P/setup.json $P/build/setup_before_round$((ROUND + 1))_$STAMP.json
    cp $NEXT $P/setup.json
    cd $P
    (setsid nohup uv run scl run setup.json --workdir runs/run_1 --resume >> runs/run_1.out 2>&1 < /dev/null & echo $! > runs/run_1.pid)
    sleep 90
    echo "resumed with pid $(cat runs/run_1.pid)"; date
    kill -0 $(cat runs/run_1.pid) 2>/dev/null && echo "the resumed run is alive" || echo "THE RESUMED RUN IS NOT ALIVE"
    grep -v NVIDIA runs/run_1.out | tail -25 | cut -c1-260
    python3 /home/mcpu/GitHub/scl_v7/scl_plugins/a5_photohydrogen/tools/status.py runs/run_1 | grep -E "DOLLARS|searched|selection|weigh|resume|effect|attempt " | cut -c1-600
    exit 0
  fi
  sleep 5
done
echo "no checkpoint of round $ROUND after $MINUTES minutes"; date
python3 /home/mcpu/GitHub/scl_v7/scl_plugins/a5_photohydrogen/tools/status.py run_1 | grep -E "DOLLARS|searched|FAILED" | cut -c1-400
grep -v NVIDIA run_1.out | tail -8 | cut -c1-260
