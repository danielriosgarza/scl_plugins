"""Tests of the a5_photohydrogen plugin against microbesGYM's own code.

The fast tests play a few decisions on the backend reference. The test marked slow plays whole
episodes of 480 decisions on the backend jax, about two minutes with the build, and compares the
record of a fixed setting with what the benchmark's own runner gives for the same controller, and
the episode of a seed played alone with its episode in a lane.
"""

import types
from pathlib import Path

import pytest
from mgym_bench import run
from mgym_bench.episode import Episode, EpisodeError
from soft_control_loop import config, runtime
from soft_control_loop.programs import load_program

import a5_photohydrogen
import bridge
import checks

FOLDER = Path(__file__).parent.parent
SAMPLE = ["chlorophyll", "acetate_sample", "glucose_sample"]
ACTUATORS = ["lamp", "medium_pump", "glucose_pump", "fresh_gas_oxygen"]
RECORD = ["hydrogen", "hydrogen_start", "hydrogen_middle", "hydrogen_end", "hydrogen_run_out",
          "hydrogen_last_days", "lasting_margin", "acid_time_run_out", "collapsed", "end_ph",
          "min_ph", "failed"]
# What a program receives: the readings, the age of the sample, the actuators and the episode
# record. The environment also returns the true values, which the setup hides.
OBSERVABLES = (["ph", "headspace_hydrogen", "headspace_oxygen"] + SAMPLE
               + ["hours_since_harvest", "sample_age"] + ACTUATORS + RECORD)
HIDDEN = [*a5_photohydrogen.TRUE, *a5_photohydrogen.DRAWN]
SETTING = [100.0, 0.0, 0.1, 0.0]


@pytest.fixture(scope="module")
def env():
    return a5_photohydrogen.FedReactor()


def test_the_observation_holds_what_the_task_gives_a_controller(env):
    assert env.observation_keys == OBSERVABLES + HIDDEN
    assert (env.action_space.low, env.action_space.high) == ([0.0, 0.0, 0.0, 0.0],
                                                             [100.0, 150.0, 2.4, 0.419])
    observation, info = env.reset(6001)
    assert info == {"seed": 6001}
    assert all(isinstance(observation[name], float)
               for name in ("ph", "headspace_hydrogen", "headspace_oxygen"))
    assert observation["hours_since_harvest"] == 0.0
    assert all(observation[name] is None for name in SAMPLE + ["sample_age"] + RECORD)
    # The actuators stand at the values of the model document until the first action.
    assert [observation[name] for name in ACTUATORS] == [12.0, 20.0, 0.44, 0.2095]


def test_the_sample_the_harvest_and_the_true_values_reach_the_trace_and_no_program(env):
    def act(observation, memory):
        assert set(observation) == set(OBSERVABLES)
        return list(SETTING), "hold"

    program = types.SimpleNamespace(act=act)
    trace = runtime.run_episode(env, program, 6001, OBSERVABLES, max_steps=14, hidden=HIDDEN)
    assert trace.failure is None and len(trace.steps) == 14
    seen = [step.observation for step in trace.steps]
    assert [o["hours_since_harvest"] for o in seen] == [0.0, 4.0, 8.0, 12.0, 16.0, 20.0] * 2 + [
        0.0, 4.0]
    # The sample of hour 0 arrives at the seventh decision, the one of the first harvest at
    # the thirteenth.
    assert [o["sample_age"] for o in seen] == [None] * 6 + [6, 7, 8, 9, 10, 11, 6, 7]
    assert all(o[name] is None for o in seen[:6] for name in SAMPLE)
    first, harvest, after = seen[0], seen[6], seen[7]
    # The seed 6001 draws 9.49 mg/L of chlorophyll, and the sample reads it with an error of 5 %.
    assert first["true_chlorophyll"] == pytest.approx(9.4924, abs=1e-3)
    assert harvest["chlorophyll"] == pytest.approx(first["true_chlorophyll"], rel=0.2)
    assert first["true_ph"] == pytest.approx(7.0083, abs=1e-3)
    assert first["ph"] == pytest.approx(first["true_ph"], abs=0.25)
    assert (first["true_hydrogen"], first["true_glucose"]) == (0.0, 0.0)
    assert first["true_gas_oxygen"] == pytest.approx(21.2276, abs=1e-3)
    assert first["true_oxygen"] == pytest.approx(266.065, abs=1e-2)
    assert first["true_acetate"] == pytest.approx(17.3638, abs=1e-3)
    # At a harvest the gas still holds the hydrogen of the day; one kPa is 22.19 umol, and the
    # sensor reads it with an error of 5 %. Four hours later the gas has been replaced.
    assert harvest["headspace_hydrogen"] * 22.19 == pytest.approx(harvest["true_hydrogen"],
                                                                  rel=0.2)
    assert after["true_hydrogen"] < 0.5 * harvest["true_hydrogen"]
    assert after["true_gas_oxygen"] < 3.0   # nitrogen as the fresh gas
    assert [after[name] for name in ACTUATORS] == pytest.approx(SETTING)
    assert all(step.observation[key] is None for step in trace.steps
               for key in a5_photohydrogen.DRAWN)
    # The reward is the hydrogen of a scored harvest as its share of the score.
    rewards = [step.reward for step in trace.steps]
    weight = a5_photohydrogen.reward_rule(env._episode.task)[0]
    assert weight == pytest.approx(0.24465, abs=1e-5)
    assert [reward > 0 for reward in rewards] == [False] * 5 + [True] + [False] * 5 + [True] + [
        False] * 2
    assert rewards[5] == pytest.approx(weight * harvest["true_hydrogen"] / 60)
    assert env._episode.values[5]["daily_h2"] == harvest["true_hydrogen"]
    peeking = types.SimpleNamespace(act=lambda o, m: ([o["true_ph"], 0.0, 0.0, 0.0], "peek"))
    failed = runtime.run_episode(env, peeking, 6001, OBSERVABLES, max_steps=2, hidden=HIDDEN)
    assert failed.failure["category"] == "crashed" and "KeyError" in failed.failure["message"]


def test_the_reward_reads_the_sixty_scored_harvests():
    rule = (0.25, 6, 360, 6)
    paid = [n for n in range(1, 481)
            if a5_photohydrogen.reward_of(rule, n, {"daily_h2": 240.0}) > 0]
    assert paid == list(range(6, 361, 6))
    assert a5_photohydrogen.reward_of(rule, 6, {"daily_h2": 240.0}) == pytest.approx(1.0)


def test_the_bridge_knows_no_true_value():
    episode = Episode(a5_photohydrogen.load_task())
    seen = a5_photohydrogen.observe(episode.interface, episode.reset(6001, "training"))
    assert not set(seen) & set(HIDDEN)
    assert not set(a5_photohydrogen.observation_keys(episode.interface, episode.rules)) & set(
        HIDDEN)


def test_the_loop_cannot_play_a_test_or_a_validation_seed(env):
    for seed in (7001, 7050, 12001, 12050):
        with pytest.raises(EpisodeError, match="training episode must not use it"):
            env.reset(seed)


def test_a_program_reads_the_same_observation_in_the_bridge_as_in_the_loop(env, tmp_path):
    (tmp_path / "program.py").write_text(
        "def act(observation, memory):\n"
        "    memory.setdefault('seen', []).append(dict(observation))\n"
        "    return [50.0 + len(memory['seen']), 10.0, 0.01 * len(memory['seen']), 0.1], 'record'\n")
    trace = runtime.run_episode(env, load_program(tmp_path), 6003, OBSERVABLES, max_steps=14)
    episode = Episode(a5_photohydrogen.load_task())
    controller = bridge.ProgramController(load_program(tmp_path), OBSERVABLES,
                                          a5_photohydrogen.record_keys(episode.rules))
    controller.reset(episode.interface)
    observation = episode.reset(6003, "training")
    for _ in range(14):
        observation = episode.step(controller.act(observation))
    assert controller._memory["seen"] == [step.observation for step in trace.steps]


def test_the_bridge_refuses_what_the_runtime_would_reject(tmp_path):
    episode = Episode(a5_photohydrogen.load_task())
    for body in ("return [101.0, 0.0, 0.0, 0.0], 'x'", "return [50.0, 0.0, 0.0, 0.0]",
                 "return [50.0, 0.0, 0.0], 'x'", "return [50.0, 0.0, 2.5, 0.0], 'x'"):
        (tmp_path / "program.py").write_text(f"def act(observation, memory):\n    {body}\n")
        controller = bridge.ProgramController(load_program(tmp_path), ["ph"], [])
        controller.reset(episode.interface)
        with pytest.raises(ValueError):
            controller.act(episode.reset(6001, "training"))


def test_the_setup_loads_and_keeps_away_from_the_test_and_validation_seeds():
    setup = config.load_setup(FOLDER / "setup.json")
    used = {*setup.seeds["debug"], *setup.seeds["evaluation"], *setup.baseline["seeds"],
            *setup.selection["seeds"], *setup.tuning["seeds"], *setup.experiments["seeds"]}
    assert not used & {*range(7001, 7051), *range(12001, 12051), *range(11001, 11051)}
    judged = {*setup.seeds["evaluation"], *setup.selection["seeds"]}
    assert not judged & {*setup.tuning["seeds"], *setup.baseline["seeds"], *setup.seeds["debug"],
                         *setup.experiments["seeds"]}
    assert not {*setup.experiments["seeds"]} & {*setup.tuning["seeds"]}
    assert (setup.kwargs, setup.reuse) == ({"backend": "jax"}, True)
    assert all((FOLDER / path / "program.py").is_file()
               for path in setup.baseline["conditions"].values())
    assert (setup.observables, setup.hidden) == (OBSERVABLES, HIDDEN)
    assert (setup.score, setup.failure) == ("hydrogen", "failed")
    assert [rule["name"] for rule in setup.rules] == ["no_clock", "own_memory",
                                                      "observation_only"]
    found = {name for name in dir(checks) if name.startswith("check_")}
    assert {f"check_{milestone['name']}" for milestone in setup.milestones} == found
    coders = setup.roles["coders"]
    assert [entry["pair"] for entry in coders].count("write") == setup.explore * setup.writers
    agents = [*coders, setup.roles["coordinator"], setup.roles["skill_agent"]]
    assert not any("fable" in entry["model"] for entry in agents)
    assert all(entry["model"] in setup.prices for entry in agents)
    assert {entry["backend"] for entry in coders} <= {"agy", "claude", "codex"}
    assert (setup.roles["coordinator"]["model"], setup.roles["coordinator"]["effort"]) == (
        "opus", "high")


def test_a_mark_needs_every_episode_to_last():
    def trace(score, failed):
        return types.SimpleNamespace(final_observation={"hydrogen": score, "failed": failed})

    assert checks.mark(5.0)([trace(5.5, False), trace(4.5, False)])
    assert not checks.mark(5.0)([trace(5.5, False), trace(4.4, False)])
    assert not checks.mark(1.0)([trace(5.5, False), trace(5.5, True)])
    assert not checks.mark(1.0)([trace(5.5, False), types.SimpleNamespace(final_observation=None)])


@pytest.mark.slow
def test_a_fixed_setting_scores_what_the_benchmark_runner_gives_alone_and_in_a_lane():
    env = a5_photohydrogen.FedReactor(backend="jax")
    program = load_program(FOLDER / "programs" / "n2_glucose_010")
    observation, _ = env.reset(6001)
    memory, decisions, total = {}, 0, 0.0
    while True:
        action = program.act({key: observation[key] for key in OBSERVABLES}, memory)[0]
        observation, reward, terminated, truncated, info = env.step(action)
        decisions, total = decisions + 1, total + reward
        if terminated or truncated:
            break
    assert (truncated, info, decisions) == (True, {"outcome": "horizon"}, 480)
    alone = observation
    assert alone["failed"] is False and alone["collapsed"] == 0.0
    assert total == pytest.approx(alone["hydrogen"], rel=1e-9)
    assert alone["lasting_margin"] == pytest.approx(
        alone["hydrogen_last_days"] - 0.5 * alone["hydrogen"], rel=1e-9)
    assert alone["light_reaching"] == pytest.approx(1.0794, abs=1e-3)
    assert alone["gas_transfer"] == pytest.approx(0.7296, abs=1e-3)
    assert alone["glucose_stock"] == pytest.approx(474.52, abs=0.05)
    assert alone["medium_acetate"] == pytest.approx(17.364, abs=0.005)
    # The benchmark's own runner with its open loop controller at the same setting.
    episode = Episode(a5_photohydrogen.load_task(), backend="jax")
    controller = bridge.ProgramController(program, OBSERVABLES,
                                          a5_photohydrogen.record_keys(episode.rules))
    result = run.run_episode(episode, controller, 6001, "training")
    assert result.success and result.metrics["hydrogen"] == pytest.approx(alone["hydrogen"],
                                                                          rel=1e-9)
    assert result.metrics["min_ph"] == pytest.approx(alone["min_ph"], rel=1e-9)
    lanes = env.lanes(2)
    lanes.reset([6001, 32001])
    while True:
        results = lanes.step([SETTING, SETTING])
        if all(result[2] or result[3] for result in results):
            break
    lane = results[0][0]
    assert lane["hydrogen"] == pytest.approx(alone["hydrogen"], rel=1e-6)
    assert lane["min_ph"] == pytest.approx(alone["min_ph"], rel=1e-6)
    assert lane["light_reaching"] == pytest.approx(alone["light_reaching"], rel=1e-12)
    assert set(lane) == set(alone)
    assert results[1][0]["light_reaching"] != alone["light_reaching"]
