"""Decide when a zero-flow regrowth batch may hand back to the steady feed.

After a high-dilution flush the producer is left at a tiny fraction of its
capacity.  Resuming the steady feed at once dilutes it faster than it grows,
so the reactor sits near fresh-medium pH and the feed controller has to back
off and then re-ramp at the pace of the assay.  Holding the pumps at zero
until the reactor itself shows that fermentation has restarted avoids that.
"""

from soft_control_loop.programs import skill


@skill
def batch_regrowth_gate(ph_smoothed, observation, memory, ph_cut=6.32,
                        butyrate_min=1.5, key="regrown"):
    """Return True once the batch has regrown enough to resume feeding.

    ph_smoothed is a smoothed pH (an EMA), since a single noisy reading can
    cross the cut before any biomass has returned.  The gate opens on the
    first available evidence that fermentation has restarted: ph_smoothed
    below ph_cut, or a fresh panel (panel_age == 0) whose panel_butyrate is
    above butyrate_min, which is the backstop for a batch whose pH moves
    slowly.  Missing fields are simply skipped, so the hold continues.  The
    result latches in memory under key: once open it stays open, so a
    transient rise in pH cannot send a recovering reactor back to zero flow.
    memory must be the same dict every step.
    """
    if memory.get(key):
        return True
    done = False
    if ph_smoothed is not None and float(ph_smoothed) < ph_cut:
        done = True
    else:
        panel_but = observation.get("panel_butyrate")
        if (
            observation.get("panel_age") == 0
            and panel_but is not None
            and panel_but > butyrate_min
        ):
            done = True
    if done:
        memory[key] = True
    return done
