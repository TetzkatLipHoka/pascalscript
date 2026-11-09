"""emit - write a library's import units (uPSC_x compile side, uPSR_x run time side) from its merged model.

Both sides come from the same model line. A routine is bound through a typed procedural constant per overload
(B_Name_k: function(...): T = Name), which only compiles for the exact overload, so no @Name of an overloaded
routine can pick the wrong one; its ImportName is fixed per model line. Each declaration carries the guard of
the spaces it is declared in (merge.directives). What PascalScript does not take is measured, not guessed:
the candidates go through psaccept (pshost/psaccept.dpr) and a refused one is left out, with the reason in
loss/<Unit>.txt.

    python emit.py Math [...]       # writes ../uPSC_Math.pas and ../uPSR_Math.pas
"""
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import legacy  # noqa: E402
import merge  # noqa: E402
import pasread  # noqa: E402
import snapshot  # noqa: E402
import spaces  # noqa: E402

ROOT = os.path.dirname(spaces.HERE)
ACCEPT = os.path.join(spaces.HERE, 'pshost', 'psaccept.exe')

# PascalScript's own types (DefineStandardTypes, uPSCompiler.pas), upper case
PS_TYPES = {x.upper() for x in '''Byte UCHAR Boolean LongBool WordBool ByteBool AnsiChar AnsiString PAnsiChar RawByteString
    UTF8String WideChar WideString UnicodeString PWideChar Char string PChar NativeChar NativeString NativePChar TBytes
    ShortInt Word USHORT SmallInt SHORT LongInt LONG LongWord Integer FixedInt Cardinal UINT ULONG ULONG32 Int64 LONG64
    LONGLONG UInt64 ULONG64 ULONGLONG DWORDLONG NativeUInt Pointer NativeInt THandle Single Double Extended Currency
    Variant TVariantArray'''.split()}


# overloads whose RTL code is wrong somewhere, bound there through a bridge that does it right (where Delphi
# has a bug, the import does it right): (unit, NAME, parameter types) -> (where, bridge body, why)
FIXES = {
    ('Math', 'LNXP1', ('single',)): (
        'not defined(FPC) and defined(CPUX86)', 'var E: Extended; begin E := X; Result := LnXP1(E); end;',
        'Delphi Win32 reads the exponent of a Single at X+8, past the value, as its Extended form does'),
    ('Math', 'LNXP1', ('double',)): (
        'not defined(FPC) and defined(CPUX86)', 'var E: Extended; begin E := X; Result := LnXP1(E); end;',
        'Delphi Win32 reads the exponent of a Double at X+8, past the value, as its Extended form does'),
}

# types a compiler knows without declaring them, and what PascalScript calls them
INTRINSIC = {'QWORD': 'UInt64'}


class Lib:
    """a function library: one Delphi unit, its two import units and their entry points"""

    def __init__(self, unit, cfile, rfile, centry, rentry, uses):
        self.unit, self.cfile, self.rfile, self.centry, self.rentry, self.uses = unit, cfile, rfile, centry, rentry, uses


LIBS = {
    'Math': Lib('Math', 'uPSC_Math', 'uPSR_Math', 'RegisterMathLibrary_C', 'RegisterMathLibrary_R', ['Math']),
}


# ------------------------------------------------------------------ the model of all target units


_INDEX = None


def type_index():
    """upper-case type name -> [(unit, Group, the unit's spaces)], every target unit that declares it"""
    global _INDEX
    if _INDEX is None:
        _INDEX = {}
        for u in snapshot.TARGETS:
            units, groups = merge.merge(u)
            for g in groups:
                if g.key[0] == 'T' and g.key[1]:
                    _INDEX.setdefault(g.key[1], []).append((u, g, set(units)))
    return _INDEX


def bare(t):
    """a type's name without its unit: System.Types.TDirection is TDirection"""
    return t.split('.')[-1] if re.fullmatch(r'[\w.]+', t) else t


NAME_RE = re.compile(r"'(?:[^']|'')*'|[A-Za-z_&][\w.]*")


def names_in(text):
    """the names a type or value text refers to"""
    out = []
    for m in NAME_RE.finditer(text or ''):
        w = m.group(0)
        if w[0] == "'" or w.lower() in pasread._KEYWORDS or w.lower() in ('const', 'of', 'array', 'set'):
            continue
        out.append(w)
    return out


# ------------------------------------------------------------------ types as PascalScript takes them


class Emitter:
    def __init__(self, lib):
        self.lib = lib
        self.units, self.groups = merge.merge(lib.unit)
        self.universe = set(self.units)
        self.types = []          # [(name, ps decl, spaces, flags)] in registration order
        self.typed = {}          # upper name -> True when registered (or being), False when it cannot be
        self.loss = []           # (what, why)
        self.items = []          # ('C'|'F', ...) see below

    def lose(self, what, why):
        self.loss.append((what, why))

    # a type name a declaration uses: True where PascalScript has it or it gets registered here
    def need(self, name, owner_spaces):
        n = bare(name).upper()
        if n in PS_TYPES:
            return True
        if n in self.typed:
            return self.typed[n]
        if n in INTRINSIC:
            self.typed[n] = True
            self.types.append((bare(name), INTRINSIC[n], set(s.name for s in spaces.SPACES), {}, True,
                               set(s.name for s in spaces.SPACES)))
            return True
        hit = type_index().get(n)
        if hit is None:
            self.typed[n] = False
            return False
        self.typed[n] = True             # a recursion through itself is fine
        ok_any = False
        for u, g, uni in hit:
            ok_any = self.need_group(n, u, g, uni) or ok_any
        self.typed[n] = ok_any
        return ok_any

    def need_group(self, n, u, g, uni):
        ok_any = False
        for t, sset, d in g.variants:
            if d.kind in ('alias', 'strong') and bare(d.target).upper() == n:
                ok_any = True                # TFPUPrecisionMode = System.TFPUPrecisionMode
                continue
            decl, flags = self.ps_type(d)
            if decl is None:
                self.lose('type ' + d.name, flags)
                continue
            # the types it is made of: an enum has none, an array's bounds are constants
            deps = [] if d.kind == 'enum' else names_in(d.of if d.kind == 'array' else decl)
            if not all(self.need(x, sset) for x in deps if x.upper() != n):
                self.lose('type ' + d.name, 'uses a type not imported: ' + decl)
                continue
            self.types.append((d.name, decl, sset, flags, u != self.lib.unit, uni))
            ok_any = True
        return ok_any

    def ps_type(self, d):
        """(the declaration PascalScript takes for type d, flags) or (None, why)"""
        k = d.kind
        flags = {}
        if k == 'enum':
            flags = {'scoped': d.scoped, 'minenum': d.minenum}
            return pasread.render_type_inline(d), flags
        if k in ('alias', 'strong'):
            t = d.target
            if re.search(r'[<>^]|\bstring\s*\[', t):
                return None, 'no such type in a script: ' + t
            return bare(t) if re.fullmatch(r'[\w.]+', t) else t, flags
        if k == 'set':
            return 'set of ' + bare(d.of), flags
        if k == 'subrange':
            base = self.subrange_base(d)
            if base is None:
                return None, 'a subrange of no known bounds: %s..%s' % (d.low, d.high)
            return base, flags
        if k == 'array':
            if not d.dims:
                return 'array of ' + bare(d.of), flags
            return 'array[%s] of %s' % (', '.join(d.dims), bare(d.of)), flags
        return None, 'a %s type is not imported yet' % k

    def subrange_base(self, d):
        """the ordinal type a subrange is laid out as, Delphi's rule: the smallest that holds both bounds"""
        def val(x):
            x = x.strip()
            v = pasread.const_value(x, {})
            if isinstance(v, int):
                return v
            m = re.fullmatch(r'-\s*(\$?\w+)', x)
            if m:
                v = pasread.const_value(m.group(1), {})
                return -v if isinstance(v, int) else None
            try:
                return int(eval(x.replace('$', '0x'), {'__builtins__': {}}))
            except Exception:  # noqa: BLE001
                return None
        lo, hi = val(d.low), val(d.high)
        if lo is None or hi is None:
            return None
        for name, a, b in (('Byte', 0, 255), ('ShortInt', -128, 127), ('Word', 0, 65535),
                           ('SmallInt', -32768, 32767), ('Cardinal', 0, 4294967295),
                           ('Integer', -2147483648, 2147483647)):
            if a <= lo and hi <= b:
                return name
        return 'Int64'

    # ------------------------------------------------------------------ items

    def collect(self):
        ordinal = {}                                     # routine name -> its signature groups, oldest first
        for g in self.groups:
            if g.key[0] == 'R':
                ordinal.setdefault(g.key[1], []).append(g)
        order = [s.name for s in spaces.SPACES]

        def first(g):
            return min(order.index(s) for s in g.spaces())
        # the run time name of an overload: the one the hand-written unit bound it under, where it had it
        # (MinF for Min of Extended, Hypot_ for Hypot of three), so that bytecode compiled with it still loads;
        # else the name, then NAME$2, NAME$3 ... in a fixed order (oldest space first)
        old = {}
        for sname, imp, types in legacy.load(self.lib.cfile + '.pas'):
            old.setdefault(tuple(types), []).append((sname.upper(), imp))
        for name, gs in ordinal.items():
            gs.sort(key=lambda g: (first(g), str(g.key)))
            used = set()
            for g in gs:
                types = tuple(t for _, _, t in g.key[2][3])
                g.import_name = None
                for sname, imp in old.get(types, []):
                    if sname == name or (sname[:-1] == name and sname[-1] in 'FS_DAB'):
                        if imp.upper() not in used:
                            g.import_name = imp
                            used.add(imp.upper())
                            break
            k = 1
            for g in gs:
                if g.import_name is None:
                    while (name if k == 1 else '%s$%d' % (name, k)) in used:
                        k += 1
                    g.import_name = name if k == 1 else '%s$%d' % (name, k)
                    used.add(g.import_name)
                g.overloaded = len(gs) > 1
        for g in self.groups:
            k = g.key[0]
            if k == 'C':
                self.const(g)
            elif k == 'R':
                self.routine(g)
            elif k == 'T':
                for t, sset, d in g.variants:
                    if d.kind in ('enum', 'set', 'subrange', 'alias', 'strong', 'array'):
                        self.need(d.name, None)

    def const(self, g):
        for t, sset, d in g.variants:
            if d.type is not None:
                self.lose('const ' + d.name, 'a typed constant is not imported yet')
                continue
            cls = merge.const_class(d.value)
            v = d.value.strip()
            # an expression the host's compiler evaluates (NaN = 0.0 / 0.0, MaxExtended = MaxDouble) goes
            # through AddConstant's overload of its type, as a literal does; a set or a record does not
            if v.startswith(('[', '(')) and not re.match(r'\(\s*-?[\d.]', v) or re.search(r'\w\s*\(', v) and \
                    not re.match(r'(?i)(low|high|ord|sizeof|chr)\s*\(', v):
                self.lose('const ' + d.name, 'a constant of a set, record or call is not imported yet: ' + v)
                continue
            self.items.append(('C', d.name, cls, sset))

    def routine(self, g):
        for t, sset, d in g.variants:
            what = pasread.render_routine(d)
            if d.get('generic') or d.rkind not in ('function', 'procedure') or \
                    any(x in d.dirs for x in ('internproc', 'internconst', 'compilerproc')):
                self.lose(what, 'no routine a script can call')
                continue
            bad = None
            for p in d.params:
                if p.type is None:
                    bad = 'an untyped parameter: ' + p.name
                    break
                if p.get('attr'):
                    bad = 'a [ref] parameter: ' + p.name
                    break
            if bad is None:
                for x in [p.type for p in d.params] + ([d.result] if d.result else []):
                    if not isinstance(x, str):
                        bad = 'an inline type'
                        break
                    for n in names_in(x):
                        if not self.need(n, sset):
                            bad = 'a type not imported: ' + n
                            break
                    if bad:
                        break
            if bad:
                self.lose(what, bad)
                continue
            self.items.append(('F', d, sset, g.import_name, g.overloaded))

    # ------------------------------------------------------------------ the declaration a script sees

    def default(self, text):
        t = text.strip()
        if re.fullmatch(r'[A-Za-z_]\w*', t):
            g = self.const_groups().get(t.upper())
            if g is not None and len(g.variants) == 1 and g.variants[0][2].type is None:
                return self.default(g.variants[0][2].value)
        return t

    def const_groups(self):
        if not hasattr(self, '_consts'):
            self._consts = {g.key[1]: g for g in self.groups if g.key[0] == 'C'}
        return self._consts

    def ps_decl(self, d, overloaded):
        ps = []
        for p in d.params:
            s = (p.mode + ' ' if p.mode else '') + p.name + ': ' + (bare(p.type) if re.fullmatch(r'[\w.]+', p.type)
                                                                  else p.type)
            if p.default is not None:
                s += ' = ' + self.default(p.default)
            ps.append(s)
        s = '%s %s' % (d.rkind, d.name)
        if ps:
            s += '(' + '; '.join(ps) + ')'
        if d.result is not None:
            s += ': ' + bare(d.result)
        s += ';'
        if overloaded:
            s += ' overload;'
        return s

    @staticmethod
    def native_type(d):
        """the procedural type of d's own signature, for the typed constant that binds it"""
        ps = []
        for p in d.params:
            ps.append((p.mode + ' ' if p.mode else '') + p.name + ': ' + p.type)
        s = d.rkind
        if ps:
            s += '(' + '; '.join(ps) + ')'
        if d.result is not None:
            s += ': ' + d.result
        cc = [x for x in d.dirs if x in pasread.CALLCONV]
        if cc:
            s += '; ' + cc[0]
        return s, (cc[0] if cc else 'register')

    # ------------------------------------------------------------------ acceptance

    def accept(self):
        """run every candidate through psaccept; drop what PascalScript refuses"""
        build_accept()
        cmds, refs = [], []
        for name, decl, sset, flags, foreign, uni in self.types:
            if flags.get('scoped') or flags.get('minenum', 1) != 1:
                cmds.append('# a scoped or sized enum')
            cmds.append('T %s|%s' % (name, decl))
            refs.append(('T', name, decl))
        for it in self.items:
            if it[0] == 'F':
                cmds.append('F %s|%s' % (self.ps_decl(it[1], it[4]), it[3]))
                refs.append(it)
            else:
                refs.append(None)
                cmds.append('# const %s' % it[1])
        p = os.path.join(spaces.HERE, 'loss', self.lib.unit + '.cmd')
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(c for c in cmds) + '\n')
        subprocess.run([ACCEPT, p], check=True, timeout=300)
        out = open(p[:-4] + '.out', encoding='utf-8').read().splitlines()
        res = [x for x in out if not x.startswith('#')]
        cmd_real = [c for c in cmds if not c.startswith('#')]
        assert len(res) == len(cmd_real), (len(res), len(cmd_real))
        verdict = dict(zip(range(len(cmd_real)), res))
        keep_types, keep_items = [], []
        i = 0
        for t in self.types:
            if verdict[i] == 'OK':
                keep_types.append(t)
            else:
                self.lose('type ' + t[0], 'PascalScript refuses ' + t[1])
            i += 1
        for it in self.items:
            if it[0] == 'F':
                if verdict[i] == 'OK':
                    keep_items.append(it)
                else:
                    self.lose(pasread.render_routine(it[1]), 'PascalScript refuses ' + self.ps_decl(it[1], it[4]))
                i += 1
            else:
                keep_items.append(it)
        self.types, self.items = keep_types, keep_items

    # ------------------------------------------------------------------ the units

    def uses(self):
        """the units the binding constants need: the library's unit and those its interface uses, each with
        the spaces it is used in"""
        have = {}
        for sn, u in self.units.items():
            for n in [self.lib.unit] + [spaces.short(x) for x in u.uses]:
                have.setdefault(n.lower(), [n, set()])[1].add(sn)
        out = []
        for key, (n, sset) in have.items():
            if key in ('system', 'sysinit'):
                continue
            out.append((n, sset))
        return out

    def uses_lines(self):
        lines = ['uses']
        first = True
        for n, sset in self.uses():
            o, c = merge.directives(sset, self.universe)
            lines.append('  %s%s%s%s' % (o, '' if first else ', ', n, c))
            first = False
        lines[-1] += ';'
        return lines

    def guarded(self, out, sset, uni, body, ind='  '):
        o, c = merge.directives(sset, uni)
        if o:
            out.append(ind + o)
        out.extend(ind + b for b in body)
        if c:
            out.append(ind + c)

    def write(self):
        lib = self.lib
        head = ['{ generated by Generator/emit.py from the interfaces of Delphi 7 to 13.2 and FPC 3.2.2 (api/merged/%s.api);'
                % lib.unit, '  do not edit: change the generator and run it again }']
        c = head + ['unit %s;' % lib.cfile, '', '{$I PascalScript.inc}', '', 'interface', '', 'uses',
                    '  uPSCompiler, uPSUtils;', '', 'procedure %s(S: TPSPascalCompiler);' % lib.centry, '',
                    'implementation', '', 'uses', '  ' + ', '.join(lib.uses) + ';', '',
                    'procedure %s(S: TPSPascalCompiler);' % lib.centry, 'begin']
        consts = [it for it in self.items if it[0] == 'C']
        if consts:
            c.append("  if S.GetConstant('%s') <> nil then" % consts[0][1])
            c.append('    Exit;')
        for name, decl, sset, flags, foreign, uni in self.types:
            body = []
            if flags.get('scoped'):
                body.append('S.ScopedEnums := True;')
            if flags.get('minenum', 1) != 1:
                body.append('S.MinEnumSize := %d;' % flags['minenum'])
            line = "S.AddTypeS('%s', '%s');" % (name, decl.replace("'", "''"))
            if foreign:
                line = "if S.FindType('%s') = nil then %s" % (name, line)
            body.append(line)
            if flags.get('scoped'):
                body.append('S.ScopedEnums := False;')
            if flags.get('minenum', 1) != 1:
                body.append('S.MinEnumSize := 1;')
            self.guarded(c, sset, self.universe, body)
        for it in self.items:
            if it[0] == 'C':
                _, name, cls, sset = it
                if cls == 'bool':
                    body = ["S.AddConstantN('%s', 'Boolean').Value.tu8 := Ord(%s);" % (name, name)]
                else:
                    body = ["S.AddConstant('%s', %s);" % (name, name)]
                self.guarded(c, sset, self.universe, body)
            else:
                _, d, sset, imp, ov = it
                body = ["S.AddDelphiFunction('%s').ImportName := '%s';" % (self.ps_decl(d, ov).replace("'", "''"),
                                                                         imp)]
                self.guarded(c, sset, self.universe, body)
        c += ['end;', '', 'end.', '']

        r = head + ['unit %s;' % lib.rfile, '', '{$I PascalScript.inc}', '', 'interface', '', 'uses',
                    '  uPSRuntime, uPSUtils;', '', 'procedure %s(S: TPSExec);' % lib.rentry, '',
                    'implementation', ''] + self.uses_lines() + [
                    '', '{ one typed constant per overload: it binds that overload and no other }', '']
        reg = []
        n = 0
        for it in self.items:
            if it[0] != 'F':
                continue
            _, d, sset, imp, ov = it
            n += 1
            pt, cc = self.native_type(d)
            fix = FIXES.get((lib.unit, d.name.upper(), tuple(merge.norm(p.type) for p in d.params)))
            if fix:
                where, body, why = fix
                head = pt.replace(d.rkind, '%s B%d' % (d.rkind, n), 1)
                self.guarded(r, sset, self.universe, [
                    '{ %s: there a bridge to the Extended form }' % why, '{$IF %s}' % where,
                    '%s; %s' % (head, body), '{$ELSE}', 'const B%d: %s = %s;' % (n, pt, d.name),
                    '{$IFEND}'], ind='')
            else:
                self.guarded(r, sset, self.universe, ['const B%d: %s = %s;' % (n, pt, d.name)], ind='')
            self.guarded(reg, sset, self.universe,
                         ["S.RegisterDelphiFunction(@B%d, '%s', cd%s);" % (n, imp, cc.capitalize())])
        r += ['', 'procedure %s(S: TPSExec);' % lib.rentry, 'begin'] + reg + ['end;', '', 'end.', '']

        for name, text in ((lib.cfile, c), (lib.rfile, r)):
            with open(os.path.join(ROOT, name + '.pas'), 'w', encoding='utf-8', newline='\r\n') as f:
                f.write('\n'.join(text))
        # what was imported, for the test generator (TestCases/tools/libsig.py): kind, guard, text, spaces
        lines = ['# %s: kind, guard, declaration, run time name, spaces; generated by emit.py' % lib.unit]
        for name, decl, sset, flags, foreign, uni in self.types:
            lines.append('T\t%s\t%s = %s\t\t%s' % (merge.guard(sset, self.universe) or '', name, decl,
                                                    ','.join(sorted(sset))))
        for it in self.items:
            if it[0] == 'C':
                lines.append('C\t%s\t%s: %s\t\t%s' % (merge.guard(it[3], self.universe) or '', it[1], it[2],
                                                       ','.join(sorted(it[3]))))
            else:
                _, d, sset, imp, ov = it
                lines.append('F\t%s\t%s\t%s\t%s' % (merge.guard(sset, self.universe) or '', self.ps_decl(d, ov),
                                                     imp, ','.join(sorted(sset))))
        os.makedirs(os.path.join(spaces.HERE, 'emitted'), exist_ok=True)
        with open(os.path.join(spaces.HERE, 'emitted', lib.unit + '.txt'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines) + '\n')
        with open(os.path.join(spaces.HERE, 'loss', lib.unit + '.txt'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('# what of %s is not imported, and why\n' % lib.unit)
            for what, why in sorted(set(self.loss)):
                f.write('%s\n    %s\n' % (what, why))
        return len([i for i in self.items if i[0] == 'F']), len(self.types), len(self.loss)


def build_accept():
    """pshost/psaccept.exe, built with Delphi 13.2 Win32 where it is missing or older than the compiler's source"""
    src = os.path.join(ROOT, 'uPSCompiler.pas')
    if os.path.isfile(ACCEPT) and os.path.getmtime(ACCEPT) > os.path.getmtime(src):
        return
    import tempfile
    lib = 'C:/Delphi/13.2/lib/win32/release'
    d = tempfile.mkdtemp(prefix='psaccept_')
    subprocess.run(['C:/Delphi/13.2/bin/dcc32.exe', '-B', '-Q', '-DPS_NATIVESTRINGS',
                    '-NSSystem.Win;Winapi;System;Vcl;Data', '-I%s;%s' % (ROOT, lib), '-U%s;%s' % (ROOT, lib),
                    '-R' + lib, '-E' + os.path.dirname(ACCEPT), '-N' + d, 'psaccept.dpr'],
                   cwd=os.path.dirname(ACCEPT), check=True, capture_output=True)


def main(names):
    for n in names:
        e = Emitter(LIBS[n])
        e.collect()
        e.accept()
        f, t, l = e.write()
        print('%-10s %4d routines, %3d types, %4d left out (loss/%s.txt)' % (n, f, t, l, n))


if __name__ == '__main__':
    main(sys.argv[1:] or list(LIBS))
