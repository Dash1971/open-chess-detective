# How to read and reproduce this comparison

[Study](README.md) · [Plan before scoring](PLAN.md) · [Exploratory additions](SENSITIVITY.md)

## What is being measured?

A game observation is the score of one player. An account observation is
one window of five games. A low score means the moves were unusual under
the reference model. Only ChessFraud supplies experimental assistance
labels. The public games and the account statuses answer different questions.

| Sample | A review means | Main limitation |
|---|---|---|
| ChessFraud | A detection or a false alarm against experiment labels | 49 people, all at 5+0, used in earlier model selection |
| Public games | A typical importer could see a score of 0–4 | Assistance status unknown, convenience sample |
| Chess.com accounts | A rule selected a player with a given public status | Action can concern other games and other forms of help |

Keep groups separate. A public review rate below 1% cannot certify a
false-positive rate below 1%. Scores never use handles, closure status,
outcomes or dates. The clock adjustment uses the time control only. The
[separate Open Human Timing checks](../score/README.md) stay unchanged.

## How the adjustments work

Use the [June overall and clock rows](../validation/rates.csv) and the
[finer upper bands](../validation/upper-ratings.csv). Undo the continuous
v2 display curve at the median and lower quartile, then linearly interpolate
the frozen reference evidence at those ranks. This approximates the original
values because the June scores were rounded. Call the reference evidence at
scores 88 and 75 **M** and **H**. They represent the median and 75th evidence
percentile. Higher evidence produces lower scores.

1. For rating alone, take each site's within-band difference from its own
   overall landmarks. For platform and clock, take each site's clock
   difference from M and H. Weight each difference by n / (n + 100), where
   n counts scored sides in the relevant June group.
2. Add the two median differences to get dM and the two upper differences
   to get dH for the joint variant. Omit the unused term in single variants.
3. Transform evidence x to M + (x − M − dM) / max(1, 1 + (dH − dM)/(H − M)).
   Reapply the original reference ranks and display. This can widen the
   reference spread or shift its center. It never tightens the spread.
   An adjustment can still move a score in either direction.

The original 0–4 rule is fixed. In [ChessFraud](benchmark.csv), refit the
v2 single-move model excluding each focal player on either side and build
a reference from five inner folds excluding held players. Follow the
[original study](../score/refinement/study.py) exactly for predictions.
For adjustments use the lower evidence of the two site mappings at 5+0
for each held side, then rank against that fold's original negatives.
The adjustment coefficients use published June aggregates and the full
v2 reference, which was itself built from ChessFraud. The refit holds out
players from prediction, but this transfer exercise cannot provide fresh
independent validation.

## September samples

* Shuffle the first 20,000,000 compressed bytes of the September 2026
  [Lichess rated standard archive](https://database.lichess.org/), after
  decompressing and removing the incomplete final record. Randomize color
  and exclude bots and repeated participants.
* Use the [Chess.com public API](https://support.chess.com/en/articles/9650547-what-is-the-pubapi-and-how-do-i-use-it).
  Draw up to 200 comparison accounts from team rosters and another 45
  from the combined IM and GM lists. Set aside comparison windows first.
  Shuffle remaining September games. Take the opponent's side once per
  player, excluding all sampled rosters and title seeds as focal players.
  Several opponents can come from a single archive. Focal accounts differ
  between the window and public studies, but their opponent pools can
  overlap. Sampled accounts could have played in June too.
* Use completed standard rated live games, both ratings 600–2600, at least
  eight eligible decisions after move ten. Exclude duplicate move sequences
  across samples and prior model inputs. Cap each site, local rating and
  clock cell at 40 scored sides. Use seed 6103. Clocks are recorded as
  initial seconds plus increment. No weighting to platform traffic.
* [Public table](public.csv) includes empty cells with blank rates.
  [Archive diagnostics](archives.csv) resample whole contributing Chess.com
  archives 10,000 times. The 95th percentile is descriptive and degenerates
  to zero if no archive had an alert. It cannot bound an unseen tail.

## Accounts

The [rosters](source.py) are public World League matches. Remove everyone
on the nine rosters from the [first study](../validation/CLOSURES.md).
Use a single status group across appearances. Cases require the explicit
Chess.com fair-play closure status on the roster and matching account name
and status on the profile endpoint. Basic or premium roster status defines
the comparison pool. Generic closures and the broader
[Lichess terms-of-service marker](https://github.com/lichess-org/api/blob/master/doc/specs/schemas/User.yaml)
are excluded as labels. Chess.com [keeps the specific evidence private](https://support.chess.com/en/articles/9862558-why-is-my-chess-com-account-disabled)
and its [fair-play policy](https://www.chess.com/legal/fair-play) covers
multiple kinds of assistance.

Search the two most recent available archive months for each case and
September 2026 for each comparison account. Take the last five eligible
games against distinct opponents in reverse completion order. Dates may
differ substantially. Last activity does not tell us when enforcement
occurred. Roster membership, differences in activity, incomplete archives
and requiring five games can all affect who qualifies. Daily team games
never enter the scorer.

Match complete windows without replacement on modal speed, breaking ties
in favor of the most recent tied speed. Treat 1+0 as bullet, 10+0 as rapid
and the three other clocks as blitz. Require median ratings within 200
points. Maximize the number of pairs, then minimize total absolute rating
gap, then differences in exact clock counts. A pair may straddle a band
boundary. Each account contributes to its own median rating band.

Compare single latest scores, any score of 0–4 in five games, two joint
ranks at least 0.98, and Fisher's combined statistic. Fisher uses the
upper tail 1 − rank floored at 1/(reference size + 1). Compare −2 times
the sum of their logarithms with a chi-square distribution on ten degrees
of freedom at 0.005. The ranks are discrete and games can be dependent,
so this is a heuristic. The stricter follow-up requires two jointly
adjusted scores of 0–4. Evaluate each rule separately. Use the exact
two-sided binomial test on discordant pairs. The comparisons are
exploratory and have no adjustment for multiple testing.

## What if only one game in five involved help?

The [bundles](bundles.csv) are a secondary stress test using **every**
unordered five-game selection per held ChessFraud player. Group by the
number of assisted games and the largest number of labeled moves in any
one game. The 1–3 group is a subset of 1–10. A random-game baseline
averages the five individual flags. Average results within player first,
then equally across players who have that scenario. Different scenarios
can contain different people. The combinations reuse games heavily and
have no time order. Never count them as independent trials.

## Precision

For k alerts in n independent trials the one-sided 95% exact upper limit
is the 95th percentile of Beta(k + 1, n − k), or 1 if all alerted. Blank
cells mean no data. Equality at 1% fails the target. Repeated players,
shared archives and matched samples limit the interpretation. Even with
zero false alarms, a single band needs at least 299 independent unassisted
observations. A conservative simultaneous 95% claim across six bands with
zero errors would require 477 per band using Bonferroni. Further splitting
by platform and clock raises the evidence requirement.

## Reproduction

Use Python 3.12, [pinned inputs](../REPRODUCE.md#inputs), the original
Open Human Timing source path, Stockfish 18 and the Maia3 model. As in
[June](../validation/METHODS.md), the Ponder checkpoint is unnecessary.
Use private scratch outside the checkout. Public endpoints and status
values change, so future reruns can draw different accounts. The reference
used Apple Silicon MPS and Stockfish 18 on macOS and Linux AVX2.

```sh
export PYTHONPATH="$T:$PWD/../open-human-timing"
python -m pip install zstandard==0.26.0
curl -fsSL https://raw.githubusercontent.com/Dash1971/open-human-timing/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/evaluation.jsonl -o "$T/evaluation.jsonl"
curl -fsSL --range 0-19999999 --max-filesize 20000000 https://database.lichess.org/standard/lichess_db_standard_rated_2026-09.pgn.zst -o "$T/sep.zst"
python -m calibration.sample "$T"
python -m calibration.source "$T"
python -m calibration.collect "$T"
python -m calibration.frames "$T" reference
python -m calibration.frames "$T" chesscom
python -m calibration.titled "$T"
for i in 0 1 2 3 4 5; do python -m calibration.frames "$T" case "$i"; done
for s in benchmark lichess chesscom reference case0 case1 case2 case3 case4 case5; do
  python -m validation.analyze "$T" "$s" engine
  python -m validation.analyze "$T" "$s" policy
done
python -m calibration.benchmark "$T"
python -m calibration.adjust "$T" lichess chesscom reference case0 case1 case2 case3 case4 case5
python -m calibration.results "$T"
python -m calibration.status "$T"
python -m calibration.figure
python -m unittest
```

The last commands write aggregate tables and artwork to this directory.
Keep all private inputs, identifiers, per-player results and APIs' raw
responses out of source control. Remove the working set after analysis.
