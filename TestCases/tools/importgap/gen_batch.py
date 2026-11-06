#!/usr/bin/env python3
"""gen_batch.py - run the unit importer (impdrv.exe) over many units and try
to compile what it generates.  Everything happens OUTSIDE the repo.

    python gen_batch.py <workdir> <variant> <impdrv.exe> <repo> <d12_scan.json> [units...]

variant  d12 : Delphi 12.3 source, conditionals evaluated (Win32), unit and uses
               names flattened (System.SysUtils -> SysUtils), as the repo's
               importers are named
         d7  : Delphi 7 source as it is
Writes <workdir>/<variant>/result.tsv (+ per-unit out dir with the generated
unit, the importer log and the compiler output).
"""
import os
import re
import sys
import json
import glob
import subprocess
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import passcan  # noqa: E402
import prep  # noqa: E402

DCC = r'C:\Delphi\12.3\bin\dcc32.exe'
NS = 'System.Win;Winapi;System;Vcl;Data;Datasnap;Xml;Web'
ENV = dict(os.environ, MSYS_NO_PATHCONV='1', MSYS2_ARG_CONV_EXCL='*')
PREFIXES = ['System.Win.', 'Vcl.Imaging.', 'Vcl.Samples.', 'Vcl.Shell.', 'Vcl.Touch.',
            'Data.Win.', 'Datasnap.Win.', 'Winapi.', 'System.', 'Vcl.', 'Data.',
            'Datasnap.', 'Xml.', 'Soap.', 'Web.']


def flatten(text):
    """Strip namespace prefixes from the unit header and uses clauses."""
    pat = '|'.join(re.escape(p) for p in sorted(PREFIXES, key=len, reverse=True))
    return re.sub(r'(?<![\w.])(?:%s)(?=[A-Za-z_])' % pat, '', text)


_USES_RE = re.compile(r'(?is)\b(unit|uses)\b([^;]*);')
_DOT_RE = re.compile(r'\b([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+)\b')


def undot(text):
    """The importer cannot read dotted unit names (System.Hash).  Rename them
    in the unit header and uses clauses to A_B; returns (text, [A.B ...])."""
    found = []

    def fix_clause(m):
        body = m.group(2)

        def fix_name(n):
            found.append(n.group(1))
            return n.group(1).replace('.', '_')
        return m.group(1) + _DOT_RE.sub(fix_name, body) + ';'
    return _USES_RE.sub(fix_clause, text), sorted(set(found))


def run(cmd, timeout):
    t0 = time.time()
    try:
        p = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, timeout=timeout,
                           env=ENV)
        out = (p.stdout + p.stderr).decode('cp1252', 'replace')
        return p.returncode, out, time.time() - t0
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill', '/F', '/IM', os.path.basename(cmd[0])],
                       capture_output=True)
        return -9, 'TIMEOUT', time.time() - t0


def classify_dcc(out):
    errs = re.findall(r'(?:Fehler|Schwerwiegend|Error|Fatal)[^\n]*?\b([EF]\d{4})\b', out)
    first = ''
    m = re.search(r'^(.*?(?:Fehler|Schwerwiegend)[^\n]*)$', out, re.M)
    if m:
        first = m.group(1)[-160:]
    return errs, first


def main():
    work, variant, impdrv, repo, scanp = sys.argv[1:6]
    only = {u.lower() for u in sys.argv[6:]}
    scan = json.load(open(scanp, encoding='utf-8'))
    prep.UNIT_NAMES = {k.split('.')[-1] for k in scan} | {k for k in scan if '.' not in k}
    base = os.path.join(work, variant)
    os.makedirs(base, exist_ok=True)
    rows = []
    jobs = []
    if variant == 'd12':
        import inventory
        for full, e in scan.items():
            if inventory.category(full) in ('foreign-platform', 'internal', 'winapi-exotic'):
                continue
            short = full
            for p in sorted(PREFIXES, key=len, reverse=True):
                if full.lower().startswith(p.lower()):
                    short = full[len(p):]
                    break
            jobs.append((short, e['path'], full))
    else:
        d7 = r'C:\Delphi\7\source'
        for sub in ('RTL\\Common', 'RTL\\Sys', 'RTL\\Win', 'VCL'):
            for p in sorted(glob.glob(os.path.join(d7, sub, '*.pas'))):
                n = os.path.splitext(os.path.basename(p))[0]
                jobs.append((n, p, n))
    for short, path, full in jobs:
        if only and short.lower() not in only:
            continue
        ud = os.path.join(base, short)
        os.makedirs(ud, exist_ok=True)
        raw = passcan.read_text(path)
        if variant == 'd12':
            txt = flatten(passcan.cond_filter(raw))
        else:
            txt = passcan.cond_filter(raw, passcan.DEFINES_D7, 15.0)
        if os.environ.get('PREP'):
            names = None if os.environ['PREP'] == 'all' else set(os.environ['PREP'].split(','))
            txt = prep.apply_all(txt, names)
        txt, dotted = undot(txt)
        if '.' in short:
            dotted.append(short)
            short_in = short.replace('.', '_')
        else:
            short_in = short
        inp = os.path.join(ud, short_in + '.pas')
        with open(inp, 'w', encoding='cp1252', errors='replace', newline='\r\n') as f:
            f.write(txt)
        rc, out, dt = run([impdrv, inp, os.path.join(ud, 'out')], 90)
        ls = [l for l in out.strip().splitlines() if l.startswith(('OK', 'EXC', 'Exception', 'TIMEOUT'))]
        full = out.strip().splitlines()
        out = (ls[0] if ls else out.strip()[-200:]).strip()
        if out.startswith('EXC'):
            out += ' | ' + ' '.join(l.strip() for l in full[1:3])
        row = {'unit': short, 'full': full, 'src_lines': raw.count('\n') + 1,
               'parse': 'OK' if rc == 0 else ('TIMEOUT' if rc == -9 else 'EXC'),
               'msg': out[:200].replace('\t', ' '), 'sec': round(dt, 1)}
        gen = os.path.join(ud, 'out', 'uPSI_%s.pas' % short_in)
        if os.path.exists(gen) and dotted:
            g = open(gen, encoding='cp1252', errors='replace').read()
            for dn in dotted:
                g = re.sub(r'(?<![\w.])%s(?!\w)' % re.escape(dn.replace('.', '_')), dn, g)
            open(gen, 'w', encoding='cp1252', errors='replace').write(g)
        row['gen_lines'] = sum(1 for _ in open(gen, encoding='cp1252', errors='replace')) \
            if os.path.exists(gen) else 0
        row['compile'] = ''
        row['errs'] = ''
        row['first'] = ''
        if rc == 0 and os.path.exists(gen):
            os.makedirs(os.path.join(ud, 'dcu'), exist_ok=True)
            rc2, o2, _ = run([DCC, '-B', '-Q', '-NS' + NS, '-I' + repo,
                              '-U' + repo + ';' + os.path.join(ud, 'out'),
                              '-E' + os.path.join(ud, 'dcu'), '-N0' + os.path.join(ud, 'dcu'),
                              gen], 120)
            open(os.path.join(ud, 'out', 'dcc.txt'), 'w', encoding='utf-8').write(o2)
            errs, first = classify_dcc(o2)
            row['compile'] = 'OK' if rc2 == 0 else 'ERR'
            row['errs'] = ' '.join(sorted(set(errs)))
            row['nerr'] = len(errs)
            row['first'] = first.replace('\t', ' ')
        rows.append(row)
        print(short, row['parse'], row['compile'], row['msg'][:80], flush=True)
    cols = ['unit', 'full', 'src_lines', 'parse', 'msg', 'sec', 'gen_lines', 'compile', 'errs', 'first']
    with open(os.path.join(base, 'result.tsv'), 'w', encoding='utf-8') as f:
        f.write('\t'.join(cols) + '\n')
        for r in rows:
            f.write('\t'.join(str(r.get(c, '')) for c in cols) + '\n')


if __name__ == '__main__':
    main()
