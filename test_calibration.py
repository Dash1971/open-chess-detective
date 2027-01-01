# SPDX-License-Identifier: AGPL-3.0-only
import unittest
from collections import Counter

from calibration.accounts import accounts, contrasts, match
from calibration.adjust import METHODS, SITES, adjust, invert, rank, shifts
from calibration.benchmark import rate
from calibration.bundles import stress
from calibration.sample import BANDS, CONTROLS, band


class CalibrationTests(unittest.TestCase):
    def test_coverage_and_monotonicity(self):
        self.assertEqual([band(v) for v in (600, 1300, 1700, 2000, 2200, 2400)], list(BANDS))
        self.assertEqual(band(2600), BANDS[-1])
        for value in (599, 2601):
            with self.assertRaises(ValueError):
                band(value)
        self.assertLess(invert(95), invert(88))
        self.assertLess(invert(88), invert(75))
        for s in SITES:
            for t in CONTROLS:
                for b in BANDS:
                    self.assertEqual(adjust(0.37, s, t, b, 'v2'), 0.37)
                    for m in METHODS:
                        self.assertGreaterEqual(shifts(s, t, b, m)[2], 1)
                        self.assertLess(adjust(-1, s, t, b, m), adjust(1, s, t, b, m))

    def test_ties_empty_bands_and_strict_target(self):
        self.assertEqual(rank(3, [1, 3, 3, 4]), 0.5)
        self.assertIsNone(rate(0, 0)['rate'])
        self.assertFalse(rate(1, 100)['below_1pct'])
        self.assertTrue(rate(1, 101)['below_1pct'])

    def test_five_latest_first(self):
        games = [
            {
                'group': 1,
                'order': i,
                'rating': 1600 + i,
                'tc': tc,
                'v2': 4 if i == 4 else 90,
                'rating_only': 11,
                'q': q,
                'joint': 3 if i == 1 else 30,
            }
            for i, (tc, q) in enumerate(
                zip(('600+0', '60+0', '300+0', '180+2', '600+0'), (1.0, 0.98, 0.979, 0.0, 0.5))
            )
        ]
        self.assertEqual(accounts(games[:4]), [])
        (row,) = accounts(games[::-1])
        self.assertTrue(row['repeat'] and row['any_v2'])
        self.assertFalse(row['last_v2'] or row['strict'])
        self.assertEqual((row['rating'], row['speed']), (1602, 'rapid'))
        games[0]['joint'] = 4
        self.assertTrue(accounts(games)[0]['strict'])

    def test_outcome_blind_unique_match(self):
        def account(i, r, s='blitz'):
            return {'group': i, 'rating': r, 'speed': s, 'mix': Counter({'300+0': 5})}

        cases = [account(1, 1400), account(2, 1600)]
        controls = [account(3, 1500), account(4, 1200), account(5, 1600, 'rapid')]
        pairs = match(cases, controls)
        self.assertEqual([(x['group'], y['group']) for x, y in pairs], [(1, 4), (2, 3)])
        self.assertEqual(match([account(1, 1401)], [controls[1]]), [])

    def test_paired_discordance(self):
        pairs = [({'last_v2': x}, {'last_v2': y}) for x, y in [(1, 0), (1, 0), (1, 1), (0, 0)]]
        first = next(contrasts(pairs))
        self.assertEqual((first['both'], first['case_only'], first['neither']), (1, 2, 1))
        self.assertEqual(first['two_sided_p'], 0.5)

    def test_equal_player_weights_in_overlapping_sets(self):
        def row(player):
            return {
                'player': player,
                'band': BANDS[0],
                'positive': False,
                'n': 0,
                'v2': player * 90,
                'joint': player * 90,
                'q': 0.5,
                'floor': 0.01,
            }

        sample = [row(0)] * 5 + [row(1)] * 6
        r = next(stress(sample))
        self.assertEqual(r['players'], 2)
        self.assertEqual(r['overlapping_sets'], 7)
        self.assertEqual(r['strict'], 0.5)
