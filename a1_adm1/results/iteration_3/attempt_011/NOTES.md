# Controller Notes (`margin_at_high_load`)

## What `program.py` Does
`program.py` implements a clock-free, memory-only **proportional acid-forecast guard** coupled to a **carbonate-fused pH and washout-regulated high-load digester controller** (`act(observation, memory) -> ([sludge_rate, carbohydrate_rate], "margin_at_high_load")`):

1. **Present-Time Acid Forecast via Mass Balance (`vfa_est`, `vfa_forecast`)**:
   - Reconstructs pressure-corrected atmospheric methane flow ($Q_{\text{CH}_4,\text{atm}}$) and CO2 partial pressure ($P_{\text{CO}_2}$) from `ch4_flow`, `co2_flow`, and `ch4_pressure`.
   - Integrates the ADM1 acid mass balance forward from the newest laboratory total (`lab_vfa` at `t - lab_age`, or `0.24 kgCOD/m3` on day 1) across the fixed-length 8-entry ring buffer `hist`, adapting episode-specific sludge acid yield `a_sludge` online once per new lab sample (`lab_age == 4`, bounded in `[14, 36]`).
   - Adds positive-slope lookahead (`TUNED["vfa_lookahead"] * max(0, vfa_rate)`) and propionate sensitivity to form `vfa_forecast`.

2. **Carbonate-Equilibrium Chemical pH Fusion (`ph_chem`, `ph_fused`, `ph_safety`)**:
   - Estimates present-time chemical pH independently of the noisy (`0.1 pH`) probe from laboratory `inorganic_carbon`, smoothed `P_co2` (`KH_CO2 = 27.1 mM/bar`, `PKA1_EFF = 6.280`), downward `IC` trend (`lab_vfa < 1.35`), and VFA proton shift (`15.6 * (vfa_est - lab_vfa)`).
   - Fuses probe EMA and chemical pH (`ph_fused = 0.50 * ema_ph + 0.50 * ph_chem`, cutting RMSE from `0.045` to `0.031` pH) for unbiased steady-state regulation, and uses `ph_safety = min(ema_ph, ph_chem)` for safety guards so multi-step positive probe-noise streaks cannot blind the controller.
   - Replaces the sluggish slow-pH filter (`alpha = 0.06`, `+0.12–0.20 pH` ramp lag) with a faster `ema_ph_slow` (`alpha = 0.14` on `ph_fused`) and zero downward lag (`ph_ctrl = ph_fused` whenever `ph_fused < ema_ph_slow - 0.015`).

3. **Proportional Concentrate Guard, Anti-Overshoot Braking, and Adaptive Washout Relief**:
   - Computes `drop_risk` from falling `IC` (`ic_rate`) and falling `ph_fused`, blocking `high_ph_margin` relaxation of `vfa_ss_eff` and braking upward `carb_base_cmd` ramps while alkalinity is actively depleting, while tightening `vfa_ss_eff` below `ph_safety = 6.66`.
   - Fixes the Section 7 release order so upward concentrate release is always blocked (`max_release_up = 0.0`) whenever acids are above limit and rising (`vfa_excess > 0.05` and `vfa_rate > 0.05`), even below `110 m3/d`, while allowing faster high-pH rich-seed recovery (`6.5 m3/d` when `ph_fused > 6.90` with zero excess).
   - Triggers acute safety cuts on `ph_safety < 6.63` and `ema_co2_share > 0.504` (at `ph_safety < 6.76`, below healthy peak `0.500`).
   - Updates `ema_ic` faster (`alpha = 0.60` vs `0.30`) with pH-gated `need_ic_buf` so sludge buffering reaches `sludge_max` ahead of lean/medium ramp peaks without spiking during the Day 4 startup VFA dip, and lowers the washout-relief sludge floor smoothly from `380` down to `260 m3/d` during acute acid/pH overloads.

## What Revision Experiments Showed
- **Diagnosis of `RESULT.md` (80 episodes, 1 failure: seed `6037`) and `CRITIQUE.md`**:
  - The 79 non-failed episodes averaged `14,878.6 m3/d`, while the sole collapse (`6037`, `C = 1.336, P = 0.807, L = 1.040`) occurred at Phase 7–8 (steps 64–65) after `+0.062` positive probe-pH noise over 16 steps combined with `+0.15–0.20 pH` `ema_ph_slow` lag and 5-day `ema_ic` lag drove `carbohydrate_rate` to `181.86 m3/d` (`+30 m3/d` overshoot) while `sludge_rate` lagged at `359–383 m3/d` and `high_ph_margin` relaxed `vfa_ss_eff`.
  - Offline analysis also confirmed Critique #1 (section 7 `curr_carb < 110` release-order bug) and Critique #2 (fixed `380` washout relief floor), verified Critique #3 (`a_sludge` already converges by step 16–32 with slightly conservative `+0.02–0.11` bias), and showed `0.504` `ema_co2_share` separates healthy operation (`max = 0.5000` over 8,688 steps) from collapse onset.
- **Play 10 (`candidate_v1.py`, episodes `0..7`)**: Mean `14,535.0`, `0/8` failed, `8/8` passed `margin_at_high_load` (including `32007 = 12,500`, `min_ph = 6.634`), cutting ramp overshoot in half; however an extra `+0.60` startup VFA allowance spiked `32006` VFA to `3.64` and using negatively-biased `ph_safety` inside `high_ph_margin` trimmed rich-seed steady load.
- **Play 11 (`candidate_v2.py` -> final `program.py`, episodes `0..7`)**: Removing the extra startup VFA bonus, fixing VFA-recovery proton accounting in `ph_chem`, using unbiased `ph_fused` for `high_ph_margin` / `startup_frac`, and pH-gating `need_ic_buf` raised mean `net_methane` on `0..7` from **`14,570.9` to `14,594.0`** (`0/8` failed, **`8/8` passing `margin_at_high_load`**, `32007: 12,492 -> 12,511`, `32003: 12,919 -> 13,027`, rich-seed `net_methane_start` up `+122` to `+254 m3/d`, worst `min_ph` up `6.623 -> 6.632`, `max_total_vfa = 3.038`).
- **Play 12 (final `program.py`, 16 unseen episodes `16..31`, seeds `32017..32032`)**: Mean **`14,766.0 m3/d`**, **`0/16` failed**, `worst_min_ph = 6.6420` (`>= 6.50`), `worst_max_vfa = 3.0218` (`<= 4.0`). Seed `32018` (`C = 1.359, P = 0.842`, closely matching `6037`) scored `14,006 m3/d` with `min_ph = 6.6659` and `max_total_vfa = 2.548`. Across all 24 tested episodes (`0..7` + `16..31`): **`14,708.5 m3/d` mean, `0/24` failed, `23/24` passing `margin_at_high_load`, `worst_min_ph = 6.6316`, `worst_max_vfa = 3.0377`**.
