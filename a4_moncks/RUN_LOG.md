# A4 loop, 2 December 2026: spend and decisions

Times are Europe/Paris. Dollars are the loop's count at list prices, as in the A1, A2 and A3
runs; the limit for everything was 500 and is 600 since 2 December 05:47 (decision 17).

## Summary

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

## Spend

The loop's count is cumulative over the run. My checks before a start are outside it.

| When | What | Dollars | The loop's count | Outside it |
|---|---|---:|---:|---:|
| 2 Dec 05:40 | Trial of all agents of the setup (`runs/agents_trial_1.txt`), all 20 ok | 0.75 | | 0.75 |
| 05:43 | First start, stopped at 05:47 after its plan for decision 17 (`runs/try_0`): two calls of Opus | 0.65 | | 1.40 |
| 05:48 | Desk trial of gemini-4-carbon at effort high, ok | 0.27 | | 1.67 |
| 09:07 | Desk trials of the Claude tool's Sonnet, Opus and Haiku for round 2, all 5 ok | 0.05 | | 1.72 |
| 05:49 to 09:57 | Round 1 | 154.98 | 154.98 | 1.72 |
| 10:00 to 15:48 | Round 2 | 181.23 | 336.21 | 1.72 |
| 15:51 to 21:57 | Round 3, and the plan after it | 171.72 | 507.93 | 1.72 |
| | **All: 507.93 + 1.72** | **509.65** | | |

## Decisions

1. **What A4 is.** The task `a4_moncks/coexist` of microbesGYM: a reactor of 1 L with E. coli
   and yeast, one feed pump (0 to 0.2 L/h, a reservoir of 9.6 L), 1008 decisions of 10 minutes,
   score = the biomass harvested per hour (gDW/h) if both species stay above their thresholds
   at every reading, and 0 otherwise. I use the checkout `scl_v7/microbesGYM_v2` at `43491a5`,
   which holds the task; GitHub main (`13d608e`) differs from it only in a new kind of
   controller of `mgym-bench` and its tests, not in `envs/a4_moncks`, the engine or the modules
   that the wrapper imports.
2. **Where the work lives.** `scl_v7/scl_plugins/a4_moncks/`, beside the three earlier plugins,
   with soft_control_loop at `c1d8193` (main), unchanged.
3. **Template.** The plugin follows `a3_syntgut` file by file. What is new in the wrapper: the
   task reads the biomass of both species at hour 0 for its score, which the lanes now read as
   the benchmark's own batch does; one actuator; the ages of two groups of sensors
   (`share_age`, `sample_age`); and the batch before hour 0, which the engine runs itself.
4. **The clock.** The task gives every controller the time and the feed left as sensors, and
   states the length of an episode. So the rule `no_clock` of the earlier plugins is gone: a
   program may use the clock and count from it. The two other rules stay as they were (nothing
   kept outside the memory; the observation as the only source, no model simulated with a
   solver).
5. **Failure.** `failed` is true when a species fell below its threshold (or the engine could
   not compute a decision). Such an episode scores 0, and a program with a failed evaluation
   episode ranks below every program with none, as in the benchmark's own searches.
6. **The wrapper is right.** Through it a constant 0.05 L/h scores 0.2253 gDW/h on seed 6001
   and 0.2397 on seed 6004, and the reference pulses 0.2645 and 0.2760: the ranges of TASK.md
   (0.225 to 0.240 and 0.263 to 0.276 on the seeds 6001 to 6005, lowest yeast 0.318 to 0.383
   against its 0.32 to 0.38). Lane 0 of a batch gives the score of the episode alone. A seed of
   the test split is refused. 9 tests pass (`tests/`). The benchmark's periodic controller,
   replayed through `bridge.py` on the 100 train seeds with the backend jax, gives its
   scorecard's mean, 0.219232, with a largest difference of 1.3e-7 on a seed
   (`results/iteration_1/periodic_check_training.json`; the scorecard was made with the backend
   reference).
7. **Speed.** One episode takes about 3 s of one core on the backend jax, and a batch of 16
   lanes about 18 s: a sixth of A3. So the desk plays are as in A3 (96 + 48 + 48), and the
   search of constants is the larger one of A1 again: 6 generations of 24 candidates on 48
   seeds, for the 4 best programs of a round.
8. **True values for the agents.** 13 values at every decision (the outflow of biomass, the two
   biomasses, the three true concentrations, the seven enzyme levels) and 3 once per episode
   (the length of the batch and the two death rates).
9. **The first mark.** Four fixed schedules of TASK.md on the 100 train seeds
   (`results/iteration_1/fixed_settings_6001_6100.json`): 0.03 L/h scores 0.1308 with no
   episode lost; 0.05 L/h 0.1210 with 48 lost (0.2301 without the condition); pulses every
   10.5 h 0.1894 with 29 lost (0.2654 without the condition); pulses every 14 h 0.1743 with 34
   lost. The lost episodes are those with a high death rate of the yeast (0.0155 per hour in
   the mean of the lost, 0.0129 of the kept). The mark `hold` is 0.1834, the pulses every
   10.5 h on the evaluation seeds 6021 to 6100 (25 of 80 lost), with no failed episode; then
   every 0.0025 gDW/h to 0.30 and every 0.005 to 0.60.
10. **The top of the ladder is a physical bound** (the lesson of A3, whose ladder was passed in
    one round): the 9.6 L of feed hold 288 g of glucose, and the pathway of the model with the
    highest yield, the yeast's fermentation with its acetate and ethanol used again, makes
    0.314 gDW of a gram of glucose, so 90 gDW in the week or 0.54 gDW/h. The ladder ends at
    0.60.
11. **For you, and for no agent: the benchmark's controllers on the same 100 train seeds**, read
    from their train scorecards and not replayed: `window_pulse` 0.2653, no episode lost; SAC
    0.2517, none lost; MPC 0.2438, 1 lost; policy search (iteration 3) 0.2270; fixed pause
    0.2247; periodic 0.2192; level pulse 0.2144; PI 0.1930; open loop 0.1688. On the test seeds:
    `window_pulse` 0.2618 with none lost of 50, SAC 0.2434 with 1 lost, MPC 0.2402 with 1 lost.
12. **Agents.** You asked on 2 December for what you asked for A3: Opus 5.5 high coordinates,
    several Gemini models and Sonnet, Opus and Haiku write, sparingly with Claude, no Fable, no
    ChatGPT. I took the seats with which A3 ended after your four messages of 1 December
    ("no. from Google"): every coding agent through Google's tool, which today offers
    gemini-4-neon, gemini-4-hydrogen and gemini-4-carbon and Claude Opus 5.5 and Sonnet 5.5,
    and no Haiku. Writers: 3 neon (1 at xhigh), 3 hydrogen (1 at xhigh), 3 Sonnet 5.5 high,
    1 Opus 5.5 high (new: it has not written in a run). Reviewers: 5 Sonnet 5.5 medium,
    hydrogen at high and three times medium, neon twice medium. Carbon has no seat (73 dollars
    for one seat in round 1 of A3). Opus 5.5 high coordinates and curates the skills through
    the Claude tool, the only part on your plan; the skill agent is offered the 4 best programs
    of a round, not all ten (13 dollars and 80 minutes in round 2 of A3).
13. **Money.** The setup stops asking agents at 460. A guard (`tools/budget_guard.sh 585`)
    stops the whole run if its count passes 485. The loop starts a round only if its count and
    the cost of the last round together stay within 460, and it drops a round whose count
    reaches 460 before its reviews are done (round 3 of A3 came within 4 dollars of that). So I
    let a round begin only if the count, the cost of the dearest round so far and a sixth of it
    more stay within 460; otherwise I stop the run at the checkpoint or change the seats.
14. **Sessions of 30 minutes** for every seat. In A3, 36 and 40 minutes did not end the
    sessions that are stopped at their limit, and cost more.
15. **Stop rules I hold, from A1 to A3.** The loop halts itself when 3 sessions fail within
    60 s. I also stop it if the Claude tool's models pass 80 dollars at list prices, if
    `play.py` fails for every desk for 10 minutes, or if memory or disk runs out.
16. **Gemini sign-in.** The token file was there and sandboxed calls answered at 05:34 and
    05:40. A guard (`tools/token_guard.sh`) keeps a copy of the token file. The project's
    coordinator was told at 05:45 that no session should run `agy` outside the sandbox on this
    computer during the run.

17. **Your messages "why no carbon?" (05:45) and "yes add one carbon. We can increase the limit
    cost to 600" (05:47).** The first start had played its baseline and Opus had planned round
    1 (0.65 dollars); the ten writers had begun 16 seconds before. I stopped it and started
    again at 05:49 with gemini-4-carbon at effort high in the seat of the third Sonnet writer.
    Writers now: 3 neon (1 at xhigh), 3 hydrogen (1 at xhigh), 2 Sonnet 5.5 high, 1 Opus 5.5
    high, 1 carbon high. Carbon reviews nothing and is counted at 4.00 / 20.00 with no cached
    price, an upper bound, as in A3. The limit for everything is 600: the setup stops asking
    agents at 560 and the guard stops the run at 585 (this replaces the 460 and 485 of
    decision 13; the rule for beginning a round is the same with 560). A round should cost
    about 175 dollars with the carbon seat, so 560 buys three rounds.
18. **Your message of 09:04: "In next round please use claude's Opus, Sonnet and Haiku. You can
    also wait for more than 30 min for a program and your agentic job is to figure out why a
    program fails and fix it"** (you had asked "Opus from Google?" at 09:01 and answered "no"
    to my question whether the Opus writer of Google's tool should stay). Prepared at 09:07 as
    `build/setup_round2.json`; `description`, `experiments`, `prices` and `roles` differ from
    round 1, and `tools/boundary.sh` puts it in place at the checkpoint of round 1.
    - **Seats.** Google's Opus and Sonnet leave. Writers: 3 neon (1 at xhigh), 2 hydrogen (1 at
      xhigh), 1 carbon, and through the Claude tool 2 Sonnet high, 1 Opus high and 1 Haiku high
      (in the seat of the third hydrogen writer, the model with the weakest programs of round
      1). Reviewers: 3 Sonnet medium and 3 Haiku medium of the Claude tool, 3 hydrogen medium,
      2 neon medium. All five Claude settings answered at a sandboxed desk (0.05 dollars).
    - **Why sessions failed in round 1**, read from what the stopped tools had printed
      (`runs/run_1/attempts/*/stopped`). Six sessions were stopped at 31 minutes; two of them
      had changed `program.py` and handed that in (carbon and Sonnet), and four handed
      nothing in (hydrogen three times, neon once). (I first counted seven and three, and
      wrote that to you at 09:07; six and two is what the log holds.) All four were working on a simulator
      of the reactor that they had written themselves from the equations, in the scratch
      folder of Google's tool, and swept variants on it for minutes at a time ("sweeping
      last-day parameters on the 16-seed digital twin", "waiting for the v7 sweep on 40
      synthetic episodes"); the hydrogen writer of attempt 5 played no real episode in 31
      minutes. A desk tells the minutes that are left only in the result of a play, so these
      sessions never saw the time, and their best variant stood in a scratch file when the
      tool was stopped. They wrote a simulator because a desk had 96 real episodes and 48 more
      for a revision, 6 plays of 16. The Sonnet session of attempt 6 waited 25 minutes in
      `while pgrep -f "play.py --episodes"`, a loop that finds its own command line.
    - **What is changed.** A desk gets 320 episodes and 160 more for each revision (16
      episodes take about 20 s here). Neon and hydrogen get 45 minutes; carbon keeps 30 (its
      stopped session handed its program in, and a session costs about 22 dollars). The
      description ends with a paragraph AT YOUR DESK: play the real episodes and write no
      simulator of your own; look at the minutes left every few minutes (`python3 play.py
      --left`); keep the best program in `program.py` at all times; work in the desk's folder;
      do not wait for `play.py` in a loop over pgrep.
    - **Money.** Round 2 should cost about 200 dollars. My alarm for the Claude tool's models
      goes from 80 to 150 dollars at list prices, since you asked for them.
19. **No failed episode on 80 seeds is not yet no failed episode (09:57).** The four finalists
    of round 1 had no failed episode among the 80 evaluation episodes, and lost a species in 2
    to 4 of the 100 selection episodes. Read from `runs/run_1/attempts/*/selection.json`:
    every loss is the yeast, first below its threshold between hour 155.8 and hour 167.3, at
    0.230 to 0.250 gDW/L at its lowest, in an episode whose yeast dies 1.09 to 1.19 times
    faster than nominal (the seed 30019, at 1.19, is lost by all four). On the evaluation
    episodes the same programs end their worst episode at 0.252 to 0.258 gDW/L. So they harvest
    down to the threshold on the episodes they were made on. The benchmark's best controller
    loses none in 200 episodes, so a program of the loop that loses 2 or 3 in 100 would stand
    behind it on the test seeds whatever its harvest. Changes from round 2
    (`build/setup_round2.json`; `selection` and `tuning` now differ from round 1 too):
    - The description gets the paragraph ON EPISODES THAT NOBODY HAS PLAYED: what happened, as
      counts and margins and with no seed named, and that a program is to be judged by its
      smallest margin over all the episodes that an agent plays. This tells the agents
      something about the selection episodes, which are therefore no longer wholly unseen by
      the loop; they are training episodes of the benchmark, and the test seeds are untouched.
    - A desk draws its episodes from 256 experiment seeds (32001 to 32256) in place of 32.
    - The search of constants ranks on 96 seeds (31001 to 31096, 16 for a generation) in place
      of 48, for the 3 best programs in place of 4: a setting that loses 3 % of its episodes
      passes 48 seeds with no loss one time in four, and 96 seeds one time in twenty.
    - The selection replays 6 finalists in place of 4.
20. **Round 3, the last that the money allows (15:51, `build/setup_round3.json`;
    `description`, `selection`, `curate` and `budgets` differ from round 2).** The count stands
    at 336.21 and round 2 cost 181.23; with a sixth more that is 548, so a third round fits and
    a fourth does not. The seats stay as in round 2. The setup stops asking agents at 575 in
    place of 560 and the guard stops the run at 592 in place of 585, so that a round that
    costs up to 239 dollars is not dropped; the attempts end at 30. The paragraph ON EPISODES
    THAT NOBODY HAS PLAYED now also says what round 2 showed: every finalist lost the same
    selection episode, the corner of the fastest-dying yeast with a slow-dying E. coli and a
    short batch, by 0.002 to 0.011 gDW/L in the last 5 hours, that a fixed schedule keeps it,
    and that a desk has about 30 such episodes among its 256, to be played on purpose with a
    lowest yeast of at least 0.265. No seed is named. The selection replays 8 finalists, and
    the skill agent is offered the 2 best programs only, since no round follows.

## Progress

- **05:43** first start; stopped at 05:47 after its plan (decision 17), 0.65 dollars.
- **05:49** run started (`runs/run_1`); the baseline plays the four fixed schedules on the seeds
  6001 to 6020.
- **05:51** the baseline was played (2 minutes); **05:55** the coordinator planned the milestone
  `hold` with the subgoals `open_day_one`, `cruise_to_144` and `finish_week` and chose 5
  strategies, all from nothing: taper_rate_by_margin, probe_cycle, yeast_trajectory_duty,
  online_gain_loss_planner and front_load_then_recover; 10 coders began at their desks. 0.36
  dollars (Opus).
- **06:04** a neon writer (attempt 1) left no program after 12 minutes and no play; hydrogen took
  the attempt over. No sign-in failure.
- **07:53** all revisions of round 1 done, 149.70 dollars. On the 80 evaluation seeds (failed
  episodes, mean score): attempt 9 (neon, front_load_then_recover) 0 failed, 0.2576; attempt 10
  (carbon, same strategy) 0, 0.2552; attempt 4 (neon, probe_cycle) 0, 0.2547; attempt 7 (Opus
  from Google, online_gain_loss_planner) 0, 0.2460; attempt 3 (Sonnet, probe_cycle) 0, 0.1613;
  attempt 2 (hydrogen) 1 failed, 0.2495; attempt 6 (Sonnet) 5, 0.2370; attempt 8 (hydrogen) 5,
  0.2349; attempt 5 (hydrogen, then Sonnet) 7, 0.2357; attempt 1 (hydrogen) 27, 0.1776. By
  model: carbon 65.04 for 3 sessions (21.7 each, counted with no cached price), neon 41.37 for
  12, hydrogen 32.11 for 18, Sonnet from Google 6.54 for 14, Opus from Google 4.29 for 3, Opus
  of the Claude tool 0.36. Five sessions handed nothing in: the neon writer of 06:04, and four that were stopped at
  their limit of 1860 s (hydrogen three times, neon once); two more were stopped at the
  limit and handed in a changed program (carbon and Sonnet). The search of constants goes to
  attempts 4, 7, 9 and 10.
- **08:22 to 09:40** the searches of round 1, about 25 minutes each (2736 episodes): attempt 4
  kept tuned values, attempt 7 kept tuned values, attempt 9 kept its declared values, attempt 10
  kept values a quarter of the way to the tuned ones. **09:40** the reviews barred no program.
  **09:45 to 09:53** skills of the four best programs: `yeast_guard_deficit` admitted (attempt
  4: 0.258 with it and none failed, 0.182 with 26 failed without), `safe_sprint_volume`
  admitted (attempt 4: 0.258, 0.256 with 1 failed), `initial_carbon_pause` admitted (attempt 9:
  0.258, 0.246 with 1 failed); one refused.
- **09:57** round 1 closed, 154.98 dollars (154.74 for the round). On the 100 selection seeds
  (failed, mean): **attempt 10 (carbon) 2 failed, 0.2515**, selected; attempt 9 (neon) 3,
  0.2500; attempt 7 (Opus from Google) 3, 0.2461; attempt 4 (neon) 4, 0.2481. On the 80
  evaluation seeds, all with none failed: attempt 4 0.2578, attempt 9 0.2576, attempt 10
  0.2563, attempt 7 0.2537. Marks met: `hold` to `reach_2575`. By model: carbon 65.04, neon
  42.08, hydrogen 32.78, Sonnet from Google 6.75, Opus from Google 4.29, Opus of the Claude
  tool 4.04.
- **09:57** the script copied the run to `scl_v7/backups/a4_run_1_round1_20261202_0957` and
  resumed it with the setup of round 2 (decision 18). **09:59** I stopped the resumed run while
  it read its baseline, at 154.98 dollars, for decision 19, and resumed it at **10:00**.
- **10:04** round 2 planned: mark `reach_2600` with the subgoals `dense_start_48`,
  `margin_cruise_144` and `finish_with_margin`; 3 strategies start from attempt 4
  (back_calculated_final_volume, dual_estimate_guard, early_death_class_budget) and 2 from
  nothing (paired_probe_rates, log_ratio_regulator). Writers: 3 neon, 2 hydrogen, 1 carbon, and
  of the Claude tool 2 Sonnet, 1 Opus, 1 Haiku.
- **13:11** all revisions of round 2 done, 331.20 dollars. **No session failed in round 2**:
  none was stopped with nothing handed in, where round 1 had five (decision 18). The agents
  played 24 to 61 times each on real episodes, against 7 to 27 in round 1. On the 80 evaluation
  seeds **all ten programs have no failed episode**: attempt 20 (neon, log_ratio_regulator,
  from nothing) 0.2583; attempt 11 (hydrogen) 0.2578; attempt 14 (hydrogen) 0.2578; attempt 16
  (Haiku) 0.2571; attempt 13 (neon) 0.2565; attempt 12 (Sonnet) 0.2541; attempt 15 (Opus)
  0.2535; attempt 17 (neon) 0.2529; attempt 18 (Sonnet) 0.2488; attempt 19 (carbon) 0.2439.
  The search of constants, now on 96 seeds, goes to attempts 11, 14 and 20.
- **13:11 to 15:31** the searches of round 2 on 96 seeds, about 45 minutes each (4512 episodes).
  Attempts 11 and 14 hold the same program in the end and kept their second-best candidate:
  in their last generations every one of the 24 candidates had a failed episode among the 96
  tuning seeds. Attempt 20 kept its declared values (1 of its 5 finalists had no failed
  episode, at 0.2576). **15:31** the reviews barred no program. **15:35 to 15:43** skills:
  `ramp_primer_rate` admitted (attempt 20: 0.258 with it and none failed, 0.247 with 3 failed
  without); `late_recovery_pulse_cap` not admitted.
- **15:48** round 2 closed, 336.21 dollars (181.23 for the round). On the 100 selection seeds
  (failed, mean), six finalists: **attempt 20 (neon, log_ratio_regulator, written from
  nothing) 1 failed, 0.2551**; attempts 11 and 14 (hydrogen, one program) 1, 0.2545; attempt
  13 (neon) 1, 0.2526; attempt 12 (Sonnet) 1, 0.2510; attempt 16 (Haiku) 2, 0.2512. No mark
  was met: the best on the evaluation seeds is 0.2583 and the next mark 0.2600. By model so
  far: carbon 131.25 (66.21 in round 2 for 3 sessions), neon 115.22, hydrogen 64.84, Opus of
  the Claude tool 11.18, Sonnet from Google 6.75, Opus from Google 4.29, Sonnet of the Claude
  tool 2.54, Haiku 0.15. The run was stopped at the checkpoint and copied to
  `scl_v7/backups/a4_run_1_round2_20261202_1548` (`tools/boundary_stop.sh`).
- **15:50** I played eight fixed schedules by hand on the selection episode that every finalist
  lost (yeast death rate 1.19 times nominal, E. coli 0.87, batch 12.3 h): 3 h at 0.2 L/h every
  14 h (7.2 L) keeps the yeast at 0.255 gDW/L and scores 0.192; 2 h every 10.5 h (6.4 L) keeps
  it at 0.264 and scores 0.169; 0.03 L/h keeps it at 0.271 and scores 0.130; the reference
  pulses (9.6 L) lose it at hour 136. The finalists fed 7.0 to 7.4 L there and fell to 0.239
  to 0.248 between hour 163 and hour 167.5. So the episode can be kept, with about 0.3 L less.
- **15:51** round 3 begun (decision 20).
- **16:00** like for like with the benchmark, for you and for no agent: attempt 20 through the
  benchmark's own runner on its 100 train seeds 6001 to 6100 (`bridge.py --split training`,
  `results/iteration_1/training_check_020.json`): **0.2596 gDW/h, 0 failed**, lowest yeast of
  any episode 0.268, 9.29 L fed in the mean. The benchmark's train scorecards, read and not
  replayed: `window_pulse` 0.2653 with none failed (lowest yeast 0.252, 9.47 L); SAC 0.2517;
  MPC 0.2438 with 1 failed. Seed by seed against `window_pulse`: -0.0057 gDW/h (standard error
  0.0007), higher on 6 of 100.
- **16:10** for you and for no agent: the benchmark's `window_pulse` replayed through
  `bridge.py` on the loop's 100 selection seeds 30001 to 30100
  (`results/iteration_1/window_pulse_on_selection_seeds.json`): 0.2625 gDW/h, 0 failed, lowest
  yeast of any episode 0.255. On the episode that every finalist of the loop lost it scores
  0.2089 with the yeast at 0.259 and 7.62 L fed: more feed than the loop's programs gave it
  (7.0 to 7.4 L), and the yeast kept. So on these seeds the loop's best of round 2 (0.2551, 1
  failed) stands 0.0074 behind it, and the difference is in when the feed is given, not only
  in how much.
- **15:55** round 3 planned: mark `reach_2600`; strategies ramp_primed_pulses,
  pause_until_ethanol_spent, trough_forecast_planner, size_matched_rate and steady_tail.
  Writers as in round 2.
- **19:08** all revisions of round 3 done, 502.94 dollars. No session failed. On the 80
  evaluation seeds, nine programs with no failed episode: attempt 22 (neon,
  ramp_primed_pulses) 0.2613; attempt 28 (carbon, size_matched_rate) 0.2609; attempt 29 (neon,
  steady_tail) 0.2607; attempt 30 (hydrogen, steady_tail) 0.2604; attempt 27 (Sonnet) 0.2599;
  attempt 24 (Opus) 0.2583; attempt 21 (Sonnet) 0.2582; attempt 23 (hydrogen) 0.2579; attempt
  26 (neon) 0.2567; and attempt 25 (Haiku) 0.2331 with 3 failed. The search goes to attempts
  22, 28 and 29.
- **19:08 to 21:38** the searches of round 3: attempts 22 and 28 kept their declared values,
  attempt 29 kept tuned values. **21:41** the reviews barred no program. **21:45** skill
  `endgame_safe_const_rate` admitted (attempt 29: 0.264 with it and none failed, 0.219 with 15
  failed without). Library: 5 skills.
- **21:55** round 3 closed. On the 100 selection seeds (failed, mean), eight finalists:
  **attempt 28 (carbon, size_matched_rate, built on attempt 20) 0 failed, 0.2594**; attempt 30
  (hydrogen, steady_tail) 0, 0.2590; attempt 21 (Sonnet of the Claude tool,
  ramp_primed_pulses) 0, 0.2569; attempt 29 (neon) 1, 0.2601; attempt 22 (neon) 1, 0.2580;
  attempt 27 (Sonnet) 1, 0.2567; attempt 23 (hydrogen) 1, 0.2553; attempt 24 (Opus) 1, 0.2551.
  Every one of the five losses is the episode of decision 20. The three programs that keep it
  feed it 6.6 to 7.2 L and end it at 0.256 to 0.264 gDW/L. Marks met: `reach_2600` and
  `reach_2625` (attempt 29, 0.2636 on the evaluation seeds with its new skill). Round 3 cost
  170.97 dollars.
- **21:57** the coordinator planned once more (0.75 dollars) and **the run ended: "the attempts
  budget is spent", 507.93 dollars.** 144 sessions at desks in all; 6 ended with an error, all
  in round 1.
- **21:58** I stopped the two guards and deleted the copy of the token (the guard copied the
  file 45 times and never had to restore it). The run was copied to
  `scl_v7/backups/a4_run_1_round3_20261202_2158`.
- **22:02 and 22:07** attempts 28 and 30 on the benchmark's train seeds through its own runner:
  0.2619 and 0.2613, 0 failed (the summary above). The record is in `results/iteration_1`.
- **22:25** attempt 29 on the benchmark's train seeds through its own runner: 0.2645, 0 failed,
  lowest yeast 0.252 (`results/iteration_1/training_check_029.json`; the summary above).
- **3 Dec 05:45** you asked how it was; nothing had run since the end. **05:46** your word:
  "yes", to the test and the commit. **05:49** the benchmark's `window_pulse` replayed on the
  test seeds through `bridge.py`: 0.261759, its scorecard's mean, largest difference 0.000001 on
  a seed. **05:52** attempt 28 on the test seeds 7001 to 7050, once: 0.2585 gDW/h, 0 lost,
  lowest yeast 0.261 (the summary above). The plugin with the record of the run then went to
  the main branch of scl_plugins.
