"""Baseline air_medium_glucose_020: one fixed setting for the whole episode.

Every actuator holds one value: the lamp at 100, the medium pump at 60 mL/d, the glucose pump at 0.2 mL/d (1 mM of glucose a day) and air as the fresh gas: the setting with fresh medium and air that loses no culture in the plugin's map (tools/fixed_map.py, measurements/fixed_map.json).
The program reads nothing.
"""

LAMP = 100.0           # umol photons/m2/s
MEDIUM_PUMP = 60.0     # mL/d
GLUCOSE_PUMP = 0.2    # mL/d
FRESH_GAS_OXYGEN = 0.2095  # atm


def act(observation, memory):
    return [LAMP, MEDIUM_PUMP, GLUCOSE_PUMP, FRESH_GAS_OXYGEN], "hold"
