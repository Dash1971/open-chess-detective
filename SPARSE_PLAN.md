# One targeted follow-up after viewing the second experiment

The three additions detected no 1–10 cases at the main training-derived cutoff.
Of 407 positive training candidates, 299 have at least 11 labeled moves. Test
one explanation by restricting the positive training target to 1–10 labeled
moves. Retain every negative and use the exact Change features, scaler, penalty,
nested split and two calibration targets already specified. Remove frequent
positive sides only from fitting, never from evaluation. Keep the same
retrospective comparison and five-label sensitivity analysis. Report paired
changes against Change, including sparse and moderate counts. Do not select a
new threshold or tune the model after this comparison. This is a post hoc
analysis of a previously inspected dataset.
