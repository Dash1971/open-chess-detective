# Open Chess Detective

How unusual was this game for a human player? Open Chess Detective gives
White and Black separate **0–100 scores** and shows the positions behind
each one. Higher means the play looked more typical. The score cannot tell
you the probability that someone played honestly.

[Read the illustrated study · PDF](study/review.pdf) ·
[Download the interactive review](https://github.com/Dash1971/open-chess-detective/raw/refs/heads/main/study/review.html) ·
[Analyze a PGN](score/README.md) · [AGPL-3.0-only](LICENSE)

[![White scored 28 and Black 83. On move 41, White played d5 in 3.36 seconds, well inside the forecast.](study/example.svg)](study/review.pdf)

### Would you have played 41. d5?

Maia3 expected **Rxc6** about 72% of the time at these ratings. White pushed
a pawn instead. Stockfish preferred the push by 0.42 pawns over its next choice,
but Maia gave it just **0.4%**. The clock tells a quieter story. White spent
**3.36 seconds**, comfortably inside [Tempo’s](https://github.com/Dash1971/open-human-timing)
forecast range of 1.11 to 9.55 seconds.

That single move scored **0** after rounding. White's whole game scored
**28** across 40 decisions. The model weighs the evidence for every move
and suggests three to replay. In this game, **41. d5**, **20. Bg5** and
**24. Kg2** stood out most. This [Lichess game](study/example.pgn) has no assistance label.

**Try it offline.** Save [review.html](study/review.html) with GitHub's
download button and open it in a browser. Switch players, select a tall bar
or follow a finding back to the board. The example is built in. To review
your own game, run the [local scorer](score/README.md) and open its JSON file
in the same viewer.

## More room below 100

The original display rounded the first 59% of reference ranks to 100.
The new scale gives the middle performance **88** and the 90th percentile of
unusual evidence **55**. For the same rank, the highest 1% of evidence keeps
its original score. The slider in the interactive study lets you try both scales.

[![On 469 Lichess performances, 321 scores of 100 fell to 18 after updating the scale and detector.](study/distribution.svg)](score/refinement/README.md)

We separated the display change from the new detector on **288 Lichess games**.
Across the same 469 scored sides, the original system gave **321** scores of 100.
Changing the scale alone reduced that count to **12** without changing which
sides scored 0–4. With the new move detector as well, **18** scored 100 and
the middle half scored **77–96**. Another 107 sides had too few eligible moves.

These games have no assistance labels. The median was 92 at 3+2 and 5+0,
but 84 at 15+10. The reference comes from five-minute chess. Treat longer
games cautiously. The [external study](validation/README.md) adds fresh games from both sites.

## Does the score travel across sites?

We froze v2, then tested 2,372 new online performances across five time
controls and three rating bands. **Two of 1,200 on Lichess and five of 1,172
on Chess.com scored 0–4.** Both sites were below 1% overall. The games lack
verified assistance labels, so these are review rates. The true false-positive
rate remains unknown.

[![Scores of 0–4 by site, time control and local rating band](validation/review-rates.svg)](validation/README.md)

High ratings warrant caution. **Three of 90** Chess.com performances rated
2400–2600 reached review. In a separate historical stress test, 38 of 381
elite tournament performances from the 1970s did too.

## Can five games reveal more?

After a [32-pair pilot](validation/README.md), we checked **180 new
Chess.com fair-play closures** and matched 85 complete five-game windows
to comparison accounts. The latest v2 game reached review for **9 of 85**
closed accounts. Looking across five jointly adjusted games raised that
to **21 of 85**, with no alerts among the 85 comparison accounts.

[![Five-game review rules on matched Chess.com accounts and labeled unassisted games](calibration/windows.svg)](calibration/README.md)

The same five-game rule alerted **1.97%** of the time on a separate
stress test using unassisted ChessFraud games. A closure cannot tell us
which games involved help. We kept the scorer unchanged.

[Read the five-game study](calibration/README.md) ·
[See the results across six rating bands](calibration/GAMES.md)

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
has usable clocks. Adding timing to the new detector reduced the number
of assisted performances found from 61 to 20 while saving one false alarm.
We kept the main score independent of clock coverage.

## What improved in v2?

We evaluated both sides of 505 controlled 5+0 games from
[ChessFraud](https://huggingface.co/datasets/artemlepin/chess-fraud).
For each of 49 players, we withheld every game involving that person from
both training and calibration. We kept the [planned](score/refinement/PLAN.md)
review band at **0–4** throughout.

The new model learns from individual moves labeled assisted. It asks how much
better a single consultation could explain the moves, averaging the evidence
over all the moments when it could have happened. We also tested an alternative
that assumes a small chance of assistance on every turn.

| Detector | 1–3 moves | 4–10 moves | 11+ moves | Total found | False alarms |
|---|---:|---:|---:|---:|---:|
| Original | 0 / 29 | 2 / 79 | 32 / 299 | 34 / 407 | 3 / 603 |
| **Single consultation · v2** | **0 / 29** | **4 / 79** | **57 / 299** | **61 / 407** | **4 / 603** |
| Repeated opportunities | 0 / 29 | 0 / 79 | 70 / 299 | 70 / 407 | 2 / 603 |

We chose **Single** because it was the only candidate to improve detection
of 1–10 cases and overall detection in both the full and disputed-label
sensitivity tests while staying below 1% observed false positives. Most
of the gain came from frequent assistance. Just two players account for
all four selective detections. The difference of two cases is uncertain.

**Four false alarms in 603 unassisted performances is 0.66%.** The one-sided
95% upper bound is 1.51% even assuming independent observations. Players
repeat, and we compared several models on these games. We cannot guarantee
a rate below 1% in everyday play.

### A shortlist is useful even when the score misses

Among the 29 sides with only one to three labeled moves, the three replay
suggestions included a labeled move **16 times**, up from 13. No detector
placed any of those sides in the lowest band. Across all 108 selective cases,
the shortlist included a labeled move **84 times**, up from 80.

This comparison starts with games already known to contain assistance.
Every scored side gets three suggestions, including completely ordinary
performances. A high score also cannot rule help out. **27 assisted sides
scored at least 90**. Use the board to study a game. Never use these scores
to accuse or sanction a player.

The next test needs independent games with known, infrequent assistance
and enough unassisted players to measure rare false alarms.

## Explore the research

- [Updated scale and selective assistance study](score/refinement/README.md) · [Detection counts](score/refinement/detection.csv) · [Finding moves](score/refinement/location.csv)
- [How the scale works, exact thresholds and reproduction instructions](score/README.md)
- [Frozen v2 model](score/refinement/v2.json) · [Original model](score/v1.json) · [Original detection](score/results.csv) · [Score bands](score/bands.csv) · [Checks](score/checks.csv) · [Move signal](score/moves.csv) · [Lichess](score/transfer.csv)
- [First study · five approaches](EARLIER.md) — adding Maia3 to Stockfish raised detections from 30 to 59 at six retrospective false alarms.
- [Second study · selective assistance](SELECTIVE.md) — testing changes in play, personal history and training on lighter assistance.
- [Study files and artwork](study/README.md) · [Data and model credits](REPRODUCE.md#sources-and-rights)
