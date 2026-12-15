"""Fresh oxygen that is rich while acetate is built up and fades to almost none at the working pH."""

from soft_control_loop.programs import skill

POWER = 1.169   # shape of the fall with pH
FEED_GAIN, FEED_FREE = 0.2869, 0.1601   # atm per mL/d of feed, above this feed in mL/d
LIGHT_LEAN, LIGHT_FEED = 0.07312, 1.716   # per unit of light
BUILDING = -0.02222   # atm, added while the acetate pool is first built up


@skill
def fading_fresh_oxygen(ph_smooth, ph_goal, feed, light=0.0, building=False, lean=0.006916, rich=0.245,
                        start_ph=7.719):
    """Return fresh_gas_oxygen (atm) for the current step.

    Call it at every step after the initial algal bloom; it keeps no state.
    Clip the result to the limits of the action, 0 to 0.419 atm. Only the value
    set at the last step before a harvest is sure to fill the gas at that harvest.

    ph_smooth: averaged pH, for example with weight 0.4 on the new reading.
    ph_goal: pH that the glucose loop holds in the long run, about 6.75.
    feed: average of glucose_pump over about the last day, mL/d (weight of about
        0.23 per step).
    light: index of the light that the culture gets, -0.3 to 0.3; 0 when unknown.
        A bright culture makes more oxygen itself and gets less.
    building: True until the averaged pH has first come down to the setpoint.
    lean: oxygen at the setpoint with a usual feed, atm.
    rich: oxygen at start_ph and above, atm.
    start_ph: averaged pH from which on the oxygen no longer rises.
    """
    y = (ph_smooth - ph_goal) / (start_ph - ph_goal)
    y = min(1.0, max(0.0, y))
    low = max(0., lean - LIGHT_LEAN * light)
    oxygen = (low + (rich - low) * y ** POWER
              + FEED_GAIN * max(0., 1 - LIGHT_FEED * light) * max(0., feed - FEED_FREE))
    if building:
        oxygen += BUILDING
    return oxygen
