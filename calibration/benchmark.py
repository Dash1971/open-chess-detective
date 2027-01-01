# SPDX-License-Identifier: AGPL-3.0-only
"""Replay the single v2 move model under the original nested holdouts."""

import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from threadpoolctl import threadpool_limits

from score.detective import MIN_MOVES, move_features, scale
from score.experiment import fit
from score.refinement.study import aggregate, folds
from validation.measure import save, upper

from .adjust import METHODS, OUT, SITES, adjust, rank, replay
from .sample import BANDS, band


def data(root):
    labels = defaultdict(list)
    for row in pq.read_table(root / 'full.parquet').to_pylist():
        labels[row['game_id']].append(row)
    for game, sides in replay(root, 'benchmark'):
        for color, rows in sides.items():
            raw = labels[game['key'] + '_' + color[0]]
            m = raw[0]
            flags = {r['half_move'] for r in raw if r['is_cheating_move']}
            assert len(rows) >= MIN_MOVES
            yield {
                'player': m['player_id'],
                'opponent': m['opponent_id'],
                'positive': m['is_cheating_player_game'],
                'n': len(flags),
                'band': band(m['player_elo']),
                'flags': flags,
                'rows': rows,
            }


def evaluate(items):
    y, p, opp = [np.array([d[k] for d in items]) for k in ('positive', 'player', 'opponent')]
    lengths = [len(d['rows']) for d in items]
    starts = np.cumsum(lengths) - lengths
    owner = np.repeat(np.arange(len(items)), lengths)
    x = np.array([list(move_features(m).values()) for d in items for m in d['rows']])
    labeled = np.array([m['ply'] in d['flags'] for d in items for m in d['rows']])
    positive = y[owner]

    def predict(train):
        mask = train[owner] & (~positive | labeled)
        prior = positive[mask].mean()
        odds = fit(x, positive, mask)[0] - np.log(prior / (1 - prior))
        return aggregate(odds, starts)[0]

    for outer, test, inner in folds(p, opp):
        calibration = np.full(len(y), np.nan)
        for train, valid in inner:
            calibration[valid] = predict(train)[valid]
        assert np.array_equal(np.isfinite(calibration), outer)
        reference = sorted(calibration[outer & ~y])
        raw = predict(outer)
        for i in np.flatnonzero(test):
            d = items[i]
            for method in METHODS:
                risk = min(adjust(raw[i], s, '300+0', d['band'], method) for s in SITES)
                d[method] = scale(risk, reference)
                if method == 'joint':
                    d['q'] = rank(risk, reference)
                    d['floor'] = 1 / (1 + len(reference))
    assert len(items) == 1010 and sum(y) == 407
    assert sum(d['v2'] <= 4 and d['positive'] for d in items) == 61
    assert sum(d['v2'] <= 4 and not d['positive'] for d in items) == 4


def rate(k, n):
    return {
        'n': n,
        'alerts': k,
        'rate': k / n if n else None,
        'upper95_iid': upper(k, n) if n else None,
        'below_1pct': k * 100 < n if n else None,
    }


def tables(items):
    for b in ('all', *BANDS):
        group = [d for d in items if b == 'all' or d['band'] == b]
        for label, lo, hi in [
            ('unassisted', 0, 0),
            ('assisted', 1, 999),
            ('1-3', 1, 3),
            ('4-10', 4, 10),
            ('11+', 11, 999),
        ]:
            sample = [
                d
                for d in group
                if (d['positive'] and lo > 0 and lo <= d['n'] <= hi)
                or (not d['positive'] and lo == 0)
            ]
            for method in METHODS:
                alerts = sum(d[method] <= 4 for d in sample)
                stats = rate(alerts, len(sample))
                if lo:
                    stats['below_1pct'] = None
                yield dict(
                    band=b,
                    label=label,
                    method=method,
                    players=len({d['player'] for d in sample}),
                    **stats,
                    added=sum(d[method] <= 4 < d['v2'] for d in sample),
                    removed=sum(d['v2'] <= 4 < d[method] for d in sample),
                )


if __name__ == '__main__':
    with threadpool_limits(1):
        items = list(data(Path(sys.argv[1])))
        evaluate(items)
        save(OUT / 'benchmark.csv', list(tables(items)))
        from .bundles import stress

        save(OUT / 'bundles.csv', list(stress(items)))
