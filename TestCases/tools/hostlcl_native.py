"""Which tests of a model's section (sec_hostlcl.inc, the LCL; sec_hostsyn.inc / sec_hostsynl.inc, SynEdit) a compiler
does not compile: builds MegaSuite with it, takes the properties its errors fall in into the section's table of
gen_hostvcl.py (LCL_REFUSED, SYN_REFUSED) with the message, generates again, until it builds. An error outside a
property's test stops it: that is no matter of the model.

usage: python TestCases/tools/hostlcl_native.py [--syn] <space> ...
space: w32, w64, lx64 (Free Pascal), or a Delphi space of Generator/spaces.py (d7-w32, d13.2-w64 ...), SynEdit only.
lx64 builds in WSL from a copy of the tree (rsync to ~/ps_lcl), with the LCL's widgetset of linux_subset.sh (gtk2).
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
MEGA = os.path.join(ROOT, 'TestCases', 'Mega')
GEN = os.path.join(HERE, 'gen_hostvcl.py')
sys.path.insert(0, os.path.join(ROOT, 'Generator'))
import spaces  # noqa: E402

NS = '-NSSystem.Win;Winapi;System;Vcl;Data;Vcl.Imaging;Data.Win'
SRC, UNITS = spaces.src(ROOT), spaces.src_units(ROOT)  # the engine's include folder and unit path


def err_re(inc):
    return re.compile(re.escape(inc) + r'\((\d+)(?:,\d+)?\)\s+(?:Error|Fatal|Fehler)\s*:\s*(.*)')


def build(plat, syn):
    if plat == 'lx64':
        win = ROOT.replace('\\', '/')
        src = '/mnt/' + win[0].lower() + win[2:]
        incs = 'sec_host0.inc ' + ('sec_hostsyn.inc sec_hostsynl.inc' if syn else 'sec_hostlcl.inc')
        cmd = ("rsync -a --delete --exclude .git --exclude .claude --exclude '*.exe' --exclude '*.dcu' --exclude '*.o' "
               f"--exclude '*.ppu' '{src}/' ~/ps_lcl/ && NORUN=1 bash ~/ps_lcl/TestCases/tools/linux_subset.sh ~/ps_lcl ~/out_lcl "
               f"~/fpc/bin/fpc {incs}; cat ~/out_lcl/build.txt")
        r = subprocess.run(['wsl', '-e', 'bash', '-lc', cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        out = r.stdout.decode('latin1')
        return ('Error' not in out and 'Fatal' not in out), out
    d = tempfile.mkdtemp(prefix=f'hostnative_{plat}_')
    if plat in ('w32', 'w64'):
        drv = ['-Twin64', '-Px86_64'] if plat == 'w64' else []
        cmd = [spaces.FPC_BIN, '-Mdelphi', '-Se10000', f'-Fu{UNITS}', f'-Fi{SRC}', f'-FE{d}', f'-FU{d}'] + drv + \
            ['-Fu' + x for x in spaces.lcl_dirs(plat) + spaces.synedit_units(plat)] + \
            ['-dPS_NATIVESTRINGS', '-dMEGA_SYNEDIT', 'MegaSuite.dpr']
        r = subprocess.run(cmd, cwd=MEGA, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        return r.returncode == 0, r.stdout.decode('latin1')
    sp = spaces.BY_NAME[plat]
    syn_dirs = ';'.join(spaces.synedit_dirs(sp))
    if sp.ver in ('7', '2009'):
        # a local copy, as matrix.py builds them (long paths can hang Delphi 7)
        for s in UNITS.split(';') + [MEGA]:
            for f in os.listdir(s):
                if f.endswith(('.pas', '.inc', '.dpr')):
                    shutil.copy(os.path.join(s, f), d)
        lib = f'{spaces.DELPHI}/{sp.ver}/lib;{syn_dirs}'
        cmd = [f'{spaces.DELPHI}/{sp.ver}/bin/dcc32.exe', '-B', '-Q', '-U' + lib, '-I' + lib, '-DMEGA_SYNEDIT'] + \
            (['-DPS_NATIVESTRINGS'] if sp.ver != '7' else []) + ['MegaSuite.dpr']
        cwd = d
    else:
        dc = 'dcc32' if sp.plat == 'w32' else 'dcc64'
        lib = f'{spaces.DELPHI}/{sp.ver}/lib/{"win32" if dc == "dcc32" else "win64"}/release;{syn_dirs}'
        cmd = [f'{spaces.DELPHI}/{sp.ver}/bin/{dc}.exe', '-B', '-Q', NS, f'-I{SRC};{lib}', f'-U{UNITS};{lib}', f'-R{lib}',
               f'-E{d}', f'-N{d}', '-DPS_NATIVESTRINGS', '-DMEGA_SYNEDIT', 'MegaSuite.dpr']
        cwd = MEGA
    r = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    return r.returncode == 0, r.stdout.decode('latin1')


def test_at(lines, n):
    for i in range(n - 1, -1, -1):
        m = re.match(r'\{ T: (.*) \}$', lines[i])
        if m:
            return m.group(1)
    return None


def main():
    syn = '--syn' in sys.argv
    plats = [a for a in sys.argv[1:] if not a.startswith('--')]
    incs = ['sec_hostsyn.inc', 'sec_hostsynl.inc'] if syn else ['sec_hostlcl.inc']
    mark = '# SYNREFUSED\n' if syn else '# LCLREFUSED\n'
    for plat in plats:
        for _ in range(12):
            subprocess.run([sys.executable, GEN], check=True, stdout=subprocess.DEVNULL)
            ok, out = build(plat, syn)
            if ok:
                print(f'{plat}: builds', flush=True)
                break
            found = {}
            for inc in incs:
                lines = open(os.path.join(MEGA, inc), encoding='latin1').read().split('\n')
                for m in err_re(inc).finditer(out):
                    t = test_at(lines, int(m.group(1)))
                    if t is None:
                        sys.exit(f'an error outside a test: {m.group(0)}')
                    found.setdefault(t, m.group(2).strip())
            if not found:
                sys.exit(f'{plat}: it does not build, and not for {", ".join(incs)}:\n' + '\n'.join(
                    x for x in out.splitlines() if 'Error' in x or 'Fatal' in x or 'Fehler' in x)[-2000:])
            text = open(GEN, encoding='utf-8', newline='').read()
            new = [f"    {t!r}: {(plat + ': ' + why)!r}," for t, why in sorted(found.items())]
            text = text.replace(mark, mark + '\n'.join(new) + '\n', 1)
            open(GEN, 'w', encoding='utf-8', newline='').write(text)
            print(f'{plat}: {len(new)} refused', flush=True)
        else:
            sys.exit(f'{plat}: still errors after 12 rounds')


if __name__ == '__main__':
    main()
