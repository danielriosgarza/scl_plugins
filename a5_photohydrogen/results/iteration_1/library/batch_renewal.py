"""Renewal of an ageing dense culture by one large burst of medium after an oxygen-rich harvest."""

from soft_control_loop.programs import skill

PUMP = 150.0   # mL/d, rate of the burst
EMA, FADE = 0.3, 0.005329   # weight of a new harvest, and daily fading of the recent best
CALM_LOW, CALM_HIGH = -0.09747, 0.0199   # pH offsets between which a harvest is judged
CHLOROPHYLL_SHARE = 0.9234   # share of the best chlorophyll that counts as age, times share
RISING = 1.069   # hydrogen still rises while a harvest beats the last one by this factor
WINDOW_LOW, WINDOW_HIGH = 0.01621, 0.1764   # pH offsets at which a burst may be prepared
GLUCOSE_HELD = 0.02317   # share of the glucose given while it is held back
GLUCOSE_PH = 1.464   # mL/d per pH unit
LIGHT_ACETATE, LIGHT_BURST, LIGHT_OXYGEN, LIGHT_GLUCOSE = 0.9279, 0.2587, -0.8634, -0.1431
GAS_OXYGEN = -0.4478


def _clip(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


@skill
def batch_renewal(hours_since_harvest, headspace_hydrogen, ph_smooth, ph_goal, acetate, chlorophyll, memory,
                  steady=True, light=0.0, gas=0.0, share=0.9992, burst=45.4, fresh_oxygen=0.3156,
                  glucose_level=0.4926, hold=3.136, acetate_ready=5.181, ph_lift=0.01808):
    """Return (phase, medium_pump, glucose_pump, fresh_gas_oxygen) for the current four-hour step.

    Each of the last three is None when the caller's own value applies, and
    otherwise replaces it (mL/d, mL/d, atm). Multiply the returned
    glucose_pump by any reduction for low pH, such as that of acid_taper.

    Call it exactly once per step, from the end of the initial algal bloom on,
    after the new daily sample has been read.

    phase is one of
        none     the caller's own loop runs alone.
        prepare  the culture is old. Raise the pH setpoint of the glucose loop by
                 ph_lift; pass ph_goal without that rise.
        ready    the oxygen for the next harvest has been set.
        burst, regrow  the day of the burst. Hold the integral of the glucose loop.
        settle   the days after it. Limit glucose to about 0.4 of the usual
                 ceiling until the phase is none again.

    hours_since_harvest, headspace_hydrogen: the observables.
    ph_smooth: averaged pH, for example with weight 0.4 on the new reading.
    ph_goal: pH setpoint of the caller's glucose loop, about 6.75. A burst into
        a pH that slides towards 6.4 can lose the culture, so it starts only
        with pH near or above this value.
    acetate: latest sample, mM.
    chlorophyll: sample smoothed over the days (weight about 0.4), mg/L.
    memory: the program's memory dict; the state is kept under batch_renewal.
    steady: False while the acetate pool is still being built up for the first
        time; no renewal starts then.
    light: index of the light that the culture gets, -0.3 to 0.3; 0 when unknown.
        Harvest hydrogen / 3.4 kPa - 1 at the recent best is one measure.
    gas: index of the gas transfer, -0.4 to 0.4, above 0 for fast exchange; 0
        when unknown. Measure it 4 or 8 h after a harvest with rich fresh gas
        as ln(101.325 * fresh_gas_oxygen / headspace_oxygen) / (steps since the
        harvest) / 0.39 - 1, not on the day of a burst, and smooth it. Fast
        exchange needs less oxygen before a burst.
    share: share of the best recent hydrogen below which the culture is old.
    burst: medium per renewal, mL. 70 loses much hydrogen, 100 loses cultures.
    fresh_oxygen: oxygen of the fresh gas at the harvest before the burst, atm.
        With 0.1 some cultures are lost.
    glucose_level: glucose rate after the hold with pH at ph_goal, mL/d.
    hold: four-hour steps after the harvest for which glucose is held back.
    acetate_ready: acetate needed before the next renewal, mM.
    ph_lift: rise of the setpoint that the caller applies in prepare.
    """
    s = memory.setdefault("batch_renewal", {"phase": "none", "left": 0.0, "h2": None, "last": None,
                                            "best": 0.0, "chl_best": 0.0})
    slot = int(round(hours_since_harvest / 4.0)) % 6
    offset = ph_smooth - ph_goal
    if slot == 0:
        fed = acetate > acetate_ready * (1 + LIGHT_ACETATE * light)
        _harvest(s, headspace_hydrogen, offset, fed, chlorophyll, steady, light, share, burst)

    medium = glucose = oxygen = None
    # The window opens below the pH that prepare aims at, so that it cannot lock.
    if s["phase"] == "prepare" and slot == 5 and min(WINDOW_LOW, ph_lift - .02) < offset < WINDOW_HIGH:
        s["phase"] = "ready"
        oxygen = fresh_oxygen * (1 + LIGHT_OXYGEN * light + GAS_OXYGEN * gas)
    if s["phase"] in ("burst", "regrow"):
        give = _clip(slot + 1 - hold, 0., 1.)
        glucose = ((GLUCOSE_HELD + (1 - GLUCOSE_HELD) * give)
                   * _clip(glucose_level + GLUCOSE_PH * offset, 0., 1.5) * (1 + LIGHT_GLUCOSE * light))
        if s["left"] > 0:
            medium = min(PUMP, s["left"] * 6)
            s["left"] -= medium / 6
            if s["left"] < 1e-6:
                s["left"] = 0.0
        if s["left"] <= 0:
            s["phase"] = "regrow"
    return s["phase"], medium, glucose, oxygen


def _harvest(s, h, offset, fed, chlorophyll, steady, light, share, burst):
    if s["phase"] == "regrow":
        # The day of a burst tells nothing of age.
        s["phase"] = "settle"
        s["h2"] = None
        s["last"] = None
        return
    if s["phase"] == "ready":
        s["phase"] = "burst"
        s["left"] = burst * (1 + LIGHT_BURST * light)
        return
    if s["phase"] == "burst":
        return
    s["h2"] = h if s["h2"] is None else s["h2"] + EMA * (h - s["h2"])
    calm = CALM_LOW < offset < CALM_HIGH
    if steady and calm:
        s["best"] = max(s["h2"], s["best"] * (1 - FADE))
        s["chl_best"] = max(chlorophyll, s["chl_best"] * (1 - FADE))
    if s["phase"] == "settle" and calm and s["last"] is not None and h < RISING * s["last"] and fed:
        s["phase"] = "none"
    s["last"] = h
    if s["phase"] == "none" and steady and calm and fed:
        if s["h2"] < share * s["best"] or chlorophyll < share * CHLOROPHYLL_SHARE * s["chl_best"]:
            s["phase"] = "prepare"
