# Score v2 · looking for selective assistance

[Plan recorded before fitting](PLAN.md) · [Study code](study.py) · [Scorer](../README.md)

## Results

**Single** met the [selection rule](PLAN.md). We required more detections
of 1–10 cases in both the full sample and the refit excluding five disputed
labels, no loss in overall detection, and strictly less than 1% observed
false positives in each sample. Selection used these results. Treat v2
as an exploratory prototype until it is tested on independent labels.

| Detector | 1–3 / 29 | 4–10 / 79 | 11+ / 299 | All / 407 | False alarms / 603 | Selective ROC AUC |
|---|---:|---:|---:|---:|---:|---:|
| Original | 0 | 2 | 32 | 34 | 3 | .649 |
| Critical positions | 0 | 2 | 17 | 19 | 2 | .638 |
| **Single** | **0** | **4** | **57** | **61** | **4** | **.691** |
| Burst | 0 | 2 | 34 | 36 | 3 | .704 |
| Mixture | 0 | 0 | 70 | 70 | 2 | .690 |
| Single with clocks | 0 | 1 | 19 | 20 | 3 | .649 |
| Burst with clocks | 0 | 1 | 24 | 25 | 5 | .669 |
| Mixture with clocks | 0 | 0 | 44 | 44 | 3 | .633 |

Selective ROC AUC compares the raw ranking for sides with 1–10 labeled moves
against negatives. Burst had the strongest ranking on that subset. Mixture
caught the most positives overall, exclusively cases with 11+ labeled moves.
At the fixed review band only Single improved selective detection.

**Small gains on sparse data.** Single retained both original 4–10 hits
and added two. The four hits belong to two players. For 1–10 cases the
paired change was +1.85 percentage points (player-bootstrap interval 0 to
+5.00). All methods missed all 29 sides with one to three labeled moves.
Of 603 negatives, two stayed in the low band, one left and two entered.
The four false alarms came from three players. The observed rate was 0.66%
and the one-sided 95% upper bound under independence was 1.51%.

After excluding disputed labels, Single found 4/106 selective and 61/405
overall at 4/600 false alarms. The refitted original found 2/106 and
33/405 at 3/600. This sensitivity test reuses the same tournaments.

**Where to look.** Among the 108 known selective sides, the first replay
suggestion identified a labeled move in 59 cases versus 56 originally.
The first three suggestions included a labeled move in 84 versus 80
(+3.70 percentage points, interval 0 to +7.87). Within the 29 lightest
cases the first suggestion declined from eight to seven, but the shortlist
improved from 13 to 16. Replay suggestions are provided on every scored
side, regardless of the score. They are unsuitable as independent alerts.

## What changed on the scale

The old formula gave 100 to any side up to roughly the 59th percentile of
evidence in the unassisted reference group. Rounding erased differences
among ordinary performances. The new scale uses simple landmarks.

| Evidence percentile | 0 | 25 | 50 | 75 | 90 | 95 | 99 | 100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original score | 100 | 100 | 100 | 94 | 65 | 40 | 10 | 0 |
| Updated score | 100 | 95 | 88 | 75 | 55 | 36 | 10 | 0 |

We count half of tied reference values below the current value, as before.
Interpolate linearly up to the 99th percentile, using the **unrounded**
old score of 100 × (1 − 0.99¹⁰) for that endpoint. Above it use the old
curve exactly. Round once to the nearest integer. This preserves the
entire 0–4 review band. For example, a score of 88 means the evidence was
near the middle of the reference group. It says nothing about intent.

The same transformation applies to move ranks, the headline side score and
the experimental clock score. A high score can mean a blunder. Accuracy and
typicality answer different questions. These landmarks are a display choice.

| 469 scored Lichess sides | Median | Middle half | Distinct scores | Exactly 100 | 0–4 |
|---|---:|---:|---:|---:|---:|
| Original model and scale | 100 | 98–100 | 48 | 321 | 1 |
| Original model, updated scale | 91 | 79–97 | 63 | 12 | 1 |
| **Single, updated scale** | **91** | **77–96** | **68** | **18** | **1** |

![Original and updated scores across the same games](../../study/distribution.svg)

The middle row isolates the display effect. We checked equality of review
decisions for every held-out side when changing only the scale. Changing
the detector can change the rank itself. In the CSVs, `v1`, `scale_only`
and `v2` refer to the three rows in order. The external games have no
verified assistance labels. The 15+10 median of 84 versus 92 at both
faster clocks warrants separate time-control validation.

## Can we find one or two consultations?

Each trial uses the same fresh Stockfish lines, Maia3 predictions and Tempo
forecasts as [the first prototype](../README.md). The training unit changes.
Earlier classifiers learned from whole-game labels. Here the move model
learns from **individual labeled moves** on positive sides and all eligible
moves on negative sides. We exclude unlabeled moves on positive sides from
the move fit. At prediction time the detector sees every eligible decision.
No hint fields, player names, tournament IDs or game results are inputs.

We run the following candidates against the original side classifier.

* **Critical positions** adds eight game summaries to the baseline. These
  include the strongest and average rare first choice weighted by the log
  engine gap, peak adjacent pair, top-three mean strength-weighted surprise
  and four interactions with pace or a change of pace.
* **Single** asks whether one consultation at any eligible point would
  better explain the game. It averages the move likelihood ratios over
  all positions before taking the log. A longer game has more opportunities.
* **Burst** asks the same question for three consecutive eligible decisions,
  multiplying ratios inside a window. Windows cannot cross sides or games.
* **Mixture** allows help anywhere with an assumed rate of 10% per decision.
  For each move ratio r, add log(0.9 + 0.1r). The rate is a design assumption.

We test the last three with and without clock features. Both versions use
a standardized L2 logistic fit, the same regularization as v1, on engine
agreement, runner-up and near-best indicators, loss, gap, Maia surprise
for the played and best moves, the most likely human move's probability
and interactions. The timed version adds log time, the gap from Tempo's
forecast and the player's own median residual, changes between decisions
and interactions with quality and rarity. These are post-game features.

Subtract the training log odds of a positive example from each move logit
to approximate a log likelihood ratio. Clip to ±6 before combining moves.
The independence assumptions are simplifications. A combination can help
rank games without yielding a calibrated probability.

## Evaluation safeguards

For each player, remove **both sides** of every game involving that player.
Use five inner groups of other players to construct negative references
with the same exclusions. Fit each model on the outer training set, rank
the held player's scores against its own reference, and count scores 0–4.
Refit everything without five sides whose hint records conflict with their
labels. Group sides by the number of labeled moves in the full game even
when those moves are outside the review window.

Report each detector separately. Combining their alerts would need another
false-positive assessment. Repeated players, shared games, comparisons of
several models and prior work on this benchmark all limit generalization.
A one-sided 95% exact binomial upper bound is shown for context under the
simplifying assumption that sides are independent.

The move-location test asks a separate question. Given a game side already
known to include 1–10 labeled moves, did its top one or top three reviewed
decisions contain at least one? Rank by raw move signal or held-out logit
before clipping or integer conversion, breaking ties chronologically. Keep
sides with no eligible labeled move in the denominator. This deliberately
uses a positive-only subset. It cannot measure the false-alarm rate.

For detection of 1–10 cases and move location we report paired differences
from baseline in percentage points. For each subgroup, resample the focal
players represented in it with replacement, keeping all their predictions
together. The central 95% of 5,000 draws (seed 9173) describes variation
across these players. We keep fits fixed. Shared games and model selection
remain sources of uncertainty. With rare events, resampling cannot estimate
the frequency of errors that never appeared.

## Reproduce

Run the [input setup and extraction](../README.md#rebuild-the-research)
through score.engine and score.policy. Use the same Python 3.12 environment,
pinned sources and external scratch directory. From the repository root run

```sh
python -m score.refinement.study "$T" "$T/refinement"
python -m unittest -v
```

Compare the resulting CSVs and [v2.json](v2.json) with this directory.
The frozen import model refits Single using all eligible training examples.
Its intercept already subtracts the training log odds. The side reference
uses negative predictions from five held-out player groups. The per-move
reference uses full-fit values from negative sides for display only.
Study outcomes and replay rankings come from outer holdouts. Only aggregate results are
published. Keep the per-game engine, policy and review files private.

- [Distribution](distribution.csv) and [histogram](histogram.csv) compare
  versions on held-out ChessFraud sides and the fixed Lichess sample.
- [Detection](detection.csv) includes false positives, the upper bound,
  group counts, raw and displayed ROC AUC and the number of distinct
  players involved in selective detections or false alarms.
- [Paired changes](paired.csv) reports gains and losses versus baseline.
- [Location](location.csv) reports hits among the first one or three moves
  suggested for review, conditional on the side being positive.
