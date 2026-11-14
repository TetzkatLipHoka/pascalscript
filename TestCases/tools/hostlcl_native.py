"""Which tests of sec_hostlcl.inc Free Pascal does not compile: builds MegaSuite with its LCL on a platform, takes the
properties its errors fall in into LCL_REFUSED of gen_hostvcl.py (with the message), generates again, until it builds.
An error outside a property's test stops it: that is no matter of the model.

usage: python TestCases/tools/hostlcl_native.py w32|w64|lx64
lx64 builds in WSL from a copy of the tree (rsync to ~/ps_lcl), with the LCL's widgetset of linux_subset.sh (gtk2).
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
MEGA = os.path.join(ROOT, 'TestCases', 'Mega')
GEN = os.path.join(HERE, 'gen_hostvcl.py')
sys.path.insert(0, os.path.join(ROOT, 'Generator'))
import spaces  # noqa: E402

ERR = re.compile(r'sec_hostlcl\.inc\((\d+),\d+\)\s+(?:Error|Fatal):\s*(.*)')


def build(plat):
    if plat == 'lx64':
        win = ROOT.replace('\\', '/')
        src = '/mnt/' + win[0].lower() + win[2:]
        cmd = ("rsync -a --delete --exclude .git --exclude .claude --exclude '*.exe' --exclude '*.dcu' --exclude '*.o' "
               f"--exclude '*.ppu' '{src}/' ~/ps_lcl/ && NORUN=1 bash ~/ps_lcl/TestCases/tools/linux_subset.sh ~/ps_lcl ~/out_lcl "
               "~/fpc/bin/fpc sec_host0.inc sec_hostlcl.inc; cat ~/out_lcl/build.txt")
        r = subprocess.run(['wsl', '-e', 'bash', '-lc', cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        out = r.stdout.decode('latin1')
        return ('Error' not in out and 'Fatal' not in out), out
    d = tempfile.mkdtemp(prefix=f'hostlcl_{plat}_')
    drv = ['-Twin64', '-Px86_64'] if plat == 'w64' else []
    cmd = [spaces.FPC_BIN, '-Mdelphi', '-Se10000', f'-Fu{ROOT}', f'-Fi{ROOT}', f'-FE{d}', f'-FU{d}'] + drv + \
        ['-Fu' + x for x in spaces.lcl_dirs(plat)] + ['-dPS_NATIVESTRINGS', 'MegaSuite.dpr']
    r = subprocess.run(cmd, cwd=MEGA, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    return r.returncode == 0, r.stdout.decode('latin1')


def test_at(lines, n):
    for i in range(n - 1, -1, -1):
        m = re.match(r'\{ T: (.*) \}$', lines[i])
        if m:
            return m.group(1)
    return None


def main():
    plat = sys.argv[1]
    for _ in range(12):
        subprocess.run([sys.executable, GEN], check=True, stdout=subprocess.DEVNULL)
        ok, out = build(plat)
        if ok:
            print(f'{plat}: builds')
            return
        lines = open(os.path.join(MEGA, 'sec_hostlcl.inc'), encoding='latin1').read().split('\n')
        found = {}
        for m in ERR.finditer(out):
            t = test_at(lines, int(m.group(1)))
            if t is None:
                sys.exit(f'an error outside a test: {m.group(0)}')
            found.setdefault(t, m.group(2).strip())
        if not found:
            sys.exit('it does not build, and not for sec_hostlcl.inc:\n' + '\n'.join(
                x for x in out.splitlines() if 'Error' in x or 'Fatal' in x)[-2000:])
        text = open(GEN, encoding='utf-8', newline='').read()
        new = [f"    {t!r}: {(plat + ': ' + why)!r}," for t, why in sorted(found.items())]
        text = text.replace('# LCLREFUSED\n', '# LCLREFUSED\n' + '\n'.join(new) + '\n', 1)
        open(GEN, 'w', encoding='utf-8', newline='').write(text)
        print(f'{plat}: {len(new)} refused', flush=True)
    sys.exit('still errors after 12 rounds')


if __name__ == '__main__':
    main()
