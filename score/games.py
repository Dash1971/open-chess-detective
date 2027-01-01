# SPDX-License-Identifier: AGPL-3.0-only
"""Main lines and clocks. A game contains no hint fields or outcome labels."""
import hashlib
import json
from pathlib import Path
import re

import chess
import chess.pgn

from inputs import verify


def common(base, inc, ratings, moves, seconds):
    return dict(base=base, inc=inc, ratings=ratings, moves=moves, seconds=seconds)


def clocks(after, inc):
    # Never infer an elapsed time across a missing timestamp. PGN exports
    # sometimes round off a fraction of a second at either end.
    out = [None] * len(after)
    if inc is not None:
        for i in range(2, len(after)):
            if after[i-2] is None or after[i] is None:
                continue
            left = after[i-2]
            elapsed = left + inc - after[i]
            if left > 0 and elapsed >= -1 and after[i] >= 0:
                out[i] = [left, max(0., elapsed)]
    return out


def import_game(stream):
    game = chess.pgn.read_game(stream)
    if game is None or game.errors or chess.pgn.read_game(stream) is not None:
        raise ValueError('Provide one legal PGN main line')
    if type(game.board()) is not chess.Board or game.board().chess960 or game.board().fen() != chess.STARTING_FEN:
        raise ValueError('Only standard chess from the starting position is supported')
    ratings = []
    for key in ('WhiteElo', 'BlackElo'):
        value = game.headers.get(key, '')
        if not value.isdecimal() or not 600 <= int(value) <= 2600:
            raise ValueError('Both WhiteElo and BlackElo must be between 600 and 2600')
        ratings.append(int(value))
    tc = re.fullmatch(r'(\d+)(?:\+(\d+))?', game.headers.get('TimeControl', ''))
    base, inc = (int(tc[1]), int(tc[2] or 0)) if tc and int(tc[1]) > 0 else (None, None)
    nodes = list(game.mainline())
    moves = [n.move.uci() for n in nodes]
    return common(base, inc, ratings, moves, clocks([n.clock() for n in nodes], inc))


def records(root):
    import pyarrow.parquet as pq
    from collections import defaultdict
    path = root / 'full.parquet'
    verify(path)
    games = defaultdict(list)
    for r in pq.read_table(path).to_pylist():
        games[r['game_id'][:-2]].append(r)
    for key, rows in sorted(games.items()):
        rows.sort(key=lambda r: r['half_move'])
        assert all(r['half_move'] == i+1 and r['time_control'] == '300+0'
                   for i, r in enumerate(rows))
        yield key, common(300, 0, [rows[i]['player_elo'] for i in (0, 1)],
                          [r['move_player'] for r in rows],
                          clocks([r['clock_remaining_time'] for r in rows], 0))
    path = root / 'evaluation.jsonl'
    assert hashlib.sha256(path.read_bytes()).hexdigest() == '516e9629d6f358b660fbf037fb9089a97cd53d79d89372718dd8f416db554a3f'
    for i, line in enumerate(path.read_text().splitlines()):
        g = json.loads(line)
        if g['tc'] in ('300+0', '180+2', '900+10'):
            yield f'lichess-{i}', common(g['base'], g['inc'], g['ratings'], g['moves'],
                                        clocks([v/100 for v in g['cs']], g['inc']))


def positions(g):
    board = chess.Board()
    for i, uci in enumerate(g['moves']):
        move = board.parse_uci(uci)
        # In external validation, replay both sides for history but only
        # spend analysis time on the sampled color. Normal PGNs use both.
        selected = g.get('focus', i % 2) == i % 2
        yield i, board, move, selected and i >= 20 and board.legal_moves.count() > 1
        board.push(move)
