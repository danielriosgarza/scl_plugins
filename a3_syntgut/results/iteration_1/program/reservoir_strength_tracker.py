"""Estimate the strength of the pyruvate and glucose feed reservoirs.

The reservoir concentrations behind the pumps differ from episode to episode
and are never observed; they are recovered by closing the carbon balance on
the panel samples.
"""

from soft_control_loop.programs import skill


def _clamp(value, lo, hi):
    return max(lo, min(hi, float(value)))


@skill
def reservoir_strength_tracker(observation, memory, alpha=0.30, update=True,
                               nominal_pyruvate=24.41, nominal_glucose=26.75,
                               butyrate_per_pyruvate=1.396,
                               lactate_per_glucose=4.55, lactate_base=0.2723,
                               pyr_lo=19.0, pyr_hi=30.0,
                               glu_lo=20.5, glu_hi=33.0,
                               butyrate_min=1.5, min_pump=0.05,
                               key="res_strength"):
    """Return (pyruvate reservoir, glucose reservoir) in mM, by carbon balance.

    On every fresh panel (panel_age == 0) with panel_butyrate >= butyrate_min,
    the carbon that entered through one pump is recovered as the residual
    substrate plus its product: pyruvate as
    panel_pyruvate + butyrate_per_pyruvate * panel_butyrate, glucose as
    panel_glucose + lactate_per_glucose * max(0, panel_lactate - lactate_base),
    each multiplied by total_flow / that pump's flow, clamped to its bounds and
    mixed into the running estimate with weight alpha (use a smaller alpha once
    the reactor is in steady production).  Pumps below min_pump and missing
    panel fields are skipped, so the estimate simply holds.  Before the
    producer is established the balance does not close: pass update=False.
    memory must be the same dict every step.
    """
    state = memory.setdefault(
        key, {"p": float(nominal_pyruvate), "g": float(nominal_glucose)}
    )
    panel_but = observation.get("panel_butyrate")
    if (
        update
        and observation.get("panel_age") == 0
        and panel_but is not None
        and panel_but >= butyrate_min
    ):
        cur_p = observation["pyruvate_pump"]
        cur_g = observation["glucose_pump"]
        flow = cur_p + cur_g + observation["trehalose_pump"]
        panel_pyr = observation.get("panel_pyruvate")
        panel_glu = observation.get("panel_glucose")
        panel_lac = observation.get("panel_lactate")
        if cur_p > min_pump and panel_pyr is not None:
            raw = _clamp(
                (flow / cur_p) * (panel_pyr + butyrate_per_pyruvate * panel_but),
                pyr_lo,
                pyr_hi,
            )
            state["p"] = alpha * raw + (1.0 - alpha) * state["p"]
        if cur_g > min_pump and panel_glu is not None and panel_lac is not None:
            raw = _clamp(
                (flow / cur_g)
                * (
                    panel_glu
                    + lactate_per_glucose * max(0.0, panel_lac - lactate_base)
                ),
                glu_lo,
                glu_hi,
            )
            state["g"] = alpha * raw + (1.0 - alpha) * state["g"]
    return state["p"], state["g"]
