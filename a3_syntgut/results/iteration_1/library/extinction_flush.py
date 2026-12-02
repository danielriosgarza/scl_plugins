"""Maximum-dilution washout that carries an inactivated competitor to extinction.

After a zero-flow acid batch the competitor is metabolically dead or dying but
still present at tens of thousands of cells per uL.  Only a long, full-rate
flush removes it, and the length of that flush had to be measured: shorter
holds leave survivors, longer ones start to cost the producer, whose own
survival margin through the flush is a few hours.
"""

from soft_control_loop.programs import skill


@skill
def extinction_flush(memory, hold_hours=26.0, flows_len=3, max_flow=6.0,
                     delay_index=2, delay_hours=1, key="flush_hour"):
    """Return (flows, done) for a maximum-dilution washout of a competitor.

    Every pump of the returned list of flows_len rates is driven at max_flow
    for hold_hours calls, except that pump delay_index is held at zero for the
    first delay_hours calls, which keeps the strongest dilution from being
    reached before the reactor has begun to turn over.  The hours are counted
    in memory[key], one per call, so the skill must be called on every step of
    the flush and nowhere else.  done is False while the hold is still running
    and True on the first step at which feeding may resume; on that step the
    returned flows are the maximum rates, so a caller that wants to leave the
    flush simply ignores them.  hold_hours of about one assay interval (26 h at
    6 mL/h per pump into 15 mL) drives the competitor past extinction with a
    margin of only a few hours before the producer itself is washed out, so
    shortening it is unsafe and lengthening it is paid for in lost product.
    Pass delay_index=None for no delayed pump, and delete memory[key] to start
    a new flush.
    """
    hour = memory.get(key, 0)
    flows = [float(max_flow)] * int(flows_len)
    if hour >= hold_hours:
        return flows, True
    if delay_index is not None and 0 <= delay_index < len(flows) and hour < delay_hours:
        flows[delay_index] = 0.0
    memory[key] = hour + 1
    return flows, False
