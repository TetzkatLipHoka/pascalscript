"""Compiles each library unit with FPC on its own and lists all errors.
usage: fpcunits.py <source tree> <work dir> [win64] [-d<define> ...], e.g. -dFPC_UNICODE -dPS_NATIVESTRINGS"""
import os
import re
import shutil
import subprocess
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Generator'))
from spaces import FPC_BIN  # noqa: E402  where the compilers are (PS_DELPHI, PS_FPC)
import spaces  # noqa: E402  the engine's folder

src, work = sys.argv[1:3]
src = spaces.src(src)  # the tree's engine units
extra = ['-Twin64', '-Px86_64'] if 'win64' in sys.argv[3:] else []
defs = [a for a in sys.argv[3:] if a.startswith('-d')]
os.makedirs(work, exist_ok=True)
for f in os.listdir(src):
    if f.endswith(('.pas', '.inc')):
        shutil.copy(os.path.join(src, f), work)
o = os.path.join(work, 'o_units' + ('64' if extra else '32'))
os.makedirs(o, exist_ok=True)
UNITS = ['uPSUtils', 'uPSCompiler', 'uPSRuntime', 'uPSPreProcessor', 'uPSDebugger', 'uPSDisassembly',
         'uPSC_std', 'uPSR_std', 'uPSC_classes', 'uPSR_classes', 'uPSC_SysUtils', 'uPSR_SysUtils',
         'uPSC_Math', 'uPSR_Math', 'uPSC_StrUtils', 'uPSR_StrUtils', 'uPSC_dateutils', 'uPSR_dateutils',
         'uPSC_dll', 'uPSR_dll', 'uPSStdLib']
total = 0
for u in UNITS:
    r = subprocess.run([FPC_BIN, '-Mdelphi', '-Se50', '-FU' + o] + extra + defs + [u + '.pas'],
                       cwd=work, capture_output=True, stdin=subprocess.DEVNULL, timeout=200)
    lines = r.stdout.decode('latin1', 'replace').splitlines()
    errs = [re.sub(r'^.*[\\/]', '', x) for x in lines if re.search(r'Error:|Fatal:', x)
            and not re.search(r'returned an error|Compilation aborted|There were \d+ errors', x)]
    print(f'{u:18} {"OK" if r.returncode == 0 else f"FEHLER ({len(errs)})"}')
    for x in errs[:40]:
        print('    ' + x[:140])
    total += len(errs)
print('errors in all:', total)
