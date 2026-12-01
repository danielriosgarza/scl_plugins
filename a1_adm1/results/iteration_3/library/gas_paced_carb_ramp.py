from soft_control_loop.programs import skill


@skill
def gas_paced_carb_ramp(net_methane, sludge_rate, carb_cap, step, inflow_mean=84.0, sludge_gas=8.0, gas_per_carb=65.0):
    """Return the startup carbohydrate target (m3/d), paced by methane output.

    net_methane: net methane estimate this step (m3/d at atmospheric pressure,
        less the acid outflow penalty).
    sludge_rate: sludge feed rate applied (m3/d).
    carb_cap: startup carbohydrate rate that ends the ramp.
    step: carbohydrate step size; half of it is added as lead.
    inflow_mean: mean unobserved incoming sludge flow (m3/d).
    sludge_gas: methane expected per m3/d of total sludge flow.
    gas_per_carb: methane per m3/d of carbohydrate fed.

    Methane above what the sludge accounts for shows how much carbohydrate
    the methanogens already handle. Feeding that plus half a step lets the
    load grow with the biomass instead of overrunning it, which a fixed
    startup load does (collapse). The ramp is done when the result reaches
    carb_cap.
    """
    available = max(0.0, (net_methane - sludge_gas * (sludge_rate + inflow_mean)) / gas_per_carb)
    return min(carb_cap, available + step / 2)
