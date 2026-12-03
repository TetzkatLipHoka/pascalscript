"""Builds the workdir's own TestCases against baseline and current tree and compares their output.

usage: regress.py <base-tree> <current-tree> <testcases> <out-dir>
Prints one line per test+config: exit codes, FAIL counts and whether stdout differs.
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

base, cur, tests, out = sys.argv[1:5]
TESTS = ['MiniTest', 'TestWide', 'TestRec', 'TestSysUtils', 'TestDump', 'TestPChar', 'TestDll',
         'TestAddType', 'TestCom', 'TestIntf', 'TestRaise', 'TestMerge']
ARGS = {'TestRaise': ['alpha', 'beta 2']}
NS = '-NSSystem.Win;Winapi;System;Vcl;Data'
ADDR = re.compile(rb'(0x|\$|address )[0-9A-Fa-f]{6,16}')


def ansi_copy(src, name):
    d = os.path.join(out, name)
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(src):
        if f.endswith(('.pas', '.inc')):
            shutil.copy(os.path.join(src, f), d)
    p = os.path.join(d, 'PascalScript.inc')
    b = open(p, 'rb').read().replace(b'{$DEFINE PS_NATIVESTRINGS}', b'{.$DEFINE PS_NATIVESTRINGS}')
    open(p, 'wb').write(b)
    return d


def build_run(test, tree, dcc, defines, tag):
    o = os.path.join(out, tag, test)
    os.makedirs(o, exist_ok=True)
    cmd = [dcc, '-B', '-Q', NS, '-I' + spaces.src(tree), '-U' + spaces.src(tree), '-E' + o, '-N' + o] + defines + [test + '.dpr']
    r = subprocess.run(cmd, cwd=tests, capture_output=True, stdin=subprocess.DEVNULL, timeout=180)
    exe = os.path.join(o, test + '.exe')
    if not os.path.exists(exe):
        errs = [x for x in r.stdout.split(b'\n') if b'Fehler' in x or b'Fatal' in x]
        return None, b'BUILD: ' + b' | '.join(errs[:2])
    try:
        rr = subprocess.run([exe] + ARGS.get(test, []), capture_output=True, stdin=subprocess.DEVNULL, timeout=90, cwd=o)
    except subprocess.TimeoutExpired:
        return -999, b'TIMEOUT'
    finally:
        vclatoms.clean_dead()           # a crash, or the kill of the timeout, leaves the VCL's atoms
    return rr.returncode, rr.stdout + rr.stderr


def fails(s):
    return len(re.findall(rb'(?m)^\s*FAIL', s))


CONFIGS = [
    ('w32', f'{DELPHI}/12.3/bin/dcc32.exe', []),
    ('w64', f'{DELPHI}/12.3/bin/dcc64.exe', []),
    ('w32c', f'{DELPHI}/12.3/bin/dcc32.exe', ['-DPS_USECLASSICINVOKE']),
    ('w64c', f'{DELPHI}/12.3/bin/dcc64.exe', ['-DPS_USECLASSICINVOKE']),
    ('w32a', f'{DELPHI}/12.3/bin/dcc32.exe', []),
    ('w64a', f'{DELPHI}/12.3/bin/dcc64.exe', []),
]
base_a = ansi_copy(spaces.src(base), 'tree_base_ansi')
cur_a = ansi_copy(spaces.src(cur), 'tree_cur_ansi')
bad = 0
for cfg, dcc, d in CONFIGS:
    bt, ct = (base_a, cur_a) if cfg.endswith('a') else (base, cur)
    for t in TESTS:
        rb_, ob = build_run(t, bt, dcc, d, 'b_' + cfg)
        rc, oc = build_run(t, ct, dcc, d, 'c_' + cfg)
        same = ADDR.sub(b'@', ob) == ADDR.sub(b'@', oc)
        flag = '' if same and rb_ == rc else '  <-- ANDERS'
        if flag or (rc not in (0,)) or fails(oc):
            bad += 1
            print(f'{cfg:5}{t:14} base rc={rb_} fail={fails(ob)}  cur rc={rc} fail={fails(oc)}{flag}')
            if flag:
                la, lb = ob.splitlines(), oc.splitlines()
                for x, y in zip(la, lb):
                    if ADDR.sub(b'@', x) != ADDR.sub(b'@', y):
                        print('      base:', x[:110])
                        print('      cur :', y[:110])
                        break
                else:
                    print('      lines:', len(la), len(lb), (la or lb)[-1:][:1])
print('Auffaellig:', bad, 'von', len(CONFIGS) * len(TESTS))
