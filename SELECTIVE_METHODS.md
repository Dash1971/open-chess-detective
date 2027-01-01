# Selective assistance · methods

[Plan committed before scoring](SELECTIVE_PLAN.md) · [Original experiment](METHODS.md)

This follow-up reuses the same 505 games and game labels. We have already seen
the first study's results, so this experiment cannot provide independent
validation. All 49 focal players are tested on games excluded from supervised
training. One observation is one side of a game. The four planned models use assisted-move counts only for evaluation.
The [post hoc fit](SPARSE_PLAN.md) additionally uses them to restrict training
positives. This restriction applies inside both levels of cross-validation. Few labeled moves are a proxy for sparse help.
The dataset cannot tell us why a player chose those particular moments.

## What changed

**Maia** reproduces the original eleven Stockfish and Maia3 79M summaries.
The following models build on each other. Each uses the same standardized
L2 logistic classifier with regularization strength 1, fit within a split.

**Position** compares two candidate distributions. With L legal moves and a
Maia probability p for the move, the human reference assigns h = 0.98p + 0.02/L.
A hypothetical consultation assigns 0.1h plus 0.2 for matching Stockfish at
depth 9 and 0.7 for matching at depth 15. Both additions apply if the choices
agree. Those weights are modeling assumptions. They are independent of the
recorded hint settings. For their ratio r, sum log(1 + f(r − 1)) over the
player's decisions for each assumed consultation fraction f of 5%, 25% and 75%.

The model also sees peak and top-three mean log ratios, surprise on matches
that differ from depth 1, agreement across depths 9 and 15 when depth 1 differs,
surprise on near-best alternatives, and near-best moves that differ from depth 1.
Near-best means losing at most 10 centipawns. The classifier learns how to
weight the summaries. None is a posterior probability of assistance.

**Change** scans consecutive windows of 3, 5 and 8 eligible decisions by
the focal player. It measures peak average log ratios, the strongest within-game
increase in log ratio and excess engine agreement, and the largest joint change
in log ratio and pace. Excess agreement is the depth-15 match indicator minus
Maia's probability of that choice. Pace is observed log(seconds + 0.2) minus
the expected value from 200 seeded Tempo v1 samples. For a window of length
w among n moves, the contrast is its mean minus the whole-side mean times
sqrt(wn/(n − w)). A full-length window contributes only a peak. For the joint
measure we multiply the log-ratio contrast by the absolute pace contrast.
Every side undergoes the same search. The winning window is not a move label.

**Personal** uses the player's median game summaries in tournament 4 as an
unlabeled profile for tournament 5, requiring at least three reference games.
The seven differences from the median cover excess agreement, log loss,
surprise on engine matches, mean log ratio, mean and standard deviation of
pace residuals and their average absolute successive change. We retain all
reference performances regardless of their assistance status in the primary
analysis. A contaminated reference could hide a change. IDs define the two
events for this exercise. We do not assume a known order within either event
or claim a prospective time split.

Training without a profile uses zero differences. At prediction time the model
falls back to the Change score when a profile is unavailable. Personal has
its own pooled cutoff, so fallback decisions may differ. Rows marked
`all_history` show the same predictions and global rules restricted to players
with a profile. No subgroup threshold is chosen after seeing outcomes.

## False alarms

For each outer test player, remove all of their games from training, including
appearances as opponent. Split the remaining players into five deterministic
groups. In turn, train without any games involving the group, score each held
player's own sides and collect those scores for calibration. Exclude all held
games from training profiles at both levels. A held player's own profile may
use their unlabeled reference event. No supervised fit or cutoff sees outer
test labels. The inner split is nested in the outer training set.

For n inner negative scores and target t, take the ceil(nt)-th largest
negative and flag only scores strictly above it. This keeps the inner fraction
strictly below t, including ties. Refit on all outer training games and apply
the frozen cutoff to the held player. The main target is 0.5% with 0.9% as
a secondary check. These targets do not constrain the realized test rate.

The retrospective comparison uses the seventh highest held-out negative score
for the complete sample. It fixes the budget for interpreting the ranking and
cannot estimate deployment performance. All rules are rerun after excluding
five sides whose labels conflict with the displayed-hint field, including
their removal from the profile pool. The primary results use all sides.

`upper95_iid` is a one-sided exact binomial upper bound **if** performances
were independent. Repeated players, shared games and overlapping training
sets violate that assumption. This diagnostic cannot certify a population
false-positive rate. Paired AUC intervals use the original player bootstrap
with 5,000 shared resamples. They condition on fitted scores. Inspect the
paired counts because net differences can hide changes in which cases were
detected. Each output is an aggregate for this research dataset.
