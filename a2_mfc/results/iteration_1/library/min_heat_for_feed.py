"""Minimum heater temperature that keeps fermenters from washing out at a given feed."""
import math

from soft_control_loop.programs import skill

_MU_35_NORM = math.exp(-((35.0 - 39.1) / 18.1) ** 2)


def _clip(x, lo, hi):
    if x < lo:
        return lo
    if x > hi:
        return hi
    return float(x)


def _wash_limit(temp_c):
    """Concave fermenter washout flow (mL/d) at steady dissolved O2 (~0.029 mg/L)."""
    mu = 3.0 * math.exp(-((temp_c - 39.1) / 18.1) ** 2) / _MU_35_NORM
    return 50.0 * (mu * (0.2 / 0.229) - 0.02)


@skill
def min_heat_for_feed(feed_ml_d, wash_frac):
    """Lowest heater temperature (C, 18..35) keeping feed_ml_d <= wash_frac * F_wash(T).

    F_wash(T) = 50*(mu(T)*0.2/0.229 - 0.02) mL/d, with mu(T) = 3.0*exp(-((T-39.1)/18.1)^2)
    / exp(-((35-39.1)/18.1)^2) per day (fitted from steady states at 19.9-35 C).
    This is the exact inverse of that curve. wash_frac is floored at 0.30. Returns 18 when
    the feed is below the 18 C limit and 35 when it is above the 35 C limit.
    """
    req_wash = feed_ml_d / max(0.30, wash_frac)
    if req_wash <= _wash_limit(18.0):
        return 18.0
    if req_wash >= _wash_limit(35.0):
        return 35.0
    mu_req = ((req_wash / 50.0) + 0.02) / (0.2 / 0.229)
    ratio = _clip(mu_req * _MU_35_NORM / 3.0, 1e-6, 1.0)
    t_c = 39.1 - 18.1 * math.sqrt(max(0.0, -math.log(ratio)))
    return _clip(t_c, 18.0, 35.0)
