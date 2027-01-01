# SPDX-License-Identifier: AGPL-3.0-only
"""Select Chess.com opponents independently of model outputs."""

import gzip
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

from .sample import band, key, old, valid
from .source import MATCHES, NEW


def read(root, kind, i):
    with gzip.open(root / f'{kind}{i}.gz') as f:
        return json.load(f)


def windows(root, kind, start, stop, filename):
    rows = [read(root, kind, i)['window'] for i in range(start, stop)]
    with (root / f'{filename}.games').open('w') as out:
        for window in rows:
            for g in window:
                print(json.dumps(g), file=out)
    print(filename, Counter(map(len, rows)))


def selected(root):
    excluded = set(json.loads((root / 'titled.json').read_text()))
    for match in MATCHES + NEW:
        data = json.loads((root / f'team{match}.json').read_text())
        for team in data['teams'].values():
            excluded.update(p['username'].lower() for p in team['players'])
    seen = old(root)
    for k in ('lichess', 'reference'):
        seen.update(
            tuple(json.loads(s)['moves']) for s in (root / f'{k}.games').read_text().splitlines()
        )
    candidates = []
    for i in range(245):
        archive = read(root, 'reference', i) if i < 200 else read(root, 'title', i - 200)
        candidates.extend((i, *item) for item in archive['pool'])
    random.Random(6103).shuffle(candidates)
    counts = Counter()
    for i, player, anchor, tc, pgn in candidates:
        if player in excluded:
            continue
        focus = 1 - anchor
        ratings = re.findall(r'^\[(?:White|Black)Elo "(\d+)"\]', pgn, re.MULTILINE)
        if len(ratings) != 2 or any(not 600 <= int(r) <= 2600 for r in ratings):
            continue
        bracket = band(int(ratings[focus]))
        cell = tc, bracket
        if counts[cell] >= 40:
            continue
        g = valid(pgn, focus, seen)
        if g:
            assert band(g['ratings'][focus]) == bracket and key(g) == tc
            g.update(group=i)
            yield g, player
            seen.add(tuple(g['moves']))
            excluded.add(player)
            counts[cell] += 1


def chesscom(root):
    counts = Counter()
    with (root / 'chesscom.games').open('w') as out:
        for g, _ in selected(root):
            print(json.dumps(g), file=out)
            counts[key(g), band(g['ratings'][g['focus']])] += 1
    print(sum(counts.values()), sorted(counts.items()))


if __name__ == '__main__':
    root, kind = Path(sys.argv[1]), sys.argv[2]
    if kind == 'reference':
        windows(root, kind, 0, 200, kind)
    elif kind == 'chesscom':
        chesscom(root)
    elif kind == 'case':
        batch = int(sys.argv[3])
        windows(root, kind, batch * 30, (batch + 1) * 30, f'case{batch}')
    else:
        raise ValueError(kind)
