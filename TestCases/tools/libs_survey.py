"""What the tables libs_*.py cannot know beforehand: on which compiler which test of the import libraries fails, and why.

The tests hold Delphi 13.2's values. A routine can be missing elsewhere, the RTL can answer differently, and about 40 %
of the entries of the runtime libraries take the first overload of an overloaded routine (Docs/ImportAnalyse.md 3.4a,
put off on purpose), so that a test fails on the compilers where that overload is the wrong one and passes on the others.
This tool measures that per test and writes it down, so that the suite stays quiet and -strict still notices a change:

  python TestCases/tools/matrix.py <worktree> <out> '' MegaSuite     builds and runs every configuration
  python TestCases/tools/libs_survey.py <out> [filter]               runs what that built, updates the files below

libs_known.py    per test the configurations where it fails, the reason, and where it must not run at all
libs_groups.inc  a define per set of configurations, for guards and known marks: TestCases/Mega/libs_groups.inc
A failure this tool has no reason for is printed and stands as UNCLASSIFIED: look at it, and add a rule to REASONS.
Run gen_mega.py on the libs_ tables afterwards. The classification of the overloads reads the
RTL sources of C:/Delphi/<version>/source; FPC has none here, so there a rule goes by what Delphi overloads.
"""
import glob
import hashlib
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)

# configuration -> (folder of matrix.py below <out>, condition in Pascal)
CONFIGS = {'D7': ('local_7', 'defined(VER150)'), 'D2009': ('local_2009', 'defined(VER200)')}
for v, d in [('10', 'VER300'), ('10.1', 'VER310'), ('10.2', 'VER320'), ('10.3', 'VER330'), ('10.4', 'VER340'), ('11.3', 'VER350'), ('12.3', 'VER360'), ('13.2', 'VER370')]:
    classic = ' and not defined(PS_USECLASSICINVOKE)' if v == '12.3' else ''
    CONFIGS[f'{v}/dcc32'] = (f'{v}_dcc32_r_MegaSuite', f'defined({d}) and not defined(CPUX64)' + classic)
    CONFIGS[f'{v}/dcc64'] = (f'{v}_dcc64_r_MegaSuite', f'defined({d}) and defined(CPUX64)' + classic)
CONFIGS['12.3/dcc32/classic'] = ('12.3_dcc32_c_MegaSuite', 'defined(VER360) and not defined(CPUX64) and defined(PS_USECLASSICINVOKE)')
CONFIGS['12.3/dcc64/classic'] = ('12.3_dcc64_c_MegaSuite', 'defined(VER360) and defined(CPUX64) and defined(PS_USECLASSICINVOKE)')
CONFIGS['fpc-w32'] = ('fpc-w32_MegaSuite', 'defined(FPC) and not defined(CPUX86_64)')
CONFIGS['fpc-w64'] = ('fpc-w64_MegaSuite', 'defined(FPC) and defined(CPUX86_64)')
DIRTY = {'13.2/dcc32', '13.2/dcc64', 'D2009', 'fpc-w32'}
RTLS = ['7', '2009', '10', '10.1', '10.2', '10.3', '10.4', '11.3', '12.3', '13.2']

# test id (regex) -> why it fails, when the cause is not the overload rule below
REASONS = [
    (r'f\.Sleep$', 'BUG: uPSR_SysUtils registers Sleep as cdRegister, on Win32 it is stdcall: the call does not return where it should'),
    (r'\.TObject\.(Destroy|ClassName)$', 'BUG: uPSC_std declares TObject.ClassName and Destroy, uPSR_std registers only Create and Free: a script that names them does not load'),
    (r'\.TCollection\.ItemClass$', 'BUG: uPSC_classes registers ItemClass with type TCollectionItemClass, which nothing declares: RegisterProperty drops it without a word'),
    (r'libs_stdlib\.uses Classes', 'BUG: StdLibRegisterUses does not call SIRegister_Std, so TObject and TPersistent are unknown to SIRegister_Classes'),
    (r'(IfThen|RandomFrom) of Math beside', 'BUG: uPSC_Math and uPSC_StrUtils both register this name, the compiler finds only the later one: Math\'s cannot be called beside StrUtils'),
    (r'f\.File(Read|Write)$', 'BUG: uPSC_SysUtils declares FileRead and FileWrite, uPSR_SysUtils registers them as FileReadB and FileWriteB: the script does not load'),
    (r'f\.FileCreate$', 'BUG: uPSC_SysUtils declares FileCreate twice, the later form with three parameters hides this one'),
    (r'f\.(DateTimeToTimeStamp|MSecsToTimeStamp)$', 'BUG: a record result on the Rtti.Invoke path needs a type found by name in the RTTI (InvokeCall.inc, btRecord), TTimeStamp has none: erCouldNotCallProc; the classic path works'),
    (r'f\.TimeStampToMSecs$', 'BUG: uPSC_dateutils registers Comp as an Int64, Win32 returns a Comp on the FPU stack: the value is garbage and the stack grows'),
    (r'f\.GetLocaleFormatSettings$', 'two TFormatSettings: uPSC_dateutils and uPSC_SysUtils each add their own type, a variable gets the first, this declaration takes the second'),
    (r'f\.(StrAlloc|StrDispose|StrNew|StrBufSize)$', 'overload: @StrBufSize and @StrDispose are the first overloads, for PAnsiChar'),
    (r'lit\.PChar compared with nil', 'BUG: the compiler refuses to compare a PChar with nil'),
]


def group_name(configs):
    return 'LIBG_' + hashlib.md5(','.join(sorted(configs)).encode()).hexdigest()[:8]


def overloaded():
    res = set()
    pats = ['System.SysUtils.pas', 'System.Math.pas', 'System.StrUtils.pas', 'System.DateUtils.pas', 'SysUtils.pas', 'Math.pas', 'StrUtils.pas', 'DateUtils.pas']
    for ver in RTLS:
        for pat in pats:
            for f in glob.glob(f'C:/Delphi/{ver}/source/**/{pat}', recursive=True):
                t = open(f, 'rb').read().decode('latin1')
                i = re.search(r'(?im)^implementation\b', t)
                t = t[:i.start()] if i else t
                for m in re.finditer(r'(?im)^\s*(?:function|procedure)\s+(\w+)\b[^;]*(?:\([^)]*\))?[^;]*;[^\n]*\boverload\b', t):
                    res.add(m.group(1).upper())
    return res


def targets():
    res = {}
    for u in ['uPSR_SysUtils', 'uPSR_Math', 'uPSR_StrUtils', 'uPSR_dateutils']:
        text = open(os.path.join(ROOT, u + '.pas'), 'rb').read().decode('latin1')
        for m in re.finditer(r"(?m)^\s*\w+\.RegisterDelphiFunction\(\s*@(\w+)\s*,\s*'(\w+)'", text):
            res.setdefault(m.group(2).upper(), m.group(1))
    return res


OV = None
TG = None


def reason_for(tid, got):
    global OV, TG
    if OV is None:
        OV, TG = overloaded(), targets()
    for rx, why in REASONS:
        if re.search(rx, tid):
            return why
    m = re.match(r'libs_\w+\.f\.(\w+)', tid)
    if not m:
        return None
    name = m.group(1)
    if '(' in tid and 'ecTypeMismatch' in got:
        return f'duplicate: uPSC_* declares {name} more than once, the compiler finds only one of them'
    if got and 'ecTypeMismatch' in got and name.endswith('S'):
        return 'two TFormatSettings: uPSC_dateutils and uPSC_SysUtils each add their own type, this declaration takes the other one'
    t = TG.get(name.upper())
    if t and t.upper() in OV:
        return f'overload: @{t} is the first overload, not the one {name} declares'
    return None


def run(exe, args, dump):
    if os.path.exists(dump):
        os.remove(dump)
    cwd = os.path.dirname(exe)
    p = subprocess.run([sys.executable, os.path.join(HERE, 'megarun.py'), exe, '-dump', dump] + args, cwd=cwd, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    o = p.stdout.decode('latin1', 'replace')
    res = {'fail': {}, 'pass': set(), 'crash': set(), 'leak': set(), 'total': ''}
    for line in o.splitlines():
        m = re.match(r'(FAIL|XFAIL|XPASS|LEAK): (.*?) \[(.*)\]\s*$', line)
        if not m:
            if line.startswith('Total'):
                res['total'] = line
            continue
        k, tid, rest = m.groups()
        if k == 'LEAK':
            res['leak'].add(tid)
        elif k == 'XPASS':
            res['pass'].add(tid)
        else:
            if 'the program ended with' in rest or 'no verdict' in rest:
                res['crash'].add(tid)
            res['fail'][tid] = rest
    seen = {}
    if os.path.exists(dump):
        for line in open(dump, encoding='latin1', errors='replace'):
            if '\t' in line:
                a, b = line.rstrip('\r\n').split('\t', 1)
                seen[a] = b
    res['seen'] = seen
    return res


def main():
    out = os.path.abspath(sys.argv[1])
    flt = sys.argv[2] if len(sys.argv) > 2 else ''
    import libs_known as K
    fails = {k: set(v) for k, v in K.FAILS.items()}
    skips = {k: dict(v) for k, v in K.SKIPS.items()}
    reasons = dict(K.REASON)
    unclassified = []
    for cfg, (folder, _) in CONFIGS.items():
        if flt and flt not in cfg:
            continue
        exe = os.path.join(out, folder, 'MegaSuite.exe')
        if not os.path.exists(exe):
            print(f'{cfg:22} no program')
            continue
        modes = [('', [])]
        if cfg in DIRTY:
            modes.append(('dirty', ['-dirty', '-leaks']))
        runs = {}
        for mode, args in modes:
            runs[mode] = run(exe, args, os.path.join(out, folder, f'libs_dump{mode}.txt'))
            print(f'{cfg:22} {mode:6} {runs[mode]["total"]}', flush=True)
        r = runs['']
        ids = {k for k in r['seen'] if k.startswith('libs_')} | {k for k in r['fail'] if k.startswith('libs_')}
        for tid in ids:
            cur = fails.setdefault(tid, set())
            if tid in r['fail']:
                cur.add(cfg)
                got = r['seen'].get(tid, r['fail'][tid])
                if tid not in reasons or reasons[tid] == 'UNCLASSIFIED':
                    why = reason_for(tid, got)
                    reasons[tid] = why or 'UNCLASSIFIED'
                    if not why:
                        unclassified.append((cfg, tid, r['fail'][tid][:160]))
            else:
                cur.discard(cfg)
        # what ends the program, or differs only on a dirty heap, or leaks, is left out where it does: it would take others with it
        for mode, x in runs.items():
            for tid in x['crash'] | x['leak']:
                if tid.startswith('libs_'):
                    skips.setdefault(tid, {})[cfg] = 'ends the program' if tid in x['crash'] else 'leaks'
            if mode:
                for tid in x['fail']:
                    if tid.startswith('libs_') and tid not in r['fail']:
                        skips.setdefault(tid, {})[cfg] = 'fails on a dirty heap only'
                        unclassified.append((cfg + '/dirty', tid, x['fail'][tid][:160]))
    fails = {k: sorted(v) for k, v in sorted(fails.items()) if v}
    reasons = {k: reasons[k] for k in fails}
    with open(os.path.join(HERE, 'libs_known.py'), 'w', newline='\n') as f:
        f.write('"""Written by libs_survey.py: what the matrix measured for the tests of the import libraries."""\n')
        f.write('FAILS = {\n')
        for k, v in fails.items():
            f.write(f'    {k!r}: {v!r},\n')
        f.write('}\nREASON = {\n')
        for k, v in reasons.items():
            f.write(f'    {k!r}: {v!r},\n')
        f.write('}\nSKIPS = {\n')
        for k, v in sorted(skips.items()):
            f.write(f'    {k!r}: {v!r},\n')
        f.write('}\n')
    sets = set()
    for v in fails.values():
        sets.add(tuple(v))
    for v in skips.values():
        sets.add(tuple(sorted(v)))
    with open(os.path.join(ROOT, 'TestCases', 'Mega', 'libs_groups.inc'), 'w', newline='\n') as f:
        f.write('{ Written by TestCases/tools/libs_survey.py: a define for each set of configurations where tests of libs_*.py fail. }\n')
        for s in sorted(sets):
            if not s or len(s) == len(CONFIGS):
                continue
            cond = ' or '.join(f'({CONFIGS[c][1]})' for c in s)
            f.write(f'{{$IF {cond}}}{{$DEFINE {group_name(s)}}}{{$IFEND}}\n')
    print(len(fails), 'tests fail somewhere,', len(skips), 'left out somewhere,', len(unclassified), 'without a reason:')
    for x in unclassified:
        print('  ', x[0], x[1], x[2])


if __name__ == '__main__':
    main()
