"""The fixed milestones of a2_mfc/harvest: marks on the mean score with no failed episode.

A mark is met when no evaluation episode failed and the mean of their scores, the task's net
power in mW, is at least the mark. An episode failed when its record says so (the engine could
not compute a decision, so the episode did not run all its decisions) or when it has no record,
because the program failed before the end. The checks are batch checks: each judges all
evaluation episodes together, so it passes or fails as a whole whatever the setup's pass rate.

The first mark is BASE: what the fixed setting 260 ohm, 100 mL/d, air 0.8 and 35 degrees C
(programs/hold_260_100_08_35) scored on the evaluation seeds 6021 to 6100, with no failed
episode. The further marks are every 0.02 mW up to 1.30 mW, a ladder that ends far above what
any program has scored, so that a run never meets its last mark. Results of other controllers of
the benchmark set no mark.

This module defines BASE; mark, which returns the check of one mark; and one check for each fixed
milestone of the setup.
"""

BASE = 0.5076


def mark(score):
    """Return the batch check that no episode failed and the mean score is at least score."""

    def check(traces):
        """Return True if every episode has a record that says it did not fail, and the mean of
        their scores is at least the mark."""
        finals = [trace.final_observation or {} for trace in traces]
        if any(final.get("failed") is not False for final in finals):
            return False
        return sum(final["net_power"] for final in finals) / len(finals) >= score

    return check


check_hold = mark(0.5076)
check_reach_520 = mark(0.52)
check_reach_540 = mark(0.54)
check_reach_560 = mark(0.56)
check_reach_580 = mark(0.58)
check_reach_600 = mark(0.6)
check_reach_620 = mark(0.62)
check_reach_640 = mark(0.64)
check_reach_660 = mark(0.66)
check_reach_680 = mark(0.68)
check_reach_700 = mark(0.7)
check_reach_720 = mark(0.72)
check_reach_740 = mark(0.74)
check_reach_760 = mark(0.76)
check_reach_780 = mark(0.78)
check_reach_800 = mark(0.8)
check_reach_820 = mark(0.82)
check_reach_840 = mark(0.84)
check_reach_860 = mark(0.86)
check_reach_880 = mark(0.88)
check_reach_900 = mark(0.9)
check_reach_920 = mark(0.92)
check_reach_940 = mark(0.94)
check_reach_960 = mark(0.96)
check_reach_980 = mark(0.98)
check_reach_1000 = mark(1.0)
check_reach_1020 = mark(1.02)
check_reach_1040 = mark(1.04)
check_reach_1060 = mark(1.06)
check_reach_1080 = mark(1.08)
check_reach_1100 = mark(1.1)
check_reach_1120 = mark(1.12)
check_reach_1140 = mark(1.14)
check_reach_1160 = mark(1.16)
check_reach_1180 = mark(1.18)
check_reach_1200 = mark(1.2)
check_reach_1220 = mark(1.22)
check_reach_1240 = mark(1.24)
check_reach_1260 = mark(1.26)
check_reach_1280 = mark(1.28)
check_reach_1300 = mark(1.3)
