"""Learn a nominal exchange size by comparing whole cycles.

The cycle mean includes the exchange and its recovery. The declining
production test has its own peak and excludes the exchange harvest.
Estimate illumination from paired gas readings and the first acetate
depletion. Use partial yields and residual oxygen to correct the pH
loop, including the return to feeding after an exchange.
"""
import math
from statistics import mean
from acid_taper import acid_taper
from ammonium_runout import ammonium_runout
from batch_renewal import batch_renewal
from fading_fresh_oxygen import fading_fresh_oxygen
from bloom_oxygen_feed import bloom_oxygen_feed
from acetate_led_setpoint import acetate_led_setpoint
from oxygen_loss_feed import oxygen_loss_feed
from early_light_index import early_light_index

TUNED = {
    "burst": 46.8,
    "share": 0.996,
    "step": 1.0,
    "shrink": 0.55,
    "smooth": 0.86,
    "o_re": 0.316,
    "o_lo": 0.011,
    "ph_set": 6.753,
    "kp": 0.6179,
    "chl_floor": 30.0,
}
RANGES = {
    "burst": [25.0, 65.0],
    "share": [0.65, 1.0],
    "step": [0.0, 10.0],
    "shrink": [0.0, 1.0],
    "smooth": [0.05, 1.0],
    "o_re": [0.0, 0.419],
    "o_lo": [0.0, 0.1],
    "ph_set": [6.5, 7.0],
    "kp": [0.0, 2.0],
    "chl_floor": [20.0, 40.0],
}
# The ten strategy settings above are searched. The phase regressions
# and sensor calibrations below are fitted to feedback trajectories.
FIXED = {
    "gb": 0.4926,
    "hold": 3.06,
    "ac_s": 3.95,
    "dpr": 0.01808,
    "ps_a": 0.005023,
    "a_p": 5.326,
    "pd": 0.03918,
    "ki": 0.1512,
    "i0": 0.338,
    "b_gain": 0.1485,
    "b_off": 2.818,
    "b_cap": 0.6,
    "b_ph": 8.044,
    "tg": 0.3826,
    "sip": 1.3,
    "sip0": 0.03473,
    "gthr": 0.09876,
    "gk": 0.02273,
    "kpr": 0.7408,
    "ir": 0.3552,
    "al": 0.4123,
    "l_ps": 0.08502,
    "f_n": 4.367,
    "i_up": 0.07206,
    "pd2": 0.01319,
    "cr": 0.7236,
    "cr_l": 1.081,
    "b_w": 0.051,
    "dps": 0.002312,
    "kps": 0.6002,
    "ka": 0.01437,
    "a_r": 3.615,
    "i_b": 0.2663,
    "g_ref": 0.39,
    "al_g": 0.3,
}


PROFILE = (1.584, 1.144, 1.055, 0.8638, 0.9213, 0.9213)


def _clip(x, low, high):
    return min(high, max(low, x))


def _start_cycle(m):
    """Choose one nominal exchange size, then keep it throughout the trial."""
    if m["cycling"]:
        if m["unsafe"]:
            # The restored size must produce a clean reference of its own.
            m["size"] = m["good_size"]
            m["previous"] = None
        else:
            score = m["cycle_mean"]
            if m["previous"] is not None and score < m["previous"]:
                m["delta"] *= -TUNED["shrink"]
            m["previous"] = score
            m["good_size"] = m["size"]
            low, high = RANGES["burst"]
            if not low <= m["size"] + m["delta"] <= high:
                m["delta"] *= -TUNED["shrink"]
            m["size"] = _clip(m["size"] + m["delta"], low, high)
    m.update(smooth_h=None, harvests=[], peak=0., cycle_mean=None, cycling=True, unsafe=False)


def _recovery(m, hydrogen):
    # Empirical index of the reserve. Use measured output as a proxy
    # for carbon gain, and correct for washout and growth on renewal.
    r = m["reserve"]
    if m["renewal"] == "regrow":
        r = r * math.exp(-0.01 * m["volume"])
        r += 1.14 * hydrogen - .40 * m["volume"]
    elif not m["ramp"]:
        r += hydrogen * (1.14 + 0.6 * _clip((85. - r) / 55., 0., 1.))
    m["reserve"] = _clip(r, 18., 135.)
    m["volume"] = 0.


def _monitor(o, m, slot):
    # Include the last pre-exchange reading when judging the old cycle.
    outside = not 6.44 <= m["e"] <= 7.12 or m["chl_s"] < TUNED["chl_floor"]
    if m["cycling"] and outside:
        m["unsafe"] = True
    if slot == 0:
        h = o["headspace_hydrogen"]
        _recovery(m, h)
        if m["cycling"]:
            # Include both the high exchange yield and the recovery cost.
            m["harvests"] = (m["harvests"] + [h])[-48:]
            m["cycle_mean"] = mean(m["harvests"])
        if m["renewal"] == "ready":
            _start_cycle(m)
            m["unsafe"] = outside
        elif not m["ramp"] and m["renewal"] != "regrow":
            # Compare ordinary production to its own peak. The exchange
            # spike is already part of cycle_mean and distorts this test.
            if m["smooth_h"] is None:
                m["smooth_h"] = h
            m["smooth_h"] += TUNED["smooth"] * (h - m["smooth_h"])
            m["peak"] = max(m["peak"], m["smooth_h"])
    recovery = 1.38
    if m["cycling"]:
        recovery += .058 * m["gas"] + .515 * m["light"]
    return (not m["ramp"] and m["smooth_h"] is not None
            and m["reserve"] >= recovery * m["size"]
            and m["smooth_h"] <= TUNED["share"] * m["peak"])


def _indices(o, m, slot):
    if m["bloom"]:
        m["top"] = max(m["top"], m["e"])

    # Oxygen loss following a known charge estimates gas transfer.
    if slot == 0:
        m["ox0"] = o["fresh_gas_oxygen"] * 101.325
    elif (slot in (1, 2) and not m["bloom"] and m["ox0"] > 8.
          and m["renewal"] not in ("burst", "regrow")):
        loss = math.log(m["ox0"] / max(o["headspace_oxygen"], .3)) / slot
        index = _clip(loss / FIXED["g_ref"] - 1., -.4, .4)
        m["gas"] += FIXED["al_g"] * (index - m["gas"])


def _sample(o, m):
    if o["sample_age"] == 6 and o["chlorophyll"] is not None:
        old = m["chl"]
        # The first lab reading describes the inoculum. The skill pairs
        # the gases that accompany it with the delayed, depleted sample
        # to estimate the light.
        m["solar"] = early_light_index(o["chlorophyll"], o["acetate_sample"],
                                       o["headspace_oxygen"], o["headspace_hydrogen"], m)
        m["chl"] = o["chlorophyll"]
        m["ac"] = o["acetate_sample"]
        m["glu"] += .6 * (o["glucose_sample"] - m["glu"])
        if m["chl_s"] is None:
            m["chl_s"] = m["chl"]
        m["chl_s"] += .4 * (m["chl"] - m["chl_s"])
        if m["ac"] < 3.0:
            m["low"] = True
        if old is not None and m["low"] and m["chl"] > 25 and m["chl"] - old < 2.5:
            m["bloom"] = False
        if m["e"] < 7.5 and m["ac"] < 10 and m["chl"] > 22:
            m["bloom"] = False
    if m["bloom"] and m["ac"] is not None:
        exhausted = ammonium_runout(o["headspace_oxygen"], o["headspace_hydrogen"],
                                    o["hours_since_harvest"], m["ac"], m["chl"], m)
        # Combine the pH drop and signs of oxygen consumption with
        # the glucose already delivered. A dense sample and a strong
        # pulse can justify handing over to the ramp before pH falls.
        score = (m["top"] - m["e"] + .0073 * (m["chl"] - 32.)
                 + .503 * m.get("solar", 0.) + .636 * (m["dose"] - 2.)
                 + .0167 * (o["headspace_oxygen"] - 38.)
                 - .044 * o["headspace_hydrogen"])
        if exhausted or (m["low"] and score > .486):
            m["bloom"] = False


def _bloom(o, m, slot):
    """Use a single pulse before switching to oxygen-led feeding."""
    oxygen = o["headspace_oxygen"]
    if m["ac"] is None:
        return 0., 0.
    if m["ac"] > 10:
        # The sample still shows the initial medium. Give the pulse
        # only at refill, then hold while the gas recovers.
        return (2.4 if slot == 0 else 0.), .24

    light = m.get("solar", 0.)
    density = m["chl"] - 32.
    g = bloom_oxygen_feed(m["e"], oxygen, m["ac"],
                          slope=FIXED["b_gain"], oxygen_zero=FIXED["b_off"],
                          oxygen_span=FIXED["b_cap"] / FIXED["b_gain"],
                          ph_min=FIXED["b_ph"] - FIXED["b_w"])
    g *= _clip(.5 + (m["e"] - FIXED["b_ph"]) / FIXED["b_w"], 0., 1.)
    if m["low"]:
        g = max(g, .04 + .4 * max(0., m["chl"] / 30. - 1.))
    g += .016 * density + .189 * light + 1.04 * (o["ph"] - m["e"])
    g += .113 * (m["dose"] - 2.4) - .0021 * (oxygen - 35.)
    g -= (.297, .532, .562, .194, .512, .552)[slot]
    ox = .394 + .18 * light + .0012 * (oxygen - 35.) + .006 * density
    return g, ox


def _renew(o, m, slot, goal):
    light, gas = m["light"], m["gas"]
    before = m["renewal"]
    falling = _monitor(o, m, slot)
    # Keep the learned size as the reference, with a calibration for
    # weaker light or faster gas loss. The skill applies its own limits
    # on pH and acetate once the cycle's decline test fires.
    exchange = _clip(m["size"] + 10.57 * (light - .05) - 1.24 * gas, *RANGES["burst"])
    # After the decline test, allow the charge at a slightly lower
    # pH to avoid waiting through another unproductive harvest.
    # The skill compares against a best that includes the current
    # value. Its share just above one leaves the decline decision to
    # steady=falling, which uses the tunable share of this cycle's peak.
    exchange_goal = goal - (.094 if before == "prepare" else .001)
    m["renewal"], med, g, ox = batch_renewal(
        o["hours_since_harvest"], o["headspace_hydrogen"], m["e"], exchange_goal,
        m["ac"], m["chl_s"], m, steady=falling, light=light, gas=gas,
        share=1.01, burst=exchange,
        fresh_oxygen=TUNED["o_re"] * (1. + 0.49 * light - 0.12 * gas),
        glucose_level=FIXED["gb"], hold=FIXED["hold"],
        acetate_ready=FIXED["ac_s"], ph_lift=FIXED["dpr"])

    if slot == 0 and before == "regrow":
        m["integ"] = max(m["integ"], FIXED["i_b"])
    return med, g, ox


def _lean_glucose(o, m, slot, goal, target, light, severity):
    e = m["e"]
    err = e - target
    settling = m["renewal"] == "settle"
    if m["ramp"]:
        cap = FIXED["cr"] * (1 + FIXED["cr_l"] * light)
        raw = FIXED["ir"] + FIXED["kpr"] * err
    else:
        cap = .35 if settling else .8
        raw = m["integ"] + (FIXED["kps"] if settling else TUNED["kp"]) * err
        if settling:
            raw += FIXED["ka"] * max(0., FIXED["a_r"] - m["ac"])
        if m["renewal"] not in ("burst", "regrow"):
            if severity >= .12:
                m["integ"] = max(0., m["integ"] - .004 * severity)
            elif raw < cap or err < 0:
                correction = FIXED["ki"] / 6 * _clip(err, -.2, FIXED["i_up"])
                m["integ"] = _clip(m["integ"] + correction, 0., 1.)

    g = _clip(raw, 0., cap)
    g *= 1 / (1 + FIXED["gk"] * max(0., m["glu"] - FIXED["gthr"]) / .1)
    g *= PROFILE[slot] / (sum(PROFILE) / 6)
    return oxygen_loss_feed(
        g, o["ph"], e, o["headspace_oxygen"], o["hours_since_harvest"],
        m["chl"], m["glu"], m["ox0"] / 101.325, m,
        weight=.12 if m["ramp"] else 0., light=light, ph_set=goal)


def _pace(o, slot):
    # At zero the sensor still reads the complete outgoing harvest.
    return o["headspace_hydrogen"] * 6 / (slot or 6)


def _build_up(o, m, slot, goal, light, g, ox):
    """Use oxygen during the ramp, then follow the rising hydrogen signal."""
    # Use the known refill at zero. The oxygen reading is still
    # from the outgoing gas until the next observation.
    if m["ramp"]:
        oxygen = m["ox0"] if slot == 0 else o["headspace_oxygen"]
        trend = _clip(o["ph"] - m["e"], -.2, .2)
        g += .01356 * oxygen + .312 * m["gas"] - .081 + .034 * (m["dose"] - 2.4)
        g += .415 * trend - .027 * (m["e"] - goal) + .009 * (slot - 2.5)
        ox += .063 + .12 * light + .04 * (m["e"] - goal) - .284 * (m["feed"] - .5)
        ox += .123 * m.get("solar", 0.) - .038 * m["gas"]
    else:
        pace = _pace(o, slot)
        excess = _clip(pace - (m["smooth_h"] or pace), -1., 1.)
        g += .020 + .0085 * excess + .142 * (m["feed"] - .24)
        g -= .030 * m["gas"] + .03 * (m["e"] - goal)
        if m["renewal"] == "ready":
            ox += .0416 + .0015 * (m["chl_s"] - 37.) - .0173 * (m["ac"] - 6.)
            ox += .021 * m.get("solar", 0.) - .016 * m["gas"]
        else:
            ox += .003 + .029 * (m["e"] - goal) - .183 * (m["feed"] - .24)
            ox += .05 * light - .023 * excess - .0105 * (m["ac"] - 4.)
            ox += .015 * m.get("solar", 0.) - .017 * m["gas"]
    return g, ox


def _adjust_production(o, m, slot, goal, light, g, ox):
    """Correct the pH loop with output so far in the harvest interval."""
    gas = m["gas"]
    err = m["e"] - goal
    feed = m["feed"] - .2
    acetate = m["ac"] - 6.
    unused = m["glu"] - .07
    density = m["chl_s"] - 33.
    reserve = (m["reserve"] - 60.) / 20.
    pace = _pace(o, slot)
    excess = pace - 3.5 * (1. + light)
    if m["renewal"] in ("burst", "regrow"):
        # A slow start after a rich refill indicates oxygen inhibition.
        # Use the actual oxygen and the first partial yield to adjust
        # the release of the glucose hold and the next gas charge.
        if slot == 1:
            m["first_pace"] = excess
        if slot == 2:
            g -= .016 + .026 * light + .022 * gas + .009 * excess
        if slot >= 3:
            g += .018 * light - .067 * gas - .16 * (slot - 4)
            g += .89 * (m["integ"] - .19) - .425 * err + .016
            g += .005 * (_clip(o["headspace_oxygen"], 0., 35.) - 10.)
            g += (.06, -.019, .091)[slot - 3] - .005 * m["first_pace"]
            g += .006 * reserve - .012 * acetate + .36 * unused
            ox += .167 * err - .032 * gas + .023 * light - .007
            ox += .019 * reserve + .011 * acetate - .06 * unused - .005 * m["first_pace"]
        return g, ox

    settling = m["renewal"] == "settle"
    trend = _clip(o["ph"] - m["e"], -.1, .1)
    h = _clip(pace - 3.6 * (.95 + light), -1., 1.)
    if settling:
        g += .12 * (light - .05) - .032 * gas + .045 * _clip(excess + .08, -1.5, 1.5)
    else:
        g += .115 * (light - .05) - .020 * gas - .008 + .061 * h
    g += TUNED["kp"] * .44 * trend
    g += .022 * (slot - 2.5) + .032 * (slot == 0)
    g -= .016 * acetate
    if m["renewal"] == "ready":
        g += .108 + .039 * gas - .075 * light + .26 * err + .01 * acetate
        g += .015 * excess - .047 * reserve + .28 * feed + .50 * unused - .005 * density
        ox += .035 * gas - .024 * light - .238 * unused - .002
        ox += .106 * err + .0033 * density - .009 * reserve - .06 * feed
    else:
        g += .003 - .004 * light - .011 * gas + .014 * err + .007 * acetate
        g -= .007 * h + .24 * feed + .007 * settling + .017 * reserve + .10 * unused
        g += (.007, 0., .002, .016, .002, -.014)[slot]
        ox += .012 * light - .017 * gas - .001 + .106 * err - .105 * feed
        ox += .0015 * acetate + .003 * h + .0043 * settling
        ox += .0035 * reserve - .001 * density + .06 * unused
    return g, ox


def act(observation, memory):
    o, m = observation, memory
    ph = o["ph"]
    slot = int(round(o["hours_since_harvest"] / 4.0)) % 6
    if not m:
        m.update(reserve=18., volume=0., size=TUNED["burst"], good_size=TUNED["burst"],
                 delta=-TUNED["step"], peak=0., smooth_h=None, previous=None,
                 cycling=False, unsafe=False, harvests=[], cycle_mean=None,
                 e=ph, bloom=True, low=False, chl=None, chl_s=None, ac=None, glu=0.,
                 integ=FIXED["i0"], renewal="none", ramp=True,
                 feed=0., dose=0., top=0., light=0., gas=0.)
    m["e"] += FIXED["al"] * (ph - m["e"])
    _indices(o, m, slot)
    _sample(o, m)
    solar = m.get("solar", 0.)
    # Calibrate the light input separately for the ramp and production.
    m["light"] = .099 + .718 * solar if m["ramp"] else .917 * solar - .041
    light = m["light"]
    base = (TUNED["ph_set"] - FIXED["l_ps"] * light
            - FIXED["pd2"] * _clip((m["feed"] - .15) / .15, 0., 1.))
    goal, room = acetate_led_setpoint(m["ac"], base, acetate_full=FIXED["a_p"],
                                      drop=4. * FIXED["ps_a"], guard_room=.02)
    target = goal
    if m["ramp"]:
        target -= FIXED["pd"]
    elif m["renewal"] == "settle":
        target -= FIXED["dps"]
    elif m["renewal"] == "prepare":
        target += FIXED["dpr"]
    factor, severity = acid_taper(ph, m, ph_guard=target - FIXED["tg"] - room)

    if m["bloom"]:
        med = 0.
        g, ox = _bloom(o, m, slot)
    else:
        new_med, new_g, new_ox = _renew(o, m, slot, goal)
        if m["ramp"] and m["e"] < target + .03:
            m["ramp"] = False
        ox = fading_fresh_oxygen(m["e"], goal, m["feed"], light=light,
                                 building=m["ramp"], lean=TUNED["o_lo"])
        g = _lean_glucose(o, m, slot, goal, target, light, severity)
        med = _clip(FIXED["sip"] * (m["glu"] - FIXED["sip0"]), 0., 3.)
        if new_med is not None:
            med = new_med
        if new_g is not None:
            g = new_g
        if new_ox is not None:
            ox = new_ox

        if m["cycling"]:
            if new_med is None and m["renewal"] not in ("regrow", "ready"):
                med = _clip(med + m["e"] - goal, 0., 3.)
            g, ox = _adjust_production(o, m, slot, goal, light, g, ox)
        else:
            g, ox = _build_up(o, m, slot, goal, light, g, ox)

    # Remember delivered settings after the guard and actuator limits.
    m["volume"] += med / 6
    g = _clip(g * factor, 0., 2.4)
    if m["bloom"]:
        # Feed integrated over the bloom only, in units of 1/6 mL.
        m["dose"] = min(6., m["dose"] + g)
    m["feed"] += (g - m["feed"]) / FIXED["f_n"]
    action = [100., _clip(med, 0., 150.), g, _clip(ox, 0., .419)]
    return action, "renewed_to_60"
