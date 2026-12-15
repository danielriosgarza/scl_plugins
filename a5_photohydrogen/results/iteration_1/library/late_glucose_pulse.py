"""Daily pattern of glucose and fresh oxygen: oxygen-rich gas, most glucose 16 h after harvest."""

from soft_control_loop.programs import skill

PUMP = 2.4   # mL/d, the limit of the glucose pump
OXYGEN_LOW, OXYGEN_HIGH = 0.2, 0.419   # atm, limits of the fresh oxygen
FEED_SET, CHL_SET = 0.65295, 8.45862   # usual learned feed (mL/d) and chlorophyll (mg/L)

E0, E1 = 0.58712, 0.34099   # shares of the early glucose in parts 0 and 1; part 2 has what is left
L5 = 0.00474   # share of the late glucose in part 5; part 4 has the others
S0, S1, S2, S5 = 0.04329, 0.04462, 0.06314, 0.23557   # what these parts take of the late glucose beyond the pump
YOUNG_LATE, YOUNG_OXYGEN = 0.49474, 0.34797   # late share and fresh oxygen of a young culture

# per unit of gas
GAS_OX = 0.52782
GAS_E0, GAS_E2, GAS_LATE = -1.20649, 0.80589, 0.80797
GAS_S0, GAS_S2, GAS_S5 = -0.72143, 0.31544, 0.37883
# per mL/d of learned feed
FEED_OX = 0.08565
FEED_E0, FEED_E2, FEED_LATE = -0.3814, 0.41234, -0.01973
# per mg/L of chlorophyll
CHL_OX = 0.00333


def _clip(x, lo, hi):
    return min(hi, max(lo, x))


@skill
def late_glucose_pulse(feed, hours_since_harvest, gas=0.0, feed_slow=0.65295, chlorophyll=None, young=False,
                       glucose_late=0.66727, fresh_oxygen=0.37392):
    """Return (glucose_pump in mL/d, fresh_gas_oxygen in atm) for the current four-hour step.

    Call it at every step; it keeps no state. Apply any stop for low pH to the
    returned glucose_pump, and any slow reduction to feed.

    feed: glucose rate wanted as the mean of the day, mL/d. With a budget that is
        the sum of six four-hour settings, pass budget / 6. Where the pulse would
        go beyond the pump limit of 2.4 mL/d, only a part of the excess is moved
        to the other parts of the day, so a feedback loop should set feed.
    hours_since_harvest: the observable, 0 to 20.
    gas: how slowly the gas of this culture is exchanged, -0.15 to 0.15; 0 when
        unknown. Take it at each harvest as
        headspace_oxygen / (101.325 * fresh_gas_oxygen of the day before) - 0.133
        and smooth it with a weight of about 0.2 on the new value.
    feed_slow: slow average of the feed that the culture has learned to take,
        mL/d (weight of about 0.1 per step); the default is the usual value.
    chlorophyll: smoothed sample, mg/L, or None when unknown.
    young: True until a harvest has shown more than 0.4 kPa of hydrogen; more of
        the glucose then comes early.
    glucose_late: share of the day's glucose in the late pulse.
    fresh_oxygen: oxygen in the fresh gas for a usual culture, atm.
    """
    slot = int(round(hours_since_harvest / 4.0)) % 6
    beside = feed_slow - FEED_SET
    green = 0.0 if chlorophyll is None else chlorophyll - CHL_SET

    late = YOUNG_LATE if young else _clip(glucose_late + GAS_LATE * gas + FEED_LATE * beside, 0.0, 1.0)
    e0 = max(0.0, E0 + GAS_E0 * gas + FEED_E0 * beside)
    e2 = max(0.0, 1.0 - E0 - E1 + GAS_E2 * gas + FEED_E2 * beside)
    early = (e0, max(0.0, 1.0 - e0 - e2), e2, 0.0, 0.0, 0.0)
    evening = (0.0, 0.0, 0.0, 0.0, 1.0 - L5, L5)
    spill = (S0 + GAS_S0 * gas, S1, S2 + GAS_S2 * gas, 0.0, 0.0, S5 + GAS_S5 * gas)
    beyond = max(0.0, 6.0 * feed * late * evening[4] - PUMP)
    glucose = 6.0 * feed * ((1.0 - late) * early[slot] + late * evening[slot]) + beyond * max(0.0, spill[slot])

    oxygen = (YOUNG_OXYGEN if young else fresh_oxygen) + FEED_OX * beside + GAS_OX * gas + CHL_OX * green
    return _clip(glucose, 0.0, PUMP), _clip(oxygen, OXYGEN_LOW, OXYGEN_HIGH)
