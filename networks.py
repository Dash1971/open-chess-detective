# SPDX-License-Identifier: AGPL-3.0-only
"""Frozen Maia3 features. Encoding follows Mute's Maia worker and CSSLab/maia3."""
from pathlib import Path
from types import SimpleNamespace

import chess
import numpy as np
import torch

from inputs import verify


def tokens(board):
    x = np.zeros((64, 12), np.float32)
    for sq, piece in board.piece_map().items():
        index = sq if board.turn else chess.square_mirror(sq)
        x[index, piece.piece_type - 1 + 6 * (piece.color != board.turn)] = 1
    return x


def index(move, white):
    a, b = move.from_square, move.to_square
    if move.promotion:
        return 4096 + 4 * ((a % 8) * 8 + b % 8) + "qrbn".index(chess.piece_symbol(move.promotion))
    if not white:
        a, b = chess.square_mirror(a), chess.square_mirror(b)
    return a * 64 + b


class Networks:
    def __init__(self, root, device, *, policy_only=False):
        for file in ('models.py', 'model_registry.py', 'maia.pt'):
            verify(root / file)
        import models
        import model_registry
        for module in (models, model_registry):
            verify(Path(module.__file__))

        def load(name, path):
            cfg = SimpleNamespace(**model_registry.resolve_model_spec(name).config)
            model = models.MAIA3Model(cfg)
            state = torch.load(root / path, weights_only=True, map_location="cpu")
            state = {k.replace('smolgen', 'gab'): v for k, v in state.items()}
            if name == "79m":
                # The policy checkpoint has an unused scalar time head.
                assert not cfg.include_time_info
                model.fc_ponder = torch.nn.Linear(cfg.head_hid_dim, 1)
            model.load_state_dict(state, strict=True)
            return model.eval().to(device)

        self.device = device
        self.maia = load("79m", "maia.pt")
        if policy_only:
            return
        verify(root / 'ponder.pt')
        self.ponder = load("23m-ponder", "ponder.pt")
        self.output = []
        self.ponder.fc_ponder.register_forward_hook(lambda m, x, y: self.output.append(y))
        self.centers = self.ponder.ponder_bucket_centers.cpu().numpy()

    @torch.inference_mode()
    def predict(self, histories, ratings, remaining):
        x = torch.as_tensor(np.stack(histories), device=self.device)
        a, b = torch.as_tensor(ratings, device=self.device).T
        logits = self.maia(x, a, b)[0]
        clock = torch.tensor([[300., 0., t, 0.] for t in remaining], device=self.device) / 100
        z = torch.cat([x, clock[:, None, :].expand(-1, 64, -1)], dim=-1)
        mean = self.ponder(z, a, b)[2]
        probs = self.output.pop().float().softmax(-1).cpu().numpy()
        np.testing.assert_allclose(probs @ self.centers, mean.cpu().numpy(), atol=1e-4)
        return logits.cpu().numpy(), probs
