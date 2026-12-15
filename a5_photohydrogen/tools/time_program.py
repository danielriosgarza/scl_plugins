"""Time a program on one pinned core through the wrapper: 16 lanes, or single episodes.
Run from scl_plugins/a5_photohydrogen: uv run python tools/time_program.py FOLDER [CORE] [lanes N|single]"""
import importlib.util, os, sys, time
os.sched_setaffinity(0, {int(sys.argv[2]) if len(sys.argv) > 2 else 3})
sys.path.insert(0, ".")
import a5_photohydrogen
spec = importlib.util.spec_from_file_location("program", sys.argv[1] + "/program.py")
program = importlib.util.module_from_spec(spec); spec.loader.exec_module(program)
env = a5_photohydrogen.FedReactor(backend="jax")
SENSORS = env.observation_keys[:12]
KEYS = ("hydrogen", "hydrogen_start", "hydrogen_middle", "hydrogen_end", "hydrogen_last_days", "min_ph", "end_ph", "failed")
if len(sys.argv) > 3 and sys.argv[3] == "single":
    for seed in (6001, 6002, 6003):
        start = time.time()
        o, _ = env.reset(seed); memory = {}
        while True:
            o, r, term, trunc, info = env.step(program.act({k: o[k] for k in SENSORS}, memory)[0])
            if term or trunc: break
        print(seed, "seconds %.1f" % (time.time() - start), {k: round(o[k], 3) for k in KEYS}, flush=True)
else:
    count = int(sys.argv[4]) if len(sys.argv) > 4 else 16
    lanes = env.lanes(count)
    for rep in range(2):
        start = time.time()
        obs = lanes.reset(list(range(6001 + count * rep, 6001 + count * (rep + 1))))
        memories = [{} for _ in obs]
        while True:
            results = lanes.step([program.act({k: o[k] for k in SENSORS}, m)[0] for o, m in zip(obs, memories)])
            if all(r[2] or r[3] for r in results): break
            obs = [r[0] for r in results]
        print("batch", rep, "lanes", count, "seconds %.1f" % (time.time() - start),
              "mean %.2f" % (sum(r[0]["hydrogen"] for r in results) / count), "failed", sum(r[0]["failed"] for r in results), flush=True)
    for r in results: print({k: round(r[0][k], 3) for k in KEYS})
