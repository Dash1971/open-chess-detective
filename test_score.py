# SPDX-License-Identifier: AGPL-3.0-only
import io
import unittest

from score.detective import CHECKS, evidence, review, scale, signal
from score.games import clocks, import_game


def decision(ply=21, p=.04, sec=3., left=50., **kw):
    return dict(dict(ply=ply, san='e4', runner='d4', alternatives={'e4': p}, hit=True, loss=0, gap=120, prob=p, best_prob=p,
                     time=dict(left=left, seconds=sec, p10=1., p90=10., p99=20., expected_log=1.)), **kw)


class ScoreTests(unittest.TestCase):
    def test_score_direction_ties_endpoints(self):
        ref = [1, 2, 2, 4]
        self.assertEqual([scale(x, ref) for x in (0, 5)], [100, 0])
        self.assertEqual(scale(4, ref, 'v1'), round(100*(1-.875**10)))
        self.assertEqual(scale(2, ref), scale(2.5, [1, 2, 3, 4]))
        self.assertLess(signal(decision(hit=False, loss=100)), signal(decision()))

    def test_conjunctions(self):
        values = evidence([decision(sec=.3), decision(23, p=.85, sec=21),
                           decision(25, p=.051), decision(27, p=.01, hit=False)])
        self.assertEqual(values['engine_like']['events'], [[21], [25]])
        self.assertEqual(values['hard_finds']['events'], [[21]])
        self.assertEqual(values['snap']['events'], [[21]])
        self.assertEqual(values['slow']['events'], [[23]])

    def test_steady_pace(self):
        rows = [decision(21+2*i) for i in range(12)]
        self.assertEqual(evidence(rows[:11])['variance']['state'], 'unavailable')
        self.assertEqual(evidence(rows)['variance']['state'], 'observed')
        rows[-1] = decision(43, sec=15)
        self.assertEqual(evidence(rows)['variance']['state'], 'clear')

    def test_scrambles(self):
        rows = [decision(21+2*i, left=7) for i in range(6)]
        self.assertEqual(evidence(rows)['scrambles']['events'], [[21,23,25,27,29,31]])
        rows[2]['loss'] = 11
        self.assertFalse(evidence(rows)['scrambles']['events'])
        self.assertEqual(evidence(rows[:2]+rows[3:])['scrambles']['state'], 'unavailable')
        self.assertFalse(evidence([decision(21+2*i, left=6, p=.95) for i in range(5)])['scrambles']['events'])

    def test_missing_data(self):
        rows = [decision(21+2*i, time=None) for i in range(8)]
        self.assertTrue(all(evidence(rows)[k]['state']=='unavailable' for k in CHECKS[2:]))
        from score.detective import load
        model = load()
        self.assertIsNone(review(rows[:7], model)['score'])
        self.assertEqual(review(rows, model)['mode'], 'moves')
        rows[0] = decision()
        partial = review(rows, model)
        self.assertEqual(partial['mode'], 'moves')
        complete = review([decision(21+2*i) for i in range(8)], model)
        self.assertIsNotNone(complete['clock_score'])
        self.assertIsNone(partial['clock_score'])
        self.assertEqual(complete['score'], partial['score'])
        self.assertTrue(0 <= complete['score'] <= 100)
        self.assertEqual(complete['moves'][0]['score'], partial['moves'][0]['score'])

    def test_clock_gaps_and_mainline(self):
        self.assertEqual(clocks([90,85,None,80,70,69],2),[None,None,None,[85,7],None,[80,13]])
        tags = '[WhiteElo "1300"]\n[BlackElo "1450"]\n[TimeControl "180+2"]\n\n'
        game = import_game(io.StringIO(tags+'1. e4 {[%clk 0:02:59]} e5 2. Nf3 {[%clk 0:02:57]} (2. d4) *'))
        self.assertEqual(game['moves'], ['e2e4','e7e5','g1f3'])
        self.assertEqual(game['seconds'][2], [179,4])
        with self.assertRaises(ValueError):
            import_game(io.StringIO('1. e4 e5 *'))


if __name__=='__main__':
    unittest.main()
