# Score v2 · plan before fitting the new detectors

This is exploratory work on the same 505 ChessFraud games. We know earlier
results. Keep the v1 feature extraction, player holdouts, five inner player
groups, eligibility and frozen v1 coefficients for scoring imported games.

## Display

Keep the exact v1 transformation from the 99th evidence percentile upward.
Below that, interpolate linearly from ranks 0, .25, .50, .75, .90, .95, .99
to scores 100, 95, 88, 75, 55, 36 and the old value at .99. Round as before.
These anchors are design choices, not estimates of fair play. Apply to both
side models and moves. Check every low-band assignment for equality. Compare
the ceiling, quartiles, number of distinct scores and score histograms for
held-out sides and the same 288 unlabeled Lichess games. No fitting to Lichess.

## Selective help

Replace the hand-written move indicator in an experiment with a supervised
move model. Learn to distinguish labeled moves on assisted sides from moves on
negative sides. Leave unlabeled moves on assisted sides out of that fit.
Use regularized logistic regression on engine quality, competing lines, Maia
rarity, interactions and a second variant adding current and local clock
patterns. No identities, results or hint metadata as predictors.

Compare three summaries of the prior-adjusted move logits for each variant.

* Single. Log mean likelihood ratio across decisions.
* Burst. Log mean likelihood ratio over blocks of three adjacent eligible
  decisions, adding log ratios within each block.
* Mixture. Sum log likelihood ratios assuming a 10% independent consultation
  rate. Cap individual log ratios at ±6 for all summaries.

Also test augmenting v1's game classifier with fixed position features for
decisive finds, short runs and their timing. Do not stack in-sample predictions.
Calibrate each detector separately with the v1 inner negative ranks. Use
0–4 throughout. Report comparisons, never take the union of alerts.

Count 1–3 and 4–10 detections separately and combined, alongside 11+, overall
recall, paired gains/losses, false alarms and uncertainty. Require strictly
less than 1% observed false alarms. Repeat excluding five disputed sides with
all models refitted. Check whether the top one and top three decisions include
a labeled move within lightly assisted games, independently of side detection.
Keep the original side model unless a candidate improves 1–10 detections
in both samples without lowering overall detections or exceeding the
false-positive limit. Report any choice as exploratory. No threshold tuning.
