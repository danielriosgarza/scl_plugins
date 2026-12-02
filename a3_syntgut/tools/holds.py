"""Play the four fixed settings of TASK.md of a3_syntgut/three_pump on training seeds through the
plugin's wrapper, and print their means. Run from scl_plugins/a3_syntgut:
uv run python tools/holds.py OUT.json"""
import json, os, sys, time
from multiprocessing import get_context
sys.path.insert(0, ".")
SETTINGS = {"hold_reference": [1.087, 0.889, 0.274], "hold_complete_wc": [0.8, 0.8, 0.8],
            "hold_three_species": [0.975, 0.0, 0.06], "hold_no_trehalose": [1.087, 0.889, 0.0]}
JOBS = [("hold_reference", range(6001, 6101)), ("hold_complete_wc", range(6001, 6101)),
        ("hold_three_species", range(6001, 6101)), ("hold_no_trehalose", range(6001, 6021))]
KEYS = ("butyrate_total", "failed", "bh_gone_hour", "ri_gone_hour", "inoculum_bh", "inoculum_bt",
        "inoculum_ri", "pyruvate_reservoir", "glucose_reservoir", "trehalose_reservoir", "true_ri")


def work(args):
    core, jobs = args
    os.sched_setaffinity(0, {core})
    import a3_syntgut
    env = a3_syntgut.ThreePump(backend="jax")
    out = []
    for name, seed in jobs:
        o, _ = env.reset(seed)
        while True:
            o, r, term, trunc, info = env.step(SETTINGS[name])
            if term or trunc: break
        out.append((name, seed, {k: o[k] for k in KEYS}))
    return out


if __name__ == "__main__":
    jobs = [(n, s) for n, seeds in JOBS for s in seeds]
    cores = sorted(os.sched_getaffinity(0))[:13]
    parts = [(c, jobs[i::len(cores)]) for i, c in enumerate(cores)]
    t0 = time.time()
    with get_context("spawn").Pool(len(cores)) as pool:
        rows = [r for part in pool.map(work, parts) for r in part]
    print("seconds %.0f" % (time.time() - t0), "episodes", len(rows))
    json.dump(rows, open(sys.argv[1], "w"), indent=0)
    for name in SETTINGS:
        for lo, hi in ((6001, 6020), (6021, 6100), (6001, 6100)):
            v = [r[2] for r in rows if r[0] == name and lo <= r[1] <= hi]
            if len(v) == hi - lo + 1:
                scores = [x["butyrate_total"] for x in v]
                gone = [x["bh_gone_hour"] for x in v if x["bh_gone_hour"] is not None]
                print(name, lo, hi, "n", len(v), "mean %.1f min %.0f max %.0f" % (
                    sum(scores) / len(v), min(scores), max(scores)),
                    "failed", sum(x["failed"] for x in v),
                    "ri lost", sum(1 for x in v if x["ri_gone_hour"] is not None or x["true_ri"] < 1000),
                    "below 2400", sum(1 for s in scores if s <= 2400),
                    "bh gone in", len(gone), "hours %s to %s" % (min(gone, default=None), max(gone, default=None)))
