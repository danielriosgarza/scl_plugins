"""Baseline hold_260_100_08_35: hold the external resistance at 260 ohm, the feed pump at 100 mL/d, the
air supply at 0.8 and the heater at 35 degrees C at every decision.

The program ignores the observation. These are the third setting of the trial episodes of TASK.md.
"""

RESISTANCE = 260.0
FEED_PUMP = 100.0
AIR_SUPPLY = 0.8
HEATER = 35.0
SUBGOAL = "hold the four actuators at one setting"


def act(observation, memory):
    return [RESISTANCE, FEED_PUMP, AIR_SUPPLY, HEATER], SUBGOAL
