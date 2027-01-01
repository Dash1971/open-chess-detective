# What five games tell us about fair-play closures

**Five games gave us more chances to spot unusual play. They also gave us
more chances to flag an unassisted player.** We compared 85 matched pairs
on Chess.com. Reviewing any jointly adjusted score of 0–4 found **21 of 85**
accounts closed for fair-play violations and **0 of 85** comparison accounts.
On a separate experiment with labeled unassisted games, the same rule
alerted **1.97%** of the time. It missed the sub-1% target.

[![Matched account counts and five-game false alarms on ChessFraud](windows.svg)](paired.csv)

[Game scores by rating and clock](GAMES.md) · [Original plan](PLAN.md) ·
[Follow-up tests](SENSITIVITY.md) · [Methods and reproduction](METHODS.md)

## What changed when we looked beyond the last game?

A closure is an account outcome. Chess.com keeps the [specific game evidence
private](https://support.chess.com/en/articles/9862558-why-is-my-chess-com-account-disabled).
We cannot tell which games prompted the action or whether it involved
engine use. A basic or premium account can also have received assistance.
The counts below measure how well the rules distinguish those groups.

| Review rule | Closed / 85 | Comparison / 85 | Unassisted five-game sets¹ |
|---|---:|---:|---:|
| Latest game, v2 | 9 (10.6%) | 0 | — |
| Latest game, rating only | 8 (9.4%) | 0 | — |
| Latest game, joint | 8 (9.4%) | 0 | — |
| Any of five, v2 | 24 (28.2%) | 1 (1.18%) | 3.96% |
| Any of five, joint | 21 (24.7%) | 0 | 1.97% |
| **Primary rule · two in the top 2%** | **12 (14.1%)** | **0** | **4.13%** |
| Fisher combined ranks | 17 (20.0%) | 0 | 4.50% |
| Two adjusted scores of 0–4² | 6 (7.1%) | 0 | 0.00% |

¹ Separate ChessFraud stress test. Five games from the same player, all
labeled unassisted. Average across 45 players, with equal weight per player.
There is no time order, so no latest game. Rounded from [the full results](bundles.csv).

² Exploratory follow-up after the first ChessFraud results. The other
multi-game rules were in the original plan. Joint means adjusted for
rating, platform and clock. Top 2% means unusually strong evidence against
the reference distribution. We evaluate the rules separately.

**Where the increase came from.** Checking five original scores picked up
15 more closed accounts and one more comparison account than checking
the latest game alone. Joint adjustment removed three closed accounts
and that comparison account from the five-game set. In the matched sample,
29 of 425 individual adjusted performances from closed accounts reached
review, compared with 0 of 425 from the other group. Those 29 performances
came from 21 people.

The primary repeat rule picked up eight closed accounts missed by the
latest v2 score and missed five it had caught. All 12 discordant pairs
favored the closure group (two-sided exact p = 0.00049). The association
with account status is clear in this sample. The false-alarm problem
remains. **Even zero alerts among 85 comparison accounts has a one-sided
95% upper limit of 3.46%** under independence.

## Does it catch selective assistance?

Consider one game with 1–10 labeled assisted moves among four unassisted
games from the same player. In the [exploratory stress test](bundles.csv),
32 players had enough games to form such sets. Reviewing any adjusted low
score flagged 6.91% of sets. The primary repeat rule flagged 2.37%.
Requiring two adjusted 0–4 scores flagged **none**. An alert can also
originate from an unassisted game in the set.

The strict rule's zero false alarms came at a substantial cost. It
selected fewer closed accounts than the latest v2 score alone. The
417,610 overlapping sets of unassisted games came from only 45 people.
Neither their number nor the observed zero can establish safety for
new players.

At single-game level, rating alone preserved **60 of 61** v2 detections
and reduced false alarms from **4 to 3 of 603**. It retained all four
selective hits and added none. The joint adjustment preserved 45 detections
and reduced false alarms to two. Both were below 1% observed in every
labeled band. **No band had enough evidence to establish the target.**
In September public games all four variants still sent 2 of 159 Chess.com
performances at 2200–2399 to review. [Read the rating and clock results](GAMES.md).

## Who qualified?

We checked 180 fresh explicit closure records against public profiles.
All 180 matched. Of these, 102 had five eligible games, 10 had one to
four, and 68 had none in the last two available archive months. The
comparison search yielded 87 full windows among 200 basic or premium
roster accounts. The 102 complete closure windows included 31 accounts
with at least one v2 alert, compared with one of the 87 comparison windows.

Matching retained 85 pairs, leaving 17 closed and two comparison accounts
unmatched. Median rating difference was 34 points, maximum 182. Each group
had 13 bullet, 47 blitz and 25 rapid players by most common speed. In 37
pairs the exact mix of clocks also matched. Closure games spanned February
2025 to December 2026. Comparison games were from September 2026. Differences
in dates, results and playing habits may affect the comparison.

| Median rating | Primary rule · closed | Primary rule · comparison | Upper 95% · comparison |
|---|---:|---:|---:|
| 600–1299 | 2/28 | 0/30 | 9.50% |
| 1300–1699 | 4/29 | 0/25 | 11.29% |
| 1700–1999 | 2/17 | 0/20 | 13.91% |
| 2000–2199 | 2/6 | 0/6 | 39.30% |
| 2200–2399 | 1/3 | 0/4 | 52.71% |
| 2400–2600 | 1/2 | No accounts | — |

Pairs can cross a rating boundary. In 71 pairs both players were in the
same band. The [extra titled sample](SENSITIVITY.md) yielded only one
complete window, so we left it unscored and outside this comparison.

**Recommendation.** Keep v2 unchanged. Use the positions as replay
suggestions. Treat rating adjustment as the next single-game candidate
for independent testing. A five-game alert needs validation on new,
supervised players across all bands before it could support a claim
about false alarms. No account status feeds the 0–100 score.

[Sampling counts](flow.csv) · [Complete windows](windows.csv) ·
[Every rule by band](accounts.csv) · [Paired tests](paired.csv) ·
[Back to Open Chess Detective](../README.md)
