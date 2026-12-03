"""The fixed milestones of a4_moncks/coexist: marks on the mean score with no failed episode.

A mark is met when no evaluation episode failed and the mean of their scores, the harvest per
hour in gDW/h, is at least the mark. An episode failed when its record says so (a species fell
below its threshold at a reading, or the engine could not compute a decision) or when it has no
record, because the program failed before the end. The checks are batch checks: each judges all
evaluation episodes together, so it passes or fails as a whole whatever the setup's pass rate.

The first mark is BASE: the mean score of the reference pulses of the task, 0.2 L/h for 3 h after
a pause of 7.5 h in every period of 10.5 h (programs/pulses_10h5), on the evaluation seeds 6021 to
6100, where they lose a species in 25 of the 80 episodes, which then score 0. The mark asks for
that mean with no failed episode. The further marks are every 0.0025 gDW/h up to 0.30 gDW/h and
then every 0.005 gDW/h up to 0.60 gDW/h. The ladder ends above what the feed can give: the 9.6 L
of feed hold 288 g of glucose, and the pathway of the model that makes the most biomass of a gram
of glucose, the yeast's fermentation with the acetate and the ethanol used again, makes 0.314 gDW,
which is 90 gDW or 0.54 gDW/h, so that a run never meets its last mark. Results of other
controllers of the benchmark set no mark.

This module defines BASE; mark, which returns the check of one mark; and one check for each fixed
milestone of the setup.
"""

BASE = 0.18340435588163054


def mark(score):
    """Return the batch check that no episode failed and the mean score is at least score."""

    def check(traces):
        """Return True if every episode has a record that says it did not fail, and the mean of
        their scores is at least the mark."""
        finals = [trace.final_observation or {} for trace in traces]
        if any(final.get("failed") is not False for final in finals):
            return False
        return sum(final["coexist_harvest"] for final in finals) / len(finals) >= score

    return check


check_hold = mark(0.18340435588163054)
check_reach_1850 = mark(0.185)
check_reach_1875 = mark(0.1875)
check_reach_1900 = mark(0.19)
check_reach_1925 = mark(0.1925)
check_reach_1950 = mark(0.195)
check_reach_1975 = mark(0.1975)
check_reach_2000 = mark(0.2)
check_reach_2025 = mark(0.2025)
check_reach_2050 = mark(0.205)
check_reach_2075 = mark(0.2075)
check_reach_2100 = mark(0.21)
check_reach_2125 = mark(0.2125)
check_reach_2150 = mark(0.215)
check_reach_2175 = mark(0.2175)
check_reach_2200 = mark(0.22)
check_reach_2225 = mark(0.2225)
check_reach_2250 = mark(0.225)
check_reach_2275 = mark(0.2275)
check_reach_2300 = mark(0.23)
check_reach_2325 = mark(0.2325)
check_reach_2350 = mark(0.235)
check_reach_2375 = mark(0.2375)
check_reach_2400 = mark(0.24)
check_reach_2425 = mark(0.2425)
check_reach_2450 = mark(0.245)
check_reach_2475 = mark(0.2475)
check_reach_2500 = mark(0.25)
check_reach_2525 = mark(0.2525)
check_reach_2550 = mark(0.255)
check_reach_2575 = mark(0.2575)
check_reach_2600 = mark(0.26)
check_reach_2625 = mark(0.2625)
check_reach_2650 = mark(0.265)
check_reach_2675 = mark(0.2675)
check_reach_2700 = mark(0.27)
check_reach_2725 = mark(0.2725)
check_reach_2750 = mark(0.275)
check_reach_2775 = mark(0.2775)
check_reach_2800 = mark(0.28)
check_reach_2825 = mark(0.2825)
check_reach_2850 = mark(0.285)
check_reach_2875 = mark(0.2875)
check_reach_2900 = mark(0.29)
check_reach_2925 = mark(0.2925)
check_reach_2950 = mark(0.295)
check_reach_2975 = mark(0.2975)
check_reach_3000 = mark(0.3)
check_reach_3050 = mark(0.305)
check_reach_3100 = mark(0.31)
check_reach_3150 = mark(0.315)
check_reach_3200 = mark(0.32)
check_reach_3250 = mark(0.325)
check_reach_3300 = mark(0.33)
check_reach_3350 = mark(0.335)
check_reach_3400 = mark(0.34)
check_reach_3450 = mark(0.345)
check_reach_3500 = mark(0.35)
check_reach_3550 = mark(0.355)
check_reach_3600 = mark(0.36)
check_reach_3650 = mark(0.365)
check_reach_3700 = mark(0.37)
check_reach_3750 = mark(0.375)
check_reach_3800 = mark(0.38)
check_reach_3850 = mark(0.385)
check_reach_3900 = mark(0.39)
check_reach_3950 = mark(0.395)
check_reach_4000 = mark(0.4)
check_reach_4050 = mark(0.405)
check_reach_4100 = mark(0.41)
check_reach_4150 = mark(0.415)
check_reach_4200 = mark(0.42)
check_reach_4250 = mark(0.425)
check_reach_4300 = mark(0.43)
check_reach_4350 = mark(0.435)
check_reach_4400 = mark(0.44)
check_reach_4450 = mark(0.445)
check_reach_4500 = mark(0.45)
check_reach_4550 = mark(0.455)
check_reach_4600 = mark(0.46)
check_reach_4650 = mark(0.465)
check_reach_4700 = mark(0.47)
check_reach_4750 = mark(0.475)
check_reach_4800 = mark(0.48)
check_reach_4850 = mark(0.485)
check_reach_4900 = mark(0.49)
check_reach_4950 = mark(0.495)
check_reach_5000 = mark(0.5)
check_reach_5050 = mark(0.505)
check_reach_5100 = mark(0.51)
check_reach_5150 = mark(0.515)
check_reach_5200 = mark(0.52)
check_reach_5250 = mark(0.525)
check_reach_5300 = mark(0.53)
check_reach_5350 = mark(0.535)
check_reach_5400 = mark(0.54)
check_reach_5450 = mark(0.545)
check_reach_5500 = mark(0.55)
check_reach_5550 = mark(0.555)
check_reach_5600 = mark(0.56)
check_reach_5650 = mark(0.565)
check_reach_5700 = mark(0.57)
check_reach_5750 = mark(0.575)
check_reach_5800 = mark(0.58)
check_reach_5850 = mark(0.585)
check_reach_5900 = mark(0.59)
check_reach_5950 = mark(0.595)
check_reach_6000 = mark(0.6)
