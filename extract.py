# SPDX-License-Identifier: AGPL-3.0-only
"""Replay full games. Only the models' pre-move inputs are sent to predict()."""
from collections import Counter, defaultdict
from itertools import batched
import json
from pathlib import Path
import sys
import time

import chess
import numpy as np
import pyarrow.parquet as pq
import torch

from networks import Networks, index, tokens, verify


def positions(root, counts):
    verify(root / 'full.parquet')
    games = defaultdict(list)
    for row in pq.read_table(root / 'full.parquet').to_pylist():
        games[row['game_id'][:-2]].append(row)
    assert len(games) == 505
    for key, rows in sorted(games.items()):
        board = chess.Board()
        history = [tokens(board)] * 8
        clock = [300., 300.]
        for i, r in enumerate(sorted(rows, key=lambda x: x['half_move'])):
            assert i + 1 == r['half_move'] and r['time_control'] == '300+0'
            assert r['game_id'] == key + ('_w' if board.turn else '_b')
            assert board.fen().split()[:3] == r['position_before'].split()[:3]
            left = clock[i % 2]
            clock[i % 2] = r['clock_remaining_time']
            sec = r['move_thinking_time']
            assert abs(max(0., left - sec) - clock[i % 2]) < 0.0011
            move = board.parse_uci(r['move_player'])
            best = r['move_stockfish_15']
            if i < 16:
                counts['opening'] += 1
            elif not best:
                counts['no_engine'] += 1
            elif board.legal_moves.count() == 1:
                counts['forced'] += 1
            else:
                best_move = board.parse_uci(best)
                legal = list(board.legal_moves)
                material = sum((0, 0, 1, 1, 2, 4, 0)[p.piece_type] for p in board.piece_map().values())
                info = dict(side=r['game_id'], ply=i, left=left, sec=sec, material=material,
                            legal=len(legal), loss=r['centipawn_loss'], hit=move == best_move)
                counts['scored'] += 1
                yield (np.concatenate(history, axis=1), [r['player_elo'], r['opponent_elo']],
                       [index(m, board.turn) for m in legal], legal.index(move),
                       legal.index(best_move), info)
            board.push(move)
            history = history[1:] + [tokens(board)]


def run(root, device):
    torch.set_num_threads(4)
    model = Networks(root, device)
    counts = Counter()
    start = time.monotonic()
    with (root / 'predictions.jsonl').open('w') as f:
        print(json.dumps(model.centers.tolist()), file=f)
        for batch in batched(positions(root, counts), 64):
            history, elo, legal, played, best, info = zip(*batch)
            logits, times = model.predict(history, elo, [x['left'] for x in info])
            for z, q, ix, a, b, item in zip(logits, times, legal, played, best, info, strict=True):
                x = z[ix].astype(float)
                p = np.exp(x - x.max())
                p /= p.sum()
                assert np.isfinite(p).all() and np.all(p > 0) and np.isclose(q.sum(), 1.)
                item.update(prob=p[a], best=p[b], entropy=float(-p @ np.log(p)), ponder=q.tolist())
                print(json.dumps(item, allow_nan=False), file=f)
            if counts['scored'] % 2048 == 0:
                print(counts['scored'], round(time.monotonic() - start, 1), flush=True)
    assert sum(counts.values()) == 38510
    print(counts)


if __name__ == '__main__':
    run(Path(sys.argv[1]), sys.argv[2])
