# SPDX-License-Identifier: AGPL-3.0-only
"""Post hoc status counts for the union of the four Chess.com alert sets."""

import json
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import quote

from .collect import get
from .frames import selected
from .source import CLOSED


def check(root, offline=False):
    counts = Counter()
    with (root / 'chesscom.scores').open() as scores, (root / 'chesscom.games').open() as games:
        for (g, player), game, line in zip(selected(root), games, scores, strict=True):
            assert g == json.loads(game)
            row = json.loads(line)
            if min(row[m] for m in ('v2', 'rating_only', 'site_clock', 'joint')) > 4:
                continue
            if offline:
                counts['to_check'] += 1
                continue
            data = get('player/' + quote(player, safe=''))
            status = data.get('status') if data.get('username', '').lower() == player else None
            if status == CLOSED:
                counts['explicit_closure'] += 1
            elif status in ('basic', 'premium'):
                counts['basic_or_premium'] += 1
            else:
                counts['other_or_unavailable'] += 1
    return counts


if __name__ == '__main__':
    print(check(Path(sys.argv[1]), 'offline' in sys.argv[2:]))
