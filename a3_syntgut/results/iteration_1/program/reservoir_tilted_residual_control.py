"""Hold two measured residuals at reservoir-tilted floors by stepping the feeds.

The flows that maximise product are not fixed: as the unknown reservoir
concentrations move, the optimal residual substrate levels move with them, and
regulating those residuals rather than the flows keeps the reactor near its
optimum without ever knowing the reservoirs exactly.
"""

from soft_control_loop.programs import skill


def _clamp(value, lo, hi):
    return max(lo, min(hi, float(value)))


@skill
def reservoir_tilted_residual_control(flows, observation, memory,
                                      pyruvate_reservoir, glucose_reservoir,
                                      pyr_floor, glu_floor, pyr_gain, glu_gain,
                                      fp_lo=0.5, fp_hi=4.2, fg_lo=0.2, fg_hi=2.4,
                                      total_max=5.6, step_cap=0.22,
                                      panel_weight=0.55,
                                      nominal_pyruvate=24.41,
                                      nominal_glucose=26.75,
                                      pyr_tilt=0.208, glu_tilt_pyr=0.170,
                                      glu_tilt_glu=0.251, update=True,
                                      key="residual_floor"):
    """Return ([pyruvate flow, glucose flow], pyruvate residual, glucose residual).

    flows is the pair of current pump rates.  Nothing moves unless
    panel_age == 0: one correction per fresh panel, so each step is judged on a
    new measurement rather than on the clock.  On a fresh panel the two panel
    readings are mixed into EMAs with weight panel_weight, and the targets are
    pyr_floor + pyr_tilt * (pyruvate_reservoir - nominal_pyruvate) and
    glu_floor + glu_tilt_pyr * (pyruvate_reservoir - nominal_pyruvate)
    + glu_tilt_glu * (glucose_reservoir - nominal_glucose), that is the floors
    rise with the strength of the reservoirs the episode actually got.  Each
    flow then moves by its gain times its target error, limited to +-step_cap,
    is clamped to its own bounds, and the pair is scaled down together if their
    sum exceeds total_max.  With update=False the EMAs are still refreshed but
    the flows are returned unchanged, which is what to do while a disturbance
    is being handled.  memory must be the same dict every step; delete key to
    forget the residual estimates.
    """
    state = memory.setdefault(key, {"pyr": None, "glu": None})
    fp = float(flows[0])
    fg = float(flows[1])
    if observation.get("panel_age") != 0:
        pyr_est = 0.0 if state["pyr"] is None else state["pyr"]
        glu_est = 0.0 if state["glu"] is None else state["glu"]
        return [fp, fg], pyr_est, glu_est

    panel_pyr = observation.get("panel_pyruvate")
    if panel_pyr is not None:
        if state["pyr"] is None:
            state["pyr"] = float(panel_pyr)
        else:
            state["pyr"] = (panel_weight * float(panel_pyr)
                            + (1.0 - panel_weight) * state["pyr"])
    panel_glu = observation.get("panel_glucose")
    if panel_glu is not None:
        if state["glu"] is None:
            state["glu"] = float(panel_glu)
        else:
            state["glu"] = (panel_weight * float(panel_glu)
                            + (1.0 - panel_weight) * state["glu"])

    pyr_est = 0.0 if state["pyr"] is None else state["pyr"]
    glu_est = 0.0 if state["glu"] is None else state["glu"]

    if update:
        pyr_tgt = float(pyr_floor) + pyr_tilt * (
            float(pyruvate_reservoir) - nominal_pyruvate
        )
        glu_tgt = (
            float(glu_floor)
            + glu_tilt_pyr * (float(pyruvate_reservoir) - nominal_pyruvate)
            + glu_tilt_glu * (float(glucose_reservoir) - nominal_glucose)
        )
        step_p = _clamp(float(pyr_gain) * (pyr_tgt - pyr_est), -step_cap, step_cap)
        step_g = _clamp(float(glu_gain) * (glu_tgt - glu_est), -step_cap, step_cap)
        fp = _clamp(fp + step_p, fp_lo, fp_hi)
        fg = _clamp(fg + step_g, fg_lo, fg_hi)
        if fp + fg > total_max:
            scale = total_max / (fp + fg)
            fp *= scale
            fg *= scale
    return [fp, fg], pyr_est, glu_est
