"""Medium flow from chlorophyll, gated by the glucose left unused."""

from soft_control_loop.programs import skill


@skill
def surplus_gated_dilution(chlorophyll, glucose, memory, medium_change=0.0, target=32.0,
                           rate=0.66, power=1.35, glucose_half=0.05):
    """Return medium_pump (mL/d) to hold until the next daily sample.

    Call it exactly once per new sample (sample_age == 6) and hold the result.

    chlorophyll: latest sample, mg/L; None gives no flow.
    glucose: latest glucose sample, mM; None counts as no unused glucose.
    memory: the program's memory dict; the skill keeps the last chlorophyll
        sample and a running average there, under keys that start with
        surplus_gated_dilution_.
    medium_change: medium delivered since the last sample minus the medium
        delivered in the sample interval before it, mL; 0 when unknown.
    target: chlorophyll to hold, mg/L. The skill raises it by itself while
        the average stays below it, so that a thin culture is diluted less.
    rate: flow at the target with plenty of unused glucose, mL/d.
    power: exponent of the response to chlorophyll.
    glucose_half: unused glucose at half saturation, mM. The flow goes with
        the fourth power of the saturation, so it is near zero well below
        this level and changes smoothly around it.
    """
    if chlorophyll is None:
        return 0.0
    previous = memory.get("surplus_gated_dilution_last", chlorophyll)
    memory["surplus_gated_dilution_last"] = chlorophyll
    # Samples are a day old: look half a day's change ahead, without the
    # part of the change that dilution explains (culture volume 100 mL).
    change = chlorophyll - previous - chlorophyll * medium_change / 100

    average = (memory.get("surplus_gated_dilution_average", chlorophyll) + chlorophyll) / 2
    memory["surplus_gated_dilution_average"] = average
    raised = target * max(1.0, target / max(average, 1.0))
    ratio = max(0.0, (chlorophyll + change / 2) / raised)

    residual = max(0.0, glucose or 0.0)
    saturation = residual / (residual + glucose_half)
    flow = rate * saturation ** 4 * ratio ** power
    return min(150.0, max(0.0, flow))
