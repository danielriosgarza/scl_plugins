import math

from soft_control_loop.programs import skill


@skill
def yeast_guard_deficit(clock, est_yeast, k_eff, yeast_floor):
    """Normalised shortfall of yeast below an exponential glide path to the end of the week.

    The reference is yeast_floor * exp(k_eff * (168 - clock)): the yeast level from which
    decay at rate k_eff (1/h) just lands on yeast_floor at hour 168. Returns 0.0 before
    hour 24 or when est_yeast is at or above the reference. Otherwise returns
    (ref - est_yeast) / max(ref - 0.25, 0.05), so the value reaches about 1 as yeast nears
    the 0.25 gDW/L loss line. Callers scale guards (longer pauses, lower pump rate,
    smaller pulses) by this deficit.
    """
    if clock < 24.0:
        return 0.0
    rem_h = max(168.0 - clock, 0.0)
    ref = yeast_floor * math.exp(k_eff * rem_h)
    if est_yeast >= ref:
        return 0.0
    return max((ref - est_yeast) / max(ref - 0.25, 0.05), 0.0)
