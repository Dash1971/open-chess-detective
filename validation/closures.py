# SPDX-License-Identifier: AGPL-3.0-only
"""Account-status supplement. Never publish individual files from this run."""
from collections import Counter
import io
import json
from pathlib import Path
import random
import re
import subprocess
import sys
import time
from urllib.parse import quote

from score.games import import_game, positions, records
from score.detective import MIN_MOVES
from .archives import AGENT
from .sample import CONTROLS, outcome

MATCHES = (1722613,1738265,1750595,1765203,1780838,1795942,1810876,1823270,1838312)
CLOSED = 'closed:fair_play_violations'


def public(endpoint):
    time.sleep(.7)
    response = subprocess.run(['curl','-sSL','--compressed','-A',AGENT,'--max-time','40',
                               '--max-filesize','20000000','-w','%{http_code}',
                               'https://api.chess.com/pub/'+endpoint],
                              stdout=subprocess.PIPE)
    status = response.stdout[-3:]
    if status in (b'403',b'429'):
        raise RuntimeError('Stopped at service limit')
    if response.returncode or status != b'200':
        return {}
    return json.loads(response.stdout[:-3])


def cohort(root):
    names = set()
    for key in MATCHES:
        f = root/f'team{key}.json'
        if not f.exists():
            data = public('match/'+str(key))
            if 'teams' not in data:
                raise ValueError('Team data unavailable')
            f.write_text(json.dumps(data))
        for team in json.loads(f.read_text())['teams'].values():
            names.update(p['username'].lower() for p in team['players'] if p['status']==CLOSED)
    names = sorted(names)
    random.Random(217).shuffle(names)
    return names


def last_game(name, seen):
    path = 'player/'+quote(name,safe='')+'/games/'
    months = public(path+'archives').get('archives',[])
    if not months:
        return 'no_archive', None
    for url in sorted(months, reverse=True)[:2]:
        suffix = url[-7:]
        if not re.fullmatch(r'\d{4}/\d\d',suffix):
            raise ValueError('Unknown archive month')
        month = public(path+suffix)
        if 'games' not in month:
            return 'unavailable_month', None
        for item in sorted(month['games'], key=lambda d:-d['end_time']):
            if not item['rated'] or item['rules']!='chess' or not item.get('pgn'):
                continue
            tc = item['time_control']
            tc += '+0' if tc.isdigit() else ''
            if tc not in CONTROLS:
                continue
            users = [item[c]['username'].lower() for c in ('white','black')]
            if name not in users:
                continue
            try:
                game = import_game(io.StringIO(item['pgn']))
            except ValueError:
                continue
            focus = users.index(name)
            result = re.search(r'\[Result "([^"]+)"\]',item['pgn'])
            if not result or result[1] not in ('1-0','0-1','1/2-1/2'):
                continue
            game['focus'] = focus
            if tuple(game['moves']) in seen or sum(ok for *_,ok in positions(game)) < MIN_MOVES:
                continue
            assert tc == f"{game['base']}+{game['inc']}"
            game.update(outcome=outcome(result[1],focus), source='closed', month=suffix)
            return 'included',game
    return 'no_eligible_game',None


def candidates(case, controls, used):
    focus = case['focus']
    r, other = case['ratings'][::1 if focus==0 else -1]
    tc = f"{case['base']}+{case['inc']}"
    options = []
    for row in controls:
        if row['player'] in used or row['tc'] != tc or row['outcome'] != case['outcome']:
            continue
        a,b = row['ratings']
        if abs(r-a)<=150 and abs(other-b)<=200:
            options.append((abs(r-a)+abs(other-b), row['focus']!=focus, row['index'], row))
    return [v[-1] for v in sorted(options)[:3]]


def collect(root):
    names = cohort(root)
    print('Explicit closure status',len(names),flush=True)
    controls = json.loads((root/'controls.json').read_text())
    used, profiles = set(names), {}
    seen = {tuple(g['moves']) for _,g in records(root)}
    for filename in ('evaluation.jsonl','lichess.games','historic.games','chesscom.games'):
        seen.update(tuple(json.loads(line)['moves']) for line in (root/filename).read_text().splitlines())
    counts = Counter()
    with (root/'closed.games').open('w') as f:
        for i,name in enumerate(names[:60]):
            status, game = last_game(name, seen)
            counts[status] += 1
            if game:
                seen.add(tuple(game['moves']))
                game.update(group=i, match=None)
                for row in candidates(game, controls, used):
                    p = row['player']
                    if p not in profiles:
                        data = public('player/'+quote(p,safe=''))
                        profiles[p] = data.get('status') if data.get('username','').lower()==p else None
                    if profiles[p] in ('basic','premium'):
                        used.add(p)
                        game['match'] = row['index']
                        counts['matched'] += 1
                        break
                print(json.dumps(game),file=f,flush=True)
            if i%10==9:
                print(i+1,dict(counts),flush=True)
    print('Final',dict(counts),flush=True)


def verify_included(root):
    # Separate check for stale or discrepant status on the profile endpoint.
    names = cohort(root)
    counts = Counter()
    for game in map(json.loads,(root/'closed.games').read_text().splitlines()):
        name = names[game['group']]
        profile = public('player/'+quote(name,safe=''))
        if profile.get('username','').lower()!=name:
            counts['unavailable'] += 1
        elif profile.get('status') == CLOSED:
            counts['confirmed'] += 1
        else:
            counts['different'] += 1
    print('Direct profile checks',dict(counts),flush=True)


def audit_alerts(root):
    """Post hoc status check of every low Chess.com score. No changes to rates."""
    controls = {r['index']:r for r in json.loads((root/'controls.json').read_text())}
    counts = Counter()
    for row in map(json.loads,(root/'chesscom.scores').read_text().splitlines()):
        if row['v2'] is None or row['v2'] > 4:
            continue
        name = controls[row['index']]['player']
        profile = public('player/'+quote(name,safe=''))
        status = profile.get('status') if profile.get('username','').lower()==name else None
        if status == CLOSED:
            counts['fair_play'] += 1
        elif status in ('basic','premium'):
            counts['basic_or_premium'] += 1
        else:
            counts['other_or_unavailable'] += 1
    print('Post hoc alert status',dict(counts))


if __name__ == '__main__':
    root = Path(sys.argv[1])
    if sys.argv[2:]==['verify']:
        verify_included(root)
    elif sys.argv[2:]==['alerts']:
        audit_alerts(root)
    else:
        collect(root)
