"""Proportional acid-forecast guard and pH/washout-regulated high-load digester controller."""

TUNED = {
    "vfa_limit": 2.15,
    "vfa_limit_ss": 0.80,
    "cut_gain": 115.0,
    "vfa_lookahead": 0.28,
    "ph_target": 6.70,
    "ph_gain": 30.0,
    "carb_max": 280.0,
    "sludge_max": 450.0,
    "sludge_per_carb": 2.12,
    "max_q_tot": 700.0,
}

RANGES = {
    "vfa_limit": [0.9, 3.3],
    "vfa_limit_ss": [0.45, 1.40],
    "cut_gain": [35.0, 240.0],
    "vfa_lookahead": [0.0, 0.8],
    "ph_target": [6.58, 6.86],
    "ph_gain": [10.0, 100.0],
    "carb_max": [150.0, 300.0],
    "sludge_max": [280.0, 540.0],
    "sludge_per_carb": [1.4, 3.4],
    "max_q_tot": [560.0, 790.0],
}

SUBGOAL_NAME = "margin_at_high_load"

# Physical constants of the digester (ADM1 / BSM2)
V_LIQ = 3400.0       # liquid volume, m3
DT = 0.25            # 6-hour decision interval, days
S_IN_MEAN = 84.0     # mean unobserved incoming sludge, m3/d
P_H2O_35C = 0.0557   # water vapor pressure at 35 C, bar
P_ATM = 1.01325      # atmospheric pressure, bar

# Stoichiometric acid mass-balance coefficients (kgCOD_acid per m3)
A_CARB = 143.5       # organic acid COD produced per m3 concentrate
A_SLUDGE_NOM = 23.6  # nominal organic acid COD produced per m3 sludge
K_CH4 = 2.238        # organic acid COD consumed per m3 atmospheric CH4

CARB_RAMP_MAX = 9.0  # fast startup / recovery step limit (m3/d per decision)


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

    # 1. Median-of-3 + dual EMA filter on probe pH
    if ph_raw is not None:
        ph_win = memory.get("ph_win", [])
        ph_win.append(ph_raw)
        if len(ph_win) > 3:
            ph_win = ph_win[-3:]
        memory["ph_win"] = ph_win
        ph_med = sorted(ph_win)[len(ph_win) // 2]
        if "ema_ph" not in memory:
            memory["ema_ph"] = ph_med
            memory["ema_ph_slow"] = ph_med
        else:
            memory["ema_ph"] = 0.24 * ph_med + 0.76 * memory["ema_ph"]
            memory["ema_ph_slow"] = 0.06 * ph_med + 0.94 * memory["ema_ph_slow"]
    ema_ph = memory.get("ema_ph", 7.35)
    ema_ph_slow = memory.get("ema_ph_slow", ema_ph)

    # 2. Pressure-corrected atmospheric methane flow and gas composition
    if ch4_flow is not None and co2_flow is not None and ch4_pressure is not None:
        total_gas = max(ch4_flow + co2_flow, 1.0)
        co2_share = co2_flow / total_gas
        p_gas = ch4_pressure * (total_gas / max(ch4_flow, 1.0)) + P_H2O_35C
        ch4_atm = ch4_flow * (p_gas / P_ATM)
        if "ema_ch4_atm" not in memory:
            memory["ema_ch4_atm"] = ch4_atm
            memory["ema_co2_share"] = co2_share
        else:
            memory["ema_ch4_atm"] = 0.60 * ch4_atm + 0.40 * memory["ema_ch4_atm"]
            memory["ema_co2_share"] = 0.40 * co2_share + 0.60 * memory["ema_co2_share"]
    else:
        ch4_atm = memory.get("ema_ch4_atm", 1800.0)
    ema_ch4_atm = memory.get("ema_ch4_atm", ch4_atm)
    ema_co2_share = memory.get("ema_co2_share", 0.38)

    # Fixed-length ring buffer (max 8 entries) of recent feeds and pressure-corrected CH4
    hist = memory.get("hist", [])
    hist.append((curr_carb, curr_sludge, ch4_atm))
    if len(hist) > 8:
        hist = hist[-8:]
    memory["hist"] = hist

    # 3. Laboratory inorganic carbon EMA
    if ic_raw is not None:
        if "ema_ic" not in memory:
            memory["ema_ic"] = ic_raw
        elif lab_age == 4:
            memory["ema_ic"] = 0.30 * ic_raw + 0.70 * memory["ema_ic"]
    ema_ic = memory.get("ema_ic", 145.0)

    # 4. Present-time acid forecast via mass balance from last lab sample
    a_sludge = memory.get("a_sludge", A_SLUDGE_NOM)
    last_pro = memory.get("last_pro", 0.02)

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

    # 5. Effective acid limit: startup allowance only when dilution is low & pH high;
    #    at high load, keep limit tight near target pH and relax modestly only at very high pH
    ph_target = TUNED["ph_target"]
    startup_frac = (
        _clamp((0.165 - d_est) / 0.045, 0.0, 1.0)
        * _clamp((ema_ph - 6.88) / 0.16, 0.0, 1.0)
    )
    high_ph_margin = max(0.0, min(ema_ph, ema_ph_slow) - max(ph_target + 0.07, 6.76))
    vfa_ss_eff = TUNED["vfa_limit_ss"] + _clamp(2.0 * high_ph_margin, 0.0, 0.28)
    vfa_eff_limit = vfa_ss_eff + startup_frac * max(0.0, TUNED["vfa_limit"] - vfa_ss_eff)
    vfa_excess = max(0.0, vfa_forecast - vfa_eff_limit)

    # 6. Closed-loop pH regulation for underlying concentrate demand (pure proportional guard)
    carb_base_cmd = memory.get("carb_base_cmd", curr_carb)
    if ema_ph < ema_ph_slow - 0.045:
        ph_ctrl = ema_ph
    elif startup_frac > 0.25:
        ph_ctrl = 0.70 * ema_ph + 0.30 * ema_ph_slow
    else:
        ph_ctrl = 0.25 * ema_ph + 0.75 * ema_ph_slow
    ph_err = ph_ctrl - ph_target

    # Fast upward pacing during startup or when pH is far above target; calm near target
    if startup_frac > 0.25 or curr_carb < 110.0:
        max_up_cmd = CARB_RAMP_MAX
    else:
        safe_headroom = max(0.0, min(ema_ph, ema_ph_slow) - (ph_target + 0.03))
        max_up_cmd = _clamp(1.6 + 26.0 * safe_headroom, 1.6, 5.2)

    if vfa_excess <= 0.0:
        if ph_err >= 0.0:
            headroom_gate = _clamp((vfa_eff_limit - vfa_forecast) / 0.16, 0.0, 1.0)
            if startup_frac > 0.25 or (min(ema_ph, ema_ph_slow) - ph_target) > 0.10:
                headroom_gate = max(headroom_gate, 0.50)
            step_up = min(max_up_cmd, TUNED["ph_gain"] * ph_err) * headroom_gate
            carb_base_cmd = min(carb_base_cmd + step_up, curr_carb + CARB_RAMP_MAX)
        else:
            step_dn = min(10.0, 2.0 * TUNED["ph_gain"] * (-ph_err))
            carb_base_cmd = max(0.0, carb_base_cmd - step_dn)
    else:
        # Freeze upward demand while cutting; back off base gently if pH is low or excess is large
        if ph_err < 0.0:
            step_dn = min(10.0, 2.2 * TUNED["ph_gain"] * (-ph_err))
            carb_base_cmd = max(0.0, carb_base_cmd - step_dn)
        if startup_frac < 0.25 and vfa_excess > 0.30:
            carb_base_cmd = max(0.0, carb_base_cmd - 3.5 * (vfa_excess - 0.30))

    carb_base_cmd = _clamp(carb_base_cmd, 0.0, TUNED["carb_max"])
    memory["carb_base_cmd"] = carb_base_cmd

    # 7. Proportional acid-forecast cut (releases smoothly as vfa_forecast falls back)
    cut = TUNED["cut_gain"] * vfa_excess
    if ema_ph < 6.62:
        cut += 500.0 * (6.62 - ema_ph)
    if ema_co2_share > 0.518 and ema_ph < 6.82:
        cut += 600.0 * (ema_co2_share - 0.518)

    carb_target = _clamp(carb_base_cmd - cut, 0.0, TUNED["carb_max"])
    if startup_frac > 0.25 or curr_carb < 110.0:
        max_release_up = CARB_RAMP_MAX
    elif vfa_excess > 0.05 and vfa_rate > 0.05:
        # Never release concentrate upward while acids are above limit and actively rising
        max_release_up = 0.0
    else:
        max_release_up = 3.5 if vfa_rate <= 0.10 else 1.2
    d_carb = _clamp(carb_target - curr_carb, -10.0, max_release_up)
    next_carb = _clamp(curr_carb + d_carb, 0.0, 300.0)

    # 8. Sludge rate control: full buffering ratio during ramp & lean load,
    #    hydraulic priority for concentrate on rich seeds, gentle washout relief above 380
    sludge_high = TUNED["sludge_max"]
    need_ph_buf = _clamp((ph_target + 0.24 - min(ema_ph, ema_ph_slow)) / 0.22, 0.0, 1.0)
    need_ic_buf = _clamp((110.0 - ema_ic) / 40.0, 0.0, 1.0)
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

    # Proportional washout relief: trim excess sludge above 380 during high-flow acid surges
    if vfa_excess > 0.12 and curr_sludge > 380.0 and startup_frac < 0.25:
        sludge_cut = 1.4 * TUNED["cut_gain"] * (vfa_excess - 0.12)
        desired_sludge = max(380.0, desired_sludge - sludge_cut)
        d_sludge = _clamp(desired_sludge - curr_sludge, -28.0, 6.0)
    elif vfa_excess > 0.40 and ema_ph > ph_target + 0.12:
        d_sludge = _clamp(desired_sludge - curr_sludge, -12.0, 4.0)
    else:
        d_sludge = _clamp(desired_sludge - curr_sludge, -20.0, 28.0)
    next_sludge = _clamp(curr_sludge + _clamp(d_sludge, -34.0, 34.0), 0.0, 1000.0)

    return ([float(next_sludge), float(next_carb)], SUBGOAL_NAME)
