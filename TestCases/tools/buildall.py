"""Builds the engine units on every installed Windows compiler, all errors listed. Nothing is linked.

usage: python TestCases/tools/buildall.py <source tree> <work dir> [filter]
Works in a local copy (Delphi 7 can hang on long paths); on a timeout only its own process tree is killed.
Mobile, macOS and Linux compilers do not count here.
"""
import os
import re
import shutil
import subprocess
import vclatoms
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Generator'))
from spaces import DELPHI as DELPHI_ROOT, FPC_BIN  # noqa: E402  where the compilers are (PS_DELPHI, PS_FPC)
import spaces  # noqa: E402  the engine's folder

src, work = sys.argv[1:3]
src = spaces.src(src)  # the tree's engine units
flt = sys.argv[3] if len(sys.argv) > 3 else ''
os.makedirs(work, exist_ok=True)
for f in os.listdir(src):
    if f.endswith(('.pas', '.inc')):
        shutil.copy(os.path.join(src, f), work)

UNITS = ['uPSUtils', 'uPSCompiler', 'uPSRuntime', 'uPSPreProcessor', 'uPSDebugger', 'uPSDisassembly',
         'uPSC_std', 'uPSR_std', 'uPSC_classes', 'uPSR_classes', 'uPSC_SysUtils', 'uPSR_SysUtils',
         'uPSC_Math', 'uPSR_Math', 'uPSC_StrUtils', 'uPSR_StrUtils', 'uPSC_dateutils', 'uPSR_dateutils',
         'uPSC_dll', 'uPSR_dll', 'uPSStdLib']
open(os.path.join(work, 'PlatCore.pas'), 'w').write(
    'unit PlatCore;\ninterface\nuses\n  ' + ', '.join(UNITS) + ';\nimplementation\nend.\n')

DELPHI = [('7', ['dcc32']), ('2009', ['dcc32']), ('10', ['dcc32', 'dcc64']), ('10.1', ['dcc32', 'dcc64']),
          ('10.2', ['dcc32', 'dcc64']), ('10.3', ['dcc32', 'dcc64']), ('10.4', ['dcc32', 'dcc64']),
          ('11.3', ['dcc32', 'dcc64']), ('12.3', ['dcc32', 'dcc64']), ('13.2', ['dcc32', 'dcc64'])]


def run(cmd, timeout=180):
    p = subprocess.Popen(cmd, cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    try:
        out, _ = p.communicate(timeout=timeout)
        return p.returncode, out.decode('latin1', 'replace')
    except subprocess.TimeoutExpired:
        vclatoms.kill(p)
        return -1, 'TIMEOUT'


ERR = re.compile(r'\b(Fehler|Error|Fatal|Schwerwiegend)\b')


def report(tag, rc, out):
    if rc == 0:
        print(f'{tag:14} OK')
        return
    errs = [x.strip() for x in out.splitlines() if ERR.search(x) and 'Warn' not in x]
    errs = [re.sub(r'^.*[\\/]', '', x) for x in errs]
    print(f'{tag:14} ERRORS ({len(errs)})')
    for x in errs[:30]:
        print('    ' + x[:150])


for v, comps in DELPHI:
    root = f'{DELPHI_ROOT}/{v}'
    for dc in comps:
        tag = f'{v}/{dc}'
        if flt and flt not in tag:
            continue
        lib = f'{root}/lib/{"win32" if dc == "dcc32" else "win64"}/release'
        if not os.path.isdir(lib):
            lib = f'{root}/lib'
        o = os.path.join(work, f'o_{v}_{dc}')
        os.makedirs(o, exist_ok=True)
        ns = [] if v == '7' else ['-NSSystem;System.Win;Winapi;Vcl']
        rc, out = run([f'{root}/bin/{dc}.exe', '-B', '-Q', '-U' + lib, '-I' + lib, '-N' + o] + ns + ['PlatCore.pas'])
        report(tag, rc, out)

for name, drv in (('fpc-w32', []), ('fpc-w64', ['-Twin64', '-Px86_64'])):
    if flt and flt not in name:
        continue
    o = os.path.join(work, 'o_' + name)
    os.makedirs(o, exist_ok=True)
    rc, out = run([FPC_BIN, '-Mdelphi', '-FU' + o] + drv + ['PlatCore.pas'])
    report(name, rc, out)
