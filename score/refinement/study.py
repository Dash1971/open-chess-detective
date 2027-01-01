# SPDX-License-Identifier: AGPL-3.0-only
"""Held-player experiments. Replay score.engine and score.policy before running."""
from collections import defaultdict
from pathlib import Path
import json
import sys

import numpy as np
import pyarrow.parquet as pq
from sklearn.metrics import roc_auc_score
from threadpoolctl import threadpool_limits

from compare import write
from selective import upper_bound
from ..detective import features, load, move_features, move_log_ratio, review, scale, signal
from ..experiment import fit, prepare, tables

NAMES = ('baseline', 'critical', 'single', 'burst', 'mixture',
         'single_clock', 'burst_clock', 'mixture_clock')


def design(d):
    rows = d['rows']
    def col(name):
        return np.array([m[name] for m in rows], float)

    surprise = -np.log(np.maximum(.0001, col('prob')))
    hit = col('hit')
    gap = np.log1p(np.minimum(300, col('gap')))
    lead = gap * hit
    valuable = surprise * hit
    strength = np.array([signal(m) for m in rows])
    moves = np.array([list(move_features(m).values()) for m in rows])
    logtime = np.log([.2 + m['time']['seconds'] for m in rows])
    residual = logtime - [m['time']['expected_log'] for m in rows]
    relative = residual - np.median(residual)
    delta = np.diff(logtime, prepend=logtime[0])
    slow = np.maximum(relative, 0)
    fast = np.maximum(-relative, 0)
    clock = np.column_stack((moves, logtime, residual, slow, fast, abs(delta),
                             np.minimum(logtime, 0), hit*slow, hit*fast,
                             strength*slow, strength*fast, strength*abs(delta)))
    base = list(features(rows, d['check'], False).values())
    decisive = valuable * gap
    pair = strength[:-1] + strength[1:]
    extra = [decisive.max(), decisive.mean(), pair.max(), np.sort(strength)[-3:].mean(),
             (strength*slow).max(), (strength*fast).max(), (strength*abs(delta)).mean(),
             (lead*relative).mean()]
    return base, base + extra, moves, clock, strength


def aggregate(logits, starts):
    """All sides in one flat array. Do not let triplets cross sides."""
    z = np.clip(logits, -6., 6.)
    n = np.diff(np.r_[starts, len(z)])
    if min(n) < 3:
        raise ValueError('Need at least three decisions')
    single = np.log(np.add.reduceat(np.exp(z), starts) / n)
    triplets = np.zeros_like(z)
    triplets[:-2] = np.exp(z[:-2]+z[1:-1]+z[2:])
    triplets[starts[1:]-1] = triplets[starts[1:]-2] = 0
    burst = np.log(np.add.reduceat(triplets, starts) / (n-2))
    mixture = np.add.reduceat(np.log(.9+.1*np.exp(z)), starts)
    return single, burst, mixture


def folds(player, opponent):
    for focal in np.unique(player):
        outer = (player != focal) & (opponent != focal)
        groups = np.random.default_rng(317).permutation(np.unique(player[outer]))
        inner = []
        for group in np.array_split(groups, 5):
            valid = outer & np.isin(player, group)
            train = outer & ~valid & ~np.isin(opponent, group)
            inner.append((train, valid))
        yield outer, player == focal, inner


def evaluate(data):
    y, p, opp = [np.array([d[k] for d in data]) for k in ('positive', 'player', 'opponent')]
    base, critical, moves, clock, strength = zip(*map(design, data))
    side_inputs = [np.asarray(base), np.asarray(critical)]
    move_inputs = [np.vstack(moves), np.vstack(clock)]
    lengths = list(map(len, moves))
    owner = np.repeat(np.arange(len(data)), lengths)
    starts = np.cumsum(lengths) - lengths
    labeled = np.array([m['ply'] in d['flags'] for d in data for m in d['rows']])
    positive = y[owner]
    loc = np.full((len(owner), 3), np.nan)
    loc[:, 0] = np.concatenate(strength)

    def predict(train, test, save=False):
        cols = [fit(x, y, train)[0] for x in side_inputs]
        mask = train[owner] & (~positive | labeled)
        prior = np.log(positive[mask].mean() / (1-positive[mask].mean()))
        for i, x in enumerate(move_inputs, 1):
            odds = fit(x, positive, mask)[0] - prior
            cols.extend(aggregate(odds, starts))
            if save:
                loc[test[owner], i] = odds[test[owner]]
        return np.column_stack(cols)[test]

    raw = np.full((len(data), len(NAMES)), np.nan)
    scores = np.full(raw.shape, -1, int)
    original = np.full(len(data), -1, int)
    for outer, test, inner in folds(p, opp):
        calibration = np.full_like(raw, np.nan)
        for train, valid in inner:
            calibration[valid] = predict(train, valid)
        assert np.isfinite(calibration[outer]).all() and np.isnan(calibration[~outer]).all()
        raw[test] = predict(outer, test, True)
        for i in range(len(NAMES)):
            reference = sorted(calibration[outer & ~y, i])
            scores[test, i] = [scale(v, reference) for v in raw[test, i]]
            if i == 0:
                original[test] = [scale(v, reference, 'v1') for v in raw[test, i]]
    assert np.isfinite(raw).all() and np.isfinite(loc).all() and scores.min() >= 0
    assert np.array_equal(original <= 4, scores[:, 0] <= 4)
    # Stable, chronological tie breaks on the unrounded move signals.
    top = np.zeros((len(data), 3, 2), bool)
    for i, (start, n) in enumerate(zip(starts, lengths)):
        sl = slice(start, start+n)
        order = np.argsort(-loc[sl], axis=0, kind='stable')
        hits = labeled[sl][order]
        top[i] = np.column_stack((hits[0], hits[:3].any(axis=0)))
    return y, p, raw, scores, original, top


def distribution(out, group, version, values):
    values = np.array(values)
    q1, median, q3 = np.quantile(values, [.25, .50, .75])
    out['distribution'].append(dict(group=group, version=version, scored=len(values),
        distinct=len(np.unique(values)), q1=q1, median=median, q3=q3,
        ceiling=sum(values == 100), low=sum(values <= 4)))
    for score, count in enumerate(np.bincount(values, minlength=101)):
        out['histogram'].append(dict(group=group, version=version, score=score, sides=count))


def transfer(out, outside, frozen):
    model = load('v1')
    for tc in ['all', *sorted({d['control'] for d in outside})]:
        data = [d for d in outside if tc == 'all' or d['control'] == tc]
        pairs = [[review(d['rows'], model, v) for v in ('v1','v2')] for d in data]
        for a, b in pairs:
            for key in ('score','clock_score'):
                assert (a[key] is None) == (b[key] is None)
                if a[key] is not None:
                    assert (a[key] <= 4) == (b[key] <= 4)
            assert all((x['score'] <= 4) == (y['score'] <= 4)
                       for x, y in zip(a['moves'], b['moves'], strict=True))
        for j, v in enumerate(('v1','scale_only')):
            scored = [pair[j]['score'] for pair in pairs if pair[j]['score'] is not None]
            distribution(out, 'lichess_'+tc, v, scored)
        scores = [review(d['rows'], frozen)['score'] for d in data]
        distribution(out, 'lichess_'+tc, 'v2', [s for s in scores if s is not None])


def paired_interval(players, mask, hit, old):
    """Percentage-point change. Keep each focal player's predictions together."""
    ids, labels = np.unique(players[mask], return_inverse=True)
    delta = hit[mask].astype(int) - old[mask].astype(int)
    gains = np.bincount(labels, weights=delta)
    n = np.bincount(labels)
    w = np.random.default_rng(9173).multinomial(len(ids), np.full(len(ids), 1/len(ids)), 5000)
    lo, hi = np.quantile(100 * (w @ gains) / (w @ n), [.025, .975])
    return dict(delta_pp=100*delta.mean(), lo_pp=lo, hi_pp=hi)


def summarize(data, group, out):
    y, players, raw, scores, original, top = evaluate(data)
    n = np.array([d['n'] for d in data])
    sparse, moderate, frequent = y & (n <= 3), y & (n > 3) & (n <= 10), y & (n > 10)
    light = sparse | moderate
    assert min(n[y]) >= 1
    if group == 'all':
        for key, ix in [('negative', ~y), ('positive', y), ('selective', light)]:
            distribution(out, key, 'v1', original[ix])
            distribution(out, key, 'scale_only', scores[ix, 0])
            distribution(out, key, 'v2', scores[ix, NAMES.index('single')])
    for j, model in enumerate(NAMES):
        low = scores[:, j] <= 4
        added, removed = low & (original > 4), ~low & (original <= 4)
        fp = sum(low & ~y)
        neg = sum(~y)
        out['detection'].append(dict(group=group, model=model, fp=fp, negatives=neg,
            fpr=fp/neg, upper95_iid=upper_bound(fp, neg), below_one_pct=bool(100*fp < neg),
            detected=sum(y & low), positives=sum(y), sparse=sum(sparse & low), sparse_n=sum(sparse),
            moderate=sum(moderate & low), moderate_n=sum(moderate), frequent=sum(frequent & low),
            frequent_n=sum(frequent), selective=sum(light & low), selective_n=sum(light),
            fp_players=len(np.unique(players[low & ~y])), selective_players=len(np.unique(players[low & light])),
            raw_auc=roc_auc_score(y, raw[:, j]), score_auc=roc_auc_score(y, -scores[:, j]),
            selective_auc=roc_auc_score(y[~frequent], raw[~frequent, j]),
            **paired_interval(players, light, low, original <= 4)))
        for label, ix in [('negative', ~y), ('1-3', sparse), ('4-10', moderate), ('11+', frequent)]:
            out['paired'].append(dict(group=group, model=model, subset=label,
                added=sum(ix & added), removed=sum(ix & removed), shared=sum(ix & low & (original <= 4))))
    for label, ix in [('1-3', sparse), ('4-10', moderate), ('1-10', light)]:
        for j, model in enumerate(('baseline','move','move_clock')):
            for k, count in enumerate((1, 3)):
                hit, old = top[:, j, k], top[:, 0, k]
                out['location'].append(dict(group=group, subset=label, model=model, k=count,
                    found=sum(ix & hit), total=sum(ix), added=sum(ix & hit & ~old),
                    removed=sum(ix & ~hit & old), **paired_interval(players, ix, hit, old)))


def freeze(data):
    """Fit the selected detector on all sides for future imports."""
    y, p, opp = [np.array([d[k] for d in data]) for k in ('positive', 'player', 'opponent')]
    rows = [r for d in data for r in d['rows']]
    x = np.array([list(move_features(m).values()) for m in rows])
    lengths = [len(d['rows']) for d in data]
    owner = np.repeat(np.arange(len(data)), lengths)
    starts = np.cumsum(lengths) - lengths
    labeled = np.array([m['ply'] in d['flags'] for d in data for m in d['rows']])
    positive = y[owner]

    def train(mask):
        use = mask[owner] & (~positive | labeled)
        prior = np.log(positive[use].mean() / (1-positive[use].mean()))
        raw, center, weights, b = fit(x, positive, use)
        return raw-prior, center, weights, b-prior

    calibration = np.full(len(y), np.nan)
    for group in np.array_split(np.random.default_rng(317).permutation(np.unique(p)), 5):
        valid = np.isin(p, group)
        raw = train(~valid & ~np.isin(opp, group))[0]
        calibration[valid] = aggregate(raw, starts)[0][valid]
    assert np.isfinite(calibration).all()
    raw, center, weights, intercept = train(np.ones(len(y), bool))
    names = list(move_features(rows[0]))
    single = dict(center=dict(zip(names, center.tolist())), weights=dict(zip(names, weights.tolist())),
                  intercept=float(intercept), reference=sorted(calibration[~y].tolist()))
    portable = np.array([move_log_ratio(m, single) for m in rows])
    np.testing.assert_allclose(portable, raw, atol=1e-10)
    return dict(version='v2', single=single, move_reference=sorted(portable[~positive].tolist()))


def study(root, dest):
    data, outside = tables(root)
    shown = set()
    for row in pq.read_table(root/'full.parquet', columns=['game_id', 'player_hint_shown']).to_pylist():
        if row['player_hint_shown']:
            shown.add(row['game_id'])
    consistent = [d for d in data if d['positive'] == (d['key']+'_'+d['color'][0] in shown)]
    assert len(consistent) == 1005
    dest.mkdir(exist_ok=True)
    out = defaultdict(list)
    with threadpool_limits(limits=1):
        frozen = freeze(data)
    (dest/'v2.json').write_text(json.dumps(frozen, allow_nan=False, separators=(',',':'))+'\n')
    frozen['timed'] = load('v1')['timed']
    transfer(out, outside, frozen)
    with threadpool_limits(limits=1):
        for name, sample in [('all', data), ('consistent', consistent)]:
            print('Scoring', name, flush=True)
            summarize(sample, name, out)
    for name, rows in out.items():
        write(dest / (name+'.csv'), rows)


if __name__ == '__main__':
    root = Path(sys.argv[1])
    prepare(root)
    study(root, Path(sys.argv[2]))
