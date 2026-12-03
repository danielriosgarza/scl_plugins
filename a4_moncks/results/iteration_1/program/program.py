import math

from initial_carbon_pause import initial_carbon_pause
from ramp_primer_rate import ramp_primer_rate
from safe_sprint_volume import safe_sprint_volume
from yeast_guard_deficit import yeast_guard_deficit

SUBGOAL_NAME = "finish_with_margin"

TUNED = {
    "min_pulse_vol": 0.25,
    "high_rate": 0.197,
    "low_rate": 0.176,
    "rate_switch_vol": 0.41,
    "pause_per_litre": 10.4,
    "init_pause_gain": 4.2,
    "slope_rich": -0.0157,
    "vol_gain": 12.0,
    "yeast_floor": 0.298,
    "guard_gain": 1.14,
}

RANGES = {
    "min_pulse_vol": [0.12, 0.50],
    "high_rate": [0.14, 0.20],
    "low_rate": [0.08, 0.20],
    "rate_switch_vol": [0.20, 0.68],
    "pause_per_litre": [6.5, 17.5],
    "init_pause_gain": [0.0, 8.5],
    "slope_rich": [-0.026, 0.002],
    "vol_gain": [0.0, 50.0],
    "yeast_floor": [0.258, 0.355],
    "guard_gain": [0.0, 2.6],
}


def _clamp(val, lo, hi):
    return lo if val < lo else (hi if val > hi else val)


def _logit_from_share(share):
    s = _clamp(float(share), 0.015, 0.985)
    return math.log(s / (1.0 - s))


def _share_from_logit(z):
    z = _clamp(z, -5.0, 5.0)
    return 1.0 / (1.0 + math.exp(-z))


def _biomass_from_od_share(od600, share):
    s = _clamp(share, 0.015, 0.985)
    denom = (1.0 - s) / 0.33 + s / 0.62
    total = max(float(od600), 0.0) / denom
    return total * (1.0 - s), total * s


def _ols_slope(points):
    n = len(points)
    if n < 2:
        return None
    mt = sum(p[0] for p in points) / n
    my = sum(p[1] for p in points) / n
    num = 0.0
    den = 0.0
    for t, y in points:
        dt = t - mt
        num += dt * (y - my)
        den += dt * dt
    if den < 1e-6:
        return None
    return num / den


def _choose_rate(v_planned, low_rate, high_rate, rate_switch_vol):
    return high_rate if v_planned >= rate_switch_vol else low_rate


def _est_pulse_duration(v_planned, rate, use_ramp):
    if v_planned <= 1e-6:
        return 0.0
    if not use_ramp:
        return v_planned / max(rate, 0.05)
    r0 = min(rate, 0.03)
    r1 = min(rate, 0.06)
    r2 = min(rate, 0.10)
    v_ramp = (r0 + r1 + r2) / 3.0
    if v_planned <= v_ramp:
        return v_planned / max(0.5 * (r0 + r2), 0.03)
    return 1.0 + (v_planned - v_ramp) / max(rate, 0.05)


def act(observation, memory):
    clock = float(observation["clock"])
    feed_left = float(observation["feed_left"])
    feed_pump_obs = float(observation["feed_pump"])
    share_raw = float(observation["yeast_share"])
    share_age = int(observation["share_age"])
    od600 = float(observation["od600"])
    sample_age = int(observation["sample_age"])
    glu = float(observation["glucose_sample"])
    eth = float(observation["ethanol_sample"])

    min_pulse_vol = _clamp(float(TUNED["min_pulse_vol"]), 0.12, 0.55)
    high_rate = _clamp(float(TUNED["high_rate"]), 0.12, 0.20)
    low_rate = _clamp(min(float(TUNED["low_rate"]), high_rate), 0.06, high_rate)
    rate_switch_vol = _clamp(float(TUNED["rate_switch_vol"]), 0.18, 0.72)
    pause_per_litre = _clamp(float(TUNED["pause_per_litre"]), 6.2, 18.0)
    init_pause_gain = max(float(TUNED["init_pause_gain"]), 0.0)
    slope_rich = float(TUNED["slope_rich"])
    slope_poor = slope_rich + 0.0048
    vol_gain = max(float(TUNED["vol_gain"]), 0.0)
    yeast_floor = float(TUNED["yeast_floor"])
    guard_gain = max(float(TUNED["guard_gain"]), 0.0)

    dt_step = 1.0 / 6.0
    nom_pause_base = _clamp(0.595 * pause_per_litre, 4.6, 8.6)

    # Initialize episode state at hour 0
    if not memory:
        s0 = _clamp(share_raw, 0.02, 0.98)
        z0 = _logit_from_share(s0)
        xb0, xy0 = _biomass_from_od_share(od600, s0)
        pause_cap = _clamp(nom_pause_base + 2.0, 4.5, 8.5)
        init_pause = initial_carbon_pause(eth, glu, xy0, xb0, init_pause_gain, pause_cap)

        frac_rich = _clamp((z0 - (-1.2)) / 1.0, 0.0, 1.0)
        target_slope = slope_poor + frac_rich * (slope_rich - slope_poor)

        memory["z_hat"] = z0
        memory["v_hat"] = 0.0
        memory["last_share_clock"] = clock
        memory["z0"] = z0
        memory["target_slope"] = target_slope
        memory["x_tot_est"] = xb0 + xy0
        memory["est_yeast"] = xy0
        memory["est_yeast_slow"] = xy0
        memory["init_pause_end"] = init_pause

        memory["phase"] = "init_pause"
        memory["cycle_start_clock"] = init_pause
        memory["cycle_start_z"] = z0
        memory["had_pulse"] = False
        memory["pulse_vol_remaining"] = 0.0
        memory["pulse_vol_delivered"] = 0.0
        memory["last_pulse_vol"] = 0.45
        memory["pulse_rate_cur"] = high_rate
        memory["pulse_step"] = 0
        memory["pulse_use_ramp"] = True
        memory["p_eff_cur"] = pause_per_litre
        memory["min_pause_cur"] = nom_pause_base
        memory["max_pause_cur"] = nom_pause_base + 0.35
        memory["pause_end_clock"] = init_pause
        memory["cycles_done"] = 0
        memory["slope_ema"] = -0.0115
        memory["last_pulse_end"] = 0.0
        memory["z_hist"] = []
        memory["y_hist"] = []
        memory["k_eff_ema"] = 0.0088
        memory["guard_ema"] = 0.0
    else:
        # Unbiased physics-calibrated log-ratio propagation with linear-share Huber innovation
        if share_age == 0:
            dt_s = max(clock - memory["last_share_clock"], dt_step)
            if feed_pump_obs > 0.01:
                v_phys = -0.37 * feed_pump_obs - 0.006
            else:
                dt_pause = clock - memory["last_pulse_end"]
                eth_rec_h = _clamp(8.2 * memory["last_pulse_vol"], 1.4, 4.6)
                v_phys = 0.028 if (memory["last_pulse_end"] > 0.0 and dt_pause < eth_rec_h) else -0.008
            z_pred = memory["z_hat"] + (v_phys + memory["v_hat"]) * dt_s
            s_pred = _share_from_logit(z_pred)
            rs = _clamp(share_raw - s_pred, -0.028, 0.028)
            ks = 0.09 + 0.04 * _clamp((s_pred - 0.06) / 0.10, 0.0, 1.0)
            s_new = _clamp(s_pred + ks * rs, 0.015, 0.985)
            memory["z_hat"] = _logit_from_share(s_new)
            rz_equiv = rs / max(s_pred * (1.0 - s_pred), 0.05)
            memory["v_hat"] = _clamp(0.96 * memory["v_hat"] + 0.0015 * rz_equiv, -0.020, 0.020)
            memory["last_share_clock"] = clock

        s_hat = _share_from_logit(memory["z_hat"])
        if sample_age == 0:
            xb_s, xy_s = _biomass_from_od_share(od600, s_hat)
            x_tot_meas = xb_s + xy_s
            w_od = 0.55 if clock < 28.0 else (0.30 if clock < 56.0 else 0.20)
            memory["x_tot_est"] = (1.0 - w_od) * memory["x_tot_est"] + w_od * x_tot_meas
        memory["est_yeast"] = s_hat * memory["x_tot_est"]
        if share_age == 0:
            memory["est_yeast_slow"] = 0.76 * memory["est_yeast_slow"] + 0.24 * memory["est_yeast"]

    if feed_left <= 1e-6:
        return ([0.0], SUBGOAL_NAME)

    # Phase 0: initial carbon pause
    if memory["phase"] == "init_pause":
        if clock < memory["init_pause_end"] - 1e-6:
            return ([0.0], SUBGOAL_NAME)
        memory["cycle_start_clock"] = clock
        memory["cycle_start_z"] = memory["z_hat"]
        if clock >= 8.0:
            memory["z_hist"].append((clock, memory["z_hat"]))

        if memory["x_tot_est"] < 2.6:
            v_pulse = max(min_pulse_vol, 0.34)
        elif memory["x_tot_est"] < 3.4:
            v_pulse = max(min_pulse_vol, 0.40)
        else:
            v_pulse = max(min_pulse_vol, 0.46 if memory["z0"] < -0.75 else 0.52)
        v_pulse = min(v_pulse, feed_left)
        rate_cur = _choose_rate(v_pulse, low_rate, high_rate, rate_switch_vol)
        if memory["x_tot_est"] < 2.6:
            rate_cur = min(rate_cur, 0.16)

        memory["pulse_vol_remaining"] = v_pulse
        memory["pulse_vol_delivered"] = 0.0
        memory["pulse_rate_cur"] = rate_cur
        memory["pulse_step"] = 0
        memory["pulse_use_ramp"] = True
        memory["p_eff_cur"] = pause_per_litre
        memory["min_pause_cur"] = nom_pause_base
        memory["max_pause_cur"] = nom_pause_base + 0.35
        memory["had_pulse"] = True
        memory["phase"] = "pulse"

    # Start next cycle when pause completes
    if memory["phase"] == "pause" and clock >= memory["pause_end_clock"] - 1e-6:
        cycle_slope = memory["slope_ema"]
        if memory["had_pulse"]:
            elapsed = max(clock - memory["cycle_start_clock"], 1.0)
            cycle_slope = (memory["z_hat"] - memory["cycle_start_z"]) / elapsed
            memory["cycles_done"] += 1
            if memory["cycles_done"] == 1 and memory["cycle_start_clock"] < 8.0:
                memory["slope_ema"] = 0.50 * memory["slope_ema"] + 0.50 * min(cycle_slope, -0.009)
            elif memory["cycles_done"] <= 2:
                memory["slope_ema"] = 0.45 * memory["slope_ema"] + 0.55 * cycle_slope
            else:
                memory["slope_ema"] = 0.65 * memory["slope_ema"] + 0.35 * cycle_slope

            if clock >= 8.0:
                memory["z_hist"].append((clock, memory["z_hat"]))
            if clock >= 28.0:
                memory["y_hist"].append((clock, math.log(max(memory["est_yeast"], 0.05))))

            # Estimate empirical decay rate k_eff accounting for thin-start E. coli fill-up
            wz = [(t_h, z_h) for (t_h, z_h) in memory["z_hist"] if clock - t_h <= 54.0]
            kz = None
            if len(wz) >= 2 and (wz[-1][0] - wz[0][0]) >= 13.0:
                zs = _ols_slope(wz)
                if zs is not None:
                    xb_est = max(memory["x_tot_est"] - memory["est_yeast"], 0.5)
                    if xb_est >= 3.3:
                        xb_off = _clamp(0.0010 + 0.0028 * max(4.15 - xb_est, 0.0) / 0.85, 0.0010, 0.0038)
                    else:
                        xb_off = _clamp(0.0038 + 0.0062 * (3.3 - xb_est) / 1.5, 0.0038, 0.0102)
                    kz = -zs - xb_off

            wy = [(t_h, lny_h) for (t_h, lny_h) in memory["y_hist"] if clock - t_h <= 54.0]
            ky = None
            if clock >= 64.0 and len(wy) >= 3 and (wy[-1][0] - wy[0][0]) >= 22.0:
                ys = _ols_slope(wy)
                if ys is not None:
                    ky = -ys

            if kz is not None or ky is not None:
                if kz is not None and ky is not None:
                    k_raw = 0.45 * kz + 0.55 * ky
                elif kz is not None:
                    k_raw = kz
                else:
                    k_raw = ky
                if clock < 60.0 and kz is not None and kz > 0.0085:
                    k_raw = max(k_raw, 0.0085)
                if memory["guard_ema"] > 0.18 and clock >= 90.0:
                    k_raw = max(k_raw, 0.0102)
                k_raw = _clamp(k_raw, 0.0048, 0.0172)
                w_k = 0.45 if k_raw > memory["k_eff_ema"] else 0.22
                memory["k_eff_ema"] = (1.0 - w_k) * memory["k_eff_ema"] + w_k * k_raw

            memory["cycle_start_clock"] = clock
            memory["cycle_start_z"] = memory["z_hat"]

        k_eff = _clamp(memory["k_eff_ema"], 0.0048, 0.0172)
        if memory["guard_ema"] > 0.18 and clock >= 90.0:
            k_eff = max(k_eff, 0.0102)
        deficit = yeast_guard_deficit(clock, memory["est_yeast"], k_eff, yeast_floor)

        if clock >= 24.0:
            if deficit > memory["guard_ema"]:
                memory["guard_ema"] = 0.72 * deficit + 0.28 * memory["guard_ema"]
            else:
                memory["guard_ema"] = 0.30 * deficit + 0.70 * memory["guard_ema"]
        g_eff = memory["guard_ema"]

        mid_slope = 0.5 * (slope_poor + slope_rich)
        if clock < 48.0:
            target_slope = memory["target_slope"]
        else:
            w_init = _clamp(1.0 - (clock - 48.0) / 150.0, 0.30, 1.0)
            target_slope = w_init * memory["target_slope"] + (1.0 - w_init) * mid_slope

        ctrl_slope = 0.30 * cycle_slope + 0.70 * memory["slope_ema"]
        slope_err = _clamp(ctrl_slope - target_slope, -0.010, 0.010)

        # Pause per litre: crisp on healthy cultures, stretching under decay/guard stress
        p_eff = pause_per_litre
        min_pause_cur = nom_pause_base if clock < 144.0 else 2.8
        max_pause_cur = nom_pause_base + 0.35 if g_eff < 0.02 else 8.6

        if clock >= 30.0:
            k_stress = _clamp((k_eff - 0.0096) / 0.0038, 0.0, 1.0)
            p_eff = max(p_eff, pause_per_litre * (1.0 + 0.26 * k_stress))
            if k_stress > 0.05:
                max_pause_cur = max(
                    max_pause_cur,
                    nom_pause_base + k_stress * max(8.1 - nom_pause_base, 0.35),
                )
            if clock < 144.0:
                min_pause_cur = max(
                    min_pause_cur,
                    nom_pause_base + k_stress * max(7.9 - nom_pause_base, 0.0),
                )

        vol_scale = 1.0
        if g_eff > 0.015 and clock >= 24.0:
            g_term = _clamp(guard_gain * g_eff, 0.0, 1.0)
            vol_scale = _clamp(1.0 - guard_gain * g_eff, 0.46, 1.0)
            p_eff = max(p_eff, (pause_per_litre / max(vol_scale, 0.55)) * (1.0 + 0.24 * g_term))
            max_pause_cur = 8.6
            if clock < 144.0:
                min_pause_cur = _clamp(max(min_pause_cur, nom_pause_base + 2.4 * g_term), 5.0, 8.6)
                if clock >= 126.0 and feed_left > 1.6 and memory["est_yeast"] > yeast_floor + 0.07:
                    min_pause_cur = min(min_pause_cur, 7.6)

        est_pause_nom = _clamp(p_eff * 0.56, min_pause_cur, max_pause_cur)
        est_cycle_h = est_pause_nom + 1.0 + 0.48 / high_rate
        rem_cycles = max((163.5 - clock) / est_cycle_h, 1.0)

        # Prevent >0.63 L catch-up surges on high-decay cultures while leaving healthy cultures at 0.74 L
        if clock >= 60.0 and (k_eff > 0.0102 or g_eff > 0.05):
            v_nom_cap = _clamp(0.68 - 32.0 * max(k_eff - 0.0100, 0.0), 0.54, 0.68)
        else:
            v_nom_cap = 0.74
        v_nom = min(feed_left / rem_cycles, v_nom_cap)

        if clock < 20.0 and memory["x_tot_est"] < 4.0:
            v_nom = min(v_nom, max(min_pulse_vol, 0.50))
        elif clock < 48.0:
            v_nom = min(v_nom, max(min_pulse_vol, 0.56 if memory["z0"] < -0.75 else 0.62))

        v_pulse = (v_nom + vol_gain * slope_err) * vol_scale

        # Stage 1 (dense_start_48) guarantee: count only cycles whose pulse finishes before 47.6h
        if clock < 47.2:
            feed_used = 9.6 - feed_left
            cycles_to_48 = max(math.floor(max(44.5 - clock, 0.0) / est_cycle_h) + 1, 1)
            min_need = (2.22 - feed_used) / cycles_to_48
            if min_need > 0.0:
                v_pulse = max(v_pulse, min(min_need, 0.65))

        # Merge small mid-week pulses up to min_pulse_vol with scaled p_eff
        if clock < 144.0 and 0.0 < v_pulse < min_pulse_vol and feed_left >= min_pulse_vol:
            p_eff = _clamp(p_eff * (min_pulse_vol / max(v_pulse, 0.15)), p_eff, 22.0)
            v_pulse = min_pulse_vol

        # Endgame & trough-aware pulse merging (keep pulsing until last hours rather than coasting)
        use_ramp = True
        rem_h = max(168.0 - clock, 0.0)
        y_end_est = min(memory["est_yeast"], memory["est_yeast_slow"] + 0.002)
        trough_floor = max(yeast_floor - 0.022, 0.264)
        sprint_floor = max(yeast_floor - 0.030, 0.262)
        stress_frac = _clamp((g_eff - 0.10) / 0.18, 0.0, 1.0)
        late_buf = (
            0.013
            + 0.009 * stress_frac
            + 0.005 * _clamp((clock - 164.8) / 2.0, 0.0, 1.0)
        )
        v_sprint = safe_sprint_volume(y_end_est, feed_left, floor=sprint_floor, err_buf=late_buf)
        max_phys_vol = 0.20 * max(167.85 - clock, 0.0)
        dt_since_pulse = clock - memory["last_pulse_end"]

        if clock >= 144.0:
            y_trough_safe = y_end_est - (0.010 + 0.008 * stress_frac)
            if y_trough_safe > trough_floor + 0.003:
                v_safe_trough = math.log(y_trough_safe / trough_floor) / 0.335
            else:
                v_safe_trough = 0.0
            v_safe_cap = max(v_safe_trough, v_sprint)

            if max_phys_vol < min_pulse_vol:
                # Too close to 168h to deliver a minimum-volume pulse cleanly
                v_pulse = 0.0
            elif (
                rem_h <= est_cycle_h * 1.30
                and g_eff < 0.10
                and v_safe_cap >= feed_left - 0.02
                and feed_left <= min(0.84, max_phys_vol)
            ):
                # Healthy / surplus flush: merge remaining feed into a single clean finish
                v_pulse = feed_left
            elif clock < 162.0:
                # Split moderate-headroom endgame feed into two gentler pulses instead of a trough-crashing surge
                if 150.0 <= clock < 159.5 and feed_left >= 2.0 * min_pulse_vol and y_end_est < 0.385:
                    v_pulse = min(v_pulse, max(min_pulse_vol, min(0.52, 0.55 * feed_left)))
                if y_end_est < trough_floor + 0.14:
                    if v_safe_cap >= min_pulse_vol:
                        v_pulse = min(v_pulse, max(v_safe_cap, min_pulse_vol))
                    elif (
                        dt_since_pulse >= 7.0
                        and y_end_est >= max(trough_floor + 0.002, 0.274)
                        and feed_left >= min_pulse_vol
                    ):
                        # Anti-starvation maintenance pulse after e_b2 has decayed
                        v_pulse = min_pulse_vol
                    elif (
                        clock < 160.5
                        and dt_since_pulse >= 5.5
                        and y_end_est >= trough_floor * math.exp(0.32 * min_pulse_vol)
                        and feed_left >= min_pulse_vol
                    ):
                        v_pulse = min_pulse_vol
                    else:
                        v_pulse = 0.0
            else:
                # Final 6.0 hours: flush safe surplus via safe_sprint_volume (with ramp primer when time allows),
                # and only fall back to min_pulse_vol starvation rescue when v_sprint < min_pulse_vol
                if v_sprint >= min_pulse_vol:
                    v_pulse = min(v_sprint, feed_left, 0.78, max_phys_vol)
                elif (
                    clock <= 164.0
                    and dt_since_pulse >= 8.0
                    and y_end_est >= max(sprint_floor + late_buf + 0.008, 0.285)
                    and feed_left >= min_pulse_vol
                ):
                    v_pulse = min_pulse_vol
                else:
                    v_pulse = 0.0

        # Reservoir tail merging across the whole episode: never plan < min_pulse_vol or leave < min_pulse_vol scraps
        if v_pulse > 1e-4:
            cap_v = min(0.82, feed_left, max_phys_vol if clock >= 158.0 else 0.82)
            v_pulse = _clamp(v_pulse, 0.0, cap_v)
            if feed_left < min_pulse_vol or cap_v < min_pulse_vol:
                v_pulse = 0.0
            elif feed_left < 2.0 * min_pulse_vol:
                can_merge_all = (
                    clock < 144.0
                    or v_sprint >= feed_left - 0.02
                    or (clock < 162.0 and y_trough_safe >= trough_floor * math.exp(0.33 * feed_left) - 0.003)
                )
                if can_merge_all and feed_left <= cap_v + 1e-6:
                    v_pulse = feed_left
                else:
                    v_pulse = min_pulse_vol
            elif feed_left - v_pulse < min_pulse_vol:
                can_merge_all = (
                    clock >= 148.0
                    and feed_left <= min(0.84, max_phys_vol)
                    and (
                        v_sprint >= feed_left - 0.02
                        or (clock < 162.0 and y_trough_safe >= trough_floor * math.exp(0.33 * feed_left))
                    )
                )
                if can_merge_all:
                    v_pulse = feed_left
                else:
                    v_pulse = max(min_pulse_vol, min(0.5 * feed_left, feed_left - min_pulse_vol))

            if 0.0 < v_pulse < min_pulse_vol:
                v_pulse = min_pulse_vol if cap_v >= min_pulse_vol else 0.0

        # Choose pump rate from planned volume: large pulses at high_rate, small ones at low_rate
        rate_cur = _choose_rate(v_pulse, low_rate, high_rate, rate_switch_vol)
        if clock < 20.0 and memory["x_tot_est"] < 3.4:
            rate_cur = min(rate_cur, _clamp(0.13 + 0.02 * memory["x_tot_est"], low_rate, high_rate))
        if clock >= 41.5 and clock < 47.6 and v_pulse > 1e-4:
            feed_used = 9.6 - feed_left
            if feed_used < 2.18:
                avail_48 = max(47.75 - clock, 0.5)
                if _est_pulse_duration(v_pulse, rate_cur, use_ramp) > avail_48:
                    need_rate = (2.18 - feed_used) / avail_48
                    if need_rate > 0.14:
                        use_ramp = False
                    rate_cur = _clamp(max(rate_cur, need_rate), rate_cur, 0.20)
        if clock >= 161.0 and v_pulse > 1e-4:
            avail_end = max(167.80 - clock, 0.4)
            est_dur_chk = _est_pulse_duration(v_pulse, rate_cur, use_ramp)
            if est_dur_chk > avail_end:
                use_ramp = False
                if v_pulse / rate_cur > avail_end:
                    rate_cur = _clamp(v_pulse / avail_end, rate_cur, 0.20)

        # Endgame pause scaling & slot compression so safe feed finishes cleanly before 168h
        if clock >= 144.0 and v_pulse > 1e-4:
            est_p_dur = _est_pulse_duration(v_pulse, rate_cur, use_ramp)
            rem_after = max(168.0 - (clock + est_p_dur), 0.0)
            rem_feed_after = max(feed_left - v_pulse, 0.0)
            if v_pulse < 0.44 and g_eff < 0.25:
                max_pause_cur = min(max_pause_cur, 3.4 + 7.4 * v_pulse)
            elif v_pulse < 0.36:
                max_pause_cur = min(max_pause_cur, 4.4 + 7.2 * v_pulse)
            if rem_feed_after >= min_pulse_vol - 1e-4 and y_end_est >= sprint_floor + 0.010:
                if rem_feed_after >= 1.8 * min_pulse_vol and rem_after >= 8.6:
                    v_each = min(0.5 * rem_feed_after, 0.65)
                    r_each = _choose_rate(v_each, low_rate, high_rate, rate_switch_vol)
                    p_two = _est_pulse_duration(v_each, r_each, True) + (v_each / r_each)
                    max_pause_cur = min(max_pause_cur, max(3.2, 0.50 * max(rem_after - p_two - 0.3, 6.4)))
                else:
                    v_last = min(rem_feed_after, 0.78)
                    r_last = _choose_rate(v_last, low_rate, high_rate, rate_switch_vol)
                    flush_slot = _clamp(_est_pulse_duration(v_last, r_last, v_last <= 0.45) + 0.35, 1.6, 4.4)
                    if rem_after >= flush_slot + 2.1:
                        max_pause_cur = min(max_pause_cur, max(2.6, rem_after - flush_slot))

        min_pause_cur = min(min_pause_cur, max_pause_cur)

        memory["pulse_vol_remaining"] = v_pulse
        memory["pulse_vol_delivered"] = 0.0
        memory["pulse_rate_cur"] = rate_cur
        memory["pulse_step"] = 0
        memory["pulse_use_ramp"] = use_ramp
        memory["p_eff_cur"] = p_eff
        memory["min_pause_cur"] = min_pause_cur
        memory["max_pause_cur"] = max_pause_cur
        if v_pulse > 1e-4:
            memory["had_pulse"] = True
            memory["phase"] = "pulse"
        else:
            memory["had_pulse"] = False
            memory["phase"] = "pause"
            wait_h = 0.334 if clock >= 158.0 else (1.0 if clock >= 148.0 else nom_pause_base)
            memory["pause_end_clock"] = clock + wait_h

    # Execute current pulse
    if memory["phase"] == "pulse":
        trough_cut = max(yeast_floor - 0.026, 0.264)
        y_cut_est = min(memory["est_yeast"], memory["est_yeast_slow"] + 0.004)
        if (
            clock >= 120.0
            and memory["pulse_vol_delivered"] >= min_pulse_vol
            and y_cut_est < trough_cut
        ):
            deliv = memory["pulse_vol_delivered"]
            if clock < 151.5:
                lo_p = max(memory["min_pause_cur"], 4.8 + 7.0 * deliv)
                hi_p = max(memory["max_pause_cur"], 5.8 + 7.5 * deliv)
            elif clock < 160.0:
                rem_to_sprint = max(163.2 - clock, 3.8)
                lo_p = min(max(memory["min_pause_cur"], 4.2 + 6.0 * deliv), rem_to_sprint)
                hi_p = max(lo_p, min(max(memory["max_pause_cur"], 5.2 + 6.5 * deliv), rem_to_sprint + 0.8))
            else:
                lo_p = min(memory["min_pause_cur"], 3.2 + 6.5 * deliv)
                hi_p = max(lo_p, min(memory["max_pause_cur"], 4.2 + 7.0 * deliv))
            pause_after = _clamp(memory["p_eff_cur"] * deliv, lo_p, hi_p)
            memory["last_pulse_vol"] = deliv
            memory["pulse_vol_remaining"] = 0.0
            memory["last_pulse_end"] = clock
            memory["phase"] = "pause"
            memory["pause_end_clock"] = clock + pause_after
            return ([0.0], SUBGOAL_NAME)

        rem_v = memory["pulse_vol_remaining"]
        if rem_v <= 1e-6:
            deliv = memory["pulse_vol_delivered"]
            pause_after = _clamp(
                memory["p_eff_cur"] * deliv,
                memory["min_pause_cur"],
                memory["max_pause_cur"],
            )
            if 34.0 <= clock < 44.8 and (9.6 - feed_left) < 2.08:
                pause_after = min(pause_after, max(3.6, 44.8 - clock))
            memory["last_pulse_vol"] = deliv
            memory["last_pulse_end"] = clock
            memory["phase"] = "pause"
            memory["pause_end_clock"] = clock + pause_after
            return ([0.0], SUBGOAL_NAME)

        rate_des = memory["pulse_rate_cur"]
        if memory["pulse_use_ramp"]:
            rate_des = ramp_primer_rate(memory["pulse_step"], rate_des)

        rate = min(rate_des, rem_v / dt_step, feed_left / dt_step)
        rate = _clamp(rate, 0.0, 0.20)
        delivered = rate * dt_step
        memory["pulse_vol_remaining"] = max(rem_v - delivered, 0.0)
        memory["pulse_vol_delivered"] += delivered
        memory["pulse_step"] += 1
        if memory["pulse_vol_remaining"] <= 1e-6:
            deliv = memory["pulse_vol_delivered"]
            t_end = clock + dt_step
            pause_after = _clamp(
                memory["p_eff_cur"] * deliv,
                memory["min_pause_cur"],
                memory["max_pause_cur"],
            )
            if 34.0 <= t_end < 44.8 and (9.6 - (feed_left - delivered)) < 2.08:
                pause_after = min(pause_after, max(3.6, 44.8 - t_end))
            memory["last_pulse_vol"] = deliv
            memory["last_pulse_end"] = t_end
            memory["phase"] = "pause"
            memory["pause_end_clock"] = t_end + pause_after
        return ([rate], SUBGOAL_NAME)

    return ([0.0], SUBGOAL_NAME)
