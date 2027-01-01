# SPDX-License-Identifier: AGPL-3.0-only
import unittest

import chess

from score.games import positions
from validation.closures import candidates
from validation.sample import band, outcome
from validation.measure import upper, stats, cluster


class ValidationTests(unittest.TestCase):
    def test_focus_does_not_change_history_or_eligibility(self):
        b = chess.Board()
        line = ('e4 e5 Nf3 Nc6 Bb5 a6 Ba4 Nf6 O-O Be7 Re1 b5 Bb3 d6 c3 O-O h3 Nb8 d4 Nbd7 c4 c6 Nc3').split()
        moves = [b.push_san(s).uci() for s in line]

        def replay(g):
            return [(i, board.fen(), m.uci()) for i,board,m,ok in positions(g) if ok]
        original = replay(dict(moves=moves))
        for side in (0,1):
            selected = replay(dict(moves=moves,focus=side))
            self.assertTrue(selected)
            self.assertEqual(selected,[row for row in original if row[0]%2==side])

    def test_boundary_and_outcome(self):
        self.assertEqual([band(i) for i in (600,1299,1300,1699,1700,2600)],
                         ['600-1299']*2+['1300-1699']*2+['1700-2600']*2)
        self.assertEqual(outcome('0-1',1),'win')
        self.assertEqual(outcome('0-1',0),'loss')
        self.assertEqual(outcome('1/2-1/2',1),'draw')

    def test_match_uses_focal_rating_and_no_scores(self):
        case = dict(focus=1,ratings=[1550,1800],base=180,inc=2,outcome='win')
        base = dict(tc='180+2',ratings=[1800,1550],outcome='win',focus=0)
        rows = [dict(base,player=str(i),index=i) for i in range(8)]
        rows[1]['focus']=1
        rows[2]['outcome']='loss'
        rows[3]['tc']='180+0'
        rows[4]['ratings']=[1800,1349]
        rows[5]['ratings']=[1649,1550]
        rows[7]['ratings']=[1950,1750]
        self.assertEqual([r['index'] for r in candidates(case,rows,{'6'})],[1,0,7])

    def test_low_band_and_uncertainty(self):
        d = [dict(v1=5,v2=4,n=13,group=1)] + [dict(v1=100,v2=100,n=9,group=2)]*99
        s = stats(d+[dict(v1=None,v2=None)])
        self.assertFalse(s['below_1pct'])
        self.assertEqual((s['scored'],s['low'],s['added'],s['removed']),(100,1,1,0))
        self.assertGreater(upper(0,298),.01)
        self.assertLess(upper(0,299),.01)
        self.assertEqual(cluster(d)['archives'],2)
