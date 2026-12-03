"""Measures the call matrix again on every configuration, in parallel, as gen_mega_calls.py asks in its head.

usage: python TestCases/tools/remeasure_calls.py <workdir> <out> [jobs]
Generates with --bare, builds and runs section calls everywhere, twice, then generates marked, runs the -dirty -leaks
round, and writes gen_mega_calls_known.txt with --collect. Only its own process trees are killed.
lx64 is Free Pascal on Linux x86_64, in WSL: a copy of the tree in ~/rc_<round>, built by linux_subset.sh from the
sections of the matrix alone, with ~/fpc/bin/fpc.
"""
import concurrent.futures
import os
import shutil
import subprocess
import vclatoms
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Generator'))
from spaces import DELPHI, FPC_BIN  # noqa: E402  where the compilers are (PS_DELPHI, PS_FPC)
import spaces  # noqa: E402  the engine's folder

wd = os.path.abspath(sys.argv[1])
out = os.path.abspath(sys.argv[2])
jobs = int(sys.argv[3]) if len(sys.argv) > 3 else 8
TOOLS = os.path.join(wd, 'TestCases', 'tools')
MEGA = os.path.join(wd, 'TestCases', 'Mega')
SRC, UNITS = spaces.src(wd), spaces.src_units(wd)  # the engine's include folder and unit path
NS = '-NSSystem.Win;Winapi;System;Vcl;Data;Vcl.Imaging;Data.Win'
TAGS = ['D7', 'D2009'] + [f'{v}-{b}' for v in ('10', '10.1', '10.2', '10.3', '10.4', '11.3', '12.3', '13.2') for b in ('32', '64')] + ['12.3c-32', '12.3c-64', 'fpc32', 'fpc64', 'lx64']
WSL_WD = '/mnt/' + wd[0].lower() + wd[2:].replace(os.sep, '/')
CALL_INCS = ['sec_calls.inc', 'sec_calls_gen.inc', 'sec_calls_gen2.inc', 'sec_calls_gen3.inc', 'sec_calls_gen4.inc']


def run(cmd, cwd=None, timeout=3600):
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    try:
        o, _ = p.communicate(timeout=timeout)
        return p.returncode, o.decode('latin1', 'replace')
    except subprocess.TimeoutExpired:
        vclatoms.kill(p)
        return -1, 'TIMEOUT'


def wsl(cmd):
    return run(['wsl', '-e', 'bash', '-lc', cmd], timeout=7200)


def build_lx64(round_):
    """Returns the program's path in WSL, or None with the log written."""
    tree, o = f'~/rc_{round_}', f'~/rc_{round_}_out'
    rc, t = wsl(f'rsync -a --delete --exclude .git --exclude .claude --exclude "*.exe" --exclude "*.dcu" --exclude "*.o" --exclude "*.ppu" '
                f'"{WSL_WD}/" {tree}/ && rm -rf {o} && NORUN=1 bash {tree}/TestCases/tools/linux_subset.sh {tree} {o} ~/fpc/bin/fpc '
                + ' '.join(CALL_INCS))
    if rc:
        open(os.path.join(out, 'lx64', f'build{round_}.log'), 'w', encoding='latin1', errors='replace').write(t)
        print('lx64 KEIN BUILD', round_, flush=True)
        return None
    return o + '/MegaSuite'


def build(tag, round_):
    """Returns the executable, or None with the log written."""
    if tag == 'lx64':
        return build_lx64(round_)
    o = os.path.join(out, tag, 'b' + round_)
    shutil.rmtree(o, ignore_errors=True)
    os.makedirs(o)
    if tag in ('D7', 'D2009'):
        ver = tag[1:]
        for src in UNITS.split(';') + [MEGA]:
            for f in os.listdir(src):
                if f.endswith(('.pas', '.inc')):
                    shutil.copy(os.path.join(src, f), o)
        shutil.copy(os.path.join(MEGA, 'MegaSuite.dpr'), o)
        lib = f'{DELPHI}/{ver}/lib'
        extra = ['-DPS_NATIVESTRINGS'] if ver != '7' else []
        rc, t = run([f'{DELPHI}/{ver}/bin/dcc32.exe', '-B', '-U' + lib, '-I' + lib] + extra + ['MegaSuite.dpr'], o)
    elif tag.startswith('fpc'):
        drv = ['-Twin64', '-Px86_64'] if tag == 'fpc64' else []
        rc, t = run([FPC_BIN, '-Mdelphi', f'-Fu{UNITS}', f'-Fi{SRC}', f'-FE{o}', f'-FU{o}'] + drv +
                    ['-dPS_NATIVESTRINGS', 'MegaSuite.dpr'], MEGA)
    else:
        ver, bits = tag.split('-')
        defs = []
        if ver.endswith('c'):
            ver = ver[:-1]
            defs = ['-DPS_USECLASSICINVOKE']
        lib = f'{DELPHI}/{ver}/lib/win{bits}/release'
        rc, t = run([f'{DELPHI}/{ver}/bin/dcc{bits}.exe', '-B', '-Q', NS, f'-I{SRC};{lib}', f'-U{UNITS};{lib}', f'-R{lib}', f'-E{o}', f'-N{o}',
                     '-DPS_NATIVESTRINGS'] + defs + ['MegaSuite.dpr'], MEGA)
    exe = os.path.join(o, 'MegaSuite.exe')
    if rc or not os.path.exists(exe):
        open(os.path.join(out, tag, f'build{round_}.log'), 'w', encoding='latin1', errors='replace').write(t)
        print(tag, 'KEIN BUILD', round_, flush=True)
        return None
    return exe


def supervised(exe, args, dest):
    if exe.startswith('~/'):
        d = exe.rsplit('/', 1)[0]
        tree = d[:-len('_out')]
        rc, t = wsl(f'cd {d} && python3 {tree}/TestCases/tools/megarun.py ./MegaSuite -only calls. ' + ' '.join(args))
    else:
        rc, t = run([sys.executable, os.path.join(TOOLS, 'megarun.py'), exe, '-only', 'calls.'] + args, os.path.dirname(exe))
    open(dest, 'w', encoding='latin1', errors='replace').write(t)
    last = [x for x in t.splitlines() if 'Total' in x]
    return last[-1] if last else t[-80:]


def bare_round(tag):
    os.makedirs(os.path.join(out, tag), exist_ok=True)
    exe = build(tag, 'bare')
    if exe is None:
        return
    a = supervised(exe, [], os.path.join(out, tag, 'out.txt'))
    b = supervised(exe, [], os.path.join(out, tag, 'out2.txt'))
    print(tag, 'bare', a, '|', b, flush=True)


def dirty_round(tag):
    exe = build(tag, 'marked')
    if exe is None:
        return
    a = supervised(exe, ['-dirty', '-leaks'], os.path.join(out, tag, 'dirty.txt'))
    print(tag, 'dirty', a, flush=True)


def generate(*args):
    rc, t = run([sys.executable, os.path.join(TOOLS, 'gen_mega_calls.py')] + list(args))
    print(t[-400:], flush=True)
    assert rc == 0


os.makedirs(out, exist_ok=True)
generate('--bare')
with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
    list(pool.map(bare_round, TAGS))
generate('--collect', out)
with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
    list(pool.map(dirty_round, TAGS))
generate('--collect', out)
print('done', flush=True)
