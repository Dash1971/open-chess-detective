# SPDX-License-Identifier: AGPL-3.0-only
"""Portable scoring core. All move indices are one-based half-moves (plies)."""
from bisect import bisect_left, bisect_right
import json
import math
from pathlib import Path
from statistics import fmean, pstdev

CHECKS = ('engine_like', 'hard_finds', 'slow', 'snap', 'variance', 'scrambles')
MIN_MOVES = 8


def load(version='v2'):
    original = json.loads(Path(__file__).with_name('v1.json').read_text())
    if version == 'v1':
        return original
    if version != 'v2':
        raise ValueError('Unknown model version')
    model = json.loads((Path(__file__).parent/'refinement/v2.json').read_text())
    model['timed'] = original['timed']
    return model


# Display anchors only. Preserve the original tail and the exact review rule.
ANCHORS = ((0., 100.), (.25, 95.), (.50, 88.), (.75, 75.), (.90, 55.),
           (.95, 36.), (.99, 100 * (1 - .99**10)))


def display(rank, version='v2'):
    if not 0 <= rank <= 1 or version not in ('v1', 'v2'):
        raise ValueError('Unsupported rank or display version')
    if version == 'v2' and rank < .99:
        for (a, start), (b, end) in zip(ANCHORS, ANCHORS[1:]):
            if rank <= b:
                return math.floor(start + (end - start) * ((rank - a) / (b - a)) + .5)
    return math.floor(100 * (1 - rank**10) + .5)


def scale(value, reference, version='v2'):
    if not reference:
        raise ValueError("Empty reference")
    rank = (bisect_left(reference, value) + bisect_right(reference, value)) / (2*len(reference))
    return display(rank, version)


def signal(m):
    """A move can be rare without being strong."""
    return -math.log(max(.0001, m['prob'])) * (1 if m['hit'] else .5 if m['loss'] <= 10 else 0)


def evidence(rows):
    """Each event points back to the board. A scramble is a maximal run."""
    events = {k: [] for k in CHECKS}
    eligible = dict.fromkeys(CHECKS, 0)
    normal, run = [], []
    for m in rows:
        ply, t = m['ply'], m.get('time')
        likely = m['best_prob']
        for key in CHECKS[:2]:
            eligible[key] += 1
        if m['hit'] and likely <= .10:
            events['engine_like'].append([ply])
        if m['hit'] and likely <= .05 and m['gap'] >= 100:
            events['hard_finds'].append([ply])
        if t and t['left'] >= 10:
            normal.append(m)
            if likely >= .80:
                eligible['slow'] += 1
                if t['seconds'] > t['p99']:
                    events['slow'].append([ply])
            if m['hit'] and likely <= .10 and m['gap'] >= 50:
                eligible['snap'] += 1
                if t['seconds'] < t['p10']:
                    events['snap'].append([ply])
        if not t or t['left'] >= 10 or (run and run[-1]['ply'] != ply-2):
            run = []
        if t and t['left'] < 10:
            run.append(m)
            if len(run) >= 4:
                eligible['scrambles'] += 1
                last = run[-4:]
                if all(r['loss'] <= 10 for r in last) and any(r['best_prob'] < .5 for r in last):
                    seq = [r['ply'] for r in last]
                    found = events['scrambles']
                    if found and seq[0] <= found[-1][-1]:
                        found[-1].append(ply)
                    else:
                        found.append(seq)
    cv = None
    if len(normal) >= 12:
        seconds = [m['time']['seconds'] for m in normal]
        if fmean(seconds) >= 1:
            eligible['variance'] = 1
            cv = pstdev(seconds) / fmean(seconds)
            if cv <= .25:
                events['variance'].append([m['ply'] for m in normal])
    checks = {}
    for k in CHECKS:
        state = 'observed' if events[k] else 'clear' if eligible[k] else 'unavailable'
        checks[k] = dict(state=state, opportunities=eligible[k], events=events[k])
    checks['variance']['coefficient'] = cv
    return checks


def features(rows, checks, timed):
    # Named standardized terms make the signed model contributions auditable.
    n = len(rows)
    quality = [float(r['hit']) - r['best_prob'] for r in rows]
    evidence = [signal(r) for r in rows]
    loss = [min(300, r['loss']) for r in rows]
    x = dict(agreement=fmean(r['hit'] for r in rows), excess=fmean(quality),
             near=fmean(v <= 10 for v in loss), errors=fmean(v >= 100 for v in loss),
             loss=fmean(math.log1p(v) for v in loss),
             surprise=fmean(-math.log(max(.0001, r['prob'])) for r in rows),
             strong_surprise=fmean(evidence),
             rare_matches=fmean(-math.log(max(.0001, r['prob']))*r['hit'] for r in rows))
    for w in (3, 5, 8):
        x[f'peak_{w}'] = max(fmean(evidence[i:i+w]) for i in range(n-w+1))
    for key in CHECKS if timed else CHECKS[:2]:
        x[key] = len(checks[key]['events']) / n
    if timed:
        residual = [math.log(.2+r['time']['seconds']) - r['time']['expected_log'] for r in rows]
        x.update(pace=fmean(residual), spread=pstdev(residual),
                 rhythm=fmean(abs(a-b) for a, b in zip(residual, residual[1:])),
                 tempo_match=fmean(a*b for a, b in zip(residual, quality)))
    return x


def move_features(m):
    hit, near = float(m['hit']), float(m['loss'] <= 10)
    gap = math.log1p(min(300, m['gap']))
    surprise = -math.log(max(.0001, m['prob']))
    top = max(m['alternatives'].values())
    other = m['prob'] < top
    return dict(hit=hit, near=near, runner=float(m['san'] == m['runner']),
                loss=math.log1p(min(300, m['loss'])), gap=gap, lead=gap*hit,
                rare=-math.log(max(.0001, m['best_prob'])), surprise=surprise,
                top=top, exact=surprise*hit, close=surprise*near,
                decisive=surprise*hit*gap, favorite=top*surprise*hit,
                unexpected=hit*other, alternative=near*other)


def move_log_ratio(m, params):
    vector = move_features(m)
    return params['intercept'] + sum((v - params['center'][k])*params['weights'][k]
                                     for k, v in vector.items())


def review(rows, model, version=None):
    version = version or model['version']
    learned = model['version'] == 'v2'
    checks = evidence(rows)
    values = [move_log_ratio(r, model['single']) if learned else signal(r) for r in rows]
    items = [dict(r, score=scale(v, model['move_reference'], version))
             for r, v in zip(rows, values, strict=True)]
    result = dict(decisions=len(rows), timed=sum(bool(r.get('time')) for r in rows),
                  checks=checks, moves=items, score=None, clock_score=None, mode='insufficient')
    if len(rows) < MIN_MOVES:
        return result
    if learned:
        # The arithmetic mean accounts for the number of opportunities.
        ratios = [math.exp(max(-6., min(6., v))) for v in values]
        risk = math.log(fmean(ratios))
        result['score'] = scale(risk, model['single']['reference'], version)
        result['terms'] = {str(r['ply']): x / len(rows) for r, x in zip(rows, ratios, strict=True)}
        order = sorted(range(len(rows)), key=values.__getitem__, reverse=True)
        result['review_plies'] = [rows[i]['ply'] for i in order[:3]]
    for timed in ((True,) if learned else (False, True)):
        if timed and result['timed'] != len(rows):
            continue
        params = model['timed' if timed else 'moves']
        vector = features(rows, checks, timed)
        terms = {k: (v - params['center'][k])*params['weights'][k] for k, v in vector.items()}
        risk = params['intercept'] + sum(terms.values())
        prefix = 'clock_' if timed else ''
        result[prefix + 'score'] = scale(risk, params['reference'], version)
        result[prefix + 'terms'] = terms
    result['mode'] = 'moves'
    return result
