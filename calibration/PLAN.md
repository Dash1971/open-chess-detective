# Calibration and repeat-play study · plan before scoring

Keep the v2 evidence model from 4306940. Use only the previous June
validation tables to design the adjustments. No tuning on this new sample.
At game level, compare unchanged v2, rating correction, site and clock
correction, and their combination. Retain the integer 0–4 rule.

* Use the median and 25th score percentile as robust landmarks. Convert to
  the raw v2 evidence axis by inverting the display and reference ranks.
  Estimate site-by-clock shifts and rating shifts relative to that site's
  overall distribution. Shrink differences toward zero with 100 pseudo-sides.
  Recenter and widen the upper evidence spread if needed. Never narrow it.
  Report six bands, 600–1299, 1300–1699, 1700–1999, 2000–2199, 2200–2399
  and 2400–2600. Preserve all five clocks from the previous study.
* Draw September 2026 games independent of the June games. Target up to
  40 eligible distinct focal accounts per cell on each platform. Use one
  player per Lichess game and one opponent per Chess.com archive game, no
  repeated focal players per site. Include a supplementary titled archive
  frame to improve coverage of high ratings. Report missing cells.
* Also recompute the 505 labeled ChessFraud games with the original nested
  player holdouts. Carry the stricter of the two sites' combined 5+0
  thresholds at each rating to this benchmark as a conservative sensitivity
  analysis. Report actual false positives by band and recall by labeled move
  count. This reuses the benchmark and cannot validate a platform's FPR.

## Explicit Chess.com closure study

Use fresh public World League rosters, excluding participants on all nine
rosters in the prior closure study. Shuffle with seed 6103. Sample up to
180 explicit fair-play closures, confirming status directly, and up to
200 basic or premium reference accounts. Analyze the last five eligible
live games available in the final two active archive months for cases.
Use September 2026 for comparison accounts. Exclude games with unknown
results, repeated opponents within a window and duplicate move sequences.
Do not infer an exact closure date or label individual games as assisted.

Compare full five-game windows per account. Match cases to different
reference accounts without replacement on modal speed (bullet, blitz or
rapid), median rating within 200 points, then nearest median rating and
similar clock mix. Do not match on outcomes across the window. Report
unmatched totals and paired results. Each account contributes once.

Compare latest-game v2, any v2 alert in five, latest corrected, any
corrected alert, and repeated unusually strong play. The primary account
rule requires at least two corrected games at or above the 98th evidence
percentile among five. A second exploratory rule combines the five
upper-tail ranks using Fisher's method at 0.005. Dependence and discrete
ranks make these heuristics. Measure actual alert counts separately at
game and account level. Never treat a closure as a game label, or a
regular account as verified unassisted. No change to the live scorer.

Report one-sided 95% exact upper limits assuming independence, including
zero and sparse groups, and flag all observed rates at or above 1%.
Do not combine several alerts or claim a sub-1% guarantee. No raw game,
profile, account identifier or score-level data in the public results.
