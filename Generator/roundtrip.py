"""Every snapshot must read back without an error and render to the same text.

    python roundtrip.py [space ...]
"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pasread  # noqa: E402
import spaces  # noqa: E402


def check(space):
    bad = 0
    for f in sorted(glob.glob(os.path.join(spaces.HERE, 'api', space, '*.api'))):
        t = open(f, encoding='utf-8').read()
        u = pasread.read_text(t, None, f, snapshot=True)
        r = pasread.render_unit(u, t.splitlines()[1][2:-2])
        if u.errors or r != t:
            bad += 1
            msg = u.errors[:2]
            if r != t:
                a, b = t.splitlines(), r.splitlines()
                i = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
                msg = (msg, i + 1, a[i:i + 1], b[i:i + 1])
            print('  %s %s %s' % (space, os.path.basename(f), msg))
    return bad


if __name__ == '__main__':
    n = sum(check(s) for s in (sys.argv[1:] or [x.name for x in spaces.SPACES]))
    print('round trip:', 'clean' if n == 0 else '%d snapshots differ' % n)
    sys.exit(1 if n else 0)
