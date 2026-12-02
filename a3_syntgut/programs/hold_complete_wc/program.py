"""Baseline hold_complete_wc: hold the pyruvate pump at 0.8 mL/h, the glucose pump at 0.8 mL/h and the
trehalose pump at 0.8 mL/h at every decision.

The program ignores the observation. These are the flows of one of the four trial settings of
TASK.md: complete WC medium at a dilution rate of 0.16 per hour.
"""

PYRUVATE_PUMP = 0.8
GLUCOSE_PUMP = 0.8
TREHALOSE_PUMP = 0.8
SUBGOAL = "hold the three pumps at one setting"


def act(observation, memory):
    return [PYRUVATE_PUMP, GLUCOSE_PUMP, TREHALOSE_PUMP], SUBGOAL
