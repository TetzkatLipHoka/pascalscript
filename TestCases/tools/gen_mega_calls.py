"""Generates the call matrix of MegaSuite: every way between script and native code.

usage: python TestCases/tools/gen_mega_calls.py [--bare | --collect <dir>]

Writes TestCases/Mega/MegaCallTypes.pas (the types: System.Rtti finds a result type by name, and only in a unit),
TestCases/Mega/sec_calls_gen*.inc (the tests), MegaCallHosts*.pas and MegaCallForms.pas (the native routines they call),
calls_units.inc (which names those units for MegaCalls.pas) and TestCases/Mega/calls_known.inc, which are checked in, so
building the suite needs no Python.

Free Pascal Win64 links about 8192 routines with unwind data in one object and then loses an $unwind$ symbol
("Undefined symbol" at link time, another routine with every change). The matrix has some 19500, so the routines that
need nothing of sec_calls.inc are in units of their own: the free functions in HOST_UNIT-sized ones, the class of the
method forms in one (some 6500 routines; past 8192 it has to be split into a class and its parent).

Every test registers one host routine. The host reports each parameter it got through MegaSink and writes known values
to its var and out parameters and its result, which the script reports in turn. The expected text comes from this file
and from nowhere else: it states what each parameter is, so a parameter that does not arrive shows by name.

What fails where is measured: gen_mega_calls_known.txt holds, per test, the configurations it fails on and those it has
to be left out of, because it brings the program down there. WHY below gives each failure its reason, and a failure no
rule explains stops the generator. To measure again: generate with --bare (no test marked), run the suite on every
configuration under megarun with its output in <dir>/<configuration>/out.txt, the -dirty -leaks round in dirty.txt, then
--collect <dir>, which writes that file and generates.
"""
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
MEGA = os.path.join(ROOT, 'TestCases', 'Mega')

CONVS = [('reg', 'register', 'cdRegister'), ('pas', 'pascal', 'cdPascal'), ('cde', 'cdecl', 'cdCdecl'),
         ('std', 'stdcall', 'cdStdCall'), ('saf', 'safecall', 'cdSafeCall')]
CONV = {c[0]: c for c in CONVS}
ALLMODES = ('val', 'const', 'var', 'out', 'ret')


def pas_str(s):
    """A Pascal string expression, segments short enough for Delphi 7."""
    if s == '':
        return "''"
    parts = []
    cur = ''
    for ch in s:
        o = ord(ch)
        if o < 32 or o > 126:
            if cur:
                parts.append("'" + cur + "'")
                cur = ''
            parts.append(f'#{o}' if o < 256 else f'#${o:04X}')
        else:
            cur += "''" if ch == "'" else ch
            if len(cur) >= 180:
                parts.append("'" + cur + "'")
                cur = ''
    if cur:
        parts.append("'" + cur + "'")
    out = []
    line = ''
    for p in parts:
        if len(line) + len(p) > 200:
            out.append(line)
            line = ''
        line += (' + ' if line else '') + p
    out.append(line)
    return ' +\n    '.join(out)


def fold(values):
    """What MegaSink makes of reported values: no comma while nothing has been written."""
    out = ''
    for v in values:
        if out != '':
            out += ','
        out += v
    return out


class V:
    """One value of a type: statements that set it in a script and in Delphi, and what its show prints."""

    def __init__(self, sset, want, dset=None, show=None, dshow=None, lit=None):
        self.sset = sset
        self.want = want
        self.dset = dset if dset is not None else sset
        self.show = show
        self.dshow = dshow
        self.lit = lit


def lit(value, want=None):
    """A value any variable can be set to, in both languages alike."""
    s = str(value)
    return V('{x} := ' + s, want if want is not None else s, lit=s)


class Ty:
    def __init__(self, key, stype, dtype=None, show='RI({x})', dshow=None, vals=(), hooks=(), guard=None, modes=ALLMODES, sdecl='',
                 minor=False, dparam=None, sparam=None, forms=True, sdeclb=''):
        self.key = key
        self.stype = stype                   # as the script spells it
        self.dtype = dtype or stype          # as Delphi spells it
        self.show = show
        self.dshow = dshow or show
        self.vals = list(vals)
        self.hooks = list(hooks)             # what has to be registered for the script to know the type
        self.guard = guard if isinstance(guard, (list, tuple)) else ([guard] if guard else [])
        self.modes = modes
        self.sdecl = sdecl                   # script text in front of the variables
        self.minor = minor                   # an alias: only checked on a few paths
        self.dparam = dparam                 # the parameter's Delphi type where a type name does not do
        self.sparam = sparam
        self.forms = forms

    def s_show(self, x, v=None):
        t = (v.show if v is not None and v.show else self.show)
        return t.replace('{x}', x)

    def d_show(self, x, v=None):
        if v is not None and v.dshow:
            t = v.dshow
        elif v is not None and v.show:
            t = v.show
        else:
            t = self.dshow
        return t.replace('{x}', x)


# ---------------------------------------------------------------------------------------------------- the type hooks

HOOKS = {}     # name: (compile-time statements, run-time statements)
HOOK_ORDER = []


def hook(name, comp, run=''):
    if name not in HOOKS:
        HOOKS[name] = (comp, run)
        HOOK_ORDER.append(name)


UNIT_TYPES = []    # lines of the type section of MegaCallTypes
KEEP = []          # types System.Rtti has to find
UNIT_CODE = []     # lines of its implementation
UNIT_DECL = []


def add_type(name, sdecl, ddecl, keep=True, deps=()):
    """A type both sides know under one name."""
    hook(name, f"  S.AddTypeS({pas_str(name)}, {pas_str(sdecl)}).ExportName := True;")
    text = f'  {name} = {ddecl};'
    while len(text) > 150:
        cut = text.rindex(',', 0, 150) + 1
        UNIT_TYPES.append(text[:cut])
        text = '    ' + text[cut:].lstrip()
    UNIT_TYPES.append(text)
    if keep:
        KEEP.append(name)
    return [*deps, name]


def num_ty(key, stype, show, a, b, *edges, **kw):
    return Ty(key, stype, show=show, vals=[lit(a), lit(b)] + [lit(e) for e in edges], **kw)


TYPES = []


def define_types():
    t = TYPES
    # the integers
    t.append(num_ty('byte', 'Byte', 'RI({x})', 200, 77, 0, 255))
    t.append(num_ty('sint', 'ShortInt', 'RI({x})', -100, 77, -128, 127))
    t.append(num_ty('word', 'Word', 'RI({x})', 60000, 7777, 0, 65535))
    t.append(num_ty('smal', 'SmallInt', 'RI({x})', -30000, 7777, -32768, 32767))
    t.append(num_ty('card', 'Cardinal', 'RI({x})', 4000000000, 77777, 0, 4294967295))
    t.append(Ty('int', 'Integer', show='RI({x})', vals=[lit(-2000000000), lit(77777), lit(0), lit(2147483647), V('{x} := -2147483648', '-2147483648', dset='{x} := Low(Integer)')]))
    t.append(num_ty('i64', 'Int64', 'RI({x})', -5000000000, 7777777777, 0, 9223372036854775807))
    t.append(num_ty('u64', 'UInt64', 'RU({x})', 6000000000, 7777777777, 0))
    t.append(Ty('nint', 'NativeInt', vals=[lit(-2000000), lit(77777)], minor=True))
    t.append(Ty('nuin', 'NativeUInt', 'NativeUInt', vals=[lit(2000000), lit(77777)], minor=True))
    # a script's Pointer takes a number only through a cast and gives one only so, as Delphi's
    t.append(Ty('ptr', 'Pointer', 'Pointer', show='RI(NativeInt({x}))',
                vals=[V('{x} := Pointer(123456)', '123456'), V('{x} := Pointer(654321)', '654321'), V('{x} := nil', '0')]))
    # the reals: values a binary float holds exactly, or that tell a Double from a Single
    t.append(num_ty('sing', 'Single', 'RF({x})', 1.5, -2.25, 0, 0.125))
    t.append(num_ty('doub', 'Double', 'RF({x})', 3.14159265358979, -2.25, 0, '1E300'))
    t.append(num_ty('exte', 'Extended', 'RF({x})', 3.14159265358979, -2.25, 0, '1E300'))
    t.append(num_ty('curr', 'Currency', 'RF({x})', 12345.6789, -0.5, 0, 100000000.5))
    # the booleans
    bools = [V('{x} := True', 'T', lit='True'), V('{x} := False', 'F', lit='False')]
    t.append(Ty('bool', 'Boolean', show='RB({x})', vals=bools + [V('{x} := True', 'T')]))
    t.append(Ty('bbol', 'ByteBool', show='RB({x})', vals=bools))
    t.append(Ty('wbol', 'WordBool', show='RB({x})', vals=bools))
    t.append(Ty('lbol', 'LongBool', show='RB({x})', vals=bools))
    # the characters, reported by number: no code page in between
    t.append(Ty('char', 'Char', show='RI(Ord({x}))', vals=[lit("'A'", '65'), lit("'z'", '122'), lit('#0', '0')]))
    t.append(Ty('achr', 'AnsiChar', show='RI(Ord({x}))', vals=[lit("'B'", '66'), lit("'y'", '121'), lit('#200', '200')]))
    t.append(Ty('wchr', 'WideChar', show='RI(Ord({x}))', vals=[lit("'C'", '67'), lit("'x'", '120'), lit('#8364', '8364')]))
    # the strings: empty and with a quote are edges, 300 characters tell a long string from a short one
    long_a = 'x' * 300
    long_e = "'" + 'x' * 200 + "' + '" + 'x' * 100 + "'"
    t.append(Ty('str', 'string', show='RS({x})', vals=[lit("'alpha'", 'alpha'), lit("'beta'", 'beta'), lit("''", ''), lit("'it''s'", "it's"),
                                                         V('{x} := ' + long_e, long_a)]))
    t.append(Ty('astr', 'AnsiString', show='RA({x})', vals=[lit("'gamma'", 'a:gamma'), lit("'delta'", 'a:delta'), lit("''", 'a:')]))
    t.append(Ty('wstr', 'WideString', show='RW({x})', vals=[lit("'eps'", 'w:eps'), lit("'zeta'", 'w:zeta'), lit("''", 'w:')]))
    t.append(Ty('ustr', 'UnicodeString', 'tbtUnicodeString', show='RS({x})', dshow='RS(string({x}))',
                vals=[lit("'eta'", 'eta'), lit("'theta'", 'theta'), lit("''", '')]))
    t.append(Ty('tstr', 'tbtString', 'tbtString', show='RS({x})', dshow='RS(string({x}))', vals=[lit("'iota'", 'iota'), lit("'kappa'", 'kappa')], minor=True))
    t.append(Ty('nstr', 'NativeString', 'string', show='RS({x})', vals=[lit("'lam'", 'lam'), lit("'mu'", 'mu')], minor=True))
    t.append(Ty('rstr', 'RawByteString', 'AnsiString', show='RA({x})', vals=[lit("'nu'", 'a:nu'), lit("'xi'", 'a:xi')], minor=True))
    t.append(Ty('u8st', 'UTF8String', 'AnsiString', show='RA({x})', vals=[lit("'omi'", 'a:omi'), lit("'pi'", 'a:pi')], minor=True))
    # the P-Chars: the host's writes point at constants, the script's slot has to take a copy
    def pval(fn, text, want):
        return V("{x} := '" + text + "'", want, dset='{x} := ' + fn + "('" + text + "')", lit="'" + text + "'")

    t.append(Ty('pchr', 'PChar', show='RS({x})', dshow='RS(string({x}))', vals=[pval('CaPC', 'pone', 'pone'), pval('CaPC', 'ptwo', 'ptwo'), pval('CaPC', '', ''),
                                                                                 V("{x} := ''", '', dset='{x} := nil')]))
    t.append(Ty('pach', 'PAnsiChar', show='RA({x})', dshow='RA(AnsiString({x}))', vals=[pval('CaPA', 'qone', 'a:qone'), pval('CaPA', 'qtwo', 'a:qtwo'), pval('CaPA', '', 'a:'),
                                                                                        V("{x} := ''", 'a:', dset='{x} := nil')]))
    t.append(Ty('pwch', 'PWideChar', show='RW({x})', dshow='RW(WideString({x}))', vals=[pval('CaPW', 'rone', 'w:rone'), pval('CaPW', 'rtwo', 'w:rtwo'), pval('CaPW', '', 'w:'),
                                                                                        V("{x} := ''", 'w:', dset='{x} := nil')]))
    # Variant
    t.append(Ty('vari', 'Variant', show='RS({x})', dshow='RS(VarToStr({x}))', vals=[lit(123, '123'), lit("'vbeta'", 'vbeta'), lit("'vstr'", 'vstr')]))
    # enumerations of 1 and 2 bytes
    deps = add_type('TCaEn3', '(ca3a, ca3b, ca3c)', '(ca3a, ca3b, ca3c)')
    t.append(Ty('en1', 'TCaEn3', show='RI(Ord({x}))', vals=[lit('ca3b', '1'), lit('ca3c', '2'), lit('ca3a', '0')], hooks=deps))
    names = ', '.join(f'ca300_{i}' for i in range(300))
    deps = add_type('TCaEn300', '(' + names + ')', '(' + names + ')')
    t.append(Ty('en2', 'TCaEn300', show='RI(Ord({x}))', vals=[lit('ca300_299', '299'), lit('ca300_256', '256'), lit('ca300_0', '0')], hooks=deps))
    # the sets of each size the two sides treat differently
    for size in (1, 2, 3, 4, 5, 6, 7, 8, 16, 32):
        n = size * 8
        p = f'ca{n}_'
        en = f'TCaE{n}'
        names = ', '.join(p + str(i) for i in range(n))
        d1 = add_type(en, '(' + names + ')', '(' + names + ')')
        d2 = add_type(f'TCaS{size}', f'set of {en}', f'set of {en}')
        # low bytes and high bytes: a set cut short, or read past its end, shows in the last member
        members = [0, 1, n - 2, n - 1]
        show = '; '.join(f'RB({p}{m} in {{x}})' for m in members)
        a = V(f'{{x}} := [{p}0, {p}{n - 1}]', 'T,F,F,T')
        b = V(f'{{x}} := [{p}1, {p}{n - 2}]', 'F,T,T,F')
        e = V('{x} := []', 'F,F,F,F')
        t.append(Ty(f's{size}', f'TCaS{size}', show=show, vals=[a, b, e], hooks=d1 + d2))


FIELD = {
    'b': ('Byte', 'RI({x})', None, lambda j, w: str((11 if w else 41) + j), lambda j, w: str((11 if w else 41) + j)),
    'w': ('Word', 'RI({x})', None, lambda j, w: str((1100 if w else 4100) + j), lambda j, w: str((1100 if w else 4100) + j)),
    'i': ('Integer', 'RI({x})', None, lambda j, w: str((110000 if w else 410000) + j), lambda j, w: str((110000 if w else 410000) + j)),
    'd': ('Double', 'RF({x})', None, lambda j, w: str((1.5 if w else 4.25) + j), lambda j, w: str((1.5 if w else 4.25) + j)),
    'f': ('Single', 'RF({x})', None, lambda j, w: str((2.5 if w else 5.25) + j), lambda j, w: str((2.5 if w else 5.25) + j)),
    's': ('string', 'RS({x})', None, lambda j, w: f"'{'sa' if w else 'sb'}{j}'", lambda j, w: f"{'sa' if w else 'sb'}{j}"),
    'a': ('AnsiString', 'RA({x})', None, lambda j, w: f"'{'ta' if w else 'tb'}{j}'", lambda j, w: f"a:{'ta' if w else 'tb'}{j}"),
    'W': ('WideString', 'RW({x})', None, lambda j, w: f"'{'ua' if w else 'ub'}{j}'", lambda j, w: f"w:{'ua' if w else 'ub'}{j}"),
    'v': ('Variant', 'RS({x})', 'RS(VarToStr({x}))', lambda j, w: f"'{'va' if w else 'vb'}{j}'", lambda j, w: f"{'va' if w else 'vb'}{j}"),
    't': ('tbtString', 'RS({x})', 'RS(string({x}))', lambda j, w: f"'{'ka' if w else 'kb'}{j}'", lambda j, w: f"{'ka' if w else 'kb'}{j}"),
    'p': ('PChar', 'RS({x})', 'RS(string({x}))', lambda j, w: f"'{'pa' if w else 'pb'}{j}'", lambda j, w: f"{'pa' if w else 'pb'}{j}", 'CaPC'),
    'q': ('PAnsiChar', 'RA({x})', 'RA(AnsiString({x}))', lambda j, w: f"'{'qa' if w else 'qb'}{j}'", lambda j, w: f"a:{'qa' if w else 'qb'}{j}", 'CaPA'),
    'r': ('PWideChar', 'RW({x})', 'RW(WideString({x}))', lambda j, w: f"'{'ra' if w else 'rb'}{j}'", lambda j, w: f"w:{'ra' if w else 'rb'}{j}", 'CaPW'),
}


def composite(key, name, sdecl, ddecl, accessors, deps=()):
    """A record or static array: accessors are (path, field kind)."""
    d = add_type(name, sdecl, ddecl, deps=deps)
    show = '; '.join(FIELD[k][1].replace('{x}', '{x}' + path) for path, k in accessors)
    dshow = '; '.join((FIELD[k][2] or FIELD[k][1]).replace('{x}', '{x}' + path) for path, k in accessors)

    def val(which):
        sets = []
        dsets = []
        wants = []
        for j, (path, k) in enumerate(accessors):
            v = FIELD[k][3](j, which)
            sets.append('{x}' + path + ' := ' + v)
            dsets.append('{x}' + path + ' := ' + (FIELD[k][5] + '(' + v + ')' if len(FIELD[k]) > 5 else v))
            wants.append(FIELD[k][4](j, which))
        return V('; '.join(sets), ','.join(wants), dset='; '.join(dsets))

    return Ty(key, name, show=show, dshow=dshow, vals=[val(True), val(False)], hooks=d)


def define_composites():
    t = TYPES
    records = [('r1', 'b'), ('r2', 'bb'), ('r3', 'bbb'), ('r4', 'bbbb'), ('r4w', 'ww'), ('r4i', 'i'), ('r5', 'ib'), ('r6', 'iw'), ('r7', 'ibw'),
               ('r8', 'ii'), ('r9', 'iib'), ('r12', 'iii'), ('r16', 'iiii'), ('r32', 'iiiiiiii'), ('rf4', 'f'), ('rd8', 'd'), ('rd16', 'dd'), ('rfd', 'fd'),
               # with managed fields
               ('rms', 's'), ('rmsb', 'sb'), ('rmbs', 'bs'), ('rmsi', 'si'), ('rmsss', 'sss'), ('rmsiii', 'siii'), ('rma', 'a'), ('rmw', 'W'), ('rmv', 'v'),
               # P-Chars: a var parameter borrows their ownership, a result copies them
               ('rp', 'p'), ('rq', 'q'), ('rr', 'r'), ('rpi', 'pi'),
               # aligned on both sides, as Delphi lays out a record that is not packed: gaps inside and at the end
               ('rab', 'bi'), ('rabd', 'bd'), ('raib', 'ib'), ('rawb', 'wb'), ('rabs', 'bs')]
    for key, kinds in records:
        accessors = [(f'.f{i}', k) for i, k in enumerate(kinds)]
        fields_s = ' '.join(f'f{i}: {FIELD[k][0]};' for i, k in enumerate(kinds))
        name = 'TCaRc' + key
        rec = 'record' if key in ALIGNED else 'packed record'
        t.append(composite(key, name, f'{rec} {fields_s} end', f'{rec} {fields_s} end', accessors))
    arrays = [('a1', 'b', 1), ('a2', 'b', 2), ('a3', 'b', 3), ('a4', 'b', 4), ('a5', 'b', 5), ('a8', 'b', 8), ('a16', 'b', 16), ('aw2', 'w', 2),
              ('ai1', 'i', 1), ('ai2', 'i', 2), ('ai4', 'i', 4), ('ad1', 'd', 1), ('af1', 'f', 1),
              ('ams1', 's', 1), ('ams2', 's', 2), ('ama1', 'a', 1), ('amv1', 'v', 1), ('ap2', 'p', 2), ('aq2', 'q', 2), ('ar2', 'r', 2)]
    for key, k, n in arrays:
        accessors = [(f'[{i}]', k) for i in range(n)]
        d = f'array[0..{n - 1}] of {FIELD[k][0]}'
        t.append(composite(key, 'TCaAr' + key, d, d, accessors))
        if key == 'amv1':
            t[-1].guard = ['!CA_NOVARSTATIC']     # E2158 missing @FinalizeArray for a local static array of Variant
    # a record holding a record and an array, as the field-wise copy and the borrow walk them
    inner = 'TCaRcr5'
    rdeps = [x for x in next(y for y in t if y.key == 'r5').hooks]
    d = f'packed record n: {inner}; x: Byte; end'
    hook_deps = rdeps
    t.append(composite('rnest', 'TCaRnest', d, f'packed record n: {inner}; x: Byte; end', [('.n.f0', 'i'), ('.n.f1', 'b'), ('.x', 'b')], deps=hook_deps))
    d = 'packed record b: Byte; a: TCaAra3; p: TCaArap2; end'
    adeps = next(y for y in t if y.key == 'a3').hooks + next(y for y in t if y.key == 'ap2').hooks
    d2 = 'packed record b: Byte; a: TCaAra3; p: TCaArap2; end'
    t.append(composite('rarr', 'TCaRarr', d, d2, [('.b', 'b'), ('.a[0]', 'b'), ('.a[1]', 'b'), ('.a[2]', 'b'), ('.p[0]', 'p'), ('.p[1]', 'p')], deps=adeps))
    # dynamic arrays
    dyn = [('di', 'i'), ('db', 'b'), ('dw', 'w'), ('dd', 'd'), ('df', 'f'), ('ds', 's'), ('da', 'a'), ('dv', 'v'), ('dwd', 'W'), ('dt', 't')]
    for key, k in dyn:
        name = 'TCaDy' + key
        ddecl = f'array of {FIELD[k][0]}'
        deps = add_type(name, ddecl, ddecl)
        show = 'RI(Length({x})); ' + FIELD[k][1].replace('{x}', '{x}[0]') + '; ' + FIELD[k][1].replace('{x}', '{x}[1]')
        dshow = 'RI(Length({x})); ' + (FIELD[k][2] or FIELD[k][1]).replace('{x}', '{x}[0]') + '; ' + (FIELD[k][2] or FIELD[k][1]).replace('{x}', '{x}[1]')

        def val(which):
            return V('SetLength({x}, 2); {x}[0] := ' + FIELD[k][3](0, which) + '; {x}[1] := ' + FIELD[k][3](1, which),
                     '2,' + FIELD[k][4](0, which) + ',' + FIELD[k][4](1, which))

        empty = V('SetLength({x}, 0)', '0', show='RI(Length({x}))', dshow='RI(Length({x}))')
        t.append(Ty(key, name, show=show, dshow=dshow, vals=[val(True), val(False), empty], hooks=deps))
    # a dynamic array of records
    inner = next(y for y in t if y.key == 'r5')
    deps = add_type('TCaDyr', 'array of TCaRcr5', 'array of TCaRcr5', deps=inner.hooks)
    t.append(Ty('dr', 'TCaDyr', show='RI(Length({x})); RI({x}[1].f0); RI({x}[1].f1)',
                vals=[V('SetLength({x}, 2); {x}[1].f0 := 123456; {x}[1].f1 := 7', '2,123456,7'),
                      V('SetLength({x}, 2); {x}[1].f0 := 654321; {x}[1].f1 := 8', '2,654321,8'),
                      V('SetLength({x}, 0)', '0', show='RI(Length({x}))')],
                hooks=deps))
    # an object
    hook('TObject', '  SIRegisterTObject(S);', '  RIRegisterTObject(CaImp(E));')
    hook('TCaEvN', "  S.AddTypeS('TCaEvN', 'procedure(a: Integer)');\n  S.AddDelphiFunction('function CaEvA: TCaEvN');\n  S.AddDelphiFunction('function CaEvB: TCaEvN');",
         "  E.RegisterDelphiFunction(@CaEvA, 'CaEvA', cdRegister);\n  E.RegisterDelphiFunction(@CaEvB, 'CaEvB', cdRegister);")
    hook('TCaTiny', "  with S.AddClassN(S.FindClass('TObject'), 'TCaTiny') do\n  begin\n    RegisterProperty('OnA', 'TCaEvN', iptR);\n    RegisterProperty('OnB', 'TCaEvN', iptR);\n  end;\n  S.AddDelphiFunction('function CaTinyA: TCaTiny');\n  S.AddDelphiFunction('function CaTinyB: TCaTiny');\n  S.AddDelphiFunction('function CaTagOf(o: TCaTiny): Integer');",
         "  CaImp(E).Add(TCaTiny);\n  E.RegisterDelphiFunction(@CaTinyA, 'CaTinyA', cdRegister);\n  E.RegisterDelphiFunction(@CaTinyB, 'CaTinyB', cdRegister);\n  E.RegisterDelphiFunction(@CaTagOf, 'CaTagOf', cdRegister);")
    t.append(Ty('obj', 'TCaTiny', show='RI(CaTagOf({x}))', vals=[lit('CaTinyA()', '1001'), lit('CaTinyB()', '1002'), V('{x} := nil', '-1')],
                hooks=['TObject', 'TCaEvN', 'TCaTiny']))
    # an interface
    hook('ICaTiny', "  S.AddInterface(S.FindInterface('IUnknown'), CaGuidTiny, 'ICaTiny');\n  S.AddDelphiFunction('function CaMakeI(v: Integer): ICaTiny');\n  S.AddDelphiFunction('function CaVOf(i: ICaTiny): Integer');",
         "  CaImp(E);\n  E.RegisterDelphiFunction(@CaMakeI, 'CaMakeI', cdRegister);\n  E.RegisterDelphiFunction(@CaVOf, 'CaVOf', cdRegister);")
    t.append(Ty('intf', 'ICaTiny', show='RI(CaVOf({x}))', vals=[lit('CaMakeI(2001)', '2001'), lit('CaMakeI(2002)', '2002'), V('{x} := nil', '-1')],
                hooks=['ICaTiny']))
    deps = add_type('TCaDyI', 'array of ICaTiny', 'array of ICaTiny', deps=['ICaTiny'])
    t.append(Ty('dint', 'TCaDyI', show='RI(Length({x})); RI(CaVOf({x}[0])); RI(CaVOf({x}[1]))',
                vals=[V('SetLength({x}, 2); {x}[0] := CaMakeI(3001); {x}[1] := CaMakeI(3002)', '2,3001,3002'), V('SetLength({x}, 2); {x}[0] := CaMakeI(3003); {x}[1] := CaMakeI(3004)', '2,3003,3004'),
                    V('SetLength({x}, 0)', '0', show='RI(Length({x}))')], hooks=deps))
    # a method held by native code, and one made from a script routine
    tiny = ['TObject', 'TCaEvN', 'TCaTiny']
    t.append(Ty('metn', 'TCaEvN', show='{x}(7)', vals=[V('{x} := CaTinyA().OnA', '1007', dset='{x} := CaEvA()'), V('{x} := CaTinyB().OnB', '2007', dset='{x} := CaEvB()')], hooks=tiny))
    hook('hostobj', "  S.AddClassN(S.FindClass('TObject'), 'TCaBase');\n  S.AddClassN(S.FindClass('TCaBase'), 'TCaObj').RegisterMethod('function Tag2: Integer');\n  S.AddDelphiFunction('function CaHost: TCaObj');",
         "  CaImp(E).Add(GCaBaseClass);\n  CaImp(E).Add(GCaClass).RegisterMethod(GCaTag2, 'Tag2');\n  E.RegisterDelphiFunction(@CaHostFn, 'CaHost', cdRegister);")
    t.append(Ty('mets', 'TCaEvN', show='{x}(7)', vals=[V('{x} := @SEv', '3007'), V('{x} := CaTinyB().OnB', '2007', dset='{x} := CaEvB()')], hooks=tiny,
                sdecl='procedure SEv(a: Integer); begin RI(a + 3000); end;', guard='CA_HANDLER'))


# --------------------------------------------------------------------------------------------- signatures to Pascal

class Param:
    def __init__(self, ty, mode, vin=None, vout=None, literal=False, sname=None):
        self.ty = ty
        self.mode = mode
        self.vin = vin if vin is not None else ty.vals[0]
        self.vout = vout if vout is not None else (ty.vals[1] if len(ty.vals) > 1 else None)
        self.literal = literal


class Sig:
    def __init__(self, params, ret=None, retval=None):
        self.params = params
        self.ret = ret
        self.retval = retval if retval is not None else (ret.vals[1] if ret else None)

    def tys(self):
        r = [p.ty for p in self.params]
        if self.ret:
            r.append(self.ret)
        return r

    def param_text(self, delphi):
        out = []
        for i, p in enumerate(self.params):
            m = {'val': '', 'const': 'const ', 'var': 'var ', 'out': 'out '}[p.mode]
            if delphi:
                out.append(f'{m}a{i}: {p.ty.dparam or p.ty.dtype}')
            else:
                out.append(f'{m}a{i}: {p.ty.sparam or p.ty.stype}')
        return '; '.join(out)

    def header(self, name, delphi, kind=None):
        """function NAME(params): R"""
        pt = self.param_text(delphi)
        pt = f'({pt})' if pt else ''
        if self.ret:
            r = self.ret.dtype if delphi else self.ret.stype
            return f'{kind or "function"} {name}{pt}: {r}'
        return f'{kind or "procedure"} {name}{pt}'

    def native_body(self, indent='  '):
        """The host: reports what came in, writes what goes out."""
        out = []
        for i, p in enumerate(self.params):
            if p.mode != 'out':
                out.append(indent + p.ty.d_show(f'a{i}', p.vin) + ';')
        for i, p in enumerate(self.params):
            if p.mode in ('var', 'out'):
                out.append(indent + p.vout.dset.replace('{x}', f'a{i}') + ';')
        if self.ret:
            out.append(indent + self.retval.dset.replace('{x}', 'Result') + ';')
        return out

    def in_want(self):
        return [p.vin.want for p in self.params if p.mode != 'out']

    def out_want(self):
        w = [p.vout.want for p in self.params if p.mode in ('var', 'out')]
        if self.ret:
            w.append(self.retval.want)
        return w

    def want(self):
        return fold(self.in_want() + self.out_want())

    def script_call(self, call):
        """The script: sets its variables, calls, reports what came back."""
        decl = []
        pre = []
        args = []
        post = []
        seen = set()
        for ty in self.tys():
            if ty.sdecl and ty.sdecl not in seen:
                seen.add(ty.sdecl)
                decl.append(ty.sdecl)
        for i, p in enumerate(self.params):
            if p.literal:
                args.append(p.vin.lit)
                continue
            decl.append(f'var v{i}: {p.ty.stype};')
            if p.mode != 'out':
                pre.append(p.vin.sset.replace('{x}', f'v{i}') + ';')
            args.append(f'v{i}')
            if p.mode in ('var', 'out'):
                post.append(p.ty.s_show(f'v{i}', p.vout) + ';')
        a = '(' + ', '.join(args) + ')' if args else ''
        if self.ret:
            decl.append(f'var r: {self.ret.stype};')
            stmt = f'r := {call}{a};' if a else f'r := {call}();'
            post.append(self.ret.s_show('r', self.retval) + ';')
        else:
            stmt = f'{call}{a};'
        return ' '.join(decl), ' '.join(pre), stmt, ' '.join(post)

    def script_src(self, call='H', extra_decl='', extra_pre=''):
        d, pre, stmt, post = self.script_call(call)
        return f'{d} {extra_decl} begin {extra_pre} {pre} {stmt} {post} end.'.strip()


def int_param(i):
    return Param(TY['int'], 'val', vin=lit(101 + i), literal=True)


TY = {}
GROUPS = {}


def group_of(tys, extra=()):
    names = []
    for h in list(extra) + [h for ty in tys for h in ty.hooks]:
        if h not in names:
            names.append(h)
    key = tuple(sorted(names, key=HOOK_ORDER.index))
    if key not in GROUPS:
        GROUPS[key] = len(GROUPS) + 1
    return GROUPS[key]


HOSTS = []        # the free functions: (interface lines, implementation lines) of each
HOST_UNIT = 5000  # free functions in one unit at most, well below the 8192 routines of Free Pascal Win64


class Out:
    """A generated include: the hosts that need sec_calls.inc, then the tests in batches."""

    n = 0   # the names of the hosts are numbered over all files

    def __init__(self, name):
        self.name = name
        self.decl = []
        self.hosts = []
        self.tests = []
        self.pre = []
        self.post = []

    def guarded(self, lines, guard):
        for g in guard:
            d = '{$IFNDEF ' + g[1:] + '}' if g.startswith('!') else '{$IFDEF ' + g + '}'
            lines = [d] + lines + ['{$ENDIF}']
        return lines

    def test(self, lines, guard=(), known=None):
        call = []
        skip = None
        if known:
            marks, skip, quiet = known
            if quiet:
                call.append('{$IFDEF ' + quiet + '}CaQ;{$ENDIF}')
            for sym, why in marks:
                call.append('{$IFDEF ' + sym + f'}}CaK(CaW{why});' + '{$ENDIF}')
        text = call + lines
        if skip:
            text = ['{$IFNDEF ' + skip + '}'] + text + ['{$ENDIF}']
        self.tests.append(self.guarded(text, guard))

    def write(self):
        # Free Pascal Win64 links about 8192 routines with unwind data in one object (see the head): these save the
        # routines an implicit finally part would add
        out = ['{ GENERATED by TestCases/tools/gen_mega_calls.py, do not edit. }', '{$IFDEF FPC}{$IMPLICITEXCEPTIONS OFF}{$ENDIF}']
        out.extend(self.decl)
        out.extend(self.hosts)
        batches = []
        for g in range(0, max(len(self.tests), 1), 40):
            p = f'CaB_{self.name}_{g}'
            batches.append(p)
            out.append(f'procedure {p};')
            out.append('begin')
            for t in self.tests[g:g + 40]:
                out.extend(t)
            out.append('end;')
        out.append(f'procedure Sec_calls_{self.name};')
        out.append('begin')
        out.append("  Section('calls');")
        out.extend(self.pre)
        out.extend(f'  {b};' for b in batches)
        out.extend(self.post)
        out.append('end;')
        out.append('{$IFDEF FPC}{$IMPLICITEXCEPTIONS ON}{$ENDIF}')
        with open(os.path.join(MEGA, f'sec_calls_{self.name}.inc'), 'w', encoding='ascii', newline='\n') as f:
            f.write('\n'.join(out) + '\n')


# ------------------------------------------------------------------------------------- what is known to fail, and why

TAGS = ['D7', 'D2009'] + [f'{v}-{b}' for v in ('10', '10.1', '10.2', '10.3', '10.4', '11.3', '12.3', '13.2') for b in ('32', '64')] + ['12.3c-32', '12.3c-64', 'fpc32', 'fpc64', 'lx64']
RTTI = {t for t in TAGS if t[0].isdigit() and 'c' not in t}
RTTI32 = {t for t in RTTI if t.endswith('32')}
RTTI64 = {t for t in RTTI if t.endswith('64')}
CL32D = {'D7', 'D2009', '12.3c-32'}
CL64D = {'12.3c-64'}
FPC32, FPC64, LX64 = {'fpc32'}, {'fpc64'}, {'lx64'}   # lx64: Free Pascal on Linux x86_64
ANY = set(TAGS)
KNOWN_FILE = os.path.join(HERE, 'gen_mega_calls_known.txt')
MEASURED = {}   # test: (the configurations it fails on, those it has to be left out of, those it is left out of in the round for leaks and dirty memory)
EMITTED = set()
SYMBOLS = {}    # frozenset of tags: number
REASONS = {}    # reason: number
SEEN_UNEXPLAINED = []

ALIGNED = ('rab', 'rabd', 'raib', 'rawb', 'rabs')
ALLREC = ('r1|r2|r3|r4|r4w|r4i|rf4|r5|r6|r7|r8|r9|r12|r16|r32|rd8|rd16|rfd|rnest|rarr|rpi|rms|rma|rmw|rp|rq|rr|rmsb|rmbs|rmsi|rmsss|rmsiii|rmv|rab|rabd|raib|rawb|rabs|'
          'a1|a2|a3|a4|a5|a8|a16|aw2|ai1|ai2|ai4|ad1|af1|ams1|ams2|ama1|amv1|ap2|aq2|ar2')
PCH = 'pchr|pach|pwch|rp|rq|rr|rpi|rarr|ap2|aq2|ar2'
MGD_B = 'rmsb|rmbs|rmsi|rmsss|rmsiii|rmv|rabs|ams2|amv1'
UNM_B = 'r5|r6|r7|r8|r9|r12|r16|r32|rd8|rd16|rfd|rnest|rarr|rpi|rab|rabd|raib|a5|a8|a16|ai2|ai4|ad1|ap2|aq2|ar2'
UNICODE_D = RTTI | {'D2009', '12.3c-32', '12.3c-64'}
CLASSIC = CL32D | CL64D | FPC32 | FPC64 | LX64
REGFORM = r'(?:^(?:free|dm|cm)\.reg\.|^(?:method|virtual|dynamic|abstract|mixm|rndm)\.|^iface\..*\.reg$)'


def in_mode(types, modes='val|const'):
    return rf'\.(?:{types})\.(?:{modes})(?:\.|$)'


W_INTF = 'BUG: IntfCallProc ignores what InnerfuseCall answers: an interface method the call layer refuses is not called, and the script is not told'
W_METHVAR = 'BUG: no call layer takes a var or out parameter of a method type: refused with erCouldNotCallProc'
W_METHRES = 'BUG: x86.inc and x64.inc return no method pointer: refused with erCouldNotCallProc, only InvokeCall.inc does'
W_MANAGED = 'BUG: IsManagedType does not know btAnsiString: a record or static array with an AnsiString of pointer size is expected in a register'
W_REGSTAT = 'BUG: x86.inc, cdRegister: a static array result of 1, 2 or 4 bytes comes in a register, the call passes a result pointer'
W_REGREC = 'BUG: x86.inc, cdRegister: a record result is judged by size alone, but one of 3 bytes and a managed one of 4 go through a result pointer'
W_PRES = 'BUG: a P-Char in a record or static array result stays the routine pointer in a slot that owns its text, or is read as a managed string'
W_PEV = 'BUG: a P-Char native code passes to a script routine, or finds in a parameter of it, is taken for a managed string'
W_POPEN = 'BUG: a var open array of P-Chars skips PSBorrowPCharOwnership: what the routine writes stays its pointer in a slot that owns its text'
W_OPENCH = 'BUG: a var parameter array of Char or PChar is declared as array of WideChar or PWideChar, and refuses a variable array of Char or PChar'
W_RTTI = ('BUG: InvokeCall.inc passes every record and static array as a pointer: one the routine takes by value (1 to 4 bytes, Win64 1, 2, 4, and every size under cdecl, stdcall, '
          'safecall) reads the pointer as its data')
W_ROPEN = 'BUG: InvokeCall.inc has no arm for an open array of AnsiString: refused with erCouldNotCallProc'
W_MGD = 'LIMIT: a managed record above 4 bytes goes as a pointer, also under cdecl, stdcall, safecall, where only a const parameter takes one'
W_NIL = 'LIMIT: the compiler refuses nil as an element of an array of const, Delphi takes it'
W_BOOL = 'LIMIT: a Boolean is a byte at run time: an array of const gets it as an integer, Delphi as vtBoolean'
W_STATV = 'LIMIT: the compiler refuses a static array for a var open array parameter, Delphi takes it'
W_SAFEF = 'LIMIT: System.Rtti.Invoke of Delphi 10 to 10.4 for Win32 loses a real result under safecall: erMathError'
W_RTTIST = 'LIMIT: System.Rtti.Invoke of Delphi 10 to 10.3 expects a managed static array of pointer size in a register'
W_PUB = 'BUG: ClassCallProcProperty has no arm for btCurrency, btAnsiString and btPAnsiChar: refused with erCouldNotCallProc'
W_PUBU64 = 'LIMIT: Free Pascal names a UInt64 property QWord, a type the script does not know: the property is not exposed'
W_D7I = 'LIMIT: on Delphi 7 and 2009 the interface stub of a cdecl or stdcall method with a managed result of 4 bytes adjusts the wrong slot: a native call crashes as well'
W_DUP = 'BUG: AddDelphiFunction under AllowDuplicateRegister False refuses no duplicate: FindProc with AllowReg False answers InvalidVal for a registered routine'
W_WITHI = 'LIMIT: the compiler refuses an interface in a with statement, Delphi takes it'
W_TSTR = 'BUG: an open array parameter of tbtString is declared as array of string, and a variable array of tbtString, which the compiler lets through, stops at run time with erTypeMismatch'
W_RTTIRES = 'LIMIT: InvokeCall.inc finds a record or static array result type by name through System.Rtti: a type without export name, or not in a unit, refuses the call with erCouldNotCallProc'
W_P64 = 'LIMIT: on Win64 x64.inc and System.Rtti.Invoke take at most 64 parameters: an exception, no call'
W_NOTV = 'BUG: RegisterVirtualMethod of a routine not in the VMT stores nil, the index of the first virtual method: the wrong method is called, no error'

WHY = [  # (regex on the test name, the configurations it speaks of, reason): the first that matches
    (r'^form\.virtual\.notvirtual$', ANY, W_NOTV),
    (r'^register\.dup$', ANY, W_DUP),
    (r'^access\.with\.intf$', ANY, W_WITHI),
    (r'^open\.\w+\.tstr\.', UNICODE_D, W_TSTR),
    (r'^rtti\.result\.interface$', RTTI, W_INTF),
    (r'^rtti\.result\.', RTTI, W_RTTIRES),
    (r'^many\.', CL64D | FPC64 | RTTI64, W_P64),
    (r'^iface\.(rms|rma|ams1)\.ret\.(cde|std)$', {'D7', 'D2009'}, W_D7I),
    (r'^form\.rtti\.pansi\.write$|^published\.(astr|curr)$', ANY, W_PUB),
    (r'^published\.u64$', FPC32 | FPC64 | LX64, W_PUBU64),
    (r'^keep\.open\.var$|^open\.\w+\.(pchr|pach|pwch)\.var', UNICODE_D, W_OPENCH),
    (r'^open\.\w+\.char\.var', UNICODE_D, W_OPENCH),
    (r'^keep\.open\.var$|^open\.\w+\.(pchr|pach|pwch)\.var', ANY, W_POPEN),
    (r'^keep\.(record|array)\.result$', ANY, W_PRES),
    (r'^open\.\w+\.static\.var', ANY, W_STATV),
    (r'^aoc\.\w+\.nil$', ANY, W_NIL),
    (r'^aoc\.\w+\.bool$', ANY, W_BOOL),
    (r'^open\.\w+\.astr\.', RTTI, W_ROPEN),
    # the routine pointer an event gets or gives
    (r'^(event|named|rnde|mixe)\.(' + PCH + r')\.', ANY, W_PEV),
    (r'^iface\.(metn|mets)\.(var|out)\.', ANY, W_INTF),
    (r'^iface\.(metn|mets)\.ret\.', CLASSIC, W_INTF),
    (r'^prop\.\w+\.(metn|mets)$', ANY, W_METHVAR),
    (r'\.(metn|mets)\.(var|out)(\.|$)', ANY, W_METHVAR),
    (r'\.(metn|mets)\.ret(\.|$)', CLASSIC, W_METHRES),
    # results
    (r'^(event|named)\.(rma|ama1)\.ret', ANY, W_MANAGED),
    (r'\.(' + PCH + r')\.(edge\d\.)?ret(\.|$)', ANY, W_PRES),
    (r'\.(rma|ama1)\.ret(\.|$)', UNICODE_D & CLASSIC, W_MANAGED),
    ('(?=' + REGFORM + r').*\.(a1|a2|a4|af1|ai1|aw2)\.ret(\.|$)', CL32D | FPC32, W_REGSTAT),
    ('(?=' + REGFORM + r').*\.(r3|rms|rmw|rma)\.ret(\.|$)', CL32D | FPC32, W_REGREC),
    (r'\.(ams1|ams2|ama1|amv1)\.ret(\.|$)', RTTI, W_RTTIST),
    (r'\.(sing|doub|exte|curr)\.(edge\d\.)?ret(\.|$)', RTTI32, W_SAFEF),
    (r'^mix\w*\.saf\.|^rnd\.saf\.|^dm\.saf|^cm\.saf|\.saf$', RTTI32, W_SAFEF),
    # by value and const
    (in_mode(MGD_B, 'val'), RTTI32, W_MGD),
    (in_mode(ALLREC, 'val|const|lit'), RTTI, W_RTTI),
    (r'^prop\.\w+\.(' + ALLREC + r')$', RTTI, W_RTTI),
    (in_mode(MGD_B, 'val'), CL32D, W_MGD),
]


def tag_symbol(tags):
    key = frozenset(tags)
    if key not in SYMBOLS:
        SYMBOLS[key] = len(SYMBOLS) + 1
    return f'CA_S{SYMBOLS[key]}'


def reason_of(name, tag):
    for rx, where, why in WHY:
        if tag in where and re.search(rx, name):
            return why
    SEEN_UNEXPLAINED.append((name, tag))
    return 'UNEXPLAINED'


# Known failures that write through a wrong pointer or leave the stack wrong: measured to bring the program down on some
# compilers, by chance not on others. They are left out wherever they fail, or a plain run could end in them.
HAZARD = [(r'\.(r3|a3)\.(val|const)(\.|$)|^prop\.\w+\.(r3|a3)$', RTTI32),
          (r'\.(rmsb|rmbs|rmsi|rmsss|rmsiii|rmv|rabs)\.val(\.|$)', RTTI32 | CL32D | FPC32),
          (r'\.(r5|r6|r7|r8|r9|r12|r16|r32|rd8|rd16|rfd|rnest|rpi|rarr|rab|rabd|raib)\.const(\.|$)', RTTI32 | CL32D | FPC32),
          (r'\.(r3|rms|rma|rmw|a1|a2|a4|af1|ai1|aw2|ama1|ams1)\.ret\.p\d', CL32D | FPC32),
          (r'^(event|named)\.(rma|ama1)\.ret', ANY)]


def known_of(name):
    """What goes in front of a test: [(symbol, number of its reason)], and the symbol of where it is left out."""
    EMITTED.add(name)
    fails, skips, quiet = MEASURED.get(name, ((), (), ()))
    for rx, where in HAZARD:
        hit = set(fails) & where
        if hit and re.search(rx, name):
            fails = set(fails) - hit
            skips = set(skips) | hit
    by = {}
    for tag in fails:
        by.setdefault(reason_of(name, tag), set()).add(tag)
    r = []
    for why, tags in sorted(by.items()):
        if why not in REASONS:
            REASONS[why] = len(REASONS) + 1
        r.append((tag_symbol(tags), REASONS[why]))
    return r, (tag_symbol(skips) if skips else None), (tag_symbol(quiet) if quiet else None)


def read_known():
    if not os.path.exists(KNOWN_FILE):
        return
    for line in open(KNOWN_FILE, encoding='ascii'):
        p = line.rstrip('\n').split('\t')
        if len(p) == 4:
            MEASURED[p[0]] = tuple(set(x for x in c.split(',') if x) for c in p[1:])


def collect(d):
    """Reads the logs. out.txt and out2.txt are two rounds of a bare build: what fails in both is known, what fails in one
    or brings the program down is left out on that configuration. dirty.txt is the -dirty -leaks round of a marked build,
    which leaves out what is known: what fails or leaks there is left out of that round."""
    res = {}
    for tag in TAGS:
        for fn in ('out.txt', 'out2.txt', 'dirty.txt'):
            path = os.path.join(d, tag, fn)
            if not os.path.exists(path):
                if fn == 'out.txt':
                    print('no run:', tag)
                continue
            for line in open(path, encoding='latin1', errors='replace'):
                m = re.match(r'(FAIL|LEAK|XFAIL): calls\.(\S+)\s*(.*)', line)
                if m:
                    verdict = m.group(1)
                    if 'no verdict' in m.group(3) or 'the program ended' in m.group(3):
                        verdict = 'CRASH'
                    elif verdict == 'XFAIL':
                        continue
                    res.setdefault(m.group(2), {}).setdefault(tag, set()).add((fn, verdict))
    out = []
    for name in sorted(res):
        fails = set()
        skips = set()
        quiet = set()
        for tag, seen in res[name].items():
            if any(f == 'dirty.txt' for f, _ in seen):
                quiet.add(tag)
            seen = {x for x in seen if x[0] != 'dirty.txt'}
            if not seen:
                continue
            verdicts = {v for _, v in seen}
            files = {f for f, v in seen if v == 'FAIL'}
            rounds = {'out.txt', 'out2.txt'} if os.path.exists(os.path.join(d, tag, 'out2.txt')) else {'out.txt'}
            if 'CRASH' in verdicts or 'LEAK' in verdicts or files != rounds:
                skips.add(tag)
            else:
                fails.add(tag)
        out.append(f'{name}\t{",".join(sorted(fails))}\t{",".join(sorted(skips))}\t{",".join(sorted(quiet))}')
    with open(KNOWN_FILE, 'w', encoding='ascii', newline='\n') as f:
        f.write('\n'.join(out) + '\n')
    print(len(out), 'tests with a finding')


def write_known(hand):
    """calls_known.inc: which configuration is in which set, the reasons, and what the hand-written tests look up."""
    lines = ['{ GENERATED by TestCases/tools/gen_mega_calls.py from gen_mega_calls_known.txt, do not edit. }']
    hand_known = []
    for name in sorted(hand):
        r, skip, quiet = known_of(name)
        hand_known.append((name, r, skip, quiet))
    for tags, n in sorted(SYMBOLS.items(), key=lambda kv: kv[1]):
        cond = ' or '.join('Defined(CA_C_' + re.sub(r'\W', '_', t) + ')' for t in sorted(tags))
        while len(cond) > 200:
            cut = cond.rindex(' or ', 0, 200)
            lines.append('{$IF ' + cond[:cut] + '}' + f'{{$DEFINE CA_S{n}}}' + '{$IFEND}')
            cond = cond[cut + 4:]
        lines.append('{$IF ' + cond + '}' + f'{{$DEFINE CA_S{n}}}' + '{$IFEND}')
    lines.append('const')
    if not REASONS:
        lines.append("  CaW0 = '';")
    for why, n in sorted(REASONS.items(), key=lambda kv: kv[1]):
        lines.append(f'  CaW{n} = {pas_str(why)};')
    lines += ['', 'var', "  GCaKnown: string = '';", '  GCaQuiet: Boolean = False;', '  GCaQuietOut: Boolean = False;', '', 'procedure CaK(const Why: string);', 'begin', '  GCaKnown := Why;', 'end;', '',
              'procedure CaQ;', 'begin', '  GCaQuietOut := True;', 'end;', '',
              '{ a hand-written test: marked as known, or left out }', 'function CaHandKnown(const Name: string): Boolean;', 'begin', '  Result := False;']
    for name, r, skip, quiet in hand_known:
        if quiet:
            lines += ['{$IFDEF ' + quiet + '}', f'  if Name = {pas_str(name)} then CaQ;', '{$ENDIF}']
        for sym, why in r:
            lines += ['{$IFDEF ' + sym + '}', f'  if Name = {pas_str(name)} then CaK(CaW{why});', '{$ENDIF}']
        if skip:
            lines += ['{$IFDEF ' + skip + '}', f'  if Name = {pas_str(name)} then Result := True;', '{$ENDIF}']
    lines += ['end;']
    with open(os.path.join(MEGA, 'calls_known.inc'), 'w', encoding='ascii', newline='\n') as f:
        f.write('\n'.join(lines) + '\n')


# ---------------------------------------------------------------------------------------------- the free functions

def conv_guard(sig, conv):
    """What a compiler cannot declare at all under a convention."""
    g = []
    if conv == 'cde':
        for p in sig.params:
            # Free Pascal takes a cdecl open array as C varargs: no High, no element access
            if p.ty.dtype.startswith('array of') and p.ty.dparam is None:
                g.append('!FPC')
        # Free Pascal i386 stops with internal error 200109227 on a cdecl result of 3, 5, 6 or 7 bytes
        if sig.ret is not None and sig.ret.key in ('r3', 'a3', 'r5', 'r6', 'r7', 'a5', 'rnest'):
            g.append('!CA_FPC32')
    # Free Pascal outside Windows declares no safecall routine with an open array: varargs or an illegal expression
    if conv == 'saf' and any(p.ty.dtype.startswith('array of') for p in sig.params):
        g.append('!CA_FPCUNIX')
    return g


def emit_free(out, name, sig, conv, guard=()):
    c = CONV[conv]
    Out.n += 1
    h = f'CaF{Out.n}'
    g = list(guard)
    for ty in sig.tys():
        g.extend(x for x in ty.guard if x not in g)
    g.extend(x for x in conv_guard(sig, conv) if x not in g)
    lines = [f'{sig.header(h, True)}; {c[1]};', 'begin'] + sig.native_body() + ['end;']
    HOSTS.append((out.guarded(lines[:1], g), out.guarded(lines, g)))
    n = group_of(sig.tys())
    out.test([f'  CaGo({pas_str(name)}, {n}, cfFree,', f'    {pas_str(sig.header("H", False))},', f'    @{h}, {c[2]},',
              f'    {pas_str(sig.script_src())},', f'    {pas_str(sig.want())});'], g, known_of(name))


def sig_of(ty, mode, k=0):
    """The type at position k behind k integers, one integer behind it."""
    params = [int_param(i) for i in range(k)]
    if mode != 'ret':
        params.append(Param(ty, mode))
    if k:
        params.append(int_param(50))
    return Sig(params, ty if mode == 'ret' else None)


def free_matrix(out):
    for ty in TYPES:
        convs = ['reg', 'std'] if ty.minor else [c[0] for c in CONVS]
        for conv in convs:
            for mode in ty.modes:
                emit_free(out, f'free.{conv}.{ty.key}.{mode}', sig_of(ty, mode), conv)
            # behind the registers
            if not ty.minor:
                for k in (1, 2, 3, 4, 6):
                    if 'val' in ty.modes:
                        emit_free(out, f'free.{conv}.{ty.key}.val.p{k}', sig_of(ty, 'val', k), conv)
                    if 'ret' in ty.modes and k in (2, 3, 4):
                        emit_free(out, f'free.{conv}.{ty.key}.ret.p{k}', sig_of(ty, 'ret', k), conv)
        # the edges of a type, by value and back
        for j, v in enumerate(ty.vals[2:]):
            if 'val' in ty.modes:
                emit_free(out, f'free.reg.{ty.key}.edge{j}.val', Sig([Param(ty, 'val', vin=v)]), 'reg')
            if 'var' in ty.modes:
                emit_free(out, f'free.reg.{ty.key}.edge{j}.var', Sig([Param(ty, 'var', vin=v, vout=v)]), 'reg')
            if 'ret' in ty.modes:
                emit_free(out, f'free.std.{ty.key}.edge{j}.ret', Sig([], ty, v), 'std')
        # a literal as the argument
        v = ty.vals[0]
        if v.lit is not None and 'val' in ty.modes:
            emit_free(out, f'free.reg.{ty.key}.lit', Sig([Param(ty, 'val', literal=True)]), 'reg')
            emit_free(out, f'free.std.{ty.key}.lit', Sig([Param(ty, 'const', literal=True)]), 'std')


# ---------------------------------------------------------------------------------------- open arrays, array of const

OPEN_ELEMS = ['byte', 'sint', 'word', 'smal', 'card', 'int', 'i64', 'u64', 'sing', 'doub', 'exte', 'bool', 'char', 'achr', 'wchr',
              'str', 'astr', 'wstr', 'ustr', 'tstr', 'pchr', 'pach', 'pwch', 'vari', 'en1', 'r5', 'r8', 'rms', 'rmsi', 'obj']


def open_ty(e):
    """An open array of element type e: two elements, each with its own value."""
    a, b = e.vals[0], e.vals[1]

    def setter(u, w):
        return 'SetLength({x}, 2); ' + u.sset.replace('{x}', '{x}[0]') + '; ' + w.sset.replace('{x}', '{x}[1]')

    def dsetter(u, w):
        return u.dset.replace('{x}', '{x}[0]') + '; ' + w.dset.replace('{x}', '{x}[1]')

    show = 'RI(High({x})); ' + e.show.replace('{x}', '{x}[0]') + '; ' + e.show.replace('{x}', '{x}[1]')
    dshow = 'RI(Integer(High({x}))); ' + e.dshow.replace('{x}', '{x}[0]') + '; ' + e.dshow.replace('{x}', '{x}[1]')
    va = V(setter(a, b), fold(['1', a.want, b.want]), dset=dsetter(a, b))
    vb = V(setter(b, a), fold(['1', b.want, a.want]), dset=dsetter(b, a))
    return Ty('o' + e.key, 'array of ' + e.stype, 'array of ' + e.dtype, show=show, dshow=dshow, vals=[va, vb], hooks=e.hooks, guard=e.guard,
              modes=('val', 'const', 'var'))


def open_matrix(out):
    for key in OPEN_ELEMS:
        e = TY[key]
        o = open_ty(e)
        for conv, _, _ in CONVS:
            for mode in o.modes:
                emit_free(out, f'open.{conv}.{key}.{mode}', Sig([Param(o, mode)]), conv)
            for k in (1, 2, 3, 4):
                emit_free(out, f'open.{conv}.{key}.val.p{k}', sig_of(o, 'val', k), conv)
                if key in ('int', 'str'):
                    emit_free(out, f'open.{conv}.{key}.var.p{k}', sig_of(o, 'var', k), conv)
            # with a result beside it, in its register or on the stack
            emit_free(out, f'open.{conv}.{key}.ret', Sig([Param(o, 'val')], TY['int']), conv)
            emit_free(out, f'open.{conv}.{key}.rets', Sig([Param(o, 'val')], TY['str']), conv)
        # no element: a nil pointer and a high bound of -1
        empty = V('SetLength({x}, 0)', '-1', dset='', show='RI(High({x}))', dshow='RI(Integer(High({x})))')
        emit_free(out, f'open.reg.{key}.empty', Sig([Param(o, 'val', vin=empty)]), 'reg')
        emit_free(out, f'open.std.{key}.empty', Sig([Param(o, 'const', vin=empty)]), 'std')
        # the array constructor as the argument
        ea, eb = e.vals[0], e.vals[1]
        if ea.lit is not None and eb.lit is not None:
            ctor = V('', o.vals[0].want, lit=f'[{ea.lit}, {eb.lit}]')
            emit_free(out, f'open.reg.{key}.ctor', Sig([Param(o, 'val', vin=ctor, literal=True)]), 'reg')
            emit_free(out, f'open.std.{key}.ctor', Sig([Param(o, 'const', vin=ctor, literal=True)]), 'std')
            none = V('', '-1', lit='[]', show='RI(High({x}))', dshow='RI(Integer(High({x})))')
            emit_free(out, f'open.cde.{key}.none', Sig([Param(o, 'val', vin=none, literal=True)]), 'cde')


def open_many(out):
    """Two open arrays of a type and one of another in one call: each has a buffer of its own."""
    i, st = open_ty(TY['int']), open_ty(TY['str'])
    for conv, _, _ in CONVS:
        emit_free(out, f'open.{conv}.many', Sig([Param(i, 'val'), Param(i, 'const'), Param(st, 'val')]), conv)
        emit_free(out, f'open.{conv}.many.var', Sig([Param(i, 'var'), Param(st, 'var')]), conv)
        nil_el = aoc_ty()
        two = Sig([Param(nil_el, 'val', vin=V('', '0,i:1', lit='[1]'), literal=True), Param(nil_el, 'const', vin=V('', '1,i:2,i:3', lit='[2, 3]'), literal=True)])
        emit_free(out, f'aoc.{conv}.two', two, conv, ['!FPC'] if conv == 'cde' else [])


def many_params(out):
    """More parameters than any layer keeps room for by chance: 70, and 60, which all have room for."""
    sig = Sig([int_param(i) for i in range(70)])
    for conv, _, _ in CONVS:
        emit_free(out, f'many.{conv}.p70', sig, conv)
    sig = Sig([int_param(i) for i in range(60)])
    for conv, _, _ in CONVS:
        emit_free(out, f'many.{conv}.p60', sig, conv)
    sig = Sig([int_param(i) for i in range(70)], TY['str'])
    for conv in ('reg', 'std'):
        emit_free(out, f'many.{conv}.p70.rets', sig, conv)


def open_static(out):
    """An open array parameter fed from a static array variable: the elements lie in place, the count comes from the type."""
    ai = TY['ai2']
    o = Ty('osta', 'TCaArai2', 'array of Integer', show='RI(High({x})); RI({x}[0]); RI({x}[1])', dshow='RI(Integer(High({x}))); RI({x}[0]); RI({x}[1])',
           vals=[V('{x}[0] := 5; {x}[1] := 6', '1,5,6'), V('{x}[0] := 7; {x}[1] := 8', '1,7,8')], hooks=ai.hooks, sparam='array of Integer', modes=('val', 'const', 'var'))
    for conv, _, _ in CONVS:
        for mode in o.modes:
            emit_free(out, f'open.{conv}.static.{mode}', Sig([Param(o, mode)]), conv)


# What Delphi itself makes of a variable of each type in an array of const, measured with dcc32 37.0: a Cardinal goes
# as vtInteger, its high values negative, a UInt64 as vtInt64, a Boolean as vtBoolean.
CONST_ELEMS = [('byte', 'i:200'), ('sint', 'i:-100'), ('word', 'i:60000'), ('smal', 'i:-30000'), ('card', 'i:-294967296'), ('int', 'i:-2000000000'),
               ('i64', 'j:-5000000000'), ('u64', 'j:6000000000'), ('sing', 'e:1.5'), ('doub', 'e:3.14159265358979'), ('exte', 'e:3.14159265358979'),
               ('curr', 'y:12345.6789'), ('bool', 'b:T'), ('achr', 'c:66'), ('wchr', 'C:67'), ('astr', 'a:gamma'),
               ('pach', 'p:qone'), ('pwch', 'q:rone'), ('vari', 'v:123'), ('obj', 'o:TCaTiny'), ('intf', 'n:set')]
# what differs with the width of a script string: (Unicode Delphi, the others)
CONST_ELEMS_WIDE = [('char', 'C:65', 'c:65'), ('str', 'u:alpha', 'a:alpha'), ('tstr', 'u:iota', 'a:iota'), ('pchr', 'q:pone', 'p:pone')]

def aoc_ty():
    return Ty('aoc', 'array of const', 'array of const', show='', dshow='CaShowVR({x})', vals=[V('', '')], modes=('val',), dparam='array of const')


def emit_aoc(out, name, conv, elems, want, guard=(), k=0, ret=None):
    """elems are (Ty, script expression): H([e0, e1])"""
    a = aoc_ty()
    a.hooks = [h for ty, _ in elems for h in ty.hooks]
    decl = []
    pre = []
    args = []
    for i, (ty, v) in enumerate(elems):
        if ty.sdecl:
            decl.append(ty.sdecl)
        decl.append(f'var e{i}: {ty.stype};')
        pre.append(v.sset.replace('{x}', f'e{i}') + ';')
        args.append(f'e{i}')
    av = V('', want, lit='[' + ', '.join(args) + ']')
    sig = Sig([int_param(i) for i in range(k)] + [Param(a, 'val', vin=av, literal=True)], ret)
    c = CONV[conv]
    Out.n += 1
    h = f'CaF{Out.n}'
    g = list(guard)
    for ty, _ in elems:
        g.extend(x for x in ty.guard if x not in g)
    lines = [f'{sig.header(h, True)}; {c[1]};', 'begin'] + sig.native_body() + ['end;']
    HOSTS.append((out.guarded(lines[:1], g), out.guarded(lines, g)))
    group = group_of([a] + [ty for ty, _ in elems])
    d, _, stmt, post = sig.script_call('H')
    src = ' '.join(decl) + ' ' + d + ' begin ' + ' '.join(pre) + ' ' + stmt + ' ' + post + ' end.'
    out.test([f'  CaGo({pas_str(name)}, {group}, cfFree,', f'    {pas_str(sig.header("H", False))},', f'    @{h}, {c[2]},',
              f'    {pas_str(src.strip())},', f'    {want_expr(sig.want())});'], g, known_of(name))


def want_expr(w):
    if isinstance(w, tuple):
        return '{$IFDEF UNICODE}' + pas_str(w[0]) + '{$ELSE}' + pas_str(w[1]) + '{$ENDIF}'
    return pas_str(w)


def aoc_matrix(out):
    guards = {'cde': ['!FPC'],     # Free Pascal takes a cdecl array of const only as external C varargs
              'saf': ['!CA_FPCUNIX']}  # and outside Windows a safecall one not at all
    for key, w in CONST_ELEMS:
        ty = TY[key]
        for conv, _, _ in CONVS:
            emit_aoc(out, f'aoc.{conv}.{key}', conv, [(ty, ty.vals[0])], '0,' + w, guards.get(conv, ()))
    for key, wu, wa in CONST_ELEMS_WIDE:
        ty = TY[key]
        for conv, _, _ in CONVS:
            for guard, w in (('UNICODE', wu), ('!UNICODE', wa)):
                emit_aoc(out, f'aoc.{conv}.{key}', conv, [(ty, ty.vals[0])], '0,' + w, list(guards.get(conv, ())) + [guard])
    for conv, _, _ in CONVS:
        ty = TY['ustr']
        emit_aoc(out, f'aoc.{conv}.ustr', conv, [(ty, ty.vals[0])], '0,u:eta', list(guards.get(conv, ())) + ['!VER150'])
        emit_aoc(out, f'aoc.{conv}.ustr', conv, [(ty, ty.vals[0])], '0,w:eta', ['VER150'])
        # a WideString element: one type with UnicodeString on Free Pascal outside Windows, which passes it as vtUnicodeString
        ty = TY['wstr']
        emit_aoc(out, f'aoc.{conv}.wstr', conv, [(ty, ty.vals[0])], '0,w:eps', list(guards.get(conv, ())) + ['!FPC_WIDESTRING_EQUAL_UNICODESTRING'])
        emit_aoc(out, f'aoc.{conv}.wstr', conv, [(ty, ty.vals[0])], '0,u:eps', list(guards.get(conv, ())) + ['FPC_WIDESTRING_EQUAL_UNICODESTRING'])
    # several, at each register position
    nil_el = aoc_ty()
    for conv in ('reg', 'std'):
        emit_free(out, f'aoc.{conv}.nil', Sig([Param(nil_el, 'val', vin=V('', '0,P:nil', lit='[nil]'), literal=True)]), conv)
    emit_free(out, 'aoc.reg.empty', Sig([Param(nil_el, 'val', vin=V('', '-1', lit='[]'), literal=True)]), 'reg')
    emit_free(out, 'aoc.std.empty', Sig([Param(nil_el, 'const', vin=V('', '-1', lit='[]'), literal=True)]), 'std')
    many = [(TY['int'], TY['int'].vals[0]), (TY['doub'], TY['doub'].vals[0]), (TY['astr'], TY['astr'].vals[0])]
    w = '2,i:-2000000000,e:3.14159265358979,a:gamma'
    for conv, _, _ in CONVS:
        for k in (1, 2, 3, 4):
            emit_aoc(out, f'aoc.{conv}.many.p{k}', conv, many, w, guards.get(conv, ()), k=k)
        emit_aoc(out, f'aoc.{conv}.many.ret', conv, many, w, guards.get(conv, ()), ret=TY['int'])
        emit_aoc(out, f'aoc.{conv}.many.rets', conv, many, w, guards.get(conv, ()), ret=TY['str'])


# a var array of const: a host changes the elements, the second call shows they went back (DestroyOpenArray)
CONST_VAR = [('byte', 'i:200', 'i:201'), ('sint', 'i:-100', 'i:-99'), ('word', 'i:60000', 'i:60001'), ('smal', 'i:-30000', 'i:-29999'), ('card', 'i:-294967296', 'i:-294967295'),
             ('int', 'i:-2000000000', 'i:-1999999999'), ('i64', 'j:-5000000000', 'j:-4999999999'), ('u64', 'j:6000000000', 'j:6000000001'), ('sing', 'e:1.5', 'e:2.5'),
             ('doub', 'e:3.14159265358979', 'e:4.14159265358979'), ('exte', 'e:3.14159265358979', 'e:4.14159265358979'), ('curr', 'y:12345.6789', 'y:12346.6789'),
             ('achr', 'c:66', 'c:113'), ('wchr', 'C:67', 'C:113'), ('astr', 'a:gamma', 'a:new'), ('pach', 'p:qone', 'p:new'), ('pwch', 'q:rone', 'q:new'),
             ('vari', 'v:123', 'v:123'), ('obj', 'o:TCaTiny', 'o:nil'), ('intf', 'n:set', 'n:set')]
CONST_VAR_WIDE = [('char', 'C:65', 'C:113', 'c:65', 'c:113'), ('str', 'u:alpha', 'u:new', 'a:alpha', 'a:new'), ('tstr', 'u:iota', 'u:new', 'a:iota', 'a:new'), ('pchr', 'q:pone', 'q:new', 'p:pone', 'p:new')]


def aoc_var_matrix(out):
    def emit(key, first, second, guard=()):
        ty = TY[key]
        v = ty.vals[0]
        group = group_of([ty])
        decl = (ty.sdecl + ' ' if ty.sdecl else '') + f'var e: {ty.stype}; a: array of ___Pointer;'
        src = f'{decl} begin {v.sset.replace("{x}", "e")}; a := [e]; H(a); H(a); end.'
        want = f'0,{first},0,{second}'
        for conv, proc, cc in (('reg', 'CaVarConst', 'cdRegister'), ('std', 'CaVarConstS', 'cdStdCall')):
            name = f'aocv.{conv}.{key}'
            out.test([f'  CaGo({pas_str(name)}, {group}, cfFree,', "    'procedure H(var a: array of const)',", f'    @{proc}, {cc},', f'    {pas_str(src)},', f'    {pas_str(want)});'],
                     list(ty.guard) + list(guard), known_of(name))

    for key, a, b in CONST_VAR:
        emit(key, a, b)
    for key, a, b, c, d in CONST_VAR_WIDE:
        emit(key, a, b, ['UNICODE'])
        emit(key, c, d, ['!UNICODE'])
    # ustr: a UnicodeString element, a WideString on Delphi 7
    emit('ustr', 'u:eta', 'u:new', ['!VER150'])
    emit('ustr', 'w:eta', 'w:new', ['VER150'])
    emit('wstr', 'w:eps', 'w:new', ['!FPC_WIDESTRING_EQUAL_UNICODESTRING'])
    emit('wstr', 'u:eps', 'u:new', ['FPC_WIDESTRING_EQUAL_UNICODESTRING'])


# ------------------------------------------------------------------------------------------------- the callee's forms

class Forms:
    """The class of the method forms and the interfaces: declared once, their methods as they come."""

    def __init__(self):
        self.base = []
        self.obj = []
        self.pub_priv = []
        self.pub = []
        self.decl = []
        self.bodies = []
        self.intfs = []


FORMS = Forms()


def method_kind(form, c):
    return {'method': ('M', ''), 'virtual': ('V', ' virtual;'), 'dynamic': ('D', ' dynamic;'), 'abstract': ('A', ' override;'), 'dmethod': ('X', f' {c};'),
            'cmethod': ('C', f' {c};')}[form]


def emit_method(out, form, name, sig, conv='reg'):
    """A method of TCaObj, in one of the ways it can be bound."""
    c = CONV[conv]
    Out.n += 1
    prefix, directive = method_kind(form, c[1])
    m = f'{prefix}{Out.n}'
    g = []
    for ty in sig.tys():
        g.extend(x for x in ty.guard if x not in g)
    g.extend(x for x in conv_guard(sig, conv) if x not in g)
    hd = sig.header(m, True)
    cls = 'class ' if form == 'cmethod' else ''
    if form == 'abstract':
        FORMS.base.extend(out.guarded([f'    {hd}; virtual; abstract;'], g))
    FORMS.obj.extend(out.guarded([f'    {cls}{hd};{directive}'], g))
    who = 'RN(ClassName);' if form == 'cmethod' else 'RI(Tag);'
    hd2 = sig.header('TCaObj.' + m, True)
    tail = f' {c[1]};' if form in ('dmethod', 'cmethod') else ''
    body = [f'{cls}{hd2};{tail}', 'begin', '  ' + who] + sig.native_body() + ['end;']
    FORMS.bodies.extend(out.guarded(body, g))
    group = group_of(sig.tys(), ['TObject', 'hostobj'])
    forms = {'method': 'cfMethod', 'virtual': 'cfVirtual', 'dynamic': 'cfMethod', 'abstract': 'cfAbstract', 'dmethod': 'cfDMethod', 'cmethod': 'cfCMethod'}
    if form in ('dmethod', 'cmethod'):
        src = sig.script_src()
        who_want = 'TCaObj' if form == 'cmethod' else '77'
    else:
        src = sig.script_src('o.H', 'var o: TCaObj;', 'o := CaHost();')
        who_want = '77'
    if form == 'abstract':
        src = src.replace('var o: TCaObj;', 'var o: TCaBase;')
    want = fold([who_want] + sig.in_want() + sig.out_want())
    out.test([f'  CaGo({pas_str(name)}, {group}, {forms[form]},', f'    {pas_str(sig.header("H", False))},', f'    @TCaObj.{m}, {c[2]},',
              f'    {pas_str(src)},', f'    {pas_str(want)});'], g, known_of(name))


def emit_ctor(out, form, name, sig):
    Out.n += 1
    m = f'K{Out.n}'
    g = []
    for ty in sig.tys():
        g.extend(x for x in ty.guard if x not in g)
    pt = sig.param_text(True)
    pt = f'({pt})' if pt else ''
    directive = ' virtual;' if form == 'vctor' else ''
    FORMS.obj.extend(out.guarded([f'    constructor {m}{pt};{directive}'], g))
    FORMS.bodies.extend(out.guarded([f'constructor TCaObj.{m}{pt};', 'begin', '  inherited Create;', '  Tag := 78;', '  RI(Tag);'] + sig.native_body() + ['end;'], g))
    group = group_of(sig.tys(), ['TObject', 'hostobj'])
    d, pre, stmt, post = sig.script_call('TCaObj.H')
    src = f'var o: TCaObj; {d} begin {pre} o := {stmt} {post} RI(o.Tag2); o.Free; end.'
    want = fold(['78'] + sig.in_want() + sig.out_want() + ['78'])
    decl = sig.header('H', False, kind='constructor')
    forms = {'ctor': 'cfCtor', 'vctor': 'cfVCtor'}
    out.test([f'  CaGo({pas_str(name)}, {group}, {forms[form]},', f'    {pas_str(decl)},', f'    @TCaObj.{m}, cdRegister,',
              f'    {pas_str(src)},', f'    {pas_str(want)});'], g, known_of(name))


def emit_iface(out, ty_name, sig):
    """One Delphi interface with the same method under each convention, one test for each."""
    Out.n += 1
    n = Out.n
    g = []
    for ty in sig.tys():
        g.extend(x for x in ty.guard if x not in g)
    g.extend(x for x in conv_guard(sig, 'cde') if x not in g)     # takes all conventions in one interface
    decls = []
    impl = []
    bodies = []
    for _, c, _ in CONVS:
        hd = sig.header('M_' + c, True)
        decls.append(f'    {hd}; {c};')
        impl.append(f'    {hd}; {c};')
        bodies += [f'{sig.header(f"TCaImpl{n}.M_" + c, True)}; {c};', 'begin', '  RI(Tag);'] + sig.native_body() + ['end;']
    text = [f'type', f'  ICaM{n} = interface(IUnknown)'] + decls + ['  end;', f'  TCaImpl{n} = class(TCaIBase, ICaM{n})', '  public'] + impl + ['  end;'] + bodies
    text += [f'function CaMk{n}: IUnknown;', 'var', f'  o: TCaImpl{n};', 'begin', f'  o := TCaImpl{n}.Create;', '  o.Tag := 79;', f'  Result := ICaM{n}(o);', 'end;']
    out.hosts.extend(out.guarded(text, g))
    group = group_of(sig.tys())
    src = sig.script_src('o.H', 'var o: ICaI;', 'o := CaI();')
    want = fold(['79'] + sig.in_want() + sig.out_want())
    for i, (conv, c, cd) in enumerate(CONVS):
        name = f'{ty_name}.{conv}'
        out.test([f'  CaGoI({pas_str(name)}, {group},', f'    {pas_str(sig.header("H", False))},', f'    {i}, CaMk{n}, {cd},',
                  f'    {pas_str(src)},', f'    {pas_str(want)});'], g, known_of(name))


FORM_TYPES = ['byte', 'word', 'int', 'i64', 'doub', 'sing', 'exte', 'curr', 'bool', 'char', 'achr', 'wchr', 'str', 'astr', 'wstr', 'ustr', 'pchr', 'pach', 'pwch', 'vari',
              'en1', 'en2', 's1', 's2', 's3', 's4', 's5', 's8', 's32', 'r1', 'r2', 'r3', 'r4i', 'r5', 'r8', 'r16', 'rd8', 'rf4', 'rms', 'rmsi', 'rma', 'a1', 'a4', 'a8', 'ams1', 'di', 'ds',
              'obj', 'intf', 'metn']
FEW_TYPES = ['int', 'doub', 'str', 'r1', 'r8', 'r16', 'rms', 's1', 's5', 'vari', 'obj', 'metn']


def forms_matrix(out):
    tys = [ty for ty in TYPES if not ty.minor]
    for ty in tys:
        modes = [m for m in ty.modes]
        for mode in modes:
            sig = sig_of(ty, mode)
            for conv, _, _ in CONVS:
                emit_method(out, 'dmethod', f'dm.{conv}.{ty.key}.{mode}', sig, conv)
                if ty.key in FEW_TYPES:
                    emit_method(out, 'cmethod', f'cm.{conv}.{ty.key}.{mode}', sig, conv)
            emit_method(out, 'method', f'method.{ty.key}.{mode}', sig)
            if ty.key in FEW_TYPES:
                emit_method(out, 'virtual', f'virtual.{ty.key}.{mode}', sig)
                emit_method(out, 'dynamic', f'dynamic.{ty.key}.{mode}', sig)
                emit_method(out, 'abstract', f'abstract.{ty.key}.{mode}', sig)
            if ty.key in FORM_TYPES:
                emit_iface(out, f'iface.{ty.key}.{mode}', sig)
            if mode != 'ret' and ty.key in FORM_TYPES:
                emit_ctor(out, 'ctor', f'ctor.{ty.key}.{mode}', Sig([Param(ty, mode)]))
            if mode != 'ret' and ty.key in FEW_TYPES:
                emit_ctor(out, 'vctor', f'vctor.{ty.key}.{mode}', Sig([Param(ty, mode)]))
        # behind Self in the registers
        for k in (1, 2, 3):
            if 'val' in ty.modes:
                emit_method(out, 'method', f'method.{ty.key}.val.p{k}', sig_of(ty, 'val', k))
                emit_method(out, 'dmethod', f'dm.std.{ty.key}.val.p{k}', sig_of(ty, 'val', k), 'std')
            if 'ret' in ty.modes:
                emit_method(out, 'method', f'method.{ty.key}.ret.p{k}', sig_of(ty, 'ret', k))
                emit_method(out, 'dmethod', f'dm.std.{ty.key}.ret.p{k}', sig_of(ty, 'ret', k), 'std')


def props_matrix(out):
    """A property through helpers: plain, indexed, default, with its name; through RTTI when published."""
    for ty in TYPES:
        if ty.minor or 'var' not in ty.modes or 'ret' not in ty.modes:
            continue
        for flavor, decl, idx_d, idx_s, idx_w, flags in (('plain', ty.stype, '', '', [], 0),
                                                         ('index', f'{ty.stype} Integer', '; i0: Integer', '[5]', ['5'], 0),
                                                         ('default', f'{ty.stype} Integer', '; i0: Integer', '[5]', ['5'], 1),
                                                         ('index2', f'{ty.stype} Integer string', '; i0: Integer; const i1: string', "[6, 'six']", ['6', 'six'], 0),
                                                         ('name', ty.stype, '; const PropName: string', '', ['H'], 2)):
            if flavor == 'index' and ty.key not in FORM_TYPES:
                continue
            if flavor in ('default', 'index2', 'name') and ty.key not in FEW_TYPES:
                continue
            Out.n += 1
            n = Out.n
            g = list(ty.guard)
            idx_show = []
            if idx_w and flavor != 'name':
                idx_show.append('  RI(i0);')
                if len(idx_w) == 2:
                    idx_show.append('  RS(i1);')
            if flavor == 'name':
                idx_show.append('  RS(PropName);')
            a, b = ty.vals[0], ty.vals[1]
            pr = f'procedure CaPR{n}(Self: TCaObj; var T: {ty.dtype}{idx_d});'
            pw = f'procedure CaPW{n}(Self: TCaObj; const T: {ty.dtype}{idx_d});'
            lines = [pr, 'begin', '  RI(Self.Tag);'] + idx_show + ['  ' + b.dset.replace('{x}', 'T') + ';', 'end;']
            lines += [pw, 'begin', '  RI(Self.Tag);'] + idx_show + ['  ' + ty.d_show('T', a) + ';', 'end;']
            FORMS.decl.extend(out.guarded([pr, pw], g))
            FORMS.bodies.extend(out.guarded(lines, g))
            group = group_of([ty], ['TObject', 'hostobj'])
            target = f'o{idx_s}' if flags == 1 else f'o.H{idx_s}'
            src = (f'{ty.sdecl} var o: TCaObj; v, r: {ty.stype}; begin o := CaHost(); {a.sset.replace("{x}", "v")}; {target} := v; '
                   f'r := {target}; {ty.s_show("r", b)}; end.')
            want = fold(['77'] + idx_w + [a.want] + ['77'] + idx_w + [b.want])
            name = f'prop.{flavor}.{ty.key}'
            out.test([f'  CaGoP({pas_str(name)}, {group}, {pas_str(decl)},', f'    @CaPR{n}, @CaPW{n}, {flags},', f'    {pas_str(src)},', f'    {pas_str(want)});'], g, known_of(name))


PUB_TYPES = ['byte', 'sint', 'word', 'smal', 'card', 'int', 'i64', 'u64', 'sing', 'doub', 'exte', 'curr', 'bool', 'char', 'achr', 'wchr', 'str', 'astr', 'wstr', 'ustr',
             'en1', 'en2', 's1', 's2', 's3', 's4', 'obj', 'metn']


def published_matrix(out):
    for key in PUB_TYPES:
        ty = TY[key]
        Out.n += 1
        n = Out.n
        g = list(ty.guard)
        a, b = ty.vals[0], ty.vals[1]
        FORMS.pub_priv.extend(out.guarded([f'    function GP{n}: {ty.dtype};', f'    procedure SP{n}({"const " if key not in ("sing",) else ""}v: {ty.dtype});'], g))
        FORMS.pub.extend(out.guarded([f'    property P{n}: {ty.dtype} read GP{n} write SP{n};'], g))
        FORMS.bodies.extend(out.guarded([f'function TCaPub.GP{n}: {ty.dtype};', 'begin', '  ' + b.dset.replace('{x}', 'Result') + ';', 'end;',
                                         f'procedure TCaPub.SP{n}({"const " if key not in ("sing",) else ""}v: {ty.dtype});', 'begin', '  ' + ty.d_show('v', a) + ';', 'end;'], g))
        group = group_of([ty], ['TObject', 'TPersistent', 'pubobj'])
        src = (f'{ty.sdecl} var o: TCaPub; v, r: {ty.stype}; begin o := CaPub(); {a.sset.replace("{x}", "v")}; o.P{n} := v; '
               f'r := o.P{n}; {ty.s_show("r", b)}; end.')
        name = f'published.{key}'
        out.test([f'  CaGoPub({pas_str(name)}, {group}, {pas_str(f"P{n}")},', f'    {pas_str(src)},', f'    {pas_str(fold([a.want, b.want]))});'], g, known_of(name))


# ------------------------------------------------------------------------------------------------- native to script

def emit_event(out, name, sig, how='param', extra_guard=('CA_HANDLER',)):
    """A script routine native code calls: it reports what came in, native code reports what came back."""
    Out.n += 1
    n = Out.n
    g = list(extra_guard)
    for ty in sig.tys():
        g.extend(x for x in ty.guard if x not in g)
    # Free Pascal Win64 stops on its own call of a record whose only field is a Single or a Double: with internal error
    # 2009112505 on a const one, 2009071902 on a value one on the stack, behind Self and three in the registers (3.2.2,
    # measured)
    if any(p.ty.key in ('rf4', 'rd8') and (p.mode == 'const' or (p.mode == 'val' and i >= 3))
           for i, p in enumerate(sig.params)) and '!CA_C_fpc64' not in g:
        g.append('!CA_C_fpc64')
    pt = sig.param_text(True)
    pt = f'({pt})' if pt else ''
    rt = f': {sig.ret.dtype}' if sig.ret else ''
    kw = 'function' if sig.ret else 'procedure'
    lines = ['type', f'  TCaE{n} = {kw}{pt}{rt} of object;', f'procedure CaFire{n}(ev: TCaE{n});']
    lv = []
    set_in = []
    args = []
    post = []
    for i, p in enumerate(sig.params):
        if p.literal:
            args.append(p.vin.lit)
            continue
        lv.append(f'  l{i}: {p.ty.dtype};')
        if p.mode != 'out':
            set_in.append('  ' + p.vin.dset.replace('{x}', f'l{i}') + ';')
        elif p.ty.key in ('pchr', 'pach', 'pwch', 'rp', 'rq', 'rr', 'rpi', 'rarr', 'ap2', 'aq2', 'ar2'):
            # what a script writes to a P-Char slot releases the old value: it has to be a defined one
            set_in.append(f'  FillChar(l{i}, SizeOf(l{i}), 0);')
        args.append(f'l{i}')
        if p.mode in ('var', 'out'):
            post.append('  ' + p.ty.d_show(f'l{i}', p.vout) + ';')
    a = '(' + ', '.join(args) + ')' if args else ''
    if sig.ret:
        lv.append(f'  r: {sig.ret.dtype};')
        if sig.ret.key in ('pchr', 'pach', 'pwch', 'rp', 'rq', 'rr', 'rpi', 'rarr', 'ap2', 'aq2', 'ar2'):
            set_in.append('  FillChar(r, SizeOf(r), 0);')
        call = f'  r := ev{a};' if a else '  r := ev();'
        post.append('  ' + sig.ret.d_show('r', sig.retval) + ';')
    else:
        call = f'  ev{a};' if a else '  ev();'
    lines += (['var'] + lv if lv else []) + ['begin'] + set_in + [call] + post + ['end;']
    if how == 'named':
        lines += [f'procedure CaFireN{n};', 'var', f'  ev: TCaE{n};', 'begin', f"  TMethod(ev) := GCaExec.GetProcAsMethodN('EV');", f'  CaFire{n}(ev);', 'end;']
    out.hosts.extend(out.guarded(lines, g))
    # the script routine
    sp = sig.param_text(False)
    sp = f'({sp})' if sp else ''
    shead = (f'function Ev{sp}: {sig.ret.stype};' if sig.ret else f'procedure Ev{sp};')
    body = []
    seen = set()
    decl = []
    for ty in sig.tys():
        if ty.sdecl and ty.sdecl not in seen:
            seen.add(ty.sdecl)
            decl.append(ty.sdecl)
    for i, p in enumerate(sig.params):
        if p.mode != 'out':
            body.append(p.ty.s_show(f'a{i}', p.vin) + ';')
    for i, p in enumerate(sig.params):
        if p.mode in ('var', 'out'):
            body.append(p.vout.sset.replace('{x}', f'a{i}') + ';')
    if sig.ret:
        body.append(sig.retval.sset.replace('{x}', 'Result') + ';')
    group = group_of(sig.tys())
    if how == 'named':
        src = f'{" ".join(decl)} {shead} begin {" ".join(body)} end; begin Fire; end.'
        out.test([f'  CaGoN({pas_str(name)}, {group}, @CaFireN{n},', f'    {pas_str(src.strip())},', f'    {pas_str(sig.want())});'], g, known_of(name))
    else:
        src = f'{" ".join(decl)} {shead} begin {" ".join(body)} end; begin Fire(@Ev); end.'
        decl_text = (f'function{sp}: {sig.ret.stype}' if sig.ret else f'procedure{sp}')
        out.test([f'  CaGo({pas_str(name)}, {group}, cfEvent,', f'    {pas_str(decl_text)},', f'    @CaFire{n}, cdRegister,',
                  f'    {pas_str(src.strip())},', f'    {pas_str(sig.want())});'], g, known_of(name))


def events_matrix(out):
    tys = [ty for ty in TYPES if not ty.minor and ty.key not in ('mets',)]
    for ty in tys:
        for mode in ty.modes:
            emit_event(out, f'event.{ty.key}.{mode}', sig_of(ty, mode))
        for k in (1, 2, 3, 4, 6):
            if 'val' in ty.modes:
                emit_event(out, f'event.{ty.key}.val.p{k}', sig_of(ty, 'val', k))
            if 'ret' in ty.modes and k in (2, 3, 4):
                emit_event(out, f'event.{ty.key}.ret.p{k}', sig_of(ty, 'ret', k))
        if ty.key == 'metn':
            for k in (1, 2, 3):
                emit_event(out, f'event.{ty.key}.var.p{k}', sig_of(ty, 'var', k))
                emit_event(out, f'event.{ty.key}.out.p{k}', sig_of(ty, 'out', k))
        if 'val' in ty.modes:
            emit_event(out, f'named.{ty.key}.val', sig_of(ty, 'val'), how='named')
        if 'ret' in ty.modes:
            emit_event(out, f'named.{ty.key}.ret', sig_of(ty, 'ret'), how='named')


# ---------------------------------------------------------------------------------- many parameters, floats and integers

def mixed_matrix(out):
    """Win64 keeps a float and an integer parameter in the same numbered slot, so the order of the kinds decides."""
    i, d, s, e, c, q, st = TY['int'], TY['doub'], TY['sing'], TY['exte'], TY['curr'], TY['i64'], TY['str']
    patterns = [('dddddd', [d] * 6), ('ssssss', [s] * 6), ('eeeee', [e] * 5), ('cccccc', [c] * 6), ('qqqqqq', [q] * 6), ('idid', [i, d, i, d, i, d, i, d]), ('didi', [d, i, d, i, d, i, d, i]),
                ('sdsd', [s, d, s, d, s, d]), ('dsds', [d, s, d, s, d, s]), ('isis', [i, s, i, s, i, s]), ('sisi', [s, i, s, i, s, i]), ('cdcd', [c, d, c, d, c, d]),
                ('eded', [e, d, e, d, e, d]), ('qsqs', [q, s, q, s, q, s]), ('tdtd', [st, d, st, d, st, d]), ('dtdt', [d, st, d, st, d, st]), ('tsts', [st, s, st, s, st, s]),
                ('iiid', [i, i, i, d]), ('iiis', [i, i, i, s]), ('dddi', [d, d, d, i]), ('sssi', [s, s, s, i]), ('dddt', [d, d, d, st]), ('iidd', [i, i, d, d]), ('ddii', [d, d, i, i])]
    rets = [('n', None), ('i', i), ('d', d), ('s', s), ('e', e), ('c', c), ('q', q), ('t', st), ('r', TY['r16'])]
    for pname, tys in patterns:
        for rname, ret in rets:
            sig = Sig([Param(t, 'val') for t in tys], ret)
            for conv, _, _ in CONVS:
                emit_free(out, f'mix.{conv}.{pname}.{rname}', sig, conv)
            emit_method(out, 'method', f'mixm.{pname}.{rname}', sig)
            emit_method(out, 'dmethod', f'mixd.std.{pname}.{rname}', sig, 'std')
            emit_event(out, f'mixe.{pname}.{rname}', sig)
    # at random, also by reference and with what lies in place
    rnd = random.Random(20261107)
    byval = ['byte', 'sint', 'word', 'smal', 'card', 'int', 'i64', 'u64', 'sing', 'doub', 'exte', 'curr', 'bool', 'char', 'achr', 'wchr', 'str', 'astr', 'wstr', 'ustr',
             'en1', 'en2', 's1', 's2', 's4', 'di', 'ds', 'obj', 'intf']
    byref = byval + ['vari', 's3', 's5', 's8', 's32', 'r1', 'r3', 'r4', 'r8', 'r16', 'rms', 'rmsi', 'a2', 'a16', 'ams2']
    retpal = [None, 'int', 'i64', 'doub', 'sing', 'exte', 'curr', 'str', 'astr', 'wstr', 'di', 'vari', 'r16', 's5', 'en1', 'bool', 'obj', 'intf']
    for no in range(60):
        n = rnd.randint(3, 12)
        params = []
        for _ in range(n):
            if rnd.random() < 0.6:
                params.append(Param(TY[rnd.choice(byval)], rnd.choice(('val', 'const'))))
            else:
                params.append(Param(TY[rnd.choice(byref)], rnd.choice(('var', 'var', 'out'))))
        rk = rnd.choice(retpal)
        sig = Sig(params, TY[rk] if rk else None)
        for conv, _, _ in CONVS:
            emit_free(out, f'rnd.{conv}.{no}', sig, conv)
        emit_method(out, 'method', f'rndm.{no}', sig)
        emit_event(out, f'rnde.{no}', sig)


# -------------------------------------------------------------------------------------------- RunProc with each type

RUN_SHOW = {'byte': 'RI({v})', 'sint': 'RI({v})', 'word': 'RI({v})', 'smal': 'RI({v})', 'card': 'RI({v})', 'int': 'RI({v})', 'i64': 'RI({v})',
            'sing': 'RF({v})', 'doub': 'RF({v})', 'exte': 'RF({v})', 'curr': 'RF({v})', 'bool': 'RB({v})',
            'char': 'RI(Ord(VarToStr({v})[1]))', 'achr': 'RI(Ord(VarToStr({v})[1]))', 'wchr': 'RI(Ord(VarToStr({v})[1]))',
            'str': 'RS(VarToStr({v}))', 'astr': 'RA(AnsiString({v}))', 'wstr': 'RW(WideString({v}))', 'ustr': 'RS(VarToStr({v}))', 'vari': 'RS(VarToStr({v}))',
            'pchr': 'RS(VarToStr({v}))', 'pach': 'RA(AnsiString({v}))', 'pwch': 'RW(WideString({v}))'}


def run_matrix(out):
    for key, show in RUN_SHOW.items():
        ty = TY[key]
        a, b = ty.vals[0], ty.vals[1]
        group = group_of([ty])
        for mode in ('val', 'var'):
            Out.n += 1
            n = Out.n
            set_b = b.sset.replace('{x}', 'Result' if mode == 'val' else 'a')
            if mode == 'val':
                src = f'function F(a: {ty.stype}): {ty.stype}; begin {ty.s_show("a", a)}; {set_b}; end; begin end.'
                body = [f'    v := E.RunProcPN([{a.lit}], {pas_str("F")});', '    ' + show.replace('{v}', 'v') + ';']
            else:
                src = f'procedure F(var a: {ty.stype}); begin {ty.s_show("a", a)}; {set_b}; end; begin end.'
                body = [f'    args[0] := {a.lit};', f'    E.RunProcPVar(args, E.GetProc({pas_str("F")}));', '    ' + show.replace('{v}', 'args[0]') + ';']
            out.hosts += [f'procedure CaR{n};', 'var', '  E: TPSExec;', '  v: Variant;', '  args: array[0..0] of Variant;', 'begin',
                          f'  E := CaLoadG({pas_str(src)}, {group});', '  try'] + body + ['  finally', '    E.Free;', '  end;', 'end;']
            name = f'runp.{key}.{mode}'
            out.test([f'  CaGoR({pas_str(name)}, CaR{n}, {pas_str(fold([a.want, b.want]))});'], (), known_of(name))


# --------------------------------------------------------------------------------------------------------- the unit

def write_unit():
    out = ['unit MegaCallTypes;', '{ GENERATED by TestCases/tools/gen_mega_calls.py, do not edit.',
           '  The types of the call matrix. In a unit and referenced by TypeInfo, as System.Rtti finds a result type by name',
           '  and only among those. }', '{$IFDEF FPC}{$MODE DELPHI}{$H+}{$ENDIF}', '', 'interface', '', 'uses', '  uPSUtils, SysUtils, Classes;', '', 'type']
    out.extend(['  ICaTiny = interface(IUnknown)', "    ['{B7C43F10-29C1-4C7E-9E61-53C1D7A0E102}']", '    function GetV: Integer; stdcall;', '  end;'])
    # types in dependency order: as they were added
    out.extend(UNIT_TYPES)
    out.extend(['  TCaEvN = procedure(a: Integer) of object;', '  TCaTiny = class(TPersistent)', '  private', '    function GetOnA: TCaEvN;', '    function GetOnB: TCaEvN;', '  public', '    Tag: Integer;', '    constructor CreateT(aTag: Integer);',
                '    procedure EvA(a: Integer);', '    procedure EvB(a: Integer);', '  published', '    property OnA: TCaEvN read GetOnA;', '    property OnB: TCaEvN read GetOnB;', '  end;',
                '  TCaTinyI = class(TInterfacedObject, ICaTiny)', '  public', '    V: Integer;', '    constructor CreateV(aV: Integer);',
                '    destructor Destroy; override;', '    function GetV: Integer; stdcall;', '  end;', '', 'var', '  GCaLive: Integer = 0;', '',
                'function CaTinyA: TCaTiny;', 'function CaTinyB: TCaTiny;', 'function CaTagOf(o: TCaTiny): Integer;', 'function CaEvA: TCaEvN;', 'function CaEvB: TCaEvN;',
                'function CaMakeI(v: Integer): ICaTiny;', 'function CaVOf(i: ICaTiny): Integer;',
                '{ text as native code hands it out: nothing of a string around it. What takes it for a string reads a constant one of length 1 }',
                'function CaPC(const s: string): PChar;', 'function CaPA(const s: AnsiString): PAnsiChar;', 'function CaPW(const s: WideString): PWideChar;',
                '{ writes over all of that text: what kept a pointer to it instead of a copy shows }', 'procedure CaScribble;',
                '{ the elements of an array of const as text: the kind of each, then its value }', 'procedure CaShowVR(const a: array of const);',
                '', 'implementation', '', 'uses', '  MegaSink, Variants;', '', 'var', '  GA, GB: TCaTiny;', '',
                'type', '  TCaForeign = record', '    Head: array[0..7] of Integer;', '    Text: array[0..63] of WideChar;', '  end;', '', 'var', '  GCaForeign: array[0..31] of TCaForeign;', '  GCaForeignAt: Integer = 0;', '',
                'function CaSlot(AWide: Boolean): Pointer;', 'var', '  p: ^TCaForeign;', 'begin', '  p := @GCaForeign[GCaForeignAt];', '  GCaForeignAt := (GCaForeignAt + 1) mod 32;', '  FillChar(p^, SizeOf(p^), 0);',
                '  {$IF Defined(FPC) and Defined(CPUX64)}', '  p^.Head[0] := 0;', '  if AWide then p^.Head[2] := $000204B0 else p^.Head[2] := $00010000;', '  p^.Head[4] := -1;', '  p^.Head[5] := -1;', '  p^.Head[6] := 1;', '  p^.Head[7] := 0;',
                '  {$ELSE}', '  if AWide then p^.Head[5] := $000204B0 else p^.Head[5] := $00010000;', '  p^.Head[6] := -1;', '  p^.Head[7] := 1;', '  {$IFEND}', '  Result := @p^.Text;', 'end;', '',
                'function CaPC(const s: string): PChar;', 'begin', '  Result := CaSlot(SizeOf(Char) = 2);', '  if s <> \'\' then', '    Move(s[1], Result^, Length(s) * SizeOf(Char));', 'end;', '',
                'function CaPA(const s: AnsiString): PAnsiChar;', 'begin', '  Result := CaSlot(False);', '  if s <> \'\' then', '    Move(s[1], Result^, Length(s));', 'end;', '',
                'function CaPW(const s: WideString): PWideChar;', 'begin', '  Result := CaSlot(True);', '  if s <> \'\' then', '    Move(s[1], Result^, Length(s) * 2);', 'end;', '',
                'function CaVR(const V: TVarRec): string;', 'begin', '  case V.VType of',
                "    vtInteger: Result := 'i:' + IntToStr(V.VInteger);", "    vtBoolean: if V.VBoolean then Result := 'b:T' else Result := 'b:F';",
                "    vtChar: Result := 'c:' + IntToStr(Ord(V.VChar));", "    vtExtended: Result := 'e:' + StringReplace(FloatToStrF(V.VExtended^, ffGeneral, 15, 0), ',', '.', []);",
                "    vtString: Result := 'S:' + string(V.VString^);", "    vtPointer: if V.VPointer = nil then Result := 'P:nil' else Result := 'P:' + IntToStr(NativeInt(V.VPointer));",
                "    vtPChar: Result := 'p:' + string(AnsiString(V.VPChar));", "    vtObject: if V.VObject = nil then Result := 'o:nil' else Result := 'o:' + V.VObject.ClassName;",
                "    vtClass: Result := 'C:' + V.VClass.ClassName;", "    vtWideChar: Result := 'C:' + IntToStr(Ord(V.VWideChar));",
                "    vtPWideChar: Result := 'q:' + string(WideString(V.VPWideChar));", "    vtAnsiString: Result := 'a:' + string(AnsiString(V.VAnsiString));",
                "    vtCurrency: Result := 'y:' + StringReplace(FloatToStrF(V.VCurrency^, ffGeneral, 15, 0), ',', '.', []);", "    vtVariant: Result := 'v:' + VarToStr(V.VVariant^);",
                "    vtInterface: if V.VInterface = nil then Result := 'n:nil' else Result := 'n:set';", "    vtWideString: Result := 'w:' + string(WideString(V.VWideString));",
                "    vtInt64: Result := 'j:' + IntToStr(V.VInt64^);", '    {$IF Declared(vtUnicodeString)}', "    vtUnicodeString: Result := 'u:' + string(UnicodeString(V.VUnicodeString));", '    {$IFEND}',
                '  else', "    Result := '?' + IntToStr(V.VType);", '  end;', 'end;', '',
                'procedure CaShowVR(const a: array of const);', 'var', '  i: Integer;', 'begin', '  RI(Integer(High(a)));', '  for i := 0 to High(a) do', '    RN(CaVR(a[i]));', 'end;', '',
                'procedure CaScribble;', 'var', '  i, j: Integer;', 'begin', '  for i := 0 to High(GCaForeign) do', '    for j := 0 to 15 do', '      GCaForeign[i].Text[j] := WideChar(Ord(\'#\') + 256 * Ord(\'#\'));', 'end;', '',
                'function TCaTiny.GetOnA: TCaEvN;', 'begin', '  Result := EvA;', 'end;', '', 'function TCaTiny.GetOnB: TCaEvN;', 'begin', '  Result := EvB;', 'end;', '',
                'constructor TCaTiny.CreateT(aTag: Integer);', 'begin', '  inherited Create;', '  Tag := aTag;', 'end;', '',
                'procedure TCaTiny.EvA(a: Integer);', 'begin', '  RI(a + 1000);', 'end;', '', 'procedure TCaTiny.EvB(a: Integer);', 'begin', '  RI(a + 2000);', 'end;', '',
                'constructor TCaTinyI.CreateV(aV: Integer);', 'begin', '  inherited Create;', '  V := aV;', '  Inc(GCaLive);', 'end;', '',
                'destructor TCaTinyI.Destroy;', 'begin', '  Dec(GCaLive);', '  inherited;', 'end;', '',
                'function TCaTinyI.GetV: Integer;', 'begin', '  Result := V;', 'end;', '',
                'function CaTinyA: TCaTiny;', 'begin', '  Result := GA;', 'end;', '', 'function CaTinyB: TCaTiny;', 'begin', '  Result := GB;', 'end;', '',
                'function CaTagOf(o: TCaTiny): Integer;', 'begin', '  if o = nil then', '    Result := -1', '  else', '    Result := o.Tag;', 'end;', '',
                'function CaEvA: TCaEvN;', 'begin', '  Result := GA.EvA;', 'end;', '', 'function CaEvB: TCaEvN;', 'begin', '  Result := GB.EvB;', 'end;', '',
                'function CaMakeI(v: Integer): ICaTiny;', 'begin', '  Result := TCaTinyI.CreateV(v);', 'end;', '',
                'function CaVOf(i: ICaTiny): Integer;', 'begin', '  if i = nil then', '    Result := -1', '  else', '    Result := i.GetV;', 'end;', '',
                '{$IFNDEF FPC}', '{$IF CompilerVersion >= 30}', 'var', '  CaKeep: Pointer;', 'procedure CaKeepTypes;', 'begin'])
    out.extend(f'  CaKeep := TypeInfo({k});' for k in KEEP)
    out.extend(['end;', '{$IFEND}', '{$ENDIF}', '', 'initialization', '  GA := TCaTiny.CreateT(1001);', '  GB := TCaTiny.CreateT(1002);',
                '{$IFNDEF FPC}', '{$IF CompilerVersion >= 30}', '  CaKeepTypes;', '{$IFEND}', '{$ENDIF}', '', 'finalization', '  GA.Free;', '  GB.Free;', 'end.'])
    with open(os.path.join(MEGA, 'MegaCallTypes.pas'), 'w', encoding='ascii', newline='\n') as f:
        f.write('\n'.join(out) + '\n')


def write_groups(out):
    """The type hooks: one routine per hook, one case per combination in use."""
    lines = ['const', "  CaGuidTiny: TGUID = '{B7C43F10-29C1-4C7E-9E61-53C1D7A0E102}';", '']
    for i, name in enumerate(HOOK_ORDER):
        comp, run = HOOKS[name]
        lines += [f'procedure CaHookC{i}(S: TPSPascalCompiler);', 'begin', comp, 'end;']
        lines += [f'procedure CaHookE{i}(E: TPSExec);', 'begin', run, 'end;']
    lines += ['procedure CaGroupsC(S: TPSPascalCompiler; N: Integer);', 'begin', '  case N of']
    idx = {h: i for i, h in enumerate(HOOK_ORDER)}
    for key, n in GROUPS.items():
        if key:
            lines.append(f'    {n}: begin ' + ' '.join(f'CaHookC{idx[h]}(S);' for h in key) + ' end;')
    lines += ['  end;', 'end;', 'procedure CaGroupsE(E: TPSExec; N: Integer);', 'begin', '  case N of']
    for key, n in GROUPS.items():
        if any(HOOKS[h][1] for h in key):
            lines.append(f'    {n}: begin ' + ' '.join(f'CaHookE{idx[h]}(E);' for h in key if HOOKS[h][1]) + ' end;')
    lines += ['  end;', 'end;']
    return lines


def forms_decl():
    """The classes of the method forms, after all their methods are known: interface, implementation."""
    iface = ['type', '  TCaBase = class(TObject)', '  public', '    Tag: Integer;'] + FORMS.base + ['  end;',
             '  TCaObj = class(TCaBase)', '  public', '    function Tag2: Integer;'] + FORMS.obj + ['  end;',
             '  TCaPub = class(TPersistent)', '  private'] + FORMS.pub_priv + ['  published'] + FORMS.pub + ['  end;', '',
             'var', '  GCaHostObj: TCaObj;', '  GCaPubObj: TCaPub;', ''] + FORMS.decl
    return iface, ['function TCaObj.Tag2: Integer;', 'begin', '  Result := Tag;', 'end;', ''] + FORMS.bodies


def write_host_unit(name, iface, impl):
    """A unit of native routines the matrix calls; it uses what MegaSuite.dpr uses, so names resolve as in MegaCalls."""
    dpr = open(os.path.join(MEGA, 'MegaSuite.dpr'), 'rb').read().decode('latin1')
    uses = [x for x in re.search(r'(?ms)^uses\s*\n(.*?);', dpr).group(1).splitlines() if 'MegaCalls' not in x]
    out = [f'unit {name};', '{ GENERATED by TestCases/tools/gen_mega_calls.py, do not edit: native routines of the call matrix, in a unit',
           '  of their own as Free Pascal Win64 links only about 8192 routines with unwind data in one object. }',
           '{$IFDEF FPC}{$MODE DELPHI}{$H+}{$IMPLICITEXCEPTIONS OFF}{$ENDIF}', '{$I calls_defs.inc}', '', 'interface', '', 'uses'] + uses + [';', '']
    out += iface + ['', 'implementation', ''] + impl + ['', 'end.']
    with open(os.path.join(MEGA, name + '.pas'), 'w', encoding='ascii', newline='\n') as f:
        f.write('\n'.join(out) + '\n')


def write_host_units():
    k = -(-len(HOSTS) // HOST_UNIT)
    size = -(-len(HOSTS) // k)
    names = ['MegaCallForms']
    write_host_unit('MegaCallForms', *forms_decl())
    for i in range(k):
        part = HOSTS[i * size:(i + 1) * size]
        names.append(f'MegaCallHosts{i + 1}')
        write_host_unit(names[-1], [x for d, _ in part for x in d], [x for _, b in part for x in b])
    for f in os.listdir(MEGA):
        if re.fullmatch(r'MegaCallHosts\d+\.pas', f) and f[:-4] not in names:
            os.remove(os.path.join(MEGA, f))
    with open(os.path.join(MEGA, 'calls_units.inc'), 'w', encoding='ascii', newline='\n') as f:
        f.write('{ GENERATED by TestCases/tools/gen_mega_calls.py, do not edit: the units of the native routines. }\n  '
                + ', '.join(names) + '\n')


def main():
    args = sys.argv[1:]
    if '--collect' in args:
        collect(args[args.index('--collect') + 1])
    if '--bare' not in args:
        read_known()
    define_types()
    define_composites()
    for ty in TYPES:
        TY[ty.key] = ty
    hook('TPersistent', '  SIRegisterTPersistent(S);', '  RIRegisterTPersistent(CaImp(E));')
    hook('pubobj', "  S.AddClass(S.FindClass('TPersistent'), GCaPubClass);\n  S.AddDelphiFunction('function CaPub: TCaPub');",
         "  CaImp(E).Add(GCaPubClass);\n  E.RegisterDelphiFunction(@CaPubFn, 'CaPub', cdRegister);")
    free = Out('gen')
    free_matrix(free)
    open_matrix(free)
    open_static(free)
    open_many(free)
    many_params(free)
    aoc_matrix(free)
    aoc_var_matrix(free)
    forms = Out('gen2')
    forms_matrix(forms)
    props_matrix(forms)
    published_matrix(forms)
    events = Out('gen3')
    events_matrix(events)
    mixed = Out('gen4')
    mixed_matrix(mixed)
    run_matrix(mixed)
    free.decl.extend(write_groups(free))
    free.pre.extend(['  GCaGroupC := CaGroupsC;', '  GCaGroupE := CaGroupsE;'])
    forms.pre.extend(['  GCaClass := TCaObj;', '  GCaBaseClass := TCaBase;', '  GCaPubClass := TCaPub;', '  GCaTag2 := @TCaObj.Tag2;',
                      '  GCaHostObj := TCaObj.Create;', '  GCaHostObj.Tag := 77;', '  GCaSelf := GCaHostObj;', '  GCaPubObj := TCaPub.Create;', '  GCaPub := GCaPubObj;'])
    mixed.post.extend(['  GCaImp.Free;', '  GCaImp := nil;', '  GCaHostObj.Free;', '  GCaPubObj.Free;'])
    total = 0
    for o in (free, forms, events, mixed):
        o.write()
        total += len(o.tests)
        print(o.name, len(o.tests))
    write_unit()
    write_host_units()
    hand = [n for n in MEASURED if n not in EMITTED]
    write_known(hand)
    print('tests', total, 'hosts', Out.n, 'with a finding', len(MEASURED))
    if SEEN_UNEXPLAINED:
        rows = {}
        for name, tag in SEEN_UNEXPLAINED:
            rows.setdefault(name, []).append(tag)
        print(len(rows), 'findings without a reason, for example:')
        for name in list(rows)[:60]:
            print('  ', name, ','.join(rows[name]))


main()
