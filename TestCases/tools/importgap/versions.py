#!/usr/bin/env python3
"""versions.py - when does a unit (and each of its public declarations) exist?

Scans the ORIGINAL sources of every installed Delphi (D7 ... 13.2) with passcan
and compares the public API per unit across versions.  Result: the version
span of each unit and the points where its API changes, i.e. exactly the
places that need a version guard in a single import file per unit.

    python versions.py <outdir> [Unit ...]

Writes <outdir>/versions.tsv (one row per unit), <outdir>/changes.json (per-unit
change lists, capped) and <outdir>/index.json (every item -> first/last version index).

Installed versions in between (D2010 ... XE8) do not exist on this machine, so
an item first seen in D10 (CompilerVersion 30) after being absent in D2009
(20) has its true threshold somewhere in 21..30.  The table says so.
"""
import os
import sys
import json
import glob
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import passcan  # noqa: E402
import inventory  # noqa: E402

VERS = [('7', 15.0), ('2009', 20.0), ('10', 30.0), ('10.1', 31.0), ('10.2', 32.0),
        ('10.3', 33.0), ('10.4', 34.0), ('11.3', 35.0), ('12.3', 36.0), ('13.2', 37.0)]
ROUTINE_KW = {'function', 'procedure', 'constructor', 'destructor', 'operator'}
PUBLIC = {'public', 'published', 'default'}


def defines_for(cv):
    d = {'MSWINDOWS', 'WIN32', 'CPU386', 'CPU32BITS', 'CONDITIONALEXPRESSIONS', 'LITTLE_ENDIAN',
         'DELPHI', 'VER%d' % int(cv * 10)}
    if cv >= 20:
        d |= {'UNICODE', 'ASSEMBLER', 'NATIVECODE'}
    return d


def sources(ver):
    r = os.path.join('C:\\Delphi', ver, 'source')
    pats = []
    if ver == '7':
        for sub in ('RTL\\Common', 'RTL\\Sys', 'RTL\\Win', 'VCL'):
            pats.append(os.path.join(r, sub, '*.pas'))
    elif ver == '2009':
        for sub in ('rtl\\common', 'rtl\\sys', 'rtl\\win', 'vcl', 'db'):
            pats.append(os.path.join(r, 'Win32', sub, '*.pas'))
    else:
        for sub in ('rtl\\common', 'rtl\\sys', 'rtl\\win', 'rtl\\net', 'vcl', 'data', 'data\\ado',
                    'data\\dsnap', 'data\\vclctrls'):
            pats.append(os.path.join(r, sub, '*.pas'))
    out = {}
    for p in pats:
        for f in sorted(glob.glob(p)):
            full = os.path.splitext(os.path.basename(f))[0]
            out.setdefault(inventory.short_key(full).lower(), (full, f))
    return out


def api(u):
    """Set of API items of a scanned unit."""
    items = set()
    for r in u['routines']:
        items.add(('R', r['name'].lower(), r['params']))
    for c in u['consts']:
        items.add(('C', c['name'].lower()))
    types = []

    def walk(ts):
        for t in ts:
            types.append(t)
            walk(t.get('nested', []))
    walk(u['types'])
    for t in types:
        if t['kind'] == 'forward':
            continue
        tn = t['name'].lower()
        items.add(('T', tn, t['kind']))
        for m in t['members']:
            if m['vis'] not in PUBLIC:
                continue
            if m['k'] in ROUTINE_KW:
                items.add(('M', tn, m['name'].lower(), m['params']))
            elif m['k'] == 'property':
                items.add(('P', tn, m['name'].lower()))
    return items


def main(outdir, only=()):
    os.makedirs(outdir, exist_ok=True)
    per = {}                      # unit -> {ver: set(items)}
    names = {}
    for ver, cv in VERS:
        srcs = sources(ver)
        print('%-5s %d units' % (ver, len(srcs)), flush=True)
        for key, (full, path) in srcs.items():
            if only and key not in only:
                continue
            try:
                u = passcan.scan_file(path, defines_for(cv), cv)
            except Exception as e:
                print('  scan failed', full, e)
                continue
            per.setdefault(key, {})[ver] = api(u)
            names.setdefault(key, full)
    order = [v for v, _ in VERS]
    rows = []
    changes = {}
    index = {}
    for key in sorted(per):
        vs = per[key]
        present = [v for v in order if v in vs]
        first, last = present[0], present[-1]
        contiguous = all(v in vs for v in order[order.index(first):order.index(last) + 1])
        # item -> first/last version index
        fi, la = {}, {}
        for i, v in enumerate(order):
            for it in vs.get(v, ()):
                fi.setdefault(it, i)
                la[it] = i
        i0, i1 = order.index(first), order.index(last)
        index[key] = {'|'.join(str(x) for x in it): [fi[it], la[it]] for it in fi}
        intro = defaultdict(int)
        removed = defaultdict(int)
        for it in fi:
            if fi[it] > i0:
                intro[order[fi[it]]] += 1
            if la[it] < i1:
                removed[order[la[it]]] += 1
        latest = len(vs[last])
        rows.append((names[key], first, last, 'Y' if contiguous else 'GAP', latest,
                     sum(intro.values()), sum(removed.values()),
                     ' '.join('%s:+%d' % (v, n) for v, n in sorted(intro.items(), key=lambda x: order.index(x[0]))),
                     ' '.join('%s:-%d' % (v, n) for v, n in sorted(removed.items(), key=lambda x: order.index(x[0])))))
        changes[key] = {'first': first, 'last': last,
                        'intro': {order[i]: sorted(['|'.join(str(x) for x in it) for it in fi if fi[it] == i])[:400]
                                  for i in range(i0 + 1, len(order))
                                  if any(fi[it] == i for it in fi)},
                        'removed_after': {order[i]: sorted(['|'.join(str(x) for x in it) for it in la if la[it] == i])[:400]
                                          for i in range(i0, i1)
                                          if any(la[it] == i for it in la)}}
    with open(os.path.join(outdir, 'versions.tsv'), 'w', encoding='utf-8') as f:
        f.write('\t'.join(('unit', 'first', 'last', 'contiguous', 'items_latest', 'introduced_after_first',
                           'removed_before_last', 'introduced_by_version', 'removed_by_version')) + '\n')
        for r in rows:
            f.write('\t'.join(str(x) for x in r) + '\n')
    json.dump(changes, open(os.path.join(outdir, 'changes.json'), 'w'), indent=0)
    json.dump({'order': order, 'index': index, 'names': names}, open(os.path.join(outdir, 'index.json'), 'w'))
    print('units:', len(rows))


if __name__ == '__main__':
    main(sys.argv[1], {a.lower() for a in sys.argv[2:]})
