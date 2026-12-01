# Iteration 1: the first run on a2_mfc/harvest (2026-11-29 to 2026-12-01)

The first loop run on A2 (`a2_mfc/harvest`) ran four rounds and ended by itself on 1 December
at 04:16 ("the attempts budget is spent", 40 attempts). No episode failed in any evaluation.

| Round | Ended | Selected program | 80 evaluation seeds | 100 selection seeds | 100 train seeds, benchmark's runner | Dollars so far |
|---|---|---|---:|---:|---:|---:|
| 1 | 30 Nov 11:07 | attempt 10, gemini-4-neon | 0.7582 | 0.7565 | 0.7546 | 104.93 |
| 2 | 30 Nov 18:11 | attempt 14, gemini-4-neon | 0.7663 | 0.7645 | 0.7624 | 247.09 |
| 3 | 30 Nov 23:15 | attempt 23, gemini-4-neon | 0.7678 | 0.7671 | 0.7639 | 354.74 |
| 4 | 1 Dec 04:12 | **attempt 39, gemini-4-hydrogen** | **0.7717** | **0.7703** | **0.7678** | 446.50 |

The best fixed setting scores 0.5076 on the evaluation seeds.

**Like for like on the benchmark's train seeds 6001 to 6100** (attempt 39 through
`bridge.py --split training`; the benchmark's lines are read from its train scorecards and
were made on another computer). This table is for the maintainer; no agent of the loop has seen it.

| Controller | Net power | Start | Middle | End | Run-out |
|---|---:|---:|---:|---:|---:|
| Recurrent network | 0.7683 | 0.465 | 0.902 | 0.756 | 0.650 |
| **Loop, attempt 39** | **0.7678** | 0.443 | 0.903 | 0.763 | 0.670 |
| RL (SAC), second iteration | 0.6924 | 0.279 | 0.841 | 0.710 | 0.584 |
| MPC, second design | 0.6815 | 0.248 | 0.843 | 0.693 | 0.627 |
| PI | 0.6124 | 0.102 | 0.759 | 0.670 | 0.568 |
| Open loop | 0.5162 | 0.036 | 0.629 | 0.596 | 0.456 |

Seed by seed against the recurrent network: mean difference -0.0005 mW (95 % interval -0.0017
to +0.0006), the loop's program better in 37 of 100 episodes. The two are level on these
seeds. The loop's program is behind in the start phase (-0.022) and ahead in the end phase
(+0.006) and in the run-out (+0.019). Against SAC and against MPC it is better in 100 of 100
episodes (+0.075 and +0.086).

What this does not show: these are train seeds. The test seeds 7001 to 7050 and the validation
seeds 12001 to 12050 were not played. The loop's agents read the true state of training
episodes, which a result of the loop is to be stated with.

## Files

| Path | What it holds |
|---|---|
| `program/` | The selected program, attempt 39, as the run selected it (the values its search kept; sha256 0558e2c2a7c017e1...), and the four skills it imports |
| `library/` | The six skills that were admitted with a measured effect, with `index.json` and the skill agent's decisions |
| `setup.json` | The setup of round 4. `../../build/setup_round1.json` to `setup_round4.json` are the setups of the four rounds |
| `result.json`, `usage.json`, `effort.json` | The end of the run as the loop logged it, the tokens and dollars of every model, and the episodes played |
| `log.jsonl.gz` | The log of the run, with the two halted starts of round 2 |
| `training_check_010.json`, `_014`, `_023`, `_039` | The selected program of each round on the train seeds 6001 to 6100, through `bridge.py --split training` |
| `fixed_settings_6001_6100.json` | The three fixed settings of `TASK.md` played through the wrapper, which gave the first mark of the ladder |

`../../NIGHT_LOG.md` is the record of the run: every decision with its reason, the dollars, and
what happened when. The episodes of the run (4.7 GB) are not in the repository.

## Test

Not run. The test on the seeds 7001 to 7050 waits for the maintainer's word.
