"""Baseline pulses_14h: pulses of 0.2 L/h every 14 h, with the pause first.

Each period of 14 h is a pause of 10 h with the pump off and then a pulse of 4 h
at 0.2 L/h, so the pump runs 2/7 of the time and the 12 periods of the 168 hours deliver the
whole reservoir of 9.6 L. The program reads only the clock. This is one of the reference
controllers of TASK.md ("The reference controllers", pulses every 14 h, pump off first).
"""

DECISIONS_PER_HOUR = 6
PERIOD = 84  # decisions: 14 h
PAUSE = 60   # decisions: 10 h
PULSE = 0.2   # L/h


def act(observation, memory):
    decision = round(observation["clock"] * DECISIONS_PER_HOUR)
    if decision % PERIOD >= PAUSE:
        return [PULSE], "pulse"
    return [0.0], "pause"
