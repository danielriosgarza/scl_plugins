"""Charge a zero-flow acid batch by letting the competitor acidify it first.

A batch entered from a producer-substrate charge alone only reaches about pH 5.2,
and the acid inactivation rate of the competitor is a steep function of pH.  The
competitor's own substrate gives a much heavier acid load, so it is fed first and
then washed out again before all flow is stopped.
"""

from soft_control_loop.programs import skill


@skill
def competitor_acid_preload(observation, memory, flows_len=3, acid_index=1,
                            wash_index=0, acid_flow=6.0, acid_hours=6,
                            batch_hours=15, wash_flow=4.5,
                            age_field="panel_age", key="acid_preload"):
    """Return (flows, done) for the three-stage charge of an acid kill batch.

    The stages are timed on observation[age_field], so the charge has to be
    started on a fresh assay (age 0) at the top of the episode, and a missing
    age simply holds the current stage.  While the age is below acid_hours,
    pump acid_index is driven at acid_flow and every other pump at zero: the
    competitor ferments its own substrate into succinate and acetate and so
    builds the acid load the batch will use against it.  Until the age reaches
    acid_hours + batch_hours all pumps are held at zero, which lets the
    competitor exhaust that substrate and the base-medium sugars.  After that,
    pump wash_index is driven at wash_flow -- a moderate rate, high enough to
    carry the residual competitor substrate out but low enough not to wash the
    accumulated acids away -- until the next fresh assay (age == 0), at which
    point the returned flows are all zero and done is True, so the caller can
    stop all flow and begin the batch with a fresh panel in hand.  memory must
    be the same dict every step; it holds the stage under key.
    """
    stage = memory.get(key, "acid")
    age = observation.get(age_field)
    flows = [0.0] * flows_len

    if stage == "acid":
        if age is not None and age >= acid_hours:
            stage = "batch"
        else:
            memory[key] = "acid"
            flows[acid_index] = float(acid_flow)
            return flows, False

    if stage == "batch":
        if age is not None and age >= acid_hours + batch_hours:
            stage = "wash"
        else:
            memory[key] = "batch"
            return flows, False

    if stage == "wash":
        if age == 0:
            memory[key] = "done"
            return flows, True
        memory[key] = "wash"
        flows[wash_index] = float(wash_flow)
        return flows, False

    memory[key] = "done"
    return flows, True
