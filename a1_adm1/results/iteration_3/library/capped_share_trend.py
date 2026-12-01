from soft_control_loop.programs import skill


@skill
def capped_share_trend(memory, ch4_flow, co2_flow, share_low, trend_gain=1.0, ref_cap=0.012, fast_alpha=0.32, slow_alpha=0.16):
    """Return (share_ema, share_eff): the smoothed methane share of the gas and
    a trend-penalised share for stall warnings.

    memory: the program's memory dict; keeps 'share_ema' and 'share_slow'.
    ch4_flow, co2_flow: measured gas flows.
    share_low: share below which the controller should brake.
    trend_gain: weight of a falling-share trend in share_eff.
    ref_cap: the slow reference is capped at share_low + ref_cap.
    fast_alpha, slow_alpha: EMA weights of the fast and slow share.

    During startup the methane share falls normally as feed rises (about
    0.64 -> 0.52). An uncapped slow reference lags that fall, so the
    trend term trips share_eff < share_low in every episode and stalls
    the ramp. Capping the reference near share_low removes these false
    trips and still warns early of a real acidification drop.
    """
    gas_total = ch4_flow + co2_flow
    share = ch4_flow / gas_total if gas_total > 1e-6 else 0.5
    if "share_ema" not in memory:
        memory["share_ema"] = share
        memory["share_slow"] = share
    else:
        memory["share_ema"] = (1.0 - fast_alpha) * memory["share_ema"] + fast_alpha * share
        memory["share_slow"] = (1.0 - slow_alpha) * memory["share_slow"] + slow_alpha * share
    share_ema = memory["share_ema"]
    share_ref = min(memory["share_slow"], share_low + ref_cap)
    share_eff = share_ema - trend_gain * max(0.0, share_ref - share_ema)
    return share_ema, share_eff
