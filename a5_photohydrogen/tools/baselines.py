"""Play the four baseline programs of a5_photohydrogen/fed_reactor on the 100 train seeds through
the plugin's wrapper, one episode at a time, and print their means. Run from
scl_plugins/a5_photohydrogen: uv run python tools/baselines.py OUT.json [CORES]"""
import importlib.util, json, os, sys, time
from multiprocessing import get_context
sys.path.insert(0, ".")
NAMES = ("n2_glucose_010", "n2_glucose_005", "dim_n2_glucose_005", "air_medium_glucose_020")
KEYS = ("hydrogen", "hydrogen_start", "hydrogen_middle", "hydrogen_end", "hydrogen_run_out",
        "hydrogen_last_days", "lasting_margin", "acid_time_run_out", "collapsed", "end_ph",
        "min_ph", "failed", "light_reaching", "gas_transfer", "medium_acetate", "glucose_stock")


def load(name):
    spec = importlib.util.spec_from_file_location(name, f"programs/{name}/program.py")
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def work(args):
    core, jobs = args
    os.sched_setaffinity(0, {core})
    import a5_photohydrogen
    env = a5_photohydrogen.FedReactor(backend="jax")
    sensors = env.observation_keys[:12]
    programs = {name: load(name) for name in NAMES}
    out = []
    for name, seed in jobs:
        o, _ = env.reset(seed)
        start = {k: o[k] for k in ("true_chlorophyll", "true_bacterium", "true_reserve")}
        memory, total = {}, 0.0
        while True:
            action, _ = programs[name].act({k: o[k] for k in sensors}, memory)
            o, r, term, trunc, info = env.step(action); total += r
            if term or trunc: break
        out.append((name, seed, {**{k: o[k] for k in KEYS}, **start, "reward": total}))
    return out


if __name__ == "__main__":
    jobs = [(n, s) for n in NAMES for s in range(6001, 6101)]
    cores = sorted(os.sched_getaffinity(0))[:int(sys.argv[2]) if len(sys.argv) > 2 else 10]
    parts = [(c, jobs[i::len(cores)]) for i, c in enumerate(cores)]
    t0 = time.time()
    with get_context("spawn").Pool(len(cores)) as pool:
        rows = [r for part in pool.map(work, parts) for r in part]
    print("seconds %.0f" % (time.time() - t0), "episodes", len(rows))
    json.dump(rows, open(sys.argv[1], "w"), indent=0)
    for name in NAMES:
        for lo, hi in ((6001, 6020), (6021, 6100), (6001, 6100)):
            v = [r[2] for r in rows if r[0] == name and lo <= r[1] <= hi]
            scores = [x["hydrogen"] for x in v]
            print(name, lo, hi, "n", len(v), "mean %.6f" % (sum(scores) / len(v)),
                  "failed", sum(x["failed"] for x in v),
                  "range %.2f to %.2f" % (min(scores), max(scores)),
                  "lowest pH %.2f to %.2f" % (min(x["min_ph"] for x in v), max(x["min_ph"] for x in v)),
                  "largest |reward - score| %.2e" % max(abs(x["reward"] - x["hydrogen"]) for x in v))
    starts = [r[2] for r in rows if r[0] == NAMES[0]]
    for key in ("true_chlorophyll", "true_bacterium", "true_reserve", "light_reaching", "gas_transfer", "medium_acetate", "glucose_stock"):
        print(key, "%.4g to %.4g" % (min(x[key] for x in starts), max(x[key] for x in starts)))
