"""Baseline hold_no_trehalose: hold the pyruvate pump at 1.087 mL/h, the glucose pump at 0.889 mL/h and the
trehalose pump at 0.0 mL/h at every decision.

The program ignores the observation. These are the flows of one of the four trial settings of
TASK.md: the reference setting without trehalose.
"""

PYRUVATE_PUMP = 1.087
GLUCOSE_PUMP = 0.889
TREHALOSE_PUMP = 0.0
SUBGOAL = "hold the three pumps at one setting"


def act(observation, memory):
    return [PYRUVATE_PUMP, GLUCOSE_PUMP, TREHALOSE_PUMP], SUBGOAL
