#!/usr/bin/env python3
"""droploop.py - error-driven input reduction for the unit importer.

The importer stops at the first construct it cannot read.  This script
deletes the declaration around the reported position and retries, until the
unit parses or a limit is reached.  It measures how much of a unit survives
without hand work: what is dropped is exactly the manual work that remains.

    python droploop.py <workdir> <impdrv.exe> <repo> <d12_scan.json> Unit [Unit ...]

For each unit prints: parse result, number of drops, the dropped declarations
and (if it parsed) the Delphi 12 compile result of the generated unit.
"""
import os
import re
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import passcan  # noqa: E402
import prep  # noqa: E402
import gen_batch as gb  # noqa: E402


def strip_c(line):
    return re.sub(r'//.*$', '', line).rstrip()


def ends_stmt(line):
    t = strip_c(line)
    t = re.sub(r'\{[^}]*\}', '', t).rstrip()
    return t.endswith(';')


def region(lines, r, msg):
    """Line range (inclusive) of the declaration around 0-based line r."""
    n = len(lines)
    # whole record/class for variant parts and header-level errors
    typ = re.compile(r'^(\s*)\w[\w.<>, ]*\s*=\s*(?:packed\s+)?(class|record|interface|object|dispinterface)\b', re.I)

    def whole_type(from_line):
        k = from_line
        while k >= 0 and not typ.match(lines[k]):
            k -= 1
        if k < 0:
            return None
        ind = typ.match(lines[k]).group(1)
        if ends_stmt(lines[k]) and 'end' not in lines[k].lower():
            return (k, k)
        e = k + 1
        while e < n and not re.match('^' + ind + r'end\b', lines[e], re.I):
            e += 1
        return (k, min(e, n - 1))
    if "'case'" in msg:
        w = whole_type(r)
        if w:
            return w
    # statement start: walk up to the line after the previous ';' / keyword line
    s = r
    while s > 0:
        p = s - 1
        while p >= 0 and not strip_c(lines[p]).strip():
            p -= 1
        if p < 0:
            break
        pt = strip_c(lines[p]).strip().lower()
        if ends_stmt(lines[p]) or pt in ('private', 'protected', 'public', 'published', 'type',
                                         'const', 'var', 'interface', 'strict private',
                                         'strict protected') or pt.endswith(('= class', 'record')):
            break
        s = p
    if typ.match(lines[s]) and r <= s + 1:
        w = whole_type(s)
        if w:
            return w
    e = r
    while e < n - 1 and not ends_stmt(lines[e]):
        e += 1
    return (s, e)


def write(path, lines):
    with open(path, 'w', encoding='cp1252', errors='replace', newline='') as f:
        f.write('\r\n'.join(lines))


def one(work, impdrv, repo, scan, short, maxdrops=80):
    e = [v for k, v in scan.items() if gb_short(k) == short or k == short]
    if not e:
        print(short, 'not in scan')
        return None
    path = e[0]['path']
    raw = passcan.read_text(path)
    txt = gb.flatten(passcan.cond_filter(raw))
    txt = prep.apply_all(txt)
    txt, dotted = gb.undot(txt)
    short_in = short.replace('.', '_')
    ud = os.path.join(work, short_in)
    os.makedirs(ud, exist_ok=True)
    inp = os.path.join(ud, short_in + '.pas')
    lines = txt.replace('\r\n', '\n').split('\n')
    drops = []
    ok = False
    last = ''
    for it in range(maxdrops + 1):
        write(inp, lines)
        rc, out, _ = gb.run([impdrv, inp, os.path.join(ud, 'out')], 90)
        if rc == 0:
            ok = True
            break
        m = re.search(r'At postion: (\d+):(\d+)', out)
        last = ' '.join(out.strip().splitlines()[:2])
        if not m or it == maxdrops:
            break
        r = int(m.group(1)) - 1
        r = min(max(r, 0), len(lines) - 1)
        s, e2 = region(lines, r, out)
        head = re.sub(r'\s+', ' ', ' '.join(l.strip() for l in lines[s:s + 2]))[:90]
        drops.append((s + 1, e2 + 1, head, out.strip().splitlines()[0][:90]))
        for k in range(s, e2 + 1):
            lines[k] = ''
    res = {'unit': short, 'parse': 'OK' if ok else 'FAIL', 'drops': drops, 'last': last,
           'in_lines': sum(1 for l in lines if l.strip())}
    gen = os.path.join(ud, 'out', 'uPSI_%s.pas' % short_in)
    if ok and os.path.exists(gen):
        g = open(gen, encoding='cp1252', errors='replace').read()
        for dn in dotted + (['%s' % short] if '.' in short else []):
            g = re.sub(r'(?<![\w.])%s(?!\w)' % re.escape(dn.replace('.', '_')), dn, g)
        open(gen, 'w', encoding='cp1252', errors='replace').write(g)
        os.makedirs(os.path.join(ud, 'dcu'), exist_ok=True)
        import subprocess
        rc2, o2, _ = gb.run([gb.DCC, '-B', '-Q', '-NS' + gb.NS, '-I' + repo,
                             '-U' + repo + ';' + os.path.join(ud, 'out'),
                             '-E' + os.path.join(ud, 'dcu'), '-N0' + os.path.join(ud, 'dcu'), gen], 120)
        open(os.path.join(ud, 'out', 'dcc.txt'), 'w', encoding='utf-8').write(o2)
        errs, first = gb.classify_dcc(o2)
        res['compile'] = 'OK' if rc2 == 0 else 'ERR'
        res['errs'] = sorted(set(errs))
        res['nerr'] = len(errs)
        res['first'] = first
        res['gen_lines'] = g.count('\n') + 1
        res['gen'] = gen
    return res


def gb_short(full):
    for p in sorted(gb.PREFIXES, key=len, reverse=True):
        if full.lower().startswith(p.lower()):
            return full[len(p):]
    return full


def main():
    work, impdrv, repo, scanp = sys.argv[1:5]
    scan = json.load(open(scanp, encoding='utf-8'))
    prep.UNIT_NAMES = {k.split('.')[-1] for k in scan} | {k for k in scan if '.' not in k}
    out = []
    for u in sys.argv[5:]:
        r = one(work, impdrv, repo, scan, u)
        if r:
            out.append(r)
            print('== %s: parse=%s drops=%d compile=%s errs=%s' % (
                u, r['parse'], len(r['drops']), r.get('compile', '-'), ' '.join(r.get('errs', []))))
            for d in r['drops'][:12]:
                print('   drop %d-%d: %s  <= %s' % d)
            if r['parse'] != 'OK':
                print('   last:', r['last'])
    json.dump(out, open(os.path.join(work, 'droploop.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
