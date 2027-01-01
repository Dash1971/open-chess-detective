# Second experiment · selective assistance below 1% false positives

This is a follow-up on the same controlled ChessFraud sample. The original
aggregate results are already known. Keep the published labels, 49 focal-player
holdouts and move eligibility. The primary outcome is the number of the 29
performances with 1–3 labeled moves detected, followed by the 79 with 4–10
and all 407. Distinguish sparse use from selective intent, which is unobserved.

## Four paired models

1. Reproduce Stockfish + Maia3 from the first study.
2. Add position-specific likelihood ratios. Contrast the probability of the
   played move under the frozen Maia3 policy against a hypothetical engine
   user who may follow depth 9 or 15. Mix low and high consultation rates.
   Include near-best moves, agreement across depths and engine choices that
   differ from the shallow search. These ratios are features, not calibrated odds.
3. Add scans for short runs of evidence and changes in accuracy and pace.
   Use windows of 3, 5 and 8 decisions, pre-move timing forecasts and
   adjacent or surrounding decisions. No hint locations enter the scans.
4. Add deviations from that player's unlabeled median move quality and
   timing in event 4 when scoring event 5. Use a minimum of three history
   games. No labels select the reference history. Report the paired comparison
   among returning players with history. Treat event IDs as a reference/target
   split since no within-event timestamps are supplied. Use the previous model
   when history is unavailable.

Use the original standardized L2 logistic regression for game classification.
No tuning or feature selection using test results. Compare the main models
again excluding the five sides with conflicting hint and outcome fields.

## Thresholds and evidence

Fit without the focal player on either side of any training game. Also exclude
those games from training players' histories. Within that training set produce
out-of-fold scores by holding out groups of players, removing their games from
the inner training set and histories as well. Use these inner negative scores
to set strict thresholds for each outer test player. Target 0.5% false positives
as the main rule to leave room below 1%. Also report a less conservative
0.9% target. Report failures to stay below 1% explicitly. Never adjust the
thresholds based on test outcomes.

For continuity also compare all scores retrospectively at six false alarms
among 603 negative performances. Do not describe retrospective results as
prospective. Report uncertainty, paired gains and losses, the number of
sparse cases with an observable assisted move, and the subset with a profile.
A measured rate below 1% on this sample cannot guarantee that rate elsewhere.
