# SPDX-License-Identifier: AGPL-3.0-only
"""Per-side summaries. The feature function never receives outcome labels."""
from collections import defaultdict
import json
from pathlib import Path
import random

import numpy as np
import pyarrow.parquet as pq
import tempo
import rhythm

from inputs import verify


def tempo_draws():
    # Common random numbers across positions, balanced across five pace styles.
    rng = random.Random(877)
    return [dict(style=s, game=rng.random(), block=rng.random(), u=rng.random())
            for _ in range(40) for s in rhythm.STYLES]


def add_times(row, centers, model, draws):
    inputs = {k: row[k] for k in ('ply', 'material', 'legal', 'entropy', 'left')}
    times = np.array([model.target(base=300, inc=0, **inputs, **d) for d in draws])
    q = row.pop("ponder")
    for name, support, prob in (("tempo", times, None), ("ponder", centers, q)):
        # Mean forecast on a log-time scale and percentile among predicted times.
        row[name] = np.average(np.log(support + 0.2), weights=prob)
        row[name + "_cdf"] = np.average(support <= row["sec"], weights=prob)


def corr(x, y):
    a, b = x - x.mean(), y - y.mean()
    den = np.linalg.norm(a) * np.linalg.norm(b)
    return a @ b / den if den > 1e-10 else 0.


def summaries(rows):
    def col(name):
        return np.array([r[name] for r in rows], float)

    hit, loss = col('hit'), col('loss')
    good = (loss <= 10).astype(float)
    sf = [hit.mean(), good.mean(), np.log1p(loss).mean(), np.minimum(loss, 300).mean(),
          (loss >= 100).mean()]
    surprise = -np.log(col('prob').clip(1e-6))
    rare = 1 - col('best')
    maia = [surprise.mean(), (surprise * good).mean(), (surprise * hit).mean(),
            (rare * hit).mean(), (hit - col('best')).mean(),
            ((surprise > np.log(20)) & (hit == 1)).mean()]
    t = np.log(col('sec') + 0.2)
    change = np.abs(np.diff(t)).mean() if len(rows) > 1 else 0.
    clock = [t.mean(), t.std(), change, (col('sec') < 1).mean(), corr(t, hit),
             corr(t, np.log(col('left') + 0.2)), corr(t, col('entropy'))]

    def timing(name):
        pred = col(name)
        residual = t - pred
        rank = col(name + '_cdf')
        return [residual.mean(), residual.std(), np.abs(residual).mean(),
                corr(t, pred), corr(residual, hit), rank.std(),
                np.mean((rank < .1) | (rank > .9)), np.mean(hit * (rank - .5))]

    return sf, maia, clock, timing('tempo'), timing('ponder')


def dataset(root):
    table = Path(tempo.__file__).parent / 'models/tempo.json'
    for path in (table, Path(tempo.__file__), Path(rhythm.__file__), root / 'full.parquet'):
        verify(path)
    model = tempo.Tempo.load(table)
    draws = tempo_draws()
    groups = defaultdict(list)
    with (root / 'predictions.jsonl').open() as f:
        centers = np.array(json.loads(next(f)))
        for line in f:
            row = json.loads(line)
            add_times(row, centers, model, draws)
            groups[row.pop('side')].append(row)

    # Labels and grouping metadata enter only after the forecast stage.
    sides = defaultdict(list)
    for row in pq.read_table(root / 'full.parquet').to_pylist():
        sides[row['game_id']].append(row)
    assert len(sides) == 1010 and groups.keys() <= sides.keys()
    features, info = [], []
    for side, moves in sorted(sides.items()):
        if side not in groups:
            continue
        r = moves[0]
        y = r['is_cheating_player_game']
        assert all(m['is_cheating_player_game'] == y for m in moves)
        n = sum(m['is_cheating_move'] for m in moves)
        hints = any(m['player_hint_shown'] for m in moves)
        info.append((r['player_id'], r['opponent_id'], y, n, hints != y,
                     len(groups[side]), side[:-2]))
        features.append(summaries(groups[side]))
    return [np.array(block, float) for block in zip(*features)], info
