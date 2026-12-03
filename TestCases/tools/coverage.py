"""Line coverage of the library over all test programs, merged, with what is still uncovered per routine.

usage: python TestCases/tools/coverage.py <workdir> <out> [filter] [--config rtti|classic] [--bits 32|64] [--ver 12.3]
filter: only programs whose name contains it. Needs DelphiCodeCoverage (its folder in PS_COVERAGE) and Delphi 12.3 by default.
Writes <out>/summary.txt and <out>/uncovered.txt. NexusChecks runs each check in a child process,
which the tool cannot follow, so it is measured check by check through -run.
"""
import concurrent.futures
import os
import re
import subprocess
import vclatoms
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Generator'))
from spaces import DELPHI  # noqa: E402  where the compilers are (PS_DELPHI, PS_FPC)
import spaces  # noqa: E402  the engine's folder
import xml.etree.ElementTree as ET

args = sys.argv[1:]


def opt(name, default):
    if name in args:
        i = args.index(name)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return default


config = opt('--config', 'rtti')
bits = opt('--bits', '32')
ver = opt('--ver', '12.3')
wd, out = (os.path.abspath(a) for a in args[:2])
flt = args[2] if len(args) > 2 else ''
os.makedirs(out, exist_ok=True)
SRC, UNITS = spaces.src(wd), spaces.src_units(wd)  # the engine's include folder and unit path

TOOL = os.environ.get('PS_COVERAGE', 'DelphiCodeCoverage') + f'/Win{bits}/CodeCoverage.exe'
DCC = f'{DELPHI}/{ver}/bin/dcc{bits}.exe'
LIB = f'{DELPHI}/{ver}/lib/win{bits}/release'
NS = '-NSSystem.Win;Winapi;System;Vcl;Data;Vcl.Imaging;Data.Win'
PROGS = [('TestCases/Mega', 'MegaSuite', ['-strict']),
         ('TestCases', 'PascalScriptTestSuite', ['-strict']),
         ('TestCases/Probe', 'ProbeIntOps', []),
         ('TestCases/Probe', 'ProbeBooleans', []),
         ('TestCases/Probe', 'ProbeNexusCore', []),
         ('TestCases/Probe', 'ProbeNexusNonCore', []),
         ('TestCases/Probe', 'ProbeInvokeSets', []),
         ('TestCases/Probe', 'ProbePreProcess', []),
         ('TestCases/Probe', 'ProbePropStrict', []),
         ('TestCases', 'MiniTest', []), ('TestCases', 'TestWide', []), ('TestCases', 'TestRec', []),
         ('TestCases', 'TestSysUtils', []), ('TestCases', 'TestDump', []), ('TestCases', 'TestPChar', []),
         ('TestCases', 'TestDll', []), ('TestCases', 'TestAddType', []), ('TestCases', 'TestCom', []),
         ('TestCases', 'TestIntf', []), ('TestCases', 'TestRaise', ['alpha', 'beta']), ('TestCases', 'TestMerge', []),
         ('TestCases/NexusDB', 'NexusChecks', None)]


def units():
    return sorted(f[:-4] for f in os.listdir(SRC) if f.endswith('.pas') and f.startswith('uPS'))


def build(d, prog):
    o = os.path.join(out, 'b_' + prog)
    os.makedirs(o, exist_ok=True)
    defs = ['-DPS_NATIVESTRINGS'] + (['-DPS_USECLASSICINVOKE'] if config == 'classic' else [])
    r = subprocess.run([DCC, '-B', '-Q', '-GD', '-$D+', '-$L+', '-$O-', NS, f'-I{SRC};{LIB}', f'-U{UNITS};{LIB};{os.path.join(wd, d)}',
                        f'-R{LIB}', f'-E{o}', f'-N{o}'] + defs + [prog + '.dpr'],
                       cwd=os.path.join(wd, d), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    if r.returncode:
        print('KEIN BUILD', prog, r.stdout.decode('latin1')[-300:], flush=True)
        return None
    return o


def run_cov(o, prog, a, tag):
    """One run under the coverage tool; returns {file: {line: hit}}."""
    od = os.path.join(o, 'cov_' + tag)
    os.makedirs(od, exist_ok=True)
    lst = os.path.join(o, 'units.lst')
    cmd = [TOOL, '-e', os.path.join(o, prog + '.exe'), '-m', os.path.join(o, prog + '.map'), '-uf', lst,
           '-sp', SRC, '-od', od, '-xml', '-xmllines']
    if a:
        cmd += ['-a'] + [('^' + x if x.startswith('-') else x) for x in a]  # the tool takes a leading - as its own switch
    p = subprocess.Popen(cmd, cwd=o, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
    try:
        p.wait(timeout=600)
    except subprocess.TimeoutExpired:
        vclatoms.kill(p)
        print('TIMEOUT', prog, tag, flush=True)
    res = {}
    x = os.path.join(od, 'CodeCoverage_Summary.xml')
    if not os.path.exists(x):
        return res
    for f in ET.parse(x).getroot().iter('file'):
        m = res.setdefault(f.attrib['name'], {})
        for pair in (f.text or '').split(';'):
            if '=' in pair:
                ln, hit = pair.split('=')
                m[int(ln)] = m.get(int(ln), 0) or int(hit)
    return res


def merge(total, part):
    for f, m in part.items():
        t = total.setdefault(f, {})
        for ln, hit in m.items():
            t[ln] = t.get(ln, 0) or hit


total = {}
per_prog = {}
for d, prog, a in PROGS:
    if flt and flt not in prog:
        continue
    if not os.path.exists(os.path.join(wd, d, prog + '.dpr')):
        continue
    o = build(d, prog)
    if not o:
        continue
    open(os.path.join(o, 'units.lst'), 'w').write('\n'.join(units()) + '\n')
    part = {}
    if a is not None:
        merge(part, run_cov(o, prog, a, 'all'))
    else:
        lst = subprocess.run([os.path.join(o, prog + '.exe'), '-list'], stdout=subprocess.PIPE, stdin=subprocess.DEVNULL)
        n = len([x for x in lst.stdout.decode('latin1').splitlines() if x.strip()])
        with concurrent.futures.ThreadPoolExecutor(8) as ex:
            for r in ex.map(lambda i: run_cov(o, prog, ['-run', str(i), '-strict'], str(i)), range(n)):
                merge(part, r)
    per_prog[prog] = sum(1 for f in part.values() for h in f.values() if h)
    print(f'{prog:26} {per_prog[prog]} lines', flush=True)
    merge(total, part)

ROUTINE = re.compile(r'^(class\s+)?(function|procedure|constructor|destructor)\s+([\w.]+)', re.I)
with open(os.path.join(out, 'summary.txt'), 'w') as s, open(os.path.join(out, 'uncovered.txt'), 'w') as u:
    rows = []
    for f, m in sorted(total.items()):
        n, c = len(m), sum(1 for h in m.values() if h)
        rows.append((f, n, c))
        p = os.path.join(SRC, f)
        src = open(p, 'rb').read().decode('latin1').splitlines() if os.path.exists(p) else []
        names = {}
        cur = '?'
        for i, line in enumerate(src, 1):
            g = ROUTINE.match(line)
            if g:
                cur = g.group(3)
            names[i] = cur
        groups = {}
        for ln, h in sorted(m.items()):
            g = groups.setdefault(names.get(ln, '?'), [0, []])
            g[0] += 1
            if not h:
                g[1].append(ln)
        u.write(f'=== {f}: {c}/{n}\n')
        for name, (cnt, miss) in sorted(groups.items(), key=lambda kv: -len(kv[1][1])):
            if miss:
                u.write(f'{len(miss):6}/{cnt:<6}{name}: {",".join(map(str, miss[:40]))}{" ..." if len(miss) > 40 else ""}\n')
    tn = sum(r[1] for r in rows)
    tc = sum(r[2] for r in rows)
    for f, n, c in sorted(rows, key=lambda r: r[1] - r[2], reverse=True):
        s.write(f'{f:28}{c:7}/{n:<7}{100 * c // max(n, 1):4} %  fehlen {n - c}\n')
    s.write(f'{"Summe":28}{tc:7}/{tn:<7}{100 * tc // max(tn, 1):4} %\n')
print(open(os.path.join(out, 'summary.txt')).read())
