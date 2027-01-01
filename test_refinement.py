# SPDX-License-Identifier: AGPL-3.0-only
import unittest

import numpy as np

from score.detective import display, scale, review, load
from score.refinement.study import folds, aggregate
from test_score import decision


class RefinementTests(unittest.TestCase):
    def test_anchors_and_order(self):
        self.assertEqual([display(q) for q in (0, .25, .5, .75, .9, .95, .99, 1)],
                         [100, 95, 88, 75, 55, 36, 10, 0])
        scores = [display(i/10000) for i in range(10001)]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(set(scores), set(range(101)))
        with self.assertRaises(ValueError):
            display(-.01)
        with self.assertRaises(ValueError):
            display(.5, 'unknown')

    def test_identical_low_tail_including_ties(self):
        for i in range(10001):
            q = i/10000
            old = display(q, 'v1')
            self.assertEqual(old <= 4, display(q) <= 4)
            if q >= .99:
                self.assertEqual(display(q), old)
        self.assertEqual(scale(3, [1, 3, 3, 4]), 88)

    def test_reviews_share_model_and_evidence(self):
        rows = [decision(21+2*i, p=.15+i/30) for i in range(12)]
        model = load('v1')
        old, new = (review(rows, model, version) for version in ('v1', 'v2'))
        for key in ('terms', 'clock_terms', 'checks', 'timed', 'decisions'):
            self.assertEqual(old[key], new[key])
        self.assertNotEqual([m['score'] for m in old['moves']], [m['score'] for m in new['moves']])
        self.assertEqual(old, review(rows, model))

    def test_sequences_do_not_cross_sides(self):
        a = np.array([0., 0., 20.])
        b = np.array([1., 2., 3., 4.])
        combined = aggregate(np.r_[a, b], np.array([0, 3]))
        np.testing.assert_allclose(combined[1], [6, np.log((np.exp(6)+np.exp(9))/2)])
        for j, side in enumerate([a, b]):
            np.testing.assert_allclose([x[j] for x in combined], np.ravel(aggregate(side, np.array([0]))))
        np.testing.assert_allclose(aggregate(np.zeros(8), np.array([0, 3])), 0., atol=1e-12)

    def test_both_players_absent_from_training(self):
        players = np.repeat(np.arange(12), 2)
        opponents = (players + np.tile([1, 3], 12)) % 12
        for outer, test, inner in folds(players, opponents):
            self.assertFalse(np.isin(opponents[outer], players[test]).any())
            self.assertFalse((outer & test).any())
            self.assertTrue(np.array_equal(sum(valid for _, valid in inner), outer))
            for train, valid in inner:
                self.assertFalse((train & ~outer).any())
                self.assertFalse(np.isin(players[train], players[valid]).any())
                self.assertFalse(np.isin(opponents[train], players[valid]).any())

    def test_reference_percentile_has_the_expected_ceiling(self):
        ranks = np.arange(10000)/10000
        self.assertEqual(sum(display(q)==100 for q in ranks), 251)
        self.assertTrue(5800 < sum(display(q, 'v1')==100 for q in ranks) < 6000)

    def test_paired_intervals_keep_predictions_together(self):
        from score.refinement.study import paired_interval
        players = np.array([1, 1, 2, 2, 3, 3])
        mask = players < 3
        current = np.array([1, 1, 0, 0, 0, 0], bool)
        previous = np.array([0, 0, 1, 1, 1, 1], bool)
        result = paired_interval(players, mask, current, previous)
        self.assertEqual(result, dict(delta_pp=0., lo_pp=-100., hi_pp=100.))

    def test_selected_model_matches_the_study(self):
        from score.detective import move_log_ratio
        rows = [decision(21+2*i, p=p) for i,p in enumerate([.2,.3,.1,.4,.005,.9,.1,.02])]
        model = load()
        result = review(rows, model)
        logits = np.array([move_log_ratio(m, model['single']) for m in rows])
        risk = aggregate(logits, np.array([0]))[0][0]
        expected = scale(risk, model['single']['reference'])
        self.assertEqual(result['score'], expected)
        self.assertAlmostEqual(np.log(sum(result['terms'].values())), risk)
        order = np.argsort(-logits, kind='stable')[:3]
        self.assertEqual(result['review_plies'], [rows[i]['ply'] for i in order])
        untimed = review([dict(m, time=None) for m in rows], model)
        self.assertEqual(result['score'], untimed['score'])
        self.assertEqual(result['review_plies'], untimed['review_plies'])
        self.assertIsNone(untimed['clock_score'])
        self.assertNotIn('review_plies', review(rows[:7], model))
