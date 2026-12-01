"""Time one batch of 16 lanes of a2_mfc/harvest on one pinned core. Run from scl_plugins/a2_mfc."""
import os, sys, time
os.sched_setaffinity(0, {int(sys.argv[1]) if len(sys.argv) > 1 else 3})
sys.path.insert(0, ".")
import a2_mfc
env = a2_mfc.Harvest(backend="jax")
lanes = env.lanes(16)
for rep in range(2):
    t0 = time.time()
    obs = lanes.reset(list(range(32001 + 16 * rep, 32017 + 16 * rep)))
    n = 0
    while True:
        res = lanes.step([[260.0 - 10 * i, 100.0, 0.8, 35.0 - i] for i in range(16)]); n += 1
        if all(r is None or r[2] or r[3] for r in res): break
    print("batch", rep, "decisions", n, "seconds %.1f" % (time.time() - t0), flush=True)
print([round(r[0]["net_power"], 3) for r in res])
