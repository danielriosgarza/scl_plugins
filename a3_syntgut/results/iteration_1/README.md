# Iteration 1: the first run on a3_syntgut/three_pump (2026-12-01 to 2026-12-02)

The first loop run on A3 (`a3_syntgut/three_pump`) ran three rounds and ended by itself on
2 December at 02:10 ("the dollar budget is spent", 30 attempts). No episode failed in any
evaluation, and no program was barred.

| Round | Ended | Selected program | 80 evaluation seeds | 100 selection seeds | 100 train seeds, benchmark's runner | Dollars so far |
|---|---|---|---:|---:|---:|---:|
| 1 | 1 Dec 16:46 | attempt 10, gemini-4-neon (xhigh) | 59,290 | 59,073 | 59,108 (its first revision) | 193.54 |
| 2 | 1 Dec 20:35 | attempt 13, gemini-4-neon | 67,255 | 67,077 | not played | 307.82 |
| 3 | 2 Dec 02:10 | **attempt 26, gemini-4-hydrogen** | **69,176** | **68,938** | **69,304** | 460.61 |

The reference setting of the task scores 25,637 umol on the evaluation seeds and loses the
butyrate producer in 10 of the 80 reactors. Attempt 28 (gemini-4-neon) is first on the
evaluation seeds (69,640) and second on the selection seeds (68,731), which decide.

**Like for like on the benchmark's train seeds 6001 to 6100** (the loop's programs through
`bridge.py --split training`; the benchmark's lines are read from its train scorecards and
not replayed). For you; no agent of the loop has seen it.

| Controller | Butyrate made, umol | Lowest reactor | Highest reactor | Lost reactors |
|---|---:|---:|---:|---:|
| **Loop, attempt 26 (selected)** | **69,304** | 62,387 | 75,308 | 0 |
| Loop, attempt 28 | 69,779 | 62,833 | 75,459 | 0 |
| Assay stages | 32,814 | 29,087 | 36,345 | 0 |
| RL (`paired_search_2`) | 32,488 | 28,734 | 36,076 | 0 |
| MPC | 32,315 | 28,245 | 35,922 | 0 |
| PI | 31,100 | 26,754 | 35,128 | 0 |
| Fixed flows | 26,882 | 22,456 | 31,261 | 0 |

Seed by seed against the assay stages controller: +36,491 umol in the mean (standard error
149), higher on 100 of 100 reactors, by at least 33,043.

**How it does it.** Every controller of the benchmark keeps the three species and makes about
13 umol of butyrate an hour. The loop's programs end with Roseburia alone in the reactor, which
then makes over 30 umol an hour. A program only sets the three pumps: that Blautia and
Bacteroides disappear is an effect of the flows it sets, through the model's own rules. Attempt
26, read hour by hour on the evaluation seed 6021 (`runs/run_1/attempts/026/traces`): in the
first day a pulse of glucose, a pause and a load of pyruvate, in which all three species bloom;
from hour 24 to hour 288 all pumps stopped, in which glucose and pyruvate run out, the pH falls
to 4.8 and Bacteroides goes inactive and only decays (1.2 million to 0.5 million cells/uL),
while Blautia stays alive near 1,300 cells/uL and Roseburia near 320,000; from hour 288 to hour
312 all three pumps at their highest, 18 mL/h through 15 mL, which washes everything out.
Blautia and Bacteroides fall below one cell at hours 309 and 310, and the extinction rule of
the task removes them. Roseburia grows on the fresh feed while it is washed and comes through
with a few dozen cells in the whole reactor: at its lowest 16 to 23 cells on the six lowest of
the 80 evaluation seeds, and 51 in the median. It then grows back alone, to 620,000 cells/uL by
hour 400, and makes 33.9 umol an hour to the end, on a feed of pyruvate and glucose that the
program steers by what is left of each in the panel. It does not hold Blautia with trehalose,
as the program of round 1 did. No reactor was lost on the 100 train seeds or the 100 selection
seeds (lowest score 61,772), but the few dozen cells are where a loss would come from. It
reads only its sensors. It times the steps of the first day by the age of the panel's newest sample, which the
benchmark gives every controller with each reading; it keeps no count, and its reviewer found
no rule broken. You ruled on 1 December at 15:52 that this is an acceptable solution for this
task, and that a later subtask will keep the community alive.

**Test, on your word of 2 December 05:03 ("go ahead, test and commit").** The selected program,
attempt 26, played once on the 50 test seeds 7001 to 7050 through the benchmark's own runner
(`bridge.py --split development`, `results/iteration_1/test_check_026.json`): **69,534.8 umol,
0 failed**, no reactor lost, lowest 62,612 (seed 7043), median 69,906, highest 75,449. Before
it, the benchmark's PI controller replayed here on the same seeds gave its scorecard's mean,
31,412.750, with no difference on any seed (`pi_check_development.json`), so this computer and
this code give the benchmark's numbers. The benchmark's test scorecards, read and not
replayed, and the loop's program minus each on the same 50 reactors:

| Controller | Butyrate made, umol | Loop minus it | Loop higher on | Smallest difference |
|---|---:|---:|---:|---:|
| **Loop, attempt 26** | **69,535** | | | |
| Assay stages | 33,007 | +36,528 (standard error 177) | 50 of 50 | +33,078 |
| RL (`paired_search_2`) | 32,708 | +36,827 (178) | 50 of 50 | +33,338 |
| MPC | 32,028 | +37,507 (517) | 50 of 50 | +33,447 |
| PI | 31,413 | +38,122 (168) | 50 of 50 | +35,058 |
| Fixed flows | 27,224 | +42,311 (160) | 50 of 50 | +39,345 |

The test seeds are now used once for this program. Attempt 28 was not played on them. The
validation seeds 12001 to 12050 are untouched.

What this does not show: the validation seeds 12001 to 12050 were not played. The loop's agents
read the true state of training episodes, which a result of the loop is to be stated with.

**Dollars.** 460.61 by the loop's count at list prices, and 1.64 for my checks outside it:
462.25 of the 500. By model: gemini-4-neon 208.38, gemini-4-hydrogen 131.59, gemini-4-carbon
73.10 (round 1 only), Opus 28.39 (coordinator and skill agent, the only part on your Claude
plan), Sonnet 5.5 from Google 19.15. 2.07 dollars went to a plan of round 3 that the loop
refused.

**What waits for your word.**
1. The test on seeds 7001 to 7050 with `bridge.py --split development` (about 4 minutes, no
   dollars), and later the one validation run.
2. Commit and push: the plugin folder `a3_syntgut/` in scl_plugins is untracked.

## Files

| Path | What it holds |
|---|---|
| `program/` | The selected program, attempt 26, as the run selected it (the values its search kept; sha256 45c18fb6ac870981...), and the three skills it imports |
| `library/` | The 13 skills that were admitted with a measured effect, with `index.json` and the skill agent's decisions |
| `setup.json` | The setup of round 3. `../../build/setup_round1.json` to `setup_round3.json` are the setups of the three rounds |
| `result.json`, `usage.json`, `effort.json` | The end of the run as the loop logged it, the tokens and dollars of every model, and the episodes played |
| `log.jsonl.gz` | The log of the run, with the plan of round 3 that the loop refused |
| `training_check_010_revision1.json`, `_026`, `_028` | The first revision of attempt 10 (round 1), the selected program and the program that is first on the evaluation seeds, each on the train seeds 6001 to 6100 through `bridge.py --split training` |
| `test_check_026.json`, `pi_check_development.json` | The selected program on the test seeds 7001 to 7050 through `bridge.py --split development`, played once, and before it the benchmark's PI controller on the same seeds, which gave its scorecard to every digit |
| `fixed_settings_6001_6100.json` | The four fixed settings of `TASK.md` played through the wrapper, which gave the first mark of the ladder |

`../../RUN_LOG.md` is the record of the run: every decision with its reason, the dollars, and
what happened when. The episodes of the run (16 GB) are not in the repository.

## Test

Run once on 2 December 2026, on the maintainer's word: `test_check_026.json`, with
`pi_check_development.json` as the check of the computer before it (the table above). The
validation on the seeds 12001 to 12050 is not run.
