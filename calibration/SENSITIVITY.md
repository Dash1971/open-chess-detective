# Exploratory check after the ChessFraud replay

The [original plan](PLAN.md) remains primary. A follow-up on ChessFraud
grouped five games from the same held-out player. In sets with no assistance
labels, the repeat rule alerted 4.13% of the time when players received equal
weight. Fisher's rule alerted 4.50%. These overlapping combinations have no
chronology. They only measure how the rules behave on the available games.

Before scoring the Chess.com windows, add one conservative alternative.
Keep the requirement of two games and use the original 0–4 score cutoff
on the jointly adjusted scores for both. Compare it separately. Do not
combine it with the other rules. This choice is informed by ChessFraud,
so its results there need independent replication.

Also report the latest rating-only adjustment on the same accounts. It
retained 60 of the 61 original ChessFraud detections with one fewer false
alarm. All comparisons use the same frozen models and the same matches.
