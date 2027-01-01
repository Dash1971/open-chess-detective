# SPDX-License-Identifier: AGPL-3.0-only
"""Sampling frame. Keep names, API responses and games in private scratch only."""

import json
import random
import sys
from pathlib import Path

from validation.closures import CLOSED, MATCHES, public

# Finished World League team rosters. Team matches never enter the scorer.
NEW = (
    1969970,
    1957292,
    1943387,
    1917351,
    1906329,
    1838232,
    1823462,
    1809870,
    1750715,
    1781550,
    1765205,
    1737735,
    1723921,
    1930403,
    1906255,
    1918165,
    1995492,
    1893065,
    1823272,
    1809670,
    1838018,
    1765645,
    1795940,
    1781334,
    1750729,
    1722963,
    1917803,
    1893179,
    1929847,
    1906425,
    1837768,
    1823960,
    1809290,
    1765221,
    1796014,
    1772699,
    1750985,
    1737599,
    1722743,
    1823448,
    1929813,
    1917447,
    1995460,
    1906715,
    1781446,
    1893447,
    1765413,
    1796082,
    1737875,
    1750567,
    1722551,
    1929451,
    1943109,
    1892869,
    1906335,
    1917385,
    1838472,
    1823350,
    1809308,
    1796034,
    1780636,
    1737707,
    1765173,
    1751091,
    1722785,
)


def fetch(root, filename, endpoint):
    file = root / filename
    if file.exists():
        return json.loads(file.read_text())
    data = public(endpoint)
    if data:
        file.write_text(json.dumps(data))
    return data


def shuffled(names):
    result = sorted(names)
    random.Random(6103).shuffle(result)
    return result


def players(root):
    prior, groups = set(), {}
    for key in MATCHES + NEW:
        match = fetch(root, f'team{key}.json', f'match/{key}')
        for team in match.get('teams', {}).values():
            for p in team['players']:
                name = p['username'].lower()
                if key in MATCHES:
                    prior.add(name)
                elif name not in prior:
                    groups.setdefault(name, set()).add(p['status'])
    cases = shuffled(k for k, s in groups.items() if s == {CLOSED})
    comparison = shuffled(k for k, s in groups.items() if s <= {'basic', 'premium'})
    return cases, comparison


if __name__ == '__main__':
    print(list(map(len, players(Path(sys.argv[1])))))
