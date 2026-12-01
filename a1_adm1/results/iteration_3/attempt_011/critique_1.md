# Critique of program.py (margin_at_high_load)

Evidence: RESULT.md (80 training episodes, seeds 6021-6100), the summary of seed 6037, and a read of program.py. Of the 80 episodes, one failed (6037). The mean net_methane over all 80 is 14678, and the one failure drags the mean down by about 1000 m3/d. 6037 is the only episode whose failure we have traced.

## 1. Stop the concentrate from climbing back while acids are high (highest gain)

Episode 6037, phase 7 (of 12 equal phases): the pH fell from 6.6-6.8 to 4.5, and max_total_vfa reached 16.4 kgCOD/m3. In the same phase the carbohydrate rate was cut to 7 and then rose to 157 at 9 m3/d per decision, while the true acids were 9-16 kgCOD/m3. That rise is the collapse's accelerator.

Cause, in program.py section 7:

```
if startup_frac > 0.25 or curr_carb < 110.0:
    max_release_up = CARB_RAMP_MAX
elif vfa_excess > 0.05 and vfa_rate > 0.05:
    max_release_up = 0.0
```

The first branch comes before the rule "never release upward while acids are above limit and rising", so below 110 m3/d the release is 9 m3/d per decision whatever the acids are. Once the cut has brought the rate under 110, the guard stops holding it down.

Change: check "vfa_excess > 0.05 and vfa_rate > 0.05" first, so that it sets max_release_up = 0 whenever acids are above the limit and rising, and keep the fast ramp only for the case with no excess. Check the startup case too, since the fast ramp is needed when the rate is low and acids are fine.

Measured: a copy with this order swapped (variant_release.py in this folder) gave mean 14896 on positions 0-15 against 14897 for program.py, with no failures in either. Those episodes never reached the collapse, so this measurement does not show that the change saves 6037. It only shows the change is neutral where no collapse occurs.

## 2. Remove the 380 floor on the washout relief (sludge)

Episode 6037, phases 7-12: sludge_rate sat at 380, 394 and 408 while true_x_ac, the acetoclastic methanogens, fell from about 1.8 to 0.05 kgCOD/m3. Dilution was about (408+84)/3400 = 0.145/d. The methanogens were washed out while the sludge was held high.

Cause, in section 8:

```
desired_sludge = max(380.0, desired_sludge - sludge_cut)
```

Under an acid surge this prevents the relief from taking the sludge below 380, so it cannot wash out less. The sludge term `TUNED["sludge_per_carb"] * max(curr_carb, ...)` also pushes the sludge back up to about 380 as soon as the concentrate rises again.

Change: let the relief go below 380, or make the floor relative to the dilution, so that the sludge is cut toward a dilution limit during a surge. Keep the existing rule that the relief acts only while the sludge is above a floor.

## 3. A rich seed needs a higher acid yield from the sludge (to check)

6037 had sludge_carbohydrates 1.34 and sludge_lipids 1.04, against 0.7-1.4 for the others. The acid yield a_sludge starts at the nominal 23.6, is adapted with gain 0.35 once per lab sample, and is clamped to [14, 36]. For a rich seed the forecast is therefore low for the first days of the episode. I did not confirm this from a trace, since I could not reproduce 6037 with play.py (its position in the experiment list is unknown). Check it with a trace before acting on it.

## 4. Margin fails are a load shortfall, not a guard failure (secondary)

Episodes 6030, 6040 and 6078 pass the pH and acid margins but reach net_methane 12482, 12401 and 12397, just under the subgoal's 12500. Their sludge_rate sits at the 450 cap and carbohydrate_rate averages 130-145. Raising the carbohydrate ramp or the sludge cap would help these, but only after item 1 is fixed, since a higher load is what sent 6037 over.

The fast_start check fails in 14 of 80 episodes, all of them at net_methane 16.6-17.4k with carbohydrate near 200. I did not find its threshold in the files here, so I cannot say what to change for it.

## Not done

- No change was made to program.py.
- I played 49 of the 96 episodes: 1 (position 16), 16 for the baseline (position 0), 16 for the variant (position 0), and 16 for the baseline (position 32). 47 episodes and about 21 minutes were left when I stopped.
- Item 3 is not verified.
