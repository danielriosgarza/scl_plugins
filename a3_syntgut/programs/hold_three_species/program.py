"""Baseline hold_three_species: hold the pyruvate pump at 0.975 mL/h, the glucose pump at 0.0 mL/h and the
trehalose pump at 0.06 mL/h at every decision.

The program ignores the observation. These are the flows of one of the four trial settings of
TASK.md: the three-species setting, which feeds little trehalose and no glucose.
"""

PYRUVATE_PUMP = 0.975
GLUCOSE_PUMP = 0.0
TREHALOSE_PUMP = 0.06
SUBGOAL = "hold the three pumps at one setting"


def act(observation, memory):
    return [PYRUVATE_PUMP, GLUCOSE_PUMP, TREHALOSE_PUMP], SUBGOAL
