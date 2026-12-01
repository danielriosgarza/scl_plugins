"""The task harvest of microbesGYM's environment a2_mfc as a soft_control_loop environment.

microbesGYM is a benchmark of microbial control problems. Its environment a2_mfc is a model of a
microbial fuel cell, and its task harvest asks a controller to run that cell with four actuators
for electrical energy (TASK.md of the task in the microbesGYM repository). The benchmark runs
every controller through one class, mgym_bench.episode.Episode, which gives a controller the
readings of its sensors and computes the score from the true state of the simulation. This module
wraps that class and changes nothing of the task. A program of the loop is then a controller of
the benchmark: it gets what the task gives a controller, and it is scored by the benchmark's own
code. The module follows a1_adm1.py of the plugin a1_adm1, which wraps the task loading in the
same way.

What the wrapper adapts:

- Action: a list of four numbers, the values that the program asks for the external resistance
  (ohm), the feed pump (mL/d), the air supply (a share from 0.05 to 1) and the heater (degrees
  C), in the order and in the units of the task. The bounds of the action space are the limits
  of the four actuators. The benchmark converts a value to the engine's scale, the resistance
  through its logarithm.
- Observation: a dict with the newest reading of each of the task's three sensors under the id
  and in the unit of the task; lab_age; and the value at which each actuator stands. A reading
  that has not arrived yet is None, as in the benchmark.
- lab_age: the dissolved COD is sampled at every fourth decision and arrives four decisions
  later. lab_age is the number of decisions since its newest value was sampled, and None before
  the first has arrived. The other two sensors are read at every decision without a delay, so
  their age is always 0 and has no key.
- Reward: the net power of the decision, in mW: the true electrical energy of the decision as a
  mean power, less the heating cost of the decision. The weights are read from the score rule
  of the task document. The score of the task is the mean of this number over decisions 1 to
  480. The benchmark provides these true values for one use, the reward of a controller that
  learns (mgym_bench.episode, "The true values, for training"). A program never gets the reward.
- Episode record: the task's metrics of the episode and failed. They are None at every step and
  are filled in only in the observation that ends the episode, which no program acts on.
  net_power is the score. failed is True when the episode is not a success by the rules of the
  task. The task has no rule for a failure of the cell, so an episode fails only when the
  engine could not compute a decision and the episode did not run all its decisions.
- End: an episode has 592 decisions and no state of the cell ends it earlier. It is truncated
  after its last decision. It is terminated only when the engine could not compute a decision.
- True values (TRUE and DRAWN): what stands behind the sensors, for the agents of the loop and
  never for a program. The benchmark lets a training read the true state of the system and the
  values that are drawn for an episode, as long as the controller reads only its sensors
  (README of mgym-bench, "Rules for a fair comparison"; allowed by the maintainer for trainings
  on 2026-11-23, and for the agents of the loop of a1_adm1 on 2026-11-24, whose setup this
  plugin takes as its template). Every episode of the loop is a training episode. The keys of
  TRUE give, at every decision, the state in which the decision is taken: the true current and
  power of the last decision, the salt factor of the cathode, the charge that has passed, the
  four groups of microorganisms and the inactive biomass of the anode, the fermentable
  substrate, the acetate and the oxygen in the liquid, and the oxidised share of the mediator.
  The keys of DRAWN give what was drawn for the episode: the strength of the feed, the days of
  the two surges, the methanogens at the start, E_max and Q_salt. They are None at every step
  and filled in with the episode record, since they do not change within an episode.
- Lanes: the benchmark's engine can solve many episodes in one call, each in a lane, and the
  benchmark's own searches run their training episodes that way (mgym_bench.training.batch).
  Harvest.lanes gives the loop the same: several training episodes side by side, each with the
  readings, the reward, the record and the true values that one episode has here, read with
  the benchmark's own functions. The episode of a lane is fixed by its seed and by the number
  of the lane. Lane 0 plays the episode that the seed has when it is played alone, and every
  other lane plays another training episode of the task, drawn in the way the task draws its
  training episodes (mgym_bench.training.batch, "Which episodes the lanes run"). Lanes run on
  the backend jax only.

Rules:
- reset starts every episode in the benchmark's split training. The benchmark refuses a seed of
  its development split (7001 to 7050) or of its final split (12001 to 12050) there, so the loop
  cannot play a test or a validation seed.
- What observe returns holds nothing that the task withholds from a controller: no day, no count
  of decisions, no length of the episode, no seed and no true value. The task gives a controller
  no clock (TASK.md, "How an episode starts and ends").
- The true values are no part of what observe returns. Harvest adds them to the observation
  under the keys of TRUE and DRAWN, and the setup names every one of these keys as hidden, so
  the loop records them and gives them to no program (the runtime module of soft_control_loop).
- The true current, the energy and the values of the record are the benchmark's own values of
  the score (Episode.values). The other true values are read from the state of the engine's
  episode, which Episode keeps in a private attribute; the benchmark's trainings read the same
  state (mgym_bench.training.lanes). The true current and power have no value before the first
  decision has run, and a value that cannot be computed is None.
- The task, its sensors, its score and its seeds are read from the microbesGYM repository at run
  time and are never copied here. The README names the commit that the plugin was tested with.

This module defines ENVIRONMENT and TASK, the ids of the wrapped task; SPLIT, the split of every
episode of the loop; LAB_AGE and FAILED, the two keys that the wrapper adds to those of the task;
BACKEND, the default solver; TRUE and DRAWN, the keys of the true values with what each one is;
load_task; record_keys and observation_keys; observe; record_of; the environment class Harvest;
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

ENVIRONMENT = "a2_mfc"
TASK = "harvest"
SPLIT = "training"
LAB_AGE = "lab_age"
FAILED = "failed"
BACKEND = "reference"
MICROBES = {"true_fermenters": "x_f", "true_electrogens": "x_e", "true_methanogens": "x_m",
            "true_aerobes": "x_h"}
INACTIVE = ("x_e_inactive", "x_m_inactive")
SUBSTANCES = {"true_substrate": "s_f", "true_acetate": "s_a", "true_oxygen": "s_o2"}
COULOMBS_PER_MAH = 3.6
TRUE = {
    "true_current": "the true current at the end of the last decision, mA",
    "true_power": "the true mean electrical power over the last decision, mW, the energy that "
                  "the score counts for that decision divided by its 6 hours",
    "true_salt_factor": "the salt factor of the cathode, 1 for a clean cathode and falling "
                        "towards 0 with the charge that has passed",
    "true_charge": "the charge that has passed since the start of the episode, C",
    "true_fermenters": "the fermenters in the liquid, mg dry weight per litre",
    "true_electrogens": "the active electrogens on the anode, mg dry weight per litre",
    "true_methanogens": "the active methanogens on the anode, mg dry weight per litre",
    "true_inactive": "the inactive biomass on the anode, of electrogens and of methanogens "
                     "together, mg dry weight per litre",
    "true_aerobes": "the aerobic heterotrophs on the cathode, mg dry weight per litre",
    "true_substrate": "the fermentable substrate in the liquid, kgCOD/m3",
    "true_acetate": "the acetate in the liquid, kgCOD/m3",
    "true_oxygen": "the dissolved oxygen in the liquid, mg O2 per litre",
    "true_mediator": "the share of the mediator of the electrogens that is oxidised, from 0 "
                     "to 1",
}
DRAWN = {
    "feed_strength": "the strength of the feed of this episode, kgCOD/m3 (the surge medium is "
                     "1.7 times as strong)",
    "surge_1_day": "the day on which the first surge of this episode starts",
    "surge_2_day": "the day on which the second surge of this episode starts",
    "methanogens_at_start": "the methanogens at the start of this episode, mg dry weight per "
                            "litre",
    "e_max": "E_max of this episode, the highest open-circuit voltage, V",
    "q_salt": "Q_salt of this episode, the charge that halves the salt factor of the cathode, "
              "C",
}


def load_task():
    """Read and check the task from the microbesGYM repository and return it."""
    return tasks.load(registry.get(ENVIRONMENT), TASK)


def _lab(interface):
    """Return the ids of the sensors that are not read at every decision without a delay.

    Raise ValueError unless they all share one period and one delay, since lab_age is one age
    for all of them.
    """
    late = [sensor for sensor in interface.sensors if sensor.every != 1 or sensor.delay != 0]
    if len({(sensor.every, sensor.delay) for sensor in late}) > 1:
        raise ValueError("the laboratory sensors of the task no longer share one period and delay")
    return [sensor.id for sensor in late]


def record_keys(rules):
    """Return the keys of the episode record: the ids of the task's metrics, then failed."""
    return [metric.id for metric in rules.metrics] + [FAILED]


def observation_keys(interface, rules):
    """Return every key of an observation, in order: the sensors, lab_age, the actuators and the
    episode record."""
    return ([sensor.id for sensor in interface.sensors] + [LAB_AGE]
            + [actuator.id for actuator in interface.actuators] + record_keys(rules))


def observe(interface, observation, record=None):
    """Return the observation dict of a program from an observation of the benchmark.

    interface is what the benchmark tells a controller about the task, and observation what it
    gives a controller at one decision (mgym_bench.episode.Interface and Observation). The dict
    holds the value of each sensor's newest reading, lab_age and the setting of each actuator.
    With a record, the dict of the episode record, it also holds the record's values; without
    one, the keys of the record are left out.
    """
    lab = _lab(interface)
    ages = {observation.readings[name].age for name in lab}
    if len(ages) > 1:
        raise ValueError(f"the laboratory values have different ages: {sorted(map(str, ages))}")
    result = {sensor.id: observation.readings[sensor.id].value for sensor in interface.sensors}
    result[LAB_AGE] = ages.pop() if ages else None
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
        self._microbes = {name: offsets["B"][0] + i
                          for i, name in enumerate(spaces.subpopulations)}
        if offsets["Q"][1] != 1 or offsets["charge"][1] != 1:
            raise ValueError("the model no longer has one quota (the mediator) and one electrode")
        self._mediator, self._charge = offsets["Q"][0], offsets["charge"][0]
        self._per_m3 = 1.0 / engine.unit_scales["kgCOD/m3"]
        self._per_litre = 1.0 / engine.unit_scales["mgDW/L"]
        self._named = {parameter.id: parameter.theta_index for parameter in engine.parameters}
        self._defaults = np.asarray(theta_defaults(engine), dtype=float)
        rules = document["extensions"]["mgym/score"]
        self.terms = [(term["variable"], float(term["weight"]))
                      for term in rules["rules"][rules["score"]]["terms"]]
        (variable, weight), = [(term["variable"], float(term["weight"]))
                               for term in rules["rules"]["electrical_power"]["terms"]]
        self._energy, self._power = variable, weight

    def methanogens(self, state):
        """Return the active methanogens of state, mg dry weight per litre."""
        amounts = np.asarray(state.y, dtype=float)
        return _number(amounts[self._microbes["x_m"]] / amounts[self._volume] * self._per_litre)

    def true(self, state, now):
        """Return the true values of state, the state of an episode of the engine, by the keys
        of TRUE.

        now holds the true values of the score for the last decision, or is empty before the
        first decision has run.
        """
        amounts = np.asarray(state.y, dtype=float)
        theta = np.asarray(state.theta, dtype=float)
        volume = amounts[self._volume]
        charge = amounts[self._charge]

        def density(name):
            return amounts[self._microbes[name]] / volume * self._per_litre

        true = {
            "true_current": now.get("current_true"),
            "true_power": (None if now.get(self._energy) is None
                           else self._power * now[self._energy]),
            "true_salt_factor": 1.0 / (1.0 + charge / max(theta[self._named["Q_salt"]], 1e-9)),
            "true_charge": charge * COULOMBS_PER_MAH,
            **{key: density(name) for key, name in MICROBES.items()},
            "true_inactive": sum(density(name) for name in INACTIVE),
            **{key: amounts[self._components[name]] / volume * self._per_m3
               for key, name in SUBSTANCES.items()},
            "true_mediator": amounts[self._mediator] / theta[self._named["M_total"]],
        }
        true["true_oxygen"] *= 1000.0
        return {key: None if true[key] is None else _number(true[key]) for key in TRUE}

    def drawn(self, state, methanogens):
        """Return what was drawn for the episode of state by the keys of DRAWN. methanogens is
        the methanogens at the start of the episode, which only its first state shows.

        Raise ValueError unless the episode draws, beside the named parameters, two values that
        are the feed and the surge medium, 1.7 times as strong, and has four events, the starts
        and the ends of the two surges in the order of time.
        """
        theta = np.asarray(state.theta, dtype=float)
        named = set(self._named.values())
        media = [i for i in np.flatnonzero(theta != self._defaults) if i not in named]
        if len(media) != 2 or abs(theta[media[1]] / theta[media[0]] - 1.7) > 1e-6:
            raise ValueError("the task no longer draws the feed and a surge medium 1.7 times "
                             "as strong")
        times = np.asarray(state.timetable[0], dtype=float)
        if len(times) != 4 or abs(times[1] - times[0] - 96.0) > 1e-6 \
                or abs(times[3] - times[2] - 96.0) > 1e-6:
            raise ValueError("the task no longer has two surges of 4 days")
        drawn = {
            "feed_strength": theta[media[0]] * self._per_m3,
            "surge_1_day": times[0] / 24.0,
            "surge_2_day": times[2] / 24.0,
            "methanogens_at_start": methanogens,
            "e_max": theta[self._named["E_max"]],
            "q_salt": theta[self._named["Q_salt"]] * COULOMBS_PER_MAH,
        }
        return {key: None if drawn[key] is None else _number(drawn[key]) for key in DRAWN}


class Harvest(Environment):
    """One episode of a2_mfc/harvest at a time: 592 decisions, one every 6 hours.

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
        self._terms = self._engine.terms
        self._decisions = 0
        self._methanogens = None
        self._lanes = {}

    def reset(self, seed=None):
        """Start the training episode of seed and return (observation, info)."""
        observation = self._episode.reset(seed, SPLIT)
        self._decisions = 0
        self._methanogens = self._engine.methanogens(self._episode._env.state)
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

    def _drawn(self):
        """Return what was drawn for the episode by the keys of DRAWN (see _Engine.drawn)."""
        return self._engine.drawn(self._episode._env.state, self._methanogens)

    def step(self, action):
        """Run one decision with the four values of action and return (observation, reward,
        terminated, truncated, info).

        The reward is 0.0 for a decision that the engine could not compute. info gives the
        outcome of an episode that has ended, as the benchmark names it.
        """
        observation = self._episode.step(dict(zip(self._actuators, action)))
        values = self._episode.values
        computed = len(values) > self._decisions
        self._decisions = len(values)
        reward = sum(weight * values[-1][name] for name, weight in self._terms) if computed else 0.0
        interface = self._episode.interface
        if not self._episode.ended:
            found = observe(interface, observation, self._empty)
            return ({**found, **self._true(), **dict.fromkeys(DRAWN)}, reward, False, False,
                    {})
        result = self._episode.result()
        horizon = result.outcome == "horizon"
        found = observe(interface, observation, record_of(result))
        return ({**found, **self._true(), **self._drawn()}, reward, not horizon, horizon,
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
    """Several training episodes of a2_mfc/harvest side by side, one in each lane.

    task is the task and count the number of lanes. What a lane gives is what Harvest gives for
    one episode: the same keys, the same reward and, at the end, the same record. The readings
    and the settings come from the benchmark's own functions (readings_of and SettingsReader),
    and the true values of the score and the record from its score rules, as in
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
        self._methanogens = []

    def _observed(self, lane, vector, record=None):
        """Return the observation of lane from its vector of the engine, with the true values
        of its state, and with record and what was drawn for the episode when the episode has
        ended."""
        state = self._env.lane_state(lane)
        observation = Observation(readings=readings_of(self._interface.sensors, self._layout,
                                                       vector),
                                  settings=self._settings.read(state))
        found = observe(self._interface, observation, record or self._empty)
        now = self._rows[lane][-1] if self._rows[lane] else {}
        drawn = (self._engine.drawn(state, self._methanogens[lane]) if record
                 else dict.fromkeys(DRAWN))
        return {**found, **self._engine.true(state, now), **drawn}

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
        self._methanogens = [self._engine.methanogens(self._env.lane_state(lane))
                             for lane in range(self._count)]
        return [self._observed(lane, vectors[lane]) for lane in range(self._count)]

    def step(self, actions):
        """Run one decision in every lane and return (observation, reward, terminated,
        truncated, info) for each lane.

        actions holds for each lane the four values that its program asks for, or None for a
        lane whose episode has ended or whose program has failed. Such a lane keeps the values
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
                        reward = sum(weight * values[name]
                                     for name, weight in self._engine.terms)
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
                record = record_of(self._rules.episode(self._rows[lane], outcome, {}))
            else:
                record = {**self._empty, FAILED: True}
            horizon = outcome == "horizon"
            results.append((self._observed(lane, vectors[lane], record), reward, not horizon,
                            horizon, {"outcome": outcome}))
        return results
