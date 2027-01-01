# SPDX-License-Identifier: AGPL-3.0-only
"""Publish aggregates only. The working files remain private."""

import json
import sys
from collections import Counter
from pathlib import Path
from statistics import median

from validation.measure import cluster, read, save

from .accounts import accounts, contrasts, counts, match
from .adjust import METHODS, OUT, SITES
from .benchmark import rate
from .frames import read as archive
from .sample import BANDS, CONTROLS, old
from .source import CLOSED, players


def rates(site, rows):
    for tc in ('all', *CONTROLS):
        for b in ('all', *BANDS):
            group = [
                d for d in rows if (tc == 'all' or d['tc'] == tc) and (b == 'all' or d['band'] == b)
            ]
            for m in METHODS:
                n = len(group)
                yield dict(
                    site=site,
                    tc=tc,
                    band=b,
                    method=m,
                    **rate(sum(d[m] <= 4 for d in group), n),
                    archives=len({d['group'] for d in group}) if site == 'chesscom' else None,
                    median=median(d[m] for d in group) if n else None,
                    added=sum(d[m] <= 4 < d['v2'] for d in group),
                    removed=sum(d['v2'] <= 4 < d[m] for d in group),
                )


def public(root):
    rows = {s: read(root, s) for s in SITES}
    save(OUT / 'public.csv', [r for s in SITES for r in rates(s, rows[s])])
    uncertainty = []
    for b in ('all', *BANDS):
        for m in METHODS:
            data = [
                {'group': d['group'], 'v2': d[m]}
                for d in rows['chesscom']
                if b == 'all' or d['band'] == b
            ]
            if data:
                uncertainty.append(dict(band=b, method=m, **cluster(data)))
    save(OUT / 'archives.csv', uncertainty)


def audit(root):
    seen = old(root)
    for name in [*SITES, 'reference', *(f'case{i}' for i in range(6))]:
        games = list(map(json.loads, (root / f'{name}.games').read_text().splitlines()))
        assert len(read(root, name)) == len(games)
        for g in games:
            k = tuple(g['moves'])
            assert k not in seen
            seen.add(k)


def comparison(root):
    audit(root)
    cases = [r for i in range(6) for r in read(root, f'case{i}')]
    refs = read(root, 'reference')
    ncase, nref = map(len, players(root))
    flow = []
    for kind, rows, total, frame in [('case', cases, 180, ncase), ('reference', refs, 200, nref)]:
        hist = Counter(Counter(d['group'] for d in rows).values())
        hist[0] = total - sum(hist.values())
        confirmed = (
            sum(archive(root, kind, i)['status'] == CLOSED for i in range(total))
            if kind == 'case'
            else None
        )
        flow.append(
            dict(
                cohort=kind,
                frame=frame,
                attempted=total,
                closure_confirmed=confirmed,
                **{f'games_{i}': hist[i] for i in range(6)},
                games=len(rows),
            )
        )
    save(OUT / 'flow.csv', flow)
    a, b = accounts(cases), accounts(refs)
    pairs = match(a, b)
    left, right = map(list, zip(*pairs))
    groups = {'closed': a, 'reference': b, 'matched_closed': left, 'matched_reference': right}
    save(OUT / 'accounts.csv', list(counts(groups)))
    paired = list(contrasts(pairs))
    for r in paired:
        r['two_sided_p'] = format(r['two_sided_p'], '.9g')
    save(OUT / 'paired.csv', paired)
    detail = []
    for name, group in groups.items():
        ids = {d['group'] for d in group}
        cohort = cases if 'closed' in name else refs
        window = [d for d in cohort if d['group'] in ids]
        assert len(window) == 5 * len(ids)
        speeds = Counter(d['speed'] for d in group)
        detail.append(
            dict(
                cohort=name,
                accounts=len(ids),
                games=len(window),
                first_month=min(d['month'] for d in window),
                last_month=max(d['month'] for d in window),
                **{s: speeds[s] for s in ('bullet', 'blitz', 'rapid')},
                median_rating=median(d['rating'] for d in group),
                median_of_medians=median(d['middle'] for d in group),
                **{m: sum(d[m] <= 4 for d in window) for m in METHODS},
            )
        )
    save(OUT / 'windows.csv', detail)
    gaps = [abs(x['rating'] - y['rating']) for x, y in pairs]
    print('Absolute rating gap, median and max', median(gaps), max(gaps))
    print('Same band', sum(x['band'] == y['band'] for x, y in pairs))
    print('Same clock mix', sum(x['mix'] == y['mix'] for x, y in pairs))


if __name__ == '__main__':
    root = Path(sys.argv[1])
    public(root)
    if 'public' not in sys.argv[2:]:
        comparison(root)
