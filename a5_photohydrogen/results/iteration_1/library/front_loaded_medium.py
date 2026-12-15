"""Daily pattern of the medium pump: fast for 12 h after the harvest, then slow."""

from soft_control_loop.programs import skill

PUMP = 150.0   # mL/d, the limit of the medium pump
FEED_SET, CHL_SET = 0.65295, 8.45862   # usual learned feed (mL/d) and chlorophyll (mg/L)
REST_4, LAST_REST = 4.11957, -17.28895   # mL/d added to medium_rest from hour 16 and from hour 20
YOUNG_MEDIUM = -13.10932   # mL/d before the trim by the chlorophyll
GAS_WASH, GAS_REST, GAS_M3 = -38.71764, 63.94722, -42.30874   # mL/d per unit of gas: first 12 h, later, and besides at hour 12
K_MEDIUM, FEED_WASH = 27.58545, -13.92958   # mL/d per mL/d of learned feed: all day, and besides in the first 12 h
K_CHL = 5.19603   # mL/d per mg/L of chlorophyll
TRIM_LO, TRIM_HI = -44.11766, 23.57307   # mL/d


def _clip(x, lo, hi):
    return min(hi, max(lo, x))


@skill
def front_loaded_medium(hours_since_harvest, chlorophyll=None, gas=0.0, feed_slow=0.65295, young=False,
                        medium_wash=132.20036, medium_rest=13.63676):
    """Return medium_pump (mL/d) for the current four-hour step.

    Call it at every step; it keeps no state.

    hours_since_harvest: the observable, 0 to 20.
    chlorophyll: chlorophyll sample smoothed over the days (weight of about 0.4 on
        the new sample), mg/L; None before the first sample. A thin culture is
        diluted less, a dense one more.
    gas: how slowly the gas of this culture is exchanged, -0.15 to 0.15; 0 when
        unknown. Take it at each harvest as
        headspace_oxygen / (101.325 * fresh_gas_oxygen of the day before) - 0.133
        and smooth it with a weight of about 0.2 on the new value.
    feed_slow: slow average of the glucose feed that the culture has learned to
        take, as a mean of the day in mL/d; the default is the usual value.
    young: True until a harvest has shown more than 0.4 kPa of hydrogen.
    medium_wash: rate in the first 12 h after the harvest, mL/d.
    medium_rest: rate in the second 12 h, mL/d.
    """
    slot = int(round(hours_since_harvest / 4.0)) % 6
    beside = feed_slow - FEED_SET
    if young:
        medium = YOUNG_MEDIUM
    elif slot < 3:
        medium = medium_wash + GAS_WASH * gas + (K_MEDIUM + FEED_WASH) * beside
    else:
        medium = medium_rest + GAS_REST * gas + K_MEDIUM * beside
        medium += (GAS_M3 * gas, REST_4, LAST_REST)[slot - 3]
    if chlorophyll is not None:
        medium += _clip(K_CHL * (chlorophyll - CHL_SET), TRIM_LO, TRIM_HI)
    return _clip(medium, 0.0, PUMP)
