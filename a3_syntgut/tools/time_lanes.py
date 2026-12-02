"""Time one episode and one batch of 16 lanes of a3_syntgut/three_pump on one pinned core.
Run from scl_plugins/a3_syntgut: uv run python tools/time_lanes.py [CORE] [single|lanes]"""
import os, sys, time
os.sched_setaffinity(0, {int(sys.argv[1]) if len(sys.argv) > 1 else 3})
sys.path.insert(0, ".")
import a3_syntgut
what = sys.argv[2] if len(sys.argv) > 2 else "lanes"
env = a3_syntgut.ThreePump(backend="jax")
REFERENCE = [1.087, 0.889, 0.274]
if what == "single":
    for seed in (6001, 6004):
        t0 = time.time()
        obs, _ = env.reset(seed)
        first, n, total = obs, 0, 0.0
        while True:
            obs, reward, terminated, truncated, info = env.step(REFERENCE); n += 1; total += reward
            if n in (96, 384): print(n, {k: v for k, v in obs.items() if v is not None})
            if terminated or truncated: break
        print("seed", seed, "decisions", n, "seconds %.1f" % (time.time() - t0), info,
              "total reward %.1f" % total, flush=True)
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
            res = lanes.step([REFERENCE] * 16); n += 1
            if all(r is None or r[2] or r[3] for r in res): break
        print("batch", rep, "decisions", n, "seconds %.1f" % (time.time() - t0), flush=True)
    print([round(r[0]["butyrate_total"]) for r in res])
    print([r[0]["bh_gone_hour"] for r in res], [r[0]["ri_gone_hour"] for r in res])
    print(res[0][0])
