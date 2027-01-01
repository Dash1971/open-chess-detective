# SPDX-License-Identifier: AGPL-3.0-only
"""Exploratory same-player sets. Count overlapping sets only within players."""

from collections import defaultdict
from itertools import combinations

import numpy as np
from scipy.stats import chi2

from .sample import BANDS


def stress(items):
    players = defaultdict(list)
    for d in items:
        players[d['player']].append(d)
    stats = defaultdict(list)
    critical = chi2.isf(0.005, 10)
    for rows in players.values():
        b = rows[0]['band']
        assert all(d['band'] == b for d in rows)
        if len(rows) < 5:
            continue
        idx = np.array(list(combinations(range(len(rows)), 5)), dtype=np.int16)
        y = np.array([d['positive'] for d in rows])[idx].sum(axis=1)
        size = np.array([d['n'] if d['positive'] else 0 for d in rows])[idx].max(axis=1)
        q = np.array([d['q'] for d in rows])
        evidence = -2 * np.log(np.maximum(1 - q, [d['floor'] for d in rows]))
        single = np.array([d['v2'] <= 4 for d in rows])[idx]
        joint = np.array([d['joint'] <= 4 for d in rows])[idx]
        alerts = np.column_stack(
            (
                single.mean(axis=1),
                single.any(axis=1),
                joint.mean(axis=1),
                joint.any(axis=1),
                (q[idx] >= 0.98).sum(axis=1) >= 2,
                evidence[idx].sum(axis=1) > critical,
                joint.sum(axis=1) >= 2,
            )
        )
        for k in range(6):
            for label, mask in [
                ('unassisted', y == 0),
                ('max_1-3', (size > 0) & (size <= 3)),
                ('max_1-10', (size > 0) & (size <= 10)),
                ('any_11+', size > 10),
            ]:
                use = (y == k) & mask
                if use.any():
                    entry = (int(use.sum()), alerts[use].mean(axis=0))
                    for key in ('all', b):
                        stats[key, label, k].append(entry)
    for b in ('all', *BANDS):
        for (bracket, label, k), values in stats.items():
            if b == bracket:
                counts, prob = zip(*values)
                yield dict(
                    band=b,
                    category=label,
                    assisted_games=k,
                    players=len(prob),
                    overlapping_sets=sum(counts),
                    **dict(
                        zip(
                            (
                                'random_v2',
                                'any_v2',
                                'random_joint',
                                'any_joint',
                                'repeat',
                                'fisher',
                                'strict',
                            ),
                            np.mean(prob, axis=0),
                            strict=True,
                        )
                    ),
                )
