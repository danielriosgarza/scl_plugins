"""Play the four baseline programs of a4_moncks/coexist on the 100 train seeds through the
plugin's wrapper, and print their means. Run from scl_plugins/a4_moncks:
uv run python tools/holds.py OUT.json"""
import importlib.util, json, os, sys, time
from multiprocessing import get_context
sys.path.insert(0, ".")
NAMES = ("hold_003", "hold_005", "pulses_10h5", "pulses_14h")
KEYS = ("coexist_harvest", "harvest", "harvest_ecoli", "harvest_yeast", "lowest_ecoli",
        "lowest_yeast", "hours_to_first_loss", "feed_used", "failed", "batch_hours",
        "death_ecoli", "death_yeast")
OBSERVABLES = ("yeast_share", "od600", "glucose_sample", "acetate_sample", "ethanol_sample",
               "clock", "feed_left", "share_age", "sample_age", "feed_pump")


def load(name):
    spec = importlib.util.spec_from_file_location(name, f"programs/{name}/program.py")
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def work(args):
    core, jobs = args
    os.sched_setaffinity(0, {core})
    import a4_moncks
    env = a4_moncks.Coexist(backend="jax")
    programs = {name: load(name) for name in NAMES}
    out = []
    for name, seed in jobs:
        o, _ = env.reset(seed)
        start = (o["true_ecoli"], o["true_yeast"])
        memory = {}
        while True:
            action, _ = programs[name].act({k: o[k] for k in OBSERVABLES}, memory)
            o, r, term, trunc, info = env.step(action)
            if term or trunc: break
        out.append((name, seed, {**{k: o[k] for k in KEYS}, "start_ecoli": start[0],
                                 "start_yeast": start[1]}))
    return out


if __name__ == "__main__":
    jobs = [(n, s) for n in NAMES for s in range(6001, 6101)]
    cores = sorted(os.sched_getaffinity(0))[:13]
    parts = [(c, jobs[i::len(cores)]) for i, c in enumerate(cores)]
    t0 = time.time()
    with get_context("spawn").Pool(len(cores)) as pool:
        rows = [r for part in pool.map(work, parts) for r in part]
    print("seconds %.0f" % (time.time() - t0), "episodes", len(rows))
    json.dump(rows, open(sys.argv[1], "w"), indent=0)
    for name in NAMES:
        for lo, hi in ((6001, 6020), (6021, 6100), (6001, 6100)):
            v = [r[2] for r in rows if r[0] == name and lo <= r[1] <= hi]
            scores = [x["coexist_harvest"] for x in v]
            kept = [x["coexist_harvest"] for x in v if not x["failed"]]
            print(name, lo, hi, "n", len(v), "mean %.4f" % (sum(scores) / len(v)),
                  "failed", sum(x["failed"] for x in v),
                  "kept: %.4f to %.4f" % (min(kept, default=0), max(kept, default=0)),
                  "harvest without the condition %.4f" % (sum(x["harvest"] for x in v) / len(v)),
                  "lowest yeast %.3f to %.3f" % (min(x["lowest_yeast"] for x in v),
                                                 max(x["lowest_yeast"] for x in v)),
                  "feed %.2f" % (sum(x["feed_used"] for x in v) / len(v)))
    starts = [r[2] for r in rows if r[0] == NAMES[0]]
    print("start ecoli %.2f to %.2f" % (min(x["start_ecoli"] for x in starts), max(x["start_ecoli"] for x in starts)),
          "start yeast %.2f to %.2f" % (min(x["start_yeast"] for x in starts), max(x["start_yeast"] for x in starts)))
