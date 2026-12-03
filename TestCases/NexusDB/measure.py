"""Builds NexusChecks against four trees, Win32 and Win64, default and classic invoke, and tabulates.

usage: measure.py <fork-repo> <work-dir> [<merged-ref>]

Extracts upstream/master and refs/pr/333 from <fork-repo> and <merged-ref> (the absorbed series,
default the commit that added ProbeNexusNonCore) from this repo with git archive into <work-dir>, builds
(-B, D12.3) with DCUs and exes under <work-dir>, runs NexusChecks -strict and writes
<work-dir>/<tree>-<platform>-<config>.txt and <work-dir>/matrix.md.  Prints the area table.
"""
import os
import re
import subprocess
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Generator'))
from spaces import DELPHI  # noqa: E402  where the compilers are (PS_DELPHI, PS_FPC)

sys.stdout.reconfigure(errors='replace')
fork, work = sys.argv[1:3]
here = os.path.dirname(os.path.abspath(__file__))
workdir_tree = os.path.dirname(os.path.dirname(here))
# the combined tree: found by its commit's subject, so that it holds in any copy of the history
MERGED = sys.argv[3] if len(sys.argv) > 3 else subprocess.run(
    ['git', '-C', workdir_tree, 'log', '-1', '--format=%H', '--fixed-strings',
     '--grep=TestCases/Probe: ProbeNexusNonCore for the rest of the series'],
    capture_output=True, text=True, check=True).stdout.strip()
NS = '-NSSystem.Win;Winapi;System;Vcl;Data'
TREES = [('upstream', fork, 'upstream/master', 'Source', []),
         ('pr333', fork, 'refs/pr/333', 'Source', []),
         ('workdir', None, None, 'Source', ['-DPS_NATIVESTRINGS']),
         ('merged', workdir_tree, MERGED, 'Source', ['-DPS_NATIVESTRINGS'])]
PLATS = [('32', DELPHI + '/12.3/bin/dcc32.exe'), ('64', DELPHI + '/12.3/bin/dcc64.exe')]
CONFIGS = [('default', []), ('classic', ['-DPS_USECLASSICINVOKE', '-DPS_USESSUPPORT'])]
AREAS = [('C', 'Compiler'), ('U', 'uPSUtils'), ('R', 'Runtime'), ('K', 'Call layer'), ('D', 'Debugger'),
         ('L', 'DLL'), ('B', 'DB'), ('P', 'Preprocessor'), ('H', 'Classes/DateUtils'), ('V', 'VCL'),
         ('M', 'Components')]
LINE = re.compile(r'^(PASS|FAIL|SKIP): (\w+) (\w+) \| (.*?)(?: \[(.*)\])?$')


def tree_dir(name, repo, ref, sub):
    if ref is None:
        return os.path.join(workdir_tree, sub)
    d = os.path.join(work, 'tree-' + name)
    if not os.path.isdir(d):
        os.makedirs(d)
        tar = subprocess.run(['git', '-C', repo, 'archive', ref], capture_output=True, check=True).stdout
        subprocess.run(['tar', '-x', '-C', d], input=tar, check=True)
    return os.path.join(d, sub)


results = {}
titles = {}
for name, repo, ref, sub, defs in TREES:
    src = tree_dir(name, repo, ref, sub)
    for plat, dcc in PLATS:
        for cfg, cdefs in CONFIGS:
            tag = '%s-%s-%s' % (name, plat, cfg)
            out = os.path.join(work, tag)
            os.makedirs(out, exist_ok=True)
            cmd = [dcc, '-B', '-Q', NS, '-I' + src, '-U' + src, '-E' + out, '-N' + out] + defs + cdefs + ['NexusChecks.dpr']
            b = subprocess.run(cmd, cwd=here, capture_output=True, stdin=subprocess.DEVNULL)
            exe = os.path.join(out, 'NexusChecks.exe')
            if b.returncode != 0 or not os.path.exists(exe):
                print(tag, 'BUILD FAILED')
                print(b.stdout.decode('latin-1')[-1500:])
                results[tag] = None
                continue
            r = subprocess.run([exe, '-strict'], cwd=out, capture_output=True, stdin=subprocess.DEVNULL)
            txt = r.stdout.decode('latin-1').replace('\r\n', '\n')
            open(os.path.join(work, tag + '.txt'), 'w', encoding='latin-1', newline='\n').write(txt)
            res = {}
            for line in txt.split('\n'):
                m = LINE.match(line)
                if m:
                    res[m.group(2)] = (m.group(1), m.group(5) or '')
                    titles[m.group(2)] = (m.group(3), m.group(4))
            results[tag] = res
            print(tag, 'exit', r.returncode, txt.strip().split('\n')[-1])

tags = [t for t in results if results[t] is not None]
with open(os.path.join(work, 'matrix.md'), 'w', encoding='utf-8', newline='\n') as f:
    f.write('## Per area (PASS/FAIL/SKIP)\n\n| Area | Checks | ' + ' | '.join(tags) + ' |\n|---|---|' + '---|' * len(tags) + '\n')
    for letter, label in AREAS:
        ids = [i for i in titles if i[0] == letter]
        row = []
        for t in tags:
            c = {'PASS': 0, 'FAIL': 0, 'SKIP': 0}
            for i in ids:
                c[results[t].get(i, ('SKIP', ''))[0]] += 1
            row.append('%d/%d/%d' % (c['PASS'], c['FAIL'], c['SKIP']))
        f.write('| %s | %d | %s |\n' % (label, len(ids), ' | '.join(row)))
    f.write('\n## Per check\n\n| Id | Hash | Title | ' + ' | '.join(tags) + ' |\n|---|---|---|' + '---|' * len(tags) + '\n')
    for i in sorted(titles, key=lambda x: ([a for a, _ in AREAS].index(x[0]), int(x[1:]))):
        f.write('| %s | %s | %s | %s |\n' % (i, titles[i][0], titles[i][1].replace('|', '/'),
                                            ' | '.join(results[t].get(i, ('?', ''))[0] for t in tags)))
    f.write('\n## Observations\n')
    for t in tags:
        if not (t.startswith(('pr333', 'merged')) or t.endswith('32-default')):
            continue
        f.write('\n### %s\n\n' % t)
        for i in sorted(results[t], key=lambda x: ([a for a, _ in AREAS].index(x[0]), int(x[1:]))):
            if results[t][i][0] != 'PASS':
                obs = re.sub(r"Access violation at address \w+( in module '\S+' \(offset \w+\))?\.?", 'AV', results[t][i][1])
                f.write('- %s %s: %s\n' % (i, results[t][i][0], obs.replace('|', '/')))
print('matrix:', os.path.join(work, 'matrix.md'))
