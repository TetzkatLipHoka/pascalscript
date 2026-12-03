"""Runs the older test programs on a dirty heap, each a copy with PSDirtyHeap as its first unit.

usage: python TestCases/tools/dirtyrun.py <workdir> <out> [filter] [--ver 13.2] [--bits 32]
A difference to the normal run, in the exit code or in the FAIL lines, means uninitialized or freed memory was read.
"""
import os
import re
import shutil
import subprocess
import vclatoms
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Generator'))
from spaces import DELPHI  # noqa: E402  where the compilers are (PS_DELPHI, PS_FPC)
import spaces  # noqa: E402  the engine's folder

args = sys.argv[1:]


def opt(name, default):
    if name in args:
        i = args.index(name)
        v = args[i + 1]
        del args[i:i + 2]
        return v
    return default


ver = opt('--ver', '13.2')
bits = opt('--bits', '32')
wd, out = (os.path.abspath(a) for a in args[:2])
flt = args[2] if len(args) > 2 else ''
SRC, UNITS = spaces.src(wd), spaces.src_units(wd)  # the engine's include folder and unit path
NS = '-NSSystem.Win;Winapi;System;Vcl;Data;Vcl.Imaging;Data.Win'
LIB = f'{DELPHI}/{ver}/lib/win{bits}/release'
PROGS = [('TestCases', 'PascalScriptTestSuite', ['-strict']), ('TestCases/NexusDB', 'NexusChecks', ['-strict']),
         ('TestCases/Probe', 'ProbeIntOps', []), ('TestCases/Probe', 'ProbeBooleans', []),
         ('TestCases/Probe', 'ProbeNexusCore', []), ('TestCases/Probe', 'ProbeNexusNonCore', []),
         ('TestCases/Probe', 'ProbeInvokeSets', []), ('TestCases/Probe', 'ProbePreProcess', []),
         ('TestCases/Probe', 'ProbePropStrict', []), ('TestCases', 'MiniTest', []), ('TestCases', 'TestWide', []),
         ('TestCases', 'TestRec', []), ('TestCases', 'TestSysUtils', []), ('TestCases', 'TestDump', []),
         ('TestCases', 'TestPChar', []), ('TestCases', 'TestDll', []), ('TestCases', 'TestAddType', []),
         ('TestCases', 'TestCom', []), ('TestCases', 'TestIntf', []), ('TestCases', 'TestRaise', ['alpha', 'beta 2']),
         ('TestCases', 'TestMerge', [])]


def run(cmd, cwd, env=None, timeout=900):
    p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    try:
        o, _ = p.communicate(timeout=timeout)
        return p.returncode, o.decode('latin1', 'replace')
    except subprocess.TimeoutExpired:
        vclatoms.kill(p)
        return -1, 'TIMEOUT'


def fails(t):
    return sorted(x.strip() for x in t.splitlines() if x.startswith('FAIL') or 'Exception' in x or 'violation' in x)


for d, prog, a in PROGS:
    if flt and flt not in prog:
        continue
    o = os.path.join(out, prog)
    os.makedirs(o, exist_ok=True)
    src = open(os.path.join(wd, d, prog + '.dpr'), 'rb').read().decode('latin1')
    new, n = re.subn(r'(?mi)^uses\b', 'uses PSDirtyHeap,', src, count=1)
    assert n == 1, prog
    # a copy beside the original, for its relative includes and units
    copy = os.path.join(wd, d, prog + '_dirty.dpr')
    new = re.sub(r'(?mi)^program\s+\w+', f'program {prog}_dirty', new, count=1)
    open(copy, 'wb').write(new.encode('latin1'))
    try:
        rc, t = run([f'{DELPHI}/{ver}/bin/dcc{bits}.exe', '-B', '-Q', NS, f'-I{SRC};{LIB};{wd}/TestCases/Mega', f'-U{UNITS};{LIB};{wd}/TestCases/Mega;{wd}/{d}',
                     f'-R{LIB}', f'-E{o}', f'-N{o}', '-DPS_NATIVESTRINGS', prog + '_dirty.dpr'], os.path.join(wd, d))
    finally:
        os.remove(copy)
    exe = os.path.join(o, prog + '_dirty.exe')
    if rc or not os.path.exists(exe):
        print(f'{prog:26} KEIN BUILD {t[-200:]!r}', flush=True)
        continue
    env_clean = dict(os.environ)
    env_dirty = dict(os.environ, PS_DIRTYHEAP='1')
    rc0, t0 = run([exe] + a, o, env_clean)
    rc1, t1 = run([exe] + a, o, env_dirty)
    f0, f1 = fails(t0), fails(t1)
    mark = '' if rc0 == rc1 and f0 == f1 else '  <-- UNTERSCHIED'
    print(f'{prog:26} sauber rc={rc0} ({len(f0)} FAIL)  dirty rc={rc1} ({len(f1)} FAIL){mark}', flush=True)
    for x in [x for x in f1 if x not in f0][:15]:
        print('    ' + x[:170], flush=True)
    if rc1 < 0 or rc1 > 255:
        print('    last lines: ' + ' | '.join(t1.splitlines()[-4:])[:300], flush=True)
