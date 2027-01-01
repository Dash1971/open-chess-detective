# SPDX-License-Identifier: AGPL-3.0-only
"""Select the evaluation set without observing any scores."""
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import random
import re
import sys

import zstandard

from score.games import import_game, positions, records
from score.detective import MIN_MOVES
from .archives import roster

CONTROLS = ('60+0', '180+0', '180+2', '300+0', '600+0')
BANDS = ('600-1299', '1300-1699', '1700-2600')


def band(r):
    if not 600 <= r <= 2600:
        raise ValueError('Outside study range')
    return BANDS[int(r >= 1300) + int(r >= 1700)]


def lichess(root):
    raw = (root/'lichess.zst').read_bytes()
    assert sha256(raw).hexdigest() == '215e8ab5e86a10d20399c271ee8fbe37525ed5c221ae11a62dcfe43f06331b8e'
    with zstandard.ZstdDecompressor().stream_reader(raw) as stream:
        games = stream.read().decode(errors='replace').split('[Event ')[1:-1]
    rng = random.Random(217)
    rng.shuffle(games)
    for i, pgn in enumerate(games):
        yield i, '[Event '+pgn, rng.randrange(2)


def historic(root):
    games = [(year, '[Event '+pgn) for year in range(1976, 1980)
             for pgn in (root/f'{year}.pgn').read_text(encoding='latin1').split('[Event ')[1:]]
    random.Random(217).shuffle(games)
    for year, pgn in games:
        yield year, pgn, None


def chesscom(root):
    indexes = roster(root)
    exclude = set(indexes)
    for i, account in enumerate(indexes):
        path = root/f'{i}.json'
        if not path.exists():
            continue
        games = json.loads(path.read_text())['games']
        random.Random(217+i).shuffle(games)
        for g in games:
            if not (g['rated'] and g['rules']=='chess' and g['time_class'] in ('bullet','blitz','rapid')):
                continue
            names = [g[c]['username'].lower() for c in ('white','black')]
            assert account in names
            focus = 1 - names.index(account)
            if names[focus] not in exclude and 'pgn' in g:
                yield i, g['pgn'], focus


def outcome(result, focus):
    if result == '1/2-1/2':
        return 'draw'
    if result not in ('0-1','1-0'):
        return 'unknown'
    return 'win' if result == ('1-0','0-1')[focus] else 'loss'


def sample(root, key):
    old = {tuple(g['moves']) for _,g in records(root)}
    old.update(tuple(json.loads(line)['moves']) for line in (root/'evaluation.jsonl').read_text().splitlines())
    seen = set()
    for earlier in ('lichess','historic','chesscom'):
        if earlier == key:
            break
        for line in (root/f'{earlier}.games').read_text().splitlines():
            seen.add(tuple(json.loads(line)['moves']))
    players, counts, groups = set(), Counter(), Counter()
    log = Counter()
    controls = []
    source = dict(lichess=lichess, chesscom=chesscom, historic=historic)[key]
    with (root/f'{key}.games').open('w') as f:
        for index, pgn, focus in source(root):
            tags = dict(re.findall(r'^\[(\w+) "([^"]*)"\]', pgn, re.M))
            if 'BOT' in (tags.get('WhiteTitle'),tags.get('BlackTitle')):
                continue
            tc = tags.get('TimeControl', '')
            if tc.isdigit():
                tc += '+0'
            if focus is not None and tc not in CONTROLS:
                continue
            try:
                ratings = [int(tags[c+'Elo']) for c in ('White','Black')]
                bands = list(map(band, ratings))
                names = [tags[c].lower() for c in ('White','Black')]
            except (ValueError, KeyError):
                continue
            if focus is not None:
                cell = tc, bands[focus]
                if counts[cell] >= 80 or groups[index,tc] >= 12:
                    continue
                ids = set(names) if key == 'lichess' else {names[focus]}
                if players & ids:
                    continue
            try:
                g = import_game(io.StringIO(pgn))
            except ValueError:
                log['invalid'] += 1
                continue
            moves = tuple(g['moves'])
            if moves in seen or moves in old:
                log['previous' if moves in old else 'duplicate'] += 1
                continue
            seen.add(moves)
            if focus is not None:
                assert ratings == g['ratings'] and tc == f"{g['base']}+{g['inc']}"
                players.update(ids)
                g['focus'] = focus
                if sum(ok for *_,ok in positions(g)) >= MIN_MOVES:
                    if key == 'chesscom':
                        controls.append(dict(index=log['games'], player=names[focus],
                                             outcome=outcome(tags['Result'],focus),
                                             ratings=ratings[::1 if focus==0 else -1], tc=tc, focus=focus))
                    counts[cell] += 1
                    groups[index,tc] += 1
            g.update(group=index, source=key)
            print(json.dumps(g, separators=(',',':')), file=f)
            log['games'] += 1
            if key == 'historic' and log['games'] == 200:
                break
            if sum(counts.values()) == len(CONTROLS)*len(BANDS)*80:
                break
    if key == 'chesscom':
        (root/'controls.json').write_text(json.dumps(controls))
    print(key, dict(log), sorted(counts.items()),flush=True)
    print(sha256((root/f'{key}.games').read_bytes()).hexdigest(),flush=True)


if __name__ == '__main__':
    for key in sys.argv[2:]:
        sample(Path(sys.argv[1]), key)
