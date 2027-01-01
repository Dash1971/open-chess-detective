# Score v2 · review a game locally

The [v2 scale and selective detection study](refinement/README.md) use the
[frozen Single detector](refinement/v2.json). The JSON identifies display version `v2`
and model version `v2`. The viewer also opens original v1 files with their
original numbers.

The command reads a standard game from PGN and writes JSON for the [interactive
reader](../study/review.html). Open the downloaded HTML file in a browser,
select **Open review JSON**, then choose your output. The reader works offline.
Keep the review on your computer. Positions and clocks can identify a game even
when no usernames appear.

## Run

Use Python 3.12, the [pinned external inputs](../REPRODUCE.md#inputs) and
Stockfish 18. For a single game the tournament dataset and Ponder checkpoint
are unnecessary. If skipping their two downloads, also skip their entries
(`full.parquet` and `ponder.pt`) in the input verification loop. The other
downloads provide the Maia3 79M policy, model source
and Tempo v1. You can also point PYTHONPATH at a checkout of Open Human Timing
at the documented commit alongside the directory containing the Maia3 modules.
Run from the repository root with the virtual environment active.

```sh
export PYTHONPATH="$T"
python -m score.review study/example.pgn "$T" --stockfish stockfish > "$T/review.json"
```

CPU is the default. Add `--device mps` for Apple Silicon or `--device cuda`
for a compatible GPU. The reference run used MPS. Input files must contain
one standard game from the starting position, with WhiteElo and BlackElo
between 600 and 2600. Only the main line is evaluated. Use standard TimeControl
headers in seconds with optional increment and post-move `[%clk H:MM:SS]`
comments. The headline score always uses moves. The four timing checks describe covered
decisions. A separate experimental `clock_score` requires complete clock coverage
and a known time control. We chose this presentation after comparing both
models at the low tail. Keep the reported comparison exploratory.
The clock records charged time, which can include lag compensation and rounding.

The JSON includes the version, ratings, time control and a separate object
for each color. The score is null below eight eligible moves. Plies start at 1.
Each finding links to one or more plies. Each reviewed decision includes the
pre-move FEN, played and preferred moves, alternatives, loss and timing range.
For a scored side, `review_plies` lists the three highest raw move values,
breaking ties chronologically. The `terms` map gives each ply's clipped
likelihood ratio divided by the number of eligible decisions. Take the
natural log of their sum to recover the raw game value. The separate
`clock_score` uses the original timed model with the updated scale, and
`clock_terms` contains its signed feature contributions. Neither output
estimates the probability of cheating.

## Rebuild the research

Use all the external files in [Reproduce](../REPRODUCE.md), plus the
[2024 evaluation games](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/evaluation.jsonl)
from Open Human Timing. This study does not use Ponder. Three single-threaded
Stockfish workers and the pinned model run locally. The chess program is
installed separately. No games are sent to a service.

```sh
curl -fsSL https://raw.githubusercontent.com/Dash1971/open-human-timing/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/evaluation.jsonl -o "$T/evaluation.jsonl"
python -m score.engine "$T" stockfish
python -m score.policy "$T" mps
python -m score.experiment "$T" "$T/v1"
python -m score.refinement.study "$T" "$T/refinement"
python -m unittest -v
```

The score.experiment command reproduces the original v1 study. Compare its
five CSVs and v1.json with this directory. See [v2 reproduction](refinement/README.md#reproduce)
for the new display and detector comparison.
Inference backends and Stockfish binaries can affect close rankings. The
original two studies used the supplied ChessFraud engine lines. They remain
separate experiments. The executable score instead uses a fresh engine search
because it needs a runner-up and must accept games outside the benchmark.

## How the evidence works

Skip the first 20 plies and positions with only one legal reply. At each
remaining position ask Stockfish for two lines with an 8,000-node budget
and a fresh 1 MiB hash. For a move outside that pair, run a separate
3,000-node search restricted to it. Measure gaps from the mover's perspective,
floor losses at zero and map a forced mate to ±10,000 centipawns. This fast
search can miss deeper resources. Maia uses eight board states, both ratings
and a softmax over legal moves. These probabilities are model estimates.
Platform ratings are used as supplied without cross-platform conversion.

| Check | Rule | Opportunity |
|---|---|---|
| Engine-like moves | Engine first choice with Maia probability ≤10% | All eligible decisions |
| Hard finds | First choice with probability ≤5% and a gap ≥100 cp to the second choice | All eligible decisions |
| Unusually slow | Took longer than Tempo's 99th percentile | Engine choice has ≥80% probability, at least 10 seconds left |
| Snap decisions | Faster than the 10th percentile | Engine-like, gap ≥50 cp and at least 10 seconds left |
| Time variance | Population standard deviation divided by mean ≤0.25 | At least 12 decisions with ≥10 seconds left, averaging ≥1 second |
| Perfect scrambles | Four successive losses ≤10 cp each, with at least one engine choice below 50% probability | Four consecutive decisions all starting below 10 seconds |

Scramble windows cannot bridge a skipped move. Overlapping hits merge into
one passage. A check can have zero hits, a finding, or no opportunity.
The thresholds are design choices. We estimate timing quantiles from 200
deterministic Tempo draws balanced across five styles. These are marginal
position forecasts. The middle 80% shown on the board uses the 10th and 90th
percentiles. The slow check uses the more extreme 99th percentile.

### Current score

The [v2 study](refinement/README.md) describes the selected Single model
and its alternatives. A logistic model combines Stockfish agreement, the
gap between lines, Maia probabilities and related features. Subtract the
training log odds, then rank each move against unassisted reference moves.
For the side score, clip each log ratio to ±6, exponentiate, average over
eligible decisions and take the natural log. Compare with held-out negative
side values. The six checks remain available for explanation. They have no
fixed point deductions. No time input enters the headline model.

### Original score and clock comparison

For each move take −ln(max(Maia probability, 0.0001)). Multiply by one for
the best move, one half for an alternative losing at most 10 cp, and zero
otherwise. Rank this strength-weighted surprise against eligible moves from
negative game sides. This is the **move score**. Clocks do not change it.

The **side score** uses agreement, excess agreement above Maia's expectation,
near-best and error rates, mean log loss capped at 300 cp before transformation,
mean surprise, mean weighted surprise, surprise on exact matches, peaks over
3, 5 and 8 decisions, and the first two check counts per decision. The experimental clock
model also uses the other four counts per decision, mean and spread of
log time residuals, their mean absolute successive change and their mean
product with excess agreement. Timing uses log(seconds + 0.2).
A standardized L2 logistic fit learns joint weights. Individual findings do
not subtract fixed points. A move can trigger several checks.

## What the numbers mean

For each raw evidence value let q be the proportion of reference values
below it, with half weight for ties. A higher rank indicates more unusual
play. On the updated [display scale](refinement/README.md#what-changed-on-the-scale)
the median maps to 88, the 90th percentile to 55 and the 99th to 10.
At and above the 99th percentile, we keep the original v1 formula
100 × (1 − q¹⁰). Round once to a whole number. A 100 can result from
rounding, and the number cannot establish intent.

Evaluate 49 outer player holdouts, excluding both sides of all games involving
the held player. Within each training pool, repeat that exclusion for five
groups to obtain reference values from out-of-fold negative game sides.
Refit on the outer training pool, score the held player using that reference
and repeat. No held player's labels enter the fit or reference for that test.
For new PGNs the selected detector uses the eligible training moves from
the full sample and a five-fold game reference. Its move reference uses
all eligible negative-side moves.
The original move AUC evaluates the raw, fixed move signal against move labels.
The check table reports descriptive co-occurrence, not causal attribution.

The [plan](PLAN.md) sets a low tail of 0–4. Its observed frequency depends
on how well training ranks transfer. The upper bound in results.csv assumes
independent sides, even though players repeat. The five conflicting labels
from the previous study remain as published. No threshold is certified for
accusations or enforcement. The Lichess sample is unlabeled and cannot be
used to estimate false alarms.

[Source credits and licensing](../REPRODUCE.md#sources-and-rights) ·
[Lichess open games, CC0](https://database.lichess.org/) ·
[Stockfish](https://stockfishchess.org/)
