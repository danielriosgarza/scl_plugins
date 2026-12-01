from soft_control_loop.programs import skill


@skill
def capped_share_trend(memory, ch4_flow, co2_flow, share_low, trend_gain=1.0, ref_cap=0.012, fast_alpha=0.32, slow_alpha=0.16):
    """Plain version: fast and slow share EMAs with the uncapped slow share as trend reference."""
    gas_total = ch4_flow + co2_flow
    share = ch4_flow / gas_total if gas_total > 1e-6 else 0.5
    if "share_ema" not in memory:
        memory["share_ema"] = share
        memory["share_slow"] = share
    else:
        memory["share_ema"] = (1.0 - fast_alpha) * memory["share_ema"] + fast_alpha * share
        memory["share_slow"] = (1.0 - slow_alpha) * memory["share_slow"] + slow_alpha * share
    share_ema = memory["share_ema"]
    share_ref = memory["share_slow"]
    share_eff = share_ema - trend_gain * max(0.0, share_ref - share_ema)
    return share_ema, share_eff
