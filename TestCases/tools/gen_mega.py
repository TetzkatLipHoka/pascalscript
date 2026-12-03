"""Generates the table sections of MegaSuite from TestCases/Mega/tables/*.py.

usage: python TestCases/tools/gen_mega.py [table ...] [--ver 13.2]

Expected values come from running the same statements compiled by Delphi (oracle program, Win32 and Win64), or,
where Delphi is no judge, from the engine itself on the same compiler (pinned), which then only guards against
change. The results are written into TestCases/Mega/gen_<table>.inc, so building the suite needs neither Python nor
this Delphi. A table module says:

    from megagen import N, A, S, E, H
    SECTION = 'operators'             # name in the test ids
    COMP = 'CompLibs'; EXEC = 'ExecLibs'   # optional, hooks from hosts.inc
    KNOWN = [(r'regex on the name', 'reason')]   # expected failures, optional
    TESTS = [...]

N(name, body, decl='')  same statements in Delphi and in a script; Delphi's output is the expected value
A(name, body, decl='')  like N, but whether Delphi accepts them is part of the measurement: see conformance.md
S(name, body, decl='', want='?')  script only: the given value, or pinned from the engine with '?'
E(name, src, want='?')  a whole script text, for compile errors and the like
H(name, src, want='?')  a whole script text, compiled only: all messages with kind and position

Every kind takes guard='UNICODE' or guard='!FPC' (a define the compiler must have or lack, also a list) and
known='reason'. Writes conformance.md beside the sections: where the script language differs from Delphi.
"""
import vclatoms
import importlib
import os
import re
import subprocess
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Generator'))
from spaces import DELPHI  # noqa: E402  where the compilers are (PS_DELPHI, PS_FPC)
import spaces  # noqa: E402  the engine's folder
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
MEGA = os.path.join(ROOT, 'TestCases', 'Mega')
TABLES = os.path.join(MEGA, 'tables')
sys.path.insert(0, TABLES)
# one folder per work tree: crc32, not hash(), which Python seeds anew in every process
WORK = os.environ.get('MEGA_WORK') or os.path.join(os.environ.get('TEMP', '/tmp'), 'mega_gen_' + str(zlib.crc32(ROOT.encode()) % 100000))
NS = '-NSSystem.Win;Winapi;System;Vcl;Data;Vcl.Imaging;Data.Win'
BATCH = 300
SUITE_BATCH = 25  # Delphi 7 and 2009: too many local constants in a procedure of 300; FPC for Win64 cannot link one of 50 long tests
MAXTEXT = 6000  # Delphi 7 and 2009 refuse a procedure with too many string constants (E2283)

args = sys.argv[1:]
ver = '13.2'
if '--ver' in args:
    i = args.index('--ver')
    ver = args[i + 1]
    del args[i:i + 2]


def pas_str(s):
    """A Pascal string expression, segments short enough for Delphi 7."""
    if s == '':
        return "''"
    parts = []
    cur = ''

    def flush():
        nonlocal cur
        if cur:
            parts.append("'" + cur + "'")
            cur = ''

    for ch in s:
        o = ord(ch)
        if o < 32 or o > 126:
            flush()
            parts.append(f'#{o}' if o < 256 else f'#${o:04X}')
        else:
            cur += "''" if ch == "'" else ch
            if len(cur) >= 180:
                flush()
    flush()
    out = []
    line = ''
    for p in parts:
        if len(line) + len(p) > 200:
            out.append(line)
            line = ''
        line += (' + ' if line else '') + p
    out.append(line)
    return ' +\n    '.join(out)


def guards(t):
    g = t.guard
    if g is None:
        return []
    return [g] if isinstance(g, str) else list(g)


def wrap_guard(t, text):
    for g in reversed(guards(t)):
        if g.startswith('?'):          # a generated unit's condition, as it stands: {$IF defined(FPC) or ...}
            text = '{$IF ' + g[1:] + '}\n' + text + '\n{$IFEND}'
            continue
        d = '{$IFNDEF ' + g[1:] + '}' if g.startswith('!') else '{$IFDEF ' + g + '}'
        text = d + '\n' + text + '\n{$ENDIF}'
    return text


def native_source(tests, comp_units):
    lines = ['program MegaOracle;', '{$APPTYPE CONSOLE}', '{$Q-}{$R-}{$B-}{$X+}{$H+}', '{$WARNINGS OFF}{$HINTS OFF}', 'uses',
             '  ' + comp_units + ';', 'type TProc0 = procedure;', 'procedure Go(i: Integer; p: TProc0);', 'begin', "  GOut := '';",
             '  try p(); except on E: Exception do RN(' + "'!' + E.ClassName" + '); end;', '  WriteLn(i, #9, GOut);', 'end;']
    where = []
    for i, t in tests:
        start = len(lines) + 1
        lines.append(f'procedure N{i};')
        if t.decl:
            lines.extend(t.decl.splitlines())
        lines.append('begin')
        lines.extend(t.body.splitlines())
        lines.append('end;')
        where.append((start, len(lines), i))
    groups = []
    for g in range(0, len(tests), BATCH):
        lines.append(f'procedure Group{g};')
        lines.append('begin')
        for i, _ in tests[g:g + BATCH]:
            lines.append(f'  Go({i}, N{i});')
        lines.append('end;')
        groups.append(f'Group{g};')
    lines.append('begin')
    lines.extend('  ' + g for g in groups)
    lines.append('end.')
    return '\n'.join(lines) + '\n', where


UNITS = 'SysUtils, Classes, Types, Math, StrUtils, DateUtils, Variants, MegaSink, MegaLibs0, MegaLibs'
ERR = re.compile(r'MegaOracle\.dpr\((\d+)\)\s+(?:Fehler|Error|Schwerwiegend|Fatal)\w*:\s*(.*)')


def oracle(tests, bits, units=None, k=0):
    """Runs the statements compiled by Delphi, a program using units (a table's ORACLE_UNITS, UNITS otherwise). Returns
    {index: output}, {index: compiler's objection}."""
    units = units or UNITS
    d = os.path.join(WORK, f'oracle{bits}' + (f'_{k}' if k else ''))
    os.makedirs(d, exist_ok=True)
    live = list(tests)
    refused = {}
    lib = f'{DELPHI}/{ver}/lib/win{bits}/release'
    for _ in range(200):
        if not live:
            return {}, refused
        src, where = native_source(live, units)
        open(os.path.join(d, 'MegaOracle.dpr'), 'w', encoding='latin1', errors='replace', newline='\r\n').write(src)
        r = subprocess.run([f'{DELPHI}/{ver}/bin/dcc{bits}.exe', '-B', '-Q', NS, f'-U{MEGA};{lib}', f'-I{lib}', f'-R{lib}',
                            f'-E{d}', f'-N{d}', 'MegaOracle.dpr'], cwd=d, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           stdin=subprocess.DEVNULL)
        o = r.stdout.decode('latin1', 'replace')
        bad = {}
        for m in ERR.finditer(o):
            if m.group(2).startswith('E2226'):  # too many errors: says nothing about its line
                continue
            ln = int(m.group(1))
            for a, b, i in where:
                if a <= ln <= b:
                    bad.setdefault(i, m.group(2).strip())
        if r.returncode == 0:
            break
        if not bad:
            sys.exit('oracle does not build:\n' + o[-1500:])
        refused.update(bad)
        live = [(i, t) for i, t in live if i not in bad]
    try:
        p = subprocess.run([os.path.join(d, 'MegaOracle.exe')], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           stdin=subprocess.DEVNULL, timeout=600)
    finally:
        vclatoms.clean_dead()           # a crash, or the kill of the timeout, leaves the VCL's atoms
    res = {}
    for line in p.stdout.decode('latin1', 'replace').splitlines():
        if '\t' in line:
            i, v = line.split('\t', 1)
            if i.isdigit():
                res[int(i)] = v
    missing = [i for i, _ in live if i not in res]
    if missing:
        names = {i: t.name for i, t in live}
        sys.exit(f'oracle stopped ({p.returncode}) at test {names[missing[0]]}; the output ends with {p.stdout[-200:]!r}')
    return res, refused


def script_text(t):
    if t.src is not None:
        return t.src
    return (t.decl + '\n' if t.decl else '') + 'begin\n' + t.body + '\nend.'


# a test of the x87: where Win32 and Win64 differ in it, the size of Extended decides, for Linux x86_64 computes an
# Extended, a Currency and a real literal on the x87 as Win32 does, a Double and a Single in SSE as Win64
X87 = re.compile(r'Extended|Currency|\d[eE][+-]?\d|\d\.\d|SetExceptionMask')
SSE = re.compile(r'Double|Single|NativeInt')


def variant(a, b, x87=False, unix=None, lb=False):
    """The Pascal expression of an expected value that may differ between Win32 and Win64, and outside Windows. lb: its
    line breaks are the platform's, as a library writes them; a literal #13#10 stays what it is"""
    if a == b:
        e = pas_str(a)
    elif x87:
        e = '{$IF SizeOf(Extended) = 8}' + pas_str(b) + '{$ELSE}' + pas_str(a) + '{$IFEND}'
    else:
        e = '{$IFDEF CPUX64}' + pas_str(b) + '{$ELSE}' + pas_str(a) + '{$ENDIF}'
    if unix is None and lb and (r'\0D\0A' in a or r'\0D\0A' in b):
        # a line break of Windows, a bare line feed elsewhere
        unix = b.replace(r'\0D\0A', r'\0A') if a == b or not x87 else a.replace(r'\0D\0A', r'\0A')
    if unix is not None:
        e = '{$IFDEF MSWINDOWS}' + e + '{$ELSE}' + pas_str(unix) + '{$ENDIF}'
    return e


def write_table(name, mod, tests):
    sec = mod.SECTION
    comp = getattr(mod, 'COMP', 'nil')
    ex = getattr(mod, 'EXEC', 'nil')
    known_rx = getattr(mod, 'KNOWN', [])
    out = [f'{{ GENERATED by TestCases/tools/gen_mega.py from tables/{name}.py, do not edit. }}']
    calls = []
    groups = [[]]
    size = 0
    for t in tests:
        n = len(script_text(t)) + len(t.known or '')
        if groups[-1] and (len(groups[-1]) >= SUITE_BATCH or size + n > MAXTEXT):
            groups.append([])
            size = 0
        groups[-1].append(t)
        size += n
    for g, group in enumerate(groups):
        pname = f'GenSec_{name}_{g}'
        calls.append(pname + ';')
        out.append(f'procedure {pname};')
        out.append('begin')
        if g == 0:
            out.append(f"  Section('{sec}', {comp}, {ex});")
        for t in group:
            kn = t.known
            for rx, why in known_rx:
                if not kn and re.search(rx, t.name):
                    kn = why
            call = ''
            if kn:
                call += f'K({pas_str(kn)}); '
                if getattr(t, 'known_if', None):  # known only where the compiler has that define, or the condition holds
                    if ' ' in t.known_if or '(' in t.known_if:
                        call = '{$IF ' + t.known_if + '}' + call + '{$IFEND} '
                    else:
                        call = '{$IFDEF ' + t.known_if + '}' + call + '{$ENDIF} '
            fn = 'M' if t.kind == 'H' else 'T'
            x87 = getattr(t, 'x87', None)  # a table may know it better than the text
            if x87 is None:
                x87 = bool(X87.search(script_text(t))) and not SSE.search(script_text(t))
            call += f'{fn}({pas_str(t.name)}, {pas_str(script_text(t))}, {variant(t.want32, t.want64, x87, getattr(t, "unix", None), sec.startswith("libs_"))});'
            if getattr(t, 'leak', 0):  # bytes a run leaves by design: a script routine made a method keeps its record
                call = f'GLeakAllowed := {t.leak}; {call} GLeakAllowed := 0;'
            out.append(wrap_guard(t, '  ' + call))
        out.append('end;')
    out.append(f'procedure GenSec_{name};')
    out.append('begin')
    out.extend(f'  {c}' for c in calls)
    out.append('end;')
    open(os.path.join(MEGA, f'gen_{name}.inc'), 'w', encoding='latin1', errors='replace', newline='\n').write('\n'.join(out) + '\n')


def write_all():
    gens = sorted(f[4:-4] for f in os.listdir(MEGA) if f.startswith('gen_') and f.endswith('.inc') and f != 'gen_all.inc')
    secs = sorted(f for f in os.listdir(MEGA) if f.startswith('sec_') and f.endswith('.inc'))
    out = ['{ GENERATED by TestCases/tools/gen_mega.py, do not edit: every section of the suite. }',
           '{$I hosts.inc}']
    procs = [f'GenSec_{g}' for g in gens]
    calls = []
    # the hand-written ones first: a table may name their hooks; the call matrix is a unit of its own
    for s in secs:
        text = open(os.path.join(MEGA, s), 'rb').read().decode('latin1')
        names = re.findall(r'(?m)^procedure (Sec_\w+);', text)
        procs.extend(names)
        if s.startswith('sec_calls'):
            calls.append((s, names))
        else:
            out.append(f'{{$I {s}}}')
    write_calls_unit(calls)
    out.extend(f'{{$I gen_{g}.inc}}' for g in gens)
    out.append('procedure RunAll;')
    out.append('begin')
    out.extend(f'  {p};' for p in procs)
    out.append('end;')
    open(os.path.join(MEGA, 'gen_all.inc'), 'w', newline='\n').write('\n'.join(out) + '\n')


def write_calls_unit(calls):
    """MegaCalls.pas: the tests of the call matrix in a unit of their own, its native routines in the units
    calls_units.inc names (gen_mega_calls.py): Free Pascal Win64 links about 8192 routines with unwind data in one object
    and loses a symbol past them. The unit uses what the program uses (PSDirtyHeap too: the matrix turns it on and off)."""
    dpr = open(os.path.join(MEGA, 'MegaSuite.dpr'), 'rb').read().decode('latin1')
    m = re.search(r'(?ms)^uses\s*\n(.*?);', dpr)
    uses = [x for x in m.group(1).splitlines() if 'MegaCalls' not in x]
    out = ['{ GENERATED by TestCases/tools/gen_mega.py, do not edit: the tests of the call matrix in a unit of their own,',
           '  its native routines in the units of calls_units.inc, as Free Pascal Win64 links only about 8192 routines',
           '  with unwind data in one object. It uses what MegaSuite.dpr uses. }',
           'unit MegaCalls;', '', '{$IFDEF FPC}', '  {$MODE DELPHI}', '  {$LONGSTRINGS ON}', '{$ENDIF}', '',
           'interface', '', 'uses', '  {$I calls_units.inc};', '']  # the native routines, see gen_mega_calls.py
    for s, names in calls:
        out.extend(f'procedure {n};' for n in names)
    out += ['', 'implementation', '', 'uses'] + uses + [';', '']
    out.extend(f'{{$I {s}}}' for s, _ in calls)
    out += ['', 'end.']
    open(os.path.join(MEGA, 'MegaCalls.pas'), 'w', newline='\r\n').write('\n'.join(out) + '\n')


def build_suite(bits):
    d = os.path.join(WORK, f'suite{bits}')
    os.makedirs(d, exist_ok=True)
    lib = f'{DELPHI}/{ver}/lib/win{bits}/release'
    r = subprocess.run([f'{DELPHI}/{ver}/bin/dcc{bits}.exe', '-B', '-Q', NS, f'-I{spaces.src(ROOT)};{lib};{MEGA}', f'-U{spaces.src_units(ROOT)};{lib};{MEGA}', f'-R{lib}',
                        f'-E{d}', f'-N{d}', '-DPS_NATIVESTRINGS', 'MegaSuite.dpr'], cwd=MEGA, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    if r.returncode:
        sys.exit('MegaSuite does not build:\n' + r.stdout.decode('latin1')[-1500:])
    return os.path.join(d, 'MegaSuite.exe')


def engine_observations(bits):
    """Every test's observation by the engine. A crash costs that one test, as under megarun."""
    exe = build_suite(bits)
    dump = os.path.join(WORK, f'dump{bits}.txt')
    if os.path.exists(dump):
        os.remove(dump)
    crashed = {}
    start = 0
    while True:
        try:
            p = subprocess.run([exe, '-dump', dump, '-supervised', '-from', str(start)], stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, timeout=3600)
        except subprocess.TimeoutExpired:
            vclatoms.clean_dead()       # the kill of the timeout leaves the VCL's atoms
            raise
        o = p.stdout.decode('latin1', 'replace')
        if 'Total:' in o:
            break
        vclatoms.drop(vclatoms.named(o))
        runs = re.findall(r'(?m)^RUN (\d+) (.*?)(?: ~known)?\s*$', o)
        if not runs:
            sys.exit(f'MegaSuite ran no test (exit {p.returncode}):\n{o[-800:]}')
        print(f'  crash at {runs[-1][1]} (Win{bits})', flush=True)
        crashed[runs[-1][1]] = '#CRASH'
        start = int(runs[-1][0]) + 1
    res = {}
    for line in open(dump, encoding='latin1', errors='replace'):
        if '\t' in line:
            k, v = line.rstrip('\r\n').split('\t', 1)
            res[k] = v
    res.update(crashed)
    return res


def main():
    from megagen import reset_ids
    names = args or sorted(f[:-3] for f in os.listdir(TABLES) if f.endswith('.py') and f != 'megagen.py')
    os.makedirs(WORK, exist_ok=True)
    mods = {}
    alltests = {}
    idx = 0
    for n in names:
        reset_ids()
        mod = importlib.import_module(n)
        mods[n] = mod
        seen = set()
        for t in mod.TESTS:
            if t.name in seen:
                sys.exit(f'{n}: duplicate name {t.name}')
            seen.add(t.name)
            t.index = idx
            idx += 1
        alltests[n] = mod.TESTS
    nat = [(t.index, t) for ts in alltests.values() for t in ts if t.kind in ('N', 'A')]
    print(f'{idx} tests, {len(nat)} of them against Delphi', flush=True)
    # one oracle per set of units the tables name: the VCL's units in all of them would change what a name means
    groups = {}
    for n, ts in alltests.items():
        u = getattr(mods[n], 'ORACLE_UNITS', UNITS)
        groups.setdefault(u, []).extend((t.index, t) for t in ts if t.kind in ('N', 'A'))
    res = {}
    ref = {}
    for bits in ('32', '64'):
        res[bits], ref[bits] = {}, {}
        for k, (u, g) in enumerate(sorted(groups.items(), key=lambda x: x[0] != UNITS)):
            r, f = oracle(g, bits, u, k)
            res[bits].update(r)
            ref[bits].update(f)
        print(f'oracle Win{bits}: {len(res[bits])} measured, {len(ref[bits])} refused by Delphi', flush=True)
    problems = []
    for ts in alltests.values():
        for t in ts:
            t.pinned = False
            if t.kind in ('N', 'A'):
                r32, r64 = ref['32'].get(t.index), ref['64'].get(t.index)
                t.refused = r32 or r64
                if t.refused:
                    if t.kind == 'N':
                        problems.append(f'{t.name}: Delphi refuses: {t.refused}')
                    t.want32 = t.want64 = '?'
                    t.pinned = True
                else:
                    t.want32, t.want64 = res['32'][t.index], res['64'][t.index]
                    if t.kind == 'N' and (t.want32.startswith('!') or '!E' in t.want32):
                        problems.append(f'{t.name}: Delphi wirft {t.want32}')
            else:
                t.want32 = t.want64 = t.want
                t.pinned = t.want == '?'
    # first pass: everything the engine has to tell gets '?', and an A test always, for the comparison
    for n, ts in alltests.items():
        saved = [(t, t.want32, t.want64) for t in ts]
        for t in ts:
            if t.kind == 'A' or t.pinned:
                t.want32 = t.want64 = '?'
        write_table(n, mods[n], ts)
        for t, a, b in saved:
            t.want32, t.want64 = a, b
    write_all()
    obs = {}
    for bits in ('32', '64'):
        obs[bits] = engine_observations(bits)
        print(f'Engine Win{bits}: {len(obs[bits])} Beobachtungen', flush=True)
    conf = []
    for n, ts in alltests.items():
        sec = mods[n].SECTION
        for t in ts:
            o32 = obs['32'].get(f'{sec}.{t.name}')
            o64 = obs['64'].get(f'{sec}.{t.name}')
            if t.kind == 'A':
                if t.refused:
                    t.want32, t.want64 = o32 or '?', o64 or '?'
                    if not (o32 or '').startswith('#C:'):
                        conf.append(('Script accepts, Delphi refuses', sec, t, t.refused))
                else:
                    if (o32 or '').startswith('#C:'):
                        conf.append(('Delphi accepts, Script refuses', sec, t, o32))
                        t.want32, t.want64 = o32, o64 or o32
                    elif o32 != t.want32 or o64 != t.want64:
                        conf.append(('Value differs', sec, t, f'Script {o32} / {o64}, Delphi {t.want32} / {t.want64}'))
            elif t.pinned:
                t.want32, t.want64 = o32 or '?', o64 or '?'
        write_table(n, mods[n], ts)
    write_all()
    path = os.path.join(MEGA, 'conformance.md')
    head = '# Script against Delphi\n\nGenerated by `TestCases/tools/gen_mega.py`: expressions that the script and Delphi treat differently.\nEverything here is measured; not every difference is a bug.\n'
    old = {}
    if os.path.exists(path):
        for m in re.finditer(r'(?ms)^## (\S+)\n(.*?)(?=^## |\Z)', open(path, encoding='utf-8').read()):
            old[m.group(1)] = m.group(2)
    for n in names:
        old.pop(mods[n].SECTION, None)
    groups = {}
    for kind, sec, t, why in conf:
        groups.setdefault(sec, []).append((kind, t, why))
    for sec, rows in groups.items():
        text = ''
        for kind in sorted({r[0] for r in rows}):
            sub = [r for r in rows if r[0] == kind]
            text += f'\n### {kind} ({len(sub)})\n\n'
            for _, t, why in sub:
                text += f'- `{t.name}`: `{t.body.strip()[:90]}`: {why[:120]}\n'
        old[sec] = text
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(head)
        for sec in sorted(old):
            f.write(f'\n## {sec}\n{old[sec].rstrip()}\n')
    for p in problems:
        print('PROBLEM', p)
    print(f'done: {idx} tests, {len(problems)} problems, {len(conf)} differences in conformance.md', flush=True)


main()
