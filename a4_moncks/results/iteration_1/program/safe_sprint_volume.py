from soft_control_loop.programs import skill


@skill
def safe_sprint_volume(y_safe, feed_left, floor=0.272, err_buf=0.018):
    """Largest endgame sprint volume (L) that keeps yeast above `floor`.

    y_worst = y_safe - err_buf. The dilution dip during a fast (about 0.20 L/h) end sprint
    is about 0.36 * y_worst per litre, so the sprint may deliver
    (y_worst - floor) / (0.36 * y_worst) L, capped at min(feed_left, 1.35).
    Returns 0.0 when y_worst <= floor + 0.004.
    """
    y_worst = y_safe - err_buf
    if y_worst <= floor + 0.004:
        return 0.0
    v_safe = (y_worst - floor) / (0.36 * y_worst)
    hi = min(feed_left, 1.35)
    if v_safe < 0.0:
        return 0.0
    if v_safe > hi:
        return hi
    return v_safe
