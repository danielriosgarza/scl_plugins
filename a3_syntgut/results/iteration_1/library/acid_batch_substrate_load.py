"""Charge the reactor with acid-forming substrate before a zero-flow kill batch.

A zero-flow batch only inactivates an acid-sensitive competitor if the culture
has enough fermentable substrate left to crash the pH.  The charge must be of
the one substrate that the producer ferments to acid, with every other feed
shut, so that the batch is not also a meal for the organism it is meant to
kill.
"""

from soft_control_loop.programs import skill


@skill
def acid_batch_substrate_load(observation, flows_len=3, index=0, load_flow=6.0,
                              load_hours=12, age_field="panel_age"):
    """Return (flows, loading) for the hours that charge a zero-flow acid batch.

    While fewer than load_hours hours have passed since the fresh assay on
    which the charge began -- the age is read from observation[age_field], so
    the charge has to be started on a fresh assay, and a missing age counts as
    still charging -- every pump of the returned list of flows_len rates is
    held at zero except pump index, which is driven at load_flow.  The batch
    then begins with a full charge of the one substrate the producer ferments
    to acid and with none of the substrates that feed the competitor.
    loading is True while the charge is still running and False on the first
    step at which all flow may be stopped; on that step the returned flows are
    already all zero, so the caller can hand them straight to the reactor.
    load_hours should stay below the assay interval, so that the charge is
    always seen to end.
    """
    age = observation.get(age_field)
    loading = age is None or age < load_hours
    flows = [0.0] * int(flows_len)
    if loading:
        flows[int(index)] = float(load_flow)
    return flows, bool(loading)
