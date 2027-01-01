# SPDX-License-Identifier: AGPL-3.0-only
"""Blind side scores and aggregate tables. The historical sample stays separate."""
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scipy.stats import beta, binomtest

from score.detective import load, review
from score.review import combine, COLORS
from .analyze import games
from .sample import band, BANDS, CONTROLS

OUT = Path(__file__).parent
PINS = {'v1.json':'6d7be84c2454321b3e375fcb064793ca0e923d4f7858f1501e008e269d2c104c',
        'refinement/v2.json':'5c1051f73b63b4fce39a37691159477deb1db5a8685dfb72d3b1d9bd49082173'}


class NoClock:
    # Both headline scores are independent of timing. Omit the secondary fit.
    def forecast(self, *args):
        return None


def measure(root, key):
    for name, digest in PINS.items():
        assert sha256((OUT.parent/'score'/name).read_bytes()).hexdigest() == digest
    models = [load('v1'),load('v2')]
    with (root/f'{key}.policy').open() as p, (root/f'{key}.engine').open() as e, \
            (root/f'{key}.scores').open('w') as f:
        policies = iter(map(json.loads,p))
        for (i,g),(j,sf) in zip(games(root,key),map(json.loads,e),strict=True):
            assert i==j
            data = {}
            for m in sf:
                index,ply,probs = next(policies)
                assert index == i and ply == m['ply']
                data[ply] = probs
            rows = combine(g,sf,data,NoClock())
            assert len(sf)==sum(len(r) for r in rows.values())
            for side in ([g['focus']] if 'focus' in g else [0,1]):
                moves = rows[COLORS[side]]
                scores = [review(moves, model)['score'] for model in models]
                assert (scores[0] is None)==(scores[1] is None)
                rating,opponent = g['ratings'][::1 if not side else -1]
                row = dict(key=key, index=i, group=g['group'], side=side, rating=rating,
                           opponent=opponent, band=band(rating), n=len(moves),
                           tc=f"{g['base']}+{g['inc']}" if g['base'] else 'OTB',
                           v1=scores[0], v2=scores[1])
                if key=='closed':
                    row.update(match=g['match'], outcome=g['outcome'])
                print(json.dumps(row), file=f)
        assert next(policies,None) is None


def read(root, key):
    return list(map(json.loads,(root/f'{key}.scores').read_text().splitlines()))


def save(path, rows):
    with path.open('w',newline='') as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k:round(float(v),6) if isinstance(v,float) else v for k,v in row.items()})


def upper(k,n):
    return 1. if k==n else float(beta.ppf(.95,k+1,n-k))


def stats(rows):
    rows = [r for r in rows if r['v2'] is not None]
    a,b = (np.array([r[key] for r in rows]) for key in ['v1','v2'])
    n,k = len(b), int(sum(b<=4))
    if not n:
        raise ValueError('No eligible game sides')
    q1,mid,q3 = np.percentile(b, [25,50,75])
    return dict(scored=n,v1_median=np.median(a),v1_100=sum(a==100),v1_low=sum(a<=4),
                q1=q1,median=mid,q3=q3,ceiling=sum(b==100),low=k,
                rate=k/n,upper95_iid=upper(k,n),below_1pct=100*k<n,
                added=sum((b<=4)&(a>4)),removed=sum((a<=4)&(b>4)),
                median_decisions=np.median([r['n'] for r in rows]))


def cluster(rows):
    """Chess.com sample: resample whole archive accounts with replacement."""
    n, k = Counter(), Counter()
    for r in rows:
        if r['v2'] is not None:
            n[r['group']] += 1
            k[r['group']] += int(r['v2']<=4)
    groups = sorted(n)
    den = np.array([n[i] for i in groups])
    num = np.array([k[i] for i in groups])
    size = len(groups)
    w = np.random.default_rng(217).multinomial(size, np.full(size,1/size),10000)
    return dict(archives=size,largest=max(den),alert_archives=sum(num>0),
                upper95_cluster=np.quantile((w @ num)/(w @ den),.95))


def main(root,dest):
    dest.mkdir(exist_ok=True)
    samples = {key:read(root,key) for key in ('lichess','chesscom','historic')}
    samples['online'] = samples['lichess'] + samples['chesscom']
    summary, uncertainty = [], []
    for key, rows in samples.items():
        if key == 'historic':
            cells = [('all','all')]
        else:
            cells = [(c,r) for c in ('all',*CONTROLS) for r in ('all',*BANDS)]
        for tc, bracket in cells:
            subset = [r for r in rows if (tc=='all' or r['tc']==tc)
                      and (bracket=='all' or r['band']==bracket)]
            if not any(r['v2'] is not None for r in subset):
                continue
            meta = dict(source=key,tc=tc,band=bracket)
            summary.append(dict(**meta, sampled=len(subset), **stats(subset)))
            if key=='chesscom':
                uncertainty.append(dict(**meta,**cluster(subset)))
    # The locked inclusion criteria permit rated PGNs with an unknown result.
    # Check whether dropping these affects review counts on Chess.com.
    final = {r['index'] for r in json.loads((root/'controls.json').read_text())
             if r['outcome']!='unknown'}
    complete = [r for r in samples['chesscom'] if r['index'] in final]
    assert len(complete)==len(final)
    save(dest/'completed.csv',[dict(source='chesscom',**stats(complete))])
    # Exploratory split motivated by the historical stress test.
    detail = []
    for key in ('lichess','chesscom','historic'):
        for lo,hi in ((1700,1999),(2000,2199),(2200,2399),(2400,2600)):
            picked = [r for r in samples[key] if lo<=r['rating']<=hi]
            if any(r['v2'] is not None for r in picked):
                detail.append(dict(source=key,band=f'{lo}-{hi}',sampled=len(picked),**stats(picked)))
    save(dest/'upper-ratings.csv',detail)
    save(dest/'rates.csv',summary)
    save(dest/'clusters.csv',uncertainty)
    cells = {key:{(r['tc'],r['band']):r['rate'] for r in summary
                       if r['source']==key and 'all' not in (r['tc'],r['band'])}
             for key in ('lichess','chesscom')}
    shared = sorted(set.intersection(*(set(v) for v in cells.values())))
    save(dest/'balanced.csv',[dict(source=k,shared=len(shared),rate=np.mean([v[c] for c in shared]))
                              for k,v in cells.items()])


def comparison(root,dest):
    cases = read(root,'closed')
    controls = {r['index']:r for r in read(root,'chesscom')}
    outcomes = {r['index']: r['outcome'] for r in json.loads((root/'controls.json').read_text())}
    pairs = [(c,controls[c['match']]) for c in cases if c['match'] is not None]
    assert all(c['outcome']==outcomes[v['index']] for c,v in pairs)
    assert len(set(v['index'] for c,v in pairs))==len(pairs)
    assert all(c['tc']==v['tc'] and abs(c['rating']-v['rating'])<=150
               and abs(c['opponent']-v['opponent'])<=200 for c,v in pairs)
    a,b = zip(*pairs)
    save(dest/'status.csv',[dict(group=k,**stats(rs)) for k,rs in
                            [('closed_all',cases),('closed_matched',a),('comparison',b)]])
    delta = np.array([c['v2']-v['v2'] for c,v in pairs])
    less,more = int(sum(delta<0)),int(sum(delta>0))
    row = dict(pairs=len(pairs),lower=less,tied=sum(delta==0),higher=more,
               median_difference=np.median(delta),
               sign_p=binomtest(less,less+more).pvalue if less+more else 1.,
               median_rating_gap=np.median([abs(c['rating']-v['rating']) for c,v in pairs]),
               median_opponent_gap=np.median([abs(c['opponent']-v['opponent']) for c,v in pairs]),
               same_color=sum(c['side']==v['side'] for c,v in pairs))
    save(dest/'pairs.csv',[row])


if __name__ == '__main__':
    root = Path(sys.argv[1])
    for key in sys.argv[2:]:
        if key=='tables':
            main(root,OUT)
        elif key=='comparison':
            comparison(root,OUT)
        else:
            measure(root,key)
