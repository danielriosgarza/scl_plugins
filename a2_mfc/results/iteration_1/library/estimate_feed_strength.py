"""Online feed-strength estimate from lab COD and I/F stoichiometry for a2_mfc."""
from soft_control_loop.programs import skill

KS_SUB = 0.0155
Y_STOICH = 0.0245


def _clip(x, lo, hi):
    if x < lo:
        return lo
    if x > hi:
        return hi
    return x


def _f_wash(temp_c):
    return 32.0 + 5.75 * (temp_c - 18.0)


@skill
def estimate_feed_strength(memory, cod, lab_age, running, v_ema, v_pos, air_prev, feed_prev, temp_ref, i_ema):
    """Estimate feed strength S (kgCOD/m3) from lab COD and current/feed stoichiometry.

    First COD reading: S = COD/0.97 (clipped 0.55..1.60).
    On each fresh lab result (lab_age == 4):
      - not running (start-up): S <- 0.82*S + 0.18*clip(COD/0.80).
      - running and v_ema >= 0.35: implied = COD/0.597, mixed 35/65 with the
        stoichiometric S_out + i_ema/(0.0245*feed_prev) when air_prev < 0.95 and
        v_pos >= 0.44 (unsaturated cathode). S <- (1-a)*S + a*implied, with a = 0.16,
        or 0.02 when implied >= 1.3*S (rejects feed surges).
    temp_ref is the last commanded heater temperature (for the washout fraction).
    Keeps memory['s_est'] (clipped 0.55..1.60). Returns the estimate, unclipped on
    the update step, or None before any COD reading.
    """
    s_est = memory.get("s_est")
    if cod is None:
        return s_est
    cod_val = float(cod)
    if s_est is None:
        s_est = _clip(cod_val / 0.97, 0.55, 1.60)
        memory["s_est"] = s_est
    elif lab_age == 4:
        if not running:
            implied_s = _clip(cod_val / 0.80, 0.55, 1.60)
            s_est = 0.82 * s_est + 0.18 * implied_s
            memory["s_est"] = _clip(s_est, 0.55, 1.60)
        elif v_ema >= 0.35:
            s_cod = _clip(cod_val / 0.597, 0.55, 1.65)
            if air_prev < 0.95 and v_pos >= 0.44:
                fw = max(30.0, _f_wash(temp_ref))
                frac = _clip(feed_prev / fw, 0.2, 0.93)
                s_out_est = KS_SUB * frac / max(0.07, 1.0 - frac)
                s_if = _clip(s_out_est + i_ema / (Y_STOICH * max(25.0, feed_prev)), 0.55, 1.65)
                implied_s = 0.35 * s_cod + 0.65 * s_if
            else:
                implied_s = s_cod
            alpha = 0.16 if implied_s < 1.30 * s_est else 0.02
            s_est = (1.0 - alpha) * s_est + alpha * implied_s
            memory["s_est"] = _clip(s_est, 0.55, 1.60)
    return s_est
