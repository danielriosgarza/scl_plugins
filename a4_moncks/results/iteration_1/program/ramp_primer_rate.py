from soft_control_loop.programs import skill


@skill
def ramp_primer_rate(pulse_step, rate):
    """Pump rate (L/h) for a pulse step under a 1-hour 3-step ramp primer.

    pulse_step counts 10-minute control steps from the start of the pulse (0 first).
    Steps 0-1 are capped at 0.03 L/h, steps 2-3 at 0.06 L/h and steps 4-5 at 0.10 L/h.
    From step 6 on, the desired main rate is returned unchanged. The slow start induces
    yeast's fast fermentative enzyme (e_y2) ahead of E. coli's slow one (e_b2), so more
    of the main burst goes to yeast. Experiments found this raised end-of-week yeast by
    4-9% at equal feed, while a 1.67 h ramp or a single low primer step was worse.
    """
    if pulse_step < 2:
        return min(rate, 0.03)
    if pulse_step < 4:
        return min(rate, 0.06)
    if pulse_step < 6:
        return min(rate, 0.10)
    return rate
