# SPDX-License-Identifier: AGPL-3.0-only
"""A frozen Maia3 policy for game review. No timing head or outcome input."""
import json
from itertools import batched
from pathlib import Path
import sys

import numpy as np
import torch

from networks import Networks, tokens, index
from .games import positions, records


def inputs(items):
    for key, game in items:
        hist = []
        for i, board, move, eligible in positions(game):
            hist = hist[-7:] + [tokens(board)]
            if eligible:
                ratings = game['ratings'][::1 if board.turn else -1]
                legal = {m.uci(): index(m, board.turn) for m in board.legal_moves}
                yield key, i, np.concatenate(hist, axis=1), ratings, legal


def predict(items, root, device):
    torch.set_num_threads(3)
    model = Networks(root, device, policy_only=True).maia
    for batch in batched(inputs(items), 64):
        keys, plies, histories, ratings, choices = zip(*batch)
        with torch.inference_mode():
            a, b = torch.as_tensor(ratings, device=device).T
            x = torch.as_tensor(np.stack(histories), device=device)
            logits = model(x, a, b)[0].cpu().numpy()
        for key, ply, legal, z in zip(keys, plies, choices, logits, strict=True):
            v = z[list(legal.values())].astype(float)
            p = np.exp(v - v.max())
            p /= p.sum()
            assert np.isfinite(p).all() and np.all(p > 0)
            yield key, ply, dict(zip(legal, p.tolist()))


if __name__ == '__main__':
    root = Path(sys.argv[1])
    with (root / 'policy.jsonl').open('w') as f:
        for j, row in enumerate(predict(records(root), root, sys.argv[2]), 1):
            print(json.dumps(row), file=f)
            if j % 5000 == 0:
                print(j, flush=True)
