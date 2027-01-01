# SPDX-License-Identifier: AGPL-3.0-only
"""Review one standard PGN locally, using the same analysis as the study."""
import argparse
import json
import math
from pathlib import Path

import tempo
import rhythm
from features import tempo_draws
from inputs import verify
from .detective import load, review
from .games import import_game, positions, records

COLORS = ('white', 'black')


class Timing:
    def __init__(self):
        path = Path(tempo.__file__).parent / 'models/tempo.json'
        for file in (path, Path(tempo.__file__), Path(rhythm.__file__)):
            verify(file)
        self.model = tempo.Tempo.load(path)
        self.draws = tempo_draws()

    def forecast(self, game, i, board, probs):
        stamp = game['seconds'][i]
        if not stamp or not game['base']:
            return None
        left, sec = stamp
        material = sum((0, 0, 1, 1, 2, 4, 0)[p.piece_type] for p in board.piece_map().values())
        entropy = -sum(p * math.log(p) for p in probs.values())
        options = dict(base=game['base'], inc=game['inc'], ply=i, left=left,
                       material=material, legal=len(probs), entropy=entropy)
        samples = sorted(self.model.target(**options, **d) for d in self.draws)
        return dict(left=left, seconds=sec, p10=samples[19], p90=samples[179],
                    p99=samples[197], expected_log=sum(math.log(t+.2) for t in samples)/200)


def combine(game, engine, policy, timer):
    by_ply = {r['ply']:r for r in engine}
    sides = {k: [] for k in COLORS}
    for i, board, move, eligible in positions(game):
        if not eligible:
            continue
        ev = by_ply.pop(i)
        p = policy[i]
        best = board.parse_uci(ev['best'])
        top = sorted(p, key=p.get, reverse=True)[:4]
        row = dict(ply=i+1, san=board.san(move), uci=move.uci(), fen=board.fen(),
                   best=board.san(best), best_uci=best.uci(), hit=move == best,
                   runner=board.san(board.parse_uci(ev['runner'])), cp=ev['cp'],
                   gap=ev['gap'], loss=ev['loss'], prob=p[move.uci()], best_prob=p[best.uci()],
                   alternatives={board.san(board.parse_uci(m)): p[m] for m in top},
                   time=timer.forecast(game, i, board, p))
        sides[COLORS[i%2]].append(row)
    assert not by_ply and sum(map(len, sides.values())) == len(policy)
    return sides


def report(game, rows, model):
    tc = (game['base'], game['inc'])
    return dict(version='v2', model_version=model['version'], base=tc[0], increment=tc[1],
                outside_study_control=tc != (300, 0), ratings=game['ratings'],
                **{k:review(rows[k], model) for k in COLORS})


def main():
    import sys
    from . import policy, engine
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pgn', type=Path)
    parser.add_argument('inputs', type=Path, help='Folder with pinned Maia3 code and weights')
    parser.add_argument('--stockfish', default='stockfish')
    parser.add_argument('--device', default='cpu', choices=('cpu', 'mps', 'cuda'))
    args = parser.parse_args()
    try:
        with args.pgn.open(encoding='utf-8-sig') as f:
            game = import_game(f)
    except ValueError as exc:
        parser.error(str(exc))
    items = [('game', game)]
    predictions = {i: p for _, i, p in policy.predict(items, args.inputs, args.device)}
    sf = dict(engine.run(items, args.stockfish))['game']
    result = report(game, combine(game, sf, predictions, Timing()), load())
    json.dump(result, sys.stdout, allow_nan=False, indent=2)
    print()


if __name__ == '__main__':
    main()
