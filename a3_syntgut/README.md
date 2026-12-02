# a3_syntgut: feeding three species of gut bacteria for butyrate

This plugin lets [soft_control_loop](https://github.com/danielriosgarza/soft_control_loop) grow
control programs for the task `three_pump` of the environment `a3_syntgut` of
[microbesGYM](https://github.com/danielriosgarza/microbesGYM_v2). It follows the plugins `a1_adm1`
and `a2_mfc` of this repository file by file, and the README of `a1_adm1` explains everything
that the three have in common: how a round works, the seeds, the search, the desks of the coding
agents, the dollars. This file says what is different here.

In the task a controller sets three pumps every hour for 2400 hours: a pump for pyruvate, a pump
for glucose and a pump for trehalose, each from 0 to 6 mL/h, which feed a reactor of 15 mL with
*Blautia hydrogenotrophica* (Bh), *Bacteroides thetaiotaomicron* (Bt) and *Roseburia
intestinalis* (Ri). The score is the butyrate that the community makes in the 2400 hours, in
umol. Only Ri makes butyrate, and Ri dies out for good when Bh takes its glucose and pyruvate,
which trehalose prevents while Bh is alive. The task's own description is
`envs/a3_syntgut/tasks/three_pump/TASK.md` in the microbesGYM repository, and `ENV.md` two
folders above it gives the equations of the reactor.

A program of the loop is a controller of the benchmark. It gets what the task gives a controller,
and the benchmark's own code scores it.

## What a program gets

| | |
|---|---|
| Action | `[pyruvate_pump, glucose_pump, trehalose_pump]` in mL/h, each from 0 to 6 |
| Read at every decision | `ph` |
| The panel | `panel_trehalose`, `panel_pyruvate`, `panel_glucose`, `panel_lactate`, `panel_acetate`, `panel_succinate`, `panel_formate`, `panel_butyrate` in mM: one sample at hour 0, every 24 h to hour 336, then every 48 h; known at once. `panel_age` is the number of decisions since the newest sample. A value below 0.02 mM is `None` |
| The composition | `share_bh`, `share_bt`, `share_ri`: a count of 10,000 living cells every 96 h from hour 96. `share_age` is the number of decisions since the newest count, `None` before hour 96 |
| Its own pumps | `pyruvate_pump`, `glucose_pump`, `trehalose_pump`: the flows at which they stand |
| Not given | The hour, the number of decisions, the length of an episode, the seed, every true value |

## What the agents read that no program gets

As in `a1_adm1` and `a2_mfc`, every episode of the loop is a training episode, and the agents
read the true state behind the sensors in the summaries and the tables of episodes. The setup
names these keys as `hidden`: the loop records them and gives them to no program.

| Key | What it is |
|---|---|
| `true_butyrate_made` | The butyrate made in the last decision, umol, which the score adds up |
| `true_bh`, `true_bt`, `true_ri` | The living cells of each species, cells/uL |
| `true_bh_glucose_mode`, `true_bh_inactive`, `true_bt_mannose_mode`, `true_ri_lactate_mode`, `true_ri_inactive` | The cells in five of the states of the model (xb, xc, xf, xj, xk), cells/uL |
| `true_trehalose` to `true_butyrate` (10 keys) | The true concentration of each of the ten metabolites, mM; glutamate and mannose are never measured |
| `inoculum_bh`, `inoculum_bt`, `inoculum_ri`, `pyruvate_reservoir`, `glucose_reservoir`, `trehalose_reservoir` | What was drawn for the episode, once per episode |
| `bh_gone_hour`, `ri_gone_hour` | The hour at which Bh and Ri had died out, `None` for a species alive at the end, once per episode |

## How the loop is set up for this task

- **Every episode runs all 2400 decisions**, and all are scored. The task has no run-out.
- **Failure.** The task has no rule for a failure of the reactor. `failed` is true only when an
  episode did not run to its end. A reactor that lost Ri is an episode with a very low score.
- **Rules that no episode can show.** The three rules of `a1_adm1`: no clock, nothing kept
  outside the memory, and the observation as the only source. The task says that the schedule
  of the panel lets every controller tell the first 336 h from the rest (TASK.md, "The clock"),
  so the rule `no_clock` allows what one observation shows, such as a `panel_age` above 23, and
  bars every count.
- **Milestones** are marks on the mean score with no failed episode (`checks.py`): first what
  the reference setting, 1.087, 0.889 and 0.274 mL/h, scores on the evaluation seeds (25,637
  umol; it loses Ri in 10 of the 80 reactors, those with a weak trehalose reservoir), then
  every 250 umol up to 38,000 and, since the first run passed those in its first round, every
  2,500 umol from 60,000 to 200,000. Results of other controllers set no mark and are not shown to
  the agents.
- **What the agents are told.** `build/description.txt`: the task's own documents in short, the
  reactor, the medium, the states, the equations with the parameters of the nominal model (which
  the benchmark hands to every controller), the three pumps, what differs between episodes, the
  sensors, the episode, the score, and what the constant settings of ENV.md and the task's own
  trial episodes show. It shows no controller of the benchmark, no design, no setting and no
  result of one.
- **Baseline.** The four fixed settings of TASK.md.
- **What the agents read of an episode.** The summaries cut an episode at the hours 24, 48, 96,
  144, 192, 240, 288, 336, 384, 432, 480, 600, 720, 960 and 1440 (`phases` in the setup): by
  the day or two while the panel is daily and Bh is alive, then coarser.
- **Engine.** Backend `jax`, one episode after another in pinned child processes. An episode
  takes about 10 s of one processor core after the model is compiled (about 16 s once per
  child), and a batch of 16 lanes about 110 s.

## The seeds

The same as in `a1_adm1` and `a2_mfc`: baseline 6001 to 6020, debug 6001 and 6002, evaluation
6021 to 6100, experiments 32001 to 32032, tuning 31001 to 31032, selection 30001 to 30100, all
training episodes. The test seeds 7001 to 7050 and the validation seeds 12001 to 12050 are
refused by the wrapper, and are played by hand with `bridge.py` only on the maintainer's word.

## The setup

`setup.json` is written by `build/build_setup.py` (run from the root of scl_plugins:
`python3 a3_syntgut/build/build_setup.py a3_syntgut BASE 2`). The agents, the limits and the
prices are at the top of that script, with the reasons. `RUN_LOG.md` is the record of the first
run.

## Files

| Path | What it holds |
|---|---|
| `a3_syntgut.py` | The adapter: the benchmark's `Episode` as an environment of the loop |
| `setup.json` | The setup of the last round that ran |
| `checks.py` | The marks of the fixed milestones |
| `programs/` | The four fixed settings of `TASK.md`, the baseline |
| `bridge.py` | A program as a controller of the benchmark's runner, for the test and the validation |
| `build/` | The builder of the setup, what the agents are told (`description.txt`) and the setups of the rounds of the first run |
| `tests/` | The tests of the plugin: `uv run pytest` (one of them plays whole episodes) |
| `results/iteration_1/` | The first run: the selected program, the skills, the record |
| `tools/` | The scripts that watch a run on the computer of the runs; their paths are those of that computer |
| `RUN_LOG.md` | The record of the first run |

The plugin was written and tested with microbesGYM at commit `43491a5` and soft_control_loop at
`c1d8193`.
