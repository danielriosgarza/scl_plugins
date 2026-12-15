"""Play a map of fixed settings of a5_photohydrogen/fed_reactor on training episodes, in lanes,
through the plugin's wrapper, and write one row per episode. Each setting holds the four
actuators at one value for the whole episode. Every setting plays the same episodes: the lanes of
the seeds 6001 to 6008 (lane 0 is the episode of the seed 6001, the other lanes are other training
episodes, see a5_photohydrogen.py). Run from scl_plugins/a5_photohydrogen:
uv run python tools/fixed_map.py OUT.json [CORES]"""
import itertools, json, os, sys, time
from multiprocessing import get_context
sys.path.insert(0, ".")
LAMP, MEDIUM = (25.0, 50.0, 100.0), (0.0, 20.0, 60.0)
GLUCOSE, OXYGEN = (0.05, 0.1, 0.2, 0.4), (0.0, 0.2095)
SEEDS = list(range(6001, 6009))
KEYS = ("hydrogen", "hydrogen_start", "hydrogen_middle", "hydrogen_end", "hydrogen_run_out",
        "hydrogen_last_days", "lasting_margin", "acid_time_run_out", "collapsed", "end_ph",
        "min_ph", "failed", "light_reaching", "gas_transfer", "medium_acetate", "glucose_stock")


def work(args):
    core, settings = args
    os.sched_setaffinity(0, {core})
    import a5_photohydrogen
    lanes = a5_photohydrogen.FedReactor(backend="jax").lanes(len(SEEDS))
    out = []
    for setting in settings:
        start = time.time()
        lanes.reset(SEEDS)
        while True:
            results = lanes.step([list(setting)] * len(SEEDS))
            if all(r is None or r[2] or r[3] for r in results):
                break
        out.append({"setting": setting, "seconds": round(time.time() - start, 1),
                    "episodes": [{key: r[0][key] for key in KEYS} for r in results]})
        print(setting, out[-1]["seconds"], flush=True)
    return out


if __name__ == "__main__":
    settings = list(itertools.product(LAMP, MEDIUM, GLUCOSE, OXYGEN))
    cores = sorted(os.sched_getaffinity(0))[:int(sys.argv[2]) if len(sys.argv) > 2 else 10]
    parts = [(core, settings[i::len(cores)]) for i, core in enumerate(cores)]
    start = time.time()
    with get_context("spawn").Pool(len(cores)) as pool:
        rows = [row for part in pool.map(work, parts) for row in part]
    json.dump(rows, open(sys.argv[1], "w"), indent=0)
    print("seconds %.0f" % (time.time() - start), "settings", len(rows))
    for row in sorted(rows, key=lambda row: row["setting"]):
        e = row["episodes"]
        print(row["setting"], "mean %.2f" % (sum(x["hydrogen"] for x in e) / len(e)),
              "failed", sum(x["failed"] for x in e),
              "start %.2f middle %.2f end %.2f last %.2f" % tuple(
                  sum(x[k] for x in e) / len(e) for k in ("hydrogen_start", "hydrogen_middle",
                                                          "hydrogen_end", "hydrogen_last_days")),
              "min pH %.2f to %.2f" % (min(x["min_ph"] for x in e), max(x["min_ph"] for x in e)))
