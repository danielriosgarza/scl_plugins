"""Time one episode and one batch of 16 lanes of a4_moncks/coexist on one pinned core.
Run from scl_plugins/a4_moncks: uv run python tools/time_lanes.py [CORE] [single|lanes]"""
import os, sys, time
os.sched_setaffinity(0, {int(sys.argv[1]) if len(sys.argv) > 1 else 3})
sys.path.insert(0, ".")
import a4_moncks
what = sys.argv[2] if len(sys.argv) > 2 else "lanes"
env = a4_moncks.Coexist(backend="jax")
RATE = [0.05]
if what == "single":
    for seed in (6001, 6004):
        t0 = time.time()
        obs, _ = env.reset(seed)
        first, n, total = obs, 0, 0.0
        while True:
            obs, reward, terminated, truncated, info = env.step(RATE); n += 1; total += reward
            if n in (1, 2, 24): print(n, obs)
            if terminated or truncated: break
        print("seed", seed, "decisions", n, "seconds %.1f" % (time.time() - t0), info,
              "total reward %.6f" % total, flush=True)
        print("first", first)
        print("last", obs, flush=True)
else:
    lanes = env.lanes(16)
    for rep in range(2):
        t0 = time.time()
        seeds = [6001] + list(range(32001 + 16 * rep, 32016 + 16 * rep))
        obs = lanes.reset(seeds)
        n = 0
        while True:
            res = lanes.step([RATE] * 16); n += 1
            if all(r is None or r[2] or r[3] for r in res): break
        print("batch", rep, "decisions", n, "seconds %.1f" % (time.time() - t0), flush=True)
    print([round(r[0]["coexist_harvest"], 4) for r in res])
    print([r[0]["failed"] for r in res], [round(r[0]["batch_hours"], 1) for r in res])
    print(res[0][0])
