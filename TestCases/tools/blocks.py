"""Helpers for the merged files written by classify.py.

show:  blocks.py show <merged> [first] [last] [maxchars]  prints conflict blocks with their index
apply: blocks.py apply <merged> <target> <resolutions.py>  installs the file

resolutions.py defines RES = {index: 'o' | 't' | 'ot' | 'to' | '<literal text>'}; any literal must
end in a newline. Missing indexes abort. Line endings of the target are kept: its old majority
ending wins, the merged text itself is always LF.
"""
import re
import runpy
import sys

BLOCK = re.compile(rb'<<<<<<< workdir\n(.*?)\|\|\|\|\|\|\| base\n(.*?)=======\n(.*?)>>>>>>> pr\n', re.S)


def show(path, first=0, last=10**9, maxc=1500):
    b = open(path, 'rb').read()
    for i, m in enumerate(BLOCK.finditer(b)):
        if i < first or i > last:
            continue
        ln = b.count(b'\n', 0, m.start()) + 1
        print(f'===== [{i}] Zeile {ln}')
        before = b[:m.start()].split(b'\n')[-3:-1]
        print('  ctx:', b' | '.join(x.strip() for x in before).decode('latin1')[:150])
        for name, g in (('OURS', 1), ('BASE', 2), ('THEIRS', 3)):
            t = m.group(g).decode('latin1')
            if len(t) > maxc:
                t = t[:maxc] + f'\n... (+{len(t) - maxc} Zeichen)'
            print(f'--{name}:')
            print(t.rstrip('\n'))


def apply(path, target, respath):
    res = runpy.run_path(respath)['RES']
    b = open(path, 'rb').read()
    idx = [0]

    def f(m):
        r = res[idx[0]]
        idx[0] += 1
        o, t = m.group(1), m.group(3)
        if r == 'o':
            return o
        if r == 't':
            return t
        if r == 'ot':
            return o + t
        if r == 'to':
            return t + o
        return r.encode('latin1')

    out = BLOCK.sub(f, b)
    assert idx[0] == len(res), (idx[0], len(res))
    assert b'<<<<<<< workdir' not in out
    install(out, target)
    print('ok', target, 'Bloecke', idx[0])


def install(lf_text, target):
    old = open(target, 'rb').read()
    crlf = old.count(b'\r\n')
    if crlf > old.count(b'\n') / 2:
        lf_text = lf_text.replace(b'\r\n', b'\n').replace(b'\n', b'\r\n')
    open(target, 'wb').write(lf_text)


if __name__ == '__main__':
    if sys.argv[1] == 'show':
        a = sys.argv[2:]
        show(a[0], *(int(x) for x in a[1:]))
    elif sys.argv[1] == 'apply':
        apply(*sys.argv[2:5])
    elif sys.argv[1] == 'install':  # no conflicts left in the merged file
        b = open(sys.argv[2], 'rb').read()
        assert b'<<<<<<< workdir' not in b, sys.argv[2]
        install(b, sys.argv[3])
