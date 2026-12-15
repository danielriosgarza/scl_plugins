"""Glucose during the initial algal bloom, led by the oxygen in the headspace."""

from soft_control_loop.programs import skill


@skill
def bloom_oxygen_feed(ph_smooth, headspace_oxygen, acetate, slope=0.0544,
                      oxygen_zero=1.5, oxygen_min=1.87, oxygen_span=7.0,
                      ph_min=7.80):
    """Return glucose_pump (mL/d) for the current step of the initial bloom.

    Call it at every step from the start until the bloom is over, then hand
    over to the main glucose loop. It keeps no state.

    In the tests of the program that it comes from, both a lower and a higher
    startup feed lost hydrogen: with less glucose the alga ran out of
    inorganic carbon for days, and with more glucose and oxygen the bacteria
    grew at the expense of chlorophyll.

    ph_smooth: smoothed pH, for example an average with weight 0.35 on the new
        reading.
    headspace_oxygen: the observable, kPa. Keep the fresh gas lean, about
        0.034 atm, during the bloom, so that the reading shows the oxygen of
        the alga. Richer gas at the end of the bloom only takes the feed to
        its limit.
    acetate: latest sample, mM; None before the first sample, which gives no
        feed, because the oxygen is then still that of the initial air.
    slope: glucose rate per kPa of oxygen above oxygen_zero, mL/d per kPa.
    oxygen_zero: oxygen at which the proportional feed would be zero, kPa.
    oxygen_min: oxygen at or below which nothing is fed, kPa.
    oxygen_span: oxygen above oxygen_zero from which on the feed no longer
        rises, kPa. The highest feed is slope * oxygen_span.
    ph_min: smoothed pH at or below which nothing is fed. A bloom that has
        used its acetate is near pH 8.
    """
    if acetate is None:
        return 0.0
    if ph_smooth > ph_min and headspace_oxygen > oxygen_min:
        rate = slope * (headspace_oxygen - oxygen_zero)
        return min(max(rate, 0.0), oxygen_span * slope)
    return 0.0
