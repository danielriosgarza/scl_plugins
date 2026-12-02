"""One-way latch for the establishment of a slow-growing producer."""

from soft_control_loop.programs import skill


@skill
def producer_establishment_latch(observation, memory, butyrate_min=2.3,
                                 share_min=0.45, max_panel_age=23,
                                 key='established'):
    """Return True once the producer has established, and never go back.

    The latch is set by the first available evidence: panel_butyrate at or
    above butyrate_min (the product itself), share_ri at or above share_min
    (the producer's share of counted cells), or panel_age above
    max_panel_age, which is a backstop for the case where neither signal
    ever arrives, so the start-up phase cannot last for ever.  Missing
    fields are simply skipped.  Once True the latch stays True for the rest
    of the episode, so a transient fall in butyrate or in the share cannot
    push the reactor back to its start-up settings.  memory must be the
    same dict every step; it holds the latch under key.
    """
    if memory.get(key, False):
        return True
    established = False
    butyrate = observation.get('panel_butyrate')
    if butyrate is not None and butyrate >= butyrate_min:
        established = True
    share = observation.get('share_ri')
    if share is not None and share >= share_min:
        established = True
    age = observation.get('panel_age')
    if age is not None and age > max_panel_age:
        established = True
    memory[key] = established
    return established
