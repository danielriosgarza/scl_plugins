"""The fixed milestones of a3_syntgut/three_pump: marks on the mean score with no failed episode.

A mark is met when no evaluation episode failed and the mean of their scores, the butyrate that
the community made in umol, is at least the mark. An episode failed when its record says so (the
engine could not compute a decision, so the episode did not run all its decisions) or when it has
no record, because the program failed before the end. The checks are batch checks: each judges
all evaluation episodes together, so it passes or fails as a whole whatever the setup's pass
rate.

The first mark is BASE: what the reference setting, 1.087, 0.889 and 0.274 mL/h
(programs/hold_reference), scored on the evaluation seeds 6021 to 6100, with no failed episode.
The further marks are every 250 umol up to 38,000 umol, and then, since the first round of the
first run passed them all, every 2,500 umol from 60,000 to 200,000 umol, a ladder that ends far
above what any program has scored, so that a run never meets its last mark. Results of other controllers of the
benchmark set no mark.

This module defines BASE; mark, which returns the check of one mark; and one check for each fixed
milestone of the setup.
"""

BASE = 25637.43378719019


def mark(score):
    """Return the batch check that no episode failed and the mean score is at least score."""

    def check(traces):
        """Return True if every episode has a record that says it did not fail, and the mean of
        their scores is at least the mark."""
        finals = [trace.final_observation or {} for trace in traces]
        if any(final.get("failed") is not False for final in finals):
            return False
        return sum(final["butyrate_total"] for final in finals) / len(finals) >= score

    return check


check_hold = mark(25637.43378719019)
check_reach_25750 = mark(25750.0)
check_reach_26000 = mark(26000.0)
check_reach_26250 = mark(26250.0)
check_reach_26500 = mark(26500.0)
check_reach_26750 = mark(26750.0)
check_reach_27000 = mark(27000.0)
check_reach_27250 = mark(27250.0)
check_reach_27500 = mark(27500.0)
check_reach_27750 = mark(27750.0)
check_reach_28000 = mark(28000.0)
check_reach_28250 = mark(28250.0)
check_reach_28500 = mark(28500.0)
check_reach_28750 = mark(28750.0)
check_reach_29000 = mark(29000.0)
check_reach_29250 = mark(29250.0)
check_reach_29500 = mark(29500.0)
check_reach_29750 = mark(29750.0)
check_reach_30000 = mark(30000.0)
check_reach_30250 = mark(30250.0)
check_reach_30500 = mark(30500.0)
check_reach_30750 = mark(30750.0)
check_reach_31000 = mark(31000.0)
check_reach_31250 = mark(31250.0)
check_reach_31500 = mark(31500.0)
check_reach_31750 = mark(31750.0)
check_reach_32000 = mark(32000.0)
check_reach_32250 = mark(32250.0)
check_reach_32500 = mark(32500.0)
check_reach_32750 = mark(32750.0)
check_reach_33000 = mark(33000.0)
check_reach_33250 = mark(33250.0)
check_reach_33500 = mark(33500.0)
check_reach_33750 = mark(33750.0)
check_reach_34000 = mark(34000.0)
check_reach_34250 = mark(34250.0)
check_reach_34500 = mark(34500.0)
check_reach_34750 = mark(34750.0)
check_reach_35000 = mark(35000.0)
check_reach_35250 = mark(35250.0)
check_reach_35500 = mark(35500.0)
check_reach_35750 = mark(35750.0)
check_reach_36000 = mark(36000.0)
check_reach_36250 = mark(36250.0)
check_reach_36500 = mark(36500.0)
check_reach_36750 = mark(36750.0)
check_reach_37000 = mark(37000.0)
check_reach_37250 = mark(37250.0)
check_reach_37500 = mark(37500.0)
check_reach_37750 = mark(37750.0)
check_reach_38000 = mark(38000.0)
check_reach_60000 = mark(60000.0)
check_reach_62500 = mark(62500.0)
check_reach_65000 = mark(65000.0)
check_reach_67500 = mark(67500.0)
check_reach_70000 = mark(70000.0)
check_reach_72500 = mark(72500.0)
check_reach_75000 = mark(75000.0)
check_reach_77500 = mark(77500.0)
check_reach_80000 = mark(80000.0)
check_reach_82500 = mark(82500.0)
check_reach_85000 = mark(85000.0)
check_reach_87500 = mark(87500.0)
check_reach_90000 = mark(90000.0)
check_reach_92500 = mark(92500.0)
check_reach_95000 = mark(95000.0)
check_reach_97500 = mark(97500.0)
check_reach_100000 = mark(100000.0)
check_reach_102500 = mark(102500.0)
check_reach_105000 = mark(105000.0)
check_reach_107500 = mark(107500.0)
check_reach_110000 = mark(110000.0)
check_reach_112500 = mark(112500.0)
check_reach_115000 = mark(115000.0)
check_reach_117500 = mark(117500.0)
check_reach_120000 = mark(120000.0)
check_reach_122500 = mark(122500.0)
check_reach_125000 = mark(125000.0)
check_reach_127500 = mark(127500.0)
check_reach_130000 = mark(130000.0)
check_reach_132500 = mark(132500.0)
check_reach_135000 = mark(135000.0)
check_reach_137500 = mark(137500.0)
check_reach_140000 = mark(140000.0)
check_reach_142500 = mark(142500.0)
check_reach_145000 = mark(145000.0)
check_reach_147500 = mark(147500.0)
check_reach_150000 = mark(150000.0)
check_reach_152500 = mark(152500.0)
check_reach_155000 = mark(155000.0)
check_reach_157500 = mark(157500.0)
check_reach_160000 = mark(160000.0)
check_reach_162500 = mark(162500.0)
check_reach_165000 = mark(165000.0)
check_reach_167500 = mark(167500.0)
check_reach_170000 = mark(170000.0)
check_reach_172500 = mark(172500.0)
check_reach_175000 = mark(175000.0)
check_reach_177500 = mark(177500.0)
check_reach_180000 = mark(180000.0)
check_reach_182500 = mark(182500.0)
check_reach_185000 = mark(185000.0)
check_reach_187500 = mark(187500.0)
check_reach_190000 = mark(190000.0)
check_reach_192500 = mark(192500.0)
check_reach_195000 = mark(195000.0)
check_reach_197500 = mark(197500.0)
check_reach_200000 = mark(200000.0)
