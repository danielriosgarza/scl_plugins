"""Proportional acid-forecast guard and carbonate-fused pH/washout-regulated high-load digester controller."""

import math

TUNED = {
    "vfa_limit": 2.15,
    "vfa_limit_ss": 0.80,
    "cut_gain": 115.0,
    "vfa_lookahead": 0.28,
    "ph_target": 6.66,
    "ph_gain": 30.0,
    "high_ph_vfa_bonus": 0.36,
    "sludge_max": 450.0,
    "sludge_per_carb": 2.12,
    "max_q_tot": 700.0,
}

RANGES = {
    "vfa_limit": [0.9, 3.3],
    "vfa_limit_ss": [0.50, 1.02],
    "cut_gain": [35.0, 240.0],
    "vfa_lookahead": [0.0, 0.8],
    "ph_target": [6.58, 6.82],
    "ph_gain": [10.0, 100.0],
    "high_ph_vfa_bonus": [0.05, 0.70],
    "sludge_max": [300.0, 490.0],
    "sludge_per_carb": [1.4, 3.4],
    "max_q_tot": [560.0, 820.0],
}

SUBGOAL_NAME = "margin_at_high_load"

# Physical constants of the digester (ADM1 / BSM2)
V_LIQ = 3400.0         # liquid volume, m3
DT = 0.25              # 6-hour decision interval, days
S_IN_MEAN = 84.0       # mean unobserved incoming sludge, m3/d
P_H2O_35C = 0.0557     # water vapor pressure at 35 C, bar
P_ATM = 1.01325        # atmospheric pressure, bar
PKA1_EFF = 6.280       # effective carbonate pKa1 at 35 C
KH_CO2 = 27.1          # Henry's constant for CO2 at 35 C, mM/bar
VFA_MM_PER_COD = 15.6  # approx mM H+ per kgCOD/m3 organic acid

# Stoichiometric acid mass-balance coefficients (kgCOD_acid per m3)
A_CARB = 143.5         # organic acid COD produced per m3 concentrate
A_SLUDGE_NOM = 23.6    # nominal organic acid COD produced per m3 sludge
K_CH4 = 2.238          # organic acid COD consumed per m3 atmospheric CH4

CARB_RAMP_MAX = 9.0    # fast startup / recovery step limit (m3/d per decision)
CARB_MAX = 300.0       # physical concentrate pump maximum (m3/d)


def _clamp(value, low, high):
    if value < low:
        return low
    if value > high:
        return high
    return value


def act(observation, memory):
    curr_sludge = observation.get("sludge_rate")
    if curr_sludge is None:
        curr_sludge = 85.0
    curr_carb = observation.get("carbohydrate_rate")
    if curr_carb is None:
        curr_carb = 0.0

    ph_raw = observation.get("ph")
    ch4_flow = observation.get("ch4_flow")
    co2_flow = observation.get("co2_flow")
    ch4_pressure = observation.get("ch4_pressure")
    vfa_va = observation.get("vfa_s_va")
    vfa_bu = observation.get("vfa_s_bu")
    vfa_pro = observation.get("vfa_s_pro")
    vfa_ac = observation.get("vfa_s_ac")
    ic_raw = observation.get("inorganic_carbon")
    lab_age = observation.get("lab_age")

    # 1. Median-of-3 + EMA filter on probe pH
    if ph_raw is not None:
        ph_win = memory.get("ph_win", [])
        ph_win.append(ph_raw)
        if len(ph_win) > 3:
            ph_win = ph_win[-3:]
        memory["ph_win"] = ph_win
        ph_med = sorted(ph_win)[len(ph_win) // 2]
        if "ema_ph" not in memory:
            memory["ema_ph"] = ph_med
        else:
            memory["ema_ph"] = 0.24 * ph_med + 0.76 * memory["ema_ph"]
    ema_ph = memory.get("ema_ph", 7.35)

    # 2. Pressure-corrected atmospheric methane flow, CO2 partial pressure, and gas share
    if ch4_flow is not None and co2_flow is not None and ch4_pressure is not None:
        total_gas = max(ch4_flow + co2_flow, 1.0)
        co2_share = co2_flow / total_gas
        p_co2 = ch4_pressure * (co2_flow / max(ch4_flow, 1.0))
        p_gas = ch4_pressure * (total_gas / max(ch4_flow, 1.0)) + P_H2O_35C
        ch4_atm = ch4_flow * (p_gas / P_ATM)
        if "ema_ch4_atm" not in memory:
            memory["ema_ch4_atm"] = ch4_atm
            memory["ema_co2_share"] = co2_share
            memory["ema_pco2"] = p_co2
        else:
            memory["ema_ch4_atm"] = 0.60 * ch4_atm + 0.40 * memory["ema_ch4_atm"]
            memory["ema_co2_share"] = 0.50 * co2_share + 0.50 * memory["ema_co2_share"]
            memory["ema_pco2"] = 0.55 * p_co2 + 0.45 * memory["ema_pco2"]
    else:
        ch4_atm = memory.get("ema_ch4_atm", 1800.0)
    ema_ch4_atm = memory.get("ema_ch4_atm", ch4_atm)
    ema_co2_share = memory.get("ema_co2_share", 0.38)
    ema_pco2 = memory.get("ema_pco2")

    # Fixed-length ring buffer (max 8 entries) of recent feeds and pressure-corrected CH4
    hist = memory.get("hist", [])
    hist.append((curr_carb, curr_sludge, ch4_atm))
    if len(hist) > 8:
        hist = hist[-8:]
    memory["hist"] = hist

    # 3. Laboratory inorganic carbon fast EMA & daily trend
    ic_rate = memory.get("ic_rate", 0.0)
    if ic_raw is not None:
        if "ema_ic" not in memory:
            memory["ema_ic"] = ic_raw
            memory["ic_prev"] = ic_raw
        elif lab_age == 4:
            memory["ema_ic"] = 0.60 * ic_raw + 0.40 * memory["ema_ic"]
            ic_prev = memory.get("ic_prev", ic_raw)
            ic_rate = 0.40 * (ic_raw - ic_prev) + 0.60 * ic_rate
            memory["ic_rate"] = ic_rate
            memory["ic_prev"] = ic_raw
    ema_ic = memory.get("ema_ic", 145.0)

    # 4. Present-time acid forecast via mass balance from last lab sample
    a_sludge = memory.get("a_sludge", A_SLUDGE_NOM)
    last_pro = memory.get("last_pro", 0.02)
    lab_vfa = None

    if (
        vfa_va is not None
        and vfa_bu is not None
        and vfa_pro is not None
        and vfa_ac is not None
        and lab_age is not None
    ):
        lab_vfa = 1000.0 * (vfa_va + vfa_bu + vfa_pro + vfa_ac)
        last_pro = 1000.0 * vfa_pro
        memory["last_pro"] = last_pro

        # Adapt episode-specific sludge acid yield when a new lab sample arrives (lab_age == 4)
        if lab_age == 4:
            prev_lab_vfa = memory.get("prev_lab_vfa")
            if prev_lab_vfa is not None and len(hist) == 8:
                pred_lab = prev_lab_vfa
                sum_s = 0.0
                for ck, sk, ch4k in hist[0:4]:
                    q_s = sk + S_IN_MEAN
                    rate = (
                        A_CARB * ck
                        + a_sludge * q_s
                        - K_CH4 * ch4k
                        - (q_s + ck) * pred_lab
                    )
                    pred_lab = max(0.0, pred_lab + rate * DT / V_LIQ)
                    sum_s += q_s * DT / V_LIQ
                da = (lab_vfa - pred_lab) / max(sum_s, 0.02)
                a_sludge = _clamp(a_sludge + 0.35 * da, 14.0, 36.0)
                memory["a_sludge"] = a_sludge
            memory["prev_lab_vfa"] = lab_vfa

        # Integrate forward over the last lab_age steps from the lab sample to present time
        age = int(lab_age)
        vfa_est = lab_vfa
        for ck, sk, ch4k in hist[-age:]:
            q_s = sk + S_IN_MEAN
            rate = (
                A_CARB * ck
                + a_sludge * q_s
                - K_CH4 * ch4k
                - (q_s + ck) * vfa_est
            )
            vfa_est = max(0.0, vfa_est + rate * DT / V_LIQ)
    else:
        # Before first lab arrives: integrate from initial steady-state acids (0.24 kgCOD/m3)
        vfa_est = 0.24
        for ck, sk, ch4k in hist[1:]:
            q_s = sk + S_IN_MEAN
            rate = (
                A_CARB * ck
                + a_sludge * q_s
                - K_CH4 * ch4k
                - (q_s + ck) * vfa_est
            )
            vfa_est = max(0.0, vfa_est + rate * DT / V_LIQ)

    # 4b. Carbonate-equilibrium chemical pH estimate fused with probe pH
    #     (low noise, immune to multi-step probe bias, tracks VFA proton shifts)
    if (
        ic_raw is not None
        and lab_age is not None
        and lab_vfa is not None
        and ema_pco2 is not None
        and ema_pco2 > 0.02
    ):
        co2_aq = KH_CO2 * ema_pco2
        # Only project downward IC washout trend when not in a transient startup VFA peak
        ic_drop = 0.0
        if lab_vfa < 1.35:
            ic_drop = min(0.0, max(-14.0, ic_rate + 2.5)) * (int(lab_age) * DT) * 0.50
        dvfa_mM = VFA_MM_PER_COD * _clamp(vfa_est - lab_vfa, -2.5, 5.0)
        hco3_est = max(1.0, ic_raw + ic_drop - co2_aq - dvfa_mM)
        ph_chem = PKA1_EFF + math.log10(hco3_est / max(co2_aq, 0.1))
        ph_fused = 0.50 * ema_ph + 0.50 * ph_chem
        ph_safety = min(ema_ph, ph_chem)
    else:
        ph_fused = ema_ph
        ph_safety = ema_ph

    if "ema_ph_slow" not in memory:
        memory["ema_ph_slow"] = ph_fused
    else:
        memory["ema_ph_slow"] = 0.14 * ph_fused + 0.86 * memory["ema_ph_slow"]
    ema_ph_slow = memory["ema_ph_slow"]

    # Current instantaneous net acid accumulation rate (kgCOD/m3 per day)
    q_s_now = curr_sludge + S_IN_MEAN
    d_est = (q_s_now + curr_carb) / V_LIQ
    vfa_rate = (
        A_CARB * curr_carb
        + a_sludge * q_s_now
        - K_CH4 * ema_ch4_atm
        - (q_s_now + curr_carb) * vfa_est
    ) / V_LIQ

    # Forecasted acid level with positive-slope lookahead + propionate sensitivity
    vfa_forecast = (
        vfa_est
        + TUNED["vfa_lookahead"] * max(0.0, vfa_rate)
        + 0.35 * max(0.0, last_pro - 0.25)
    )

    # 5. Effective acid limit: startup allowance when dilution is low & pH high;
    #    relative pH safety thresholds anchored to ph_target with hard safety floors;
    #    at high load, block relaxation whenever pH or alkalinity is actively falling
    ph_target = TUNED["ph_target"]
    ph_tight = max(6.58, ph_target - 0.04)
    ph_cut = max(6.56, ph_target - 0.07)
    ph_clamp = max(6.55, ph_target - 0.08)
    ph_acute = max(6.54, ph_target - 0.12)
    ph_co2_ceil = max(6.72, ph_target + 0.06)

    ic_falling = _clamp((-ic_rate - 4.0) / 8.0, 0.0, 1.0) if (lab_vfa is None or lab_vfa < 1.35) else 0.0
    ph_falling = _clamp((ema_ph_slow - ph_fused - 0.032) / 0.055, 0.0, 1.0)
    drop_risk = max(ic_falling, ph_falling)

    startup_frac = (
        _clamp((0.175 - d_est) / 0.050, 0.0, 1.0)
        * _clamp((ph_fused - 6.89) / 0.15, 0.0, 1.0)
    )
    high_ph_margin = max(
        0.0,
        min(ph_fused, ema_ph_slow, ph_safety + 0.03) - max(ph_target + 0.07, 6.74),
    )
    vfa_ss_eff = TUNED["vfa_limit_ss"] + _clamp(
        2.4 * high_ph_margin, 0.0, TUNED["high_ph_vfa_bonus"]
    ) * (1.0 - 0.85 * drop_risk)
    if ph_safety < ph_tight:
        vfa_ss_eff = max(0.40, vfa_ss_eff - _clamp(1.5 * (ph_tight - ph_safety), 0.0, 0.16))
    vfa_eff_limit = vfa_ss_eff + startup_frac * max(0.0, TUNED["vfa_limit"] - vfa_ss_eff)
    vfa_excess = max(0.0, vfa_forecast - vfa_eff_limit)

    # 6. Closed-loop pH regulation for underlying concentrate demand (zero downward lag)
    carb_base_cmd = memory.get("carb_base_cmd", curr_carb)
    if ph_fused < ema_ph_slow - 0.015:
        ph_ctrl = ph_fused
    elif startup_frac > 0.25:
        ph_ctrl = 0.75 * ph_fused + 0.25 * ema_ph_slow
    else:
        ph_ctrl = 0.45 * ph_fused + 0.55 * ema_ph_slow
    ph_err = ph_ctrl - ph_target

    # Fast upward pacing during startup or high-pH headroom; brake ramp while pH/IC is falling
    if startup_frac > 0.25 or curr_carb < 110.0:
        max_up_cmd = CARB_RAMP_MAX
    else:
        safe_headroom = max(0.0, ph_safety - (ph_target + 0.03))
        max_up_cmd = _clamp(1.6 + 26.0 * safe_headroom, 1.6, 6.5)
        if ph_safety < 6.88:
            max_up_cmd *= 1.0 - 0.55 * drop_risk

    if vfa_excess <= 0.0:
        if ph_err >= 0.0:
            headroom_gate = _clamp((vfa_eff_limit - vfa_forecast) / 0.16, 0.0, 1.0)
            if startup_frac > 0.25 or (min(ph_fused, ema_ph_slow) - ph_target) > 0.10:
                headroom_gate = max(headroom_gate, 0.55)
            step_up = min(max_up_cmd, TUNED["ph_gain"] * ph_err) * headroom_gate
            carb_base_cmd = min(carb_base_cmd + step_up, curr_carb + CARB_RAMP_MAX)
        else:
            step_dn = min(10.0, 1.60 * TUNED["ph_gain"] * (-ph_err))
            carb_base_cmd = max(0.0, carb_base_cmd - step_dn)
    else:
        # Freeze upward demand while cutting; back off base gently on low pH or large excess
        if ph_err < 0.0:
            step_dn = min(10.0, 2.2 * TUNED["ph_gain"] * (-ph_err))
            carb_base_cmd = max(0.0, carb_base_cmd - step_dn)
        if startup_frac < 0.25:
            if ph_safety < ph_tight or drop_risk > 0.45:
                if vfa_excess > 0.18:
                    carb_base_cmd = max(0.0, carb_base_cmd - 5.0 * (vfa_excess - 0.18))
            elif vfa_excess > 0.30:
                carb_base_cmd = max(0.0, carb_base_cmd - 3.5 * (vfa_excess - 0.30))
        if ph_safety < ph_clamp:
            carb_base_cmd = min(carb_base_cmd, curr_carb)

    carb_base_cmd = _clamp(carb_base_cmd, 0.0, CARB_MAX)
    memory["carb_base_cmd"] = carb_base_cmd

    # 7. Proportional acid-forecast cut (never release upward while acids are above limit and rising)
    cut = TUNED["cut_gain"] * vfa_excess
    if ph_safety < ph_cut:
        cut += 550.0 * (ph_cut - ph_safety)
    if ema_co2_share > 0.504 and ph_safety < ph_co2_ceil and startup_frac < 0.25:
        cut += 800.0 * (ema_co2_share - 0.504)

    carb_target = _clamp(carb_base_cmd - cut, 0.0, CARB_MAX)
    if vfa_excess > 0.05 and vfa_rate > 0.05 and (startup_frac <= 0.25 or ph_safety < 6.95):
        max_release_up = 0.0
    elif startup_frac > 0.25 or (curr_carb < 110.0 and vfa_excess <= 0.05):
        max_release_up = CARB_RAMP_MAX
    elif ph_safety > 6.86 and vfa_excess <= 0.0 and vfa_rate <= 0.65:
        max_release_up = 6.5
    elif ph_fused > 6.90 and vfa_excess <= 0.0 and vfa_rate <= 0.15:
        max_release_up = 6.5
    else:
        max_release_up = 3.5 if vfa_rate <= 0.10 else 1.2

    # During high-pH startup recovery, avoid slamming carb further down once acids are draining fast
    min_d_carb = -10.0
    if startup_frac > 0.25 and ph_safety > 6.95 and vfa_rate < -0.25 and vfa_est < 3.30:
        min_d_carb = 0.0

    d_carb = _clamp(carb_target - curr_carb, min_d_carb, max_release_up)
    next_carb = _clamp(curr_carb + d_carb, 0.0, CARB_MAX)

    # 8. Sludge rate control: fast buffering response, hydraulic priority on rich seeds,
    #    and adaptive washout relief during acid surges
    sludge_high = TUNED["sludge_max"]
    ic_buf = min(ic_raw, ema_ic) if ic_raw is not None else ema_ic
    need_ph_buf = _clamp((ph_target + 0.22 - ph_safety) / 0.20, 0.0, 1.0)
    need_ic_buf = _clamp((108.0 - ic_buf) / 38.0, 0.0, 1.0) * _clamp(
        (7.04 - ph_fused) / 0.10, 0.0, 1.0
    )
    buf_need = max(need_ph_buf, need_ic_buf)

    if buf_need < 0.15 and curr_carb < 95.0:
        desired_sludge = 90.0 + 1.15 * curr_carb
    else:
        sludge_from_carb = TUNED["sludge_per_carb"] * max(curr_carb, carb_base_cmd * 0.90)
        sludge_from_buf = 180.0 + buf_need * (sludge_high - 180.0)
        desired_sludge = max(sludge_from_carb, sludge_from_buf)

    # Hydraulic washout guard: concentrate gets priority inside max_q_tot when pH is healthy
    max_q_tot = TUNED["max_q_tot"] + 40.0 * _clamp((ema_ph_slow - ph_target) / 0.14, 0.0, 1.0)
    hyd_sludge_cap = max(220.0, max_q_tot - S_IN_MEAN - next_carb)
    desired_sludge = _clamp(desired_sludge, 85.0, min(sludge_high, hyd_sludge_cap))

    # Proportional washout relief: gentle above 380 for mild surges, deeper cut during acute overload
    if (vfa_excess > 0.12 or ph_safety < ph_acute) and startup_frac < 0.25:
        acute = max(
            _clamp((vfa_excess - 0.50) / 0.80, 0.0, 1.0),
            _clamp((ph_acute - ph_safety) / 0.12, 0.0, 1.0),
        )
        relief_floor = 380.0 - 120.0 * acute
        if curr_sludge > relief_floor:
            sludge_cut = (
                1.4 * TUNED["cut_gain"] * max(0.0, vfa_excess - 0.12)
                + 120.0 * acute
            )
            desired_sludge = max(relief_floor, desired_sludge - sludge_cut)
            max_dn_s = -34.0 if acute > 0.25 else -28.0
            d_sludge = _clamp(desired_sludge - curr_sludge, max_dn_s, 6.0)
        else:
            d_sludge = _clamp(desired_sludge - curr_sludge, -20.0, 28.0)
    elif vfa_excess > 0.40 and ph_safety > ph_target + 0.12:
        d_sludge = _clamp(desired_sludge - curr_sludge, -12.0, 4.0)
    else:
        d_sludge = _clamp(desired_sludge - curr_sludge, -20.0, 28.0)
    next_sludge = _clamp(curr_sludge + _clamp(d_sludge, -34.0, 34.0), 0.0, 1000.0)

    return ([float(next_sludge), float(next_carb)], SUBGOAL_NAME)
