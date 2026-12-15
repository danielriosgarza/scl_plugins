"""The task fed_reactor of microbesGYM's environment a5_photohydrogen as a soft_control_loop environment.

microbesGYM is a benchmark of microbial control problems. Its environment a5_photohydrogen is a
model of a culture of the alga Chlamydomonas reinhardtii and the bacterium Escherichia coli that
makes hydrogen, and its task fed_reactor asks a controller to run a fed reactor of 100 mL for 80
days so that as much hydrogen as possible is collected in the first 60 days and the reactor still
works in the 20 days after them (TASK.md of the task in the microbesGYM repository). The benchmark
runs every controller through one class, mgym_bench.episode.Episode, which gives a controller the
readings of its sensors and computes the score from the true state of the simulation. This module
wraps that class and changes nothing of the task. A program of the loop is then a controller of
the benchmark: it gets what the task gives a controller, and it is scored by the benchmark's own
code. The module follows a4_moncks.py of the plugin a4_moncks, which wraps the task coexist in
the same way.

What the wrapper adapts:

- Action: a list of four numbers, what the program asks for the lamp (umol photons/m2/s), the
  medium pump (mL/d), the glucose pump (mL/d) and the oxygen of the fresh gas (atm), in the
  order of the task. The bounds of the action space are the limits of the four actuators.
- Observation: a dict with the newest reading of each of the task's seven sensors under the id
  and in the unit of the task; sample_age; and the value at which each actuator stands.
- The two kinds of sensors. ph, headspace_hydrogen, headspace_oxygen and hours_since_harvest are
  read at every decision and arrive at once. chlorophyll, acetate_sample and glucose_sample are
  the laboratory values of a daily sample: they are taken at every sixth decision, at the
  harvest, and arrive six decisions later. A reading that has not arrived yet is None, as in the
  benchmark. sample_age is the number of decisions since the newest sample that has arrived was
  taken (6 to 11), and None before the first has arrived.
- The actuators in the observation. At the first decision each actuator reads the value of the
  model document of the task (lamp 12, medium pump 20, glucose pump 0.44, fresh gas 0.2095),
  which never runs, because the first action takes its place at hour 0.
- Reward: the hydrogen of a harvest of the scored days, as its share of the score: at the end
  of every sixth decision of the first 360, the task's true hydrogen of the gas times the weight
  of the score rule, divided by the number of scored harvests; 0.0 at every other decision. The
  total reward of an episode is therefore its score (the metric hydrogen). The benchmark
  provides the true value for one use, the reward of a controller that learns
  (mgym_bench.episode, "The true values, for training"). A program never gets the reward.
- Episode record: the task's eleven metrics of the episode and failed. They are None at every
  step and are filled in only in the observation that ends the episode, which no program acts
  on. hydrogen is the score. failed is True when the episode is not a success by the rules of the
  task: the true pH was below 6.0 at the end of a decision of the run-out, the last five harvests
  hold less than half of the score in the mean, or the engine could not compute a decision.
- End: an episode has 480 decisions and no state of the reactor ends it earlier. It is truncated
  after its last decision. It is terminated only when the engine could not compute a decision.
- True values (TRUE and DRAWN): what stands behind the sensors, for the agents of the loop and
  never for a program. The benchmark lets a training read the true state of the system and the
  values that are drawn for an episode, as long as the controller reads only its sensors (README
  of mgym-bench, "Rules for a fair comparison"; allowed by the maintainer for trainings on
  2026-11-23, and for the agents of the loop of a1_adm1 on 2026-11-24, whose setup this plugin
  takes as its template through a2_mfc, a3_syntgut and a4_moncks). Every episode of the loop is
  a training episode. The keys of TRUE give, at every decision, the state in which the decision
  is taken: the true pH, the hydrogen and the oxygen of the gas, the chlorophyll, the bacterium,
  the reserve of the alga, and the dissolved substances that no sensor reads. The keys of DRAWN
  give what was drawn for the episode and stays for all of it: the light that reaches the
  culture, the gas transfer, the acetate of the medium and the strength of the glucose stock.
  The alga, the bacterium and the reserve at the start are drawn too; they are the state at
  hour 0, which the keys of TRUE give at the first decision. DRAWN is None at every step and
  filled in with the episode record.
- Lanes: the benchmark's engine can solve many episodes in one call, each in a lane, and the
  benchmark's own searches run their training episodes that way (mgym_bench.training.batch).
  FedReactor.lanes gives the loop the same: several training episodes side by side, each with
  the readings, the reward, the record and the true values that one episode has here, read with
  the benchmark's own functions. The episode of a lane is fixed by its seed and by the number
  of the lane. Lane 0 plays the episode that the seed has when it is played alone, and every
  other lane plays another training episode of the task, drawn in the way the task draws its
  training episodes (mgym_bench.training.batch, "Which episodes the lanes run"). Lanes run on
  the backend jax only.

Rules:
- reset starts every episode in the benchmark's split training. The benchmark refuses a seed of
  its development split (7001 to 7050) or of its final split (12001 to 12050) there, so the loop
  cannot play a test or a validation seed.
- What observe returns holds nothing that the task withholds from a controller: no seed, no
  drawn value, no true value, and no time but the time since the last harvest. The task tells a
  controller neither how far the episode has run nor how long it is.
- The true values are no part of what observe returns. FedReactor adds them to the observation
  under the keys of TRUE and DRAWN, and the setup names every one of these keys as hidden, so
  the loop records them and gives them to no program (the runtime module of soft_control_loop).
- The true pH and the hydrogen of the gas are the benchmark's own values of the score
  (ScoreRules.read, Episode.values and Episode.result). The other true values are read from
  the state of the engine's episode, which Episode keeps in a private attribute; the
  benchmark's trainings read the same state (mgym_bench.training.lanes).
- The task, its sensors, its score and its seeds are read from the microbesGYM repository at run
  time and are never copied here. The README names the commit that the plugin was tested with.

This module defines ENVIRONMENT and TASK, the ids of the wrapped task; SPLIT, the split of every
episode of the loop; AGES and FAILED, the keys that the wrapper adds to those of the task;
BACKEND, the default solver; TRUE and DRAWN, the keys of the true values with what each one is;
load_task; record_keys and observation_keys; observe; record_of; the environment class
FedReactor; and Lanes, which plays several training episodes side by side.
"""
import json
import math

import numpy as np

from soft_control_loop.environments import Box, Environment

from mgym_bench import registry, run, score, tasks
from mgym_bench.episode import (
    Episode, Observation, SettingsReader, _to_engine, interface_of, readings_of,
)
from mgym_bench.training.lanes import theta_defaults
from mgym_engine.rl.observations import observation_layout

ENVIRONMENT = "a5_photohydrogen"
TASK = "fed_reactor"
SPLIT = "training"
# The sensors that do not arrive at every decision, with the key of the age of their newest
# reading. The sensors of one key share one schedule.
AGES = {"chlorophyll": "sample_age", "acetate_sample": "sample_age",
        "glucose_sample": "sample_age"}
FAILED = "failed"
BACKEND = "reference"
# The true values of the score that the wrapper reads at each decision (the variables of the
# task's score rules): the hydrogen that the gas holds, in umol, and the true pH.
HYDROGEN = "daily_h2"
PH = "ph_true"
# The metric that is the score, whose rule gives the reward of a decision.
SCORE = "hydrogen"
# The gas constant in L atm/(mol K), the kelvin of 0 degrees Celsius and the kPa of 1 atm.
GAS_CONSTANT, KELVIN, KPA = 0.082057366, 273.15, 101.325
# Chlorophyll in mg/L per gDW/L of the alga (the parameter chl_per_density of the model, 25000
# ug/mL per gDW/mL).
CHLOROPHYLL = "chl_per_density"
SUBSTANCES = {"true_reserve": "reserve", "true_acetate": "acetate", "true_glucose": "glucose",
              "true_formate": "formate", "true_ethanol": "ethanol", "true_lactate": "lactate",
              "true_ammonium": "ammonium", "true_inorganic_carbon": "carbon_dioxide"}
TRUE = {
    "true_ph": "the true pH of the culture, without the error of the probe",
    "true_hydrogen": "the hydrogen that the gas above the culture holds, in umol; at a decision "
                     "at which hours_since_harvest reads 0 it is the hydrogen of the day that "
                     "has just ended, before the gas is replaced, and 0.2447 times it is that "
                     "day's hydrogen in mL per litre of culture",
    "true_gas_oxygen": "the oxygen of the gas above the culture, kPa, without the error of the "
                       "sensor",
    "true_oxygen": "the oxygen that is dissolved in the culture, in uM (0.001 mM), which no "
                   "sensor reads",
    "true_chlorophyll": "the chlorophyll of the culture, mg/L (25 mg per gDW of the alga), "
                        "without the delay and the error of the sample",
    "true_bacterium": "the biomass of the bacterium, gDW/L",
    "true_reserve": "the carbon reserve of the alga, mM of carbon in the culture",
    "true_acetate": "the true acetate, mM, without the delay and the error of the sample",
    "true_glucose": "the true glucose, mM, without the delay and the error of the sample",
    "true_formate": "the formate, mM",
    "true_ethanol": "the ethanol, mM",
    "true_lactate": "the lactate, mM",
    "true_ammonium": "the ammonium, mM",
    "true_inorganic_carbon": "the dissolved inorganic carbon (carbon dioxide and bicarbonate), mM",
}
DRAWN = {
    "light_reaching": "the share of the light of the lamp that reaches the culture in this "
                      "episode (nominal 1)",
    "gas_transfer": "the gas transfer between gas and liquid in this episode, as a multiple of "
                    "the fitted value, for all three gases together (nominal 1)",
    "medium_acetate": "the acetate of the fresh medium in this episode, mM (nominal 17.4)",
    "glucose_stock": "the strength of the glucose stock in this episode, mM (nominal 500)",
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
    """Return every key of an observation, in order: the sensors, the age of the sample, the
    actuators and the episode record."""
    return ([sensor.id for sensor in interface.sensors] + list(dict.fromkeys(AGES.values()))
            + [actuator.id for actuator in interface.actuators] + record_keys(rules))


def observe(interface, observation, record=None):
    """Return the observation dict of a program from an observation of the benchmark.

    interface is what the benchmark tells a controller about the task, and observation what it
    gives a controller at one decision (mgym_bench.episode.Interface and Observation). The dict
    holds the value of each sensor's newest reading, or None when none has arrived yet, the age
    of the newest sample, and the value at which each actuator stands. With a record, the dict
    of the episode record, it also holds the record's values; without one, the keys of the
    record are left out.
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


def reward_rule(task):
    """Return (weight, first, last, every) of the rule of the score in the task document: the
    score is weight times the mean of the hydrogen of the gas at the end of the decisions first,
    first + every, ... to last. Raise ValueError when the rule no longer has that form."""
    rule = task.document["extensions"]["mgym/score"]["rules"][SCORE]
    terms, decisions = rule.get("terms", []), rule.get("decisions", {})
    if rule.get("rule") != "weighted_sum" or len(terms) != 1 or terms[0]["variable"] != HYDROGEN:
        raise ValueError(f"the rule of the score {SCORE} is no longer a weighted mean of "
                         f"{HYDROGEN}: {rule}")
    return (float(terms[0]["weight"]), int(decisions["first"]), int(decisions["last"]),
            int(decisions["every"]))


def reward_of(rule, decision, values):
    """Return the reward of the decision that has just ended, the decision-th of the episode
    counted from 1, whose true values are values: its share of the score when the rule of the
    score reads this decision, and 0.0 otherwise."""
    weight, first, last, every = rule
    if decision < first or decision > last or (decision - first) % every:
        return 0.0
    return weight * float(values[HYDROGEN]) / ((last - first) // every + 1)


def _number(value):
    """Return value as a float, or None when it is not a finite number."""
    value = float(value)
    return value if math.isfinite(value) else None


def _place(engine, kind, entity, pointer):
    """Return the place among the engine's values of the value that the engine names by the
    kind and the id of its entity and by the pointer inside it (mgym_engine.compiler.theta)."""
    places = [entry.index for entry in engine.theta
              if (entry.target["entity_kind"], entry.target["entity_id"],
                  entry.target["pointer"]) == (kind, entity, pointer)]
    if len(places) != 1:
        raise ValueError(f"the engine no longer has one value {pointer} of the {kind} {entity}")
    return int(places[0])


class _Engine:
    """Where the true values stand in the state of the engine's episode of the task.

    core is the engine's compiled environment of the task, which one episode and a batch of
    lanes both have, and document the model document of the task, as a dict.
    """

    def __init__(self, core, document):
        engine = core.ir
        spaces, offsets = engine.spaces, engine.layout.offsets
        self._volume = offsets["V"][0]
        components = {name: offsets["N"][0] + i for i, name in enumerate(spaces.components)}
        cells = {name: offsets["B"][0] + i for i, name in enumerate(spaces.subpopulations)}
        gases = {name: offsets["Ng"][0] + i for i, name in enumerate(spaces.gas_species)}
        missing = ([name for name in [*SUBSTANCES.values(), "oxygen"] if name not in components]
                   + [name for name in ("x_alga", "x_bacterium") if name not in cells]
                   + [name for name in ("oxygen", "hydrogen") if name not in gases])
        if missing:
            raise ValueError(f"the model no longer has {missing}")
        if engine.unit_scales["mM"] != 0.001 or engine.unit_scales["gDW/L"] != 0.001:
            raise ValueError("the engine no longer counts in mmol, mL and gDW")
        self._substances = {key: components[name] for key, name in SUBSTANCES.items()}
        self._oxygen, self._gas_oxygen = components["oxygen"], gases["oxygen"]
        self._alga, self._bacterium = cells["x_alga"], cells["x_bacterium"]
        gas = document["system"]["gas_phase"]
        # The pressure in kPa of one mmol of a gas in the headspace: R T / V, with V in L.
        self._kpa = (GAS_CONSTANT * (KELVIN + float(gas["temperature"]["value"]))
                     / float(gas["volume"]["value"]) * KPA)
        named = {parameter.id: parameter.theta_index for parameter in engine.parameters}
        defaults = np.asarray(theta_defaults(engine), dtype=float)
        self._chlorophyll = float(defaults[named[CHLOROPHYLL]]) / 1000.0
        # Each drawn value with its place among the engine's values and the number by which
        # the engine's value is divided: its nominal value for a multiple, and the engine's
        # scale of mM (the engine counts in mmol/mL) for a concentration. The gas transfer is
        # drawn for the three gases together, and that of oxygen is read.
        transfer = _place(engine, "gas_species", "oxygen", "kla.value")
        self._drawn = {
            "light_reaching": (named["light_reaching"], 1.0),
            "gas_transfer": (transfer, float(defaults[transfer])),
            "medium_acetate": (_place(engine, "medium", "tap_medium", "composition.acetate.value"),
                               0.001),
            "glucose_stock": (_place(engine, "medium", "glucose_stock",
                                     "composition.glucose.value"), 0.001),
        }

    def true(self, state, now):
        """Return the true values of state, the state of an episode of the engine, by the keys
        of TRUE. now holds the true values of the score for that state."""
        amounts = np.asarray(state.y, dtype=float)
        volume = amounts[self._volume]
        true = {
            "true_ph": now.get(PH),
            "true_hydrogen": now.get(HYDROGEN),
            "true_gas_oxygen": amounts[self._gas_oxygen] * self._kpa,
            "true_oxygen": amounts[self._oxygen] / volume * 1e6,
            "true_chlorophyll": amounts[self._alga] / volume * 1000.0 * self._chlorophyll,
            "true_bacterium": amounts[self._bacterium] / volume * 1000.0,
            **{key: amounts[place] / volume * 1000.0
               for key, place in self._substances.items()},
        }
        return {key: None if true[key] is None else _number(true[key]) for key in TRUE}

    def drawn(self, state):
        """Return what was drawn for the episode of state, by the keys of DRAWN."""
        theta = np.asarray(state.theta, dtype=float)
        return {key: _number(theta[self._drawn[key][0]] / self._drawn[key][1]) for key in DRAWN}


class FedReactor(Environment):
    """One episode of a5_photohydrogen/fed_reactor at a time: 480 decisions, one every 4 hours.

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
        self._engine = _Engine(self._episode._env.core,
                               json.loads(self._episode.task.model_text))
        self._rule = reward_rule(self._episode.task)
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
        """Return the true values of the state in which the episode stands, by the keys of TRUE.
        The true pH and the hydrogen of the gas are those of the end of the last decision, and
        at the start those that the score rules read from the state. A state from which they
        cannot be read gives None for the two."""
        values = self._episode.values
        if self._decisions and len(values) == self._decisions:
            now = values[-1]
        else:
            try:
                now = self._episode.rules.read(self._episode._env)
            except score.READ_ERRORS:
                now = {}
        return self._engine.true(self._episode._env.state, now)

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
        reward = reward_of(self._rule, self._decisions, values[-1]) if computed else 0.0
        state = self._episode._env.state
        interface = self._episode.interface
        if not self._episode.ended:
            found = observe(interface, observation, self._empty)
            return ({**found, **self._true(), **dict.fromkeys(DRAWN)}, reward, False, False, {})
        result = self._episode.result()
        horizon = result.outcome == "horizon"
        found = observe(interface, observation, record_of(result))
        true = self._true() if computed else self._engine.true(state, {})
        return ({**found, **true, **self._engine.drawn(state)}, reward, not horizon,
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
    """Several training episodes of a5_photohydrogen/fed_reactor side by side, one in each lane.

    task is the task and count the number of lanes. What a lane gives is what FedReactor gives
    for one episode: the same keys, the same reward and, at the end, the same record. The
    readings and the settings come from the benchmark's own functions (readings_of and
    SettingsReader), and the true values of the score and the record from its score rules, as
    in mgym_bench.training.batch.BatchEpisodes: the values at the end of each decision. A seed
    of the development or of the final split is refused.
    """

    def __init__(self, task, count):
        from mgym_engine.rl.vector import VecGymEnv

        self._task, self._count = task, count
        self._interface, self._rules = interface_of(task), score.of(task)
        if self._rules.at_start:
            raise ValueError("the score rules of the task now read values at the start of an "
                             "episode, which these lanes do not pass on")
        self._env = VecGymEnv(tasks.compose(task), task.model, num_envs=count)
        self._layout = observation_layout(self._env.core.plans)
        self._settings = SettingsReader(task, self._interface, self._env.core)
        self._views = [_Lane(self._env, lane) for lane in range(count)]
        self._actuators = list(self._interface.actuators)
        self._engine = _Engine(self._env.core, json.loads(task.model_text))
        self._rule = reward_rule(task)
        self._empty = dict.fromkeys(record_keys(self._rules))
        self._withheld = {other: frozenset(run.seeds_of(task, other))
                          for other in ("development", "final")}
        self._decisions = int(self._rules.decisions)
        self._rows, self._before, self._ended, self._asked = [], [], [], None
        self._first = []

    def _observed(self, lane, vector, record=None):
        """Return the observation of lane from its vector of the engine, with the true values
        of its state, and with record and what was drawn for the episode when it has ended."""
        state = self._env.lane_state(lane)
        observation = Observation(readings=readings_of(self._interface.sensors, self._layout,
                                                       vector),
                                  settings=self._settings.read(state))
        found = observe(self._interface, observation, record or self._empty)
        now = self._rows[lane][-1] if self._rows[lane] else self._first[lane]
        drawn = self._engine.drawn(state) if record else dict.fromkeys(DRAWN)
        return {**found, **self._engine.true(state, now), **drawn}

    def _start(self, lane):
        """Return the true values of the score at the start of the episode of lane, for the
        true values of its first observation, or an empty dict when they cannot be read."""
        try:
            return self._rules.read(self._views[lane])
        except score.READ_ERRORS:
            return {}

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
        self._first = [self._start(lane) for lane in range(self._count)]
        return [self._observed(lane, vectors[lane]) for lane in range(self._count)]

    def step(self, actions):
        """Run one decision in every lane and return (observation, reward, terminated,
        truncated, info) for each lane.

        actions holds for each lane the four values that its program asks for, or None for a
        lane whose episode has ended or whose program has failed. Such a lane keeps the values
        that it was last asked for, since the engine solves every lane, and None is returned
        for it. The reward is 0.0 for a decision that the engine could not compute, which ends
        the episode of that lane as terminated.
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
                        reward = reward_of(self._rule, len(self._rows[lane]), values)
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
