# Critique of program.py (margin_at_high_load)

Baseline for every comparison: program.py as it stands, 16 training episodes from position 0 (seeds 32001–32016): mean net_methane 14930, 0/16 failed, all 16 meet margin_at_high_load, lowest min_ph 6.6316 (seed 32007), highest max_total_vfa 3.04. The RESULT.md run (80 episodes) shows mean 14894, 0 failed, and 3 of 80 episodes missing margin_at_high_load (seeds 6030, 6040, 6078), each only on net_methane (12480, 12419, 12447 against 12500). The program already passes the milestone; the gains below are about the subgoal margin and the mean.

Each variant below changes one constant of program.py and is played on the same 16 episodes. The copies are in this folder (cand_phlo.py, cand_vss.py, cand_ph.py, cand_smax.py); program.py is unchanged.

## 1. Lower ph_target toward 6.64 (largest measured gain)

- Evidence: `ph_target` 6.70 → 6.64 (cand_phlo.py) gives mean 15004 against 14930 (+74), 0/16 failed. It raises net_methane in 15 of 16 episodes (e.g. 32007: 12511 → 12655, which is the closest one to the 12500 margin; 32014: 15081 → 15143; 32016: 14802 → 14930). Its cost is min_ph: it falls to 6.556 in seed 32001 (baseline 6.675), and to 6.56–6.61 in several others. The subgoal's floor is 6.5, so the margin is thinner but still met in all 16.
- The other direction is worse: `ph_target` 6.70 → 6.76 (cand_ph.py) gives mean 14451 (−479).
- Where: TUNED["ph_target"] (line 10); it sets ph_err in section 6 and the step sizes in section 6 and section 8.
- Why this is the lever: at the high-load end the carbohydrate rate is held where ph_err ≈ 0, so the pH setpoint decides the steady concentrate rate (true carb 130–150 at true pH ≈ 6.70 in the 80-run). The acid guard is not what limits it there: max_total_vfa stays 2–3 and steady true acids 0.5–0.8.
- Caution: several safety thresholds are absolute pH values and do not move with ph_target: 6.58, 6.62, 6.63, 6.66 and 6.76 (sections 5, 6, 7 and 8, e.g. `cut += 550.0 * (6.63 - ph_safety)`). When the target is near 6.64, these thresholds sit in the same band as the regulation and may fight it. A better form is to express them as offsets from ph_target, so the search can move the setpoint without changing the safety margins. Check that the RANGES lower bound 6.58 stays below the lowest setpoint you want to test.

## 2. Do not widen vfa_limit_ss upward; narrow its range (safety)

- Evidence: `vfa_limit_ss` 0.80 → 1.10 (cand_vss.py) gives 5 of 16 episodes failed and mean 12693. The default range is [0.45, 1.40], so the upper part of the range is unsafe, and the search will spend candidates there and rank them below every safe one.
- Where: TUNED/RANGES["vfa_limit_ss"] (lines 7 and 17), used in `vfa_ss_eff` (section 5).
- Change: narrow the range to about [0.45, 1.00] so that the search is not tempted into failures. Keep 0.80 as the declared value. Do not raise it to chase the subgoal's 4.0 acid bound: the steady acids are 0.5–0.8 and the guard is what keeps the collapses away.

## 3. sludge_max is not the limit at high load (no change recommended)

- Evidence: `sludge_max` 450 → 520 (cand_smax.py) gives mean 14866 (−64), with 0/16 failed and no gain in any episode except 32007 (12511 → 12563). The sludge rate does sit at the 450 cap from about step 70 onward in the 80-run (e.g. seed 6040), so the cap is binding, but raising it lowers the pH and the carbohydrate rate follows it down. The cap is a buffer, not a free rate.
- Where: TUNED["sludge_max"] (line 13), used in section 8 (`sludge_high`).
- Recommendation: leave the cap where it is. If the range is widened, do it on the low side (down to 280), where the search may find a tighter washout guard, not on the high side.

## 4. The start phase is the slowest part (not tested)

- Evidence (80-run): net_methane_start averages 10949 against middle 15823 and end 15939. The three episodes that miss the subgoal have start values of 10665 (seed 6040) and similar ones, so their gap to 12500 comes mostly from the middle and end phases, which is the pH ceiling of item 1.
- The start is where the concentrate ramp is slow: in seed 6040 carbohydrate_rate reaches 63 by step 8 and 70–86 over steps 9–16, and only reaches 150 by steps 41–48, while the true acids peak at about 2.2 kgCOD/m3 over steps 17–32. Changing the ramp (CARB_RAMP_MAX and the max_up_cmd clamps in section 6) is worth one trial, but I did not measure it, so treat it as a hypothesis.

## What was not changed

- program.py is unchanged. The candidate copies in this folder are for measurement only.
- Limits used: 8 play calls of 16 episodes, about 25 minutes of the 30-minute budget. 8 episodes remain.
