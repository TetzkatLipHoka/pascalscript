"""Acceptance matrix: builds and runs the test programs on every installed Windows compiler.

usage: python TestCases/tools/matrix.py <workdir> <out> [filter] [program]
filter: only configurations whose name contains it, e.g. 12.3, dcc64, classic, fpc, D7; '' for all.
program: only programs whose name contains it, e.g. MegaSuite.
Builds outside the repository. Delphi 7 and 2009 build in a local copy (long paths can hang D7).
On a timeout only its own process tree is killed, parallel builds stay alive.
Mobile, macOS and Linux compilers do not count here; the programs are plain console programs,
so on those platforms somebody can just build and run them.
"""
import os
import re
import shutil
import subprocess
import sys

import vclatoms

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Generator'))
import spaces  # noqa: E402  the LCL's units

wd = os.path.abspath(sys.argv[1])
out = os.path.abspath(sys.argv[2])
flt = sys.argv[3] if len(sys.argv) > 3 else ''
only = sys.argv[4] if len(sys.argv) > 4 else ''
os.makedirs(out, exist_ok=True)
SRC, UNITS = spaces.src(wd), spaces.src_units(wd)  # the engine's include folder and unit path
NS = '-NSSystem.Win;Winapi;System;Vcl;Data;Vcl.Imaging;Data.Win'
MEGA = 'MegaSuite'
PROGS = [('TestCases/Mega', MEGA, ['-strict']),
         ('TestCases', 'PascalScriptTestSuite', ['-strict']),
         ('TestCases/NexusDB', 'NexusChecks', ['-strict']),
         ('TestCases/Probe', 'ProbeIntOps', []),
         ('TestCases/Probe', 'ProbeBooleans', []),
         ('TestCases/Probe', 'ProbeNexusCore', []),
         ('TestCases/Probe', 'ProbeNexusNonCore', []),
         ('TestCases/Probe', 'ProbeInvokeSets', []),
         ('TestCases/Probe', 'ProbePreProcess', []),
         ('TestCases/Probe', 'ProbePropStrict', []),
         ('Tools/IFPS', 'IFPSCheck', ['-fixtures', os.path.join(wd, 'Tools', 'IFPS', 'fixtures')])]
# NexusChecks is written for current compilers, ProbeInvokeSets tests the Rtti.Invoke path only
OLD_SKIP = {'NexusChecks', 'ProbeInvokeSets'}
# the non-core units need the LCL on FPC
FPC_SKIP = OLD_SKIP | {'ProbeNexusNonCore'}
NATIVE = {'PascalScriptTestSuite', 'NexusChecks', MEGA}
# a second round of the suite on a heap full of garbage, watching for leaks, on one compiler of each kind
DIRTY = {'13.2/dcc32', '13.2/dcc64', 'D2009', 'fpc-w32'}
# pmatrix.py --quick: a step between two full runs, without them
if os.environ.get('MATRIX_QUICK'):
    DIRTY = set()
# pmatrix.py --break: the suite stops at its first failure
if os.environ.get('MATRIX_BREAK'):
    PROGS = [(d, p, a + ['-break'] if p == MEGA else a) for d, p, a in PROGS]


def run(cmd, cwd=None, timeout=300):
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    try:
        o, _ = p.communicate(timeout=timeout)
        left = vclatoms.check(p.pid)
        vclatoms.clean_dead()                # what its children left (NexusChecks' killed checks)
        return p.returncode, o.decode('latin1', 'replace') + left
    except subprocess.TimeoutExpired:
        vclatoms.kill(p)
        return -1, 'TIMEOUT'


ERR = re.compile(r'\b(Fehler|Error|Fatal|Schwerwiegend)\b')
bad = 0


def report(tag, prog, exe, args, build_out, cwd=None):
    global bad
    if not os.path.exists(exe):
        e = [re.sub(r'^.*[\\/]', '', x.strip()) for x in build_out.splitlines() if ERR.search(x) and 'Warn' not in x][:3]
        print(f'{tag:24}{prog:24} KEIN BUILD {e}'[:220], flush=True)
        bad += 1
        return
    if prog.startswith(MEGA):
        exe_cmd = [sys.executable, os.path.join(wd, 'TestCases', 'tools', 'megarun.py'), exe]
    else:
        exe_cmd = [exe]
    rc, t = run(exe_cmd + args, cwd=cwd or os.path.dirname(exe), timeout=3600)
    # the whole output beside the program, and what names a test in the log: which test it was, even when it
    # happens only now and then
    with open(os.path.join(os.path.dirname(exe), prog.replace(' ', '') + '.out.txt'), 'w', encoding='latin1',
              errors='replace') as f:
        f.write(t)
    # a known failure is no news, unless it ended the program or hung
    fails = [x for x in t.splitlines() if x.startswith(('FAIL', 'XPASS', 'LEAK', vclatoms.LEFT)) or
             (x.startswith('XFAIL') and ('ended with' in x or 'hung' in x))]
    last = [x for x in t.splitlines() if re.search(r'Total|Fails:|Passed:|Checks:', x)]
    s = (last[-1].strip() if last else t.strip()[-70:])[:70]
    # a program that ended by itself and left its VCL atoms is a finding even where it passed (see vclatoms)
    atoms = any(x.startswith(vclatoms.LEFT) for x in t.splitlines())
    print(f'{tag:24}{prog:24} rc={rc} {s}{"  <--" if rc or atoms else ""}', flush=True)
    bad += 1 if rc or atoms else 0
    for x in fails[:12]:
        print('    ' + x[:160], flush=True)
    if len(fails) > 12:
        print(f'    ... {len(fails) - 12} more in {prog.replace(" ", "")}.out.txt', flush=True)
    if prog == MEGA and tag in DIRTY:
        report(tag, prog + ' -dirty', exe, args + ['-dirty', '-leaks'], build_out, cwd)


def delphi(ver, dc, defs=()):
    tag = f'{ver}/{dc}' + ('/classic' if defs else '')
    if flt and flt not in tag:
        return
    for d, prog, args in PROGS:
        if defs and prog == 'ProbeInvokeSets':
            continue  # the set fixes are Rtti only, known
        o = os.path.join(out, f'{ver}_{dc}_{"c" if defs else "r"}_{prog}')
        os.makedirs(o, exist_ok=True)
        extra = ['-DPS_NATIVESTRINGS'] if prog in NATIVE else []
        lib = f'{spaces.DELPHI}/{ver}/lib/{"win32" if dc == "dcc32" else "win64"}/release'  # not every dcc32.cfg names it
        if prog == MEGA:   # SynEdit's generated import, the line of this compiler (sec_hostsyn)
            lib = ';'.join([lib] + spaces.synedit_dirs(spaces.BY_NAME[f'd{ver}-{"w32" if dc == "dcc32" else "w64"}']))
            extra.append('-DMEGA_SYNEDIT')
        rc, t = run([f'{spaces.DELPHI}/{ver}/bin/{dc}.exe', '-B', '-Q', NS, f'-I{SRC};{lib}', f'-U{UNITS};{lib}', f'-R{lib}', f'-E{o}', f'-N{o}'] + extra + list(defs) +
                    [prog + '.dpr'], cwd=os.path.join(wd, d))
        report(tag, prog, os.path.join(o, prog + '.exe'), args, t)


def classic_compiler(ver):
    tag = 'D' + ver
    if flt and flt not in tag:
        return
    d0 = os.path.join(out, 'local_' + ver)
    os.makedirs(d0, exist_ok=True)
    for src in UNITS.split(';') + [os.path.join(wd, 'TestCases', 'Mega'), os.path.join(wd, 'Tools', 'IFPS')]:
        for f in os.listdir(src):
            if f.endswith(('.pas', '.inc')):
                shutil.copy(os.path.join(src, f), d0)
    for d, prog, args in PROGS:
        if prog in OLD_SKIP:
            continue
        shutil.copy(os.path.join(wd, d, prog + '.dpr'), d0)
        lib = f'{spaces.DELPHI}/{ver}/lib'
        extra = ['-DPS_NATIVESTRINGS'] if (prog in NATIVE and ver != '7') else []
        if prog == MEGA:   # SynEdit's generated import, the classic line (sec_hostsyn)
            lib = ';'.join([lib] + spaces.synedit_dirs(spaces.BY_NAME[f'd{ver}-w32']))
            extra.append('-DMEGA_SYNEDIT')
        rc, t = run([f'{spaces.DELPHI}/{ver}/bin/dcc32.exe', '-B', '-U' + lib, '-I' + lib] + extra + [prog + '.dpr'], cwd=d0)
        report(tag, prog, os.path.join(d0, prog + '.exe') if rc == 0 else '', args, t, cwd=d0)


def fpc(name, drv):
    if flt and flt not in name:
        return
    for d, prog, args in PROGS:
        if prog in FPC_SKIP:
            continue
        o = os.path.join(out, f'{name}_{prog}')
        os.makedirs(o, exist_ok=True)
        # MegaSuite runs the generated VCL libraries on the LCL
        plat = 'w64' if '-Twin64' in drv else 'w32'
        # and SynEdit's generated import on Lazarus' SynEdit (sec_hostsynl)
        lcl = ['-Fu' + x for x in spaces.lcl_dirs(plat) + spaces.synedit_units(plat)] + ['-dMEGA_SYNEDIT'] if prog == MEGA else []
        rc, t = run([spaces.FPC_BIN, '-Mdelphi', f'-Fu{UNITS}', f'-Fi{SRC}', f'-FE{o}', f'-FU{o}'] + drv + lcl +
                    ['-dPS_NATIVESTRINGS'] * (prog in NATIVE) + [prog + '.dpr'], cwd=os.path.join(wd, d))
        report(name, prog, os.path.join(o, prog + '.exe') if rc == 0 else '', args, t)


PROGS = [x for x in PROGS if only in x[1]]
classic_compiler('7')
classic_compiler('2009')
for v in ['10', '10.1', '10.2', '10.3', '10.4', '11.3', '12.3', '13.2']:
    for dc in ['dcc32', 'dcc64']:
        delphi(v, dc)
for dc in ['dcc32', 'dcc64']:
    delphi('12.3', dc, ['-DPS_USECLASSICINVOKE'])
fpc('fpc-w32', [])
fpc('fpc-w64', ['-Twin64', '-Px86_64'])
print('Auffaellig:', bad, flush=True)
