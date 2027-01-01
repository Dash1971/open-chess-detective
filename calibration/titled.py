# SPDX-License-Identifier: AGPL-3.0-only
"""Supplemental, unmatched windows from the 45 September title seeds."""

import json
import sys
from collections import Counter
from pathlib import Path
from statistics import median

from .frames import read
from .sample import band, old, valid


def select(root):
    seen = old(root)
    for k in ('lichess', 'reference', 'chesscom'):
        for s in (root / f'{k}.games').read_text().splitlines():
            seen.add(tuple(json.loads(s)['moves']))
    complete = Counter()
    for i in range(45):
        opponents = set()
        ratings = []
        for other, focus, _, pgn in read(root, 'title', i)['pool']:
            if other in opponents:
                continue
            g = valid(pgn, focus, seen)
            if g:
                ratings.append(g['ratings'][focus])
                seen.add(tuple(g['moves']))
                opponents.add(other)
                if len(opponents) == 5:
                    complete[band(median(ratings))] += 1
                    break
    return complete


if __name__ == '__main__':
    print(select(Path(sys.argv[1])))
