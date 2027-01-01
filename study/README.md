# How human was that move?

[Read the five-page PDF](review.pdf) or save the [single-file viewer](review.html)
and open it locally. The first two sections follow the selected game. The
last three contain the fixed research results. Select a player and use the
timeline, arrow buttons or a finding to inspect the board before each move.
The taller the bar, the more unusual the strength of the move. Drag the scale
slider in the fourth section to see how the same evidence translates to
original and updated scores. Imported v1 files keep their original scores.

**Open review JSON** reads the output of the [PGN scorer](../score/README.md).
The HTML needs no server or network connection. A review contains game
positions and times, so treat it as potentially identifiable.

## Recreate the figures and report

After following the [setup instructions](../score/README.md), run these
commands from the repository root with the reference inputs and Stockfish 18.

```sh
python -m score.review study/example.pgn "$T" --device mps > "$T/review.json"
python study/illustrate.py "$T/review.json"
```

The script reads [check counts](../score/checks.csv), [score distributions](../score/refinement/distribution.csv)
and the [histogram](../score/refinement/histogram.csv) and combines the example,
board artwork, [template](template.html), [research pages](pages.html) and
[viewer](viewer.js) into review.html. The opening illustration describes this
specific game. For other games, use the viewer's file picker. To reproduce
the PDF, open the default example in Chrome and print to A4 at 100%, with
background graphics on and browser headers and footers off.

## Credits

- [Example PGN](example.pgn) from the [Lichess open database](https://database.lichess.org/)
  (CC0) via [Open Human Timing’s 2024 evaluation sample](https://github.com/Dash1971/open-human-timing/blob/a46bbb13553588ed773b95ad7753d95ec8152a51/study/tempo/evaluation.jsonl),
  row 466 counting from zero. Player names and game identifiers are omitted.
  We selected this example to illustrate a rare choice with ordinary timing.
- Chess pieces by Colin M.L. Burnett (Cburnett), via
  [python-chess SVG](https://python-chess.readthedocs.io/en/latest/svg.html).
  See the [piece artwork](https://commons.wikimedia.org/wiki/Category:SVG_chess_pieces)
  and [library license](https://github.com/niklasf/python-chess/blob/master/LICENSE.txt).
- [Research input credits and rights](../REPRODUCE.md#sources-and-rights).
