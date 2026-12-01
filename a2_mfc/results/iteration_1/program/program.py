"""Anode-cliff-tracking controller with cathode capacity probing, wear bounding, feed estimation, and saturation downshift."""
import math

from cap_wear_by_current import cap_wear_by_current
from cathode_capacity_probe import cathode_capacity_probe
from estimate_feed_strength import estimate_feed_strength
from saturation_downshift import saturation_downshift

TUNED = {
    "cliff_margin": 0.048007,
    "temp_run": 34.9067,
    "temp_sat_min": 19.6009,
    "sat_feed_margin": 0.995242,
    "feed_frac": 0.993654,
    "mppt_step": 0.0248732,
    "air_margin": 1.12748,
    "v_weight": 0.119948,
    "ac_surplus_thr": 0.0667513,
    "ac_r_drop": 0.10453,
}

RANGES = {
    "cliff_margin": [0.015, 0.14],
    "temp_run": [31.5, 35.0],
    "temp_sat_min": [18.0, 28.0],
    "sat_feed_margin": [0.88, 1.35],
    "feed_frac": [0.75, 1.06],
    "mppt_step": [0.012, 0.080],
    "air_margin": [1.03, 1.38],
    "v_weight": [0.0, 0.45],
    "ac_surplus_thr": [0.02, 0.25],
    "ac_r_drop": [0.04, 0.28],
}

SUBGOAL = "weak_feed_end_power"
R_START = 16.0
S_LOW = 0.60
S_HIGH = 1.35
KS_SUB = 0.0155
Y_STOICH = 0.0245
I_BOOST_END = 0.98
STEP_SECONDS = 21600.0
DQ_CLIFF_RELOC = 550.0
COD_JUMP_FRAC = 0.15


def _clip(x, lo, hi):
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x


def _f_wash(temp_c):
    # Calibrated fermenter washout feed rate (mL/d) at typical dissolved O2 (~0.029 mg/L)
    return 32.0 + 5.75 * (temp_c - 18.0)


def _x_opt(s_kg):
    # Monod fraction F*/F_wash maximizing substrate conversion F*(S - S_out)
    x = 1.0 - math.sqrt(KS_SUB / (max(0.20, s_kg) + KS_SUB))
    return _clip(x, 0.74, 0.896)


def _feed_opt_for_temp(temp_c, s_kg):
    fw = _f_wash(temp_c)
    f_raw = fw * _x_opt(s_kg) * TUNED["feed_frac"]
    return _clip(f_raw, 25.0, min(200.0, 0.915 * fw))


def _s_out_est(feed_ml_d, temp_c):
    fw = max(30.0, _f_wash(temp_c))
    frac = _clip(feed_ml_d / fw, 0.15, 0.93)
    return KS_SUB * frac / max(0.07, 1.0 - frac)


def act(observation, memory):
    v = float(observation["cell_voltage"])
    cod = observation["dissolved_cod"]
    lab_age = observation["lab_age"]
    r_prev = float(observation["resistance"])
    feed_prev = float(observation["feed_pump"])
    air_prev = float(observation["air_supply"])
    temp_prev_obs = float(observation["heater"])

    v_pos = max(0.0, v)
    v_prev_step = memory.get("v_prev_step", v_pos)
    memory["v_prev_step"] = v_pos

    i_prev_a = v_pos / max(5.0, r_prev)
    i_prev_ma = i_prev_a * 1000.0
    i_prev_step = memory.get("i_prev_step", i_prev_ma)
    r_prev_step = memory.get("r_prev_step", r_prev)
    memory["i_prev_step"] = i_prev_ma
    memory["r_prev_step"] = r_prev

    p_now_mw = (v_pos * v_pos) / max(5.0, r_prev) * 1000.0
    p_prev_mw = memory.get("p_prev_mw", p_now_mw)
    memory["p_prev_mw"] = p_now_mw
    q_est = memory.get("q_est", 0.0) + i_prev_a * STEP_SECONDS
    memory["q_est"] = q_est

    if "v_ema" not in memory:
        memory["v_ema"] = v_pos
        memory["v_slow"] = v_pos
        memory["v_hi"] = v_pos
        memory["i_ema"] = i_prev_ma
    else:
        memory["v_ema"] = 0.50 * memory["v_ema"] + 0.50 * v_pos
        memory["v_slow"] = 0.85 * memory["v_slow"] + 0.15 * v_pos
        memory["i_ema"] = 0.50 * memory["i_ema"] + 0.50 * i_prev_ma
        if v_pos > memory["v_hi"]:
            memory["v_hi"] = 0.65 * memory["v_hi"] + 0.35 * v_pos
        else:
            memory["v_hi"] = 0.985 * memory["v_hi"] + 0.015 * v_pos

    # Three-stage startup driven purely by cell voltage and current (no clock)
    stage = memory.get("stage", "pre")
    just_entered_run = False
    if stage == "pre":
        v_trig = max(0.0048, 0.00024 * R_START)
        if (
            memory["v_ema"] >= v_trig
            or v >= v_trig + 0.0035
            or (memory["i_ema"] >= 0.25 and memory["v_ema"] >= 0.0030)
        ):
            stage = "boost"
            memory["stage"] = stage
    if stage == "boost":
        if memory["i_ema"] >= I_BOOST_END or i_prev_ma >= I_BOOST_END * 1.12:
            stage = "run"
            just_entered_run = True
            memory["stage"] = stage

    # Observe cathode capacity probe and apply physical wear ceiling (skills)
    just_probed_air = False
    q_salt_before = memory.get("q_salt_est", 2900.0)
    if stage == "run":
        just_probed_air = cathode_capacity_probe(memory, v_pos, q_est)
        q_salt_cur = memory.get("q_salt_est", 2900.0)
        q_salt_inv = cap_wear_by_current(1.0 / max(1000.0, q_salt_cur), q_est, i_prev_ma, air_prev)
        memory["q_salt_est"] = 1.0 / q_salt_inv
    probe_tightened = just_probed_air and (memory.get("q_salt_est", 2900.0) < q_salt_before - 1.0)

    # Online feed-strength estimate (skill)
    t_ref = memory.get("t_cmd_prev", TUNED["temp_run"])
    s_est = estimate_feed_strength(
        memory,
        cod,
        lab_age,
        stage == "run",
        memory["v_ema"],
        v_pos,
        air_prev,
        feed_prev,
        t_ref,
        memory["i_ema"],
    )
    s_use = s_est if s_est is not None else 0.90
    u = _clip((s_use - S_LOW) / (S_HIGH - S_LOW), 0.0, 1.0)

    # Cathode salt factor from online Q_salt estimate + bounded reactive knee trim
    q_salt_est = memory.get("q_salt_est", 2900.0)
    salt_est = 1.0 / (1.0 + q_est / max(1000.0, q_salt_est))

    air_trim = memory.get("air_trim", 1.0)
    mppt_active = memory.get("mppt_active", False)
    r_dropped = (r_prev < r_prev_step * 0.992)
    anode_cliff_drop = (
        r_dropped
        and v_pos < v_prev_step - 0.015
        and i_prev_ma < i_prev_step * 1.004
    )
    v_hi = memory["v_hi"]
    if probe_tightened:
        air_trim = 1.0
    elif (
        stage == "run"
        and mppt_active
        and air_prev < 0.97
        and not anode_cliff_drop
        and i_prev_ma >= 0.78 * 12.5 * salt_est * max(0.05, air_prev)
        and v_pos < 0.495
        and v_pos < v_prev_step - 0.010
        and i_prev_ma >= i_prev_step * 0.996
    ):
        air_trim = _clip(air_trim * 1.09, 0.96, 1.18)
    else:
        air_trim = 1.0 + 0.92 * (air_trim - 1.0)
    memory["air_trim"] = air_trim

    temp_plan = TUNED["temp_run"]
    feed_plan = _feed_opt_for_temp(temp_plan, s_use)
    i_plan_ma = Y_STOICH * feed_plan * max(0.35, s_use - 0.115)
    r_plan = _clip(((0.525 - 0.045 * u) / max(0.50, i_plan_ma)) * 1000.0, 120.0, 440.0)

    # Track lab COD baseline, jumps, and non-convertible baseline
    cod_val = float(cod) if cod is not None else None
    fresh_lab = (cod_val is not None and lab_age == 4)
    s_out_now = _s_out_est(feed_prev, temp_prev_obs)
    cod_jumped = False
    if fresh_lab and stage == "run":
        cod_prev_lab = memory.get("cod_prev_lab")
        if cod_prev_lab is not None and cod_val > cod_prev_lab * (1.0 + COD_JUMP_FRAC) and cod_val > cod_prev_lab + 0.05:
            cod_jumped = True
            if mppt_active:
                memory["pending_cliff_reloc"] = True
        memory["cod_prev_lab"] = cod_val

        if "cod_ema" not in memory:
            memory["cod_ema"] = cod_val
        else:
            memory["cod_ema"] = 0.55 * memory["cod_ema"] + 0.45 * cod_val

        i_steady = abs(i_prev_ma - memory["i_ema"]) < 0.07 * max(memory["i_ema"], 0.5)
        v_ok = (v_pos >= 0.44 and memory["v_ema"] >= v_hi - 0.020)
        nonconv_obs = max(0.05, cod_val - s_out_now)
        if "cod_nonconv" not in memory:
            if mppt_active and i_steady and v_ok and 0.32 * s_use <= nonconv_obs <= 0.72 * s_use:
                memory["cod_nonconv"] = nonconv_obs
        elif mppt_active and i_steady and v_ok and not memory.get("ac_push_active", False):
            base_now = memory["cod_nonconv"] + s_out_now
            if 0.80 * base_now <= cod_val <= 1.18 * base_now:
                memory["cod_nonconv"] = 0.93 * memory["cod_nonconv"] + 0.07 * nonconv_obs

    if stage == "pre":
        r_cmd = R_START
        temp_cmd = 35.0
        feed_cmd = 25.0
        air_cmd = max(
            0.05,
            (TUNED["air_margin"] * max(memory["i_ema"], i_prev_ma) * 1.5) / (12.5 * salt_est),
        )
    elif stage == "boost":
        r_cmd = R_START
        temp_cmd = 35.0
        feed_cmd = feed_plan
        air_cmd = max(
            0.05,
            (TUNED["air_margin"] * max(memory["i_ema"], i_prev_ma, 0.85) * 1.4) / (12.5 * salt_est),
        )
    else:
        # Nominal air command from calibrated Q_salt (un-trimmed base for probe accuracy)
        i_trend = max(0.0, i_prev_ma - memory["i_ema"])
        i_proj = max(memory["i_ema"], i_prev_ma + 1.4 * i_trend, 0.55)
        if not mppt_active:
            i_floor_ramp = 1.00 + 1.15 * u
            i_proj = max(i_proj * 1.20, i_floor_ramp)
        elif air_prev < 0.985 and memory.get("t_cmd_prev", temp_plan) >= temp_plan - 0.5:
            i_proj = max(i_proj, 0.90 * i_plan_ma)
        i_lim_full = max(0.04, 12.5 * salt_est)
        air_nom_base = _clip((TUNED["air_margin"] * i_proj) / i_lim_full, 0.05, 1.0)
        air_nom = _clip(air_nom_base * air_trim, 0.05, 1.0)
        if i_prev_ma > 1.06 * memory["i_ema"] and air_prev < 0.985:
            air_nom = min(1.0, air_nom * 1.12)

        # Acetate surplus signal & cathode knee margin check
        has_nonconv = ("cod_nonconv" in memory)
        cod_base_now = memory["cod_nonconv"] + s_out_now if has_nonconv else 0.60 * s_use
        cod_ema = memory.get("cod_ema", cod_base_now)
        ac_surplus = max(0.0, cod_ema - cod_base_now) if has_nonconv else 0.0
        ac_surplus_fresh = (
            max(0.0, cod_val - cod_base_now)
            if (has_nonconv and cod_val is not None)
            else ac_surplus
        )
        thr = TUNED["ac_surplus_thr"]
        if fresh_lab and memory.get("ac_push_blocked", False):
            cod_at_block = memory.get("cod_at_block", cod_val)
            if ac_surplus_fresh < 0.65 * thr or cod_val > cod_at_block * 1.15:
                memory["ac_push_blocked"] = False

        # Track surge-immune unsaturated feed-strength anchor for saturation_downshift
        if (
            s_est is not None
            and air_prev < 0.94
            and not memory.get("ac_push_active", False)
            and not cod_jumped
            and v_pos >= 0.46
            and q_est > 600.0
        ):
            s_unsat_prev = memory.get("s_unsat")
            memory["s_unsat"] = s_use if s_unsat_prev is None else (0.75 * s_unsat_prev + 0.25 * s_use)

        i_lim_est = 12.5 * salt_est * min(1.0, max(air_prev, air_nom))
        air_can_push = (
            i_prev_ma < 0.89 * i_lim_full
            and (air_nom_base < 0.96 or (i_lim_full - i_prev_ma >= 0.16))
        )
        air_cathode_capped = (i_prev_ma >= 0.96 * i_lim_full and air_prev >= 0.985)

        # Cathode-saturation thermal & feed downshift (skill), gated on true cathode saturation
        # with anti-snap-back hysteresis while cathode remains loaded
        already_cooled = (memory.get("t_cmd_prev", temp_plan) < temp_plan - 0.4)
        still_sat = (
            already_cooled
            and (air_prev >= 0.93 or air_nom_base >= 0.93 or i_prev_ma >= 0.85 * i_lim_full)
            and v_pos >= 0.445
        )
        truly_sat = (
            still_sat
            or (air_prev >= 0.985 and (i_prev_ma >= 0.87 * i_lim_full or memory["i_ema"] < 0.97 * i_plan_ma))
            or (air_nom_base >= 0.98 and i_proj >= 0.91 * i_lim_full)
        )
        s_sd = s_use
        s_unsat = memory.get("s_unsat")
        if s_unsat is not None and (air_prev >= 0.94 or still_sat):
            if (has_nonconv and cod_ema > cod_base_now + 0.04) or cod_jumped or s_use > s_unsat * 1.05:
                s_sd = min(s_use, s_unsat * 1.04)
        if still_sat:
            s_sd_ema = memory.get("s_sd_ema", s_sd)
            s_sd_ema = 0.70 * s_sd_ema + 0.30 * s_sd
            memory["s_sd_ema"] = s_sd_ema
            s_sd = s_sd_ema
        else:
            memory["s_sd_ema"] = s_sd
        air_nom_sd = max(air_nom, 0.985) if still_sat else (air_nom if truly_sat else min(air_nom, 0.95))
        air_prev_sd = max(air_prev, 0.990) if still_sat else (air_prev if truly_sat else min(air_prev, 0.95))
        t_sat_min_eff = min(TUNED["temp_sat_min"], temp_plan)
        feed_cmd, temp_cmd = saturation_downshift(
            memory,
            temp_plan,
            feed_plan,
            s_sd,
            v_pos,
            memory["v_ema"],
            v_hi,
            memory["i_ema"],
            i_prev_ma,
            air_nom_sd,
            air_prev_sd,
            q_est,
            mppt_active,
            t_sat_min_eff,
            TUNED["sat_feed_margin"],
        )
        memory["t_cmd_prev"] = temp_cmd
        memory["f_cmd_prev"] = feed_cmd

        # Resistance & air control
        v_w_eff = TUNED["v_weight"] if i_prev_ma >= 0.92 * i_lim_full else 0.0
        score_now = p_now_mw * (max(0.20, v_pos) ** v_w_eff)
        if just_entered_run or "r_ctrl" not in memory:
            r_ctrl = r_plan
            memory["r_peak"] = r_plan
            memory["mppt_dir"] = -1.0 if u > 0.35 else 1.0
            memory["mppt_step_cur"] = TUNED["mppt_step"] * 1.20
            memory["mppt_active"] = False
            memory["ac_push_active"] = False
            memory["ac_push_blocked"] = False
            memory["cliff_mode"] = "locate"
            memory["v_scan_hi"] = v_pos
            memory["next_cliff_q"] = q_est + DQ_CLIFF_RELOC
            memory["score_prev"] = score_now
            memory["was_cathode_limited"] = False
            air_cmd = air_nom
        else:
            r_ctrl = memory["r_ctrl"]
            if not mppt_active:
                if v_pos >= 0.44 or (v_pos >= 0.28 and v_pos <= memory["v_ema"] + 0.012):
                    mppt_active = True
                    memory["mppt_active"] = True
                    memory["r_peak"] = r_ctrl
                    memory["mppt_dir"] = -1.0 if v_pos >= 0.44 else 1.0
                    memory["mppt_step_cur"] = TUNED["mppt_step"] * 1.15
                    memory["cliff_mode"] = "locate" if v_pos >= 0.46 else "recover"
                    memory["v_scan_hi"] = v_pos
                    memory["next_cliff_q"] = q_est + (160.0 if q_est < 1000.0 else DQ_CLIFF_RELOC)
                    memory["score_prev"] = score_now

            ac_push = memory.get("ac_push_active", False)
            just_exited_ac_push = False
            if mppt_active and has_nonconv:
                if not ac_push:
                    if (
                        air_can_push
                        and not memory.get("ac_push_blocked", False)
                        and memory.get("cliff_mode", "locate") != "recover"
                        and (
                            (ac_surplus > thr and ac_surplus_fresh > 0.90 * thr)
                            or ac_surplus_fresh > 1.30 * thr
                        )
                        and v_pos >= max(0.470, v_hi - 0.018)
                    ):
                        ac_push = True
                        memory["ac_push_active"] = True
                        memory["r_peak"] = memory.get("r_peak", r_ctrl)
                else:
                    cliff_hit = (anode_cliff_drop or v_pos < 0.440 or v_pos < v_hi - 0.038)
                    surplus_gone = (ac_surplus < 0.70 * thr or ac_surplus_fresh < 0.55 * thr)
                    if air_cathode_capped or surplus_gone or cliff_hit:
                        ac_push = False
                        just_exited_ac_push = True
                        memory["ac_push_active"] = False
                        if cliff_hit:
                            memory["ac_push_blocked"] = True
                            memory["cod_at_block"] = cod_val if cod_val is not None else cod_ema
                        if air_cathode_capped and not cliff_hit and not surplus_gone:
                            r_ctrl = _clip(r_ctrl, 50.0, 800.0)
                            memory["cliff_mode"] = "locate"
                        else:
                            r_peak = memory.get("r_peak", r_ctrl)
                            r_ctrl = _clip(r_peak, 50.0, 800.0)
                            if cliff_hit or v_pos < 0.46:
                                memory["mppt_dir"] = 1.0
                                memory["cliff_mode"] = "recover" if v_pos < 0.48 else "locate"
                            else:
                                memory["cliff_mode"] = "locate"
                        memory["v_scan_hi"] = max(v_pos, v_hi - 0.008)
                        memory["mppt_step_cur"] = TUNED["mppt_step"]
                        memory["score_prev"] = score_now

            cliff_mode = memory.get("cliff_mode", "locate")
            cathode_limited = (
                (air_prev >= 0.975 or air_nom_base >= 0.975 or still_sat)
                and v_pos >= 0.445
            )
            entered_cathode = cathode_limited and not memory.get("was_cathode_limited", False)
            memory["was_cathode_limited"] = cathode_limited

            # Schedule cathode capacity probe when steady (in hold or cathode-limited)
            may_probe = (
                mppt_active
                and not just_probed_air
                and not ac_push
                and not just_exited_ac_push
                and not cod_jumped
                and not memory.get("pending_cliff_reloc", False)
                and (cliff_mode == "hold" or cathode_limited)
                and temp_cmd >= temp_plan - 0.5
                and v_pos >= v_hi - 0.030
            )
            probe_air = cathode_capacity_probe(
                memory,
                v_pos,
                q_est,
                air_nom=air_nom_base,
                i_est=i_prev_ma,
                i_ema=memory["i_ema"],
                may_probe=may_probe,
            )

            if probe_air is not None:
                # Hold resistance constant during one-step air dip probe
                air_cmd = probe_air
                memory["score_prev"] = score_now
            elif just_probed_air or just_exited_ac_push:
                air_cmd = air_nom
                memory["score_prev"] = score_now
                memory["just_snapped"] = False
            elif ac_push:
                # Harvest feed-surge acetate surplus rapidly down to declared drop and peak power
                r_peak = memory.get("r_peak", r_ctrl)
                r_target = _clip(r_peak * (1.0 - TUNED["ac_r_drop"]), 50.0, 800.0)
                air_cmd = _clip(
                    max(
                        air_nom * 1.15,
                        (TUNED["air_margin"] * max(i_prev_ma, memory["i_ema"]) * 1.12) / i_lim_full,
                    ),
                    0.05,
                    1.0,
                )
                if r_ctrl > r_target * 1.005:
                    step_dn = max(TUNED["mppt_step"] * 2.5, TUNED["ac_r_drop"])
                    r_ctrl = max(r_target, _clip(r_ctrl * (1.0 - step_dn), 50.0, 800.0))
                elif (
                    p_now_mw >= p_prev_mw * 0.995
                    and v_pos >= max(0.470, v_hi - 0.020)
                ):
                    step_surge = min(0.13, max(0.07, TUNED["mppt_step"] * 3.8))
                    r_ctrl = _clip(r_ctrl * (1.0 - step_surge), 50.0, 800.0)
                memory["mppt_dir"] = -1.0
                memory["score_prev"] = score_now
                memory["just_snapped"] = False
            else:
                air_cmd = air_nom
                if mppt_active:
                    deep_anode_crash = (v_pos < v_hi - 0.065 and v_pos < 0.45)

                    if deep_anode_crash or (v_pos < v_hi - 0.045 and v_pos < 0.46 and air_prev >= 0.985):
                        v_target = max(0.48, v_hi - 0.012)
                        scale_up = _clip(v_target / max(0.22, v_pos), 1.06, 1.50)
                        r_ctrl = _clip(r_ctrl * scale_up, 50.0, 800.0)
                        memory["mppt_dir"] = 1.0
                        memory["mppt_step_cur"] = TUNED["mppt_step"]
                        memory["cliff_mode"] = "recover"
                        memory["ac_push_blocked"] = True
                        memory["cod_at_block"] = cod_val if cod_val is not None else cod_ema
                        memory["score_prev"] = score_now
                        memory["just_snapped"] = True
                    elif not cathode_limited:
                        # Anode-limited strategy: locate the mediator cliff by stepping R down
                        # until V drops faster than proportionally, then hold cliff_margin above it.
                        memory["just_snapped"] = False
                        if cliff_mode == "recover":
                            if v_pos < max(0.480, v_hi - 0.020):
                                step_up = max(0.04, TUNED["cliff_margin"])
                                r_ctrl = _clip(r_ctrl * (1.0 + step_up), 50.0, 800.0)
                            else:
                                memory["cliff_mode"] = "locate"
                                memory["v_scan_hi"] = v_pos
                                r_ctrl = _clip(r_ctrl * (1.0 - TUNED["mppt_step"]), 50.0, 800.0)
                        elif cliff_mode == "locate":
                            memory["pending_cliff_reloc"] = False
                            v_scan_hi = max(memory.get("v_scan_hi", v_pos), v_pos)
                            memory["v_scan_hi"] = v_scan_hi
                            frac_r = (r_prev_step - r_prev) / max(5.0, r_prev_step)
                            frac_v = (v_prev_step - v_pos) / max(0.05, v_prev_step)
                            faster_than_prop = (
                                r_dropped
                                and frac_r > 0.005
                                and (v_prev_step - v_pos) > 0.0085
                                and frac_v > 0.75 * frac_r
                            )
                            cum_drop = (v_pos < v_scan_hi - 0.015)
                            abs_drop = (v_pos < 0.458 or v_pos < v_hi - 0.024)
                            if faster_than_prop or cum_drop or abs_drop:
                                r_cliff = r_prev
                                r_hold = _clip(r_cliff * (1.0 + TUNED["cliff_margin"]), 50.0, 800.0)
                                r_ctrl = r_hold
                                memory["r_cliff"] = r_cliff
                                memory["r_hold"] = r_hold
                                memory["r_peak"] = r_hold
                                memory["cliff_mode"] = "hold"
                                memory["v_hold_ref"] = max(v_scan_hi, v_prev_step)
                                memory["next_cliff_q"] = q_est + DQ_CLIFF_RELOC
                            elif r_ctrl <= 51.0:
                                r_hold = _clip(r_prev * (1.0 + 0.5 * TUNED["cliff_margin"]), 50.0, 800.0)
                                r_ctrl = r_hold
                                memory["r_hold"] = r_hold
                                memory["r_peak"] = r_hold
                                memory["cliff_mode"] = "hold"
                                memory["v_hold_ref"] = v_scan_hi
                                memory["next_cliff_q"] = q_est + DQ_CLIFF_RELOC
                            else:
                                r_ctrl = _clip(r_ctrl * (1.0 - TUNED["mppt_step"]), 50.0, 800.0)
                        else:
                            # Hold mode: keep R at declared margin above cliff until periodic
                            # charge interval, lab COD jump, or voltage sag
                            r_hold = memory.get("r_hold", r_ctrl)
                            v_hold_ref = memory.get("v_hold_ref", v_hi)
                            cliff_sag = (v_pos < min(0.475, v_hold_ref - 0.020) or v_pos < v_hi - 0.026)
                            slope_sag = (v_pos < v_hi - 0.016 and memory["v_ema"] < v_hi - 0.015)
                            surge_v_rise = (
                                memory["v_ema"] > v_hold_ref + 0.007
                                and v_pos > v_hold_ref + 0.007
                                and v_pos >= 0.515
                            )
                            if cliff_sag:
                                step_up = max(0.03, TUNED["cliff_margin"])
                                r_ctrl = _clip(r_hold * (1.0 + step_up), 50.0, 800.0)
                                memory["cliff_mode"] = "recover"
                            elif slope_sag:
                                r_hold = _clip(r_hold * (1.0 + 0.5 * TUNED["cliff_margin"]), 50.0, 800.0)
                                r_ctrl = r_hold
                                memory["r_hold"] = r_hold
                                memory["r_peak"] = r_hold
                                memory["next_cliff_q"] = max(memory.get("next_cliff_q", q_est), q_est + 80.0)
                            elif (
                                cod_jumped
                                or memory.get("pending_cliff_reloc", False)
                                or q_est >= memory.get("next_cliff_q", 0.0)
                                or surge_v_rise
                            ):
                                memory["cliff_mode"] = "locate"
                                memory["pending_cliff_reloc"] = False
                                memory["v_scan_hi"] = max(v_pos, v_hi - 0.008)
                                r_ctrl = _clip(r_hold * (1.0 - TUNED["mppt_step"]), 50.0, 800.0)
                            else:
                                r_ctrl = _clip(r_hold, 50.0, 800.0)
                                memory["r_peak"] = r_ctrl
                                if v_pos >= max(0.480, v_hi - 0.012):
                                    memory["v_hold_ref"] = 0.80 * v_hold_ref + 0.20 * v_pos
                        memory["score_prev"] = score_now
                    else:
                        # Cathode-limited MPPT: track cathode-wall power peak via continuous relative score
                        if entered_cathode:
                            memory["mppt_dir"] = -1.0
                            memory["mppt_step_cur"] = TUNED["mppt_step"]
                        mppt_dir = memory.get("mppt_dir", -1.0)
                        step_cur = memory.get("mppt_step_cur", TUNED["mppt_step"])
                        if memory.get("just_snapped", False) and v_pos < v_hi - 0.022:
                            step_rec = TUNED["mppt_step"] * 0.85
                            r_ctrl = _clip(r_ctrl * (1.0 + step_rec), 50.0, 800.0)
                            memory["mppt_dir"] = 1.0
                            memory["mppt_step_cur"] = step_rec
                            memory["score_prev"] = score_now
                        else:
                            memory["just_snapped"] = False
                            r_moved = abs(r_prev - r_prev_step) >= 0.004 * max(5.0, r_prev_step)
                            rel_score = (p_now_mw / max(p_prev_mw, 1e-6)) * (
                                (max(0.20, v_pos) / max(0.20, v_prev_step)) ** v_w_eff
                            )
                            if v_pos < 0.425 and v_pos <= memory["v_ema"] + 0.008:
                                mppt_dir = 1.0
                                step_cur = max(TUNED["mppt_step"] * 2.0, 0.055)
                            elif mppt_dir < 0.0 and (
                                v_pos < v_prev_step - 0.013
                                or (already_cooled and (v_pos < v_hi - 0.020 or memory["v_ema"] < v_hi - 0.020))
                                or i_prev_ma >= 0.990 * i_lim_full
                            ):
                                mppt_dir = 1.0
                                step_cur = max(TUNED["mppt_step"] * 0.70, step_cur * 0.80)
                            elif r_moved and not entered_cathode:
                                if rel_score < 0.997:
                                    mppt_dir = -mppt_dir
                                    step_cur = max(TUNED["mppt_step"] * 0.65, step_cur * 0.72)
                                elif mppt_dir < 0.0 and rel_score >= 1.010 and v_pos >= v_prev_step - 0.006:
                                    step_cur = min(TUNED["mppt_step"] * 1.6, step_cur * 1.15)
                                else:
                                    step_cur = min(TUNED["mppt_step"] * 1.15, step_cur * 1.03)

                            r_ctrl = _clip(r_ctrl * (1.0 + mppt_dir * step_cur), 50.0, 800.0)
                            memory["mppt_dir"] = mppt_dir
                            memory["mppt_step_cur"] = step_cur
                            memory["score_prev"] = score_now
                        if v_pos >= 0.45 and not memory.get("just_snapped", False):
                            r_pk_prev = memory.get("r_peak", r_ctrl)
                            memory["r_peak"] = 0.65 * r_pk_prev + 0.35 * r_ctrl
                        memory["cliff_mode"] = "locate"
                        memory["v_scan_hi"] = v_pos
                        memory["r_hold"] = r_ctrl

        memory["r_ctrl"] = r_ctrl
        r_cmd = r_ctrl

    action = [
        float(_clip(r_cmd, 5.0, 2000.0)),
        float(_clip(feed_cmd, 25.0, 200.0)),
        float(_clip(air_cmd, 0.05, 1.0)),
        float(_clip(temp_cmd, 18.0, 35.0)),
    ]
    return action, SUBGOAL
