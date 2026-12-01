from soft_control_loop.programs import skill


@skill
def sludge_buffer_estimate(memory, ic, vfa_total, new_lab, sludge_rate, carb_rate, inflow_mean=84.0, volume=3400.0, dt=0.25, ic_per_vfa=13.5, n_uptake=115.0):
    """Plain version: assume every sludge has the nominal buffer."""
    return 0.0
