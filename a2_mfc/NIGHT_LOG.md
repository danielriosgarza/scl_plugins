# A2 loop, 29 November to 1 December 2026: spend and decisions

Times are Europe/Paris. Dollars are the loop's count at list prices, as in the A1 runs; the
limit for everything is 500.

## Summary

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
were made on another computer). For you; no agent of the loop has seen it.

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

**Dollars.** 446.50 by the loop's count at list prices, and 0.96 for my checks outside it:
447.46 of the 500. By model: gemini-4-neon 192.82, gemini-4-hydrogen 140.13,
gemini-3.8-flash 47.30, Opus 37.97 (coordinator, skill agent and one writer), gemini-4-argon
26.95 (round 1 only, counted at its December price), Sonnet 0.74, Haiku 0.59. 39.41 dollars
went to two starts of round 2 that halted when the Gemini sign-in was lost.

**What waits for your word.**
1. The test on seeds 7001 to 7050 with `bridge.py --split development` (about 5 minutes, no
   dollars), and later the one validation run.
2. Commit and push: the plugin folder `a2_mfc/` in scl_plugins is untracked, and
   soft_control_loop has an uncommitted change of 38 lines (`build/agy_answers_confined.patch`).
3. Whether there is a further iteration. The gap to the recurrent network is in the first
   20 days.

**What is where.** Run: `runs/run_1` (4.7 GB), copies after each round in
`scl_v7/backups/a2_run_1_round{1,2,3,4}_*`. Setups of the four rounds: `build/setup_round*.json`.
Selected program: `runs/run_1/attempts/039` with the skills in `runs/run_1/library`. Train
checks: `results/iteration_1/`. Scripts that watched the run: `scl_v7/measurements/a2/`.

## Spend

The loop's count is cumulative over the run. My checks before a start are outside it.

| When | What | Dollars | The loop's count | Outside it |
|---|---|---:|---:|---:|
| 29 Nov 23:22 to 23:36 | Access checks: one Haiku call, three small Gemini calls | under 0.10 | | 0.10 |
| 23:41 | Trial of all agents of the setup (`scl agents`) | 0.41 | | 0.51 |
| 23:43 | First start, stopped during its baseline for point 12 | 0.00 | | 0.51 |
| 23:45 to 30 Nov 11:07 | Round 1 (98.39 at the end of its revisions, 02:34) | 104.93 | 104.93 | 0.51 |
| 11:07 to 11:10 | Round 2, first start, halted: plan and skill choices | 0.87 | 105.80 | 0.51 |
| 11:31 to 12:57 | Round 2, second start, halted during its first revisions | 38.54 | 144.34 | 0.51 |
| 12:57 | Trial of all agents before the third start | 0.45 | 144.34 | 0.96 |
| 12:57 to 18:11 | Round 2, third start | 102.75 | 247.09 | 0.96 |
| 18:11 to 23:15 | Round 3 | 107.65 | 354.74 | 0.96 |
| 23:16 to 1 Dec 04:16 | Round 4 | 91.76 | 446.50 | 0.96 |
| | **All: 446.50 + 0.96** | **447.46** | | |

## Decisions

1. **What A2 is.** The task `a2_mfc/harvest` of microbesGYM: a microbial fuel cell of 50 mL,
   four actuators (external resistance, feed pump, air supply, heater), 592 decisions of
   6 hours, score = net power in mW over the first 480 decisions. I use the checkout
   `scl_v7/microbesGYM_v2` at `43491a5`, which already holds the task. GitHub main is 5 commits
   ahead (`13d608e`), and none of them touches `envs/a2_mfc` or the engine, so I did not move
   the checkout that the A1 record was made with.
2. **Where the work lives.** `scl_v7/scl_plugins/a2_mfc/`, beside `a1_adm1`, with
   soft_control_loop at `bdc6520` (0.7.0), unchanged. Nothing is committed or pushed in
   scl_plugins or microbesGYM: the handover says that needs your word.
3. **Template.** The plugin follows `a1_adm1` of run 3 file by file: the wrapper
   (`a2_mfc.py`) wraps the benchmark's own `Episode`, the three rules for a program are the
   same (no clock, own memory, observation only), and the agents see the true state of
   training episodes as hidden values, as you allowed for A1 on 24 November.
4. **Gemini sign-in.** The token file of the sandboxed Gemini tool was gone at 23:22. You
   signed in again at 23:25, and a sandboxed call answered at 23:36.
5. **Agents.** Coordinator Opus 5.5 with effort high. Skill agent Opus with effort high, as
   in A1. Coding agents of a round: 10 writers (3 neon, 3 hydrogen, 1 argon, 1 flash,
   1 Sonnet, 1 Opus at effort medium) and 11 reviewers (3 hydrogen, 3 flash, 2 neon, 1 argon,
   2 Haiku). So Claude writes 2 of the 10 programs of a round and Haiku reviews 2. No Fable,
   no OpenAI. All agents answered and worked at a sandboxed desk in the trial at 23:41
   (0.41 dollars).
6. **No gemini-4-carbon.** It has no cached price, one session of it cost 5 to 9 dollars in
   A1 run 3 (411 of the 723 dollars), and its list price doubles on 1 December. With a limit
   of 500 it would take most of the money.
7. **Prices.** As in A1, plus `gemini-4-argon` at 4.00 / 20.00 / 0.20 (its price from
   1 December; the intro price of 2.00 / 10.00 / 0.10 ends on 30 November, and the run spans
   both days, so the count is an upper bound) and `gemini-3.8-flash` at 0.75 / 3.75 / 0.075.
8. **Money limit in the setup: 440.** The loop asks no agent once its count reaches 440. Up
   to 21 sessions can be on their way then, and the checks before the run are not in its
   count, so 440 keeps everything under 500.
9. **The search of A1, unchanged.** 6 generations of 24 candidates on 48 seeds for the
   4 best programs of a round. It costs computer time and no dollars.
10. **The wrapper is right.** The three fixed settings of TASK.md, played through the wrapper
    on seeds 6001 to 6020, give the numbers that TASK.md prints (0.000, 0.455 and 0.507 mW,
    with the same lowest, highest, phases and salt factors). A seed of the test split is
    refused. First mark of the ladder: 0.5076 mW, what 260 ohm, 100 mL/d, air 0.8 and 35 C
    score on the evaluation seeds 6021 to 6100; then every 0.02 mW up to 1.30.
11. **Speed.** One episode takes about 8 s of one core, and a play of 16 episodes at a desk
    about 1.6 minutes, so the desk session of 30 minutes of A1 is kept.
12. **Your message "use all the knowledge of the A1 loop" (sent 23:23, read 23:44).** I read
    the record of run 3 again (`a1_adm1/results/iteration_3/README.md`, `results/README.md`,
    the handover and my notes of runs 1 to 3) against the A2 setup. Already in it: all
    coders at once, 2 writers of different models per strategy, independent coders, desks
    of 30 minutes with plays and the minutes left, pair review by another model, skills only
    with a measured effect, 48 more plays for each revision, the quarter step of the search,
    the halt after 3 failed sessions, one processor per child, lanes, and the final wording
    of what the agents are told. Three things I had changed and put back: the search (I had
    made it smaller to save time; in A1 it raised the best program of every round), the
    skill agent (back to Opus) and the writer seats (neon and hydrogen wrote the selected
    programs of A1 and now write 6 of 10; Haiku wrote the weakest program of every A1 round
    and three times handed back its start unchanged, so it only reviews). The first start
    of 23:43 was still playing its baseline, at 0 dollars; I stopped it and started again
    at 23:45 (`runs/try_0` is the stopped one, `runs/run_1` the run).
13. **Stop rules I hold, from A1.** The loop halts itself when 3 sessions fail within 60 s
    and when its count reaches 440. I also stop it if the Claude models pass 80 dollars at
    list prices (your weekly plan), if `play.py` fails for every desk for 10 minutes, or if
    memory or disk runs out.
14. **From round 2: no gemini-4-argon, and flash only reviews (decided 02:40).** Round 1 on
    the 80 evaluation seeds, by writer: neon 0.757, 0.754, 0.700; hydrogen 0.727, 0.723,
    0.699; Opus 0.668; Sonnet 0.615; flash 0.499; argon 0.413. Argon cost 26.58 dollars for
    5 sessions, the most of any model, for the weakest program. Flash reviewed the four best
    programs at about 0.9 dollars a session. So from round 2 the writers are 4 neon,
    4 hydrogen, Sonnet and Opus, and the reviewers 6 flash, 2 hydrogen, 1 neon and 2 Haiku.
    A round should then cost about 95 dollars in place of about 112, which leaves room for
    a fourth round under 440. A script (`measurements/a2/boundary.sh`) stops the run at the
    checkpoint of round 1, copies the run to `scl_v7/backups/`, puts
    `build/setup_round2.json` in place and resumes, as was done between the rounds of A1
    run 3. Only `roles` differs between the two setups.
15. **From round 2: a smaller search (decided 04:30).** The search of A1 took 1 hour
    52 minutes for the first program here (3168 episodes at about 2.1 s each on all
    14 processors; I had estimated 0.4 s from fixed settings) and raised it from 0.7535 to
    0.7566 on the evaluation seeds. The coders had already set their constants in 100 to
    140 plays at their desks. Round 1 cannot be shortened without losing it (a round that
    is cut off is played again), so its search of 4 programs runs to about 10:30. From
    round 2: 4 generations of 16 candidates on 32 seeds, the last on all seeds, for the
    2 best programs, about 40 minutes each. If the three other searches of round 1 gain
    much more than the first, I will widen it again.
16. **Why the Gemini sign-in is lost (found 12:50; my first reading at 11:20 was wrong).**
    At 11:20 I read the log as ten sessions renewing the token in the same second, and made
    the sessions start 3 seconds apart. The sign-in was lost again at 12:45 with that change
    in place, so that reading was wrong, and the change is taken out again. What the logs of
    the Gemini tool show both times: an `agy` that runs **outside** the sandbox signs in
    through the keyring of the desktop, and when it has to renew its token there
    ("keyringAuth: loaded token ... expired=true", "token refreshed"), the token file of the
    sandbox is gone afterwards. A session that already runs keeps working; every new one
    fails with "authentication failed". The two times:
    - 10:10:28, the loop itself: the answers of the reviews at the end of a round do not run
      at a desk, so they ran outside the sandbox, after the 7.5 hours of search in which the
      keyring token had run out. The first sessions of round 2 then failed (11:10). A1 run 3
      lost its sign-in at the same place.
    - 12:45:24, another Claude session on this computer (its scratch folder
      `.../45b16828-6f3c-51d3-a984-9cf65675f94f/scratchpad/gtest`) ran `agy` outside the
      sandbox. The token file was gone by 12:50, and round 2 halted at 12:53.
    What I did: (a) soft_control_loop now lets the Gemini backend answer inside the sandbox
    too when its agent has a sandboxed desk (`agents.py` and `config.py`, 38 lines, all
    345 tests pass; working tree of `scl_v7/soft_control_loop`, not committed; patch in
    `build/agy_answers_confined.patch`). (b) A guard (`measurements/a2/token_guard.sh`)
    keeps a copy of the token file beside it, with the same rights, and puts it back within
    2 seconds when it is deleted. I do not know yet whether a restored copy still signs in;
    the guard's log will show it. (c) I told the project's coordinator that no session
    should run `agy` outside the sandbox on this computer during the run.
17. **The limit in the setup goes from 440 to 460 at the end of round 2 (decided 16:55).**
    The two halted starts of round 2 cost 39 dollars that count for nothing. A round costs
    about 100, so with 440 the run would end after round 3 near 350. With 460 a round 4 can
    start if round 3 ends below about 358. If the limit cuts a round at 460, at most
    10 writer sessions are on their way, about 35 dollars, so everything stays under 500.
18. **Round 4, on your word of 22:01 ("yes. Let's try round 4").** Round 3 will end near
    354 dollars and cost about 107, and the loop starts a round only if both together stay
    within its limit: about 461 against 460, so it could refuse round 4 by a dollar. The
    limit is therefore 472 for round 4 (`build/setup_round4.json`, put in place by the script
    at the checkpoint of round 3). To keep everything under 500 whatever happens, a guard
    (`measurements/a2/budget_guard.sh`) stops the run if its count passes 468 before round 4
    has reached its search, the part in which up to 10 writer sessions of 3 to 5 dollars can
    be on their way; after that only reviews and skills are asked, about 8 dollars. Rounds 2
    and 3 stood at 95 and 99 dollars at that point, so round 4 should stand near 455 there
    and end near 462.

## Progress

- **23:45** run started. **23:51** the coordinator planned the milestone `hold` with three
  subgoals about the start of the cell (`ignite_fast`, `lean_heat`, `start_pays_off`) and
  chose 5 strategies; 10 coders began.
- **00:21** all 10 first versions were in, no failed session, 21.57 dollars.
- **02:17** 16 revisions evaluated on the 80 evaluation seeds (fixed setting: 0.5076 mW).
  Best so far, before the search: attempt 1 (neon, feed_built_acetate_start) 0.7535,
  attempt 10 (neon, classify_feed_from_first_lab) 0.7520, attempt 2 (hydrogen) 0.7204,
  attempt 6 (neon) 0.7003, attempt 3 (hydrogen) 0.6993. No failed episode anywhere.
  85.57 dollars: argon 26.58 for 5 sessions (5.3 each at its December price, the most
  expensive seat, and its own program is the weakest at 0.41), neon 25.65, hydrogen 20.57,
  flash 10.31, Claude 2.45.
- **02:34** all 20 revisions done, 98.39 dollars. On the 80 evaluation seeds: attempt 10
  (neon) 0.7566, attempt 1 (neon) 0.7535, attempt 8 (hydrogen) 0.7272, attempt 2 (hydrogen)
  0.7229, attempt 6 (neon) 0.7003, attempt 3 (hydrogen) 0.6993, attempt 9 (Opus) 0.6675,
  attempt 4 (Sonnet) 0.6145, attempt 7 (flash) 0.4993, attempt 5 (argon) 0.4133. No failed
  episode. The search of constants runs on attempts 1, 2, 8 and 10.
- **03:50** you asked how it was going; answered in the thread.
- **04:26** the search of attempt 1 ended: tuned values kept, 0.7566 on the evaluation seeds
  (declared 0.7535). No dollars since 02:34.
- **10:10 to 11:07** round 1 closed. Reviews: no program broke a rule. Skills admitted with a
  measured effect: `saturation_downshift` (attempt 10: 0.758 with it, 0.743 without),
  `cathode_capacity_probe` (attempt 1: 0.757, 0.753), `two_stage_ignition` (attempt 7: 0.499,
  0.488); two were refused. Searches: attempt 1 0.7535 to 0.7566, attempt 2 0.7229 to 0.7342,
  attempt 8 0.7272 to 0.7284, attempt 10 kept at 0.7566 and 0.7582 with its skill.
  **Selected: attempt 10** (gemini-4-neon, classify_feed_from_first_lab): 0.7582 on the 80
  evaluation seeds, 0.7565 on the 100 selection seeds, no failed episode. Attempt 1: 0.7548
  on the selection seeds. Marks met: `hold` and `reach_520` to `reach_740`. 104.93 dollars.
- **11:07** the script stopped the run at the checkpoint, copied it to
  `scl_v7/backups/a2_run_1_round1_20261130_1107` and resumed it with the setup of round 2.
- **11:10** the first Gemini sessions of round 2 failed, the loop halted itself (point 16).
  You were asked at 11:20 to sign in again. Round 2 is played again from its start on resume.
- **11:31** you signed in; the run was resumed for round 2 with the sessions of Gemini
  starting 3 seconds apart, the seats of point 14 and the search of point 15.
- **11:33** like for like with the benchmark, for you and for no agent: attempt 10 through
  the benchmark's own runner (`bridge.py --split training`) on its 100 train seeds 6001 to
  6100: **0.7546 mW, 0 failed** (start 0.415, middle 0.890, end 0.755, run-out 0.661, 0 days
  without current; `results/iteration_1/training_check_010.json`). The benchmark's train
  scorecards, read and not replayed: recurrent network 0.7683, SAC 0.6924, MPC 0.6815,
  PI 0.6124, open loop 0.5162. The loop's agents read the true state of training episodes;
  a result of the loop is to be stated with that fact.
- **12:45** another session's `agy` deleted the token file (point 16). Round 2 was at its
  first revisions (first versions at desks: 0.79, 0.79, 0.77, 0.75 on experiment seeds). One
  new session failed at 12:50, and the loop halted at 12:53 after 3. Round 2 is lost a second
  time: 38.54 dollars of sessions that count for nothing (35.8 at the halt; the sessions still at desks ran until I stopped them at 12:57). You were asked at 12:51 to sign in.
- **12:56** you signed in. I stopped the sessions that the halted run still had at desks,
  tried all agents (the answers of Gemini now run inside the sandbox: no log of the tool
  outside it), and resumed at 12:57. Round 2 was planned anew: 4 strategies start from
  attempt 10 and 1 from nothing.
- **15:50** all revisions of round 2 done, no failed session, 239.35 dollars by the loop's
  count. On the 80 evaluation seeds: attempt 14 (neon, cod_guided_acetate_draw) 0.7663,
  attempt 13 (neon) 0.7626, attempt 11 (hydrogen) 0.7625, attempt 12 (hydrogen) 0.7606,
  attempt 15 (hydrogen) 0.7600, attempt 16 (Sonnet) 0.7582, then 0.637, 0.622, 0.606 and
  0.603 for the heater and cooling strategies. The search of attempt 13 took 45 minutes
  and kept tuned values: 0.7645.
- The token file was renewed at 13:51, 14:47, 15:43 and 16:36 and copied by the guard each
  time; nothing deleted it.
- **17:20 to 18:11** round 2 closed. The answers of the reviews ran inside the sandbox and
  the sign-in stayed. Attempt 18 (Opus) was barred: it keeps a clock. Search of attempt 14:
  declared values kept. Skills: `estimate_feed_strength` admitted (attempt 12: 0.761 with
  it, 0.684 without); `median_power_floor_guard` and `lean_heat_tracker` refused.
  **Selected: attempt 14** (gemini-4-neon, cod_guided_acetate_draw, built on attempt 10):
  0.7663 on the 80 evaluation seeds, 0.7645 on the 100 selection seeds, no failed episode.
  Attempt 13: 0.7638 on the selection seeds, attempt 11: 0.7613. Mark met: `reach_760`.
  247.09 dollars by the loop's count.
- **18:11** the script copied the run to `scl_v7/backups/a2_run_1_round2_20261130_1811` and
  resumed it for round 3 with the limit at 460.
- **18:50** like for like, for you and for no agent: attempt 14 through the benchmark's own
  runner on its 100 train seeds: **0.7624 mW, 0 failed** (start 0.433, middle 0.898, end
  0.758, run-out 0.665; `results/iteration_1/training_check_014.json`). Recurrent network
  0.7683, attempt 10 of round 1 0.7546, SAC 0.6924, MPC 0.6815, PI 0.6124, open loop 0.5162.
- **18:15** round 3 planned: marks toward `reach_780`, subgoals about the end phase
  (`strong_cell_end_power`, `fast_wear_end_power`, `weak_feed_end_power`); 4 strategies start
  from attempt 14 and 1 from nothing.
- **21:02** all revisions of round 3 done, no failed session, 346.16 dollars by the loop's
  count. On the 80 evaluation seeds: attempt 23 (neon) 0.7676, attempt 26 (hydrogen)
  0.7674, attempt 22 (neon) 0.7671, attempt 21 (hydrogen) 0.7661, attempt 25 (Sonnet)
  0.7655, attempt 27 (Opus) 0.7648, attempt 28 (neon) 0.7640, attempt 24 (hydrogen) 0.7607,
  and the two from nothing, attempt 29 (neon) 0.7589 and attempt 30 (hydrogen) 0.7134.
  Search of attempt 23: halfway values kept, 0.7678.
- **20:10 and 21:58** you were asked whether round 4 should run; **22:01** you said yes.
- **22:40 to 23:15** round 3 closed. No program broke a rule in the reviews that I saw
  logged; skill `cap_wear_by_current` admitted (attempt 29: 0.759 with it, 0.754 without).
  **Selected: attempt 23** (gemini-4-neon, acetate_drawdown_against_methanogens, built on
  attempt 14): 0.7678 on the 80 evaluation seeds, 0.7671 on the 100 selection seeds, no
  failed episode. Attempt 22: 0.7662 on the selection seeds, attempt 26: 0.7659, attempt 21:
  0.7647. No new mark (the next is 0.78). Round 3 cost 107.65 dollars; 354.74 in all by the
  loop's count.
- **23:15** at the limit of 460 the loop ended: "the dollar budget has no room for a round
  like the last, which cost $107.20". The script copied the run to
  `scl_v7/backups/a2_run_1_round3_20261130_2315` and resumed it with the limit of 472.
  **Round 4 began at 23:16**: 4 strategies about the end phase and the wear of the cathode
  start from attempt 23, 1 from nothing.
- **23:56** like for like, for you and for no agent: attempt 23 through the benchmark's own
  runner on its 100 train seeds: **0.7639 mW, 0 failed** (start 0.442, middle 0.899, end
  0.758, run-out 0.666; `results/iteration_1/training_check_023.json`). Recurrent network
  0.7683, attempt 14 of round 2 0.7624, attempt 10 of round 1 0.7546, SAC 0.6924.
- **01:53** all revisions of round 4 done, no failed desk session, 437.43 dollars. Attempt 39
  (hydrogen, anode_cliff_guarded_resistance, built on attempt 23) 0.7716; attempts 33, 34, 35
  and 36 stand at 0.7678, the score of attempt 23 that they started from; attempt 31 0.7670,
  attempt 40 0.7641, attempt 32 0.7637, and the two from nothing 0.7512 and 0.7509. The budget
  guard ended itself at 01:53, when round 4 reached its search.
- **03:29** fourteen review answers of gemini-3.8-flash failed within 5 seconds with "Broken
  pipe". The token had last been renewed at 01:24, so these sessions started together with a
  token that had run out; I think that is why, and I did not confirm it. The token file was
  renewed at 03:29 and stayed. The loop gave those reviews to Haiku, hydrogen and neon, and
  the round went on.
- **04:12** round 4 closed. Searches: attempt 33 kept its declared values, attempt 39 tuned
  values, 0.7717. Skill `min_heat_for_feed` admitted (attempt 38: 0.751 with it, 0.732
  without), `track_voltage_knee` refused. **Selected: attempt 39**, 0.7717 on the evaluation
  seeds and 0.7703 on the selection seeds, no failed episode. Library: 6 skills with a
  measured effect.
- **04:16** the run ended: "the attempts budget is spent", 446.50 dollars. I copied it to
  `scl_v7/backups/a2_run_1_round4_20261201_0416`, stopped the token guard and deleted its copy
  of the token (it copied the file 52 times and never had to restore it).
- **04:28** attempt 39 on the benchmark's train seeds: 0.7678, 0 failed (the summary above).
- **06:41** on your word ("simply commit and push to main") the plugin with the record of
  the run went to the main branch of scl_plugins, and the change to soft_control_loop to its
  main branch (see the thread for the commits).
