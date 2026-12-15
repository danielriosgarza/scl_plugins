# a5_photohydrogen: feeding an alga and a bacterium for hydrogen

This plugin lets [soft_control_loop](https://github.com/danielriosgarza/soft_control_loop) grow
control programs for the task `fed_reactor` of the environment `a5_photohydrogen` of
[microbesGYM](https://github.com/danielriosgarza/microbesGYM_v2). It follows the plugins
`a1_adm1`, `a2_mfc`, `a3_syntgut` and `a4_moncks` of this repository file by file, and the README
of `a1_adm1` explains everything that the five have in common: how a round works, the seeds, the
search, the desks of the coding agents, the dollars. This file says what is different here.

In the task a controller runs a closed reactor for 80 days: 100 mL of a culture of the green alga
*Chlamydomonas reinhardtii* and the bacterium *Escherichia coli* under 55 mL of gas. Every 4
hours it sets a lamp, a pump of fresh medium, a pump of a glucose stock and the oxygen of the
fresh gas. Once a day the hydrogen of the headspace is harvested and the gas is replaced. The
alga makes hydrogen only where the oxygen is nearly gone, the bacterium removes the oxygen while
it has glucose, and the acids it makes from glucose lower the pH, which ends the culture below
6.0. The score is the mean daily harvest of days 1 to 60 in mL of hydrogen per litre of culture
per day. Days 61 to 80 are a run-out: a culture that turns too acid in them, or whose harvest of
the last days falls below half of its score, is lost and scores as failed. The task's own
description is `envs/a5_photohydrogen/tasks/fed_reactor/TASK.md` in the microbesGYM repository,
and `ENV.md` two folders above it gives the equations of the reactor.

A program of the loop is a controller of the benchmark. It gets what the task gives a controller,
and the benchmark's own code scores it.

## What a program gets

| | |
|---|---|
| Action | `[lamp, medium_pump, glucose_pump, fresh_gas_oxygen]`: 0 to 100 umol/m2/s, 0 to 150 mL/d, 0 to 2.4 mL/d, 0 to 0.419 atm |
| Read at every decision | `ph` (error 0.05), `headspace_hydrogen` and `headspace_oxygen` (kPa, error 5 %), `hours_since_harvest` (exact) |
| The sample | `chlorophyll` (mg/L), `acetate_sample` and `glucose_sample` (mM): one sample a day, known one day late, error 5 %. `sample_age` is the number of decisions since the newest sample was taken |
| Its own actuators | `lamp`, `medium_pump`, `glucose_pump`, `fresh_gas_oxygen`: where they stand |
| Not given | The two biomasses, the reserve of the alga, the dissolved gases, the acids, the true pH, the day of the episode, the seed, every drawn value |

The task gives a controller no time but the hours since the last harvest. The rule `no_clock` of
`a1_adm1` therefore holds here: a program may count its own decisions in its memory and may not
read a clock.

## What the agents read that no program gets

As in the earlier plugins, every episode of the loop is a training episode, and the agents read
the true state behind the sensors in the summaries and the tables of episodes. The setup names
these keys as `hidden`: the loop records them and gives them to no program.

| Key | What it is |
|---|---|
| `true_ph`, `true_hydrogen`, `true_gas_oxygen` | The pH without the sensor's error, the hydrogen of the headspace in umol and its oxygen in kPa |
| `true_oxygen` | The dissolved oxygen, uM |
| `true_chlorophyll`, `true_bacterium`, `true_reserve` | The alga as chlorophyll (mg/L), the bacterium, and the alga's reserve |
| `true_acetate`, `true_glucose`, `true_formate`, `true_ethanol`, `true_lactate`, `true_ammonium`, `true_inorganic_carbon` | The true concentrations, mM |
| `light_reaching`, `gas_transfer`, `medium_acetate`, `glucose_stock` | Four of the seven values drawn for an episode, once per episode: the share of the lamp that reaches the culture, the gas transfer against its nominal value, the acetate of the medium and the glucose of the stock (mM). The other three are the alga, the bacterium and the reserve at the start |

## How the loop is set up for this task

- **Every episode runs all 480 decisions.** The score counts the 60 harvests of days 1 to 60;
  the reward of a decision is that harvest's share of the score at decisions 6, 12, ..., 360 and
  0 elsewhere, so the total reward of an episode is its score.
- **Failure.** `failed` is true when the episode is not a success by the rules of the task: the
  true pH stood below 6.0 at the end of a decision of the run-out, or the harvest of the last
  days fell below half of the score, or the engine could not compute a decision. A program with
  a failed evaluation episode ranks below every program with none.
- **Rules that no episode can show.** The three rules of `a1_adm1`: no clock, nothing kept
  outside the memory, and the observation as the only source.
- **Milestones** are marks on the mean score with no failed episode (`checks.py`): first what
  the best fixed setting without a lost culture scores on the evaluation seeds (lamp 100, no
  medium, glucose 0.1 mL/d, fresh gas without oxygen: 4.449 mL/L/d), then every 0.25 up to 20,
  every 1 up to 40 and every 5 up to 100, so that a run cannot meet its last mark. Results of
  other controllers set no mark and are not shown to the agents.
- **What the agents are told.** `build/description.txt`: the task's own documents in short, the
  reactor, the equations with the parameters of the nominal model (which the benchmark hands to
  every controller), the four actuators, the start, what differs between episodes, the sensors,
  the episode, the score, the three pilot trials of TASK.md, and a map of 72 fixed settings on 8
  training episodes each (`measurements/fixed_map.txt`). It shows no controller of the
  benchmark, no design, no setting and no result of one. The benchmark gave each of its methods
  one more finding, a daily rhythm of the two pumps around the harvest; the agents of the loop
  are not told it and have to find their own.
- **Baseline.** Four fixed settings: `n2_glucose_010` (4.455 on the 100 training seeds),
  `n2_glucose_005` (3.651), `dim_n2_glucose_005` (3.433) and `air_medium_glucose_020` (1.450);
  none loses a culture.
- **What the agents read of an episode.** The summaries cut an episode after 1, 3, 7, 10, 20,
  35, 50, 60 and 70 days (`phases` in the setup, in decisions).
- **Engine.** Backend `jax`, one episode after another in child processes that are pinned to one
  processor core each. An episode of a fixed setting takes about 5 s of one core after the model
  is compiled and one of a program that moves its actuators about 12 to 19 s; lanes gain little
  here (16 lanes take about 170 to 190 s).
- **The search of constants** is small because an episode is slow: 5 generations of 20
  candidates, 4 of them on 10 seeds and the last on all 40, for the 3 best programs of a round.
- **The desks.** A coding agent may play 240 episodes of its own at its desk, 16 at a time, and
  96 more in a revision.

## The seeds

The same as in the earlier plugins: baseline 6001 to 6020, debug 6001 and 6002, evaluation 6021
to 6100, experiments 32001 to 32256, tuning 31001 to 31040, selection 30001 to 30100, all
training episodes. The test seeds 7001 to 7050 and the validation seeds 12001 to 12050 are
refused by the wrapper, and are played by hand with `bridge.py` only on the maintainer's word.

## The setup

`setup.json` is written by `build/build_setup.py` (run from the root of scl_plugins:
`python3 a5_photohydrogen/build/build_setup.py a5_photohydrogen BASE 2 450 round1 30`). The
agents, the limits and the prices are at the top of that script, with the reasons. `RUN_LOG.md`
is the record of the first run.

## Files

| Path | What it holds |
|---|---|
| `a5_photohydrogen.py` | The adapter: the benchmark's `Episode` as an environment of the loop |
| `setup.json` | The setup of the last round that ran |
| `checks.py` | The marks of the fixed milestones |
| `programs/` | The four fixed settings, the baseline |
| `bridge.py` | A program as a controller of the benchmark's runner, for the test and the validation |
| `build/` | The builder of the setup and what the agents are told (`description.txt`) |
| `measurements/` | The map of fixed settings and the baselines on the 100 training seeds |
| `tests/` | The tests of the plugin: `uv run pytest` (one of them plays whole episodes) |
| `tools/` | The scripts that watch a run on the computer of the runs; their paths are those of that computer |
| `RUN_LOG.md` | The record of the first run |
| `results/iteration_1/` | The first run's result: the selected program with its skills, the library, the log, and the plays on the train seeds |

The plugin was written and tested with microbesGYM at commit `c71e5df` and soft_control_loop at
`c1d8193`.
