"""Plain stand-in: the latest lab inorganic carbon as it is."""

from soft_control_loop.programs import skill


@skill
def ic_settling_forecast(
    memory,
    ic_raw,
    vfa_total,
    fresh,
    carb_rate,
    sludge_rate,
    carb_day,
    sludge_day,
    win=6,
    stride=5,
    volume=3400.0,
    inflow_mean=84.0,
    vfa_free=0.45,
    ic_per_vfa=13.0,
    start_ic=140.0,
    start_sludge=85.0,
):
    """Return the latest lab inorganic carbon unchanged (start_ic before any)."""
    if ic_raw is not None:
        memory["ic_plain_last"] = ic_raw
    return memory.get("ic_plain_last", start_ic)
