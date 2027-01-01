# SPDX-License-Identifier: AGPL-3.0-only
"""Private, serial June 2026 archive sample. Use only an empty scratch directory."""
import json
from pathlib import Path
import random
import subprocess
import sys
import time
from urllib.parse import quote

AGENT = 'OpenChessDetective/2 (research; https://github.com/Dash1971/open-chess-detective)'


def roster(root):
    groups = json.loads((root/'beta.json').read_text())
    rng = random.Random(217)
    handles = []
    for key in ('weekly', 'monthly'):
        names = sorted({r['username'].lower() for r in groups[key]
                        if r['joined'] < 1780272000}.difference(handles))
        rng.shuffle(names)
        handles.extend(names)
    return handles[:232]


def collect(root):
    for i, player in enumerate(roster(root)):
        path = root/f'{i}.json'
        if path.exists():
            continue
        url = f'https://api.chess.com/pub/player/{quote(player, safe="")}/games/2026/06'
        time.sleep(.8)
        resp = subprocess.run(['curl', '-sSL', '--compressed', '-A', AGENT, '--max-time', '45',
                               '--max-filesize', '20000000', '-w', '%{http_code}', url],
                              stdout=subprocess.PIPE)
        code = resp.stdout[-3:]
        if code in (b'429', b'403'):
            raise RuntimeError('Archive collection stopped at service limit')
        if resp.returncode or code != b'200':
            print('Unavailable', i, code, flush=True)
            continue
        data = json.loads(resp.stdout[:-3])
        assert all(player in (g['white']['username'].lower(),g['black']['username'].lower())
                   for g in data['games'])
        path.write_bytes(resp.stdout[:-3])
        if i % 20 == 19:
            print(i+1, 'archive requests reached', flush=True)


if __name__ == '__main__':
    collect(Path(sys.argv[1]))
