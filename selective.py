# SPDX-License-Identifier: AGPL-3.0-only
"""Paired experiments with cutoffs learned entirely inside each player holdout."""
from pathlib import Path
import sys

import numpy as np
from scipy.stats import beta
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from compare import bootstrap, write
from selective_features import read_sample

MODELS = ('maia', 'position', 'change', 'personal', 'sparse_fit')
TARGETS = {'inner_005': .005, 'inner_009': .009}


def profiles(d, allowed):
    # Only event 4 can contribute to a baseline. No label filtering.
    active = np.zeros(len(d.player), bool)
    delta = np.zeros_like(d.style)
    for p in np.unique(d.player):
        own = d.player == p
        history = own & allowed & (d.event == 4)
        if history.sum() >= 3:
            use = own & (d.event == 5)
            delta[use] = d.style[use] - np.median(d.style[history], axis=0)
            active[use] = True
    return delta, active


def training_mask(d, pool, held):
    return pool & ~np.isin(d.player, held) & ~np.isin(d.opponent, held)


def sparse_training(d, train):
    return train & ~(d.positive & (d.count > 10))


def estimate(d, pool, held):
    # 'pool' already excludes outer test games for inner-fold predictions.
    train = training_mask(d, pool, held)
    test = pool & np.isin(d.player, held)
    fit_delta, _ = profiles(d, train)
    test_delta, history = profiles(d, pool)
    fit_delta[test] = test_delta[test]
    x = d.base
    position = np.column_stack((x, d.position))
    change = np.column_stack((position, d.change))
    personal = np.column_stack((change, fit_delta))
    scores = []
    for name, design in zip(MODELS, (x, position, change, personal, change), strict=True):
        fit = sparse_training(d, train) if name == 'sparse_fit' else train
        model = make_pipeline(StandardScaler(), LogisticRegression(alpha=1., max_iter=2000))
        model.fit(design[fit], d.positive[fit])
        scores.append(model.decision_function(design[test]))
    scores[3] = np.where(history[test], scores[3], scores[2])
    return test, np.column_stack(scores)


def cutoff(negative, target):
    # Strict inequality, including at tied scores and exact integer budgets.
    rank = int(np.ceil(len(negative) * target)) - 1
    return np.sort(negative, axis=0)[::-1][rank]


def nested(d, pool):
    shape = (len(pool), len(MODELS))
    scores = np.full(shape, np.nan)
    flags = {key: np.zeros(shape, bool) for key in TARGETS}
    for player in np.unique(d.player[pool]):
        train = training_mask(d, pool, [player])
        test, scores_test = estimate(d, pool, [player])
        scores[test] = scores_test
        inner = np.full(shape, np.nan)
        groups = np.random.default_rng(317).permutation(np.unique(d.player[train]))
        for held in np.array_split(groups, 5):
            valid, predictions = estimate(d, train, held)
            inner[valid] = predictions
        assert np.isfinite(inner[train]).all() and np.isnan(inner[~train]).all()
        negatives = inner[train & ~d.positive]
        for key, rate in TARGETS.items():
            flags[key][test] = scores_test > cutoff(negatives, rate)
    assert np.isfinite(scores[pool]).all()
    flags['retrospective'] = scores > cutoff(scores[pool & ~d.positive], .01)
    return scores, flags


def upper_bound(fp, total):
    # One-sided 95% Clopper-Pearson bound under an independence assumption.
    return beta.ppf(.95, fp + 1, total - fp) if fp < total else 1.


def counts(d, mask, hit):
    positive = mask & d.positive
    negative = mask & ~d.positive
    fp = int(sum(negative & hit))
    neg = int(negative.sum())
    out = dict(fp=fp, negatives=neg, fpr=fp/neg, upper95_iid=upper_bound(fp, neg),
               below_one_pct=bool(fp*100 < neg), detected=sum(hit & positive),
               positives=sum(positive), recall=np.mean(hit[positive]))
    for key, subset in [('sparse', d.count <= 3), ('moderate', (d.count >= 4) & (d.count <= 10)),
                        ('frequent', d.count > 10), ('sparse_visible', (d.count <= 3) & (d.visible > 0))]:
        out[key] = sum(positive & hit & subset)
        out[key + '_total'] = sum(positive & subset)
    return out


def run(d, out):
    out.mkdir(exist_ok=True)
    assert d.positive.sum() == 407 and d.conflict.sum() == 5
    assert sum(d.positive & (d.count <= 3)) == 29
    metrics, points, pairs = [], [], []
    for label, pool in [('all', np.ones(len(d.player), bool)), ('consistent', ~d.conflict)]:
        print('Scoring', label, flush=True)
        scores, flags = nested(d, pool)
        sub = pool & profiles(d, pool)[1]
        for group, mask in [(label, pool), (label + '_history', sub)]:
            y = d.positive[mask]
            columns = dict(zip(MODELS, scores[mask].T))
            boot = bootstrap(y, columns, d.player[mask])
            for i, name in enumerate(MODELS):
                previous = MODELS.index('change') if name == 'sparse_fit' else max(0, i-1)
                ref = MODELS[previous]
                difference = boot[name] - boot[ref]
                low, high = np.quantile(difference, [.025, .975])
                auc = roc_auc_score(y, columns[name])
                metrics.append(dict(group=group, model=name, auc=auc, reference=ref,
                                    delta=auc-roc_auc_score(y, columns[ref]), low=low, high=high))
                for rule, choices in flags.items():
                    hit = choices[:, i]
                    points.append(dict(group=group, rule=rule, model=name, **counts(d, mask, hit)))
                    for j in sorted({0, previous}):
                        if i == j:
                            continue
                        pair = dict(group=group, rule=rule, model=name, reference=MODELS[j])
                        old = choices[:, j]
                        for key, subset in [('positive', d.positive), ('sparse', d.positive & (d.count <= 3)),
                                            ('moderate', d.positive & (d.count >= 4) & (d.count <= 10)),
                                            ('negative', ~d.positive)]:
                            pair[key + '_added'] = sum(mask & subset & hit & ~old)
                            pair[key + '_removed'] = sum(mask & subset & old & ~hit)
                        pairs.append(pair)
    write(out / 'ranking.csv', metrics)
    write(out / 'detection.csv', points)
    write(out / 'paired.csv', pairs)


if __name__ == '__main__':
    run(read_sample(Path(sys.argv[1])), Path(sys.argv[2]))
