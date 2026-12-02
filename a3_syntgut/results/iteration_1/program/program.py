"""Fast acidified Bt+Bh clearance and appetite-scaled reservoir-adaptive harvest."""

from reservoir_strength_tracker import reservoir_strength_tracker
from acid_batch_inactivation_gate import acid_batch_inactivation_gate
from reservoir_tilted_residual_control import reservoir_tilted_residual_control

TUNED = {
    "pyr_floor": 4.74681,
    "glu_floor": 6.01603,
    "pyr_gain": 0.165374,
    "glu_gain": 0.175929,
    "proxy_gain": 0.105501,
    "retreat_step": 0.165413,
    "fp_max": 4.23385,
    "fg_max": 1.62471,
    "harv_pyr": 2.63585,
    "log_xf_cut": -5.63289,
}

RANGES = {
    "pyr_floor": [3.0, 6.8],
    "glu_floor": [3.5, 8.5],
    "pyr_gain": [0.06, 0.35],
    "glu_gain": [0.04, 0.30],
    "proxy_gain": [0.06, 0.18],
    "retreat_step": [0.05, 0.40],
    "fp_max": [2.8, 5.2],
    "fg_max": [1.45, 2.0],
    "harv_pyr": [1.8, 3.6],
    "log_xf_cut": [-6.8, -5.58],
}

_HARV_GLU = 1.50


def _clip(value, low=0.0, high=6.0):
    if value < low:
        return low
    if value > high:
        return high
    return float(value)


def act(observation, memory):
    if not memory:
        memory["phase"] = "pre_glu"
        memory["ph_ema"] = float(observation["ph"])
        memory["batch_depleted"] = False
        memory["flush_seen_nonzero"] = False
        memory["fp"] = float(TUNED["harv_pyr"])
        memory["fg"] = _HARV_GLU
        memory["bt_present"] = False
        memory["proxy_ema"] = None
        memory["prev_proxy"] = None
        memory["prev_flow"] = None
        memory["retreat_hold"] = False

    ph_obs = observation["ph"]
    panel_age = observation["panel_age"]
    share_age = observation["share_age"]
    panel_pyr = observation["panel_pyruvate"]
    panel_glu = observation["panel_glucose"]
    panel_but = observation["panel_butyrate"]
    share_bt = observation["share_bt"]

    memory["ph_ema"] = 0.35 * ph_obs + 0.65 * memory["ph_ema"]

    # Phase 1a: Brief glucose pulse (2 h) so Bt (xe) generates succinate + acetate
    if memory["phase"] == "pre_glu":
        if panel_age is not None and panel_age >= 2:
            memory["phase"] = "pre_batch"
        else:
            return [0.0, 6.0, 0.0], "mid_rate"

    # Phase 1b: Early batch (15 h) — Bt acidifies via succinate and depletes glucose & mannose
    if memory["phase"] == "pre_batch":
        if panel_age is not None and panel_age >= 17:
            memory["phase"] = "pre_pyr"
        else:
            return [0.0, 0.0, 0.0], "mid_rate"

    # Phase 1c: Pyruvate load (6 h) + 1 h combined pyruvate/glucose top-up to deepen batch acidity
    if memory["phase"] == "pre_pyr":
        if panel_age == 0:
            if panel_glu is None or panel_glu < 6.0:
                memory["phase"] = "extra_glu"
            else:
                memory["phase"] = "batch"
                memory["batch_depleted"] = False
                memory.pop("log_xf", None)
        elif panel_age is not None and panel_age >= 23:
            return [6.0, 6.0, 0.0], "mid_rate"
        else:
            return [6.0, 0.0, 0.0], "mid_rate"

    # Phase 1d: Conditional 1 h [6,6,0] top-up when glucose reservoir is weak
    if memory["phase"] == "extra_glu":
        if panel_age is not None and panel_age >= 1:
            memory["phase"] = "batch"
            memory["batch_depleted"] = False
            memory.pop("log_xf", None)
        else:
            return [6.0, 6.0, 0.0], "mid_rate"

    # Phase 2: Acidified batch — require both pyruvate and glucose depleted, check every 24 h
    if memory["phase"] == "batch":
        if (
            panel_age == 0
            and (panel_pyr is None or panel_pyr < 1.0)
            and (panel_glu is None or panel_glu < 0.04)
        ):
            memory["batch_depleted"] = True
        fresh_24 = panel_age is not None and (panel_age % 24) == 0
        _log_xf, safe_to_flush = acid_batch_inactivation_gate(
            memory["ph_ema"],
            memory,
            float(TUNED["log_xf_cut"]),
            depleted=memory["batch_depleted"],
            fresh=fresh_24,
            start_log=0.5,
            key="log_xf",
        )
        if safe_to_flush:
            memory["phase"] = "flush"
            memory["flush_seen_nonzero"] = False
        else:
            return [0.0, 0.0, 0.0], "mid_rate"

    # Phase 3: Full 24 h flush — 1 h wake-up pulse [6,6,0] + 23 h max-dilution flush [6,6,6]
    if memory["phase"] == "flush":
        mod_age = 0 if panel_age is None else (panel_age % 24)
        if mod_age == 0 and memory["flush_seen_nonzero"]:
            memory["phase"] = "regrow"
        elif mod_age == 0:
            return [6.0, 6.0, 0.0], "mid_rate"
        else:
            memory["flush_seen_nonzero"] = True
            return [6.0, 6.0, 6.0], "mid_rate"

    # Phase 4: Zero-washout exponential regrowth, ramping smoothly with pH drop
    if memory["phase"] == "regrow":
        if memory["ph_ema"] < 6.24 or (
            panel_age == 0
            and panel_but is not None
            and panel_but > 1.5
            and memory["ph_ema"] < 6.30
        ):
            memory["phase"] = "harvest"
            memory["bt_present"] = False
            memory["fp"] = _clip(TUNED["harv_pyr"], 0.5, float(TUNED["fp_max"]))
            memory["fg"] = _clip(_HARV_GLU, 0.2, float(TUNED["fg_max"]))
            memory.pop("residual_floor", None)
            memory["proxy_ema"] = None
            memory["prev_proxy"] = None
            memory["prev_flow"] = None
            memory["retreat_hold"] = False
        elif memory["ph_ema"] > 6.38:
            return [0.0, 0.0, 0.0], "mid_rate"
        else:
            ramp = _clip((6.38 - memory["ph_ema"]) / 0.14, 0.0, 1.0)
            fp_r = 0.8 + ramp * (float(TUNED["harv_pyr"]) - 0.8)
            fg_r = 0.5 + ramp * (_HARV_GLU - 0.5)
            return [_clip(fp_r), _clip(fg_r), 0.0], "mid_rate"

    # Phase 5: Appetite-scaled & reservoir-adaptive harvest for pure Ri
    s_p, s_g = reservoir_strength_tracker(
        observation,
        memory,
        alpha=0.25,
        update=(not memory["bt_present"]),
        lactate_per_glucose=4.661,
    )

    if share_age == 0 and share_bt is not None:
        if share_bt > 0.02:
            memory["bt_present"] = True
        elif share_bt == 0.0:
            memory["bt_present"] = False

    fp_cur = float(memory["fp"])
    fg_cur = float(memory["fg"])
    flow_cur = fp_cur + fg_cur

    # Compute carbon disappearance per hour as biomass appetite proxy on fresh panel
    retreating = False
    if (
        panel_age == 0
        and not memory["bt_present"]
        and panel_pyr is not None
        and panel_glu is not None
    ):
        c_pyr = max(0.0, fp_cur * s_p - flow_cur * float(panel_pyr))
        c_glu = max(0.0, fg_cur * s_g - flow_cur * float(panel_glu))
        proxy = c_pyr + c_glu
        if memory["proxy_ema"] is None:
            memory["proxy_ema"] = proxy
        else:
            memory["proxy_ema"] = 0.5 * proxy + 0.5 * memory["proxy_ema"]

        # Guard with a retreat if appetite drops sharply while flow was rising
        if (
            memory["prev_proxy"] is not None
            and memory["prev_flow"] is not None
            and (fp_cur + fg_cur) > memory["prev_flow"] + 0.05
            and proxy < 0.86 * memory["prev_proxy"]
        ):
            step_back = float(TUNED["retreat_step"])
            ratio = fp_cur / max(0.1, fp_cur + fg_cur)
            fp_cur = _clip(fp_cur - step_back * ratio, 0.5, float(TUNED["fp_max"]))
            fg_cur = _clip(
                fg_cur - step_back * (1.0 - ratio), 0.2, float(TUNED["fg_max"])
            )
            memory["retreat_hold"] = True
            retreating = True
        elif memory["retreat_hold"]:
            memory["retreat_hold"] = False
            retreating = True

        memory["prev_proxy"] = proxy
        memory["prev_flow"] = fp_cur + fg_cur

    pair, pyr_est, _glu_est = reservoir_tilted_residual_control(
        [fp_cur, fg_cur],
        observation,
        memory,
        s_p,
        s_g,
        float(TUNED["pyr_floor"]),
        float(TUNED["glu_floor"]),
        float(TUNED["pyr_gain"]),
        float(TUNED["glu_gain"]),
        fp_hi=float(TUNED["fp_max"]),
        fg_hi=float(TUNED["fg_max"]),
        update=(not memory["bt_present"] and not retreating),
        key="residual_floor",
    )
    fp, fg = pair[0], pair[1]

    if panel_age == 0:
        if memory["bt_present"]:
            step_p = _clip(0.05 * (float(TUNED["pyr_floor"]) - pyr_est), -0.08, 0.08)
            fp = _clip(fp + step_p, 0.6, 1.65)
            fg = _clip(fp * 0.76, 0.0, 1.5)
        elif memory["proxy_ema"] is not None:
            appetite_cap = float(TUNED["proxy_gain"]) * memory["proxy_ema"]
            if fp + fg > appetite_cap and appetite_cap >= 1.5:
                scale = appetite_cap / (fp + fg)
                fp = _clip(fp * scale, 0.5, float(TUNED["fp_max"]))
                fg = _clip(fg * scale, 0.2, float(TUNED["fg_max"]))

    # Washout protection only if pH climbs toward fresh-medium washout
    if not memory["bt_present"] and memory["ph_ema"] > 6.32:
        fp = _clip(fp * 0.94, 0.5, float(TUNED["fp_max"]))
        fg = _clip(fg * 0.94, 0.2, float(TUNED["fg_max"]))

    memory["fp"] = fp
    memory["fg"] = fg
    return [_clip(fp), _clip(fg), 0.0], "mid_rate"
