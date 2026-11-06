#!/usr/bin/env python3
"""deriveguards.py - derive version guards for ONE import file per unit from the
original sources of D7 ... 13.2 (versions.py index.json).

    python deriveguards.py <index.json> <unit> [max lines]

Rule: an item that does not exist in the unit's first version but exists from
installed version V on gets `{$IF CompilerVersion >= cv(V)}`; an item that
disappears after version W gets `{$IF CompilerVersion <= cv(W)}`.  The output
also states the bracket when the previous installed version is not adjacent
(D2009 -> D10 skips D2010 ... XE8, so the true threshold is somewhere in 21..30).
"""
import sys
import json
from collections import defaultdict

CV = {'7': 15, '2009': 20, '10': 30, '10.1': 31, '10.2': 32, '10.3': 33, '10.4': 34,
      '11.3': 35, '12.3': 36, '13.2': 37}


def main(indexp, unit, maxlines=60):
    d = json.load(open(indexp))
    order, idx = d['order'], d['index']
    items = idx[unit.lower()]
    first_unit = min(v[0] for v in items.values())
    last_unit = max(v[1] for v in items.values())
    groups = defaultdict(list)
    for k, (fi, la) in items.items():
        p = k.split('|')
        if p[0] == 'T' and p[2] == 'forward':
            continue
        if fi > first_unit:
            groups[('>=', order[fi])].append(k)
        if la < last_unit:
            groups[('<=', order[la])].append(k)
    n = 0
    print('// %s: %d..%d, %d items' % (unit, first_unit, last_unit, len(items)))
    for (op, v), ks in sorted(groups.items(), key=lambda g: (g[0][0], order.index(g[0][1]))):
        i = order.index(v)
        if op == '>=':
            prev = order[i - 1]
            br = '' if CV[v] - CV[prev] <= 1 else '   // true threshold in %d..%d (no compiler between %s and %s installed)' % (CV[prev] + 1, CV[v], prev, v)
            print('{$IF CompilerVersion >= %d}%s   // %d items new in %s' % (CV[v], br, len(ks), v))
        else:
            print('{$IF CompilerVersion <= %d}   // %d items last seen in %s' % (CV[v], len(ks), v))
        for k in sorted(ks)[:4]:
            print('    //', k.replace('|', ' '))
        n += 1
        if n >= maxlines:
            break


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 60)
