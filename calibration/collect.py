# SPDX-License-Identifier: AGPL-3.0-only
"""Bounded serial PubAPI sample. Private scratch only."""

import gzip
import http.client
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import quote

from validation.archives import AGENT

from .sample import CONTROLS, key, old, valid
from .source import CLOSED, players, shuffled

connection = http.client.HTTPSConnection('api.chess.com', timeout=35)


def get(path):
    for attempt in range(2):
        time.sleep(1.15 + attempt)
        try:
            connection.request(
                'GET', '/pub/' + path, headers={'User-Agent': AGENT, 'Accept-Encoding': 'gzip'}
            )
            r = connection.getresponse()
            if r.status == 429 and not attempt:
                delay = r.getheader('Retry-After', '120')
                connection.close()
                if not delay.isdecimal():
                    raise RuntimeError('Rate limit, wait until ' + delay)
                print('Rate limit, pausing', max(120, int(delay)), flush=True)
                time.sleep(max(120, int(delay)))
                continue
            if r.status in (403, 429):
                raise RuntimeError(f'Stopped at HTTP {r.status}')
            blob = r.read(20_000_001)
            if len(blob) > 20_000_000:
                connection.close()
                raise ValueError('Oversized archive')
            if r.status != 200:
                return {}
            return json.loads(
                gzip.decompress(blob) if r.getheader('Content-Encoding') == 'gzip' else blob
            )
        except (OSError, http.client.HTTPException):
            connection.close()
    raise RuntimeError('Connection unavailable')


def games(path, name, month):
    archive = get(path + '/games/' + month)
    for row in sorted(archive.get('games', []), key=lambda r: -r['end_time']):
        tc = row['time_control']
        if tc.isdecimal():
            tc += '+0'
        if not row['rated'] or row['rules'] != 'chess' or tc not in CONTROLS:
            continue
        pgn = row.get('pgn', '')
        if not re.search(r'\[Result "(1-0|0-1|1/2-1/2)"\]', pgn):
            continue
        names = [row[c]['username'].lower() for c in ('white', 'black')]
        if name in names:
            focus = names.index(name)
            yield [names[1 - focus], focus, tc, pgn]


def collect(root):
    cases, regular = players(root)
    titlefile = root / 'titled.json'
    if not titlefile.exists():
        titles = set()
        for title in ('IM', 'GM'):
            titles.update(p.lower() for p in get('titled/' + title)['players'])
        titlefile.write_text(json.dumps(shuffled(titles - set(cases + regular))[:45]))
    titles = json.loads(titlefile.read_text())
    seen = old(root)
    seen.update(
        tuple(json.loads(s)['moves']) for s in (root / 'lichess.games').read_text().splitlines()
    )
    for kind, names in [('reference', regular[:200]), ('title', titles), ('case', cases[:180])]:
        for i, name in enumerate(names):
            file = root / f'{kind}{i}.gz'
            if file.exists():
                with gzip.open(file) as f:
                    saved = json.load(f)
                seen.update(tuple(g['moves']) for g in saved['window'])
                continue
            path = 'player/' + quote(name, safe='')
            months = ['2026/09']
            status = 'roster'
            if kind == 'case':
                profile = get(path)
                status = (
                    profile.get('status') if profile.get('username', '').lower() == name else None
                )
                months = []
                if status == CLOSED:
                    months = [
                        url[-7:]
                        for url in sorted(
                            get(path + '/games/archives').get('archives', []), reverse=True
                        )[:2]
                    ]
            window, pool, opponents = [], [], set()
            for month in months:
                assert re.fullmatch(r'\d{4}/\d\d', month)
                for item in games(path, name, month):
                    other, focus, tc, pgn = item
                    if kind != 'title' and len(window) < 5 and other not in opponents:
                        g = valid(pgn, focus, seen)
                        if g:
                            assert key(g) == tc
                            seen.add(tuple(g['moves']))
                            opponents.add(other)
                            g.update(group=i, rank=len(window), month=month)
                            window.append(g)
                            continue
                    if kind != 'case':
                        pool.append(item)
                    elif len(window) == 5:
                        break
                if len(window) == 5:
                    break
            with gzip.open(file, 'wt', compresslevel=2) as f:
                json.dump({'window': window, 'pool': pool, 'status': status, 'months': months}, f)
            if i % 10 == 9 or i == len(names) - 1:
                print(kind, i + 1, flush=True)
        print(kind, 'done', flush=True)


if __name__ == '__main__':
    collect(Path(sys.argv[1]))
