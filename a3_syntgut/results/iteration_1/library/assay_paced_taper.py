"""Pace the withdrawal of a flow on fresh assays, with a snap to the final value."""

from soft_control_loop.programs import skill


@skill
def assay_paced_taper(flow, observation, new_assay, settled, advance=True, cautious=False,
                      step=0.25, final=0.0, residual="panel_trehalose", snap_flow=0.12,
                      snap_residual=0.15, cautious_lo=0.45, cautious_factor=0.25,
                      cautious_cap=0.10, cautious_hi=0.6):
    """Return the next value of a flow being tapered towards final.

    The flow is left untouched unless advance, new_assay and settled are all
    true: one step per fresh measurement, and only while the reactor is quiet,
    so each reduction is judged on evidence rather than on elapsed time.  A
    step multiplies the flow by (1 - step).  In cautious mode the step is cut
    to min(step * cautious_factor, cautious_cap) while the measured residual
    (observation[residual]) is missing or at or below cautious_lo, and halved
    while it is at or below cautious_hi, which keeps the taper slow through the
    band where a competitor switches substrate.  Once the next value would fall
    below snap_flow and the residual is below snap_residual (or missing), or
    below 0.01, the flow snaps to final, so no vanishing trickle is paid for.
    The result is never below final.
    """
    if not (advance and new_assay and settled):
        return flow
    res = observation.get(residual)
    s = step
    if cautious and (res is None or res <= cautious_lo):
        s = min(step * cautious_factor, cautious_cap)
    elif cautious and res is not None and res <= cautious_hi:
        s = step * 0.5
    nxt = flow * (1.0 - s)
    if nxt < snap_flow and (res is None or res < snap_residual):
        nxt = final
    if nxt < 0.01:
        nxt = final
    return max(final, nxt)
