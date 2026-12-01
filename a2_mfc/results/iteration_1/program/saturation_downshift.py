"""Cathode-saturation feed and thermal downshift for a2_mfc."""
from soft_control_loop.programs import skill

Y_STOICH = 0.0245


def _clip(x, lo, hi):
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x


def _f_wash(temp_c):
    # Calibrated fermenter washout feed rate (mL/d) at typical dissolved O2
    return 32.0 + 5.75 * (temp_c - 18.0)


def _f_safe_cap(temp_c):
    # Safe high-utilization feed cap (~88.5% of washout) across 18-35 C
    return 0.885 * _f_wash(temp_c)


def _temp_for_f_safe(feed_ml_d):
    fw_need = feed_ml_d / 0.885
    return _clip(18.0 + (fw_need - 32.0) / 5.75, 18.0, 35.0)


@skill
def saturation_downshift(memory, temp_plan, feed_plan, s_use, v_pos, v_ema, v_hi, i_ema, i_prev_ma,
                         air_nom, air_prev, q_est, mppt_active, temp_min, feed_margin):
    """Cool and cut feed while the cathode air supply is saturated.

    When air is saturated the cathode caps the current, so feed is lowered to the
    stoichiometric need margin*I/(0.0245*(S-0.115)) and the heater cooled along the
    washout-safe curve (feed <= 0.885*(32+5.75*(T-18))), bounded below by temp_min.
    A persistent buffer grows when cooling depresses voltage below the running peak
    v_hi, and a slow saturated-current reference keeps one starved step from
    collapsing feed. Reads memory['t_cmd_prev'] and memory['f_cmd_prev'] (the last
    commands) and keeps its own state in memory['sat_buf_extra'] and memory['i_sat_ref'].
    Returns (feed_cmd, temp_cmd).
    """
    temp_cmd = temp_plan
    feed_cmd = feed_plan
    sat_buf_extra = memory.get("sat_buf_extra", 1.0)
    t_prev = memory.get("t_cmd_prev", temp_plan)
    f_prev = memory.get("f_cmd_prev", feed_plan)

    if t_prev < temp_plan - 0.3:
        if v_ema < v_hi - 0.022 or v_pos < v_hi - 0.035 or v_ema < 0.45:
            sat_buf_extra = _clip(sat_buf_extra * 1.12, 1.0, 1.45)
        elif v_pos >= v_hi - 0.012 and v_ema >= v_hi - 0.014:
            sat_buf_extra = _clip(sat_buf_extra * 0.992, 1.0, 1.45)
    else:
        sat_buf_extra = _clip(sat_buf_extra * 0.98, 1.0, 1.45)
    memory["sat_buf_extra"] = sat_buf_extra

    if mppt_active and (air_nom >= 0.98 or air_prev >= 0.99) and q_est > 2500.0:
        buf = feed_margin * sat_buf_extra
        i_need = max(i_ema, i_prev_ma)
        if "i_sat_ref" not in memory or t_prev >= temp_plan - 0.3:
            memory["i_sat_ref"] = i_need
        else:
            if i_need >= memory["i_sat_ref"]:
                memory["i_sat_ref"] = 0.5 * memory["i_sat_ref"] + 0.5 * i_need
            elif v_pos >= v_hi - 0.018:
                memory["i_sat_ref"] = 0.90 * memory["i_sat_ref"] + 0.10 * i_need
        i_sat = max(i_need, memory["i_sat_ref"])
        f_need = (buf * i_sat) / (Y_STOICH * max(0.35, s_use - 0.115))
        if f_need < feed_plan - 1.2:
            t_need = _clip(_temp_for_f_safe(f_need), temp_min, temp_plan)
            f_target = _clip(f_need, 25.0, min(feed_plan, _f_safe_cap(t_need)))
            feed_cmd = 0.50 * f_prev + 0.50 * f_target
            temp_cmd = max(_temp_for_f_safe(feed_cmd), 0.55 * t_prev + 0.45 * t_need)
            temp_cmd = _clip(temp_cmd, temp_min, temp_plan)
            feed_cmd = min(feed_cmd, _f_safe_cap(temp_cmd))
    return feed_cmd, temp_cmd
