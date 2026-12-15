# Iteration 1: the first run on a5_photohydrogen/fed_reactor (14 and 15 December 2026)

Dollars are given by the run's own count (round 1 at list prices, rounds 2 and 3 with the
Gemini models at a tenth) and by the maintainer's (Gemini at a tenth throughout). The whole
record of the run, with its decisions, is `RUN_LOG.md` in the plugin's folder.

The first loop run on A5 (`a5_photohydrogen/fed_reactor`) ran three rounds and ended by itself
on 15 December at 04:30 ("the attempts budget is spent", 30 attempts). No program was barred,
and no program of the thirty lost a culture on its 80 evaluation episodes.

| Round | Ended | Selected program | 80 evaluation seeds | 100 selection seeds | 100 train seeds, benchmark's runner | Dollars so far, the run's count | With Gemini at a tenth |
|---|---|---|---|---|---|---:|---:|
| 1 | 14 Dec 17:34 | attempt 6, gemini-4-neon xhigh | 14.646, 0 lost | 14.470, 0 lost | 14.742, 0 lost | 243.20 | 73.38 |
| 2 | 23:32 | attempt 12, Opus | 17.137, 0 lost | 16.987, 0 lost | 17.233, 0 lost | 343.71 | 173.90 |
| 3 | 15 Dec 04:30 | **attempt 29, gpt-6.3-astra xhigh** | **18.209, 0 lost** | **17.980, 0 lost** | **18.322, 0 lost** | 441.15 | 271.33 |

Scores are in mL of hydrogen per litre of culture and day, the mean daily harvest of the days
1 to 60; an episode is "lost" when its run-out (days 61 to 80) turns too acid or its last
harvests fall below half the score. The fixed setting that the loop starts from scores 4.45.

**Like for like on the benchmark's train seeds 6001 to 6100** (the loop's programs through
`bridge.py --split training`; the benchmark's lines are read from its train scorecards and not
replayed). For you; no agent of the loop has seen it.

| Controller | Score | Lowest episode | Highest episode | Lost | Days 1 to 10 | Days 11 to 35 | Days 36 to 60 | Run-out, days 61 to 80 | Lowest pH, mean |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Loop, attempt 29 (selected)** | **18.32** | 15.13 | 21.70 | 0 | 9.29 | 19.70 | 20.55 | 20.30 | 6.44 |
| Loop, attempt 21 (Opus, round 3) | 17.69 | 14.50 | 20.75 | 0 | 8.36 | 19.11 | 20.00 | 19.54 | 6.47 |
| Loop, attempt 12 (Opus, round 2) | 17.23 | 14.47 | 20.83 | 0 | 7.70 | 18.48 | 19.80 | 19.68 | 6.48 |
| Loop, attempt 6 (round 1) | 14.74 | 12.17 | 17.52 | 0 | 3.71 | 17.20 | 16.69 | 14.66 | 6.54 |
| MPC | 12.95 | 10.71 | 14.63 | 0 | 13.07 | 12.95 | 12.90 | 12.85 | 6.45 |
| PI | 11.68 | 9.35 | 13.80 | 0 | 11.19 | 11.76 | 11.79 | 11.79 | 6.36 |
| SAC | 11.30 | 8.10 | 13.67 | 0 | 12.80 | 10.98 | 11.02 | 11.02 | 6.61 |
| Open loop | 4.46 | 4.12 | 4.94 | 0 | 2.15 | 4.77 | 5.06 | 4.78 | 7.30 |

Seed by seed, attempt 29 minus MPC: +5.37 mL/L/d (standard error 0.08), higher on all 100
episodes. Minus PI: +6.65 (0.09), higher on 100. Minus SAC: +7.02 (0.12), higher on 100. So
the loop's program stands 41 % above the benchmark's best on these seeds. Its weakest episode
(seed 6055, 15.13) is above the best episode of MPC (14.63). On the loop's 100 selection
seeds, which no agent worked on, it scores 17.98.

**Test, on your word of 15 December 08:16 ("you may play the test seeds and make a PR so
everything goes to main").** Before it, the benchmark's PI controller, replayed here through
`bridge.py --split development`, gave its test scorecard's mean, 11.626806, with a largest
difference of 2e-14 on a seed (`results/iteration_1/pi_check_development.json`), so this
computer and this code give the benchmark's numbers. The selected program, attempt 29, then
played once on the 50 test seeds 7001 to 7050 through the benchmark's own runner
(`results/iteration_1/test_check_029.json`): **18.258 mL/L/d, 0 lost**, lowest episode 15.657
(seed 7031), median 17.888, highest 21.576 (seed 7047); 9.31 in the days 1 to 10, 19.63 in the
days 11 to 35, 20.47 in the days 36 to 60 and 20.10 in the run-out; lowest pH of any episode
6.364, smallest lasting margin 7.89. The benchmark's test scorecards, read and not replayed,
and the loop's program minus each on the same 50 episodes (with the 95 % interval of the mean
difference from 10,000 resamples of the episodes):

| Controller | Test score | Lowest episode | Highest episode | Lost | Attempt 29 minus it | 95 % interval | Attempt 29 higher on |
|---|---:|---:|---:|---:|---:|---|---:|
| **Loop, attempt 29** | **18.258** | 15.66 | 21.58 | 0 | | | |
| MPC | 12.871 | 10.56 | 14.55 | 0 | +5.39 | 5.21 to 5.57 | 50 of 50 |
| PI | 11.627 | 9.35 | 13.52 | 0 | +6.63 | 6.41 to 6.87 | 50 of 50 |
| SAC | 11.335 | 10.03 | 13.54 | 0 | +6.92 | 6.66 to 7.18 | 50 of 50 |
| Open loop | 4.507 | 4.11 | 4.98 | 0 | +13.75 | 13.34 to 14.16 | 50 of 50 |

So on the test seeds the loop's program stands 42 % above the benchmark's best, as on the
train seeds (18.32), and above its 100 selection seeds (17.98): nothing of its fit to the
training episodes shows here. Its weakest test episode is above MPC's best.

**What the selected program does, and why it is a different kind of solution.** The
benchmark's methods run a continuous culture: MPC opens with 72 mL of medium a day through
the 100 mL of culture and gets 13 mL/L/d from the first days on. The loop's programs since
round 2 run a batch that is renewed now and then. Attempt 29 keeps the lamp at 100 and pumps
almost no medium. It lets the alga bloom on the initial acetate with one pulse of glucose,
then feeds glucose by a pH loop at about 6.75 and gives fresh oxygen that is rich while the
acetate is built up and fades to almost none. When the smoothed daily hydrogen falls below
its own peak of the cycle, it exchanges about 47 mL of medium in one burst after an
oxygen-rich harvest, lets the culture regrow and starts the next cycle: 8 or 9 renewals an
episode, the first at day 14 to 24 and then every 6 to 12 days; 374 mL of medium and 18 mL of
glucose in 80 days. It learns the size of the burst within the episode by comparing the mean
hydrogen of whole cycles, and it estimates each culture's light (from the first day's gases
and the delayed acetate sample) and gas transfer (from the oxygen lost after a known charge).
The price is the start, 9.3 against MPC's 13.1 in the first ten days; from day 11 on it holds
about 20 against 13, and it holds that through the run-out. It reads only its sensors and the
hours since the harvest, and its reviewer found no rule broken.

Who found what: Opus brought the renewal in batches in round 2 (`batch_renewal` and
`fading_fresh_oxygen`, attempt 12: 17.14 with the first skill, 15.74 without). Astra built
the learning of the burst size and the light estimate on it in round 3. In round 1, without
being told, Opus had found the daily rhythm of the two pumps that the benchmark gave its
methods (`late_glucose_pulse`, `front_loaded_medium`).

**Dollars.** By your way of counting (Gemini at a tenth): 271.33, of the 500. By the run's
count: 441.15, and 0.63 at list prices for my seat trials before the start.

| Model | Round 1, list prices | Round 1, Gemini at a tenth | Round 2 | Round 3 | All, your count | All, the run's count |
|---|---:|---:|---:|---:|---:|---:|
| gpt-6.3-astra xhigh | 42.15 | 42.15 | 60.54 | 54.29 | 156.99 | 156.99 |
| gemini-4-carbon | 102.07 | 10.21 | 9.58 | 16.82 | 36.61 | 128.47 |
| Opus (coordinator, skill agent, one writer) | 9.99 | 9.99 | 13.86 | 12.83 | 36.69 | 36.69 |
| gemini-4-neon | 58.90 | 5.89 | 7.88 | 6.04 | 19.81 | 72.82 |
| gemini-4-hydrogen | 27.72 | 2.77 | 4.69 | 3.94 | 11.40 | 36.35 |
| Sonnet | 2.05 | 2.05 | 3.63 | 3.21 | 8.89 | 8.89 |
| Haiku | 0.32 | 0.32 | 0.33 | 0.29 | 0.95 | 0.95 |
| **All** | **243.20** | **73.38** | **100.51** | **97.44** | **271.33** | **441.15** |

Round 2's 100.51 holds 2.68 for the plans of the starts that I gave up or that ended at once
(decisions 11 and 12); the round itself cost 97.83.

**What waits for your word.** The one validation run on the seeds 12001 to 12050; whether you
want more rounds or a second run (a round costs about 98 by your count; about 228 are left
under the 500; my sign-in keeper is stopped, so the Gemini tool needs your sign-in again); and
whether the run folders of A1 to A4 (35 GB) and the scratch files of November in `scl_v7` may
be deleted.

**What this does not show.** The validation seeds were not played. The 100
train seeds of the table hold the 80 evaluation seeds, on which the programs were made; the
100 selection seeds are the unseen ones, and there the selected program scores 1.3 % less
than on the evaluation seeds. The loop's agents read the true state of training episodes,
which a result of the loop is to be stated with. The selected program holds about 45 named
constants and more numbers in its formulas, fitted on training episodes; the test seeds are
the check of that.

**What went wrong, and what I would do differently.**
- From 13:38 to 17:42 I did not read your messages in the thread (decision 11). I asked to
  drop carbon, asked for a pause, and restarted with cheaper seats while you had written the
  opposite. Since then I read the thread at every check.
- Two earlier messages of yours reached me only after the run (decision 18): "2 neon extr
  high" and the request to clean up. One of the two neon writers worked at high in place of
  xhigh in all three rounds.
- I wanted to save money on carbon. By your count it cost 36.61 in all. Its programs were
  fifth of ten in round 1, seventh in round 2, and ninth and tenth in round 3.
- Astra cost the most (156.99, 58 % by your count). Its better program was second in
  rounds 1 and 2 and first in round 3.
- The search of constants kept the declared values of seven of the nine programs it searched
  and moved the other two by 0.01 to 0.04. It cost no dollars and about 1.5 hours a round.
- In round 3 two seats (a gemini-4-hydrogen and Haiku) handed back the program of attempt 12
  that they started from, to the last digit of its score. The subgoal of the round, 22 mL/L/d
  over the harvests 26 to 60, was met in 21 of the 80 episodes of the selected program; the
  cultures with weak light are the limit.

**What is where.** Run: `runs/run_1` (5.1 GB); the log, the dollars and the library after
each round in `scl_v7/backups/a5_run_1_round{1,2,3}_*` (25 MB in all, decision 18). Setup of round 1: `build/setup_round1.json`; of
rounds 2 and 3: `setup.json`. Selected program: `results/iteration_1/program` with the eight
skills that it imports; all fourteen skills in `results/iteration_1/library`. Train checks:
`results/iteration_1/training_check_{006,012,021,029}.json`.

## Files

- `result.json`: the run's end record. `setup.json`: the setup of rounds 2 and 3.
  `usage.json`, `effort.json`: tokens and dollars by model, episodes by purpose.
  `log.jsonl.gz`: the run's log.
- `program/`: the selected program (attempt 29) with the eight skills that it imports.
  `library/`: all fourteen skills of the run.
- `training_check_{006,012,021,029}.json`: the plays on the train seeds 6001 to 6100 through
  the benchmark's runner.
- `test_check_029.json`: the one play of the selected program on the test seeds 7001 to 7050;
  `pi_check_development.json`: the benchmark's PI replayed on the same seeds as a check.
