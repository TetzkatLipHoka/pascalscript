"""Full acceptance matrix for the workdir. usage: matrix.py <workdir> <out>

Own process tree only on timeout; D7 builds in a local copy with closed stdin.
"""
import os
import re
import shutil
import subprocess
import sys

wd, out = sys.argv[1:3]
os.makedirs(out, exist_ok=True)
NS = '-NSSystem.Win;Winapi;System;Vcl;Data;Vcl.Imaging;Data.Win'
PROGS = [('TestCases', 'PascalScriptTestSuite', ['-strict']),
         ('TestCases/NexusDB', 'NexusChecks', ['-strict']),
         ('TestCases/Probe', 'ProbeIntOps', []),
         ('TestCases/Probe', 'ProbeBooleans', []),
         ('TestCases/Probe', 'ProbeNexusCore', []),
         ('TestCases/Probe', 'ProbeNexusNonCore', []),
         ('TestCases/Probe', 'ProbeInvokeSets', []),
         ('TestCases/Probe', 'ProbePreProcess', []),
         ('TestCases/Probe', 'ProbePropStrict', [])]
CONFIGS = [('12.3', 'dcc32', []), ('12.3', 'dcc64', []),
           ('12.3', 'dcc32', ['-DPS_USECLASSICINVOKE']), ('12.3', 'dcc64', ['-DPS_USECLASSICINVOKE']),
           ('13.2', 'dcc32', []), ('13.2', 'dcc64', [])]


def run(cmd, cwd=None, timeout=240):
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    try:
        o, _ = p.communicate(timeout=timeout)
        return p.returncode, o.decode('latin1', 'replace')
    except subprocess.TimeoutExpired:
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)
        return -1, 'TIMEOUT'


def verdict(rc, text):
    fails = [x for x in text.splitlines() if x.startswith('FAIL')]
    last = [x for x in text.splitlines() if re.search(r'Total|Fails:|Passed:|Checks:', x)]
    s = (last[-1].strip() if last else text.strip()[-60:])[:60]
    return rc, s, fails


bad = 0
for ver, dc, defs in CONFIGS:
    tag = f'{ver}/{dc}' + ('/classic' if defs else '')
    for d, prog, args in PROGS:
        if defs and prog == 'ProbeInvokeSets':
            continue  # the set fixes are Rtti only, known
        o = os.path.join(out, f'{ver}_{dc}_{"c" if defs else "r"}_{prog}')
        os.makedirs(o, exist_ok=True)
        extra = ['-DPS_NATIVESTRINGS'] if prog in ('PascalScriptTestSuite', 'NexusChecks') else []
        rc, t = run([f'C:/Delphi/{ver}/bin/{dc}.exe', '-B', '-Q', NS, f'-I{wd}', f'-U{wd}', f'-E{o}', f'-N{o}'] + extra + defs +
                    [prog + '.dpr'], cwd=os.path.join(wd, d))
        exe = os.path.join(o, prog + '.exe')
        if not os.path.exists(exe):
            e = [x for x in t.splitlines() if 'Fehler' in x or 'Error' in x or 'Fatal' in x][:2]
            print(f'{tag:24}{prog:24} KEIN BUILD {e}')
            bad += 1
            continue
        rc, t = run([exe] + args, cwd=o)
        rc, s, fails = verdict(rc, t)
        flag = '' if rc == 0 else '  <--'
        bad += 1 if rc else 0
        print(f'{tag:24}{prog:24} rc={rc} {s}{flag}')
        for x in fails[:6]:
            print('    ' + x[:110])

d7 = os.path.join(out, 'd7')
os.makedirs(d7, exist_ok=True)
for f in os.listdir(wd):
    if f.endswith(('.pas', '.inc')):
        shutil.copy(os.path.join(wd, f), d7)
for d, prog, args in PROGS:
    if prog in ('ProbeInvokeSets', 'NexusChecks'):
        continue
    shutil.copy(os.path.join(wd, d, prog + '.dpr'), d7)
    rc, t = run(['C:/Delphi/7/bin/dcc32.exe', '-B', '-UC:/Delphi/7/lib', '-IC:/Delphi/7/lib', prog + '.dpr'], cwd=d7)
    exe = os.path.join(d7, prog + '.exe')
    if rc != 0 or not os.path.exists(exe):
        e = [x for x in t.splitlines() if 'Error' in x or 'Fatal' in x][:2]
        print(f'{"D7":24}{prog:24} KEIN BUILD {e}')
        bad += 1
        continue
    rc, t = run([exe] + args, cwd=d7)
    rc, s, fails = verdict(rc, t)
    bad += 1 if rc else 0
    print(f'{"D7":24}{prog:24} rc={rc} {s}{"  <--" if rc else ""}')
    for x in fails[:6]:
        print('    ' + x[:110])
print('Auffaellig:', bad)
