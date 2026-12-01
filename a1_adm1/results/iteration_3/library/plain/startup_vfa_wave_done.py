from soft_control_loop.programs import skill


@skill
def startup_vfa_wave_done(memory, vfa_total, new_lab, min_peak=0.6, drop=0.75):
    """Plain version: assume there is no startup wave to wait for."""
    return True
