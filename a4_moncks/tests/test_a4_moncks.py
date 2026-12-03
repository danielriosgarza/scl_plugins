"""Tests of the a4_moncks plugin against microbesGYM's own code and the numbers of its TASK.md.

The fast tests play a few decisions on the backend reference. The test marked slow plays whole
episodes of 1008 decisions on the backend jax, about half a minute with the build, and compares
the scores with the numbers that TASK.md publishes for a constant feed of 0.05 L/h and for the
reference pulses ("What trial episodes show": 0.225 to 0.240 gDW/h and 0.263 to 0.276 gDW/h on
the seeds 6001 to 6005).
"""

import types
from pathlib import Path

import pytest
from mgym_bench.episode import Episode, EpisodeError
from soft_control_loop import config, runtime
from soft_control_loop.programs import load_program

import a4_moncks
import bridge
import checks

FOLDER = Path(__file__).parent.parent
SAMPLE = ["od600", "glucose_sample", "acetate_sample", "ethanol_sample"]
RECORD = ["coexist_harvest", "harvest", "harvest_ecoli", "harvest_yeast", "lowest_ecoli",
          "lowest_yeast", "hours_to_first_loss", "lost_a_species", "feed_used", "failed"]
# What a program receives: the readings, the two ages, the pump and the episode record. The
# environment also returns the true values, which the setup hides.
OBSERVABLES = (["yeast_share"] + SAMPLE + ["clock", "feed_left", "share_age", "sample_age",
                                           "feed_pump"] + RECORD)
HIDDEN = [*a4_moncks.TRUE, *a4_moncks.DRAWN]


@pytest.fixture(scope="module")
def env():
    return a4_moncks.Coexist()


def test_the_observation_holds_what_the_task_gives_a_controller(env):
    assert env.observation_keys == OBSERVABLES + HIDDEN
    assert (env.action_space.low, env.action_space.high) == ([0.0], [0.2])
    observation, info = env.reset(6001)
    assert info == {"seed": 6001}
    assert all(isinstance(observation[name], float) for name in ["yeast_share"] + SAMPLE)
    assert (observation["clock"], observation["feed_left"], observation["feed_pump"]) == (
        0.0, 9.6, 0.0)
    assert (observation["share_age"], observation["sample_age"]) == (0, 0)
    assert all(observation[name] is None for name in RECORD)


def test_the_ages_the_reservoir_and_the_true_values_reach_the_trace_and_no_program(env):
    def act(observation, memory):
        assert set(observation) == set(OBSERVABLES)
        return [0.2], "feed"

    program = types.SimpleNamespace(act=act)
    trace = runtime.run_episode(env, program, 6001, OBSERVABLES, max_steps=26, hidden=HIDDEN)
    assert trace.failure is None and len(trace.steps) == 26
    assert [step.observation["sample_age"] for step in trace.steps] == [*range(24), 0, 1]
    assert [step.observation["share_age"] for step in trace.steps] == [0, 1] * 13
    first, last = trace.steps[0].observation, trace.steps[-1].observation
    assert last["clock"] == pytest.approx(25 / 6) and last["feed_pump"] == 0.2
    assert last["feed_left"] == pytest.approx(9.6 - 25 * 0.2 / 6)
    assert first["true_harvest"] is None and last["true_harvest"] > 0
    # The seed 6001 draws a batch of 11.5 h, which ends with glucose left.
    assert first["true_ecoli"] == pytest.approx(1.1205, abs=1e-4)
    assert first["true_yeast"] == pytest.approx(0.5357, abs=1e-4)
    assert first["true_glucose"] == pytest.approx(3.183, abs=1e-3)
    # The share that a program reads is the true share with an error of 0.013.
    true_share = first["true_yeast"] / (first["true_ecoli"] + first["true_yeast"])
    assert first["yeast_share"] == pytest.approx(true_share, abs=0.05)
    assert all(0.0 <= first[key] <= 1.0 for key in a4_moncks.ENZYMES)
    assert all(step.observation[key] is None for step in trace.steps for key in a4_moncks.DRAWN)
    assert env._episode.values[-2]["harvest_true"] == last["true_harvest"]
    assert sum(step.reward for step in trace.steps) * 1008 == pytest.approx(
        sum(row["harvest_true"] for row in env._episode.values))
    peeking = types.SimpleNamespace(act=lambda o, m: ([o["true_yeast"] * 0.1], "peek"))
    failed = runtime.run_episode(env, peeking, 6001, OBSERVABLES, max_steps=2, hidden=HIDDEN)
    assert failed.failure["category"] == "crashed" and "KeyError" in failed.failure["message"]


def test_the_bridge_knows_no_true_value():
    episode = Episode(a4_moncks.load_task())
    seen = a4_moncks.observe(episode.interface, episode.reset(6001, "training"))
    assert not set(seen) & set(HIDDEN)
    assert not set(a4_moncks.observation_keys(episode.interface, episode.rules)) & set(HIDDEN)


def test_the_loop_cannot_play_a_test_or_a_validation_seed(env):
    for seed in (7001, 7050, 12001, 12050):
        with pytest.raises(EpisodeError, match="training episode must not use it"):
            env.reset(seed)


def test_a_program_reads_the_same_observation_in_the_bridge_as_in_the_loop(env, tmp_path):
    (tmp_path / "program.py").write_text(
        "def act(observation, memory):\n"
        "    memory.setdefault('seen', []).append(dict(observation))\n"
        "    return [0.001 * len(memory['seen'])], 'record'\n")
    trace = runtime.run_episode(env, load_program(tmp_path), 6003, OBSERVABLES, max_steps=30)
    episode = Episode(a4_moncks.load_task())
    controller = bridge.ProgramController(load_program(tmp_path), OBSERVABLES,
                                          a4_moncks.record_keys(episode.rules))
    controller.reset(episode.interface)
    observation = episode.reset(6003, "training")
    for _ in range(30):
        observation = episode.step(controller.act(observation))
    assert controller._memory["seen"] == [step.observation for step in trace.steps]


def test_the_bridge_refuses_what_the_runtime_would_reject(tmp_path):
    episode = Episode(a4_moncks.load_task())
    for body in ("return [0.25], 'x'", "return [0.1]", "return [0.1, 0.1], 'x'"):
        (tmp_path / "program.py").write_text(f"def act(observation, memory):\n    {body}\n")
        controller = bridge.ProgramController(load_program(tmp_path), ["clock"], [])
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
    assert (setup.score, setup.failure) == ("coexist_harvest", "failed")
    assert [rule["name"] for rule in setup.rules] == ["own_memory", "observation_only"]
    found = {name for name in dir(checks) if name.startswith("check_")}
    assert {f"check_{milestone['name']}" for milestone in setup.milestones} == found
    coders = setup.roles["coders"]
    assert [entry["pair"] for entry in coders].count("write") == setup.explore * setup.writers
    agents = [*coders, setup.roles["coordinator"], setup.roles["skill_agent"]]
    assert not any("fable" in entry["model"] or "gpt" in entry["model"] for entry in agents)
    assert all(entry["model"] in setup.prices for entry in agents)
    assert {entry["backend"] for entry in coders} <= {"agy", "claude"}


def test_a_mark_needs_every_episode_to_keep_both_species():
    def trace(score, failed):
        return types.SimpleNamespace(final_observation={"coexist_harvest": score,
                                                        "failed": failed})

    assert checks.mark(0.25)([trace(0.26, False), trace(0.25, False)])
    assert not checks.mark(0.25)([trace(0.26, False), trace(0.23, False)])
    assert not checks.mark(0.10)([trace(0.26, False), trace(0.0, True)])
    assert not checks.mark(0.10)([trace(0.26, False), types.SimpleNamespace(final_observation=None)])


@pytest.mark.slow
def test_fixed_schedules_score_what_the_task_publishes_alone_and_in_a_lane():
    env = a4_moncks.Coexist(backend="jax")
    pulses = load_program(FOLDER / "programs" / "pulses_10h5")
    scores = {}
    for name, seed in (("hold", 6001), ("hold", 6004), ("pulses", 6001), ("pulses", 6004)):
        observation, _ = env.reset(seed)
        memory, decisions = {}, 0
        while True:
            action = [0.05] if name == "hold" else pulses.act(observation, memory)[0]
            observation, reward, terminated, truncated, info = env.step(action)
            decisions += 1
            if terminated or truncated:
                break
        assert (truncated, info, decisions) == (True, {"outcome": "horizon"}, 1008)
        assert observation["failed"] is False and observation["lost_a_species"] == 0.0
        scores[name, seed] = observation
    # TASK.md: 0.05 L/h scores 0.225 to 0.240 with a lowest yeast of 0.27 to 0.35, and the seed
    # 6004 scores about 0.01 more; the pulses score 0.263 to 0.276 with 0.32 to 0.38.
    assert scores["hold", 6001]["coexist_harvest"] == pytest.approx(0.2253, abs=5e-5)
    assert scores["hold", 6004]["coexist_harvest"] == pytest.approx(0.2397, abs=5e-5)
    assert scores["hold", 6001]["lowest_yeast"] == pytest.approx(0.272, abs=1e-3)
    assert scores["hold", 6001]["feed_used"] == pytest.approx(8.4)
    assert scores["pulses", 6001]["coexist_harvest"] == pytest.approx(0.2645, abs=5e-5)
    assert scores["pulses", 6004]["coexist_harvest"] == pytest.approx(0.2760, abs=5e-5)
    assert scores["pulses", 6004]["feed_used"] == pytest.approx(9.6)
    assert scores["hold", 6001]["batch_hours"] == pytest.approx(11.5, abs=0.01)
    assert scores["hold", 6001]["death_yeast"] / 0.0138539299165887 == pytest.approx(0.879, abs=1e-3)
    lanes = env.lanes(2)
    lanes.reset([6001, 32001])
    while True:
        results = lanes.step([[0.05], [0.05]])
        if all(result[2] or result[3] for result in results):
            break
    alone, lane = scores["hold", 6001], results[0][0]
    assert lane["coexist_harvest"] == pytest.approx(alone["coexist_harvest"], rel=1e-9)
    assert lane["lowest_yeast"] == pytest.approx(alone["lowest_yeast"], rel=1e-9)
    assert set(lane) == set(alone)
    # The lane 1 of this pair loses its yeast at 0.05 L/h: the record says so and the score is 0.
    other = results[1][0]
    assert other["failed"] is True and other["coexist_harvest"] == 0.0 and other["harvest"] > 0.2
    assert other["lowest_yeast"] < 0.25 and other["hours_to_first_loss"] < 168.0
