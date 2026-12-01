"""Baseline hold_1000_75_06_18: hold the external resistance at 1000 ohm, the feed pump at 75 mL/d, the
air supply at 0.6 and the heater at 18 degrees C at every decision.

The program ignores the observation. These are the values that the actuators have before the first decision: the heater off.
"""

RESISTANCE = 1000.0
FEED_PUMP = 75.0
AIR_SUPPLY = 0.6
HEATER = 18.0
SUBGOAL = "hold the four actuators at one setting"


def act(observation, memory):
    return [RESISTANCE, FEED_PUMP, AIR_SUPPLY, HEATER], SUBGOAL
