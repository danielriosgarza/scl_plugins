"""Dead-reckon the unobservable Bh population and say when extinction is safe."""

import math

from soft_control_loop.programs import skill


def _phi_xa(ph_val):
    p = max(3.0, min(10.0, ph_val))
    return math.exp(45.27 * (math.log(p / 6.818) - (p - 6.818) / 6.818))


@skill
def bh_extinction_tracker(
    observation,
    memory,
    log_cut,
    key="log_bh_est",
    start_cells=900.0,
    counted_cells=10000.0,
    max_total_cells=800000.0,
    volume=15.0,
):
    """Update and return (log10 Bh estimate, cleared) for the current hour.

    The estimate starts at log10(start_cells), a worst-case inoculum, and each
    hour is advanced by (growth - dilution) / ln(10), with growth read from ph,
    panel_trehalose and panel_pyruvate and dilution from the sum of the three
    pump rates over the reactor volume.  When a fresh share sample is present
    (share_age == 0) the estimate is pulled down to a Poisson upper bound on
    the counted share, so share_bh == 0.0 bounds rather than zeroes the
    population, and is held at or above -1.0 while share_bh is still positive.
    cleared is True only when share_bh is exactly 0.0 and the estimate has
    fallen to log_cut or below.  memory must be the same dict every step.
    """
    if key not in memory:
        memory[key] = math.log10(max(1e-12, start_cells))
    else:
        tre = observation.get("panel_trehalose")
        pyr = observation.get("panel_pyruvate")
        tre = 0.0 if tre is None else float(tre)
        pyr = 0.0 if pyr is None else float(pyr)
        g_xa = 0.1928 * _phi_xa(observation["ph"]) * (
            tre / (0.2876 + tre) + pyr / (2.392 + pyr)
        )
        flow = (
            observation["pyruvate_pump"]
            + observation["glucose_pump"]
            + observation["trehalose_pump"]
        )
        memory[key] = max(
            -12.0, memory[key] + (g_xa - flow / volume) / math.log(10.0)
        )

    share_bh = observation.get("share_bh")
    if observation.get("share_age") == 0 and share_bh is not None:
        k = counted_cells * share_bh
        p_hi = (k + 5.5 + 3.3 * math.sqrt(k + 1.0)) / counted_cells
        memory[key] = min(memory[key], math.log10(p_hi * max_total_cells))
        if share_bh > 0.0:
            memory[key] = max(memory[key], -1.0)

    cleared = share_bh is not None and share_bh == 0.0 and memory[key] <= log_cut
    return memory[key], bool(cleared)
