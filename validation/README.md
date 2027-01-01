# Does a low score mean the same thing on both sites?

[Sampling plan](PLAN.md) · [Closure comparison](CLOSURES.md) · [Methods and reproduction](METHODS.md) · [All groups](rates.csv)

**The overall online review rate was 0.30%. We could not verify a
false-positive rate below 1%.** The clearest concern was the high end
of the Chess.com rating range. Three of 90 performances rated 2400–2600
landed in the lowest band.

We froze v2 and the 0–4 review band before collecting scores. In 2,719
new online games we selected one player per game. We scored **2,372**
distinct player accounts within their respective platforms. Another 347
sides had fewer than eight eligible decisions.

## What the public records can tell us

The review rate counts how often the score draws attention to a player.
To measure false positives, we would need to know which sides played without
assistance. Neither a public game record nor an open account establishes
that. We therefore test three questions separately.

1. How common are low scores on two different sites?
2. Do accounts closed for fair-play violations score differently in a
   matched comparison?
3. Does a modern online detector flag historical human play?

![Frequency of scores from 0 to 4, separated by site, rating and time control](review-rates.svg)

## Platform results

| Site | Scored / sampled | Median | Middle half | Scored 0–4 | Rate | 95% upper limit |
|---|---:|---:|---:|---:|---:|---:|
| Lichess | 1,200 / 1,383 | 91 | 78–96 | 2 | 0.167% | 0.524% |
| Chess.com | 1,172 / 1,336 | 88 | 72–95 | 5 | 0.427% | 0.895% |
| Combined | 2,372 / 2,719 | 89 | 76–96 | 7 | 0.295% | 0.554% |

The upper limits assume independent observations and refer to review
frequency. On Chess.com the sampled players can share opponents. On
Lichess we excluded any repeated participant. Both samples are deliberately
balanced by rating and time control. They do not estimate site-wide traffic.

Giving the 15 rating-by-clock cells equal weight gave rates of 0.17%
and 0.45% respectively. The five Chess.com alerts came from five different
opponent archives out of 85 contributing to scored games. Resampling
whole archives gave a 95th percentile of 0.74%. Excluding four aborted
Chess.com games left 5 of 1,168 (0.43%) in the review band.

The original model placed 1,460 online scores at 100. V2 placed only
67 there. Of the seven v2 reviews, three were also in the original
review band. The original detector had no additional reviews. These
changes tell us how often the model invites scrutiny. They do not
tell us whether that scrutiny is justified.

[Equal-weight comparison](balanced.csv) · [Archive resampling](clusters.csv) · [Completed games](completed.csv)

### Where the distribution moved

| Group | Lichess median | Lichess reviews | Chess.com median | Chess.com reviews |
|---|---:|---:|---:|---:|
| 600–1299 | 91 | 1 / 400 | 86 | 1 / 400 |
| 1300–1699 | 91 | 0 / 400 | 89 | 0 / 393 |
| 1700–2600 | 90 | 1 / 400 | 87 | **4 / 379** |
| 1+0 | 92 | 1 / 240 | 92 | 0 / 240 |
| 3+0 | 93 | 1 / 240 | 89 | 2 / 240 |
| 3+2 | 89 | 0 / 240 | 83.5 | 0 / 240 |
| 5+0 | 91.5 | 0 / 240 | 82.5 | 1 / 212 |
| 10+0 | 89 | 0 / 240 | 85 | 2 / 240 |

The Chess.com 1700–2600 group exceeded 1% (1.06%). Six of the 30
rating-by-clock cells across the two sites also exceeded 1%, five with
just one alert. The highest planned cell was Chess.com 1700–2600 at
10+0, with 2 of 80 (2.50%). A single additional case can change the
conclusion in these small cells.

The ratings are local to each platform. The difference between two groups
can reflect the players sampled, the clock, game length or selection into
the sample. We did not recalibrate either site.

## The account closure test

We used explicit Chess.com fair-play closures. Generic closures, abuse
closures and the broad Lichess terms-of-service marker were ineligible.
The daily match rosters were only a way to find accounts. We examined
recent **live games** with the same five time controls as the main study.

Of 94 distinct flagged accounts on nine public team match rosters, we
sampled 60 without looking at scores. Of these, 34 had an eligible game
in the last two available archive months. We confirmed all 34 statuses
directly on their public profiles. Four of those games scored 0–4. The
median score was 74. The games spanned February 2025 to November 2026,
with 18 played at 10+0.

For 32 games we found a comparison account with basic or premium status,
matching by result and clock and minimizing the rating differences for both
players. Each account appears once in this comparison. No scores entered
the pairing.

| Matched accounts | Median | Middle half | Scored 0–4 |
|---|---:|---:|---:|
| Explicit fair-play closure | 74.5 | 48.75–94.25 | 4 / 32 |
| Basic or premium | 85 | 78.75–89.25 | 0 / 32 |

The closed account scored lower in **21 of 32** pairs, higher in 11,
with no ties. The median within-pair difference was −8 points. The
two-sided paired sign test gave **p = 0.110**. The direction is promising,
but this small comparison is inconclusive. The median absolute rating
differences were 24 points for the focal players and 20 for opponents.

Separately, we looked up the five players in the main Chess.com sample
whose games scored 0–4. All five profiles showed basic or premium status
at lookup. This post hoc check did not change the sample or the scores.
Those five cases deserve particular caution when interpreting a low score.

Chess.com [does not identify the specific games behind a closure](https://support.chess.com/en/articles/9862558-why-is-my-chess-com-account-disabled).
The [policy](https://www.chess.com/legal/fair-play) covers more than engine
assistance. A closed player may have played the sampled game unaided, and
a comparison player may have received help. Matching on outcome may also
mask an effect on winning. These figures cannot measure recall or the
probability of cheating in a particular game.

[Account groups](status.csv) · [Paired results](pairs.csv) · [Matching rules](CLOSURES.md)

## A historical warning

In 200 games from the 1976–79 Soviet championships, 381 sides were long
enough to score. These were strong players with recorded ratings from
2405 to 2600. A modern engine consultation is implausible in this setting.

| Scorer | Median | Scores 0–4 | Review rate |
|---|---:|---:|---:|
| Original | 26 | 16 / 381 | 4.20% |
| V2 | 29 | 38 / 381 | **9.97%** |

The 38 results came from 37 games. V2 introduced 27 low scores and removed
five. This is strong evidence against applying the online blitz reference
to elite over-the-board chess. The sample cannot isolate the reasons.
Strength, conditions, time for calculation and the meaning of the rating
all change together.

### What about the strongest online players?

After seeing the historical results we examined [narrower online rating
groups](upper-ratings.csv). At Chess.com 2400–2600 the median was **77.5**
with **3 of 90** in the low band (3.33%). Below 2400 the combined Chess.com
count was 2 of 1,082 (0.18%). At Lichess 2400–2600 we had only nine
observations. None scored 0–4. That sample is too small to support a
comparison between the sites.

This exploratory split suggests prioritizing a new high-rating sample
before assigning the same meaning to a low score across all rating bands.
It does not establish a new rating cutoff.

## What would establish a sub-1% false-positive rate?

A separate supervised set of genuinely unassisted players is necessary.
Even with independent trials and **zero** false alarms it takes 299 scored
negatives for a one-sided 95% exact upper limit below 1% in a single
population. With no alerts in 80 independent games the limit is still
3.68%. Claims for many subgroups at once require more evidence.

Keep the model and threshold fixed for a new supervised test. Include
logged selective assistance as a separate positive group. Retain the board,
replay suggestions and clock evidence for exploration. Never use a score
by itself for an accusation or sanction.

[Back to Open Chess Detective](../README.md)
