"""Ceiling on glucose feeding set by the oxygen supply of the culture."""

from soft_control_loop.programs import skill


def _clip(value, lo, hi):
    if value < lo:
        return lo
    if value > hi:
        return hi
    return value


@skill
def aerobic_glucose_cap(
    glucose_pump,
    ph_smooth,
    acetate,
    glucose,
    hours_since_harvest,
    bloom_o2_peak=0.0,
    harvest_h2=0.0,
    fresh_gas_o2=0.034,
    ph_guard=6.71,
    base=0.16,
    steady_add=-0.018,
):
    """Return glucose_pump (mL/d), limited to the aerobic capacity of the culture.

    Call it at every step after the initial algal bloom.

    glucose_pump: the rate that the caller's own loop asks for, mL/d.
    ph_smooth: smoothed pH, for example an average with weight 0.35 on the new reading.
    acetate, glucose: latest samples in mM; glucose may be None.
    hours_since_harvest: the observable, 0 to 20.
    bloom_o2_peak: highest headspace_oxygen seen during the bloom at pH above 7.7,
        a proxy for the light that reaches the alga; 0 when unknown.
    harvest_h2: smoothed headspace_hydrogen at hours_since_harvest == 0, taken
        only while pH is near ph_guard; 0 when unknown.
    fresh_gas_o2: oxygen in the fresh gas, atm.
    ph_guard: pH near which the culture is held.
    base, steady_add: offsets of the ceiling, mL/d.
    """
    o2_scale = 1.0
    if bloom_o2_peak > 2.5:
        o2_scale = _clip((bloom_o2_peak / 8.5) ** 0.55, 0.76, 1.26)
    cap_scale = o2_scale
    if harvest_h2 > 0.8 and acetate >= 3.5:
        h2_scale = _clip((harvest_h2 / 2.5) ** 0.50, 0.76, 1.26)
        cap_scale = 0.50 * o2_scale + 0.50 * h2_scale

    # Oxygen transfer is best just after the gas is replaced and then declines.
    o2_weights = (1.14, 1.06, 1.00, 0.96, 0.93, 0.91)
    slot = int(_clip(round(hours_since_harvest / 4.0), 0, 5))
    day_weight = 1.0 + _clip(fresh_gas_o2 / 0.034, 0.0, 1.5) * (
        o2_weights[slot] - 1.0
    )

    # Higher ceiling while the acetate pool is being built up.
    ramp_cap = (0.07 + base + 2.8 * fresh_gas_o2) * cap_scale
    if glucose is not None and glucose > 0.020:
        ramp_cap *= _clip(1.0 - 4.5 * (glucose - 0.020), 0.60, 1.0)

    # Tighter ceiling for the long steady phase.
    ss_cap = (steady_add + base + 2.5 * fresh_gas_o2) * cap_scale
    if glucose is not None and glucose > 0.09:
        ss_cap *= _clip(1.0 - 1.5 * (glucose - 0.09), 0.45, 1.0)
    # Give room again when pH drifts alkaline, or production fades late.
    if ph_smooth > ph_guard + 0.06:
        ss_cap += 0.40 * _clip(ph_smooth - (ph_guard + 0.06), 0.0, 0.30)

    if acetate >= 3.0:
        ph_blend = _clip((ph_guard + 0.22 - ph_smooth) / 0.22, 0.0, 1.0)
        ac_blend = _clip((acetate - 3.8) / 1.0, 0.0, 1.0)
        ss_blend = max(ph_blend, ac_blend)
    else:
        ss_blend = 0.0
    cap = ((1.0 - ss_blend) * ramp_cap + ss_blend * ss_cap) * day_weight
    cap = max(cap, 0.05)
    return min(glucose_pump, cap)
