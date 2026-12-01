"""Plain stand-in: the last lab acid reading as it is."""

from soft_control_loop.programs import skill


@skill
def lab_acid_nowcast(memory, carb_rate, sludge_rate, ch4_atm, lab_vfa, lab_age,
                     fresh_age=4, inflow_mean=84.0, volume=3400.0, dt=0.25,
                     start_vfa=0.24):
    """Return the lab total VFA unchanged (or start_vfa) and the nominal yield."""
    if lab_vfa is not None:
        return lab_vfa, 23.6
    return start_vfa, 23.6
