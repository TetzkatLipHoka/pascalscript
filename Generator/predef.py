"""Measure the predefined conditional symbols of every space: ask its compiler.

Every name a source tests with {$IFDEF}, {$IFNDEF} or defined() is put into a program that prints the ones its
compiler defines, together with the state of each {$IFOPT} switch. FPC's mode symbols (FPC_DELPHI ...) are left
out: a unit's {$mode} sets them, the reader does that.

    python predef.py [space ...]        # all spaces when none named; writes predef/<space>.txt
"""
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spaces  # noqa: E402

NAME_RE = re.compile(r'\{\$IFN?DEF\s+([A-Za-z_]\w*)|\bdefined\s*\(\s*([A-Za-z_]\w*)\s*\)', re.I)
DIR_RE = re.compile(r'\{\$(?:IF|ELSEIF)\b([^}]*)\}', re.I)
DECL_RE = re.compile(r'\bdeclared\s*\(\s*([A-Za-z_][\w.]*)\s*\)', re.I)
SIZE_RE = re.compile(r'\bsizeof\s*\(\s*([A-Za-z_][\w.]*)\s*\)', re.I)
MODES = {'FPC_FPC', 'FPC_DELPHI', 'FPC_OBJFPC', 'FPC_TP', 'FPC_GPC', 'FPC_MACPAS', 'FPC_ISO', 'FPC_EXTENDEDPASCAL',
         'FPC_DELPHIUNICODE'}
NS = '-NSSystem.Win;Winapi;System;Vcl;Data;Vcl.Imaging;Data.Win'


def candidates(sp):
    """the names tested with IFDEF/defined(), those tested with Declared() and those measured with SizeOf()"""
    names, decl, size = set(), set(), set()
    for d in sp.roots():
        if not os.path.isdir(d):
            continue
        for f in os.listdir(d):
            if os.path.splitext(f)[1].lower() not in ('.pas', '.pp', '.inc'):
                continue
            t = open(os.path.join(d, f), 'rb').read().decode('latin-1')
            for m in NAME_RE.finditer(t):
                names.add((m.group(1) or m.group(2)).upper())
            for m in DIR_RE.finditer(t):
                decl.update(x.upper() for x in DECL_RE.findall(m.group(1)))
                size.update(x.upper() for x in SIZE_RE.findall(m.group(1)))
    return sorted(names), sorted(decl), sorted(size)


def program(names, decl, size):
    """prints each defined name, 'declared X' for what System declares, 'size T n', 'opt X+' or 'opt X-'"""
    lines = ['program pd;', '{$APPTYPE CONSOLE}', 'begin']
    for n in names:
        lines.append("{$IFDEF %s} WriteLn('%s'); {$ENDIF}" % (n, n))
    for n in decl:
        lines.append("{$IF Declared(%s)} WriteLn('declared %s'); {$IFEND}" % (n, n))
    for n in size:
        lines.append("{$IF Declared(%s)} WriteLn('size %s ', SizeOf(%s)); {$IFEND}" % (n, n, n))
    for c in 'ABCDEGHIJLMOPQRTUVWXYZ':
        lines.append("{$IFOPT %s+} WriteLn('opt %s+'); {$ELSE} WriteLn('opt %s-'); {$ENDIF}" % (c, c, c))
    lines.append('end.')
    return '\n'.join(lines) + '\n'


def run(cmd, cwd, timeout=300):
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr).decode('latin-1')


def measure(sp):
    names, decl, size = candidates(sp)
    d = tempfile.mkdtemp(prefix='predef_' + sp.name.replace('.', '_') + '_')
    open(os.path.join(d, 'pd.dpr'), 'w').write(program(names, decl, size))
    if sp.family == 'delphi':
        dc = 'dcc32' if sp.plat == 'w32' else 'dcc64'
        if sp.ver == '7' or sp.ver == '2009':
            lib = '%s/%s/lib' % (spaces.DELPHI, sp.ver)
            cmd = ['%s/%s/bin/dcc32.exe' % (spaces.DELPHI, sp.ver), '-Q', '-U' + lib, '-I' + lib, 'pd.dpr']
        else:
            lib = '%s/%s/lib/%s/release' % (spaces.DELPHI, sp.ver, 'win32' if dc == 'dcc32' else 'win64')
            cmd = ['%s/%s/bin/%s.exe' % (spaces.DELPHI, sp.ver, dc), '-Q', NS, '-U' + lib, '-I' + lib, '-R' + lib,
                   'pd.dpr']
        rc, t = run(cmd, d)
        exe = os.path.join(d, 'pd.exe')
        if rc or not os.path.isfile(exe):
            raise SystemExit('%s: build failed\n%s' % (sp, t[-2000:]))
        rc, out = run([exe], d)
    elif sp.plat == 'lx64':
        wd = '/mnt/' + d[0].lower() + d[2:].replace('\\', '/')
        rc, t = run(['wsl', '-e', 'bash', '-lc', "cd '%s' && ~/fpc/bin/fpc -n -Fu\"$HOME/fpc/lib/fpc/3.2.2/units/"
                     "x86_64-linux/*\" pd.dpr >build.txt 2>&1; ./pd" % wd], d)
        out = t
    else:
        extra = ['-Twin64', '-Px86_64'] if sp.plat == 'w64' else []
        rc, t = run([spaces.FPC_BIN] + extra + ['pd.dpr'], d)
        exe = os.path.join(d, 'pd.exe')
        if not os.path.isfile(exe):
            raise SystemExit('%s: build failed\n%s' % (sp, t[-2000:]))
        rc, out = run([exe], d)
    got = [x.strip() for x in out.splitlines() if x.strip()]
    defs = sorted(x for x in got if ' ' not in x and x not in MODES)
    defs += sorted(x for x in got if x.startswith(('declared ', 'size ')))
    opts = [x for x in got if x.startswith('opt ')]
    if len(opts) != 22:
        raise SystemExit('%s: no output\n%s' % (sp, out[-2000:]))
    os.makedirs(os.path.dirname(sp.predef_path()), exist_ok=True)
    with open(sp.predef_path(), 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(defs + opts) + '\n')
    print('%-12s %4d candidates, %3d defined' % (sp, len(names), len(defs)), flush=True)


if __name__ == '__main__':
    for s in (sys.argv[1:] or [x.name for x in spaces.SPACES]):
        measure(spaces.BY_NAME[s])
