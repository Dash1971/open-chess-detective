# SPDX-License-Identifier: AGPL-3.0-only
"""Rebuild v1 and the public tables from pinned, externally stored inputs."""
from collections import defaultdict
import json
from pathlib import Path
import sys

import numpy as np
import pyarrow.parquet as pq
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

from compare import write
from selective import upper_bound
from .games import records
from .review import COLORS, Timing, combine
from .detective import CHECKS, MIN_MOVES, evidence, features, scale, signal

ROOT = Path(__file__).parent
BANDS = [(0,4), (5,49), (50,89), (90,100)]


def prepare(root):
    from itertools import groupby
    timer = Timing()
    with (root/'engine.jsonl').open() as ef, (root/'policy.jsonl').open() as pf, \
            (root/'sides.jsonl').open('w') as output:
        policies = {key: {i:p for _, i, p in group}
                    for key, group in groupby(map(json.loads, pf), key=lambda x:x[0])}
        for (key, game), (ek, sf) in zip(records(root), map(json.loads, ef), strict=True):
            assert ek == key
            sides = combine(game, sf, policies.pop(key, {}), timer)
            print(json.dumps([key, sides], allow_nan=False), file=output)
        assert not policies


def tables(root):
    labels = defaultdict(list)
    for r in pq.read_table(root/'full.parquet').to_pylist():
        labels[r['game_id']].append(r)
    train, outside = [], []
    games = dict(records(root))
    with (root/'sides.jsonl').open() as f:
        for line in f:
            key, sides = json.loads(line)
            for color, rows in sides.items():
                check = evidence(rows)
                g = games[key]
                info = dict(rows=rows, check=check, control=f"{g['base']}+{g['inc']}",
                            key=key, color=color)
                if key.startswith('lichess-'):
                    outside.append(info)
                    continue
                raw = labels[key+'_'+color[0]]
                m = raw[0]
                flags = {r['half_move'] for r in raw if r['is_cheating_move']}
                train.append(dict(info, player=m['player_id'], opponent=m['opponent_id'],
                                  positive=m['is_cheating_player_game'], n=len(flags), flags=flags))
    assert len(train) == 1010 and len(outside) == 576
    assert all(len(d['rows']) >= MIN_MOVES for d in train)
    assert all(r['time'] for d in train for r in d['rows'])
    return train, outside


def fit(x, y, mask):
    scaler = StandardScaler().fit(x[mask])
    reg = LogisticRegression(alpha=1., max_iter=2000).fit(scaler.transform(x[mask]), y[mask])
    weights = reg.coef_[0] / scaler.scale_
    intercept = reg.intercept_[0]
    return (x - scaler.mean_) @ weights + intercept, scaler.mean_, weights, intercept


def build(data, timed):
    design = [features(d['rows'], d['check'], timed) for d in data]
    x = np.array([list(row.values()) for row in design])
    y, p, opp = [np.array([d[key] for d in data]) for key in ('positive','player','opponent')]
    scores = np.full(len(data), -1)
    raw = np.full(len(data), np.nan)
    for focal in [*np.unique(p), None]:
        train = np.ones(len(data), bool) if focal is None else (p != focal) & (opp != focal)
        inner = np.full(len(data), np.nan)
        groups = np.random.default_rng(317).permutation(np.unique(p[train]))
        for held in np.array_split(groups, 5):
            valid = train & np.isin(p, held)
            subset = train & ~np.isin(p, held) & ~np.isin(opp, held)
            inner[valid] = fit(x, y, subset)[0][valid]
        assert np.isfinite(inner[train]).all()
        reference = sorted(inner[train & ~y].tolist())
        prediction, center, weights, intercept = fit(x, y, train)
        if focal is None:
            break
        test = p == focal
        raw[test] = prediction[test]
        scores[test] = [scale(v, reference, 'v1') for v in raw[test]]
    assert np.isfinite(raw).all() and min(scores) >= 0
    params = dict(reference=reference, center=dict(zip(design[0], center.tolist())),
                  weights=dict(zip(design[0], weights.tolist())), intercept=float(intercept))
    return params, scores, raw


def assess(data, name, scores, raw, out):
    y = np.array([d['positive'] for d in data])
    n = np.array([d['n'] for d in data])
    low = scores <= 4
    fp = int(sum(low & ~y))
    summary = dict(mode=name, auc=roc_auc_score(y, raw), score_auc=roc_auc_score(y, -scores),
                   false_alarms=fp, negatives=sum(~y), upper95_iid=upper_bound(fp, sum(~y)),
                   detected=sum(low & y), positives=sum(y))
    for tag, mask in [('sparse',n<=3), ('medium',(n>3)&(n<=10)), ('frequent', n>10)]:
        summary[tag] = sum(low & y & mask)
        summary[tag+'_total'] = sum(y & mask)
    out['results'].append(summary)
    for lo, hi in BANDS:
        band = (scores >= lo) & (scores <= hi)
        out['bands'].append(dict(mode=name, band=f'{lo}-{hi}', negative=sum(band & ~y),
                                 positive=sum(band & y)))


def checks(data):
    for key in CHECKS:
        for label in (False, True):
            group = [d for d in data if d['positive'] == label]
            eligible = [d for d in group if d['check'][key]['opportunities']]
            events = [(d, e) for d in eligible for e in d['check'][key]['events']]
            yield dict(check=key, assisted=int(label), sides=len(group), eligible=len(eligible),
                       flagged=sum(bool(d['check'][key]['events']) for d in eligible),
                       events=len(events), overlap=sum(bool(d['flags'].intersection(e)) for d,e in events))


def transfer(data, model):
    from .detective import review
    for tc in sorted({d['control'] for d in data}):
        subset = [d for d in data if d['control'] == tc]
        results = [review(d['rows'], model, 'v1') for d in subset]
        for key in ('score', 'clock_score'):
            s = [r[key] for r in results if r[key] is not None]
            yield dict(control=tc, mode=key, sides=len(results), scored=len(s), median=np.median(s),
                       low=sum(v <= 4 for v in s), high=sum(v >= 90 for v in s),
                       perfect=sum(v == 100 for v in s))


def study(root, dest):
    data, outside = tables(root)
    out = defaultdict(list)
    model = dict(version='v1', move_reference=sorted(signal(r) for d in data
                                                     if not d['positive'] for r in d['rows']))
    for name in ('moves', 'timed'):
        model[name], scores, raw = build(data, name == 'timed')
        assess(data, name, scores, raw, out)
    moves = [(r['ply'] in d['flags'], signal(r)) for d in data for r in d['rows']]
    y, strength = map(np.asarray, zip(*moves))
    out['moves'] = [dict(decisions=len(y), labeled=sum(y), signal_auc=roc_auc_score(y,strength))]
    out['checks'] = list(checks(data))
    out['transfer'] = list(transfer(outside, model))
    dest.mkdir(exist_ok=True)
    (dest/'v1.json').write_text(json.dumps(model, allow_nan=False, separators=(',',':'))+'\n')
    for name, rows in out.items():
        write(dest/(name+'.csv'), rows)


if __name__ == '__main__':
    path = Path(sys.argv[1])
    prepare(path)
    study(path, Path(sys.argv[2]) if len(sys.argv)>2 else ROOT)
