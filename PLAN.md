# Open Chess Detective · first comparison

The question is whether human move probabilities and time forecasts improve
detection of logged assistance for one side of a completed game. Use the
controlled ChessFraud release, all 505 games at 5+0. The outcome is the released
player-game label. Keep both sides, including games where both sides requested
help. Use no player ID, opponent ID, tournament ID, result, accusation, hint log
or assistance setting as a predictor. Use ratings only in the frozen chess models.

Compare five feature sets with the same standardized L2 logistic regression
(C = 1, no tuning). Use the supplied Stockfish depth-15 choices and loss,
then add Maia3 79M move probabilities, then ordinary clock statistics.
Add Tempo v1 or Maia3 Ponder 23M separately to the third model. This tests
whether either timing forecast contributes beyond clocks already available.
Use decisions after the first 16 half-moves, excluding forced moves and missing
engine coverage. Report exclusions. Do not use the hint labels to select moves.

Hold out each focal player in turn. Remove all games involving that player from
training, even when the player was the opponent. Score that player's sides only.
Pool held-out predictions for ROC AUC (primary), average precision and observed
sensitivity at low false-positive rates. Compare paired AUC differences with
player-cluster bootstrap intervals. Examine sparse assistance separately using
the number of labeled moves only after scoring. Report the empirical tradeoff,
without recommending an enforcement threshold or converting scores into odds
for a different population.

This is exploratory research on a small, selected tournament population.
A new, independently collected sample would be needed for confirmation.
