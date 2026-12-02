"""Push the total feed toward the carbon appetite the culture actually shows.

The flow that maximises product moves with the unknown reservoir strengths, and
the measured rate at which carbon disappears is a direct, if noisy, reading of
how much feed the culture can still use.  Climbing that reading, one step per
panel, and retreating as soon as it falls while the flow was rising, finds the
optimum without any model of where it lies.
"""

from soft_control_loop.programs import skill


def _clamp(value, lo, hi):
    return max(lo, min(hi, float(value)))


@skill
def uptake_proxy_flow_push(total_flow, split, observation, memory,
                           pyruvate_reservoir, glucose_reservoir,
                           gain, flow_min, flow_max, split_bias, split_gain,
                           rise_rate, retreat_step,
                           split_lo=0.48, split_hi=0.78, split_step_cap=0.04,
                           panel_weight=0.55, damping=0.55, drop_ratio=0.93,
                           rise_eps=0.03, min_total=1.5, butyrate_min=2.0,
                           exponent=0.8, nominal_exponent=0.2,
                           nominal_pyruvate=24.41, nominal_glucose=26.75,
                           key="uptake_proxy"):
    """Return (total flow, split) for the next hour of a two-substrate feed.

    total_flow is the sum of the two pump rates and split the fraction of it
    that goes through the first (pyruvate) pump.  Nothing moves unless
    panel_age == 0: one step per fresh panel, so every move is judged on a new
    measurement.  On a fresh panel the two residual readings are mixed into
    EMAs with weight panel_weight, and, provided the reactor is actually
    producing (total pump rate at least min_total and panel_butyrate at least
    butyrate_min), an uptake proxy is formed as
    max(0, f_p*s_p - f_total*pyr_ema) / (s_p**exponent *
    nominal_pyruvate**nominal_exponent) plus the same for glucose, with s_p and
    s_g the reservoir estimates passed in: the carbon that vanished, expressed
    as feed-equivalent mL/h.  The total flow then takes a damped step toward
    gain * proxy, limited to +-rise_rate and clamped to [flow_min, flow_max].
    If instead the proxy has fallen below drop_ratio of its last value while
    the flow was being raised (by more than rise_eps), the flow is cut by
    retreat_step and the next fresh panel is skipped, which stops a push that
    has run past the culture's capacity before the dilution rate overtakes
    growth.  The split is nudged by split_gain times
    (glu_ema/s_g - split_bias * pyr_ema/s_p), limited to +-split_step_cap and
    clamped to [split_lo, split_hi], so the substrate that is piling up is fed
    less.  memory must be the same dict every step; delete key to forget the
    residual EMAs and the climb state.
    """
    state = memory.setdefault(
        key,
        {"pyr": None, "glu": None, "proxy": None, "flow": None,
         "holding": False},
    )
    total_flow = _clamp(total_flow, flow_min, flow_max)
    split = _clamp(split, split_lo, split_hi)

    if observation.get("panel_age") != 0:
        return total_flow, split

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

    cur_p = float(observation["pyruvate_pump"])
    cur_g = float(observation["glucose_pump"])
    cur_f = cur_p + cur_g + float(observation["trehalose_pump"])
    panel_but = observation.get("panel_butyrate")

    if (
        cur_f >= min_total
        and panel_but is not None
        and panel_but >= butyrate_min
        and state["pyr"] is not None
        and state["glu"] is not None
    ):
        pyr_est = state["pyr"]
        glu_est = state["glu"]
        s_p = float(pyruvate_reservoir)
        s_g = float(glucose_reservoir)

        pyr_used = max(0.0, cur_p * s_p - cur_f * pyr_est)
        glu_used = max(0.0, cur_g * s_g - cur_f * glu_est)
        proxy = pyr_used / (
            (s_p ** exponent) * (nominal_pyruvate ** nominal_exponent)
        ) + glu_used / (
            (s_g ** exponent) * (nominal_glucose ** nominal_exponent)
        )

        prev_proxy = state["proxy"]
        prev_flow = state["flow"]
        flow_rising = prev_flow is not None and (cur_f - prev_flow) > rise_eps

        if state["holding"]:
            state["holding"] = False
        elif (prev_proxy is not None and flow_rising
              and proxy < drop_ratio * prev_proxy):
            total_flow = _clamp(total_flow - float(retreat_step),
                                flow_min, flow_max)
            state["holding"] = True
        else:
            target_flow = _clamp(float(gain) * proxy, flow_min, flow_max)
            step = _clamp(damping * (target_flow - total_flow),
                          -float(rise_rate), float(rise_rate))
            total_flow = _clamp(total_flow + step, flow_min, flow_max)

        frac_p = pyr_est / s_p
        frac_g = glu_est / s_g
        split_err = frac_g - float(split_bias) * frac_p
        split_step = _clamp(float(split_gain) * split_err,
                            -split_step_cap, split_step_cap)
        split = _clamp(split + split_step, split_lo, split_hi)

        state["proxy"] = proxy
        state["flow"] = cur_f

    return total_flow, split
