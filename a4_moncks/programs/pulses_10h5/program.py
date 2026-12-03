"""Baseline pulses_10h5: pulses of 0.2 L/h every 10.5 h, with the pause first.

Each period of 10.5 h is a pause of 7.5 h with the pump off and then a pulse of 3 h
at 0.2 L/h, so the pump runs 2/7 of the time and the 16 periods of the 168 hours deliver the
whole reservoir of 9.6 L. The program reads only the clock. This is one of the reference
controllers of TASK.md ("The reference controllers", pulses every 10.5 h, pump off first),
and the setting from which the periodic rows of its trial episodes start.
"""

DECISIONS_PER_HOUR = 6
PERIOD = 63  # decisions: 10.5 h
PAUSE = 45   # decisions: 7.5 h
PULSE = 0.2   # L/h


def act(observation, memory):
    decision = round(observation["clock"] * DECISIONS_PER_HOUR)
    if decision % PERIOD >= PAUSE:
        return [PULSE], "pulse"
    return [0.0], "pause"
