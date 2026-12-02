"""The task three_pump of microbesGYM's environment a3_syntgut as a soft_control_loop environment.

microbesGYM is a benchmark of microbial control problems. Its environment a3_syntgut is a model of
a small reactor with three species of human gut bacteria, and its task three_pump asks a
controller to feed that reactor with three pumps so that the community makes as much butyrate as
possible (TASK.md of the task in the microbesGYM repository). The benchmark runs every controller
through one class, mgym_bench.episode.Episode, which gives a controller the readings of its
sensors and computes the score from the true state of the simulation. This module wraps that class
and changes nothing of the task. A program of the loop is then a controller of the benchmark: it
gets what the task gives a controller, and it is scored by the benchmark's own code. The module
follows a2_mfc.py of the plugin a2_mfc, which wraps the task harvest in the same way.

What the wrapper adapts:

- Action: a list of three numbers, the flows that the program asks for the pyruvate pump, the
  glucose pump and the trehalose pump, in mL/h, in the order of the task. The bounds of the
  action space are the limits of the three pumps, 0 and 6 mL/h.
- Observation: a dict with the newest reading of each of the task's twelve sensors under the id
  and in the unit of the task; panel_age and share_age; and the value at which each pump stands.
- The three kinds of sensors. ph is read at every decision. The eight sensors of the panel
  (panel_trehalose to panel_butyrate) are measured in one sample, at hour 0, every 24 h to hour
  336 and then every 48 h. The three shares (share_bh, share_bt, share_ri) are counted in one
  sample every 96 h, from hour 96 on. Every result arrives at the hour of its sample, and a
  program keeps the newest one until the next. panel_age is the number of decisions (hours) since
  the newest sample of the panel, and share_age the same for the composition; share_age is None
  before hour 96.
- A result without a number. A value of the panel below 0.02 mM is reported as below the limit,
  and a composition with too few living cells detects nothing (Reading.below_limit of the
  benchmark). Such a reading is None here, as in the benchmark, while the age of its sample is a
  number. So a panel value that is None says "below 0.02 mM" (the panel always has a sample), and
  a share that is None with a share_age that is a number says "nothing detected".
- Reward: the butyrate that the community made in the decision, in umol, the true value that the
  score adds up. The score of the task is the sum of this number over the 2400 decisions, so the
  total reward of an episode is its score. The benchmark provides the true value for one use, the
  reward of a controller that learns (mgym_bench.episode, "The true values, for training"). A
  program never gets the reward.
- Episode record: the task's metric of the episode, butyrate_total, and failed. They are None at
  every step and are filled in only in the observation that ends the episode, which no program
  acts on. butyrate_total is the score. failed is True when the episode is not a success by the
  rules of the task. The task has no rule for a failure of the reactor, so an episode fails only
  when the engine could not compute a decision and the episode did not run all its decisions. A
  reactor that lost Roseburia intestinalis runs to its end and makes almost no butyrate.
- End: an episode has 2400 decisions and no state of the reactor ends it earlier. It is truncated
  after its last decision. It is terminated only when the engine could not compute a decision.
- True values (TRUE, DRAWN and GONE): what stands behind the sensors, for the agents of the loop
  and never for a program. The benchmark lets a training read the true state of the system and
  the values that are drawn for an episode, as long as the controller reads only its sensors
  (README of mgym-bench, "Rules for a fair comparison"; allowed by the maintainer for trainings
  on 2026-11-23, and for the agents of the loop of a1_adm1 on 2026-11-24, whose setup this plugin
  takes as its template through a2_mfc). Every episode of the loop is a training episode. The
  keys of TRUE give, at every decision, the state in which the decision is taken: the butyrate
  made in the last decision, the living cells of each species and some of their states, and the
  true concentrations of the ten metabolites, of which a program reads eight with an error and
  rarely, and two never. The keys of DRAWN give what was drawn for the episode: the inoculum of
  each species and the strength of each reservoir. The keys of GONE give the hour at which
  Blautia hydrogenotrophica and Roseburia intestinalis died out, or None for a species that was
  alive at the end. DRAWN and GONE are None at every step and filled in with the episode record.
- Lanes: the benchmark's engine can solve many episodes in one call, each in a lane, and the
  benchmark's own searches run their training episodes that way (mgym_bench.training.batch).
  ThreePump.lanes gives the loop the same: several training episodes side by side, each with the
  readings, the reward, the record and the true values that one episode has here, read with the
  benchmark's own functions. The episode of a lane is fixed by its seed and by the number of the
  lane. Lane 0 plays the episode that the seed has when it is played alone, and every other lane
  plays another training episode of the task, drawn in the way the task draws its training
  episodes (mgym_bench.training.batch, "Which episodes the lanes run"). Lanes run on the backend
  jax only.

Rules:
- reset starts every episode in the benchmark's split training. The benchmark refuses a seed of
  its development split (7001 to 7050) or of its final split (12001 to 12050) there, so the loop
  cannot play a test or a validation seed.
- What observe returns holds nothing that the task withholds from a controller: no hour, no count
  of decisions, no length of the episode, no seed and no true value. The task gives a controller
  no clock (TASK.md, "What a controller is told, and what it is not"). The ages of the panel and
  of the composition are part of every reading of the benchmark (Reading.age), and the task says
  that the schedule of the panel lets every controller tell the first 336 h from the rest.
- The true values are no part of what observe returns. ThreePump adds them to the observation
  under the keys of TRUE, DRAWN and GONE, and the setup names every one of these keys as hidden,
  so the loop records them and gives them to no program (the runtime module of soft_control_loop).
- The butyrate made and the record are the benchmark's own values of the score (Episode.values).
  The other true values are read from the state of the engine's episode, which Episode keeps in a
  private attribute; the benchmark's trainings read the same state (mgym_bench.training.lanes).
  The butyrate made has no value before the first decision has run.
- The task, its sensors, its score and its seeds are read from the microbesGYM repository at run
  time and are never copied here. The README names the commit that the plugin was tested with.

This module defines ENVIRONMENT and TASK, the ids of the wrapped task; SPLIT, the split of every
episode of the loop; AGES and FAILED, the keys that the wrapper adds to those of the task;
BACKEND, the default solver; TRUE, DRAWN and GONE, the keys of the true values with what each one
is; load_task; record_keys and observation_keys; observe; record_of; the environment class
ThreePump; and Lanes, which plays several training episodes side by side.
"""
import math

import numpy as np

from soft_control_loop.environments import Box, Environment

from mgym_bench import registry, run, score, tasks
from mgym_bench.episode import (
    Episode, Observation, SettingsReader, _to_engine, interface_of, readings_of,
)
from mgym_bench.training.lanes import theta_defaults
from mgym_engine.rl.observations import observation_layout

ENVIRONMENT = "a3_syntgut"
TASK = "three_pump"
SPLIT = "training"
# The sensors that are not read at every decision, by the first part of their id, with the key of
# the age of their newest sample.
AGES = {"panel": "panel_age", "share": "share_age"}
FAILED = "failed"
BACKEND = "reference"
MADE = "butyrate_made"
# One unit of a population in the model document is 1e8 cells, so 1 unit per mL is 1e5 cells/uL.
CELLS_PER_UL = 1e5
LIVING = {"bh": ("xa", "xb", "xc"), "bt": ("xe", "xf", "xg"), "ri": ("xi", "xj", "xk")}
STATES = {"true_bh_glucose_mode": "xb", "true_bh_inactive": "xc", "true_bt_mannose_mode": "xf",
          "true_ri_lactate_mode": "xj", "true_ri_inactive": "xk"}
FIRST = {"inoculum_bh": "xa", "inoculum_bt": "xe", "inoculum_ri": "xi"}
METABOLITES = ("trehalose", "pyruvate", "glucose", "glutamate", "lactate", "acetate", "mannose",
               "succinate", "formate", "butyrate")
# The nominal strength of each reservoir in its own carbon source, mM (ENV.md, "Medium and
# reservoirs"), by which the place of the drawn strength is found among the engine's values.
RESERVOIRS = {"pyruvate_reservoir": 24.410452284, "glucose_reservoir": 26.7538664040,
              "trehalose_reservoir": 2.0535392649}
TRUE = {
    "true_butyrate_made": "the butyrate that the community made in the last decision, umol, "
                          "which is what the score adds up",
    "true_bh": "the living cells of Blautia hydrogenotrophica, cells/uL (its two active modes "
               "and its inactive state; 0 once it has died out)",
    "true_bt": "the living cells of Bacteroides thetaiotaomicron, cells/uL",
    "true_ri": "the living cells of Roseburia intestinalis, cells/uL",
    "true_bh_glucose_mode": "the cells of Bh in its glucose mode (xb), cells/uL, the mode in "
                            "which it takes glucose and pyruvate",
    "true_bh_inactive": "the inactive cells of Bh (xc), cells/uL",
    "true_bt_mannose_mode": "the cells of Bt in its mannose mode (xf), cells/uL",
    "true_ri_lactate_mode": "the cells of Ri in its lactate mode (xj), cells/uL, which grows "
                            "slowly",
    "true_ri_inactive": "the inactive cells of Ri (xk), cells/uL",
    **{f"true_{name}": f"the true concentration of {name} in the liquid, mM"
       for name in METABOLITES},
}
DRAWN = {
    "inoculum_bh": "the cells of Bh at hour 0 of this episode, cells/uL",
    "inoculum_bt": "the cells of Bt at hour 0 of this episode, cells/uL",
    "inoculum_ri": "the cells of Ri at hour 0 of this episode, cells/uL",
    "pyruvate_reservoir": "the pyruvate in the pyruvate reservoir of this episode, mM",
    "glucose_reservoir": "the glucose in the glucose reservoir of this episode, mM",
    "trehalose_reservoir": "the trehalose in the trehalose reservoir of this episode, mM",
}
GONE = {
    "bh_gone_hour": "the hour at which Bh had died out in this episode, None if it was alive at "
                    "the end",
    "ri_gone_hour": "the hour at which Ri had died out in this episode, None if it was alive at "
                    "the end",
}
ONCE = {**DRAWN, **GONE}


def load_task():
    """Read and check the task from the microbesGYM repository and return it."""
    return tasks.load(registry.get(ENVIRONMENT), TASK)


def _groups(interface):
    """Return, for each key of AGES, the ids of the sensors of that group.

    Raise ValueError unless every sensor that is not read at every decision without a delay is in
    one group, and the sensors of a group share one schedule, since a group has one age.
    """
    groups = {name: [] for name in AGES}
    for sensor in interface.sensors:
        if sensor.every == 1 and sensor.delay == 0 and not sensor.changes and sensor.at_start:
            continue
        name = sensor.id.split("_", 1)[0]
        if name not in groups:
            raise ValueError(f"the sensor {sensor.id} of the task is in no group of {list(AGES)}")
        groups[name].append(sensor)
    for name, sensors in groups.items():
        if len({(s.every, s.delay, s.changes, s.at_start) for s in sensors}) != 1:
            raise ValueError(f"the sensors of the group {name} no longer share one schedule")
    return {name: [sensor.id for sensor in sensors] for name, sensors in groups.items()}


def record_keys(rules):
    """Return the keys of the episode record: the ids of the task's metrics, then failed."""
    return [metric.id for metric in rules.metrics] + [FAILED]


def observation_keys(interface, rules):
    """Return every key of an observation, in order: the sensors, the two ages, the pumps and the
    episode record."""
    return ([sensor.id for sensor in interface.sensors] + list(AGES.values())
            + [actuator.id for actuator in interface.actuators] + record_keys(rules))


def observe(interface, observation, record=None):
    """Return the observation dict of a program from an observation of the benchmark.

    interface is what the benchmark tells a controller about the task, and observation what it
    gives a controller at one decision (mgym_bench.episode.Interface and Observation). The dict
    holds the value of each sensor's newest reading, the age of the newest sample of the panel
    and of the composition, and the setting of each pump. With a record, the dict of the episode
    record, it also holds the record's values; without one, the keys of the record are left out.
    """
    result = {sensor.id: observation.readings[sensor.id].value for sensor in interface.sensors}
    for name, ids in _groups(interface).items():
        ages = {observation.readings[sensor].age for sensor in ids}
        if len(ages) != 1:
            raise ValueError(f"the readings of the group {name} have different ages: "
                             f"{sorted(map(str, ages))}")
        result[AGES[name]] = ages.pop()
    for actuator in interface.actuators:
        result[actuator.id] = float(observation.settings[actuator.id])
    return {**result, **(record or {})}


def record_of(result):
    """Return the episode record from the metrics of an ended episode of the benchmark
    (mgym_bench.score.EpisodeScore): each metric by its id, and failed."""
    return {**{name: float(value) for name, value in result.metrics.items()},
            FAILED: not result.success}


def _number(value):
    """Return value as a float, or None when it is not a finite number."""
    value = float(value)
    return value if math.isfinite(value) else None


class _Engine:
    """Where the true values stand in the state of the engine's episode of the task.

    core is the engine's compiled environment of the task, which one episode and a batch of
    lanes both have, and document the task document.
    """

    def __init__(self, core, document):
        engine = core.ir
        spaces, offsets = engine.spaces, engine.layout.offsets
        self._volume = offsets["V"][0]
        self._components = {name: offsets["N"][0] + i for i, name in enumerate(spaces.components)}
        self._cells = {name: offsets["B"][0] + i for i, name in enumerate(spaces.subpopulations)}
        missing = [name for name in METABOLITES if name not in self._components] + [
            name for names in LIVING.values() for name in names if name not in self._cells]
        if missing:
            raise ValueError(f"the model no longer has {missing}")
        self._per_mm = 1.0 / engine.unit_scales["mM"]
        self._per_ul = CELLS_PER_UL / engine.unit_scales["cells/mL"]
        defaults = np.asarray(theta_defaults(engine), dtype=float) * self._per_mm
        self._reservoirs = {}
        for key, nominal in RESERVOIRS.items():
            places = np.flatnonzero(np.abs(defaults - nominal) < 1e-6 * nominal)
            if len(places) != 1:
                raise ValueError(f"the nominal strength of the {key} no longer stands at one "
                                 f"place among the values of the engine")
            self._reservoirs[key] = int(places[0])
        rules = document["extensions"]["mgym/score"]
        terms = rules["rules"][rules["score"]]["terms"]
        if len(terms) != 1 or terms[0]["variable"] != MADE:
            raise ValueError("the score of the task is no longer the butyrate made alone")

    def living(self, state):
        """Return the living cells of each species of state, cells/uL, by "bh", "bt" and "ri"."""
        amounts = np.asarray(state.y, dtype=float)
        return {name: float(sum(amounts[self._cells[part]] for part in parts))
                / amounts[self._volume] * self._per_ul for name, parts in LIVING.items()}

    def first(self, state):
        """Return the inoculum of each species from state, the first state of an episode, by the
        first three keys of DRAWN, cells/uL."""
        amounts = np.asarray(state.y, dtype=float)
        return {key: _number(amounts[self._cells[name]] / amounts[self._volume] * self._per_ul)
                for key, name in FIRST.items()}

    def true(self, state, now):
        """Return the true values of state, the state of an episode of the engine, by the keys
        of TRUE.

        now holds the true values of the score for the last decision, or is empty before the
        first decision has run.
        """
        amounts = np.asarray(state.y, dtype=float)
        volume = amounts[self._volume]
        true = {
            "true_butyrate_made": now.get(MADE),
            **{f"true_{name}": sum(amounts[self._cells[part]] for part in parts)
               / volume * self._per_ul for name, parts in LIVING.items()},
            **{key: amounts[self._cells[name]] / volume * self._per_ul
               for key, name in STATES.items()},
            **{f"true_{name}": amounts[self._components[name]] / volume * self._per_mm
               for name in METABOLITES},
        }
        return {key: None if true[key] is None else _number(true[key]) for key in TRUE}

    def once(self, state, first, gone):
        """Return what is given once per episode, by the keys of DRAWN and GONE. first is the
        inoculum that the first state of the episode showed, and gone the hours at which Bh and
        Ri had died out, by "bh" and "ri"."""
        theta = np.asarray(state.theta, dtype=float)
        drawn = {**first, **{key: _number(theta[place] * self._per_mm)
                             for key, place in self._reservoirs.items()}}
        return {**{key: drawn[key] for key in DRAWN},
                "bh_gone_hour": gone.get("bh"), "ri_gone_hour": gone.get("ri")}


def _mark_gone(gone, living, hour):
    """Note in gone the hour at which a species of living, the living cells by species, is first
    found with no living cell."""
    for name in ("bh", "ri"):
        if name not in gone and living[name] <= 0.0:
            gone[name] = hour


class ThreePump(Environment):
    """One episode of a3_syntgut/three_pump at a time: 2400 decisions, one every hour.

    backend is the solver of the benchmark's engine, "reference" or "jax". The observation holds
    the keys of observation_keys and then those of TRUE, DRAWN and GONE, which a setup must name
    as hidden (see the rules of this module).
    """

    def __init__(self, backend=BACKEND):
        super().__init__()
        self._backend = backend
        self._episode = Episode(load_task(), backend=backend)
        interface, rules = self._episode.interface, self._episode.rules
        self.action_space = Box([actuator.low for actuator in interface.actuators],
                                [actuator.high for actuator in interface.actuators])
        self.observation_keys = observation_keys(interface, rules) + [*TRUE, *ONCE]
        self._actuators = [actuator.id for actuator in interface.actuators]
        self._empty = dict.fromkeys(record_keys(rules))
        self._engine = _Engine(self._episode._env.core, self._episode.task.document)
        self._decisions = 0
        self._first, self._gone = {}, {}
        self._lanes = {}

    def reset(self, seed=None):
        """Start the training episode of seed and return (observation, info)."""
        observation = self._episode.reset(seed, SPLIT)
        self._decisions = 0
        self._first = self._engine.first(self._episode._env.state)
        self._gone = {}
        found = observe(self._episode.interface, observation, self._empty)
        return {**found, **self._true(), **dict.fromkeys(ONCE)}, {"seed": seed}

    def lanes(self, count):
        """Return count lanes that play training episodes of the task side by side (see Lanes
        and the top of this module). The lanes of one count are built once and kept. Raise
        ValueError on another backend than jax, which is the one that solves lanes."""
        if self._backend != "jax":
            raise ValueError(f"lanes run on the backend jax, and this environment has the "
                             f"backend {self._backend}")
        if count not in self._lanes:
            self._lanes[count] = Lanes(self._episode.task, count)
        return self._lanes[count]

    def _true(self):
        """Return the true values of the state in which the episode stands, by the keys of TRUE."""
        values = self._episode.values
        now = values[-1] if len(values) == self._decisions and values else {}
        return self._engine.true(self._episode._env.state, now)

    def step(self, action):
        """Run one decision with the three flows of action and return (observation, reward,
        terminated, truncated, info).

        The reward is 0.0 for a decision that the engine could not compute. info gives the
        outcome of an episode that has ended, as the benchmark names it.
        """
        observation = self._episode.step(dict(zip(self._actuators, action)))
        values = self._episode.values
        computed = len(values) > self._decisions
        self._decisions = len(values)
        reward = float(values[-1][MADE]) if computed else 0.0
        state = self._episode._env.state
        _mark_gone(self._gone, self._engine.living(state), self._decisions)
        interface = self._episode.interface
        if not self._episode.ended:
            found = observe(interface, observation, self._empty)
            return ({**found, **self._true(), **dict.fromkeys(ONCE)}, reward, False, False, {})
        result = self._episode.result()
        horizon = result.outcome == "horizon"
        found = observe(interface, observation, record_of(result))
        once = self._engine.once(state, self._first, self._gone)
        return ({**found, **self._true(), **once}, reward, not horizon, horizon,
                {"outcome": result.outcome})


class _Lane:
    """One lane of a batch, in the form in which the benchmark's score rules read an
    environment (mgym_bench.score.ScoreRules.read): its state, the compiled model that all
    lanes share, and the time at which its episode stands."""

    def __init__(self, env, lane):
        self._env, self._lane = env, lane

    @property
    def state(self):
        """The state of the episode of the lane."""
        return self._env.lane_state(self._lane)

    @property
    def core(self):
        """The compiled environment of the batch."""
        return self._env.core

    @property
    def simulated_time(self):
        """The time of the boundary at which the episode of the lane stands, in hours."""
        return float(self._env.core.program.bounds[self.state.decision])


class Lanes:
    """Several training episodes of a3_syntgut/three_pump side by side, one in each lane.

    task is the task and count the number of lanes. What a lane gives is what ThreePump gives
    for one episode: the same keys, the same reward and, at the end, the same record. The
    readings and the settings come from the benchmark's own functions (readings_of and
    SettingsReader), and the true values of the score and the record from its score rules, as in
    mgym_bench.training.batch.BatchEpisodes. A seed of the development or of the final split
    is refused.
    """

    def __init__(self, task, count):
        from mgym_engine.rl.vector import VecGymEnv

        self._task, self._count = task, count
        self._interface, self._rules = interface_of(task), score.of(task)
        self._env = VecGymEnv(tasks.compose(task), task.model, num_envs=count)
        self._layout = observation_layout(self._env.core.plans)
        self._settings = SettingsReader(task, self._interface, self._env.core)
        self._views = [_Lane(self._env, lane) for lane in range(count)]
        self._actuators = list(self._interface.actuators)
        self._engine = _Engine(self._env.core, task.document)
        self._empty = dict.fromkeys(record_keys(self._rules))
        self._withheld = {other: frozenset(run.seeds_of(task, other))
                          for other in ("development", "final")}
        self._decisions = int(self._rules.decisions)
        self._rows, self._before, self._ended, self._asked = [], [], [], None
        self._first, self._gone = [], []

    def _observed(self, lane, vector, record=None):
        """Return the observation of lane from its vector of the engine, with the true values
        of its state, and with record and what is given once per episode when the episode has
        ended."""
        state = self._env.lane_state(lane)
        observation = Observation(readings=readings_of(self._interface.sensors, self._layout,
                                                       vector),
                                  settings=self._settings.read(state))
        found = observe(self._interface, observation, record or self._empty)
        now = self._rows[lane][-1] if self._rows[lane] else {}
        once = (self._engine.once(state, self._first[lane], self._gone[lane]) if record
                else dict.fromkeys(ONCE))
        return {**found, **self._engine.true(state, now), **once}

    def reset(self, seeds):
        """Start in each lane the training episode of its seed and return the first observation
        of each lane. Raise ValueError unless there is one seed for each lane, and for a seed
        of the development or of the final split."""
        seeds = [int(seed) for seed in seeds]
        if len(seeds) != self._count:
            raise ValueError(f"{self._count} lanes need {self._count} seeds, not {len(seeds)}")
        for other, taken in self._withheld.items():
            found = sorted(set(seeds) & taken)
            if found:
                raise ValueError(f"the seed {found[0]} is a seed of the split {other} of the "
                                 f"task; a training episode must not use it")
        if self._rules.at_start:
            raise ValueError("the score of the task reads values at the start of an episode, "
                             "which these lanes do not read")
        vectors, _ = self._env.reset(seed=seeds, options={"split": SPLIT})
        self._rows = [[] for _ in range(self._count)]
        self._ended = [False] * self._count
        self._before = [self._env.lane_state(lane).y.copy() for lane in range(self._count)]
        self._asked = np.zeros((self._count, len(self._actuators)), dtype=np.float64)
        self._first = [self._engine.first(self._env.lane_state(lane))
                       for lane in range(self._count)]
        self._gone = [{} for _ in range(self._count)]
        return [self._observed(lane, vectors[lane]) for lane in range(self._count)]

    def step(self, actions):
        """Run one decision in every lane and return (observation, reward, terminated,
        truncated, info) for each lane.

        actions holds for each lane the three flows that its program asks for, or None for a
        lane whose episode has ended or whose program has failed. Such a lane keeps the flows
        that it was last asked for, since the engine solves every lane, and None is returned
        for it. The reward is 0.0 for a decision that the engine could not compute, which
        ends the episode of that lane as terminated.
        """
        for lane, action in enumerate(actions):
            if action is None:
                self._ended[lane] = True
                continue
            for position, actuator in enumerate(self._actuators):
                self._asked[lane, position] = _to_engine(actuator, float(action[position]))
        vectors, _, terminated, truncated, info = self._env.step(self._asked)
        failures = np.asarray(info["solver_statistics"]["failure_reason"])
        results = []
        for lane in range(self._count):
            if self._ended[lane]:
                results.append(None)
                continue
            state = self._env.lane_state(lane)
            failed, reward = int(failures[lane]) != 0, 0.0
            if not failed:
                try:
                    values = self._rules.read(self._views[lane], self._before[lane])
                except score.READ_ERRORS:
                    failed = True
                else:
                    if all(math.isfinite(value) for value in values.values()):
                        self._rows[lane].append(values)
                        reward = float(values[MADE])
                    else:
                        failed = True
            self._before[lane] = state.y.copy()
            _mark_gone(self._gone[lane], self._engine.living(state), int(state.decision))
            outcome = ("numerical_failure" if failed else "terminated" if terminated[lane]
                       else "horizon" if state.decision == self._decisions
                       else "truncated" if truncated[lane] else None)
            if outcome is None:
                results.append((self._observed(lane, vectors[lane]), reward, False, False, {}))
                continue
            self._ended[lane] = True
            if self._rows[lane]:
                record = record_of(self._rules.episode(self._rows[lane], outcome, {}))
            else:
                record = {**self._empty, FAILED: True}
            horizon = outcome == "horizon"
            results.append((self._observed(lane, vectors[lane], record), reward, not horizon,
                            horizon, {"outcome": outcome}))
        return results
