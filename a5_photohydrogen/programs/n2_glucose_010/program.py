"""Baseline n2_glucose_010: one fixed setting for the whole episode.

Every actuator holds one value: the lamp at 100, no fresh medium, the glucose pump at 0.1 mL/d (0.5 mM of glucose a day) and nitrogen as the fresh gas. Of the 72 settings of the plugin's map of fixed settings it has the highest mean score among those that lose no culture (tools/fixed_map.py, measurements/fixed_map.json).
The program reads nothing.
"""

LAMP = 100.0           # umol photons/m2/s
MEDIUM_PUMP = 0.0     # mL/d
GLUCOSE_PUMP = 0.1    # mL/d
FRESH_GAS_OXYGEN = 0.0  # atm


def act(observation, memory):
    return [LAMP, MEDIUM_PUMP, GLUCOSE_PUMP, FRESH_GAS_OXYGEN], "hold"
