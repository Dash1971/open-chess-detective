# Can we detect occasional assistance below 1% false positives?

**We improved detection of frequent assistance. We did not improve detection
of occasional assistance.** The model that scanned for changes in play caught
35 of 407 assisted performances with five false alarms in 603 unassisted
performances. All 35 involved at least 11 labeled moves.

[Study plan](SELECTIVE_PLAN.md) · [Methods](SELECTIVE_METHODS.md) · [Reproduction](REPRODUCE.md#selective-assistance-follow-up)

## What a cutoff learned from other players achieved

We returned to the same controlled ChessFraud games. One performance means
one player's side of one game. For each player we learned both the model
and the cutoff without any game involving them. We targeted 0.5% in training
to leave room below 1% when scoring new players. Counts in the last three
columns are detections grouped by labeled moves across the whole game.

| Approach | False alarms / 603 | Detected / 407 | 1–3 / 29 | 4–10 / 79 | 11+ / 299 |
|---|---:|---:|---:|---:|---:|
| Stockfish + Maia3 | 6 (0.995%) | 16 | 1 | 1 | 14 |
| Add position likelihoods | 5 (0.83%) | 31 | 0 | 0 | 31 |
| Also scan for changes in play | 5 (0.83%) | **35** | 0 | 0 | 35 |
| Also compare with personal history | 5 (0.83%) | 28 | 0 | 0 | 28 |
| Separate selective training experiment | 4 (0.66%) | 12 | 0 | 0 | 12 |

The change detector found 26 cases the baseline missed and lost seven the
baseline caught, including both cases below 11 moves. It removed one false
alarm and introduced none. Excluding five sides with conflicting labels and
refitting left the change detector at 35 detections and five false alarms,
now among 405 positives and 600 negatives.

**Why the original study reported 59 detections for Stockfish + Maia3.**
It selected the cutoff retrospectively to allow six false alarms on the
evaluated data. We reproduced that figure. At that same retrospective budget,
position likelihoods caught 62, change detection caught 72 and personal history
caught 58. The 16 versus 35 comparison above instead uses separate cutoffs
learned without the player being scored. Six false alarms in both baseline
experiments do not imply the same scores cleared each player's cutoff.

## What each research direction contributed

* **Position likelihoods** made the clearest contribution. ROC AUC rose
  from 0.8276 to 0.8387. The paired difference was +0.0112 with a 95%
  player-bootstrap interval of +0.0031 to +0.0192.
* **Changes within a game** raised AUC to 0.8424. The incremental difference
  of +0.0037 was uncertain (−0.0022 to +0.0096). The model caught four more
  cases at the main cutoff, all in the frequent group.
* **Personal history** reduced AUC slightly to 0.8412. History was available
  for 372 performances, only five with 1–3 labeled moves. In those 372 cases
  the personalized model caught 9 of 151 positives versus 10 with change
  detection. Both made 3 false alarms in 221 negatives (1.36%), above the
  target for that subgroup. The history included assisted play and came from
  a separate event. Its value with a longer verified history is unknown.

## Why the sparse cases matter

One or more labeled moves survived the opening and forced-move filters in
28 of 29 sparse cases. The eligibility rules alone cannot explain the misses.
A short burst of strong moves can also occur during unaided play.

After seeing these results we specified [one additional experiment](SPARSE_PLAN.md).
We trained the change detector only on negatives and positives with 1–10
labeled moves. It still missed all 108 such cases at the main cutoff. All
12 positives it identified during evaluation were in the frequent group.
Training on this small subset did not solve the problem.

## Can we rely on the false-positive rate?

No. Even assuming independent performances, the one-sided 95% upper bound for
5 out of 603 is 1.74%. These observations include repeated players and shared
games. The study cannot certify a population rate below 1%. Targeting 0.9%
in training produced seven false alarms for the baseline and eight each for
position, change and personal history, all above 1%. The extra selective fit
made six at this setting and caught only one case below 11 labeled moves.

The most useful next evidence would be an independent set of supervised
games with one to three logged consultations, more verified unassisted games,
and a separate history for each participant. These results do not support
individual accusations, sanctions or a calibrated cheating probability.

[All detection counts](selective-results/detection.csv) ·
[Paired changes](selective-results/paired.csv) ·
[Ranking and uncertainty](selective-results/ranking.csv)
