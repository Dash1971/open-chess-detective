# Open Chess Detective

How unusual was this game for a human player? Open Chess Detective gives
White and Black separate **0–100 scores** and shows the positions behind
each one. Higher means the play looked more typical. The score cannot tell
you the probability that someone played honestly.

[Read the illustrated study · PDF](study/review.pdf) ·
[Download the interactive review](https://github.com/Dash1971/open-chess-detective/raw/refs/heads/main/study/review.html) ·
[Analyze a PGN](score/README.md) · [AGPL-3.0-only](LICENSE)

[![White scored 59 and Black 99. On move 41, White played d5 in 3.36 seconds, well inside the forecast.](study/example.svg)](study/review.pdf)

### Would you have played 41. d5?

Maia3 expected **Rxc6** about 72% of the time at these ratings. White pushed
a pawn instead. Stockfish preferred the push by 0.42 pawns over its next choice,
but Maia gave it just **0.4%**. The clock tells a quieter story. White spent
**3.36 seconds**, comfortably inside [Tempo’s](https://github.com/Dash1971/open-human-timing)
forecast range of 1.11 to 9.55 seconds.

That single move scored **0** after rounding. White's whole game scored
**59** across 40 decisions. The game score considers patterns across moves,
including short stretches of unusually strong play. It never treats one
surprise as proof. This [Lichess game](study/example.pgn) has no assistance label.

**Try it offline.** Save [review.html](study/review.html) with GitHub's
download button and open it in a browser. Switch players, select a tall bar
or follow a finding back to the board. The example is built in. To review
your own game, run the [local scorer](score/README.md) and open its JSON file
in the same viewer.

## Six ways to look at a game

Stockfish 18 estimates strength. Maia3 estimates which moves people at the
two players' ratings would choose. Open Human Timing estimates the range of
time they might spend. Each check points to the moves it describes.

| Check | What stood out? |
|---|---|
| Engine-like moves | An engine first choice that Maia gave at most 10%. |
| Hard finds | A rarer first choice, at least a pawn ahead of the alternative. |
| Unusually slow replies | An exceptionally long think in a position with an obvious move. |
| Snap decisions | An unexpectedly quick, strong move with a clear edge over alternatives. |
| Time variance | A strikingly even pace across at least 12 decisions. |
| Perfect scrambles | Four or more precise moves under ten seconds, including a less obvious position. |

![Engine-like moves appeared in 29.0% of unassisted and 67.6% of assisted performances. Hard finds appeared in 0.7% and 5.9%. Timing patterns were less distinctive.](study/checks.svg)

**Hard finds were informative but rare.** In assisted performances, 23 of
24 hard finds occurred on a move labeled assisted. Four unassisted
performances also included one. An ordinary engine-like move was much more
common, appearing in 175 of 603 unassisted performances.

**Clocks add context.** The four timing checks stay visible when the PGN
has usable clocks. We also tested a version that includes them in the score.
After comparing the results below, we chose the moves-only score for display
and kept the clock model as a separate experiment.

## How well did the score work?

We evaluated both sides of 505 controlled 5+0 games from
[ChessFraud](https://huggingface.co/datasets/artemlepin/chess-fraud).
For each of 49 players, we withheld every game involving that person from
both training and calibration. We set the lowest band at **0–4** in the
[study plan](score/PLAN.md) before running this comparison.

| Model | Score ROC AUC | Assisted sides scoring 0–4 | Unassisted sides scoring 0–4 |
|---|---:|---:|---:|
| Stockfish + Maia3 | 0.835 | **34 / 407** | 3 / 603 |
| Add clocks + Tempo | 0.836 | 18 / 407 | 3 / 603 |

The models ranked games similarly overall, but the difference mattered at
the bottom of the scale. The headline score caught **8.4%** of assisted
performances at an observed **0.50%** false-positive rate. Even assuming
independent observations, the one-sided 95% upper bound is **1.28%**.
Players repeat, and these results cannot guarantee a rate below 1%.

### Selective assistance is still the hardest case

| Moves labeled assisted in a performance | Found in the lowest band | Missed |
|---|---:|---:|
| 1–3 | 0 / 29 | 29 |
| 4–10 | 2 / 79 | 77 |
| 11 or more | 32 / 299 | 267 |

A high score cannot rule out assistance. **101 of 407** assisted performances
scored 90 or higher. The scale also compresses ordinary games. In an unlabeled
sample of 288 Lichess games across 3+2, 5+0 and 15+10, 321 of 469 scored sides
received exactly 100. Another 107 had fewer than eight eligible decisions and
remained unscored. We have no equivalent validation on Chess.com.

The next research priority is an independent set of games with known,
infrequent assistance and enough unassisted players to measure rare false
alarms. Treat this prototype as a way to explore positions. **Never use it
to accuse or sanction a player.**

## Explore the research

- [How the scale works, exact thresholds and reproduction instructions](score/README.md)
- [Frozen model](score/v1.json) · [Detection](score/results.csv) · [Score bands](score/bands.csv) · [Checks](score/checks.csv) · [Move signal](score/moves.csv) · [Lichess](score/transfer.csv)
- [First study · five approaches](EARLIER.md) — adding Maia3 to Stockfish raised detections from 30 to 59 at six retrospective false alarms.
- [Second study · selective assistance](SELECTIVE.md) — testing changes in play, personal history and training on lighter assistance.
- [Study files and artwork](study/README.md) · [Data and model credits](REPRODUCE.md#sources-and-rights)
