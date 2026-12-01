from soft_control_loop.programs import skill


@skill
def gas_paced_carb_ramp(net_methane, sludge_rate, carb_cap, step, inflow_mean=84.0, sludge_gas=8.0, gas_per_carb=65.0):
    """Return the startup carbohydrate target: the cap at once, without pacing."""
    return carb_cap
