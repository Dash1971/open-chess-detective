# First score prototype · design before inspecting results

Use the same 505 controlled ChessFraud games as the previous studies. Their
earlier results are known. Recompute strength using Stockfish 18 with two
lines and 8,000 nodes per fresh position. Spend another 3,000 nodes on the
played move if outside that pair. Use Maia3 79M with both ratings and eight
boards and Tempo v1 for marginal timing ranges. Skip the first ten moves of
each player and forced replies. Require eight eligible decisions for a score.

Compare a moves-only model with the same model plus clock summaries. Fit
standardized L2 logistic regression (strength 1) on side labels, using
agreement, rarity, loss, short runs and the six evidence checks. The move
indicator combines engine agreement and Maia rarity. Keep move and game
scores separate. The four clock checks cover slow obvious moves, quick hard
decisions, unusually even pace and precise runs in time trouble.

Use a leave-one-player-out assessment with both sides of held games excluded
from training. Calibrate against negative scores inside training using five
player groups as in the second experiment. The 0–100 scale is a nonlinear
reference rank. If q is the fraction below the current evidence value, with
half credit for ties, round 100 × (1 − q^10) to the nearest integer. Scores
of 0–4 are the prespecified low tail, targeting fewer than 1% of negatives.
A high score says little stood out. It cannot establish honest play.

Report score distributions, ROC AUC, false alarms, 1–3, 4–10 and 11+ labeled
moves, each check's incidence and missing evidence. Report the same frozen
score on all 5+0, 3+2 and 15+10 games in Open Human Timing's 2024 evaluation
sample, as a descriptive transfer check without assistance labels. No tuning
on the findings. Publish a frozen full-sample prototype and aggregate results.
