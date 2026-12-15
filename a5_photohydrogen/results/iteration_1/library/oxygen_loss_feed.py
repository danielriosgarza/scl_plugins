"""Glucose rate from the oxygen that the culture is seen to take up."""

from soft_control_loop.programs import skill


def _fraction(value):
    return min(1.0, max(0.0, value))


@skill
def oxygen_loss_feed(
    glucose_pump,
    ph,
    ph_smooth,
    headspace_oxygen,
    hours_since_harvest,
    chlorophyll,
    glucose,
    fresh_gas_o2,
    memory,
    weight=1.0,
    setpoint=6.515,
    past_shortage=1.0,
    light=0.0,
    ph_set=6.715,
    feed=0.147,
):
    """Return glucose_pump (mL/d), moved by weight towards the oxygen-led rate.

    Call it exactly once per step after the initial algal bloom, also with
    weight 0, so that it keeps learning the oxygen loss. Multiply the result
    by the factor of acid_taper.

    glucose_pump: rate that the caller's own loop asks for, mL/d.
    ph, headspace_oxygen, hours_since_harvest: the observables.
    ph_smooth: averaged pH, for example with weight 0.35 on the new reading.
    chlorophyll, glucose: latest samples, mg/L and mM.
    fresh_gas_o2: fresh_gas_oxygen that was set at the last step before the
        latest harvest and so filled the headspace, atm.
    memory: the program's memory dict; the learned fraction is kept under
        oxygen_loss_feed_fraction.
    weight: 0 to 1, how far to replace glucose_pump. Use 1 while acetate is
        below about 2.7 mM and fade to 0 at about 5.5 mM.
    setpoint: pH that the glucose loop aims at now, about 6.5 during the
        build-up.
    past_shortage: 1 - acetate / 6 mM, from 0 to 1, at the harvest before the
        latest one. A lasting shortage permits the full oxygen-led rate
        while pH is still high.
    light: index of the light that the alga gets, -0.5 to 0.5; 0 when unknown.
        Highest headspace_oxygen without oxygen in the fresh gas / 12 kPa
        - 0.5, limited to that range, is one measure.
    ph_set: pH held once the acetate pool is full.
    feed: usual glucose rate with a full acetate pool, mL/d.
    """
    key = "oxygen_loss_feed_fraction"
    hour = hours_since_harvest

    # Fraction lost per four hours, from several hours of decay.
    initial = 101.325 * fresh_gas_o2
    if hour >= 8 and initial > 0.0 and headspace_oxygen > 0.4 and ph < 7.6:
        used = 1.0 - (headspace_oxygen / initial) ** (4.0 / hour)
        if used > 0.20:
            memory[key] = 0.6 * memory.get(key, 0.33) + 0.4 * used
    if weight <= 0.0 or chlorophyll is None:
        return glucose_pump
    if glucose is None:
        glucose = 0.0

    # At hour zero the sensor still sees the outgoing gas.
    available = initial if hour == 0 else headspace_oxygen
    oxygen_loss = available * memory.get(key, 0.33)
    bloom = _fraction(3.0 * light + 0.75)
    timing = 1.0 - hour / 10.0

    # Weights of three pH bands: after the bloom, falling pH, near the setpoint.
    error = ph_smooth - ph_set
    high = _fraction((error - 0.78) / 0.37)
    mid = (1.0 - high) * _fraction((error + 0.065) / 0.55)
    low = 1.0 - high - mid

    # A kPa lost from the gas supplies about 0.22 mM oxygen. At 2.8
    # oxygen per glucose this supports 0.095 mL/d over four hours.
    # The alga's own oxygen supports about 0.25 mL/d more.
    activity = 1.0 / (1.0 + 10 ** (3.0 * (6.49 - ph)))
    own = (1.0 + 0.45 * light) * activity
    capacity = 0.25 * own + 0.095 * oxygen_loss
    alkaline = _fraction((ph_smooth - ph_set) / 0.8)
    capacity *= (1.0 + 0.15 * alkaline) * (1.0 + 0.04 * timing)
    capacity *= 1.0 - 0.2 * _fraction((glucose - 0.02) / 0.06)
    capacity += 0.05 * (setpoint + 0.07 - ph_smooth) * (1.0 - alkaline)

    # Reserve some oxygen for thin cultures until pH starts falling.
    dense = _fraction((chlorophyll - 24.0 - 4.0 * light) / 7.0)
    loading = max(past_shortage * dense, _fraction((7.95 - ph_smooth) / 0.28))
    loading += (1.0 - loading) * (0.04 + 0.21 * bloom)
    gentle = feed * (2.5 - hour / 20.0)
    rate = gentle * (1.0 - loading) + capacity * loading

    # Feed later in the day when growth is slow. As pH drops, follow the
    # rate of transfer from the fresh gas more closely.
    early = 0.65 + 0.42 * bloom
    late = 1.4 - 0.3 * bloom
    ratio = early if hour < 8 else late if hour >= 16 else 0.83
    growth = ratio * (0.83 + 0.15 * light) * (1.09 - 0.21 * timing)
    growth *= 1.0 + bloom * (0.23 * light - 0.03)
    falling = 0.935 + 0.04 * timing
    holding = 1.0 + 0.03 * light + 0.04 * timing - 0.11 * (ph_smooth - 6.59)
    rate *= high * growth + mid * falling + low * holding
    rate = rate * _fraction(1.0 + ph - setpoint)
    return glucose_pump + weight * (rate - glucose_pump)
