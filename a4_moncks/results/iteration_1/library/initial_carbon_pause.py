from soft_control_loop.programs import skill


@skill
def initial_carbon_pause(ethanol, glucose, yeast, bacteria, gain, cap):
    """Hours to hold the feed off at the start so residual batch carbon is used first.

    The pause scales with the time that the biomass needs to consume what is left:
    ethanol per unit of yeast, plus a smaller term (weight 0.35) for glucose per unit
    of total biomass. Biomass is floored (yeast 0.35, total 0.6 gDW/L) so that thin
    cultures do not get very long pauses. Negative (noisy) samples count as zero.
    The result is clamped to [0, cap].
    """
    eth = max(0.0, float(ethanol))
    glu = max(0.0, float(glucose))
    pause = gain * (eth / max(yeast, 0.35) + 0.35 * glu / max(bacteria + yeast, 0.6))
    return max(0.0, min(cap, pause))
