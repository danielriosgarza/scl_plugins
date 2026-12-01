"""Charge-scheduled constant-R air-dip probe that identifies cathode capacity (Q_salt) online."""

from soft_control_loop.programs import skill


def _clip(x, lo, hi):
    if x < lo:
        return lo
    if x > hi:
        return hi
    return float(x)


@skill
def cathode_capacity_probe(memory, v, q_est, air_nom=None, i_est=0.0, i_ema=0.0, may_probe=False):
    """Online Q_salt identification by one-step constant-R air dips.

    Model: salt = 1/(1 + q_est/Q_salt), cathode limit I_lim = 12.5*salt*air (mA).
    Keeps memory['q_salt_est'] (starts at the safe floor 2900 C) and memory['qs_bracketed'].

    Observe call (air_nom is None), made at the start of every step before
    memory['q_salt_est'] is used. If a probe ran on the previous step, it compares
    the voltage with the pre-probe voltage. A drop > 8 mV means the cathode is tighter
    than assumed (q_salt_est *= 0.87, bracketed). A drop < 4.5 mV means it is looser
    (*1.2, or *1.1 once bracketed). The estimate is clipped to 2200..7500 C, and the
    next probe is scheduled 500 C (2200 C once bracketed) of charge later. Returns True
    on that post-probe step, when the caller should skip and reset its R-gradient
    history because of the air-restore rebound. Otherwise returns False.

    Act call (air_nom given). Probes when may_probe is set, the charge is due, air_nom
    < 0.94, the current is steady (|i_est - i_ema| < 8% of max(i_ema, 0.5)) and v >
    0.44 V. It then returns the probe air 0.86*air_nom, and the caller must hold
    resistance at its present value this step. Otherwise returns None.
    """
    memory.setdefault("q_salt_est", 2900.0)
    memory.setdefault("qs_bracketed", False)
    memory.setdefault("next_probe_q", 900.0)
    memory.setdefault("probe_pending", False)
    memory.setdefault("probe_v_ref", None)
    if air_nom is None:
        if not memory["probe_pending"]:
            return False
        memory["probe_pending"] = False
        if memory["probe_v_ref"] is not None:
            dv = memory["probe_v_ref"] - v
            if dv > 0.008:
                memory["q_salt_est"] = _clip(memory["q_salt_est"] * 0.87, 2200.0, 7500.0)
                memory["qs_bracketed"] = True
            elif dv < 0.0045:
                step_mult = 1.10 if memory["qs_bracketed"] else 1.20
                memory["q_salt_est"] = _clip(memory["q_salt_est"] * step_mult, 2200.0, 7500.0)
        memory["probe_v_ref"] = None
        dq = 2200.0 if memory["qs_bracketed"] else 500.0
        memory["next_probe_q"] = q_est + dq
        return True
    steady = abs(i_est - i_ema) < 0.08 * max(i_ema, 0.5)
    if may_probe and q_est >= memory["next_probe_q"] and air_nom < 0.94 and steady and v > 0.44:
        memory["probe_v_ref"] = v
        memory["probe_pending"] = True
        return _clip(max(0.05, 0.86 * air_nom), 0.05, 1.0)
    return None
