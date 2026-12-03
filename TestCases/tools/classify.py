"""3-way merges a PR into the workdir and auto-resolves conflicts that are not real.

base = merge-base(PR, upstream/master), ours = workdir, theirs = PR head; all LF. A conflict block is
auto-resolved when, ignoring whitespace and case of the whole block:
  ours==base -> theirs, theirs==base -> ours, ours==theirs -> ours.
Everything else stays a real conflict, written with diff3 markers to <out>/<file>.merged.

usage: classify.py <fork-repo> <workdir> <pr-ref> <out-dir>
"""
import os
import re
import subprocess
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Generator'))
import spaces  # noqa: E402  the engine's folder

fork, wd, ref, out = sys.argv[1:5]
base_ref = subprocess.run(['git', '-C', fork, 'merge-base', ref, 'upstream/master'], capture_output=True).stdout.decode().strip()
print('Basis:', base_ref[:7])
os.makedirs(out, exist_ok=True)


def git(*a):
    return subprocess.run(['git', '-C', fork, *a], capture_output=True).stdout


def norm(b):
    return re.sub(rb'\s+', b'', b).lower()


BLOCK = re.compile(rb'<<<<<<< workdir\n(.*?)\|\|\|\|\|\|\| base\n(.*?)=======\n(.*?)>>>>>>> pr\n', re.S)
tot = {'real': 0, 'ours': 0, 'theirs': 0, 'same': 0}
real_sizes = []
names = git('diff', '--name-only', base_ref, ref).decode().split()
for n in names:
    if not n.startswith('Source/'):
        continue
    rel = n[len('Source/'):]
    ours = os.path.join(spaces.src(wd), rel)
    if not os.path.exists(ours):
        print(f'{rel:30} new, only in the PR')
        continue
    d = os.path.join(out, '_x')
    os.makedirs(d, exist_ok=True)
    fo, fb, ft = [os.path.join(d, x) for x in ('o', 'b', 't')]
    open(fo, 'wb').write(open(ours, 'rb').read().replace(b'\r\n', b'\n'))
    open(fb, 'wb').write(git('show', f'{base_ref}:{n}').replace(b'\r\n', b'\n'))
    open(ft, 'wb').write(git('show', f'{ref}:{n}').replace(b'\r\n', b'\n'))
    r = subprocess.run(['git', 'merge-file', '-p', '--diff3', '-L', 'workdir', '-L', 'base', '-L', 'pr', fo, fb, ft],
                       capture_output=True)
    stats = {'real': 0, 'ours': 0, 'theirs': 0, 'same': 0}

    def res(m):
        o, b, t = m.group(1), m.group(2), m.group(3)
        no, nb, nt = norm(o), norm(b), norm(t)
        if no == nt:
            stats['same'] += 1
            return o
        if no == nb:
            stats['theirs'] += 1
            return t
        if nt == nb:
            stats['ours'] += 1
            return o
        stats['real'] += 1
        real_sizes.append((rel, o.count(b'\n'), b.count(b'\n'), t.count(b'\n')))
        return m.group(0)

    merged = BLOCK.sub(res, r.stdout)
    open(os.path.join(out, rel + '.merged'), 'wb').write(merged)
    for k in tot:
        tot[k] += stats[k]
    if sum(stats.values()):
        print(f"{rel:24} echt={stats['real']:3} nimm-PR={stats['theirs']:3} nimm-unser={stats['ours']:3} gleich={stats['same']:3}")
print('GESAMT', tot)
big = sorted(real_sizes, key=lambda x: -(x[1] + x[3]))[:12]
print('largest real blocks (file, ours, base, theirs):', big)
small = sum(1 for x in real_sizes if x[1] + x[3] <= 12)
print('real blocks of <=12 lines ours+theirs:', small, 'of', len(real_sizes))
