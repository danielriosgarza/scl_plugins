# a4_moncks: feeding a co-culture of E. coli and yeast for biomass

This plugin lets [soft_control_loop](https://github.com/danielriosgarza/soft_control_loop) grow
control programs for the task `coexist` of the environment `a4_moncks` of
[microbesGYM](https://github.com/danielriosgarza/microbesGYM_v2). It follows the plugins
`a1_adm1`, `a2_mfc` and `a3_syntgut` of this repository file by file, and the README of `a1_adm1`
explains everything that the four have in common: how a round works, the seeds, the search, the
desks of the coding agents, the dollars. This file says what is different here.

In the task a controller sets one feed pump every 10 minutes for 168 hours: 0 to 0.2 L/h of a
medium with 30 g/L glucose, into a reactor of 1 L with *Escherichia coli* and the baker's yeast
*Saccharomyces cerevisiae*, from a reservoir of 9.6 L. The score is the biomass that leaves with
the effluent, in gDW per hour, if both species stay in the reactor (E. coli at 0.40 gDW/L or
more and the yeast at 0.25 gDW/L or more at every reading), and 0 otherwise. A steady feed lets
E. coli outgrow the yeast; breaks in the feed keep the yeast, which then grows on the ethanol it
made. The task's own description is `envs/a4_moncks/tasks/coexist/TASK.md` in the microbesGYM
repository, and `ENV.md` two folders above it gives the equations of the reactor.

A program of the loop is a controller of the benchmark. It gets what the task gives a controller,
and the benchmark's own code scores it.

## What a program gets

| | |
|---|---|
| Action | `[feed_pump]` in L/h, from 0 to 0.2; the engine cuts it to what the reservoir still holds |
| Read at every decision | `clock` (hours since the start, exact) and `feed_left` (L, exact) |
| The yeast share | `yeast_share`, the yeast's share of the biomass, every second decision, with an error of 0.013. `share_age` is the number of decisions since the newest reading |
| The sample | `od600`, `glucose_sample`, `acetate_sample`, `ethanol_sample` (g/L): one sample at hour 0 and every 4 hours, known at once. `sample_age` is the number of decisions since the newest sample |
| Its own pump | `feed_pump`: the rate at which it stands, after the cut of the reservoir |
| Not given | The two biomasses apart, the seven enzyme levels, the length of the batch before hour 0, the death rates, the seed, every true value |

The task gives a controller the time, so a program may use the clock and count from it. The
plugins of the three earlier tasks have a rule `no_clock`; this one does not.

## What the agents read that no program gets

As in the three earlier plugins, every episode of the loop is a training episode, and the agents
read the true state behind the sensors in the summaries and the tables of episodes. The setup
names these keys as `hidden`: the loop records them and gives them to no program.

| Key | What it is |
|---|---|
| `true_harvest` | The biomass that left with the effluent in the last decision, as a rate in gDW/h; its mean over the episode is the harvest |
| `true_ecoli`, `true_yeast` | The biomass of each species, gDW/L |
| `true_glucose`, `true_acetate`, `true_ethanol` | The true concentrations, g/L |
| `true_e_b1` to `true_e_b3`, `true_e_y1` to `true_e_y4` | The seven relative enzyme levels of the cybernetic model, which no controller reads |
| `batch_hours`, `death_ecoli`, `death_yeast` | What was drawn for the episode and still shows in the state of the engine, once per episode. The glucose and the two inocula of the batch are drawn too; what they lead to is the state at hour 0 |

## How the loop is set up for this task

- **Every episode runs all 1008 decisions**, and all are scored. The task has no run-out.
- **Failure.** `failed` is true when the episode is not a success by the rules of the task: a
  species fell below its threshold at a reading, or the engine could not compute a decision.
  Such an episode scores 0. A program with a failed evaluation episode ranks below every
  program with none, as in the benchmark's own searches, which rank a setting first by its
  failed train episodes and then by its mean score.
- **Rules that no episode can show.** Two of the three rules of `a1_adm1`: nothing kept outside
  the memory, and the observation as the only source.
- **Milestones** are marks on the mean score with no failed episode (`checks.py`): first what
  the reference pulses of the task (0.2 L/h for 3 h after a pause of 7.5 h, every 10.5 h) score
  on the evaluation seeds (0.1834 gDW/h; they lose a species in 25 of the 80 episodes), then
  every 0.0025 gDW/h up to 0.30 and every 0.005 gDW/h up to 0.60. The ladder ends above what
  the 288 g of glucose in the feed can give through the pathway with the highest yield (0.54
  gDW/h), so that a run cannot meet its last mark. Results of other controllers set no mark and
  are not shown to the agents.
- **What the agents are told.** `build/description.txt`: the task's own documents in short, the
  reactor, the equations with the parameters of the nominal model (which the benchmark hands to
  every controller), the pump and its reservoir, the batch before hour 0, what differs between
  episodes, the sensors, the episode, the score, and what the fixed schedules of TASK.md show
  (constant rates and clock pulses). It shows no controller of the benchmark that reads a
  sensor, no design, no setting and no result of one.
- **Baseline.** Four fixed schedules of TASK.md: 0.03 L/h, 0.05 L/h, and pulses of 0.2 L/h every
  10.5 h and every 14 h with the pause first.
- **What the agents read of an episode.** The summaries cut an episode after 1, 4, 12 and 24
  hours and then by the day (`phases` in the setup, in decisions).
- **Engine.** Backend `jax`, one episode after another in pinned child processes. An episode
  takes about 3 s of one processor core after the model is compiled, and a batch of 16 lanes
  about 18 s.
- **The search of constants** is the larger one of `a1_adm1`: 6 generations of 24 candidates on
  48 seeds, for the 4 best programs of a round.

## The seeds

The same as in the three earlier plugins: baseline 6001 to 6020, debug 6001 and 6002, evaluation
6021 to 6100, experiments 32001 to 32032, tuning 31001 to 31048, selection 30001 to 30100, all
training episodes. The test seeds 7001 to 7050 and the validation seeds 12001 to 12050 are
refused by the wrapper, and are played by hand with `bridge.py` only on the maintainer's word.

## The setup

`setup.json` is written by `build/build_setup.py` (run from the root of scl_plugins:
`python3 a4_moncks/build/build_setup.py a4_moncks BASE 2`). The agents, the limits and the
prices are at the top of that script, with the reasons. `RUN_LOG.md` is the record of the first
run.

## Files

| Path | What it holds |
|---|---|
| `a4_moncks.py` | The adapter: the benchmark's `Episode` as an environment of the loop |
| `setup.json` | The setup of the last round that ran |
| `checks.py` | The marks of the fixed milestones |
| `programs/` | The four fixed schedules of `TASK.md`, the baseline |
| `bridge.py` | A program as a controller of the benchmark's runner, for the test and the validation |
| `build/` | The builder of the setup, what the agents are told (`description.txt`) and the setups of the rounds of the first run |
| `tests/` | The tests of the plugin: `uv run pytest` (one of them plays whole episodes) |
| `results/iteration_1/` | The first run: the selected program, the skills, the record |
| `tools/` | The scripts that watch a run on the computer of the runs; their paths are those of that computer |
| `RUN_LOG.md` | The record of the first run |

The plugin was written and tested with microbesGYM at commit `43491a5` and soft_control_loop at
`c1d8193`.
