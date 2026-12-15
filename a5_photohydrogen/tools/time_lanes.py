"""Time one episode and one batch of lanes of a5_photohydrogen/fed_reactor on one pinned core,
with the benchmark's own classes and a fixed setting.
Run from scl_plugins/a5_photohydrogen: uv run python tools/time_lanes.py [CORE] [single|lanes] [COUNT]"""
import os, sys, time
os.sched_setaffinity(0, {int(sys.argv[1]) if len(sys.argv) > 1 else 3})
import numpy as np
from mgym_bench import registry, tasks
from mgym_bench.episode import Episode, _to_engine, interface_of
what = sys.argv[2] if len(sys.argv) > 2 else "single"
task = tasks.load(registry.get("a5_photohydrogen"), "fed_reactor")
SETTING = {"lamp": 50.0, "medium_pump": 40.0, "glucose_pump": 0.3, "fresh_gas_oxygen": 0.2095}
if what == "single":
    t0 = time.time()
    episode = Episode(task, backend="jax")
    print("built %.1f s" % (time.time() - t0), flush=True)
    for seed in (6001, 6002):
        t0 = time.time()
        obs = episode.reset(seed, "training")
        n = 0
        while not episode.ended:
            obs = episode.step(SETTING); n += 1
            if n in (1, 6, 60, 240): print(n, "%.1f s" % (time.time() - t0), flush=True)
        result = episode.result()
        print("seed", seed, "decisions", n, "seconds %.1f" % (time.time() - t0), result.outcome,
              {k: round(v, 3) for k, v in result.metrics.items()}, flush=True)
else:
    from mgym_engine.rl.vector import VecGymEnv
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 16
    t0 = time.time()
    env = VecGymEnv(tasks.compose(task), task.model, num_envs=count)
    actuators = list(interface_of(task).actuators)
    asked = np.array([[_to_engine(a, SETTING[a.id]) for a in actuators]] * count, dtype=np.float64)
    print("built %.1f s" % (time.time() - t0), flush=True)
    for rep in range(2):
        t0 = time.time()
        env.reset(seed=[6001 + rep] + list(range(32001 + count * rep, 32000 + count * (rep + 1))),
                  options={"split": "training"})
        for n in range(1, 481):
            env.step(asked)
            if n in (1, 6, 60, 240): print(n, "%.1f s" % (time.time() - t0), flush=True)
        print("batch", rep, "lanes", count, "seconds %.1f" % (time.time() - t0), flush=True)
