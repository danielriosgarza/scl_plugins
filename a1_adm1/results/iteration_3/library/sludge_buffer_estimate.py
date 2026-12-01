from soft_control_loop.programs import skill


def _clip(val, lo, hi):
    if val < lo:
        return lo
    if val > hi:
        return hi
    return val


@skill
def sludge_buffer_estimate(memory, ic, vfa_total, new_lab, sludge_rate, carb_rate, inflow_mean=84.0, volume=3400.0, dt=0.25, ic_per_vfa=13.5, n_uptake=115.0):
    """Return buf_est: undiluted sludge alkalinity minus nominal (mM), smoothed.

    memory: the program's memory dict; keeps 'qs_tank', 'qc_tank',
        'alk_ema' and 'buf_est'.
    ic: lab inorganic carbon (mM), or None.
    vfa_total: lab total VFA (kgCOD/m3), or None.
    new_lab: True on the step a fresh lab sample arrives.
    sludge_rate, carb_rate: feed rates applied now (m3/d).
    inflow_mean: mean unobserved incoming sludge flow (m3/d).
    volume, dt: liquid volume (m3) and step length (d) of the tank lag.
    ic_per_vfa: mM of bicarbonate displaced per kgCOD/m3 of acids.
    n_uptake: mM of alkalinity consumed by biomass grown per unit
        carbohydrate flow share.

    The tank IC is diluted by the unbuffered carbohydrate feed, lowered
    by acids and by nitrogen uptake of carbohydrate-grown biomass, and it
    lags feed changes by the residence time. Undoing these with
    residence-lagged sludge and carbohydrate flows gives the alkalinity
    of the sludge itself, which shows how much carbohydrate the digester
    can buffer. A drift term (3.2 times the change of the alkalinity EMA)
    anticipates the slow approach. Positive values mean well-buffered,
    protein-rich sludge. The value is 0.0 until the first lab sample.
    """
    s_in = sludge_rate + inflow_mean
    if "qs_tank" not in memory:
        memory["qs_tank"] = s_in
        memory["qc_tank"] = carb_rate
        memory["buf_est"] = 0.0
    alpha_v = dt * (s_in + carb_rate) / volume
    memory["qs_tank"] = (1.0 - alpha_v) * memory["qs_tank"] + alpha_v * s_in
    memory["qc_tank"] = (1.0 - alpha_v) * memory["qc_tank"] + alpha_v * carb_rate

    if new_lab and ic is not None:
        vfa_val = 0.0 if vfa_total is None else vfa_total
        qs_t = max(100.0, memory["qs_tank"])
        qc_t = memory["qc_tank"]
        q_tot = qs_t + qc_t
        alk_tank = ic + ic_per_vfa * vfa_val
        alk_sludge = (alk_tank * q_tot + n_uptake * qc_t) / qs_t
        alk_nom = 144.0 + 12.0 * (169.0 / max(169.0, q_tot))
        alk_dev = alk_sludge - alk_nom
        if "alk_ema" not in memory:
            memory["alk_ema"] = alk_dev
            alk_drift = 0.0
        else:
            prev_alk_ema = memory["alk_ema"]
            memory["alk_ema"] = 0.55 * prev_alk_ema + 0.45 * alk_dev
            alk_drift = _clip(memory["alk_ema"] - prev_alk_ema, -8.0, 8.0)
        raw_buf = _clip(memory["alk_ema"] + 3.2 * alk_drift, -34.0, 36.0)
        alpha_buf = 0.28 if q_tot < 480.0 else 0.15
        memory["buf_est"] = _clip(
            (1.0 - alpha_buf) * memory["buf_est"] + alpha_buf * raw_buf,
            -34.0,
            36.0,
        )
    return memory["buf_est"]
