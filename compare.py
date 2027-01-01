# SPDX-License-Identifier: AGPL-3.0-only
"""Locked player holdouts, operating points and paired uncertainty estimates."""
import csv
from pathlib import Path
import sys

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from features import dataset


def designs(blocks):
    sf, maia, clock, tempo, ponder = blocks
    base = np.column_stack((sf, maia))
    timed = np.column_stack((base, clock))
    return dict(stockfish=sf, maia=base, clocks=timed,
                tempo=np.column_stack((timed, tempo)), ponder=np.column_stack((timed, ponder)))


def folds(player, opponent):
    for p in np.unique(player):
        yield (player != p) & (opponent != p), player == p


def predict(x, y, player, opponent):
    scores = np.full(len(y), np.nan)
    for train, test in folds(player, opponent):
        pipeline = make_pipeline(StandardScaler(), LogisticRegression(alpha=1., max_iter=2000))
        pipeline.fit(x[train], y[train])
        scores[test] = pipeline.decision_function(x[test])
    assert np.isfinite(scores).all()
    return scores


def bootstrap(y, scores, player, draws=5000):
    # Resample players with all their predictions in each draw. Precompute the
    # pairwise win counts by player pair so ties and repeated players are exact.
    ids, ix = np.unique(player, return_inverse=True)
    k = len(ids)
    pos, neg = ix[y], ix[~y]
    w = np.random.default_rng(9173).multinomial(k, np.full(k, 1/k), size=draws)
    den = (w @ np.bincount(pos, minlength=k)) * (w @ np.bincount(neg, minlength=k))
    pair = (pos[:, None] * k + neg).ravel()
    auc = {}
    for name, s in scores.items():
        difference = s[y, None] - s[None, ~y]
        wins = (difference > 0) + .5 * (difference == 0)
        counts = np.bincount(pair, weights=wins.ravel(), minlength=k*k).reshape(k, k)
        assert np.isclose(counts.sum() / wins.size, roc_auc_score(y, s))
        auc[name] = np.sum((w @ counts) * w, axis=1) / den
    return auc


def operating(y, s, limit):
    # Exceed the next negative score strictly. Never split a tie.
    negatives = np.sort(s[~y])[::-1]
    return s > negatives[int(limit * len(negatives))]


def write(path, rows):
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()})


def report(blocks, info, out):
    out.mkdir(exist_ok=True)
    player, opponent, y, n, disagree, moves, games = map(np.array, zip(*info))
    assert len(info) == 1010 and y.sum() == 407 and disagree.sum() == 5
    assert moves.sum() == 28060 and len(set(games)) == 505
    print('Eligible moves', moves.sum(), 'range', min(moves), max(moves))
    print('Sides, positives, flagged moves', len(y), y.sum(), n.sum())
    x = designs(blocks)
    scores = {name: predict(a, y, player, opponent) for name, a in x.items()}
    boot = bootstrap(y, scores, player)
    clean = ~disagree
    rows, ops, deltas = [], [], []
    for name, s in scores.items():
        ci = np.quantile(boot[name], [.025, .975])
        refit = predict(x[name][clean], y[clean], player[clean], opponent[clean])
        rows.append(dict(model=name, features=x[name].shape[1], auc=roc_auc_score(y, s),
                         low=ci[0], high=ci[1], ap=average_precision_score(y, s),
                         consistent_auc=roc_auc_score(y[clean], refit)))
        for limit in (.01, .05):
            hit = operating(y, s, limit)
            record = dict(model=name, fpr_cap=limit, false_positives=sum(hit & ~y),
                          negatives=sum(~y), detected=sum(hit & y), positives=sum(y),
                          recall=np.mean(hit[y]))
            for tag, mask in [('one_to_three', n <= 3), ('four_to_ten', (n >= 4) & (n <= 10)),
                              ('eleven_plus', n > 10)]:
                record[tag] = sum(hit & mask & y)
                record[tag + '_total'] = sum(mask & y)
            ops.append(record)
    for a, b in [('maia', 'stockfish'), ('clocks', 'maia'), ('tempo', 'clocks'),
                 ('ponder', 'clocks'), ('tempo', 'ponder')]:
        diff = boot[a] - boot[b]
        ci = np.quantile(diff, [.025, .975])
        deltas.append(dict(model=a, reference=b,
                           delta=roc_auc_score(y, scores[a])-roc_auc_score(y, scores[b]),
                           low=ci[0], high=ci[1]))
    write(out/'scores.csv', rows)
    write(out/'operating.csv', ops)
    write(out/'differences.csv', deltas)


if __name__ == '__main__':
    report(*dataset(Path(sys.argv[1])), Path(sys.argv[2]))
