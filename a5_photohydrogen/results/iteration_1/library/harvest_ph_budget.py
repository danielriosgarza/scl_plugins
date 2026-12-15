"""Daily glucose budget from the pH around harvest."""

from soft_control_loop.programs import skill

TRIS_PKA = 8.06
MAX_BUDGET = 2.4


@skill
def harvest_ph_budget(ph, hours_since_harvest, memory, target_ph=6.71,
                      start_ph=7.73, full_rate=1.68, gain=2.0, integral=0.38,
                      max_step=0.05, stop_ph=6.4895):
    """Return the glucose budget of the current day.

    The budget is the sum of the six four-hour glucose_pump settings (mL/d)
    between two harvests. Divide it by 6 for an even feed. It changes only
    when hours_since_harvest is 0 and is held in between.

    Call it exactly once per step, from the first step on.

    ph, hours_since_harvest: the observables. The last four pH readings,
        ending at harvest, are averaged, because one reading has a noise
        of about 0.05.
    memory: the program's memory dict; the skill keeps its state there under
        keys that start with harvest_ph_budget_.
    target_ph: harvest pH to hold once the startup is over.
    start_ph: feeding starts after two successive harvest averages at or above
        this pH, that is, once the alga has used the initial acetate. The
        feedback loop takes over when the average falls below it again.
    full_rate: scale of the startup budget before the correction for the
        buffer at the highest pH seen. Twice the corrected value limits the
        budget for the whole run.
    gain: proportional response, budget per pH unit.
    integral: integral response per day, budget per pH unit. It is frozen
        while the budget is at a limit.
    max_step: largest positive pH error that the integral counts per day.
        Negative errors count in full, so the feed falls faster than it rises.
    stop_ph: averaged pH at or below which the day gets no glucose.
    """
    key = "harvest_ph_budget_"
    readings = memory.setdefault(key + "recent", [])
    readings.append(ph)
    if len(readings) > 4:
        readings.pop(0)
    if hours_since_harvest != 0:
        return memory.get(key + "budget", 0.0)

    level = sum(readings) / len(readings)
    memory[key + "budget"] = _plan(level, memory, key, target_ph, start_ph,
                                   full_rate, gain, integral, max_step,
                                   stop_ph)
    return memory[key + "budget"]


def _plan(ph, memory, key, target_ph, start_ph, full_rate, gain, integral,
          max_step, stop_ph):
    previous = memory.get(key + "previous", 0.0)
    memory[key + "previous"] = ph
    if min(previous, ph) >= start_ph:
        memory[key + "ready"] = True
    if not memory.get(key + "ready"):
        return 0.0

    # A higher pH peak shows more capacity to take up acid. Scale by the
    # unprotonated fraction of the Tris buffer at the peak.
    peak = max(ph, memory.get(key + "peak", ph))
    memory[key + "peak"] = peak
    peak_factor = 1 + 10 ** (TRIS_PKA - peak)
    initial = full_rate / peak_factor
    limit = min(MAX_BUDGET, 2 * initial)
    if ph < start_ph:
        memory[key + "tracking"] = True
    if not memory.get(key + "tracking"):
        # Ramp up as the buffer is used, up to the limit.
        remaining = peak_factor / (1 + 10 ** (TRIS_PKA - ph))
        return min(limit, initial / remaining)

    error = ph - target_ph
    base = memory.get(key + "base", initial)
    rate = base + gain * error
    if 0.0 < rate < limit:
        base += integral * min(error, max_step)
        memory[key + "base"] = min(MAX_BUDGET, max(0.0, base))
    if ph <= stop_ph:
        return 0.0
    return min(limit, max(0.0, rate))
