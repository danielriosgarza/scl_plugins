# Iteration 1: the first run on a4_moncks/coexist (2026-12-02)

The first loop run on A4 (`a4_moncks/coexist`) ran three rounds and ended by itself on
2 December at 21:57 ("the attempts budget is spent", 30 attempts). No program was barred.

| Round | Ended | Selected program | 80 evaluation seeds | 100 selection seeds | 100 train seeds, benchmark's runner | Dollars so far |
|---|---|---|---|---|---|---:|
| 1 | 09:57 | attempt 10, gemini-4-carbon | 0.2563, 0 lost | 0.2515, 2 lost | not played | 154.98 |
| 2 | 15:48 | attempt 20, gemini-4-neon | 0.2583, 0 lost | 0.2551, 1 lost | 0.2596, 0 lost | 336.21 |
| 3 | 21:57 | **attempt 28, gemini-4-carbon** | **0.2609, 0 lost** | **0.2594, 0 lost** | **0.2619, 0 lost** | 507.93 |

Scores are in gDW/h; an episode that loses a species scores 0 and is "lost". The reference
pulses of the task score 0.1834 on the evaluation seeds and lose a species in 25 of the 80
episodes. A run selects by the fewest lost selection episodes first and then by the mean
score. Attempt 29 (gemini-4-neon) is first on the evaluation seeds (0.2636, none lost) and
has the highest mean on the selection seeds (0.2601), where it loses one episode.

**Like for like on the benchmark's train seeds 6001 to 6100** (the loop's programs through
`bridge.py --split training`; the benchmark's lines are read from its train scorecards and
not replayed). For you; no agent of the loop has seen it.

| Controller | Score, gDW/h | Lowest episode | Highest episode | Lost | Lowest yeast of any episode, gDW/L | Feed, L |
|---|---:|---:|---:|---:|---:|---|
| `window_pulse` | 0.2653 | 0.2166 | 0.2803 | 0 | 0.252 | 9.47 (7.96 to 9.60) |
| **Loop, attempt 28 (selected)** | **0.2619** | 0.2072 | 0.2793 | 0 | 0.267 | 9.38 (7.67 to 9.60) |
| Loop, attempt 29 | 0.2645 | 0.2109 | 0.2802 | 0 | 0.252 | 9.46 (7.77 to 9.60) |
| Loop, attempt 30 | 0.2613 | 0.2034 | 0.2801 | 0 | 0.269 | 9.34 (7.47 to 9.60) |
| Loop, attempt 20 (round 2) | 0.2596 | 0.2047 | 0.2798 | 0 | 0.268 | 9.29 (7.50 to 9.60) |
| SAC | 0.2517 | | | 0 | | 9.04 |
| MPC | 0.2438 | | | 1 | | 8.75 |
| Policy search (iteration 3) | 0.2270 | | | 0 | | 8.28 |
| Fixed pause | 0.2247 | | | 0 | | 8.21 |
| Periodic | 0.2192 | | | 0 | | 8.02 |
| Level pulse | 0.2144 | | | 0 | | 7.88 |
| PI | 0.1930 | | | 0 | | 7.13 |
| Open loop | 0.1688 | | | 0 | | 6.30 |

Seed by seed, attempt 28 minus `window_pulse`: -0.0034 gDW/h (standard error 0.0004), higher
on 3 of 100. Minus SAC: +0.0102 (0.0014), higher on 66. Minus MPC: +0.0181 (0.0032), higher
on 57. So the loop's program stands second of the ten, 1.3 % behind `window_pulse` and 4 %
ahead of SAC. On the loop's 100 selection seeds `window_pulse`, replayed through `bridge.py`,
scores 0.2625 with none lost, and attempt 28 scores 0.2594 with none lost. Unlike in A3, the
loop found no new kind of solution here: its programs are pulse controllers like the
benchmark's best, and they keep more margin.

Attempt 29, which the run did not select because it loses one of the 100 selection episodes, scores 0.2645 on these train seeds with none lost: -0.0008 against `window_pulse` (standard error 0.0001), higher on 18 of 100, with the same lowest yeast of 0.252 gDW/L. It harvests as close to the threshold as `window_pulse` does; the selected program keeps 0.015 gDW/L more and harvests 1 % less.

**Test, on your word of 3 December 05:46 ("yes", to "may I play attempt 28 once on the test
seeds 7001 to 7050, and then commit the A4 plugin to the main branch of scl_plugins?").** The
selected program, attempt 28, played once on the 50 test seeds 7001 to 7050 through the
benchmark's own runner (`bridge.py --split development`,
`results/iteration_1/test_check_028.json`): **0.2585 gDW/h, 0 lost**, lowest episode 0.2073
(seed 7021), median 0.2669, highest 0.2797; the lowest yeast of any episode 0.261 gDW/L and
the lowest E. coli 0.70; 9.25 L fed in the mean (7.53 to 9.60). Before it, the benchmark's
`window_pulse` replayed here on the same seeds gave its scorecard's mean, 0.261759, with a
largest difference of 0.000001 on a seed (`window_pulse_check_development.json`), so this
computer and this code give the benchmark's numbers. The benchmark's test scorecards, read
and not replayed, and the loop's program minus each on the same 50 episodes (with the 95 %
interval of the mean difference from 10,000 resamples of the episodes):

| Controller | Score, gDW/h | Lost | Loop minus it | 95 % interval | Loop higher on |
|---|---:|---:|---:|---|---:|
| `window_pulse` | 0.2618 | 0 | -0.0033 | -0.0044 to -0.0023 | 1 of 50 |
| **Loop, attempt 28** | **0.2585** | **0** | | | |
| SAC | 0.2434 | 1 | +0.0151 | +0.0077 to +0.0265 | 27 of 50 |
| MPC | 0.2402 | 1 | +0.0183 | +0.0109 to +0.0285 | 31 of 50 |
| Policy search (iteration 3) | 0.2265 | 0 | +0.0320 | +0.0281 to +0.0359 | 50 of 50 |
| Fixed pause | 0.2211 | 1 | +0.0374 | +0.0302 to +0.0465 | 46 of 50 |
| Level pulse | 0.2111 | 1 | +0.0474 | +0.0403 to +0.0561 | 48 of 50 |
| Periodic | 0.2070 | 3 | +0.0515 | +0.0407 to +0.0644 | 49 of 50 |
| PI | 0.1921 | 0 | +0.0664 | +0.0606 to +0.0723 | 50 of 50 |
| Open loop | 0.1595 | 3 | +0.0990 | +0.0908 to +0.1084 | 50 of 50 |

So on the test seeds the loop's program is second of the ten: 1.3 % behind `window_pulse`,
which is ahead on 49 of the 50 episodes, and 6 % ahead of SAC, with no species lost. Against
SAC and MPC it is higher on about half of the episodes; its lead in the mean comes from those
and from the one episode that each of them loses. The test seeds are now used once for this
program. Attempts 29 and 30 were not played on them. The validation seeds 12001 to 12050 are
untouched.

**How the selected program works.** Attempt 28 was written by gemini-4-carbon in round 3
(strategy size_matched_rate) on top of attempt 20, which gemini-4-neon had written from
nothing in round 2; it imports four skills of the library. Read from its traces on the
evaluation seeds (`runs/run_1/attempts/028/traces`): it feeds in 15 or 16 pulses of 3 to 4.8
hours at 0.18 to 0.2 L/h, 0.4 to 0.8 L each, with pauses of 6.3 to 7.5 hours between them, so
a cycle of about 10.5 hours. It waits with its first pulse while glucose is left from the
batch (the first pulse begins between hour 0 and hour 8). It keeps an estimate of the yeast
from the yeast share and OD600, and of how fast the yeast is dying from the slope of that
estimate. For a culture whose yeast dies fast it lengthens the pauses, makes the pulses
smaller and leaves part of the reservoir unused: on the evaluation episode with the
fastest-dying yeast (1.20 times nominal) it feeds 8.79 L, pauses 7.1 to 7.5 hours and ends
with the yeast at 0.284 gDW/L, where an episode with a yeast at 0.80 times nominal gets all
9.6 L with pauses of 6.3 to 6.7 hours. Its last pulse ends near hour 161. It reads only its
sensors, and its reviewer found no rule broken.

**What I changed during the run, and what it did.**
- *Round 1 lost sessions.* Six sessions were stopped at their 30 minutes and four handed
  nothing in. Their agents had written a simulator of the reactor of their own and never saw
  the time, because a desk had only 96 real episodes and tells the minutes left only with a
  play (decision 18). From round 2 a desk has 320 episodes, the description says how to work
  at a desk, and neon and hydrogen have 45 minutes. Rounds 2 and 3 had no failed session.
- *No lost episode on 80 seeds was not yet no lost episode.* Round 1's four finalists lost a
  species in 2 to 4 of the 100 selection episodes, all in the last 13 hours and by at most
  0.02 gDW/L (decision 19). From round 2 the agents are told this as counts and margins, a
  desk draws from 256 different episodes, and the search ranks on 96 seeds. Round 2's
  finalists lost 1 of 100 each, all the same episode, the fastest-dying yeast; round 3 was
  told that corner (decision 20), and three of its eight finalists lose none.
- *Seats.* You added a carbon writer and raised the limit to 600 (decision 17), and from
  round 2 the Claude tool's Opus, Sonnet and Haiku replaced Google's Opus and Sonnet
  (decision 18).

**Dollars.** 507.93 by the loop's count at list prices, and 1.72 for my checks and the stopped
first start: 509.65 of the 600. By model: gemini-4-carbon 207.09 for 9 sessions (41 %),
gemini-4-neon 174.31, gemini-4-hydrogen 92.99, the Claude tool 22.50 (Opus 16.75 as
coordinator, skill agent and one writer; Sonnet 5.44; Haiku 0.31), and in round 1 Google's
Sonnet 6.75 and Opus 4.29. By round: 154.74, 181.23 and 170.97, and 0.99 for planning.

**What waits for your word.** The one validation run on the seeds 12001 to 12050, whenever
you want it. The plugin and this record are on the main branch of scl_plugins since
3 December.

**What this does not show.** The validation seeds 12001 to 12050 were not played. The
loop's agents read the true state of training episodes, which a result of the loop is to be
stated with. From round 2 the agents were told how the finalists had failed on the selection
seeds, so those 100 seeds are not unseen by the loop; the 100 train seeds of the table hold
the 80 evaluation seeds, on which the programs were made.

**What went wrong, and what I would do differently.**
- I began with every coder through Google's tool, as A3 had ended on your words of that day,
  and without carbon. You wanted carbon, and from round 2 the Claude tool's models. I should
  have asked which reading you wanted before the first start; the restart cost 0.65 dollars.
- The desks of round 1 had the 96 episodes of A3, although an episode costs a sixth here. A
  budget of real episodes should follow what an episode costs.
- The search of constants on 96 seeds takes 45 minutes a program and kept the declared
  values for four of the ten programs it searched: it cost no dollars and about six hours of
  the sixteen.
- Carbon cost 41 % of the money. Its programs were second of ten in round 1, tenth in round 2
  and second in round 3, and both programs that the run selected in rounds 1 and 3 are its.

**What is where.** Run: `runs/run_1` (8.3 GB), copies after each round in
`scl_v7/backups/a4_run_1_round{1,2,3}_*`. Setups of the three rounds:
`build/setup_round*.json`. Selected program: `results/iteration_1/program` with the four
skills that it imports; all five skills in `results/iteration_1/library`. Train checks:
`results/iteration_1/training_check_*.json`.

The full record of the run, with every decision and the spend, is `RUN_LOG.md` two folders up.

## Files

| File | What it holds |
|---|---|
| `program/` | The selected program, attempt 28, with the four skills that it imports |
| `library/` | The five skills that the run admitted, each with a measured effect, the index and the skill agent's decisions |
| `result.json`, `usage.json`, `effort.json` | The end of the run as the loop logged it, the tokens and dollars by model, and the episodes played |
| `setup.json` | The setup of round 3 |
| `log.jsonl.gz` | The log of the run |
| `fixed_settings_6001_6100.json` | The four baseline schedules on the 100 train seeds |
| `periodic_check_training.json` | The benchmark's periodic controller replayed through `bridge.py` on the train seeds: its scorecard's mean |
| `training_check_020.json`, `_028.json`, `_029.json`, `_030.json` | Attempts 20, 28, 29 and 30 on the 100 train seeds through the benchmark's runner |
| `window_pulse_check_development.json` | The benchmark's `window_pulse` replayed through `bridge.py` on the test seeds: its scorecard's mean |
| `test_check_028.json` | The selected program on the 50 test seeds, played once |
| `window_pulse_on_selection_seeds.json` | The benchmark's `window_pulse` replayed on the loop's 100 selection seeds |
