# SPDX-License-Identifier: AGPL-3.0-only
"""Frozen adjustments derived solely from the two June aggregate tables."""

import csv
import json
import math
from bisect import bisect_left, bisect_right
from functools import lru_cache
from itertools import pairwise
from pathlib import Path

from score.detective import ANCHORS, load, review, scale
from score.review import COLORS, combine
from validation.analyze import games
from validation.measure import NoClock

from .sample import band, key

OUT = Path(__file__).parent
MODEL = load()
REF = MODEL['single']['reference']
SITES = ('lichess', 'chesscom')
METHODS = ('v2', 'rating_only', 'site_clock', 'joint')


def invert(score):
    if score <= ANCHORS[-1][1]:
        rank = (1 - score / 100) ** 0.1
    else:
        for (a, s), (b, t) in pairwise(ANCHORS):
            if score >= t:
                rank = a + (b - a) * (s - score) / (s - t)
                break
    x = rank * (len(REF) - 1)
    i = int(x)
    return REF[i] + (x - i) * (REF[min(i + 1, len(REF) - 1)] - REF[i])


def rank(value, ref=REF):
    return (bisect_left(ref, value) + bisect_right(ref, value)) / (2 * len(ref))


@lru_cache
def june():
    data = {}
    for name in ('rates.csv', 'upper-ratings.csv'):
        with (OUT.parent / 'validation' / name).open() as f:
            for row in csv.DictReader(f):
                k = row['source'], row.get('tc', 'all'), row['band']
                data[k] = int(row['scored']), invert(float(row['median'])), invert(float(row['q1']))
    return data


@lru_cache(None)
def shifts(site, tc, bracket, method):
    mid, hi = invert(88), invert(75)
    loc = spread = 0.0
    if method in ('rating_only', 'joint'):
        n, m, h = june()[site, 'all', bracket]
        _, ms, hs = june()[site, 'all', 'all']
        loc += (m - ms) * n / (n + 100)
        spread += (h - hs) * n / (n + 100)
    if method in ('site_clock', 'joint'):
        n, m, h = june()[site, tc, 'all']
        loc += (m - mid) * n / (n + 100)
        spread += (h - hi) * n / (n + 100)
    if method not in METHODS:
        raise ValueError(method)
    return mid, loc, max(1.0, 1 + (spread - loc) / (hi - mid))


def adjust(value, site, tc, bracket, method='joint'):
    if method == 'v2':
        return value
    mid, loc, width = shifts(site, tc, bracket, method)
    return mid + (value - mid - loc) / width


def replay(root, name):
    with (root / f'{name}.policy').open() as p, (root / f'{name}.engine').open() as e:
        policies = map(json.loads, p)
        for (i, g), (j, sf) in zip(games(root, name), map(json.loads, e), strict=True):
            assert i == j
            data = {}
            for m in sf:
                index, ply, probs = next(policies)
                assert index == i and ply == m['ply']
                data[ply] = probs
            yield g, combine(g, sf, data, NoClock())
        assert next(policies, None) is None


def score_games(root, name):
    site = 'lichess' if name == 'lichess' else 'chesscom'
    with (root / f'{name}.scores').open('w') as out:
        for g, rows in replay(root, name):
            focus = g['focus']
            result = review(rows[COLORS[focus]], MODEL)
            risk = math.log(math.fsum(result['terms'].values()))
            rating = g['ratings'][focus]
            tc, bracket = key(g), band(rating)
            values = {m: adjust(risk, site, tc, bracket, m) for m in METHODS}
            scores = {m: scale(v, REF) for m, v in values.items()}
            assert scores['v2'] == result['score']
            row = dict(
                group=g['group'],
                order=g.get('rank'),
                rating=rating,
                tc=tc,
                band=bracket,
                month=g.get('month'),
                q=rank(values['joint']),
                **scores,
            )
            print(json.dumps(row), file=out)


if __name__ == '__main__':
    import sys

    for name in sys.argv[2:]:
        score_games(Path(sys.argv[1]), name)
