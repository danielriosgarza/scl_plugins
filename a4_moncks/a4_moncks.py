"""The task coexist of microbesGYM's environment a4_moncks as a soft_control_loop environment.

microbesGYM is a benchmark of microbial control problems. Its environment a4_moncks is a model of
a mixed reactor of 1 L in which Escherichia coli and baker's yeast grow together, and its task
coexist asks a controller to run the feed pump of that reactor for a week so that as much biomass
as possible leaves with the effluent while both species stay in the reactor (TASK.md of the task
in the microbesGYM repository). The benchmark runs every controller through one class,
mgym_bench.episode.Episode, which gives a controller the readings of its sensors and computes the
score from the true state of the simulation. This module wraps that class and changes nothing of
the task. A program of the loop is then a controller of the benchmark: it gets what the task
gives a controller, and it is scored by the benchmark's own code. The module follows
a3_syntgut.py of the plugin a3_syntgut, which wraps the task three_pump in the same way.

What the wrapper adapts:

- Action: a list of one number, the rate that the program asks for the feed pump, in L/h. The
  bounds of the action space are the limits of the pump, 0 and 0.2 L/h. The engine cuts the rate
  to what is left in the reservoir of 9.6 L (TASK.md, "The reservoir").
- Observation: a dict with the newest reading of each of the task's seven sensors under the id
  and in the unit of the task; share_age and sample_age; and the rate at which the pump stands,
  after the cut of the reservoir.
- The three kinds of sensors. clock and feed_left are read at every decision and are exact.
  yeast_share is read at every second decision (every 20 minutes). The four sensors of the
  sample (od600, glucose_sample, acetate_sample and ethanol_sample) are read at every 24th
  decision (every 4 hours). Every reading arrives at once, and a program keeps the newest one
  until the next. share_age is the number of decisions since the newest reading of the yeast
  share (0 or 1), and sample_age the same for the sample (0 to 23).
- Reward: the biomass that left with the effluent in the decision, as its share of the score:
  the task's true outflow of biomass of the decision, in gDW/h, divided by the number of
  decisions. The harvest of an episode is the mean of that outflow over its decisions, so the
  total reward of an episode is its harvest without the condition (the metric harvest). The
  score is the harvest if both species stayed and 0 otherwise. The benchmark provides the true
  value for one use, the reward of a controller that learns (mgym_bench.episode, "The true
  values, for training"). A program never gets the reward.
- Episode record: the task's nine metrics of the episode and failed. They are None at every step
  and are filled in only in the observation that ends the episode, which no program acts on.
  coexist_harvest is the score. failed is True when the episode is not a success by the rules of
  the task: a species was below its threshold at a reading (E. coli below 0.40 gDW/L or the
  yeast below 0.25 gDW/L, at hour 0 or at the end of a decision), or the engine could not
  compute a decision.
- End: an episode has 1008 decisions and no state of the reactor ends it earlier. It is truncated
  after its last decision. It is terminated only when the engine could not compute a decision.
- True values (TRUE and DRAWN): what stands behind the sensors, for the agents of the loop and
  never for a program. The benchmark lets a training read the true state of the system and the
  values that are drawn for an episode, as long as the controller reads only its sensors (README
  of mgym-bench, "Rules for a fair comparison"; allowed by the maintainer for trainings on
  2026-11-23, and for the agents of the loop of a1_adm1 on 2026-11-24, whose setup this plugin
  takes as its template through a2_mfc and a3_syntgut). Every episode of the loop is a training
  episode. The keys of TRUE give, at every decision, the state in which the decision is taken:
  the outflow of biomass in the last decision, the biomass of each species, the true
  concentrations of glucose, acetate and ethanol, and the seven enzyme levels, which no
  controller reads. The keys of DRAWN give what was drawn for the episode and still shows in
  the state of the engine: the length of the batch before hour 0 and the two death rates. The
  glucose and the two inocula of the batch are drawn too; what they lead to is the state at
  hour 0, which the keys of TRUE give at the first decision. DRAWN is None at every step and
  filled in with the episode record.
- Lanes: the benchmark's engine can solve many episodes in one call, each in a lane, and the
  benchmark's own searches run their training episodes that way (mgym_bench.training.batch).
  Coexist.lanes gives the loop the same: several training episodes side by side, each with the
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
- What observe returns holds nothing that the task withholds from a controller: no seed, no
  drawn value and no true value. The task gives a controller the time (the sensor clock) and the
  feed left (the sensor feed_left), and its document states the length of an episode.
- The true values are no part of what observe returns. Coexist adds them to the observation
  under the keys of TRUE and DRAWN, and the setup names every one of these keys as hidden, so
  the loop records them and gives them to no program (the runtime module of soft_control_loop).
- The outflow of biomass and the record are the benchmark's own values of the score
  (Episode.values and Episode.result). The other true values are read from the state of the
  engine's episode, which Episode keeps in a private attribute; the benchmark's trainings read
  the same state (mgym_bench.training.lanes). The outflow has no value before the first
  decision has run.
- The task, its sensors, its score and its seeds are read from the microbesGYM repository at run
  time and are never copied here. The README names the commit that the plugin was tested with.

This module defines ENVIRONMENT and TASK, the ids of the wrapped task; SPLIT, the split of every
episode of the loop; AGES and FAILED, the keys that the wrapper adds to those of the task;
BACKEND, the default solver; TRUE and DRAWN, the keys of the true values with what each one is;
load_task; record_keys and observation_keys; observe; record_of; the environment class Coexist;
and Lanes, which plays several training episodes side by side.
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

ENVIRONMENT = "a4_moncks"
TASK = "coexist"
SPLIT = "training"
# The sensors that are not read at every decision, with the key of the age of their newest
# reading. The sensors of one key share one schedule.
AGES = {"yeast_share": "share_age", "od600": "sample_age", "glucose_sample": "sample_age",
        "acetate_sample": "sample_age", "ethanol_sample": "sample_age"}
FAILED = "failed"
BACKEND = "reference"
# The true values of the score that the wrapper reads at each decision (the variables of the
# task's score rules): the outflow of biomass, and the biomass of each species at the reading.
OUTFLOW = "harvest_true"
# The molar masses with which the model document holds the three substances, g/mol (ENV.md,
# "How the model document writes the model").
GRAMS_PER_MOLE = {"glucose": 180.156, "acetate": 59.04, "ethanol": 46.07}
SPECIES = {"true_ecoli": "x_b", "true_yeast": "x_y"}
ENZYMES = {"true_e_b1": ("x_b", "e_b1"), "true_e_b2": ("x_b", "e_b2"),
           "true_e_b3": ("x_b", "e_b3"), "true_e_y1": ("x_y", "e_y1"),
           "true_e_y2": ("x_y", "e_y2"), "true_e_y3": ("x_y", "e_y3"),
           "true_e_y4": ("x_y", "e_y4")}
# The nominal death rates, 1/h (ENV.md, "Parameters"), by which the place of each drawn rate is
# found among the engine's values.
DEATH = {"death_ecoli": 0.00528685403835569, "death_yeast": 0.0138539299165887}
TRUE = {
    "true_harvest": "the biomass of both species that left with the effluent in the last "
                    "decision, as a rate in gDW/h (the mean of the outflow at the start and at "
                    "the end of the decision), whose mean over the episode is the harvest",
    "true_ecoli": "the biomass of E. coli in the reactor, gDW/L",
    "true_yeast": "the biomass of the yeast in the reactor, gDW/L",
    "true_glucose": "the true concentration of glucose, g/L",
    "true_acetate": "the true concentration of acetate, g/L",
    "true_ethanol": "the true concentration of ethanol, g/L",
    "true_e_b1": "the relative enzyme level of E. coli's oxidative glucose pathway, 0 to 1",
    "true_e_b2": "the relative enzyme level of E. coli's fermentative glucose pathway, 0 to 1",
    "true_e_b3": "the relative enzyme level of E. coli's acetate pathway, 0 to 1",
    "true_e_y1": "the relative enzyme level of the yeast's oxidative glucose pathway, 0 to 1",
    "true_e_y2": "the relative enzyme level of the yeast's fermentative glucose pathway, 0 to 1",
    "true_e_y3": "the relative enzyme level of the yeast's acetate pathway, 0 to 1",
    "true_e_y4": "the relative enzyme level of the yeast's ethanol pathway, 0 to 1",
}
DRAWN = {
    "batch_hours": "the length of the batch culture before hour 0 of this episode, h",
    "death_ecoli": "the death rate of E. coli in this episode, 1/h",
    "death_yeast": "the death rate of the yeast in this episode, 1/h",
}


def load_task():
    """Read and check the task from the microbesGYM repository and return it."""
    return tasks.load(registry.get(ENVIRONMENT), TASK)


def _groups(interface):
    """Return, for each key of an age, the ids of the sensors that share it.

    Raise ValueError unless every sensor that is not read at every decision without a delay has
    a key in AGES, and the sensors of one key share one schedule, since a key has one age.
    """
    groups = {key: [] for key in dict.fromkeys(AGES.values())}
    for sensor in interface.sensors:
        if sensor.every == 1 and sensor.delay == 0 and not sensor.changes and sensor.at_start:
            continue
        if sensor.id not in AGES:
            raise ValueError(f"the sensor {sensor.id} of the task has no age among {AGES}")
        groups[AGES[sensor.id]].append(sensor)
    for key, sensors in groups.items():
        if len({(s.every, s.delay, s.changes, s.at_start) for s in sensors}) != 1:
            raise ValueError(f"the sensors of the age {key} no longer share one schedule")
    return {key: [sensor.id for sensor in sensors] for key, sensors in groups.items()}


def record_keys(rules):
    """Return the keys of the episode record: the ids of the task's metrics, then failed."""
    return [metric.id for metric in rules.metrics] + [FAILED]


def observation_keys(interface, rules):
    """Return every key of an observation, in order: the sensors, the two ages, the pump and the
    episode record."""
    return ([sensor.id for sensor in interface.sensors] + list(dict.fromkeys(AGES.values()))
            + [actuator.id for actuator in interface.actuators] + record_keys(rules))


def observe(interface, observation, record=None):
    """Return the observation dict of a program from an observation of the benchmark.

    interface is what the benchmark tells a controller about the task, and observation what it
    gives a controller at one decision (mgym_bench.episode.Interface and Observation). The dict
    holds the value of each sensor's newest reading, the age of the newest reading of the yeast
    share and of the sample, and the rate at which the pump stands. With a record, the dict of
    the episode record, it also holds the record's values; without one, the keys of the record
    are left out.
    """
    result = {sensor.id: observation.readings[sensor.id].value for sensor in interface.sensors}
    for key, ids in _groups(interface).items():
        ages = {observation.readings[sensor].age for sensor in ids}
        if len(ages) != 1:
            raise ValueError(f"the readings of the age {key} have different ages: "
                             f"{sorted(map(str, ages))}")
        result[key] = ages.pop()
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
        components = {name: offsets["N"][0] + i for i, name in enumerate(spaces.components)}
        cells = {name: offsets["B"][0] + i for i, name in enumerate(spaces.subpopulations)}
        quotas = {name: offsets["Q"][0] + i for i, name in enumerate(spaces.quotas)}
        missing = ([name for name in GRAMS_PER_MOLE if name not in components]
                   + [name for name in SPECIES.values() if name not in cells]
                   + [name for name in ENZYMES.values() if name not in quotas])
        if missing:
            raise ValueError(f"the model no longer has {missing}")
        # An amount in mmol over a volume in mL, times the molar mass, is g/L; an amount of
        # biomass in gDW over a volume in mL is 1000 gDW/L.
        self._substances = {f"true_{name}": (place, GRAMS_PER_MOLE[name])
                            for name, place in components.items() if name in GRAMS_PER_MOLE}
        self._species = {key: cells[name] for key, name in SPECIES.items()}
        self._enzymes = {key: quotas[name] for key, name in ENZYMES.items()}
        if engine.unit_scales["mM"] != 0.001 or engine.unit_scales["gDW/L"] != 0.001:
            raise ValueError("the engine no longer counts in mmol, mL and gDW")
        defaults = np.asarray(theta_defaults(engine), dtype=float)
        self._death = {}
        for key, nominal in DEATH.items():
            places = np.flatnonzero(np.abs(defaults - nominal) < 1e-9 * nominal)
            if len(places) != 1:
                raise ValueError(f"the nominal {key} no longer stands at one place among the "
                                 f"values of the engine")
            self._death[key] = int(places[0])

    def true(self, state, now):
        """Return the true values of state, the state of an episode of the engine, by the keys
        of TRUE.

        now holds the true values of the score for the last decision, or is empty before the
        first decision has run.
        """
        amounts = np.asarray(state.y, dtype=float)
        volume = amounts[self._volume]
        true = {
            "true_harvest": now.get(OUTFLOW),
            **{key: amounts[place] / volume * 1000.0 for key, place in self._species.items()},
            **{key: amounts[place] / volume * grams
               for key, (place, grams) in self._substances.items()},
            **{key: amounts[place] for key, place in self._enzymes.items()},
        }
        return {key: None if true[key] is None else _number(true[key]) for key in TRUE}

    def drawn(self, state):
        """Return what was drawn for the episode of state, by the keys of DRAWN."""
        theta = np.asarray(state.theta, dtype=float)
        drawn = {"batch_hours": _number(state.prelude_hours),
                 **{key: _number(theta[place]) for key, place in self._death.items()}}
        return {key: drawn[key] for key in DRAWN}


class Coexist(Environment):
    """One episode of a4_moncks/coexist at a time: 1008 decisions, one every 10 minutes.

    backend is the solver of the benchmark's engine, "reference" or "jax". The observation holds
    the keys of observation_keys and then those of TRUE and DRAWN, which a setup must name as
    hidden (see the rules of this module).
    """

    def __init__(self, backend=BACKEND):
        super().__init__()
        self._backend = backend
        self._episode = Episode(load_task(), backend=backend)
        interface, rules = self._episode.interface, self._episode.rules
        self.action_space = Box([actuator.low for actuator in interface.actuators],
                                [actuator.high for actuator in interface.actuators])
        self.observation_keys = observation_keys(interface, rules) + [*TRUE, *DRAWN]
        self._actuators = [actuator.id for actuator in interface.actuators]
        self._empty = dict.fromkeys(record_keys(rules))
        self._engine = _Engine(self._episode._env.core, self._episode.task.document)
        self._total = int(rules.decisions)
        self._decisions = 0
        self._lanes = {}

    def reset(self, seed=None):
        """Start the training episode of seed and return (observation, info)."""
        observation = self._episode.reset(seed, SPLIT)
        self._decisions = 0
        found = observe(self._episode.interface, observation, self._empty)
        return {**found, **self._true(), **dict.fromkeys(DRAWN)}, {"seed": seed}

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
        """Run one decision with the rate of action and return (observation, reward, terminated,
        truncated, info).

        The reward is 0.0 for a decision that the engine could not compute. info gives the
        outcome of an episode that has ended, as the benchmark names it.
        """
        observation = self._episode.step(dict(zip(self._actuators, action)))
        values = self._episode.values
        computed = len(values) > self._decisions
        self._decisions = len(values)
        reward = float(values[-1][OUTFLOW]) / self._total if computed else 0.0
        state = self._episode._env.state
        interface = self._episode.interface
        if not self._episode.ended:
            found = observe(interface, observation, self._empty)
            return ({**found, **self._true(), **dict.fromkeys(DRAWN)}, reward, False, False, {})
        result = self._episode.result()
        horizon = result.outcome == "horizon"
        found = observe(interface, observation, record_of(result))
        return ({**found, **self._true(), **self._engine.drawn(state)}, reward, not horizon,
                horizon, {"outcome": result.outcome})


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
    """Several training episodes of a4_moncks/coexist side by side, one in each lane.

    task is the task and count the number of lanes. What a lane gives is what Coexist gives for
    one episode: the same keys, the same reward and, at the end, the same record. The readings
    and the settings come from the benchmark's own functions (readings_of and SettingsReader),
    and the true values of the score and the record from its score rules, as in
    mgym_bench.training.batch.BatchEpisodes: the values that the task reads at the start of an
    episode (the biomass of each species at hour 0), and the values at the end of each decision.
    A seed of the development or of the final split is refused.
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
        self._starts = []

    def _observed(self, lane, vector, record=None):
        """Return the observation of lane from its vector of the engine, with the true values
        of its state, and with record and what was drawn for the episode when it has ended."""
        state = self._env.lane_state(lane)
        observation = Observation(readings=readings_of(self._interface.sensors, self._layout,
                                                       vector),
                                  settings=self._settings.read(state))
        found = observe(self._interface, observation, record or self._empty)
        now = self._rows[lane][-1] if self._rows[lane] else {}
        drawn = self._engine.drawn(state) if record else dict.fromkeys(DRAWN)
        return {**found, **self._engine.true(state, now), **drawn}

    def _start(self, lane):
        """Return the values that the task reads at the start of the episode of lane, as
        mgym_bench.score.Record reads them, or None when one cannot be read or is not a finite
        number: the episode of that lane then ends as a numerical failure at its first
        decision."""
        try:
            read = self._rules.read(self._views[lane])
        except score.READ_ERRORS:
            return None
        chosen = {name: float(read[name]) for name in self._rules.at_start}
        return chosen if all(math.isfinite(value) for value in chosen.values()) else None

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
        vectors, _ = self._env.reset(seed=seeds, options={"split": SPLIT})
        self._rows = [[] for _ in range(self._count)]
        self._ended = [False] * self._count
        self._before = [self._env.lane_state(lane).y.copy() for lane in range(self._count)]
        self._asked = np.zeros((self._count, len(self._actuators)), dtype=np.float64)
        self._starts = [self._start(lane) if self._rules.at_start else {}
                        for lane in range(self._count)]
        return [self._observed(lane, vectors[lane]) for lane in range(self._count)]

    def step(self, actions):
        """Run one decision in every lane and return (observation, reward, terminated,
        truncated, info) for each lane.

        actions holds for each lane the rate that its program asks for, as a list of one number,
        or None for a lane whose episode has ended or whose program has failed. Such a lane
        keeps the rate that it was last asked for, since the engine solves every lane, and None
        is returned for it. The reward is 0.0 for a decision that the engine could not compute,
        which ends the episode of that lane as terminated.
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
            failed, reward = int(failures[lane]) != 0 or self._starts[lane] is None, 0.0
            if not failed:
                try:
                    values = self._rules.read(self._views[lane], self._before[lane])
                except score.READ_ERRORS:
                    failed = True
                else:
                    if all(math.isfinite(value) for value in values.values()):
                        self._rows[lane].append(values)
                        reward = float(values[OUTFLOW]) / self._decisions
                    else:
                        failed = True
            self._before[lane] = state.y.copy()
            outcome = ("numerical_failure" if failed else "terminated" if terminated[lane]
                       else "horizon" if state.decision == self._decisions
                       else "truncated" if truncated[lane] else None)
            if outcome is None:
                results.append((self._observed(lane, vectors[lane]), reward, False, False, {}))
                continue
            self._ended[lane] = True
            if self._rows[lane]:
                record = record_of(self._rules.episode(self._rows[lane], outcome,
                                                       self._starts[lane] or {}))
            else:
                record = {**self._empty, FAILED: True}
            horizon = outcome == "horizon"
            results.append((self._observed(lane, vectors[lane], record), reward, not horizon,
                            horizon, {"outcome": outcome}))
        return results
