# Sampling and rerunning the external validation

[Main plan](PLAN.md) · [Account comparison plan](CLOSURES.md) · [Results](README.md)

## Freeze and independence

We locked the analysis at [8dc221c](https://github.com/Dash1971/open-chess-detective/tree/8dc221c).
The model files are checked by SHA-256 in [measure.py](measure.py).
The fixed 0–4 band, raw features, scale, Stockfish budgets, Maia3 network,
opening exclusion, forced-reply filter and eight-decision minimum are unchanged.
One optimization skips analyzing the unselected color while still replaying
every ply for the position history. The headline scores never use clocks.
We omitted the separate timing model to avoid doing unused work.

We compared full UCI sequences with all 505 ChessFraud games and the entire
2024 Open Human Timing evaluation file, and removed subsequent duplicate
sequences. The test games are independent of the previous score experiments
at this level. This does not rule out the same individuals appearing under
other handles, shared openings or overlap with external model pretraining.
The online samples were chosen without inspecting model scores.

## Sampling frames

* **Lichess.** The first 5,000,000 bytes of the June 2026 [rated standard
  export](https://database.lichess.org/) (CC0) contained 14,951 complete
  records before filtering, all from June 1 UTC. Discard the final partial
  record. Shuffle with seed 217 and draw one color per record. Exclude
  explicit bot titles and repeat appearances by either player. This narrow
  time window can overrepresent particular time zones and tournaments.
* **Chess.com.** Use the [published data API](https://support.chess.com/en/articles/9650547-what-is-the-pubapi-and-how-do-i-use-it)
  and the [Chess.com Beta club roster](https://api.chess.com/pub/club/chess-com-beta/members).
  Sort eligible names within the weekly and monthly lists, shuffle each
  with a single seeded generator, take weekly first and exclude duplicate
  index accounts. We used 232 public monthly archives. Shuffle each June
  2026 archive with seed 217 plus its zero-based index. Only score the
  other player, excluding all 232 index accounts. Each focal account can
  appear once. Cap scored opponents per archive and time control at 12.
  This samples opponents of a club, not a random cross-section of the site.
* **Historical stress test.** Shuffle the combined 1976–79 Soviet championship
  files from [PGN Mentor](https://www.pgnmentor.com/files.html) with seed 217.
  Keep the first 200 eligible standard games with both ratings recorded in
  range. Score both colors. These strong tournament performances predate
  modern chess engines. Format, players, rating scales and time budgets differ
  from online blitz, and some players appear many times. We have no logged
  assistance labels for these games.

For each public online site target 80 **scored** sides per combination of
clock and local rating band. Keep the number of short sides encountered on
the way to quota. A scored player's rating determines the band. Both ratings
must be 600–2600. We do not convert rating systems or interpret raw rating
differences between sites as skill differences. Excluded before counting
coverage are other clocks, malformed or unsupported games, repeat samples and
records skipped because a quota was full.

## How to read uncertainty

The unit is one player's side of one game. The observed rate divides scores
0–4 by all scored sides. A true false-positive rate instead divides false
alerts by verified unassisted sides. The public game files do not identify
that denominator. Overall rates reflect the sampled mix of games. We also
average over shared rating-by-clock cells with equal weights.

The one-sided 95% Clopper–Pearson upper limit in [rates.csv](rates.csv)
assumes independent Bernoulli trials with a common probability. Treat it
as a descriptive benchmark for review frequency. Quotas, repeated opponents,
shared events and viewing many subgroups limit inference. In [clusters.csv](clusters.csv)
we resample whole contributing Chess.com archives with replacement 10,000
times per group (seed 217). We report the 95th percentile of these rates.
This does not account for club selection. A resampled zero when no alerts
were observed gives no evidence that the underlying rate is exactly zero.
The historical binomial calculation ignores shared games and players.

### Additional diagnostics

After seeing the historical stress test and before seeing the main Chess.com
scores, we split the broad upper rating group at 2000, 2200 and 2400.
[Upper ratings](upper-ratings.csv) is exploratory. We also checked the
[completed games](completed.csv) separately after identifying four rated
Chess.com PGNs marked aborted with enough moves to score. After scoring, we queried the public profile status of all five
Chess.com accounts in the main review band. These extra checks leave the
planned analysis unchanged.

## Account comparison

The [supplement](CLOSURES.md) uses the explicit status field in public
Chess.com team match rosters. The sampled live game can differ from the
game that led to action. Chess.com [does not release the specific game evidence](https://support.chess.com/en/articles/9862558-why-is-my-chess-com-account-disabled)
and its [fair-play rules](https://www.chess.com/legal/fair-play) cover
several kinds of conduct. We exclude generic closures. The Lichess
[public user schema](https://github.com/lichess-org/api/blob/master/doc/specs/schemas/User.yaml)
describes a general terms-of-service flag, so we do not treat it as an
equivalent label.

Only eligible public games enter the comparison. Each comparison account
has a basic or premium public profile at lookup. Open status does not establish
honesty. Matching on result limits the contribution of the win rate but
may hide some effects of assistance. Months, player histories and selection
frames may differ. The paired sign test is two-sided and discards ties.
This is a test of association within these pairs. The separately selected
closed accounts never enter the online review-rate denominators.

## Reproduction

Use the Python 3.12 environment and pinned inputs in
[Reproduce](../REPRODUCE.md#inputs), plus Stockfish 18. The Ponder checkpoint
is unnecessary. If omitting it, also omit its hash check. Use a private
scratch directory outside the checkout. Run from the repository root.

```sh
export PYTHONPATH="$T"
python -m pip install zstandard==0.26.0
curl -fsSL https://raw.githubusercontent.com/Dash1971/open-human-timing/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/evaluation.jsonl -o "$T/evaluation.jsonl"
curl -fsSL --range 0-4999999 --max-filesize 5000000 https://database.lichess.org/standard/lichess_db_standard_rated_2026-06.pgn.zst -o "$T/lichess.zst"
for year in 1976 1977 1978 1979; do
  curl -fsSL "https://www.pgnmentor.com/events/SovietChamp$year.pgn" -o "$T/$year.pgn"
done
curl -fsSL -A 'OpenChessDetective/2 (research; https://github.com/Dash1971/open-chess-detective)' https://api.chess.com/pub/club/chess-com-beta/members -o "$T/beta.json"
python -m validation.archives "$T"
python -m validation.sample "$T" lichess historic chesscom
python -m validation.closures "$T"
python -m validation.closures "$T" verify
for sample in lichess historic chesscom closed; do
  python -m validation.analyze "$T" "$sample" engine
  python -m validation.analyze "$T" "$sample" policy
  python -m validation.measure "$T" "$sample"
done
python -m validation.measure "$T" tables comparison
python -m validation.closures "$T" alerts
python -m validation.figure
python -m unittest -v
```

Use a separate checkout for reproduction as the final table and figure
commands write the aggregate results in this directory. Do not publish
raw records, names, account status mappings or per-game results. The
Chess.com roster, archives and statuses are live. Repeating the protocol
can yield a different sample. This is a methodological reproduction, not a
promise of identical data. The reference used Apple Silicon MPS for Maia3.
Stockfish 18 ran on macOS and, for the main Chess.com sample, Linux AVX2.
Both builds returned byte-identical output on the same first 20 Lichess
games. Different binaries or inference backends can change close calls.
