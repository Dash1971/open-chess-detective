# SPDX-License-Identifier: AGPL-3.0-only
"""Run the original engine and Maia paths on private selected games."""
import json
from pathlib import Path
import sys


def games(root, key):
    with (root/f'{key}.games').open() as f:
        yield from enumerate(map(json.loads, f))


if __name__ == '__main__':
    root, key, part = Path(sys.argv[1]), *sys.argv[2:]
    if part == 'engine':
        from score.engine import run
        rows = run(games(root, key), 'stockfish', 4)
    elif part == 'policy':
        from score.policy import predict
        rows = predict(games(root, key), root, 'mps')
    else:
        raise ValueError(part)
    with (root/f'{key}.{part}').open('w') as f:
        for j, row in enumerate(rows, 1):
            print(json.dumps(row, allow_nan=False), file=f)
            if j % (100 if part=='engine' else 5000) == 0:
                print(j, flush=True)
