# SPDX-License-Identifier: AGPL-3.0-only
import unittest

import chess
import numpy as np
from sklearn.metrics import roc_auc_score

from compare import bootstrap, designs, folds, operating
from features import summaries
from networks import index, tokens


class Checks(unittest.TestCase):
    def test_orientation(self):
        board = chess.Board()
        board.push_uci('e2e4')
        x = tokens(board)
        self.assertEqual(x[chess.E2, 0], 1)
        self.assertEqual(x[chess.E5, 6], 1)
        self.assertEqual(x.sum(), 32)
        self.assertEqual(index(chess.Move.from_uci('e2e4'), True),
                         index(chess.Move.from_uci('e7e5'), False))
        self.assertEqual(index(chess.Move.from_uci('h2h1n'), False), 4351)
        self.assertEqual(index(chess.Move.from_uci('a7a8q'), True), 4096)

    def test_player_holdout(self):
        player = np.array([1, 2, 1, 3, 2, 3])
        opponent = np.array([2, 1, 3, 1, 3, 2])
        games = np.arange(6) // 2
        seen = np.zeros(6)
        for train, test in folds(player, opponent):
            self.assertEqual(train.sum(), 2)
            self.assertFalse(set(games[train]) & set(games[test]))
            self.assertFalse(set(opponent[train]) & set(player[test]))
            seen += test
        np.testing.assert_array_equal(seen, np.ones(6))

    def test_bootstrap_ties(self):
        y = np.array([True, False]*3)
        player = np.repeat(np.arange(3), 2)
        s = np.array([1., 0., 0., 0., 2., 1.])
        auc = bootstrap(y, {'example': s}, player, draws=20)['example']
        w = np.random.default_rng(9173).multinomial(3, [1/3]*3, size=20)
        for row, estimate in zip(w, auc):
            self.assertAlmostEqual(estimate, roc_auc_score(y, s, sample_weight=row[player]))

    def test_threshold_ties(self):
        y = np.array([True, False, False, False])
        hit = operating(y, np.array([3., 2., 2., 1.]), .34)
        self.assertEqual(hit.tolist(), [True, False, False, False])

    def test_feature_separation(self):
        row = dict(hit=True, loss=0, prob=.3, best=.3, sec=2., left=50., entropy=1.5,
                   tempo=1., tempo_cdf=.4, ponder=.9, ponder_cdf=.6)

        def get(item):
            return designs([np.array([x]) for x in summaries([item]*10)])

        base = get(row)
        for key, value, changed in [('tempo', 2., {'tempo'}), ('ponder', 2., {'ponder'}),
                                    ('sec', 10., {'clocks', 'tempo', 'ponder'}),
                                    ('prob', .01, set(base) - {'stockfish'})]:
            after = get({**row, key: value})
            self.assertEqual({k for k in base if not np.array_equal(base[k], after[k])}, changed)
        self.assertTrue(all(np.isfinite(x).all() for x in base.values()))


if __name__ == '__main__':
    unittest.main()
