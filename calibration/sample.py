# SPDX-License-Identifier: AGPL-3.0-only
import io
import json
import random
import re
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

import zstandard

from score.detective import MIN_MOVES
from score.games import import_game, positions, records
from validation.sample import CONTROLS

BANDS = ('600-1299', '1300-1699', '1700-1999', '2000-2199', '2200-2399', '2400-2600')


def band(rating):
    if not 600 <= rating <= 2600:
        raise ValueError(rating)
    return BANDS[sum(rating >= a for a in (1300, 1700, 2000, 2200, 2400))]


def key(game):
    return f'{game["base"]}+{game["inc"]}'


def old(root):
    seen = {tuple(g['moves']) for _, g in records(root)}
    seen.update(
        tuple(json.loads(line)['moves'])
        for line in (root / 'evaluation.jsonl').read_text().splitlines()
    )
    return seen


def valid(pgn, focus, seen):
    try:
        g = import_game(io.StringIO(pgn))
    except ValueError:
        return None
    g['focus'] = focus
    if key(g) not in CONTROLS or tuple(g['moves']) in seen:
        return None
    if sum(ok for *_, ok in positions(g)) < MIN_MOVES:
        return None
    return g


def lichess(root):
    data = (root / 'sep.zst').read_bytes()
    assert (
        sha256(data).hexdigest()
        == 'eef96f994ed8452b30ff4ac9fef04e869c747b5c83047e15d0a4a26ecb10f524'
    )
    with zstandard.ZstdDecompressor().stream_reader(data) as stream:
        games = stream.read().decode(errors='replace').split('[Event ')[1:-1]
    rng = random.Random(6103)
    rng.shuffle(games)
    seen, players, counts = old(root), set(), Counter()
    with (root / 'lichess.games').open('w') as out:
        for text in games:
            focus = rng.randrange(2)
            tags = dict(re.findall(r'^\[(\w+) "([^"]*)"\]', text, re.MULTILINE))
            tc = tags.get('TimeControl')
            if tc not in CONTROLS or tags.get('Result') not in ('1-0', '0-1', '1/2-1/2'):
                continue
            if 'BOT' in (tags.get('WhiteTitle'), tags.get('BlackTitle')):
                continue
            names = {tags['White'].lower(), tags['Black'].lower()}
            if players & names:
                continue
            try:
                bands = [band(int(tags[c + 'Elo'])) for c in ('White', 'Black')]
            except (ValueError, KeyError):
                continue
            cell = tc, bands[focus]
            if counts[cell] >= 40:
                continue
            g = valid('[Event ' + text, focus, seen)
            if g:
                seen.add(tuple(g['moves']))
                players.update(names)
                g['group'] = sum(counts.values())
                counts[cell] += 1
                print(json.dumps(g), file=out)
    print(sum(counts.values()), sorted((k, n) for k, n in counts.items() if n < 40))


if __name__ == '__main__':
    root = Path(sys.argv[1])
    with (root / 'benchmark.games').open('w') as out:
        for name, g in records(root):
            if not name.startswith('lichess-'):
                g['key'] = name
                print(json.dumps(g), file=out)
    lichess(root)
