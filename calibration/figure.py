# SPDX-License-Identifier: AGPL-3.0-only
"""Plot matched account rates beside the labeled five-game stress test."""

import csv
from pathlib import Path

from study.illustrate import COPPER, INK, TEAL, rect, svg, text

HERE = Path(__file__).parent


def figure():
    with (HERE / 'accounts.csv').open() as f:
        rows = {(r['cohort'], r['rule']): r for r in csv.DictReader(f) if r['band'] == 'all'}
    with (HERE / 'bundles.csv').open() as f:
        negative = next(
            r for r in csv.DictReader(f) if r['band'] == 'all' and r['category'] == 'unassisted'
        )
    n = rows['matched_closed', 'last_v2']['n']
    assert n == rows['matched_reference', 'last_v2']['n']
    art = rect(0, 0, 1060, 672, '#eff5f1', 18)
    art += text(36, 45, 'OPEN CHESS DETECTIVE     /     FIVE-GAME STUDY', 15, TEAL, weight=700)
    art += text(1020, 45, f'{n} MATCHED PAIRS     •     CHESS.COM', 15, INK, 'end', 700)
    art += text(34, 100, 'What changes when we look at five games?', 39, serif=True)
    art += text(
        36,
        137,
        'Each bar counts accounts that reached review. The sampled games have no assistance labels.',
        19,
    )
    art += rect(34, 172, 992, 300, '#ffffff', 13)
    art += text(54, 209, 'Review rule', 17, INK, weight=700)
    groups = [
        ('matched_closed', 'Fair-play closures', TEAL, 335),
        ('matched_reference', 'Comparison accounts', COPPER, 685),
    ]
    for _, label, color, x in groups:
        art += text(x, 209, label, 17, color, weight=700)
    rules = [
        ('last_v2', 'Latest game · v2'),
        ('any_v2', 'Any of five · v2'),
        ('any_joint', 'Any of five · adjusted'),
        ('repeat', 'Two in the top 2%'),
        ('fisher', 'Fisher combined ranks'),
        ('strict', 'Two scores of 0–4'),
    ]
    for i, (rule, label) in enumerate(rules):
        y = 246 + 40 * i
        art += text(54, y + 6, label, 18, INK, weight=700 if i == 3 else 400)
        for cohort, _, color, x in groups:
            cell = rows[cohort, rule]
            art += rect(x, y - 8, 181, 16, '#e4edeb', 4)
            art += rect(x, y - 8, 181 * float(cell['rate']), 16, color, 3)
            art += text(x + 200, y + 6, f'{cell["alerts"]} / {n}', 18, color, weight=700)
    art += rect(34, 493, 992, 148, '#133847', 13)
    art += text(
        54,
        529,
        'Separate test   /   Five unassisted games from the same ChessFraud player',
        20,
        '#fff',
        weight=700,
    )
    for i, (rule, label) in enumerate(
        [
            ('any_v2', 'Any v2'),
            ('any_joint', 'Any adjusted'),
            ('repeat', 'Two in top 2%'),
            ('fisher', 'Fisher'),
            ('strict', 'Two scores of 0–4'),
        ]
    ):
        x = 54 + 194 * i
        art += text(
            x,
            577,
            f'{100 * float(negative[rule]):.2f}%',
            32,
            '#ffd3ab' if float(negative[rule]) >= 0.01 else '#90ebc9',
            weight=700,
        )
        art += text(x, 607, label, 17, '#fff')
    art += text(
        36,
        660,
        'Average alert rates across 45 players. The five-game sets overlap. Zero observed alerts cannot establish a rate below 1%.',
        15,
    )
    (HERE / 'windows.svg').write_text(
        svg(
            1060,
            672,
            art,
            'Matched Chess.com accounts and a separate test of labeled unassisted games.',
        )
    )


if __name__ == '__main__':
    figure()
