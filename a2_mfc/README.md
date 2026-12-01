# a2_mfc: running a microbial fuel cell for electrical energy

This plugin lets [soft_control_loop](https://github.com/danielriosgarza/soft_control_loop) grow
control programs for the task `harvest` of the environment `a2_mfc` of
[microbesGYM](https://github.com/danielriosgarza/microbesGYM_v2). It follows the plugin `a1_adm1`
of this repository file by file, and the README of that plugin explains everything that the two
have in common: how a round works, the seeds, the search, the desks of the coding agents, the
dollars. This file says what is different here.

In the task a controller sets four actuators every 6 hours for 148 days: the external resistance,
the feed pump, the air supply of the cathode and the heater. The score is the net power of the
first 120 days: the mean electrical power less a cost for the heating. The task's own description
is `envs/a2_mfc/tasks/harvest/TASK.md` in the microbesGYM repository, and `ENV.md` two folders
above it gives the equations of the cell.

A program of the loop is a controller of the benchmark. It gets what the task gives a controller,
and the benchmark's own code scores it.

## What a program gets

| | |
|---|---|
| Action | `[resistance, feed_pump, air_supply, heater]`: ohm from 5 to 2000, mL/d from 25 to 200, a share from 0.05 to 1, degrees C from 18 to 35 |
| Read at every decision | `cell_voltage`, `liquid_temperature` |
| Laboratory value | `dissolved_cod`: sampled at every 4th decision, known 4 decisions later, so `None` during the first day and 4 to 7 decisions old afterwards. `lab_age` is that age |
| Its own actuators | `resistance`, `feed_pump`, `air_supply`, `heater`: the values at which they stand |
| Not given | The day, the number of decisions, the length of an episode, the seed, every true value |

## What the agents read that no program gets

As in `a1_adm1`, every episode of the loop is a training episode, and the agents read the true
state behind the sensors in the summaries and the tables of episodes. The setup names these keys
as `hidden`: the loop records them and gives them to no program.

| Key | What it is |
|---|---|
| `true_current`, `true_power` | The true current at the end of the last decision (mA) and the true mean electrical power over it (mW) |
| `true_salt_factor`, `true_charge` | The salt factor of the cathode and the charge that has passed (C) |
| `true_fermenters`, `true_electrogens`, `true_methanogens`, `true_aerobes`, `true_inactive` | The four groups and the inactive biomass of the anode, mg dry weight per litre |
| `true_substrate`, `true_acetate`, `true_oxygen` | The fermentable substrate and the acetate (kgCOD/m3) and the dissolved oxygen (mg O2/L) |
| `true_mediator` | The share of the mediator of the electrogens that is oxidised |
| `feed_strength`, `surge_1_day`, `surge_2_day`, `methanogens_at_start`, `e_max`, `q_salt` | What was drawn for the episode, once per episode |

## How the loop is set up for this task

- **Every episode runs all 592 decisions.** 480 are scored and 112 are the run-out.
- **Failure.** The task has no rule for a failure of the cell. `failed` is true only when an
  episode did not run to its end.
- **Rules that no episode can show.** The three rules of `a1_adm1`: no clock, nothing kept
  outside the memory, and the observation as the only source.
- **Milestones** are marks on the mean score with no failed episode (`checks.py`): first what
  the fixed setting 260 ohm, 100 mL/d, air 0.8 and 35 C scores on the evaluation seeds, then
  every 0.02 mW up to 1.30 mW. Results of other controllers set no mark and are not shown to
  the agents.
- **What the agents are told.** `build/description.txt`: the task's own documents in short, the
  cell and its circuit, the four actuators, the feed, what differs between episodes, the three
  sensors, the episode, the score, and what the task's own trial episodes with fixed settings
  show. It shows no controller of the benchmark, no design, no setting and no result of one.
- **Baseline.** The three fixed settings of `TASK.md`.
- **Engine.** Backend `jax`, one episode after another in pinned child processes. An episode
  takes about 8 s of one processor core after the model is compiled (about 40 s once per child).

## The seeds

The same as in `a1_adm1`: baseline 6001 to 6020, debug 6001 and 6002, evaluation 6021 to 6100,
experiments 32001 to 32032, tuning 31001 to 31032, selection 30001 to 30100, all training
episodes. The test seeds 7001 to 7050 and the validation seeds 12001 to 12050 are refused by the
wrapper, and are played by hand with `bridge.py` only on the maintainer's word.

## The setup

`setup.json` is written by `build/build_setup.py` (run from the root of scl_plugins:
`python3 a2_mfc/build/build_setup.py a2_mfc BASE 2`). The agents, the limits and the prices are
at the top of that script, with the reasons. `NIGHT_LOG.md` is the record of the first run.

## Files

| Path | What it holds |
|---|---|
| `a2_mfc.py` | The adapter: the benchmark's `Episode` as an environment of the loop |
| `setup.json` | The setup of the last round that ran |
| `checks.py` | The marks of the fixed milestones |
| `programs/` | The three fixed settings of `TASK.md`, the baseline |
| `bridge.py` | A program as a controller of the benchmark's runner, for the test and the validation |
| `build/` | The builder of the setup, what the agents are told (`description.txt`), the setups of the four rounds of the first run, and the change to soft_control_loop that the run needed (`agy_answers_confined.patch`) |
| `results/iteration_1/` | The first run: the selected program, the skills, the record |
| `tools/` | The scripts that watched the first run on the computer of the runs; their paths are those of that computer |
| `NIGHT_LOG.md` | The record of the first run |

The plugin has no tests of its own yet: `a1_adm1/tests` shows what they should hold.

The plugin was written and tested with microbesGYM at commit `43491a5` and soft_control_loop at
`bdc6520` (0.7.0) with the change of `build/agy_answers_confined.patch`.
