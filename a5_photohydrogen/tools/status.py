"""Print the state of a run of the a5_photohydrogen loop from its log and its usage file. No agent is asked.

Usage: python3 status.py RUN_FOLDER [--since N]
"""
import collections
import json
import sys
from pathlib import Path

run = Path(sys.argv[1])
rows = [json.loads(line) for line in open(run / "log.jsonl")]
print("events", len(rows), "| first", rows[0]["time"], "| last", rows[-1]["time"])
print(dict(collections.Counter(r["event"] for r in rows)))
usage = run / "usage.json"
if usage.exists():
    models = json.load(open(usage))
    total = sum(e["dollars"] for e in models.values())
    gemini = sum(e["dollars"] for m, e in models.items() if m.startswith("gemini"))
    print(f"DOLLARS {total:.2f} (through Google {gemini:.2f}, through the Claude and Codex tools {total - gemini:.2f})")
    for model, e in sorted(models.items(), key=lambda item: -item[1]["dollars"]):
        print(f"  {model:20s} calls {e['calls']:3d} in {e['input_tokens'] / 1e6:7.2f}M cached "
              f"{e['cached_tokens'] / 1e6:7.2f}M out {e['output_tokens'] / 1e6:5.2f}M "
              f"dollars {e['dollars']:7.2f}")
attempts = collections.defaultdict(dict)
for r in rows:
    event = r["event"]
    if event == "next_mix":
        for item in r["answer"].get("attempts", []):
            print("  strategy:", item.get("subgoal"), "/", item.get("strategy"), "from",
                  item.get("start_from"))
    elif event == "draft":
        attempts[r["attempt"]].update(model=r["model"], strategy=r["strategy"])
    elif event == "play":
        a = attempts[r["attempt"]]
        a["plays"] = a.get("plays", 0) + 1
        scores = [s for s in r["scores"] if s is not None]
        if scores:
            a["last_play"] = f"{sum(scores) / len(scores):.4f}/{r['failed']}f/{len(r['scores'])}ep"
    elif event == "work":
        a = attempts[r.get("attempt")]
        a.setdefault("sessions", []).append(f"{r['session']}:{r['model'].split('-')[-1]}:"
                                            f"{r['seconds'] / 60:.0f}m")
    elif event == "revision":
        attempts[r["attempt"]]["revision"] = r["revision"]
    elif event == "failed":
        print("  FAILED", r["time"], r.get("role"), r.get("model"), str(r.get("error"))[:160])
    elif event == "searched":
        print("  searched", r["attempts"], [(s["attempt"], s["failed"], round(s["mean_score"], 4))
                                           for s in r["standing"]])
    elif event == "attempt":
        rep = r["report"]
        keys = {k: rep[k] for k in ("attempt", "round", "coder", "strategy") if k in rep}
        extra = {k: (round(v, 4) if isinstance(v, float) else v) for k, v in rep.items()
                 if k in ("mean_score", "failed", "tuned", "score", "mean", "barred")}
        print("  attempt", keys, extra)
    elif event in ("selection", "weigh", "end", "resume", "effect", "halt"):
        print(" ", event, json.dumps({k: v for k, v in r.items() if k not in ("event",)})[:400])
for number in sorted(n for n in attempts if n is not None):
    a = attempts[number]
    print(f"  #{number:2d} {a.get('model', '?'):18s} {a.get('strategy', '?')[:28]:28s} plays "
          f"{a.get('plays', 0):2d} last {a.get('last_play', '-'):22s} rev {a.get('revision', 0)} "
          f"{' '.join(a.get('sessions', []))}")
