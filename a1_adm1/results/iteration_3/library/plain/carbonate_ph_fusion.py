"""Plain stand-in: the probe pH as it is."""

from soft_control_loop.programs import skill


@skill
def carbonate_ph_fusion(probe_ph, inorganic_carbon, p_co2, acid_shift=0.0,
                        ic_drop=0.0, pka1=6.280, kh_co2=27.1,
                        mm_per_cod=15.6, probe_weight=0.50):
    """Return the probe pH for both the fused and the safety pH."""
    return probe_ph, probe_ph
