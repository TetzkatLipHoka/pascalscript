"""What the tables libs_*.py cannot know beforehand: on which compiler which test of the import libraries fails, and why.

The tests hold Delphi 13.2's values. A routine can be missing elsewhere, the RTL can answer differently, and about 40 %
of the entries of the runtime libraries take the first overload of an overloaded routine (found by the import analysis
before the generator, put off on purpose), so that a test fails on the compilers where that overload is the wrong one and passes on the others.
This tool measures that per test and writes it down, so that the suite stays quiet and -strict still notices a change:

  python TestCases/tools/matrix.py <worktree> <out> '' MegaSuite     builds and runs every configuration
  python TestCases/tools/libs_survey.py <out> [configs] [tables]    runs what that built, updates the files below

configs and tables: lists with commas, parts of a configuration's name (D2009,fpc) and table sections
(libs_sysutils,libs_dateutils): only those are measured again, what the files know of the others is kept. Each run's
output lies beside its dump, libs_run<mode>.txt, so that a test that fails only now and then can be named.

libs_known.py    per test the configurations where it fails, the reason, and where it must not run at all
libs_groups.inc  a define per set of configurations, for guards and known marks: TestCases/Mega/libs_groups.inc
A test that fails where Delphi itself says what the script says there (it asks a native program of that compiler) tells
nothing about the engine and stays off there. A failure this tool has no reason for is printed and stands as
UNCLASSIFIED: look at it, and add a rule to REASONS.
Run gen_mega.py on the libs_ tables afterwards. The classification of the overloads reads the
RTL sources of <PS_DELPHI>/<version>/source; FPC has none here, so there a rule goes by what Delphi overloads.
"""
import glob
import hashlib
import os
import re
import shutil
import subprocess
import vclatoms
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Generator'))
from spaces import DELPHI, FPC, FPC_BIN, src  # noqa: E402  where the compilers are (PS_DELPHI, PS_FPC), the engine's folder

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
CONFIGS['fpc-w64'] = ('fpc-w64_MegaSuite', 'defined(FPC) and defined(CPUX86_64) and defined(MSWINDOWS)')
# Free Pascal on Linux x86_64, in WSL: <out>/fpc-lx64_MegaSuite/MegaSuite, built by linux_subset.sh with that folder as its out
CONFIGS['fpc-lx64'] = ('fpc-lx64_MegaSuite', 'defined(FPC) and defined(CPUX86_64) and defined(UNIX)')
DIRTY = {'13.2/dcc32', '13.2/dcc64', 'D2009', 'fpc-w32', 'fpc-lx64'}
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
    (r'f\.(TimeStampToDateTime|TimeStampToMSecs)$', 'BUG: Win64 before 10.3 takes a const record of 8 bytes by value, the Rtti.Invoke path passes its address'),
    (r'f\.GetLocaleFormatSettings$', 'two TFormatSettings: uPSC_dateutils and uPSC_SysUtils each add their own type, a variable gets the first, this declaration takes the second'),
    (r'f\.(StrAlloc|StrDispose|StrNew|StrBufSize)$', 'overload: @StrBufSize and @StrDispose are the first overloads, for PAnsiChar'),
    (r'const record of', 'BUG: a const record by value on the native side (at most 4 bytes, and 8 on Win64 before 10.3), the Rtti.Invoke path passes its address (InvokeCall.inc, btRecord)'),
    (r'TStream\.CopyFrom$', 'BUG: on FPC DELPHI4UP is not defined, so uPSC_classes declares Count as an Integer and uPSR_classes takes an Int64: on Win32 the count is lost'),
    (r'libs_stdlib\.uses.*(SysUtils|sysutils|all five)|libs_all\.one call each|t\.TFileName$', 'overload: on FPC @ExtractFileExt is the UnicodeString form, the script passes 8 bits'),
    (r'f\.(FileClose|FileGetDate)$', 'overload: on FPC @FileOpen is the UnicodeString form, the script passes 8 bits'),
    (r'lit\.SumInt$', 'overload: on FPC @SumInt is the first overload'),
    (r'lit\.PChar compared with nil', 'BUG: the compiler refuses to compare a PChar with nil'),
    (r'lit\.float literal', 'BUG: uPSCompiler reads a float literal with Val, whose Win64 result is a unit in the last place off where Delphi\'s compiler is not'),
    (r'\.(IsEqualGUID|CreateGUID)$', 'BUG: uPSR_comobj registers it as cdRegister, in this RTL it is stdcall'),
]


def group_name(configs):
    return 'LIBG_' + hashlib.md5(','.join(sorted(configs)).encode()).hexdigest()[:8]


def overloaded():
    res = set()
    pats = ['System.SysUtils.pas', 'System.Math.pas', 'System.StrUtils.pas', 'System.DateUtils.pas', 'SysUtils.pas', 'Math.pas', 'StrUtils.pas', 'DateUtils.pas']
    for ver in RTLS:
        for pat in pats:
            for f in glob.glob(f'{DELPHI}/{ver}/source/**/{pat}', recursive=True):
                t = open(f, 'rb').read().decode('latin1')
                i = re.search(r'(?im)^implementation\b', t)
                t = t[:i.start()] if i else t
                for m in re.finditer(r'(?im)^\s*(?:function|procedure)\s+(\w+)\b[^;]*(?:\([^)]*\))?[^;]*;[^\n]*\boverload\b', t):
                    res.add(m.group(1).upper())
    # Free Pascal's sources are not here, but its compiled units name every form of a routine
    for u in ('sysutils', 'math', 'strutils', 'dateutils'):
        for bits in ('i386-win32', 'x86_64-win64'):
            found = glob.glob(f'{FPC}/units/{bits}/**/{u}.ppu', recursive=True)
            if not found:
                continue
            o = subprocess.run([FPC + '/bin/i386-Win32/ppudump.exe', found[0]], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL).stdout.decode('latin1', 'replace')
            seen = {}
            for m in re.finditer(r'Alias names : \w+_\$\$_(\w+?)(?:\$|\s)', o):
                seen[m.group(1)] = seen.get(m.group(1), 0) + 1
            res.update(k for k, n in seen.items() if n > 1)
    return res


def targets():
    res = {}
    for u in ['uPSR_SysUtils', 'uPSR_Math', 'uPSR_StrUtils', 'uPSR_dateutils']:
        text = open(os.path.join(src(ROOT), u + '.pas'), 'rb').read().decode('latin1')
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


def native_values(cfg, out, tids, tests):
    """What the statements of these tests print when compiled by that configuration's own compiler: {id: value}."""
    live = [(i, t, tid) for i, (tid, t) in enumerate((x, tests[x]) for x in sorted(tids) if x in tests and tests[x].kind in ('N', 'A'))]
    if not live:
        return {}
    d = os.path.join(out, 'native', cfg.replace('/', '_'))
    os.makedirs(d, exist_ok=True)
    mega = os.path.join(ROOT, 'TestCases', 'Mega')
    for f in ('MegaSink.pas', 'MegaLibs0.pas', 'libs_common.inc'):
        shutil.copy(os.path.join(mega, f), d)
    uses = 'SysUtils, Classes, Math, StrUtils, DateUtils, Variants, MegaSink, MegaLibs0'
    if cfg == 'D7' or cfg == 'D2009':
        lib = f'{DELPHI}/{cfg[1:]}/lib'
        cmd = [f'{DELPHI}/{cfg[1:]}/bin/dcc32.exe', '-B', '-Q', '-U' + lib, '-I' + lib, 'Native.dpr']
    elif cfg == 'fpc-lx64':
        uses = 'cwstring, ' + uses
        cmd = wsl('FPC=~/fpc/bin/fpc; U=$(dirname $(dirname $FPC))/lib/fpc/$($FPC -iV)/units/$($FPC -iTP)-$($FPC -iTO); '
                  '$FPC -n -Fu"$U/*" -Mdelphi -Sh Native.dpr', d)
    elif cfg.startswith('fpc'):
        cmd = [FPC_BIN, '-Mdelphi', '-Sh', 'Native.dpr'] + (['-Twin64', '-Px86_64'] if '64' in cfg else [])
    else:
        ver, dc = cfg.split('/')[:2]
        lib = f'{DELPHI}/{ver}/lib/{"win32" if dc == "dcc32" else "win64"}/release'
        cmd = [f'{DELPHI}/{ver}/bin/{dc}.exe', '-B', '-Q', '-NSSystem.Win;Winapi;System;Vcl;Data;Vcl.Imaging;Data.Win', f'-U{lib}', f'-I{lib}', f'-R{lib}', 'Native.dpr']
    for _ in range(60):
        if not live:
            return {}
        lines = ['program Native;', '{$IFDEF FPC}{$MODE DELPHI}{$ELSE}{$APPTYPE CONSOLE}{$ENDIF}', '{$Q-}{$R-}{$B-}{$X+}{$H+}', '{$WARNINGS OFF}{$HINTS OFF}',
                 'uses', '  ' + uses + ';', 'type TProc0 = procedure;', 'procedure Go(i: Integer; p: TProc0);', 'begin', "  GOut := '';",
                 "  try p(); except on E: Exception do RN('!' + E.ClassName); end;", '  LibFmtOff;', '  WriteLn(i, #9, GOut);', 'end;']
        where = []
        for i, t, _tid in live:
            start = len(lines) + 1
            lines.append(f'procedure N{i};')
            if t.decl:
                lines.extend(t.decl.splitlines())
            lines.append('begin')
            lines.extend(t.body.splitlines())
            lines.append('end;')
            where.append((start, len(lines), i))
        lines.append('begin')
        lines.extend(f'  Go({i}, N{i});' for i, _t, _tid in live)
        lines.append('end.')
        open(os.path.join(d, 'Native.dpr'), 'w', encoding='latin1', errors='replace', newline='\r\n').write('\n'.join(lines) + '\n')
        exe = os.path.join(d, 'Native' if cfg == 'fpc-lx64' else 'Native.exe')
        if os.path.exists(exe):
            os.remove(exe)
        p = subprocess.run(cmd, cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        o = p.stdout.decode('latin1', 'replace')
        bad = set()
        for m in re.finditer(r'Native\.dpr\((\d+)(?:,\d+)?\)\s+(?:Fehler|Error|Fatal|Schwerwiegend)', o):
            ln = int(m.group(1))
            for a, b, i in where:
                if a <= ln <= b:
                    bad.add(i)
        if os.path.exists(exe) and p.returncode == 0:
            break
        if not bad:
            print(f'  native {cfg}: does not build: {o[-300:]}')
            return {}
        live = [x for x in live if x[0] not in bad]
    names = {i: tid for i, _t, tid in live}
    res = {}
    # ponytail: what stands behind a crash stays unmeasured, its test then counts as not explained; run tests apart if that happens
    try:
        q = subprocess.run(wsl('./Native', d) if cfg == 'fpc-lx64' else [exe], cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           stdin=subprocess.DEVNULL, timeout=120)
        text = q.stdout.decode('latin1', 'replace')
    except subprocess.TimeoutExpired as e:
        text = (e.stdout or b'').decode('latin1', 'replace')
    finally:
        vclatoms.clean_dead()           # a crash, or the kill of the timeout, leaves the VCL's atoms
    for line in text.splitlines():
        if '\t' in line:
            a, b = line.split('\t', 1)
            if a.isdigit() and int(a) in names:
                res[names[int(a)]] = b
    return res


def wsl_path(p):
    p = os.path.abspath(p)
    return '/mnt/' + p[0].lower() + p[2:].replace(os.sep, '/')


def wsl(cmd, cwd):
    """A command line of bash in WSL, in the folder cwd of Windows."""
    return ['wsl', '-e', 'bash', '-lc', f'cd "{wsl_path(cwd)}" && ' + cmd]


def run(exe, args, dump):
    if os.path.exists(dump):
        os.remove(dump)
    cwd = os.path.dirname(exe)
    if exe.endswith('.exe'):
        cmd = [sys.executable, os.path.join(HERE, 'megarun.py'), exe, '-dump', dump] + args
    else:  # Linux
        cmd = wsl(f'python3 "{wsl_path(os.path.join(HERE, "megarun.py"))}" ./MegaSuite -dump "{wsl_path(dump)}" ' + ' '.join(args), cwd)
    p = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    o = p.stdout.decode('latin1', 'replace')
    with open(dump.replace('libs_dump', 'libs_run'), 'w', encoding='latin1', errors='replace') as f:
        f.write(o)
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
    flts = [x for x in (sys.argv[2] if len(sys.argv) > 2 else '').split(',') if x]
    tables = [x for x in (sys.argv[3] if len(sys.argv) > 3 else '').split(',') if x]

    def mine(tid):
        return tid.startswith('libs_') and (not tables or tid.split('.', 1)[0] in tables)
    import libs_known as K
    fails = {k: set(v) for k, v in K.FAILS.items()}
    skips = {k: dict(v) for k, v in K.SKIPS.items()}
    reasons = dict(K.REASON)
    unclassified = []
    sys.path.insert(0, os.path.join(ROOT, 'TestCases', 'Mega', 'tables'))
    tests = {}
    # every table: what the files know of a test no table names goes at the end (libs_vcl's went, being none of a list)
    for mod in sorted(os.path.basename(p)[:-3] for p in glob.glob(os.path.join(ROOT, 'TestCases', 'Mega', 'tables', 'libs_*.py'))):
        m = __import__(mod)
        tests.update({f'{m.SECTION}.{t.name}': t for t in m.TESTS})
    for cfg, (folder, _) in CONFIGS.items():
        if flts and not any(x in cfg for x in flts):
            continue
        exe = os.path.join(out, folder, 'MegaSuite' if cfg == 'fpc-lx64' else 'MegaSuite.exe')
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
        ids = {k for k in r['seen'] if mine(k)} | {k for k in r['fail'] if mine(k)}
        # the classic configurations have their compiler's RTL
        native = {}
        if not cfg.startswith('13.2'):
            native = native_values(cfg.replace('/classic', ''), out, [k for k in r['fail'] if mine(k) and k not in r['crash']], tests)
            print(f'{cfg:22} native {len(native)} of {len(r["fail"])}', flush=True)
        for tid in ids:
            cur = fails.setdefault(tid, set())
            got = r['seen'].get(tid, '')
            if tid in skips:  # it ran, so this measurement replaces the last one
                skips[tid].pop(cfg, None)
            if tid in r['fail'] and re.match(r'#C:ec(UnknownIdentifier|UnknownType)@', got) and not cfg.startswith('13.2') and not tid.endswith('ItemClass'):
                # the library does not declare it for this compiler: that is what the guard follows, not a failure
                skips.setdefault(tid, {})[cfg] = 'not declared here'
                cur.discard(cfg)
            elif tid in native and native[tid] == got:
                # Delphi says the same here: this compiler's RTL differs from 13.2's
                skips.setdefault(tid, {})[cfg] = 'its RTL answers differently'
                cur.discard(cfg)
            elif tid in r['fail']:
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
                if mine(tid):
                    skips.setdefault(tid, {})[cfg] = 'ends the program' if tid in x['crash'] else 'leaks'
            if mode:
                for tid in x['fail']:
                    if mine(tid) and tid not in r['fail']:
                        skips.setdefault(tid, {})[cfg] = 'fails on a dirty heap only'
                        unclassified.append((cfg + '/dirty', tid, x['fail'][tid][:160]))
                for tid in r['fail']:
                    if mine(tid) and tid not in x['fail'] and tid in x['seen']:
                        skips.setdefault(tid, {})[cfg] = 'passes on a dirty heap only'
    # what names no test any more (a renamed overload, a routine gone) goes
    fails = {k: sorted(v) for k, v in sorted(fails.items()) if v and k in tests}
    skips = {k: v for k, v in skips.items() if v and k in tests}
    reasons = {k: reasons.get(k, 'UNCLASSIFIED') for k in fails}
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
        atoms = {c: f'LIBC{i}' for i, c in enumerate(CONFIGS)}
        for c, a in atoms.items():
            f.write(f'{{$IF {CONFIGS[c][1]}}}{{$DEFINE {a}}}{{$IFEND}}\n')
        for s in sorted(sets):
            if not s or len(s) == len(CONFIGS):
                continue
            cond = ' or '.join(f'defined({atoms[c]})' for c in s)
            f.write(f'{{$IF {cond}}}{{$DEFINE {group_name(s)}}}{{$IFEND}}\n')
    print(len(fails), 'tests fail somewhere,', len(skips), 'left out somewhere,', len(unclassified), 'without a reason:')
    for x in unclassified:
        print('  ', x[0], x[1], x[2])


if __name__ == '__main__':
    main()
