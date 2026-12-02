"""Hold feed flows back until the panel shows the producer has established."""

from soft_control_loop.programs import skill


@skill
def establishment_feed_ramp(flows, observation, factor=0.78, butyrate_min=2.5):
    """Return flows scaled by factor while butyrate is absent or below butyrate_min.

    flows is any sequence of pump rates; the returned list has the same length
    and order.  While panel_butyrate is None or below butyrate_min the whole
    feed (and so the dilution rate) is reduced by factor, which lets a small
    inoculum reach capacity instead of washing out; once butyrate has risen
    past butyrate_min the flows are returned unchanged.
    """
    but = observation.get("panel_butyrate")
    if but is None or but < butyrate_min:
        return [factor * float(f) for f in flows]
    return [float(f) for f in flows]
