#!/usr/bin/env python3
"""rtticompare.py - validate passcan against the compiler's own RTTI (rttidump.exe).

    python rtticompare.py <rtti.txt> <d12_scan.json>

For each class: names the RTTI reports as public/published but the scan misses
(scanner recall) and names the scan finds that RTTI lacks (RTTI gaps or scanner
false positives).
"""
import sys
import json
from collections import defaultdict

sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import depth  # noqa: E402


def main(rttip, scanp):
    scan = json.load(open(scanp, encoding='utf-8'))
    # class name -> best declaration (most members) over all scanned units
    best = {}
    for full, e in scan.items():
        types = []
        depth.flatten_types(e['scan']['types'], types)
        for t in types:
            if t['kind'] in ('class', 'record') and t['members']:
                k = t['name'].lower()
                if k not in best or len(t['members']) > len(best[k][0]['members']):
                    best[k] = (t, full)
    rt = defaultdict(lambda: {'M': set(), 'P': set()})
    for line in open(rttip, encoding='utf-8-sig'):
        p = line.rstrip('\r\n').split('\t')
        if len(p) >= 3:
            rt[p[0]][p[1]].add(p[2].lower())
    tot = defaultdict(int)
    print('%-16s %-22s RTTI(M/P)  scan(M/P)  miss-in-scan(M/P)  only-in-scan(M/P)' % ('class', 'unit'))
    for cn, d in sorted(rt.items()):
        t = best.get(cn.lower())
        if not t:
            print(cn, 'not found in scan')
            continue
        t, full = t
        sm = {m['name'].lower() for m in t['members'] if m['k'] in depth.ROUTINE_KW and m['vis'] in depth.PUBLIC}
        sp = {m['name'].lower() for m in t['members'] if m['k'] == 'property' and m['vis'] in depth.PUBLIC}
        mm, mp = d['M'] - sm, d['P'] - sp
        om, op = sm - d['M'], sp - d['P']
        print('%-16s %-22s %3d/%-3d     %3d/%-3d     %3d/%-3d            %3d/%-3d  %s' % (
            cn, full, len(d['M']), len(d['P']), len(sm), len(sp), len(mm), len(mp), len(om), len(op),
            ('miss: ' + ','.join(sorted(mm | mp)[:5])) if (mm or mp) else ''))
        tot['rtti_m'] += len(d['M'])
        tot['rtti_p'] += len(d['P'])
        tot['miss_m'] += len(mm)
        tot['miss_p'] += len(mp)
        tot['scan_m'] += len(sm)
        tot['scan_p'] += len(sp)
        tot['only_m'] += len(om)
        tot['only_p'] += len(op)
    print(dict(tot))


if __name__ == '__main__':
    main(*sys.argv[1:3])
