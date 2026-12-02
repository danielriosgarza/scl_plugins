"""Tests of the a3_syntgut plugin against microbesGYM's own code and the numbers of its TASK.md.

The fast tests play a few decisions on the backend reference. The tests marked slow play whole
episodes of 2400 decisions on the backend jax, about half a minute each with the build, and
compare the scores with the numbers that TASK.md publishes for the reference setting ("What
trial episodes show"): 29,023 umol on the seed 6001, where Bh dies out at hour 413.
"""

import types
from pathlib import Path

import pytest
from mgym_bench.episode import Episode, EpisodeError
from soft_control_loop import config, runtime
from soft_control_loop.programs import load_program

import a3_syntgut
import bridge
import checks

FOLDER = Path(__file__).parent.parent
PANEL = ["panel_trehalose", "panel_pyruvate", "panel_glucose", "panel_lactate", "panel_acetate",
         "panel_succinate", "panel_formate", "panel_butyrate"]
SHARES = ["share_bh", "share_bt", "share_ri"]
PUMPS = ["pyruvate_pump", "glucose_pump", "trehalose_pump"]
RECORD = ["butyrate_total", "failed"]
# What a program receives: the readings, the two ages, the three pumps and the episode record.
# The environment also returns the true values, which the setup hides.
OBSERVABLES = ["ph"] + PANEL + SHARES + ["panel_age", "share_age"] + PUMPS + RECORD
HIDDEN = [*a3_syntgut.TRUE, *a3_syntgut.ONCE]
REFERENCE = [1.087, 0.889, 0.274]


@pytest.fixture(scope="module")
def env():
    return a3_syntgut.ThreePump()


def test_the_observation_holds_what_the_task_gives_a_controller(env):
    assert env.observation_keys == OBSERVABLES + HIDDEN
    assert (env.action_space.low, env.action_space.high) == ([0.0] * 3, [6.0] * 3)
    observation, info = env.reset(6001)
    assert info == {"seed": 6001}
    assert isinstance(observation["ph"], float)
    assert all(isinstance(observation[name], float) for name in PANEL[:-1])
    # Butyrate at hour 0 is 0.0037 mM, below the reporting limit of 0.02 mM.
    assert observation["panel_butyrate"] is None and observation["panel_age"] == 0
    assert all(observation[name] is None for name in SHARES + ["share_age"] + RECORD)
    assert [observation[name] for name in PUMPS] == REFERENCE


def test_the_panel_ages_and_the_true_values_reach_the_trace_and_no_program(env):
    def act(observation, memory):
        assert set(observation) == set(OBSERVABLES)
        return REFERENCE, "feed"

    program = types.SimpleNamespace(act=act)
    trace = runtime.run_episode(env, program, 6001, OBSERVABLES, max_steps=26, hidden=HIDDEN)
    assert trace.failure is None and len(trace.steps) == 26
    ages = [step.observation["panel_age"] for step in trace.steps]
    assert ages == [*range(24), 0, 1]
    first, last = trace.steps[0].observation, trace.steps[-1].observation
    assert first["true_butyrate_made"] is None and last["true_butyrate_made"] > 0
    # Seed 6001 draws 233, 129 and 163 cells/uL (TASK.md, "What trial episodes show").
    assert [round(first[key]) for key in ("true_bh", "true_bt", "true_ri")] == [233, 129, 163]
    assert first["true_glucose"] == pytest.approx(8.917955468, rel=1e-9)
    assert first["true_mannose"] == pytest.approx(1.0) and first["true_glutamate"] == 1.0
    assert all(step.observation[key] is None for step in trace.steps for key in a3_syntgut.ONCE)
    assert env._episode.values[-2]["butyrate_made"] == last["true_butyrate_made"]
    assert sum(step.reward for step in trace.steps) == pytest.approx(
        sum(row["butyrate_made"] for row in env._episode.values))
    peeking = types.SimpleNamespace(act=lambda o, m: ([o["true_bh"], 0.0, 0.0], "peek"))
    failed = runtime.run_episode(env, peeking, 6001, OBSERVABLES, max_steps=2, hidden=HIDDEN)
    assert failed.failure["category"] == "crashed" and "KeyError" in failed.failure["message"]


def test_the_bridge_knows_no_true_value():
    episode = Episode(a3_syntgut.load_task())
    seen = a3_syntgut.observe(episode.interface, episode.reset(6001, "training"))
    assert not set(seen) & set(HIDDEN)
    assert not set(a3_syntgut.observation_keys(episode.interface, episode.rules)) & set(HIDDEN)


def test_the_loop_cannot_play_a_test_or_a_validation_seed(env):
    for seed in (7001, 7050, 12001, 12050):
        with pytest.raises(EpisodeError, match="training episode must not use it"):
            env.reset(seed)


def test_a_program_reads_the_same_observation_in_the_bridge_as_in_the_loop(env, tmp_path):
    (tmp_path / "program.py").write_text(
        "def act(observation, memory):\n"
        "    memory.setdefault('seen', []).append(dict(observation))\n"
        "    return [1.0 + 0.01 * len(memory['seen']), 0.9, 0.3], 'record'\n")
    trace = runtime.run_episode(env, load_program(tmp_path), 6003, OBSERVABLES, max_steps=30)
    episode = Episode(a3_syntgut.load_task())
    controller = bridge.ProgramController(load_program(tmp_path), OBSERVABLES,
                                          a3_syntgut.record_keys(episode.rules))
    controller.reset(episode.interface)
    observation = episode.reset(6003, "training")
    for _ in range(30):
        observation = episode.step(controller.act(observation))
    assert controller._memory["seen"] == [step.observation for step in trace.steps]


def test_the_bridge_refuses_what_the_runtime_would_reject(tmp_path):
    episode = Episode(a3_syntgut.load_task())
    for body in ("return [1.0, 6.5, 0.2], 'x'", "return [1.0, 1.0, 0.2]", "return [1.0], 'x'"):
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
    assert (setup.score, setup.failure) == ("butyrate_total", "failed")
    assert [rule["name"] for rule in setup.rules] == ["no_clock", "own_memory", "observation_only"]
    found = {name for name in dir(checks) if name.startswith("check_")}
    assert {f"check_{milestone['name']}" for milestone in setup.milestones} == found
    coders = setup.roles["coders"]
    assert [entry["pair"] for entry in coders].count("write") == setup.explore * setup.writers
    models = {entry["model"] for entry in [*coders, setup.roles["coordinator"],
                                           setup.roles["skill_agent"]]}
    assert not any("fable" in model or "gpt" in model for model in models)


@pytest.mark.slow
def test_the_reference_setting_scores_what_the_task_publishes_alone_and_in_a_lane():
    env = a3_syntgut.ThreePump(backend="jax")
    observation, _ = env.reset(6001)
    ages = []
    while True:
        observation, reward, terminated, truncated, info = env.step(REFERENCE)
        ages.append((observation["panel_age"], observation["share_age"]))
        if terminated or truncated:
            break
    assert (truncated, info) == (True, {"outcome": "horizon"}) and len(ages) == 2400
    assert observation["butyrate_total"] == pytest.approx(29023, abs=1)
    assert (observation["bh_gone_hour"], observation["ri_gone_hour"]) == (413, None)
    assert observation["failed"] is False
    assert observation["pyruvate_reservoir"] / 24.41045228 == pytest.approx(1.068, abs=0.001)
    # The panel is daily to hour 336 and then every 48 h; the composition is every 96 h.
    assert max(age for age, _ in ages[:336]) == 23 and max(age for age, _ in ages[336:]) == 47
    assert ages[94][1] is None and ages[95][1] == 0 and max(a for _, a in ages[95:]) == 95
    lanes = env.lanes(2)
    lanes.reset([6001, 32001])
    while True:
        results = lanes.step([REFERENCE, REFERENCE])
        if all(result[2] or result[3] for result in results):
            break
    alone, lane = observation, results[0][0]
    assert lane["butyrate_total"] == pytest.approx(alone["butyrate_total"], rel=1e-9)
    assert lane["bh_gone_hour"] == 413 and set(lane) == set(alone)
    assert results[1][0]["butyrate_total"] != lane["butyrate_total"]
