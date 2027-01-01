# SPDX-License-Identifier: AGPL-3.0-only
"""Account-level comparisons. No account status ever enters a score."""

import math
from collections import Counter, defaultdict
from statistics import median

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.stats import binomtest, chi2

from .adjust import REF
from .benchmark import rate
from .sample import BANDS, band

RULES = (
    'last_v2',
    'any_v2',
    'last_joint',
    'any_joint',
    'repeat',
    'fisher',
    'strict',
    'last_rating',
)


def speed(tc):
    return {
        '60+0': 'bullet',
        '180+0': 'blitz',
        '180+2': 'blitz',
        '300+0': 'blitz',
        '600+0': 'rapid',
    }[tc]


def accounts(rows):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row['group']].append(row)
    result = []
    for i, window in sorted(grouped.items()):
        if len(window) < 5:
            continue
        w = sorted(window, key=lambda d: d['order'])
        assert [d['order'] for d in w] == list(range(5))
        mix = Counter(d['tc'] for d in w)
        category = Counter(speed(d['tc']) for d in w).most_common(1)[0][0]
        rating = median(d['rating'] for d in w)
        q = [d['q'] for d in w]
        statistic = -2 * sum(math.log(max(1 - v, 1 / (len(REF) + 1))) for v in q)
        result.append(
            {
                'group': i,
                'rating': rating,
                'band': band(rating),
                'speed': category,
                'mix': mix,
                'last_v2': w[0]['v2'] <= 4,
                'any_v2': any(d['v2'] <= 4 for d in w),
                'last_joint': w[0]['joint'] <= 4,
                'any_joint': any(d['joint'] <= 4 for d in w),
                'repeat': sum(v >= 0.98 for v in q) >= 2,
                'fisher': bool(chi2.sf(statistic, 10) < 0.005),
                'strict': sum(d['joint'] <= 4 for d in w) >= 2,
                'last_rating': w[0]['rating_only'] <= 4,
                'middle': median(d['joint'] for d in w),
            }
        )
    return result


def match(cases, regular):
    # First maximize number matched, then minimize total distance in rating.
    # No difference in total clock mix can offset a single rating point.
    if not cases or not regular:
        return []
    penalty = (len(cases) + 1) * 201
    cost = np.full((len(cases), len(regular) + len(cases)), float(penalty))
    for i, c in enumerate(cases):
        for j, r in enumerate(regular):
            gap = abs(c['rating'] - r['rating'])
            if c['speed'] == r['speed'] and gap <= 200:
                distance = sum((c['mix'] - r['mix']).values())
                cost[i, j] = gap + distance / (5 * len(cases) + 1)
            else:
                cost[i, j] = 2 * penalty
    a, b = linear_sum_assignment(cost)
    return [(cases[i], regular[j]) for i, j in zip(a, b) if j < len(regular)]


def counts(groups):
    for cohort, rows in groups.items():
        for b in ('all', *BANDS):
            selected = [r for r in rows if b == 'all' or r['band'] == b]
            for rule in RULES:
                stats = rate(sum(d[rule] for d in selected), len(selected))
                if cohort.endswith('closed'):
                    stats['below_1pct'] = None
                yield dict(
                    cohort=cohort,
                    band=b,
                    rule=rule,
                    **stats,
                    gained_vs_latest=sum(d[rule] and not d['last_v2'] for d in selected),
                    lost_vs_latest=sum(d['last_v2'] and not d[rule] for d in selected),
                )


def contrasts(pairs):
    for rule in RULES:
        both = sum(a[rule] and b[rule] for a, b in pairs)
        x = sum(a[rule] and not b[rule] for a, b in pairs)
        y = sum(b[rule] and not a[rule] for a, b in pairs)
        p = binomtest(x, x + y).pvalue if x + y else 1.0
        yield {
            'rule': rule,
            'pairs': len(pairs),
            'both': both,
            'case_only': x,
            'reference_only': y,
            'neither': len(pairs) - both - x - y,
            'delta_pp': 100 * (x - y) / len(pairs),
            'two_sided_p': p,
        }
