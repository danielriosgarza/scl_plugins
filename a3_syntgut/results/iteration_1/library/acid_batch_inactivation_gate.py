"""Say when an acid batch has inactivated the competitor enough to flush.

During an unfed, acidified batch the competitor is not washed out but switched
to an inactive state at a pH-dependent rate.  That decline runs many decades
below anything the composition panel can resolve, so it has to be dead-reckoned
from the pH reading.
"""

import math

from soft_control_loop.programs import skill


@skill
def acid_batch_inactivation_gate(ph, memory, log_cut, depleted=True, fresh=True,
                                 start_log=0.5, ph_cut=5.35, ph_bias=0.02,
                                 rate=0.07654, ph_half=5.5, hill=10.0,
                                 key="log_inactive_est"):
    """Return (log10 of the still-active competitor, safe) for this hour.

    The estimate starts at start_log and, every step on which the gate does not
    already open, is advanced by -k / ln(10) with
    k = rate / (1 + ((ph + ph_bias) / ph_half) ** hill), applied only while ph
    is below ph_cut, that is only while the reactor is acid enough for the
    competitor to be inactivating.  ph should be a smoothed pH (an EMA), since
    a single noisy reading moves k by a large factor; ph_bias is a conservative
    upward offset on it, so the rate is never overstated.  safe is True only
    when depleted and fresh are both true (the batch substrate is gone and a
    fresh sample is in hand) and the estimate has reached log_cut or below; the
    estimate is held still on the step the gate opens, so the caller may test
    it again without it drifting.  memory must be the same dict every step;
    delete key to start a new batch.
    """
    est = memory.get(key)
    if est is None:
        est = float(start_log)
    safe = bool(depleted and fresh and est <= log_cut)
    if not safe and float(ph) < ph_cut:
        k = rate / (1.0 + ((float(ph) + ph_bias) / ph_half) ** hill)
        est -= k / math.log(10.0)
    memory[key] = est
    return est, bool(safe)
