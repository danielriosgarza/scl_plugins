"""Physical ceiling on the cathode wear rate 1/Q_salt from delivered current."""
from soft_control_loop.programs import skill


def _clip(x, lo, hi):
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x


@skill
def cap_wear_by_current(q_salt_inv, q_est, i_meas, air_prev):
    """Lower an estimate of 1/Q_salt to what the delivered current allows.

    Model: salt = 1/(1 + q_est/Q_salt), cathode limit I_lim = 12.5*salt*air (mA).
    Since the delivered current cannot exceed the limit, salt >= I/(12.55*air), so
    1/Q_salt <= (1/salt_lb - 1)/q_est. Active once q_est > 400 C and i_meas > 0.5 mA
    with 0.03 < salt_lb < 0.99. Returns the estimate unchanged when it is already
    below the ceiling; otherwise returns the ceiling clipped to 1/7000..1/2100.
    """
    if q_est > 400.0 and i_meas > 0.50:
        sf_lb = i_meas / (12.55 * max(0.05, air_prev))
        if 0.03 < sf_lb < 0.99:
            q_inv_ub = (1.0 / sf_lb - 1.0) / q_est
            if q_inv_ub < q_salt_inv:
                return _clip(q_inv_ub, 1.0 / 7000.0, 1.0 / 2100.0)
    return q_salt_inv
