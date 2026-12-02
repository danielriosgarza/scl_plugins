"""Dose a scarce feed component at the share that holds its residual near a floor.

The reservoir concentration behind a pump is not observable; it is learned
from the residual that the panel reports for the share that was dosed.
"""

from soft_control_loop.programs import skill


def _clamp(value, lo, hi):
    return max(lo, min(hi, float(value)))


@skill
def trehalose_floor_share(observation, memory, floor, update=True, reset=None,
                          nominal=1.65, res_lo=1.50, res_hi=2.50,
                          share_lo=0.10, share_hi=0.35, low_panel=0.22,
                          weight=0.35, low_weight=0.60, key="tre_res_est"):
    """Return the fraction of total feed to put through the trehalose pump.

    The reservoir concentration is unknown, so it is estimated as
    panel_trehalose divided by the share that was being dosed when the sample
    was drawn, clamped to [res_lo, res_hi] and smoothed with a fixed-weight
    EMA that moves faster (low_weight) when the panel reads below low_panel,
    that is when the residual is close to running out; a missing panel is read
    as the weakest reservoir.  The returned share is
    clamp(floor / estimate, share_lo, share_hi) and is remembered for the next
    update.  Pass update=False while the dosing has not settled (start-up), so
    the first transient panel does not bias the estimate, and reset=<value> to
    put the estimate back to a safe guess after a disturbance.  memory must be
    the same dict every step.
    """
    est = memory.get(key, nominal)
    last = memory.get(key + "_last_share")
    if reset is not None:
        est = float(reset)
        last = None
    if update and last is not None and observation.get("panel_age") == 0:
        panel = observation.get("panel_trehalose")
        if panel is None:
            est = res_lo
        else:
            raw = _clamp(panel / last, res_lo, res_hi)
            w = low_weight if panel < low_panel else weight
            est = w * raw + (1.0 - w) * est
    share = _clamp(floor / est, share_lo, share_hi)
    memory[key] = est
    memory[key + "_last_share"] = share
    return share
