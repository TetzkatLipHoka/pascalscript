#!/usr/bin/env python3
"""guardcheck.py - are the hand-written version guards of the existing importers
consistent with what the original Delphi sources say?

For every registered name in uPSC_/uPSR_<unit> files the script knows (from
versions.py index.json) in which installed Delphi versions the name exists,
and evaluates the guard around it (`{$IF CompilerVersion >= N}` ...) for each
installed version.  Mismatches are:
  unsafe   - guard is true (or absent) where the name does NOT exist -> build error there
  too_narrow - guard is false where the name exists -> feature missing there

    python guardcheck.py <repo> <ver_dir/index.json>
"""
import os
import re
import sys
import json
from collections import defaultdict

CV = {'7': 15, '2009': 20, '10': 30, '10.1': 31, '10.2': 32, '10.3': 33, '10.4': 34,
      '11.3': 35, '12.3': 36, '13.2': 37}
FILES = {
    'uPSC_SysUtils.pas': ['sysutils', 'types'], 'uPSR_SysUtils.pas': ['sysutils', 'types'],
    'uPSC_dateutils.pas': ['dateutils', 'sysutils'], 'uPSR_dateutils.pas': ['dateutils', 'sysutils'],
    'uPSC_Math.pas': ['math', 'types'], 'uPSR_Math.pas': ['math', 'types'],
    'uPSC_StrUtils.pas': ['strutils', 'sysutils'], 'uPSR_StrUtils.pas': ['strutils', 'sysutils'],
}
RE_IF = re.compile(r"\{\$IF\s+(.*?)\}", re.I)
RE_ITEM = [re.compile(p, re.I) for p in (
    r"AddDelphiFunction\(\s*'\s*(?:function|procedure)\s+(\w+)",
    r"AddConstant\(\s*'(\w+)'", r"AddConstantN\(\s*'(\w+)'", r"AddTypeS\(\s*'(\w+)'",
    r"AddTypeCopyN\(\s*'(\w+)'", r"RegisterDelphiFunction\(\s*@(\w+)",
)]


def guard_true(cond, cv):
    c = cond.strip()
    m = re.match(r"CompilerVersion\s*(>=|<=|>|<|=)\s*(\d+)", c, re.I)
    if m:
        op, n = m.group(1), int(m.group(2))
        return {'>=': cv >= n, '<=': cv <= n, '>': cv > n, '<': cv < n, '=': cv == n}[op]
    return None          # Declared()/Defined(): unknown


def main(repo, indexp):
    d = json.load(open(indexp))
    order = d['order']
    idx = d['index']
    tot = defaultdict(int)
    examples = defaultdict(list)
    for fn, units in FILES.items():
        path = os.path.join(repo, fn)
        if not os.path.exists(path):
            continue
        names = {}
        for u in units:
            for k, (fi, la) in idx.get(u, {}).items():
                p = k.split('|')
                if p[0] in ('R', 'C', 'T'):
                    nm = p[1]
                    a, b = names.get(nm, (99, -1))
                    names[nm] = (min(a, fi), max(b, la))
        occ = defaultdict(list)          # name -> [(line, stack)]
        stack = []
        for ln, line in enumerate(open(path, encoding='latin-1'), 1):
            m = RE_IF.search(line)
            if m:
                stack.append(m.group(1))
                continue
            m = re.search(r"\{\$(IFDEF|IFNDEF|IFOPT)\s+(\w+)", line, re.I)
            if m:
                stack.append('?' + m.group(2))
                continue
            if re.search(r"\{\$(IFEND|ENDIF)", line, re.I):
                if stack:
                    stack.pop()
                continue
            if re.search(r"\{\$ELSE", line, re.I) and stack:
                c = stack.pop()
                stack.append(c[1:] if c.startswith('!') else '!' + c)
                continue
            for rx in RE_ITEM:
                for it in rx.findall(line):
                    occ[it.lower()].append((ln, list(stack), it))
        for nm, lst in occ.items():
            if nm not in names:
                tot['name_not_in_family_units'] += 1
                continue
            fi, la = names[nm]
            tot['names'] += 1
            # a name with any Declared()/IFDEF guard is handled by the compiler itself
            if any(any(c.startswith('?') or c.lower().startswith(('declared', '!declared', 'defined', '!defined')) or
                       c.lstrip('!').startswith('?') for c in st) for _, st, _ in lst):
                tot['self_guarded(Declared/IFDEF)'] += 1
                continue
            bad_unsafe, bad_narrow = [], []
            for i, v in enumerate(order):
                exists = fi <= i <= la
                covered = False
                for _, st, _ in lst:
                    g = True
                    for c in st:
                        neg = c.startswith('!')
                        r = guard_true(c[1:] if neg else c, CV[v])
                        r = True if r is None else r
                        g = g and (not r if neg else r)
                    covered = covered or g
                if covered and not exists:
                    bad_unsafe.append(v)
                if exists and not covered:
                    bad_narrow.append(v)
            first = lst[0]
            guarded = any(st for _, st, _ in lst)
            if not guarded and fi > 0:
                tot['unguarded_but_missing_in_older'] += 1
                if len(examples['unguarded_new']) < 14:
                    examples['unguarded_new'].append('%s:%d %s exists from %s' % (fn, first[0], first[2], order[fi]))
            if bad_unsafe and guarded:
                tot['guard_unsafe'] += 1
                if len(examples['unsafe']) < 14:
                    examples['unsafe'].append('%s:%d %s guard %s but absent in %s' % (fn, first[0], first[2], first[1], ','.join(bad_unsafe)))
            if bad_narrow:
                tot['too_narrow'] += 1
                if len(examples['too_narrow']) < 14:
                    examples['too_narrow'].append('%s:%d %s guard %s but exists in %s' % (fn, first[0], first[2], first[1] or 'none', ','.join(bad_narrow)))
            if guarded and not bad_unsafe and not bad_narrow:
                tot['guard_exactly_right_on_installed'] += 1
    print(dict(tot))
    for k, v in examples.items():
        print('--', k)
        for e in v:
            print('   ', e)


if __name__ == '__main__':
    main(*sys.argv[1:3])
