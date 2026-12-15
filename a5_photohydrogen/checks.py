"""The fixed milestones of a5_photohydrogen/fed_reactor: marks on the mean score with no failed
episode.

A mark is met when no evaluation episode failed and the mean of their scores, the hydrogen of the
60 scored harvests in mL per litre of culture per day, is at least the mark. An episode failed
when its record says so (the reactor was acid in the run-out, its last five harvests hold less
than half of the score, or the engine could not compute a decision) or when it has no record,
because the program failed before the end. The checks are batch checks: each judges all
evaluation episodes together, so it passes or fails as a whole whatever the setup's pass rate.

The first mark is BASE: the mean score of the best fixed setting of the plugin's map of fixed
settings, the lamp at 100, no fresh medium, the glucose pump at 0.1 mL/d and nitrogen as the
fresh gas (programs/n2_glucose_010), on the evaluation seeds 6021 to 6100, where it loses no
culture. The further marks are every 0.25 mL/L/d up to 20, every 1 mL/L/d up to 40 and every 5
mL/L/d up to 100. No bound of the model ends the ladder closely; it ends at more than twenty
times the first mark, so that a run does not meet its last mark. Results of other controllers of
the benchmark set no mark.

This module defines BASE; mark, which returns the check of one mark; and one check for each fixed
milestone of the setup.
"""

BASE = 4.448854366777871


def mark(score):
    """Return the batch check that no episode failed and the mean score is at least score."""

    def check(traces):
        """Return True if every episode has a record that says it did not fail, and the mean of
        their scores is at least the mark."""
        finals = [trace.final_observation or {} for trace in traces]
        if any(final.get("failed") is not False for final in finals):
            return False
        return sum(final["hydrogen"] for final in finals) / len(finals) >= score

    return check


check_hold = mark(4.448854366777871)
check_reach_00450 = mark(4.5)
check_reach_00475 = mark(4.75)
check_reach_00500 = mark(5.0)
check_reach_00525 = mark(5.25)
check_reach_00550 = mark(5.5)
check_reach_00575 = mark(5.75)
check_reach_00600 = mark(6.0)
check_reach_00625 = mark(6.25)
check_reach_00650 = mark(6.5)
check_reach_00675 = mark(6.75)
check_reach_00700 = mark(7.0)
check_reach_00725 = mark(7.25)
check_reach_00750 = mark(7.5)
check_reach_00775 = mark(7.75)
check_reach_00800 = mark(8.0)
check_reach_00825 = mark(8.25)
check_reach_00850 = mark(8.5)
check_reach_00875 = mark(8.75)
check_reach_00900 = mark(9.0)
check_reach_00925 = mark(9.25)
check_reach_00950 = mark(9.5)
check_reach_00975 = mark(9.75)
check_reach_01000 = mark(10.0)
check_reach_01025 = mark(10.25)
check_reach_01050 = mark(10.5)
check_reach_01075 = mark(10.75)
check_reach_01100 = mark(11.0)
check_reach_01125 = mark(11.25)
check_reach_01150 = mark(11.5)
check_reach_01175 = mark(11.75)
check_reach_01200 = mark(12.0)
check_reach_01225 = mark(12.25)
check_reach_01250 = mark(12.5)
check_reach_01275 = mark(12.75)
check_reach_01300 = mark(13.0)
check_reach_01325 = mark(13.25)
check_reach_01350 = mark(13.5)
check_reach_01375 = mark(13.75)
check_reach_01400 = mark(14.0)
check_reach_01425 = mark(14.25)
check_reach_01450 = mark(14.5)
check_reach_01475 = mark(14.75)
check_reach_01500 = mark(15.0)
check_reach_01525 = mark(15.25)
check_reach_01550 = mark(15.5)
check_reach_01575 = mark(15.75)
check_reach_01600 = mark(16.0)
check_reach_01625 = mark(16.25)
check_reach_01650 = mark(16.5)
check_reach_01675 = mark(16.75)
check_reach_01700 = mark(17.0)
check_reach_01725 = mark(17.25)
check_reach_01750 = mark(17.5)
check_reach_01775 = mark(17.75)
check_reach_01800 = mark(18.0)
check_reach_01825 = mark(18.25)
check_reach_01850 = mark(18.5)
check_reach_01875 = mark(18.75)
check_reach_01900 = mark(19.0)
check_reach_01925 = mark(19.25)
check_reach_01950 = mark(19.5)
check_reach_01975 = mark(19.75)
check_reach_02000 = mark(20.0)
check_reach_02100 = mark(21.0)
check_reach_02200 = mark(22.0)
check_reach_02300 = mark(23.0)
check_reach_02400 = mark(24.0)
check_reach_02500 = mark(25.0)
check_reach_02600 = mark(26.0)
check_reach_02700 = mark(27.0)
check_reach_02800 = mark(28.0)
check_reach_02900 = mark(29.0)
check_reach_03000 = mark(30.0)
check_reach_03100 = mark(31.0)
check_reach_03200 = mark(32.0)
check_reach_03300 = mark(33.0)
check_reach_03400 = mark(34.0)
check_reach_03500 = mark(35.0)
check_reach_03600 = mark(36.0)
check_reach_03700 = mark(37.0)
check_reach_03800 = mark(38.0)
check_reach_03900 = mark(39.0)
check_reach_04000 = mark(40.0)
check_reach_04500 = mark(45.0)
check_reach_05000 = mark(50.0)
check_reach_05500 = mark(55.0)
check_reach_06000 = mark(60.0)
check_reach_06500 = mark(65.0)
check_reach_07000 = mark(70.0)
check_reach_07500 = mark(75.0)
check_reach_08000 = mark(80.0)
check_reach_08500 = mark(85.0)
check_reach_09000 = mark(90.0)
check_reach_09500 = mark(95.0)
check_reach_10000 = mark(100.0)
