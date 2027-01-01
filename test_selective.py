# SPDX-License-Identifier: AGPL-3.0-only
import unittest
from types import SimpleNamespace

import numpy as np

from selective import cutoff, profiles, training_mask, upper_bound
from selective_features import choice_ratio, scan


class SelectiveTests(unittest.TestCase):
    def test_likelihood_is_normalized(self):
        probs = np.array([.05, .70, .25])
        hit15 = np.array([1., 0., 0.])
        for hit9 in (hit15, np.roll(hit15, 1)):
            ratio = choice_ratio(probs, 3, hit9, hit15)
            self.assertAlmostEqual((.98 * probs + .02/3) @ ratio, 1.)
            self.assertTrue(ratio[0] > ratio[1])

    def test_scan_changes_under_permutation(self):
        clustered = np.array([1., 1., 1., 0., 0., 0., 0., 0., 0.])
        spread = np.tile([1., 0., 0.], 3)
        self.assertGreater(scan(clustered, clustered, clustered)[0],
                           scan(spread, spread, spread)[0])

    def test_history_never_looks_at_event_five_or_held_opponents(self):
        d = SimpleNamespace(player=np.array([1, 1, 1, 1, 1, 1, 2]),
                            opponent=np.array([2, 3, 4, 5, 2, 4, 1]),
                            event=np.array([4, 4, 4, 4, 5, 5, 4]),
                            style=np.array([[1., 10., 2., 4., 6., 50., 12.]]).T)
        pool = np.ones(7, bool)
        train = training_mask(d, pool, [3])
        delta, active = profiles(d, train)
        self.assertEqual(active.tolist(), [False] * 4 + [True, True, False])
        self.assertEqual(delta[4, 0], 4.)
        d.style[5] *= 20
        d.style[1] *= 20
        np.testing.assert_array_equal(profiles(d, train)[0][4], delta[4])
        inner = training_mask(d, train, [2])
        self.assertFalse(profiles(d, inner)[1].any())
        self.assertFalse(inner[1] or inner[6] or inner[0])

    def test_cutoff_strict_with_integer_and_tied_budgets(self):
        for n in (200, 603, 600):
            values = np.column_stack((np.arange(n), np.arange(n)//5))
            for rate in (.005, .009, .01):
                hit = values > cutoff(values, rate)
                self.assertTrue(np.all(hit.mean(axis=0) < rate))
        self.assertLess(upper_bound(0, 603), .01)
        self.assertGreater(upper_bound(6, 603), .01)
