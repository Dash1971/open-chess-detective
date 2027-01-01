# Does a rating adjustment keep false alarms below 1%?

**In this benchmark, yes by observed count. Across future players, we
do not know.** Rating alone removed one false alarm and lost one detection.
Adding platform and clock removed two false alarms but lost 16 detections.
Neither caught more selectively assisted games.

## ChessFraud · decisions with experimental labels

These are held-player predictions at 5+0. Each total counts one side of a
game. For adjusted scores we used the more conservative of the two site
mappings because ChessFraud has no matching platform label.

| Adjustment | False alarms / 603 | Detected / 407 | 1–3 moves / 29 | 4–10 / 79 | 11+ / 299 |
|---|---:|---:|---:|---:|---:|
| Frozen v2 | 4 (0.66%) | 61 (15.0%) | 0 | 4 | 57 |
| Rating | 3 (0.50%) | 60 (14.7%) | 0 | 4 | 56 |
| Site and clock | 2 (0.33%) | 42 (10.3%) | 0 | 3 | 39 |
| All three | 2 (0.33%) | 45 (11.1%) | 0 | 4 | 41 |

The baseline repeated the [earlier result](../score/refinement/README.md).
Even the two-error result has a one-sided 95% upper limit of **1.04%**
under independence. The 603 sides came from only 49 people. The table
below shows why a low overall rate is insufficient.

| Rating | Players | Unassisted sides | V2 false alarms | Rating | All three | Upper 95% for all three |
|---|---:|---:|---:|---:|---:|---:|
| 600–1299 | 1 | 12 | 0 | 0 | 0 | 22.09% |
| 1300–1699 | 14 | 127 | **2 (1.57%)** | 1 | 0 | 2.33% |
| 1700–1999 | 13 | 137 | 1 | 1 | 1 | 3.42% |
| 2000–2199 | 8 | 125 | 0 | 0 | 0 | 2.37% |
| 2200–2399 | 9 | 133 | 1 | 1 | 1 | 3.52% |
| 2400–2600 | 4 | 69 | 0 | 0 | 0 | 4.25% |

[Counts by rating and assistance level](benchmark.csv) · [Holdout design](METHODS.md)

## September 2026 · new public games

Here the number is a **review count**. A game can reach review for many
reasons. We do not know which games involved assistance. Each column uses
a site's own mapping. Brackets are local ratings and need not correspond
to the same playing strength on both platforms.

| Rating | Lichess v2 | Lichess joint | Chess.com v2 | Chess.com joint |
|---|---:|---:|---:|---:|
| 600–1299 | 0/200 | 1/200 | 1/200 | 1/200 |
| 1300–1699 | 0/200 | 0/200 | **4/200** | 1/200 |
| 1700–1999 | 0/200 | 0/200 | 0/200 | 0/200 |
| 2000–2199 | 1/200 | 1/200 | 0/176 | 0/176 |
| 2200–2399 | 1/185 | 1/185 | **2/159** | **2/159** |
| 2400–2600 | 0/97 | 0/97 | 0/74 | 0/74 |
| **All** | **2/1,082** | **3/1,082** | **7/1,009** | **4/1,009** |

Rating alone yielded 2 and 6 reviews respectively. Site and clock alone
yielded 1 and 5. **No version stayed below 1% in every site and rating
band.** The two Chess.com reviews at 2200–2399 came from separate archives
at 1+0 and 3+0. That band drew on only 12 archives. On Lichess at 5+0,
the joint adjustment increased reviews to 2/192 (1.04%). Across individual
rating and clock cells a single observation can exceed 1%.

After scoring we checked the seven distinct Chess.com accounts flagged
by any of the four methods. All seven showed basic or premium status.
This [post hoc check](status.py) cannot verify unassisted play. We
retained all seven observations.

The two highest groups deserve separate attention. At 2400–2600 the
Chess.com count fell from [3/90 in June](../validation/upper-ratings.csv)
to 0/74 in this sample even with the original scorer. The September
upper limit is still 3.97%. The month, archive sources and games all
changed. The zero count cannot be attributed to calibration.

[All cells and methods](public.csv) · [Archive dependence](archives.csv) ·
[Five-game comparison](README.md)
