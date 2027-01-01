# External validation plan · locked before scoring

Freeze the detector, preprocessing and 0–4 review band at 8dc221c. No model
selection, threshold changes or fitting. Compare v1 and v2 on the same
eligible decisions. Earlier ChessFraud and 2024 Lichess results are known.

* Study rated standard games with both ratings 600–2600. Target up to 80
  scored focal sides per platform, control and focal rating band. Use
  1+0, 3+0, 3+2, 5+0 and 10+0, and 600–1299, 1300–1699 and 1700–2600.
  Keep the original eight-decision minimum. Count short sides separately.
* Lichess: take the first five million compressed bytes of the June 2026
  standard database. Shuffle complete games with seed 217. Select a random
  color per game. Do not repeat either player among selected games.
* Chess.com: use the public June 2026 archives of up to 232 accounts from
  the Chess.com Beta club's active roster, weekly first then monthly,
  joined before June. Select their opponents only, once per account, up to
  12 scored opponents per archive and control. Use seeded shuffling. Allow
  unfilled cells. Account for shared archive opponents in uncertainty.
* Check full move sequences against ChessFraud and the earlier Lichess
  evaluation file. Remove exact matches and subsequent duplicates. Do not
  use individual ratings as a common scale between the platforms.
* Separate stress test: take up to 200 shuffled, in-range games from the
  1976–79 Soviet championships (PGN Mentor). Evaluate both colors. This is
  an out-of-domain historical proxy for human play without modern engines.
  Never pool it with the online sample.

Report coverage, median, quartiles, ceiling and review counts per platform,
control, rating band and intersection. Report the pooled online rate, an
equal-cell comparison on shared cells, and a one-sided 95% exact upper bound
under independence. Check clustering by source archive on Chess.com.
Mark estimates at or above 1% even in small groups. Compare paired alerts.
Public game records have no verified assistance labels. They measure review
frequency, not sensitivity or false-positive rates. Publish aggregates only.
