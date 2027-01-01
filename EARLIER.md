# Open Chess Detective · first study

[Back to the score prototype](README.md)

Can a model of how people play chess help detect engine assistance? In the
first [ChessFraud](https://huggingface.co/datasets/artemlepin/chess-fraud)
experiment, **adding Maia3 to Stockfish nearly doubled the number of assisted
performances detected at six false alarms**, from 30 to 59. We found no clear
additional improvement in overall ranking from modeling how long people think.

[Study plan](PLAN.md) · [Methods](METHODS.md) · [Reproduce](REPRODUCE.md) · [AGPL-3.0-only](LICENSE)

## Follow-up · selective assistance

[Read the second study](SELECTIVE.md). With cutoffs learned from other players,
position likelihoods and scans for changes in play raised detection from
16 to 35 of 407 assisted performances. False alarms fell from six to five
among 603 negatives. All 35 detections involved at least 11 labeled moves.
Personal history and separate training on lighter assistance did not improve
detection of sparse cases. The observed false-positive rate was below 1%
overall, with material uncertainty across players.

## First study · five approaches on the same games

We analyzed 505 controlled 5+0 games played by 49 people. We scored White and
Black separately, giving 407 performances labeled assisted and 603 labeled
unassisted. Every prediction came from a model trained without any game
involving the player being scored. All five approaches used the same 28,060
decisions and the same type of classifier.

| Evidence available to the model | ROC AUC | Detected at 6 false alarms | Detected at 30 false alarms |
|---|---:|---:|---:|
| Stockfish | 0.741 | 30 / 407 | 87 / 407 |
| Stockfish + Maia3 | 0.828 | **59 / 407** | 175 / 407 |
| Stockfish + Maia3 + clock statistics | **0.829** | 48 / 407 | 190 / 407 |
| Same clock statistics plus Tempo v1 | 0.822 | 57 / 407 | 194 / 407 |
| Same clock statistics plus Maia3 Ponder | 0.822 | 48 / 407 | **195 / 407** |

ROC AUC measures how often a randomly chosen assisted performance ranks above
an unassisted one. The two right columns answer a different question. How
many assisted performances can we find if we accept false alarms on roughly
1% or 5% of unassisted performances? We measured these points retrospectively.
They do not establish a safe operating threshold for another chess site.

## What each addition contributed

**Maia3 improved the ranking.** A strong move that most people would find
carries different information from a strong move that few would choose.
Adding rating-conditioned move probabilities increased AUC by 0.0865
(95% paired player-bootstrap interval +0.0584 to +0.1141).

**The clock results depended on the cutoff.** Adding simple clock statistics
changed AUC by +0.0012 (−0.0075 to +0.0094). Beyond that baseline,
[Open Human Timing's Tempo v1](https://github.com/Dash1971/open-human-timing)
changed AUC by −0.0070 (−0.0157 to +0.0006) and Ponder by −0.0065
(−0.0139 to +0.0005). At 30 false alarms they detected four and five
additional cases respectively. These small differences need independent
confirmation. This experiment tested summaries of per-position forecasts.
It did not test a personalized model of a player's rhythm across games.

**Occasional assistance remains difficult to detect.** Of the 407 positive
performances, 299 had at least 11 labeled moves. Among the 29 with just one
to three labeled moves, each approach detected only one at six false alarms.
Even the strongest result at that cutoff missed 348 of 407 positive cases.

Five game labels disagreed with the recorded display of hints. Excluding those
five performances and refitting changed each AUC by less than 0.003 and
preserved the ranking. The tournament's unusually frequent assistance, its
specific hint interface and its single time control limit generalization.
These results cannot tell us the probability that an individual used an engine
in an ordinary online game. Do not use them to accuse or sanction players.

## Results and next question

* [Ranking, average precision and sensitivity to label discrepancies](results/scores.csv)
* [Paired differences with uncertainty intervals](results/differences.csv)
* [Detection counts by amount of assistance](results/operating.csv)

The priority for replication is Stockfish plus Maia3 on independent games
with known, infrequent assistance. This repository contains the research code
and aggregate results. See [sources and rights](REPRODUCE.md#sources-and-rights)
for the dataset and external models.
