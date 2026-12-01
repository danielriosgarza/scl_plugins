"""Play fixed settings of a2_mfc/harvest on training seeds through the plugin's wrapper.
Run from scl_plugins/a2_mfc: uv run python ../../measurements/a2/holds.py"""
import json, os, sys, time
from multiprocessing import get_context
sys.path.insert(0, ".")
SETTINGS = {"hold_1000_75_06_18": [1000.0, 75.0, 0.6, 18.0], "hold_325_87_06_30": [325.0, 87.5, 0.6, 30.0],
            "hold_260_100_08_35": [260.0, 100.0, 0.8, 35.0]}
JOBS = [("hold_1000_75_06_18", range(6001, 6021)), ("hold_325_87_06_30", range(6001, 6101)),
        ("hold_260_100_08_35", range(6001, 6101))]

def work(args):
    core, jobs = args
    os.sched_setaffinity(0, {core})
    import a2_mfc
    env = a2_mfc.Harvest(backend="jax")
    out = []
    for name, seed in jobs:
        o, _ = env.reset(seed)
        while True:
            o, r, term, trunc, info = env.step(SETTINGS[name])
            if term or trunc: break
        out.append((name, seed, {k: o[k] for k in ("net_power", "net_power_start", "net_power_middle", "net_power_end", "net_power_run_out", "failed", "feed_strength", "days_without_current", "end_salt_factor")}))
    return out

if __name__ == "__main__":
    jobs = [(n, s) for n, seeds in JOBS for s in seeds]
    cores = sorted(os.sched_getaffinity(0))[:13]
    parts = [(c, jobs[i::len(cores)]) for i, c in enumerate(cores)]
    t0 = time.time()
    with get_context("spawn").Pool(len(cores)) as pool:
        rows = [r for part in pool.map(work, parts) for r in part]
    print("seconds", time.time() - t0, "episodes", len(rows))
    json.dump(rows, open("../../measurements/a2/holds.json", "w"), indent=0)
    for name in SETTINGS:
        for lo, hi in ((6001, 6020), (6021, 6100)):
            v = [r[2] for r in rows if r[0] == name and lo <= r[1] <= hi]
            if v:
                m = lambda k: sum(x[k] for x in v) / len(v)
                print(name, lo, hi, "n", len(v), "net_power %.4f" % m("net_power"), "min %.3f max %.3f" % (min(x["net_power"] for x in v), max(x["net_power"] for x in v)), "start %.3f mid %.3f end %.3f runout %.3f" % (m("net_power_start"), m("net_power_middle"), m("net_power_end"), m("net_power_run_out")), "failed", sum(x["failed"] for x in v), "nocurrent %.2f salt %.2f" % (m("days_without_current"), m("end_salt_factor")))
