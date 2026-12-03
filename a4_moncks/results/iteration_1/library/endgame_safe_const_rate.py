import math

from soft_control_loop.programs import skill

MIN_SURV_RATE = 0.022


def _const_loss_offset(rate):
    r = max(rate, 0.0)
    k_min_off = -0.00354 - 0.1896 * MIN_SURV_RATE + 5.587 * MIN_SURV_RATE * MIN_SURV_RATE
    if r < MIN_SURV_RATE:
        return (r / MIN_SURV_RATE) * k_min_off
    if r <= 0.070:
        return -0.00354 - 0.1896 * r + 5.587 * r * r
    return 0.01056 + 0.592 * (r - 0.070)


def _stop_decay(dy_est, rate, t_rem_stop):
    x = (rate - 0.020) / 0.020
    x = 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)
    bounce_h = 0.90 + 0.90 * x
    return dy_est * max(t_rem_stop - bounce_h, 0.0)


@skill
def endgame_safe_const_rate(y_now, target_floor, dy_est, t_rem_feed, t_rem_stop, r_hi):
    """Highest constant endgame feed rate (L/h, <= r_hi) that keeps forecast hour-168 yeast >= target_floor.

    Yeast decays during constant feeding at dy_est + off(r), with the empirical
    off(r) = -0.00354 - 0.1896 r + 5.587 r^2 for r in 0.022..0.070 L/h (fitted over 103 steady
    segments), linear above 0.070 and scaled toward 0 below 0.022. After the stop it decays at
    dy_est, less a 0.9-1.8 h ethanol bounce. Returns r_hi when that fits the log budget
    ln(y_now / target_floor), min(r_hi, 0.022) when even that does not fit or y_now <= target_floor,
    and otherwise bisects for the highest rate that fits. Returns 0.0 when r_hi <= 1e-6.
    """
    if r_hi <= 1e-6:
        return 0.0
    r_lo = min(r_hi, MIN_SURV_RATE)
    if y_now <= target_floor:
        return r_lo
    budget_ln = math.log(y_now / target_floor)

    def _total_decay(r):
        k = max(0.0, dy_est + _const_loss_offset(r))
        return k * t_rem_feed + _stop_decay(dy_est, r, t_rem_stop)

    if _total_decay(r_hi) <= budget_ln:
        return r_hi
    if _total_decay(r_lo) >= budget_ln:
        return r_lo
    lo = r_lo
    hi = r_hi
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        if _total_decay(mid) <= budget_ln:
            lo = mid
        else:
            hi = mid
    return lo
