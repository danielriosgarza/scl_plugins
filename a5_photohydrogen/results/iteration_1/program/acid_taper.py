"""Smooth reduction of glucose feeding as the culture nears its acid side."""

from soft_control_loop.programs import skill


@skill
def acid_taper(ph, memory, ph_guard=6.71, span=0.32):
    """Return (factor, severity) for the current pH reading.

    Call it exactly once per step, from the first step on, and multiply
    glucose_pump by factor. severity runs from 0 (no action) to 1 (feeding
    stopped); hold or unwind the integral of the feeding loop while it is
    above about 0.12.

    ph: the observable.
    memory: the program's memory dict; the skill keeps two pH averages in it
        under acid_taper_fast and acid_taper_slow.
    ph_guard: projected pH below which feeding is reduced.
    span: fall of pH below ph_guard at which feeding stops.
    """
    if "acid_taper_fast" not in memory:
        memory["acid_taper_fast"] = ph
        memory["acid_taper_slow"] = ph
    else:
        memory["acid_taper_fast"] = 0.35 * ph + 0.65 * memory["acid_taper_fast"]
        memory["acid_taper_slow"] = 0.15 * ph + 0.85 * memory["acid_taper_slow"]

    trend = memory["acid_taper_fast"] - memory["acid_taper_slow"]
    projected = memory["acid_taper_fast"] + 1.2 * min(0.0, trend)
    severity = 0.0
    if projected < ph_guard:
        severity = min(max((ph_guard - projected) / span, 0.0), 1.0)
    factor = (1.0 - severity) ** 1.6
    return factor, severity
