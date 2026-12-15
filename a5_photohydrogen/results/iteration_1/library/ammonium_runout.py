"""Early sign, from the headspace, that the initial ammonium is used up."""

from soft_control_loop.programs import skill


@skill
def ammonium_runout(
    headspace_oxygen,
    headspace_hydrogen,
    hours_since_harvest,
    acetate,
    chlorophyll,
    memory,
    drop=0.68,
):
    """Return True once the initial algal bloom has run out of ammonium.

    Call it at every step of the startup phase. Once True it stays True.

    headspace_oxygen, headspace_hydrogen: the observables, kPa.
    hours_since_harvest: the observable. Only readings from 12 h on, and at 0,
        count, because the fresh gas still disturbs the earlier ones.
    acetate, chlorophyll: latest samples (mM, mg/L), None before the first.
    memory: the program's memory dict; the skill keeps its state there under
        keys that start with ammonium_runout_.
    drop: fraction of the oxygen peak below which the bloom counts as over.
    """
    if memory.get("ammonium_runout_done", False):
        return True
    if acetate is None or chlorophyll is None:
        return False
    if acetate < 3.0:
        memory["ammonium_runout_low_acetate"] = True
    if not memory.get("ammonium_runout_low_acetate", False):
        return False
    if not (hours_since_harvest >= 12.0 or hours_since_harvest == 0.0):
        return False

    peak = memory.get("ammonium_runout_o2_peak", 0.0)
    if headspace_oxygen > peak:
        peak = headspace_oxygen
    memory["ammonium_runout_o2_peak"] = peak

    if (
        chlorophyll > 26.0
        and peak > 4.0
        and headspace_oxygen < drop * peak
        and headspace_hydrogen > 0.11
    ):
        memory["ammonium_runout_done"] = True
        return True
    return False
