"""Baseline hold_325_87_06_30: hold the external resistance at 325 ohm, the feed pump at 87.5 mL/d, the
air supply at 0.6 and the heater at 30 degrees C at every decision.

The program ignores the observation. These are the second setting of the trial episodes of TASK.md.
"""

RESISTANCE = 325.0
FEED_PUMP = 87.5
AIR_SUPPLY = 0.6
HEATER = 30.0
SUBGOAL = "hold the four actuators at one setting"


def act(observation, memory):
    return [RESISTANCE, FEED_PUMP, AIR_SUPPLY, HEATER], SUBGOAL
