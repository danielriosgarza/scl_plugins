from soft_control_loop.programs import skill


@skill
def two_stage_ignition(memory, v_obs, i_cur_mA, r_start, feed_start, air_start, heat_start, v_start,
                       r_ramp=220.0, feed_ramp=85.0, air_ramp=0.20):
    """Two-stage start-up: low-R / low-air ignition, then a moderate ramp until v_start.

    Stage 'ignite': hold (r_start, feed_start, air_start, heat_start) until the first
    real current (v_obs >= 0.010 V and i_cur_mA >= 0.18 mA).
    Stage 'ramp': hold (r_ramp, feed_ramp, air_ramp, heat_start) until v_obs >= v_start.
    Keeps its stage in memory['ignition_stage'].
    Returns (done, action): action = (resistance, feed, air, heater) while starting,
    None once the cell is started (done=True on the step v_start is reached and after).
    """
    stage = memory.get("ignition_stage", "ignite")
    if stage == "done":
        return True, None
    if stage == "ignite" and v_obs >= 0.010 and i_cur_mA >= 0.18:
        stage = "ramp"
    if stage == "ramp" and v_obs >= v_start:
        memory["ignition_stage"] = "done"
        return True, None
    memory["ignition_stage"] = stage
    if stage == "ignite":
        return False, (r_start, feed_start, air_start, heat_start)
    return False, (r_ramp, feed_ramp, air_ramp, heat_start)
