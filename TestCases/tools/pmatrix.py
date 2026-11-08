"""matrix.py over every configuration at once, one process per compiler; or the quick set, for a step between two full
runs: Delphi 7 (ANSI, classic calls), 13.2 for Win32 and Win64 (Rtti calls), FPC for Win32; no rounds on a dirty heap.

usage: python TestCases/tools/pmatrix.py <workdir> <out> [program] [--quick] [--break] [--jobs N]
--break: each suite stops at its first failure, a known test that passes or a leak, so that one fault is looked at once
instead of in the faults it brings after it.
The log of each configuration is <out>/log_<filter>.txt; each run's whole output lies beside its program
(<program>.out.txt), every test that fails, passes against its known mark or leaks is named in the log.
"""
import concurrent.futures
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FULL = ['D7', 'D2009', '10/', '10.1/', '10.2/', '10.3/', '10.4/', '11.3/', '12.3/dcc32', '12.3/dcc64', '13.2/', 'fpc-w32', 'fpc-w64']
QUICK = ['D7', '13.2/dcc32', '13.2/dcc64', 'fpc-w32']

args = [a for a in sys.argv[1:] if not a.startswith('--')]
quick = '--quick' in sys.argv
jobs = int(sys.argv[sys.argv.index('--jobs') + 1]) if '--jobs' in sys.argv else 8
if '--jobs' in sys.argv:
    args.remove(str(jobs))
wd, out = args[0], args[1]
prog = args[2] if len(args) > 2 else ''
os.makedirs(out, exist_ok=True)
env = dict(os.environ)
if quick:
    env['MATRIX_QUICK'] = '1'
if '--break' in sys.argv:
    env['MATRIX_BREAK'] = '1'


def one(f):
    p = subprocess.run([sys.executable, os.path.join(HERE, 'matrix.py'), wd, out, f, prog], env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    t = p.stdout.decode('latin1', 'replace')
    with open(os.path.join(out, 'log_' + f.replace('/', '_') + '.txt'), 'w', encoding='latin1', errors='replace') as h:
        h.write(t)
    return t


bad = 0
with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
    for f, t in zip(QUICK if quick else FULL, pool.map(one, QUICK if quick else FULL)):
        lines = [x for x in t.splitlines() if not x.startswith('Auffaellig')]
        bad += sum(1 for x in lines if x.endswith('<--') or 'KEIN BUILD' in x)
        print('\n'.join(lines), flush=True)
print('Auffaellig:', bad, flush=True)
