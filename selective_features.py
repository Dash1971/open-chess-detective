# SPDX-License-Identifier: AGPL-3.0-only
"""Side-level measurements for the selective assistance study."""
from collections import defaultdict
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
import rhythm
import tempo

from features import add_times, summaries, tempo_draws
from inputs import verify


def choice_ratio(prob, legal, hit9, hit15):
    # Smooth Maia toward uniform. The alternative permits a natural choice
    # or following either of two Stockfish recommendations, even if identical.
    human = .98 * prob + .02 / legal
    return .10 + (.20 * hit9 + .70 * hit15) / human


def window_means(x, width):
    prefix = np.r_[0., x.cumsum()]
    return (prefix[width:] - prefix[:-width]) / width


def scan(evidence, quality, pace):
    peaks, shifts, rhythm_shifts = [], [], []
    for width in (3, 5, 8):
        strength = window_means(evidence, width)
        peaks.append(strength.max())
        if width < len(evidence):
            # Compare the window with all decisions outside it on the same side.
            scale = np.sqrt(width * len(evidence) / (len(evidence) - width))
            contrast = (strength - evidence.mean()) * scale
            gain = (window_means(quality, width) - quality.mean()) * scale
            tempo_delta = (window_means(pace, width) - pace.mean()) * scale
            shifts.append([contrast.max(), gain.max()])
            rhythm_shifts.append(np.max(contrast * np.abs(tempo_delta)))
    return [*peaks, *np.max(shifts, axis=0), max(rhythm_shifts)]


def measure(rows):
    def col(name):
        return np.array([r[name] for r in rows], float)

    sf, maia, _, _, _ = summaries(rows)
    hit, loss, shallow = col('hit'), col('loss'), col('hit1')
    ratio = choice_ratio(col('prob'), col('legal'), col('hit9'), hit)
    log_evidence = np.log(ratio)
    # Marginal log likelihood for independent consultations at each fixed rate.
    mixtures = [np.log1p(rate * (ratio - 1)).sum() for rate in (.05, .25, .75)]
    good = (loss <= 10).astype(float)
    surprise = -np.log(col('prob').clip(1e-6))
    deeper = hit * (1 - shallow)
    position = [*mixtures, log_evidence.max(), np.sort(log_evidence)[-3:].mean(),
                (deeper * surprise).mean(), (deeper * col('hit9')).mean(),
                ((1 - hit) * good * surprise).mean(), (good * (1 - shallow)).mean()]
    pace = np.log(.2 + col('sec')) - col('tempo')
    quality = hit - col('best')
    change = scan(log_evidence, quality, pace)
    profile = [quality.mean(), np.log1p(loss).mean(), (hit * surprise).mean(),
               log_evidence.mean(), pace.mean(), pace.std(), np.mean(np.abs(np.diff(pace)))]
    return sf + maia, position, change, profile


@dataclass
class Sample:
    player: np.ndarray
    opponent: np.ndarray
    event: np.ndarray
    positive: np.ndarray
    count: np.ndarray
    visible: np.ndarray
    conflict: np.ndarray
    base: np.ndarray
    position: np.ndarray
    change: np.ndarray
    style: np.ndarray


def read_sample(root):
    table = Path(tempo.__file__).parent / 'models/tempo.json'
    for path in (table, Path(tempo.__file__), Path(rhythm.__file__), root / 'full.parquet'):
        verify(path)
    model, draws = tempo.Tempo.load(table), tempo_draws()
    sides = defaultdict(dict)
    for m in pq.read_table(root / 'full.parquet').to_pylist():
        sides[m['game_id']][m['half_move'] - 1] = m
    grouped = defaultdict(list)
    with (root / 'predictions.jsonl').open() as f:
        centers = np.array(json.loads(next(f)))
        for line in f:
            row = json.loads(line)
            side = row.pop('side')
            m = sides[side][row['ply']]
            assert row['hit'] == (m['move_player'] == m['move_stockfish_15'])
            assert row['loss'] == m['centipawn_loss'] and row['sec'] == m['move_thinking_time']
            row['hit1'] = m['move_player'] == m['move_stockfish_1']
            row['hit9'] = m['move_player'] == m['move_stockfish_9']
            add_times(row, centers, model, draws)
            grouped[side].append(row)
    assert grouped.keys() == sides.keys() and len(sides) == 1010
    assert sum(map(len, grouped.values())) == 28060
    data = []
    for side in sorted(sides):
        rows = grouped[side]
        plies = [r['ply'] for r in rows]
        assert len(plies) >= 8 and plies == sorted(set(plies))
        values = measure(rows)
        moves = list(sides[side].values())
        m = moves[0]
        positive = m['is_cheating_player_game']
        count = sum(a['is_cheating_move'] for a in moves)
        visible = sum(sides[side][j]['is_cheating_move'] for j in plies)
        conflict = positive != any(a['player_hint_shown'] for a in moves)
        data.append((m['player_id'], m['opponent_id'], m['tournament_id'], positive,
                     count, visible, conflict, *values))
    return Sample(*map(np.asarray, zip(*data)))
