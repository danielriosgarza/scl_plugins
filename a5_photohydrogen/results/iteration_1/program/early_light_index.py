"""Early index of the light reaching the alga, from the first day's gases and the delayed acetate sample."""

import math

from soft_control_loop.programs import skill


@skill
def early_light_index(chlorophyll, acetate, headspace_oxygen, headspace_hydrogen, memory):
    """Return an index of the light reaching the alga, about light_reaching - 1.

    Call it at every new daily sample (sample_age == 6 and chlorophyll not None),
    from the first sample on. It returns 0.0 until the estimate is known and then
    keeps returning it; the result lies between -0.20 and 0.25.

    The first sample describes the inoculum, and the gases that come with it are
    those of the first day with the lamp at 100 and nothing fed. They are paired
    with the first later acetate sample below 6 mM. That sample is delayed and so
    still describes the culture at the first harvest, how far the alga has used
    the initial acetate. Keep the lamp at 100 and give no glucose, medium or
    fresh gas before the first sample.

    chlorophyll, acetate: the new samples, mg/L and mM.
    headspace_oxygen, headspace_hydrogen: the observables at this step, kPa.
    memory: the program's memory dict; the state is kept under early_light_index.
    """
    s = memory.setdefault("early_light_index", {"last_chl": None, "gases": None, "value": 0.0})
    old = s["last_chl"]
    if old is None:
        s["gases"] = (headspace_oxygen, headspace_hydrogen)
    elif s["gases"] is not None and acetate is not None and acetate < 6.:
        oxygen, h = s["gases"]
        s["gases"] = None
        a = math.log(.01 + max(0., acetate))
        solar = (-.09534 - .01471 * old + .19328 * h + .0095 * oxygen
                 - a * (.10088 + .01673 * a + .0037 * oxygen))
        s["value"] = min(.25, max(-.20, solar))
    s["last_chl"] = chlorophyll
    return s["value"]
