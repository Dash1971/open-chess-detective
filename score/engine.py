# SPDX-License-Identifier: AGPL-3.0-only
"""Fresh, fixed-node Stockfish analysis for each eligible pre-move position."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
import threading

import chess.engine
from .games import positions, records


def analyse(engine, game):
    out = []
    for ply, board, move, eligible in positions(game):
        if not eligible:
            continue
        def cp(line):
            return line['score'].pov(board.turn).score(mate_score=10000)

        pair = engine.analyse(board, chess.engine.Limit(nodes=8000), game=object(), multipv=2)
        assert len(pair) == 2
        best, other = [line['pv'][0] for line in pair]
        if move in (best, other):
            played = cp(pair[int(move == other)])
        else:
            played = cp(engine.analyse(board, chess.engine.Limit(nodes=3000),
                                       game=object(), root_moves=[move]))
        out.append(dict(ply=ply, best=best.uci(), runner=other.uci(), cp=cp(pair[0]),
                        gap=max(0, cp(pair[0])-cp(pair[1])), loss=max(0, cp(pair[0])-played)))
    return out


def run(items, binary, workers=1):
    local = threading.local()
    engines = []

    def work(item):
        if not hasattr(local, 'engine'):
            local.engine = chess.engine.SimpleEngine.popen_uci(binary)
            engines.append(local.engine)
            local.engine.configure({'Hash': 1, 'Threads': 1})
        key, game = item
        return key, analyse(local.engine, game)

    try:
        with ThreadPoolExecutor(workers) as pool:
            yield from pool.map(work, items)
    finally:
        for engine in engines:
            engine.quit()


if __name__ == '__main__':
    root = Path(sys.argv[1])
    with (root / 'engine.jsonl').open('w') as f:
        for j, row in enumerate(run(records(root), sys.argv[2], 3), 1):
            print(json.dumps(row), file=f)
            if j % 100 == 0:
                print(j, flush=True)
