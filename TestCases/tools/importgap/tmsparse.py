#!/usr/bin/env python3
"""tmsparse.py - READ-ONLY survey of what the third-party import files
(`ap_<Unit>.pas`, one folder per IDE version) register.

Only names and counts are extracted (class, method, property, constant names,
argument counts, flags).  No code is copied or ported; the file contents are
used as a second reference for coverage and as an idea source for how that
product treats overloads, default parameters, class references and records.

    python tmsparse.py <tms root> <d12_scan.json> <dump_stock.txt> <outdir>
"""
import os
import re
import sys
import json
from collections import defaultdict, Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import depth  # noqa: E402

FOLDERS = ['delphi7', 'delphi2007', 'delphi2009', 'delphi2010', 'delphi2011',
           'delphixe2', 'delphixe3', 'delphixe5', 'delphixe7']

RE_CLASS = re.compile(r"With\s+Scripter\.DefineClass\(([\w.]+)\)\s+do", re.I)
RE_METH = re.compile(
    r"DefineMethod\('(\w+)',(\d+),(\w+),([\w.]+),(\w+),(true|false),(\d+),'([^']*)'\)", re.I)
RE_PROP = re.compile(
    r"DefineProp\('(\w+)',(\w+),(\w+),(\w+),([\w.]+),(true|false),(\d+)\)", re.I)
RE_CONST = re.compile(r"AddConstant\('(\w+)'")
RE_REC = re.compile(r"(\w+)\s*=\s*class\(TatRecordWrapper\)")
RE_CLASSREF = re.compile(r"(\w+)\s*=\s*class of\s+(\w+)")
RE_EVAD = re.compile(r"DefineEventAdapter\(")
RE_VARARGS = re.compile(r"SetVarArgs\(")


def read(path):
    raw = open(path, 'rb').read()
    for enc in ('utf-8-sig', 'cp1252'):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            pass
    return raw.decode('latin-1')


def parse_ap(path):
    t = read(path)
    u = {'classes': {}, 'globals': [], 'consts': [], 'records': RE_REC.findall(t),
         'classrefs': RE_CLASSREF.findall(t), 'eventadapters': len(RE_EVAD.findall(t)),
         'varargs': len(RE_VARARGS.findall(t))}
    cur = None
    for line in t.split('\n'):
        m = RE_CLASS.search(line)
        if m:
            cur = m.group(1)
            if cur != 'ClassType':
                u['classes'].setdefault(cur, {'methods': [], 'props': []})
            continue
        m = RE_METH.search(line)
        if m:
            name, argc, kind, rcls, cb, isc, flag, sig = m.groups()
            rec = {'name': name, 'argc': int(argc), 'kind': kind, 'classmeth': isc.lower() == 'true',
                   'flag': int(flag), 'sig': sig, 'default': '=' in sig}
            if cur == 'ClassType' or cur is None:
                u['globals'].append(rec)
            else:
                u['classes'][cur]['methods'].append(rec)
            continue
        m = RE_PROP.search(line)
        if m and cur and cur != 'ClassType':
            name, kind, g, s, rcls, isc, idx = m.groups()
            u['classes'][cur]['props'].append({'name': name, 'get': g.lower() != 'nil',
                                               'set': s.lower() != 'nil', 'idx': int(idx),
                                               'classprop': isc.lower() == 'true'})
            continue
        m = RE_CONST.search(line)
        if m:
            u['consts'].append(m.group(1))
    return u


def load_all(root):
    res = {}
    for f in FOLDERS:
        d = os.path.join(root, f)
        res[f] = {}
        for fn in sorted(os.listdir(d)):
            if fn.lower().startswith('ap_') and fn.lower().endswith('.pas'):
                res[f][fn[3:-4]] = parse_ap(os.path.join(d, fn))
    return res


def stats(u):
    ms = [m for c in u['classes'].values() for m in c['methods']]
    pr = [p for c in u['classes'].values() for p in c['props']]
    names = Counter((cn, m['name'].lower()) for cn, c in u['classes'].items() for m in c['methods'])
    gn = Counter(m['name'].lower() for m in u['globals'])
    return {
        'classes': len(u['classes']), 'methods': len(ms), 'props': len(pr),
        'globals': len(u['globals']), 'consts': len(u['consts']),
        'records': len(u['records']), 'classrefs': len(u['classrefs']),
        'defaults': sum(1 for m in ms + u['globals'] if m['default']),
        'dupnames': sum(1 for v in names.values() if v > 1) + sum(1 for v in gn.values() if v > 1),
        'classmeth': sum(1 for m in ms if m['classmeth']),
        'evad': u['eventadapters'], 'varargs': u['varargs'],
    }


def main(root, scanp, stockp, outdir):
    os.makedirs(outdir, exist_ok=True)
    allv = load_all(root)
    tot = {}
    for f in FOLDERS:
        s = Counter()
        for n, u in allv[f].items():
            s.update(stats(u))
        s['files'] = len(allv[f])
        tot[f] = dict(s)
    print('per folder:')
    for f in FOLDERS:
        print('  %-11s %s' % (f, tot[f]))
    json.dump(tot, open(os.path.join(outdir, 'tms_totals.json'), 'w'), indent=1)

    scan = json.load(open(scanp, encoding='utf-8'))
    ps = depth.load_dump(stockp)
    ps_funcs = set(ps['funcs'])
    rows = []
    # latest TMS version of each unit
    latest = {}
    for f in FOLDERS:
        for n, u in allv[f].items():
            latest[n.lower()] = (f, n, u)
    for key, full in depth.UNITS.items():
        if full not in scan:
            continue
        du = depth.delphi_unit(scan[full]['scan'])
        lk = key.lower()
        if lk not in latest:
            rows.append((key, '-', 0, 0, 0, 0))
            continue
        f, n, u = latest[lk]
        t_glob = {m['name'].lower() for m in u['globals']}
        t_const = {c.lower() for c in u['consts']}
        t_cls = {c.lower(): ({m['name'].lower() for m in v['methods']}, {p['name'].lower() for p in v['props']})
                 for c, v in u['classes'].items()}
        r_t = len(du['routines'] & t_glob)
        r_o = len(du['routines'] & ps_funcs)
        r_u = len(du['routines'] & (t_glob | ps_funcs))
        c_t = len(du['consts'] & t_const)
        c_o = len(du['consts'] & set(ps['consts']))
        mm = pm = tm = tp = 0
        mo = po = mu = pu = 0
        for k, dc in du['classes'].items():
            tm_, tp_ = t_cls.get(k, (set(), set()))
            if k in ps['classes']:
                om, op = depth.chain_members(ps, k)
            else:
                om, op = set(), set()
            mm += len(dc['m'])
            pm += len(dc['p'])
            tm += len(dc['m'] & tm_)
            tp += len(dc['p'] & tp_)
            mo += len(dc['m'] & om)
            po += len(dc['p'] & op)
            mu += len(dc['m'] & (tm_ | om))
            pu += len(dc['p'] & (tp_ | op))
        cl_t = sum(1 for k in du['classes'] if k in t_cls)
        cl_o = sum(1 for k in du['classes'] if k in ps['classes'])
        rows.append((key, f, len(du['routines']), r_o, r_t, r_u, len(du['consts']), c_o, c_t,
                     len(du['classes']), cl_o, cl_t, mm, mo, tm, mu, pm, po, tp, pu))
    hdr = ('unit', 'TMS folder', 'routines D', 'ours', 'TMS', 'union', 'consts D', 'ours', 'TMS',
           'classes D', 'ours', 'TMS', 'methods D', 'ours', 'TMS', 'union', 'props D', 'ours', 'TMS', 'union')
    with open(os.path.join(outdir, 'tms_vs_ours.tsv'), 'w', encoding='utf-8') as fh:
        fh.write('\t'.join(hdr) + '\n')
        for r in rows:
            fh.write('\t'.join(str(x) for x in r) + '\n')
    print('\nunit  routines(D/ours/TMS/union)  consts(D/ours/TMS)  classes(D/ours/TMS)  methods(D/ours/TMS/union)  props(D/ours/TMS/union)')
    for r in rows:
        if r[1] == '-':
            print(r[0], 'no TMS file')
            continue
        print('%-10s %-10s R %s/%s/%s/%s  C %s/%s/%s  K %s/%s/%s  M %s/%s/%s/%s  P %s/%s/%s/%s' % (
            r[0], r[1], *r[2:6], *r[6:9], *r[9:12], *r[12:16], *r[16:20]))
    return allv


if __name__ == '__main__':
    main(*sys.argv[1:5])
