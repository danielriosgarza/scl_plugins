"""Baseline hold_005: hold the feed pump at 0.05 L/h at every decision.

The program ignores the observation. This is the rate of one of the trial settings of TASK.md
("What trial episodes show", open loop, 0.05 L/h): held for 168 hours it delivers 8.4 L of
the 9.6 L of the reservoir.
"""

FEED_PUMP = 0.05
SUBGOAL = "hold the feed pump at one rate"


def act(observation, memory):
    return [FEED_PUMP], SUBGOAL
