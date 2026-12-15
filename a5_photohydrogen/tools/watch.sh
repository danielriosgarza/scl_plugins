#!/bin/bash
# Wait on the run: exit when its process is gone, when an event of the pattern $2 appears after
# the current end of the log, when the dollars pass $3, or after $1 minutes. Then print the state.
cd /home/mcpu/GitHub/scl_v7/scl_plugins/a5_photohydrogen/runs
MINUTES=$1; PATTERN=$2; DOLLARS=$3
START=$(wc -l < run_1/log.jsonl)
for i in $(seq 1 $((MINUTES * 4))); do
  if ! kill -0 $(cat run_1.pid) 2>/dev/null; then echo "RUN PROCESS GONE"; break; fi
  if tail -n +$((START + 1)) run_1/log.jsonl | grep -qE "\"event\": \"($PATTERN)\""; then echo "EVENT of ($PATTERN)"; break; fi
  if [ -f run_1/usage.json ] && python3 -c "
import json,sys
u=json.load(open('run_1/usage.json')); t=sum(e['dollars'] for e in u.values()); c=sum(e['dollars'] for m,e in u.items() if m in ("opus","sonnet","haiku","gpt-6.3-astra"))
sys.exit(0 if (t>=$DOLLARS or c>=250) else 1)"; then echo "DOLLARS passed $DOLLARS or Claude and Astra passed 250"; break; fi
  sleep 15
done
date
free -g | sed -n 2p; df -h /home | tail -1; ls -la ~/.gemini/antigravity-cli/antigravity-oauth-token-unified 2>&1 | cut -c1-120
python3 /home/mcpu/GitHub/scl_v7/scl_plugins/a5_photohydrogen/tools/status.py run_1 | cut -c1-420
grep -v NVIDIA run_1.out | tail -n 12 | cut -c1-300
