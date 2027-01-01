# What we measured

We scored one player's performance in one completed game. The [plan](PLAN.md)
was committed before scoring. This is an exploratory comparison of five fixed
feature sets. It does not reproduce ChessCo's model or the ChessFraud paper's
training protocol.

## Sample and labels

We used the 505 controlled ChessFraud games, all at 5+0. No synthetic positions
were used to train or evaluate the detectors. Each of the 49 participants played
multiple games. The released player-game label marks 407 of 1,010 sides positive.
The tournament deliberately encouraged use of a hint tool in selected games,
so the sample's prevalence and the mechanics of asking for help are specific to
this experiment.

The main outcome is `is_cheating_player_game`. Three negative sides have logged
hints and positive move labels. Two positive sides have positive move labels but
no displayed hint recorded. We also refit every fold excluding those five sides,
leaving 405 positives and 600 negatives. We use `is_cheating_move` counts over
the entire game only to break down sensitivity after scoring. These counts can
include opening moves outside the feature window.

We replayed all moves, checking each position's pieces, side and castling
rights, and validated remaining clocks against elapsed time with a zero floor.
For the two moves where elapsed time exceeded the clock by under 0.08 seconds
we kept the supplied elapsed time. All five feature sets use the same decisions,
between 8 and 99 per game side. No Stockfish choice is supplied for plies 1–20.
We begin at ply 21 and remove positions with only one legal move.

## Predictors

All summaries are computed for the focal side. Rates and means use all eligible
decisions as the denominator. The Stockfish evidence is the dataset's existing
analysis. The other networks are frozen, with no fine-tuning on these games.

1. **Stockfish** uses depth-15 agreement, the fraction losing at most 10 cp,
   mean log(1 + cp loss), mean loss capped at 300 cp and the fraction losing
   at least 100 cp.
2. **Maia** adds the 79M policy with both ratings and eight boards, including
   the current board. Normalize over legal moves. Measure mean surprise
   (negative natural log probability, floored probability 0.000001), surprise
   weighted by near-best and exact matches, exact matches weighted by the
   rarity of the engine choice, excess agreement over Maia's expectation and
   the fraction of exact matches below 5% Maia probability.
3. **Clocks** adds the mean, standard deviation and mean absolute consecutive
   change of log(seconds + 0.2), fraction under one second, and correlations
   of log time with engine agreement, log remaining time (same offset) and
   Maia policy entropy. This baseline already includes a simple relationship
   between difficulty and pace.
4. **Tempo** adds timing residuals from the Open Human Timing v1 distribution,
   using policy entropy, legal choices, material, phase, ply and pre-move clock.
   For each position use the same 200 seeded draws, 40 per pace style. These
   are marginal forecasts without fitting a player's style or simulating an
   entire game.
5. **Ponder** adds the same summaries to Clocks using Maia3 23M Ponder's
   30 predicted time buckets instead of Tempo. The Ponder policy is unused.

For both timing models use the predicted mean of log(seconds + 0.2) and the
cumulative probability at the observed duration. Compute the mean, standard
deviation and mean absolute value of observed minus forecast log time, the
correlation of log time with forecast, correlation of residual with agreement,
standard deviation of cumulative probability, frequency outside the central
80% and mean agreement times centered cumulative probability. Undefined
correlations are set to zero.

## Estimation

Fit a separate standardized logistic regression for each design and each
held-out player. Both scaler and regression see only games without that player.
A game between A and B contributes one prediction under the A holdout and one
under the B holdout. Other games by B can be present when scoring A. Each
game side has equal weight. We use continuous decision scores, without tuning
cutoffs on a production population.

ROC AUC measures how often a positive ranks above a negative, giving half credit
for ties. AP is average precision. The 95% percentile intervals resample 49
focal players with replacement 5,000 times using shared draws across models.
They condition on fitted predictions, omit training uncertainty and do not
fully capture dependence between opponents. No multiple-testing correction
was applied.

At each false-positive cap we count predictions strictly above the next
negative score in descending order. This is a retrospective ROC comparison
using all held-out scores. The thresholds require outcome labels and cannot
serve as validated deployment settings. Small differences in the extreme tail
can reflect just a handful of games. A positive score is evidence for review
in this sample only.
