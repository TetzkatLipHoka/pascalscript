"""emit - write a library's import units (uPSC_x compile side, uPSR_x run time side) from its merged model.

Both sides come from the same model line. A routine is bound through a typed procedural constant per overload
(B_Name_k: function(...): T = Name), which only compiles for the exact overload, so no @Name of an overloaded
routine can pick the wrong one; its ImportName is fixed per model line. Each declaration carries the guard of
the spaces it is declared in (merge.directives). What PascalScript does not take is measured, not guessed:
the candidates go through psaccept (pshost/psaccept.dpr) and a refused one is left out, with the reason in
loss/<Unit>.txt.

    python emit.py Math [...]       # writes ../Source/uPSC_Math.pas and ../Source/uPSR_Math.pas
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
SRC = spaces.src(ROOT)  # the engine's units, where the generated ones go too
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
        'Delphi Win32 reads the exponent of a Single at X+8, past the value, as its Extended form does: there a '
        'bridge to the Extended form'),
    ('Math', 'LNXP1', ('double',)): (
        'not defined(FPC) and defined(CPUX86)', 'var E: Extended; begin E := X; Result := LnXP1(E); end;',
        'Delphi Win32 reads the exponent of a Double at X+8, past the value, as its Extended form does: there a '
        'bridge to the Extended form'),
    # Delphi 7 and 2009 count the time of a day before 30 December 1899 backwards (noon of the 29th is -1.5):
    # these count it forwards, as Delphi does from 10 on
    ('DateUtils', 'DATETIMETOUNIX', ('tdatetime',)): (
        None, 'var lDays: Double; begin if AValue < 0 then lDays := Int(AValue) - Frac(AValue) else lDays := AValue; '
              'Result := Round((lDays - 25569) * 86400); end;',
        'a time of day before 1899-12-30 counts backwards in this RTL (noon of the 29th is -1.5): forwards here, '
        'as from Delphi 10 on'),
    ('DateUtils', 'UNIXTODATETIME', ('int64',)): (
        None, 'var lDays, lDay: Double; begin lDays := AValue / 86400 + 25569; if lDays < 0 then begin '
              'lDay := Int(lDays); if lDay <> lDays then lDay := lDay - 1; Result := lDay - (lDays - lDay); end '
              'else Result := lDays; end;',
        'a time of day before 1899-12-30 counts backwards in this RTL (noon of the 29th is -1.5): forwards here, '
        'as from Delphi 10 on'),
}

# routines that run on the script's side: a script's P-char is a text it owns, a native buffer would leave it (the
# slot takes a copy) and StrDispose would free what the script still holds. (unit, NAME) -> handler in SCRIPT_SIDE_CODE
SCRIPT_SIDE = {('SysUtils', n): h for h, names in (
    ('PS_StrAlloc', ('STRALLOC', 'ANSISTRALLOC', 'WIDESTRALLOC')), ('PS_StrBufSize', ('STRBUFSIZE',)),
    ('PS_StrNew', ('STRNEW',)), ('PS_StrDispose', ('STRDISPOSE',))) for n in names}
SCRIPT_SIDE_CODE = r'''{ StrAlloc, StrBufSize, StrNew and StrDispose on the script's side: its P-char is a text it owns, of which a
  native call sees a copy. A buffer of Size characters is a text of Size - 1 characters #0 and the #0 every text
  ends in, as Delphi's holds Size - 1 and the #0; StrBufSize counts them, StrNew copies the text up to its #0,
  StrDispose leaves it to the script }
function PS_PCharLength(const V: TPSVariantIFC): Cardinal;
begin
  case V.aType.BaseType of
    btPChar: Result := Length(tbtString(V.Dta^));
    btPAnsiChar: Result := Length(TbtAnsiString(V.Dta^));
    {$IFNDEF PS_NOWIDESTRING}
    btPWideChar: Result := Length(tbtUnicodeString(V.Dta^));
    {$ENDIF}
  else
    Result := 0;
  end;
end;

function PS_StrAlloc(Caller: TPSExec; p: TPSExternalProcRec; Global, Stack: TPSStack): Boolean;
var
  lSize: Cardinal;
  lRes: TPSVariantIFC;
begin
  Result := True;
  lSize := Stack.GetUInt(-2);
  if lSize > 0 then
    Dec(lSize);
  lRes := NewTPSVariantIFC(Stack[Stack.Count - 1], True);
  case lRes.aType.BaseType of
    btPChar:
      begin
        SetLength(tbtString(lRes.Dta^), lSize);
        if lSize > 0 then
          FillChar(tbtString(lRes.Dta^)[1], lSize * SizeOf(tbtChar), 0);
      end;
    btPAnsiChar:
      begin
        SetLength(TbtAnsiString(lRes.Dta^), lSize);
        if lSize > 0 then
          FillChar(TbtAnsiString(lRes.Dta^)[1], lSize, 0);
      end;
    {$IFNDEF PS_NOWIDESTRING}
    btPWideChar:
      begin
        SetLength(tbtUnicodeString(lRes.Dta^), lSize);
        if lSize > 0 then
          FillChar(tbtUnicodeString(lRes.Dta^)[1], lSize * 2, 0);
      end;
    {$ENDIF}
  else
    Result := False;
  end;
end;

function PS_StrBufSize(Caller: TPSExec; p: TPSExternalProcRec; Global, Stack: TPSStack): Boolean;
begin
  Result := True;
  Stack.SetUInt(-1, PS_PCharLength(NewTPSVariantIFC(Stack[Stack.Count - 2], False)) + 1);
end;

function PS_StrNew(Caller: TPSExec; p: TPSExternalProcRec; Global, Stack: TPSStack): Boolean;
var
  lStr, lRes: TPSVariantIFC;
begin
  Result := True;
  lRes := NewTPSVariantIFC(Stack[Stack.Count - 1], True);
  lStr := NewTPSVariantIFC(Stack[Stack.Count - 2], False);
  if lRes.aType.BaseType <> lStr.aType.BaseType then
  begin
    Result := False;
    Exit;
  end;
  case lStr.aType.BaseType of
    btPChar: tbtString(lRes.Dta^) := tbtString(TbtPChar(lStr.Dta^));
    btPAnsiChar: TbtAnsiString(lRes.Dta^) := TbtAnsiString(PAnsiChar(lStr.Dta^));
    {$IFNDEF PS_NOWIDESTRING}
    btPWideChar: tbtUnicodeString(lRes.Dta^) := tbtUnicodeString(PWideChar(lStr.Dta^));
    {$ENDIF}
  else
    Result := False;
  end;
end;

function PS_StrDispose(Caller: TPSExec; p: TPSExternalProcRec; Global, Stack: TPSStack): Boolean;
begin
  Result := True;
end;
'''

# the types of a typed constant that is imported as its value
SIMPLE_TYPED = {'TDATETIME', 'INTEGER', 'CARDINAL', 'DOUBLE', 'EXTENDED', 'SINGLE', 'BYTE', 'WORD', 'INT64', 'CURRENCY',
                'CHAR'}

# types a compiler knows without declaring them, and what PascalScript calls them
INTRINSIC = {'QWORD': 'UInt64'}


class Lib:
    """a function library: Delphi units or a part of one (parts: [(unit, which of its declarations)], the first
    unit names it), its two import units and their entry points"""

    def __init__(self, unit, cfile, rfile, centry, rentry, uses, parts=None, kind='routines', deps=(), streams=False,
                 late=False, legacy=None, part_family=None):
        self.unit, self.cfile, self.rfile, self.centry, self.rentry, self.uses = unit, cfile, rfile, centry, rentry, uses
        self.parts = parts or [(unit, None)]
        self.kind = kind          # routines (a TPSExec registers them) | classes (a TPSRuntimeClassImporter)
        self.deps = list(deps)    # the class libraries before this one: its compile side registers them first
        self.streams = streams    # its entries take Streams (the hand-written units' SIRegister_Classes ...)
        # made after the others, from a hand-written uPSI_ plugin: a library before it that names one of its classes
        # has that class bare (SynEdit's TCustomIniFile), and this one registers its members on the class there is
        self.late = late
        # the hand-written unit whose run time names it keeps (legacy.py): its compile side, or its plugin
        self.legacy = legacy or cfile + '.pas'
        self.part_family = part_family or {}     # unit -> the family (delphi, fpc) whose spaces alone it is taken in


DATE_TYPES = re.compile(r'(?i)\b(TDateTime|TDate|TTime|TTimeStamp|TSystemTime)\b')


def date_part(g):
    """a declaration of SysUtils that belongs to the date and time library, as the hand-written units split them:
    a routine uPSC_dateutils had, or one neither it nor uPSC_SysUtils had with a date or a time in its signature;
    a constant uPSC_dateutils had. Types come where a declaration needs them."""
    if g.key[0] == 'R':
        if g.key[1] in legacy_names('uPSC_dateutils.pas'):
            return True
        if g.key[1] in legacy_names('uPSC_SysUtils.pas'):
            return False
        for t, sset, d in g.variants:
            if DATE_TYPES.search(' '.join(x for x in [p.type for p in d.params] + [d.result] if isinstance(x, str))):
                return True
        return False
    if g.key[0] == 'C':
        return g.key[1] in legacy.load_consts('uPSC_dateutils.pas')
    return False


LIBS = {
    'Math': Lib('Math', 'uPSC_Math', 'uPSR_Math', 'RegisterMathLibrary_C', 'RegisterMathLibrary_R', ['Math']),
    'StrUtils': Lib('StrUtils', 'uPSC_StrUtils', 'uPSR_StrUtils', 'RegisterStrUtilsLibrary_C',
                    'RegisterStrUtilsLibrary_R', ['StrUtils']),
    # SysUtils without its date and time
    'SysUtils': Lib('SysUtils', 'uPSC_SysUtils', 'uPSR_SysUtils', 'RegisterSysUtilsLibrary_C',
                    'RegisterSysUtilsLibrary_R', ['SysUtils'], parts=[('SysUtils', lambda g: not date_part(g))]),
    # the date and time library: DateUtils and the date and time of SysUtils, as the hand-written unit had them
    'DateUtils': Lib('DateUtils', 'uPSC_dateutils', 'uPSR_dateutils', 'RegisterDateTimeLibrary_C',
                     'RegisterDateTimeLibrary_R', ['SysUtils', 'DateUtils'],
                     parts=[('DateUtils', None), ('SysUtils', date_part)]),
    # the class libraries, as the hand-written units split them: TObject, TPersistent and TComponent; the rest of
    # Classes
    'Std': Lib('System', 'uPSC_std', 'uPSR_std', 'SIRegister_Std', 'RIRegister_Std', ['Classes'],
               parts=[('System', lambda g: g.key == ('T', 'TOBJECT')), ('Classes', lambda g: std_part(g))],
               kind='classes'),
    'Classes': Lib('Classes', 'uPSC_classes', 'uPSR_classes', 'SIRegister_Classes', 'RIRegister_Classes', ['Classes'],
                   parts=[('Classes', lambda g: not std_part(g)), ('SysUtils', lambda g: classes_consts(g))],
                   kind='classes', deps=['Std'], streams=True),
}
# the VCL, each unit after the units its interface uses (Controls uses Menus: TControl.PopupMenu); a library's
# compile side registers those before it, so a host's order (the hand-written units had Menus last) does not matter
_VCL = []
for _u, _c, _streams in [('Graphics', 'graphics', True), ('Menus', 'menus', False), ('Controls', 'controls', False),
                         ('Forms', 'forms', False), ('StdCtrls', 'stdctrls', False), ('ExtCtrls', 'extctrls', False),
                         ('Buttons', 'buttons', False), ('Grids', 'grids', False)]:
    LIBS[_u] = Lib(_u, 'uPSC_' + _c, 'uPSR_' + _c, 'SIRegister_' + _u, 'RIRegister_' + _u, [_u], kind='classes',
                   deps=['Std', 'Classes'] + _VCL, streams=_streams)
    _VCL.append(_u)
VCL_UNITS = set(_VCL)
# DB, as the hand-written units had it: its classes on Classes'
LIBS['DB'] = Lib('DB', 'uPSC_DB', 'uPSR_DB', 'SIRegister_DB', 'RIRegister_DB', ['DB'], kind='classes',
                 deps=['Std', 'Classes'])
# ComObj's routines (Windows): its classes are COM servers' (TComObject ...), no script's
LIBS['ComObj'] = Lib('ComObj', 'uPSC_comobj', 'uPSR_comobj', 'SIRegister_ComObj', 'RIRegister_ComObj', ['ComObj'],
                     deps=['SysUtils'])

# SynEdit's core, in its three lines (spaces.synedit_dirs): its classes on the VCL's, Free Pascal's on the LCL's
SYNEDIT_UNITS = ['SynEdit', 'SynEditTypes', 'SynEditKeyCmds', 'SynEditMiscClasses', 'SynEditHighlighter',
                 'SynEditTextBuffer', 'SynGutterBase', 'SynGutter', 'SynEditMarks']     # the last three Lazarus' only
LIBS['SynEdit'] = Lib('SynEdit', 'uPSC_SynEdit', 'uPSR_SynEdit', 'SIRegister_SynEdit', 'RIRegister_SynEdit',
                      SYNEDIT_UNITS + ['SynUnicode'],
                      # SynUnicode: its types, the classic line's TUnicodeStrings (TSynEdit.Lines in Delphi 7), not its
                      # routines, which SysUtils' are
                      parts=[(u, None) for u in SYNEDIT_UNITS] + [('SynUnicode', lambda g: g.key[0] == 'T')],
                      kind='classes',
                      deps=['Std', 'Classes'] + _VCL)
VCL_UNITS.add('SynEdit')               # it takes the LCL's types

# the hand-written uPSI_ plugins' units, after the others (late): IniFiles (Free Pascal's is fcl-base's)
LIBS['IniFiles'] = Lib('IniFiles', 'uPSC_IniFiles', 'uPSR_IniFiles', 'SIRegister_IniFiles', 'RIRegister_IniFiles',
                       ['IniFiles'], kind='classes', deps=['Std', 'Classes'], late=True, legacy='uPSI_IniFiles.pas')
# Registry (Free Pascal's is fcl-registry's, on Linux its XML registry): TRegistryIniFile is a TCustomIniFile
LIBS['Registry'] = Lib('Registry', 'uPSC_Registry', 'uPSR_Registry', 'SIRegister_Registry', 'RIRegister_Registry',
                       ['Registry'], kind='classes', deps=['Std', 'Classes', 'IniFiles'], late=True,
                       legacy='uPSI_Registry.pas')
# Mask: Delphi's Mask and MaskUtils (its routines and constants, as uPSI_Mask had them), the LCL's MaskEdit (not Free
# Pascal's MaskUtils of fcl-base, which no unit of the LCL uses); on the VCL's StdCtrls (TCustomEdit), not on ExtCtrls
# and Grids, whose TCustomMaskEdit is bare
LIBS['Mask'] = Lib('Mask', 'uPSC_Mask', 'uPSR_Mask', 'SIRegister_Mask', 'RIRegister_Mask', ['Mask', 'MaskUtils', 'MaskEdit'],
                   parts=[('Mask', None), ('MaskUtils', None), ('MaskEdit', None)], kind='classes',
                   deps=['Std', 'Classes', 'Graphics', 'Menus', 'Controls', 'Forms', 'StdCtrls'], late=True,
                   legacy='uPSI_Mask.pas', part_family={'MaskUtils': 'delphi'})
VCL_UNITS.add('Mask')
# Dialogs, Delphi's and the LCL's: its dialogs on Classes' TComponent (the LCL's on TLCLComponent), the LCL's
# TColorButton on Buttons' TCustomSpeedButton; a routine that opens a window is registered as any (build.py compiles a
# call of each), the tests call none of them
LIBS['Dialogs'] = Lib('Dialogs', 'uPSC_Dialogs', 'uPSR_Dialogs', 'SIRegister_Dialogs', 'RIRegister_Dialogs', ['Dialogs'],
                      kind='classes', deps=['Std', 'Classes'] + _VCL, late=True, legacy='uPSI_Dialogs.pas')
VCL_UNITS.add('Dialogs')
# constants a library takes of a unit that is no part of it, where its own units declare none of the name (snapshot.KEEP
# keeps them), each a constant of the script's type given: the root keys of Delphi's Windows, HKEYs as uPSI_Registry
# registered them (Delphi 7 to XE take no AddConstant of a Cardinal); Free Pascal's registry has its own
EXTRA_CONSTS = {'Registry': [('Windows', {n for n in snapshot.KEEP if n.startswith('HKEY_')}, 'HKEY')]}


for _k, _l in LIBS.items():
    _l.name = _k

# ------------------------------------------------------------------ the model of all target units


_LEGACY = None
_NAMES = {}
_LEGACY_NAMES = {}


def legacy_names(fn):
    """the upper-case script names of the routines of hand-written compile side fn"""
    if fn not in _LEGACY_NAMES:
        _LEGACY_NAMES[fn] = {r[0].upper() for r in legacy.load(fn)}
    return _LEGACY_NAMES[fn]


def lib_routines(name):
    """the upper-case names of the routines library name declares (its model's, before acceptance)"""
    if name not in _NAMES:
        _NAMES[name] = {g.key[1] for g in Emitter(LIBS[name]).groups if g.key[0] == 'R'}
    return _NAMES[name]


_SIGS = {}


def lib_routine_sigs(name):
    """(upper name, parameter types) -> spaces, of the routines library name declares (before acceptance)"""
    if name not in _SIGS:
        out = {}
        for g in Emitter(LIBS[name]).groups:
            if g.key[0] == 'R':
                for t, sset, d in g.variants:
                    key = (d.name.upper(), tuple(merge.norm(p.type) if p.type else '' for p in d.params))
                    out.setdefault(key, set()).update(sset)
        _SIGS[name] = out
    return _SIGS[name]


def legacy_owners():
    """upper-case run time name -> the hand-written compile sides that bound a routine under it"""
    global _LEGACY
    if _LEGACY is None:
        _LEGACY = {}
        for fn in legacy.FILES + list(legacy.PLUGINS):
            for sname, imp, types in legacy.load(fn):
                _LEGACY.setdefault(imp.upper(), set()).add(fn)
    return _LEGACY


# where the RTL is not Unicode (Delphi 7, FPC) Char, string and PChar are the Ansi ones, in the script too; the
# acceptance host is Delphi 13.2, so what it checks for those spaces is spelt so
_ANSI = {'char': 'AnsiChar', 'string': 'AnsiString', 'pchar': 'PAnsiChar'}


def ansi(text):
    return re.sub(r'(?i)\b(Char|string|PChar)\b', lambda m: _ANSI[m.group(1).lower()], text)


def unicode_in(sset):
    return any(spaces.BY_NAME[n].family == 'delphi' and spaces.BY_NAME[n].cv >= 20 for n in sset)


# the integer types a bound may take Low or High of
INT_RANGES = {'BYTE': (0, 255), 'SHORTINT': (-128, 127), 'WORD': (0, 65535), 'SMALLINT': (-32768, 32767),
              'CARDINAL': (0, 4294967295), 'LONGWORD': (0, 4294967295), 'INTEGER': (-2147483648, 2147483647),
              'LONGINT': (-2147483648, 2147483647), 'INT64': (-2 ** 63, 2 ** 63 - 1)}

# System's constants a bound may name
SYSTEM_CONSTS = {'MAXINT': 2147483647, 'MAXLONGINT': 2147483647, 'MAXWORD': 65535, 'MAXBYTE': 255,
                 'MAXSMALLINT': 32767, 'MAXSHORTINT': 127, 'MAXCARDINAL': 4294967295}

# parameter names PascalScript reads as its own (Chr(...)): a script's declaration calls them A<name>
PS_RESERVED_PARAMS = {'chr', 'ord'}


_INDEX = None
_CONSTS = None
_UNITS = {}                      # unit -> {space: its model}, of the index


def all_units():
    """every unit of the snapshots: the target units first (their declaration wins where another unit of the
    closure has one of the same name), then the rest of the closure; the late libraries' units last (a name another
    unit declares too is that one's to the others: Free Pascal's HKEY is Windows' to ComObj, not registry's)"""
    late = {u.lower() for x in LIBS.values() if x.late for u, _ in x.parts}
    seen = {t.lower(): t for t in snapshot.TARGETS}
    for sp in spaces.SPACES:
        d = os.path.join(spaces.HERE, 'api', sp.name)
        if os.path.isdir(d):
            for f in os.listdir(d):
                if f.endswith('.api'):
                    seen.setdefault(f[:-4].lower(), f[:-4])      # one unit, whatever its file's case
    first = [t for t in snapshot.TARGETS if t.lower() not in late]
    return first + sorted(v for k, v in seen.items() if v not in snapshot.TARGETS and k not in late) + \
        [v for k, v in seen.items() if k in late]


def _index():
    global _INDEX, _CONSTS
    if _INDEX is None:
        _INDEX, _CONSTS = {}, {}
        for u in all_units():
            units, groups = merge.merge(u)
            _UNITS[u] = units
            for g in groups:
                if g.key[0] == 'T' and g.key[1]:
                    _INDEX.setdefault(g.key[1], []).append((u, g, set(units)))
                elif g.key[0] == 'C':
                    for t, sset, d in g.variants:
                        if d.get('value') is not None and d.get('type') is None:
                            for sp in sset:
                                _CONSTS.setdefault(g.key[1], {}).setdefault(sp, d.value)


_VISIBLE = {}


def visible_units(lib):
    """the units, lower case, a library's own units see: System and their interfaces' uses, transitively, in any
    space"""
    if lib.name not in _VISIBLE:
        _index()
        by_lower = {u.lower(): u for u in _UNITS}
        seen = {'system'}
        todo = [p[0] for p in lib.parts]
        while todo:
            k = spaces.short(todo.pop()).lower()
            if k in seen:
                continue
            seen.add(k)
            for um in _UNITS.get(by_lower.get(k, ''), {}).values():
                todo.extend(um.uses)
        _VISIBLE[lib.name] = seen
    return _VISIBLE[lib.name]


def synedit_only_units():
    """the units, lower case, SynEdit's units see and no other library's"""
    if 'SYNEDIT_ONLY' not in _VISIBLE:
        others = set().union(*[visible_units(lib) for lib in LIBS.values() if lib.name != 'SynEdit'])
        _VISIBLE['SYNEDIT_ONLY'] = visible_units(LIBS['SynEdit']) - others
    return _VISIBLE['SYNEDIT_ONLY']


_NODES = {}


def node_in(u, sp, name):
    """unit u's own declaration of type name in space sp (a merged group keeps one space's node only)"""
    key = (u, sp)
    if key not in _NODES:
        _index()
        um = _UNITS.get(u, {}).get(sp)
        _NODES[key] = {} if um is None else {(x.name or '').upper(): x for x in um.decls
                                             if x.kind not in ('routine', 'const', 'var', 'property', 'field')}
    return _NODES[key].get(name.upper())


def type_index():
    """upper-case type name -> [(unit, Group, the unit's spaces)], every unit that declares it"""
    _index()
    return _INDEX


def const_index():
    """upper-case constant name -> {space: its value's text}, the untyped constants of every unit"""
    _index()
    return _CONSTS


def is_set_value(v, sset):
    """whether a constant's value is a set: a [...] outside a string literal (SynEdit's DefaultBrackets = '()[]{}'
    is a string), or another constant that is one in a space of sset (SynEdit.SYNEDIT_DEFAULT_OPTIONS =
    SynEditTypes.SYNEDIT_DEFAULT_OPTIONS); each value text once"""
    todo, seen = [v], set()
    while todo:
        x = todo.pop()
        if x in seen:
            continue
        seen.add(x)
        if '[' in re.sub(r"'(?:[^']|'')*'", "''", x):
            return True
        if re.fullmatch(r'[A-Za-z_][\w.]*', x):
            m = re.fullmatch(r'([A-Za-z_][\w.]*)\.([A-Za-z_]\w*)', x)
            if m:
                # Unit.Name: that unit's own constant (const_index has one per name and space, the other unit's alias
                # of it may be what it kept)
                for sp in sset:
                    um = _UNITS.get(spaces.short(m.group(1)), {}).get(sp)
                    todo.extend(d.value for d in (um.decls if um else ())
                                if d.kind == 'const' and (d.name or '').upper() == m.group(2).upper() and d.get('value'))
                continue
            vals = const_index().get(x.upper(), {})
            todo.extend(vals[sp] for sp in sset if sp in vals)
    return False


def const_eval(text, sp, depth=0):
    """the integer value of a constant expression in space sp (MAX_PATH - 1), or None"""
    if depth > 12:
        return None
    expr = re.sub(r'\$([0-9A-Fa-f]+)', lambda m: str(int(m.group(1), 16)), text)
    ops = {'DIV': '//', 'MOD': '%', 'SHL': '<<', 'SHR': '>>', 'AND': '&', 'OR': '|', 'XOR': '^', 'NOT': '~'}

    def sub(m):
        w = m.group(0)
        u = bare(w).upper()
        if u in ops:
            return ' %s ' % ops[u]
        if u in SYSTEM_CONSTS:
            return str(SYSTEM_CONSTS[u])
        v = const_index().get(u, {}).get(sp)
        r = None if v is None else const_eval(v, sp, depth + 1)
        if r is None:
            raise KeyError(w)
        return '(%d)' % r
    try:
        expr = re.sub(r'[A-Za-z_][\w.]*', sub, expr)
        v = eval(expr, {'__builtins__': {}})
    except Exception:  # noqa: BLE001
        return None
    return v if isinstance(v, int) else None


_ENUM_OF = None


def enum_of(value, any_=False):
    """the enum type a value belongs to (maManual: TMenuItemAutoFlag), if one type of the snapshots has it; with
    any_, whether some enum has it (the LCL's psSolid is FPCanvas' and Delphi's)"""
    global _ENUM_OF
    if _ENUM_OF is None:
        _ENUM_OF = {}
        for n, hits in type_index().items():
            for u, g, uni in hits:
                for t, sset, d in g.variants:
                    if d.kind == 'enum':
                        for x, v in d.items:
                            _ENUM_OF.setdefault(x.upper(), set()).add(d.name)
    v = bare(value.strip()).upper()
    names = _ENUM_OF.get(v, set())
    if any_:
        return bool(names)
    return next(iter(names)) if len(names) == 1 else None


def empty_record(t, sset):
    """whether type t is a record of no fields in every space of sset (Messages' TDWordFiller on Win32)"""
    if not isinstance(t, str) or not re.fullmatch(r'[\w.]+', t.strip()):
        return False
    n = bare(t.strip()).upper()
    # each space's own declaration: the merge keeps a record's fields apart (Win64's Filler is Win32's nothing)
    hit = [node_in(u, sp, n) for u, g, _ in type_index().get(n, []) for sp in sset if sp in g.spaces()]
    hit = [d for d in hit if d is not None and d.kind == 'record']
    return bool(hit) and all(not d.fields and d.get('variant') is None for d in hit)


def enum_flags(flags):
    """an enum's registration flags for psaccept's T command"""
    return ','.join((['scoped'] if flags.get('scoped') else []) +
                    (['minenum=%d' % flags['minenum']] if flags.get('minenum', 1) != 1 else []))


_LCL = {}


def pointer_type(n, depth=0):
    """whether type name n is a pointer in the model: Pointer, a ^T, or an alias of one"""
    n = bare(n).upper()
    if n == 'POINTER':
        return True
    if depth > 8:
        return False
    for u, g, _ in type_index().get(n, []):
        for x, ss, d in g.variants:
            if d.kind == 'pointer':
                return True
            if d.kind in ('alias', 'strong') and isinstance(d.get('target'), str) and pointer_type(d.target, depth + 1):
                return True
    return False


def lcl_spaces(u):
    """the Free Pascal spaces whose unit u is the LCL's (its snapshot's source is under lazarus/)"""
    if u not in _LCL:
        out = set()
        for sp in spaces.SPACES:
            if sp.family == 'fpc':
                f = os.path.join(spaces.HERE, 'api', sp.name, u + '.api')
                if os.path.isfile(f):
                    with open(f, encoding='utf-8') as h:
                        h.readline()
                        if ' lazarus/' in h.readline():
                            out.add(sp.name)
        _LCL[u] = out
    return _LCL[u]


_LATE_ROOT = {}


def late_root_spaces(u):
    """the Free Pascal spaces whose unit u comes from a folder of spaces.LATE_ROOTS (its snapshot's source)"""
    if u not in _LATE_ROOT:
        out = set()
        for sp in spaces.SPACES:
            f = os.path.join(spaces.HERE, 'api', sp.name, u + '.api')
            if sp.family == 'fpc' and os.path.isfile(f):
                with open(f, encoding='utf-8') as h:
                    h.readline()
                    src = h.readline()
                if any(' %s/' % r in src for r in spaces.LATE_ROOTS):
                    out.add(sp.name)
        _LATE_ROOT[u] = out
    return _LATE_ROOT[u]


_FIRST = None


def late_first_spaces(u, n, later):
    """the spaces where unit u (no target) has its declaration of name n for a unit of later only, a late library's
    after the one emitted (api/<space>/first.txt): the library takes none there (Dialogs' LONG_PTR of Win32)"""
    global _FIRST
    if _FIRST is None:
        _FIRST = {}
        for sp in spaces.SPACES:
            f = os.path.join(spaces.HERE, 'api', sp.name, 'first.txt')
            if os.path.isfile(f):
                with open(f, encoding='utf-8') as h:
                    for line in h:
                        un, dn, t = line.rstrip('\n').split('\t')
                        _FIRST.setdefault((un.upper(), dn.upper()), {})[sp.name] = t.upper()
    return {s for s, t in _FIRST.get((u.upper(), n.upper()), {}).items() if t in later}


def enum_subrange(t, sset):
    """whether type t is a subrange of an enum's values in spaces sset (TBorderStyle = bsNone..bsSingle)"""
    if not isinstance(t, str) or not re.fullmatch(r'[\w.]+', t):
        return False
    for u, g, _ in type_index().get(bare(t).upper(), []):
        for sp in sset:
            d = node_in(u, sp, bare(t)) if sp in g.spaces() else None
            if d is not None and d.kind == 'subrange' and enum_of(d.low):
                return True
    return False


def renamed(m, text, k):
    """text with the member's own types under their script (k = 0) or Delphi (k = 1) names"""
    for n, names in getattr(m, 'ren', {}).items():
        text = re.sub(r'(?i)(?<![\w.])%s\b' % re.escape(n), names[k], text)
    return text


def enum_type(name):
    """whether type name is an enumeration in some space"""
    return any(d.kind == 'enum' for u, g, _ in type_index().get(bare(name).upper(), []) for t, ss, d in g.variants)


def scoped_enum(name):
    """whether enum type name is declared scoped in some space (System.UITypes' TFontPitch)"""
    return any(d.kind == 'enum' and d.scoped for u, g, _ in type_index().get(bare(name).upper(), [])
               for t, ss, d in g.variants)


def record_const(v, depth=0):
    """whether v names a constant of a record (clBlack = TColors.Black, TColors = TColorRec): its value is the
    host's, as any constant's; an enum's value under another name is not (no AddConstant takes an enum)"""
    if '.' not in v or depth > 4:
        return False
    for u, g, uni in type_index().get(bare(v.rsplit('.', 1)[0]).upper(), []):
        for t, sset, d in g.variants:
            if d.kind == 'record' or d.kind in ('alias', 'strong') and record_const(d.target + '.x', depth + 1):
                return True
    return False


def lit(text, width=200):
    """a Pascal string literal of text, in pieces Delphi 7 takes (at most 255 characters each)"""
    chunks = [text[i:i + width] for i in range(0, len(text), width)] or ['']
    return ' +\n      '.join("'%s'" % c.replace("'", "''") for c in chunks)


# types a script's engine treats by name (a TDateTime goes into a Variant as a date): registered as its base type
# with the name exported, as the hand-written units did
SPECIAL = {'TDATETIME': ('TDateTime', 'btDouble'), 'TDATE': ('TDate', 'btDouble'), 'TTIME': ('TTime', 'btDouble'),
           'COMP': ('Comp', 'btS64')}


def split_top(text):
    """a list's items at the top level of brackets: '1..12, TFoo' into two"""
    out, depth, cur = [], 0, ''
    for ch in text:
        if ch in '([':
            depth += 1
        elif ch in ')]':
            depth -= 1
        if ch == ',' and depth == 0:
            out.append(cur)
            cur = ''
        else:
            cur += ch
    return out + [cur]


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
        self.units, self.groups, self.part_units = None, [], []
        for unit, which in lib.parts:
            units, groups = merge.merge(unit)
            fam = lib.part_family.get(unit)
            if fam:
                # a part of one compiler's spaces only (Delphi's MaskUtils: the LCL's MaskEdit has its own)
                units = {sp: u for sp, u in units.items() if spaces.BY_NAME[sp].family == fam}
                for g in groups:
                    g.variants = [v for v in ([t, {s for s in ss if spaces.BY_NAME[s].family == fam}, d]
                                              for t, ss, d in g.variants) if v[1]]
                groups = [g for g in groups if g.variants]
            self.part_units.append((unit, units))
            if self.units is None:
                self.units = units
            for g in groups:
                if which is None or which(g):
                    g.unit = unit
                    self.groups.append(g)
        # the spaces of every part: Mask is Delphi's Mask and MaskUtils and the LCL's MaskEdit
        self.universe = set().union(*[set(units) for _, units in self.part_units])
        self.nesting = {}        # (nested type, spaces) -> registered (True while it is being made)
        self.types = []          # [(name, ps decl, spaces, flags)] in registration order
        self.typed = {}          # upper name -> True when registered (or being), False when it cannot be
        self.loss = []           # (what, why)
        self.items = []          # ('C'|'F', ...) see below
        self.proc_types = set()  # upper names of the procedural types: no parameter of a routine bound here

    def lose(self, what, why):
        self.loss.append((what, why))

    def foreign(self, u):
        """a type of unit u is registered only where the compiler has none of that name yet: u is not this
        library's, or another library's too (SysUtils', which the date and time library shares)"""
        if u not in [p[0] for p in self.lib.parts]:
            return True
        return any(u in [p[0] for p in o.parts] for k, o in LIBS.items() if k != self.lib.name)

    # a type name a declaration uses: True where PascalScript has it or it gets registered here
    def need(self, name, owner_spaces):
        n = bare(name).upper()
        if n in PS_TYPES or n in PS_INTERFACES:
            return True
        if n in self.typed:
            return self.typed[n]
        if n in SPECIAL:
            self.typed[n] = True
            name, bt = SPECIAL[n]
            hit = type_index().get(n)
            sset = set(s.name for s in spaces.SPACES) if not hit else set().union(*[set(g.spaces()) for u, g, _ in hit])
            self.types.append((name, 'Int64' if bt == 'btS64' else 'Double', sset, {'base': bt}, True, sset))
            return True
        if n in INTRINSIC:
            self.typed[n] = True
            self.types.append((bare(name), INTRINSIC[n], set(s.name for s in spaces.SPACES), {}, True,
                               set(s.name for s in spaces.SPACES)))
            return True
        # a library other than SynEdit takes no type of a unit only SynEdit sees (its TDropFilesEvent is no type of the
        # VCL's Forms), as one of the RTL takes none of the LCL below
        own = synedit_only_units() if self.lib.name != 'SynEdit' else set()
        hit = [h for h in type_index().get(n, []) if h[0].lower() not in own] or None
        if hit and self.lib.late:
            # its own units' first, as a target's are (all_units has the late ones last)
            mine = {p[0].lower() for p in self.lib.parts}
            hit = sorted(hit, key=lambda h: h[0].lower() not in mine)
        if hit is None:
            self.typed[n] = False
            return False
        self.typed[n] = True             # a recursion through itself is fine
        ok_any = False
        covered = set()                  # a space takes the first unit's declaration of the name
        later = late_units() - lib_units(self.lib)
        for u, g, uni in hit:
            # a library of the RTL takes no type of the LCL (Free Pascal Linux' HINST is LCLType's only)
            ex = set() if self.lib.unit in VCL_UNITS else lcl_spaces(u)
            if u.upper() in later:
                # nor one of a late library after it where only a late root has its unit (Free Pascal's registry
                # declares an HKEY of Linux: none of ComObj)
                ex = ex | late_root_spaces(u)
            if later:
                # nor a declaration the snapshot keeps in a space for such a library only
                ex = ex | late_first_spaces(u, n, later)
            if ex:
                c2 = covered | ex
                ok_any = self.need_group(n, u, g, uni, c2) or ok_any
                covered |= c2 - ex
            else:
                ok_any = self.need_group(n, u, g, uni, covered) or ok_any
        self.typed[n] = ok_any
        return ok_any

    def need_group(self, n, u, g, uni, covered=None):
        covered = set() if covered is None else covered
        ok_any = False
        for t, sset, d in g.variants:
            sset = sset - covered
            if not sset:
                continue
            if d.kind in ('alias', 'strong') and bare(d.target).upper() == n:
                # TFPUPrecisionMode = System.TFPUPrecisionMode: the other unit's declaration is registered for
                # these spaces, or the name is not
                continue
            if d.kind == 'record':
                done = self.need_record(n, u, sset, uni)
                covered |= done
                ok_any = ok_any or bool(done)
                continue
            if d.kind == 'proc':
                d = self.exc_free(d)
            decl, flags = self.ps_type(d, sset)
            if decl is None:
                self.lose('type ' + d.name, flags)
                continue
            if d.kind == 'set' and d.of.strip().startswith('('):
                # a script's set needs a named enum: TReplaceFlags = set of (rfReplaceAll, rfIgnoreCase) gets
                # TReplaceFlag, as Delphi 12 and the hand-written unit call it
                en = d.name[:-1] if d.name.endswith('s') else d.name + 'Item'
                if en.upper() in type_index():
                    self.need(en, sset)
                self.typed.setdefault(en.upper(), True)
                self.add_type(en, d.of.strip(), sset, {}, self.foreign(u), uni)
                decl = 'set of ' + en
            # the types it is made of: an enum has none, an array's bounds are constants, a procedural
            # type's parameter names are none
            if d.kind in ('enum', 'record') or d.kind == 'set' and d.of.strip().startswith('('):
                deps = []                    # a record's field types are registered as it is made
            elif d.kind == 'proc':
                deps = [n for x in [p.type for p in d.params] + [d.result or ''] for n in names_in(x)]
            else:
                deps = names_in(d.of if d.kind == 'array' else decl)
            if not all(self.need(x, sset) for x in deps if x.upper() != n):
                self.lose('type ' + d.name, 'uses a type not imported: ' + decl)
                continue
            if d.kind == 'proc':
                self.proc_types.add(n)
            self.add_type(d.name, decl, sset, flags, self.foreign(u), uni)
            covered |= sset
            ok_any = True
        return ok_any

    def exc_free(self, d):
        """procedural type d as a script declares it (a class library's: Exception's classes as TObject)"""
        return d

    def add_type(self, name, decl, sset, flags, foreign, uni):
        # one registration for the variants a script sees alike (TStringDynArray of Types and of SysUtils)
        for i, t in enumerate(self.types):
            if t[0] == name and t[1] == decl and t[3] == flags:
                self.types[i] = (name, decl, t[2] | sset, flags, foreign or t[4], t[5] | uni)
                return
        self.types.append((name, decl, sset, flags, foreign, uni))

    def ps_type(self, d, sset=None):
        """(the declaration PascalScript takes for type d in spaces sset, flags) or (None, why)"""
        k = d.kind
        flags = {}
        sset = sset or self.universe
        if k == 'record':
            return self.record_decl(d, sset or self.universe)
        if k == 'enum':
            flags = {'scoped': d.scoped, 'minenum': d.minenum}
            # a value that names constants (TStandardGesture's sgLeft = sgiLeft, TWheelRouting's
            # MOUSEWHEEL_ROUTING_FOCUS) is their number: the script's compiler registers the type before them
            items = []
            for x, v in d.items:
                if v is not None and not re.fullmatch(r'-?\d+', v.strip()) and sset:
                    vals = {const_eval(v, sp) for sp in sset}
                    if len(vals) == 1 and None not in vals:
                        v = str(vals.pop())
                items.append((x, v))
            if items != list(d.items):
                d = pasread.Node('enum', d.name, items=items, scoped=d.scoped, minenum=d.minenum)
            return pasread.render_type_inline(d), flags
        if k in ('alias', 'strong'):
            t = d.target
            m = re.fullmatch(r'(?:System\.)?TArray<\s*([\w.]+)\s*>', t)
            if m:
                return 'array of ' + bare(m.group(1)), flags
            if re.search(r'[<>^]|\bstring\s*\[', t):
                return None, 'no such type in a script: ' + t
            return bare(t) if re.fullmatch(r'[\w.]+', t) else t, flags
        if k == 'set':
            of = d.of.strip()
            return 'set of ' + (of if of.startswith('(') else bare(of)), flags
        if k == 'proc':
            if d.reference or d.ofobject:
                return None, 'a method or reference type is not imported yet'
            if any(not isinstance(p.type, str) for p in d.params) or not isinstance(d.result, (str, type(None))):
                return None, 'an inline type in a procedural type'
            return pasread.render_type_inline(d), flags
        if k == 'subrange':
            base = self.subrange_base(d)
            if base is None:
                lo, hi = enum_of(d.low), enum_of(d.high)
                if lo and lo == hi:
                    return lo, flags
                return None, 'a subrange of no known bounds: %s..%s' % (d.low, d.high)
            return base, flags
        if k == 'array':
            if not d.dims:
                return 'array of ' + bare(d.of), flags
            dims = [self.dim(x, sset) for x in d.dims]
            if None in dims:
                return None, 'an array of bounds not known: [%s]' % ', '.join(d.dims)
            return 'array[%s] of %s' % (', '.join(dims), bare(d.of)), flags
        return None, 'a %s type is not imported yet' % k

    # ------------------------------------------------------------------ records

    def need_record(self, n, u, sset, uni):
        """record n of unit u, made from each space's own declaration (the merge keeps the fields apart, D7's
        TFormatSettings has another order than 13.2's); the spaces that got it"""
        by, bad = {}, {}
        for sp in sorted(sset):
            node = node_in(u, sp, n)
            if node is None or node.kind != 'record':
                continue
            decl, why = self.record_decl(node, {sp})
            if decl is None:
                bad.setdefault(why, []).append(sp)
                continue
            by.setdefault(decl, set()).add(sp)
            name = node.name
        for why, sps in bad.items():
            self.lose('type %s (%s)' % (n, ', '.join(sps)), why)
        for decl, ss in by.items():
            self.add_type(name, decl, ss, {}, self.foreign(u), uni)
        return set().union(*by.values()) if by else set()

    def record_decl(self, d, sset):
        """the script's record d: every field in its order, the private ones too (they are its layout), the
        variant part; the types they name registered first, a nested one under its own name (TFormatSettings'
        TEraInfo). A script lays a record out as its compiler does (Build 24), so the declaration needs no
        padding. Methods and properties are not imported yet."""
        align = d.get('align') or 8
        packed = bool(d.get('packed')) or align == 1
        nested = {m.name.upper(): m for m in d.members
                  if m.kind not in ('routine', 'property', 'const', 'field', 'var') and m.name}
        parts = []
        for f in d.fields:
            if f.get('cls') or f.get('static'):
                continue
            if empty_record(f.type, sset):
                continue        # a field of no size (TWMKey's MsgFiller: TDWordFiller on Win32) changes no offset
            t = self.field_type(f.type, sset, nested)
            if t is None:
                return None, 'a field of a type not imported: %s: %s' % (
                    f.name, f.type if isinstance(f.type, str) else pasread.render_type_inline(f.type))
            parts.append('%s: %s;' % (f.name, t))
        if d.get('variant') is not None:
            v = self.variant_decl(d.variant, sset, nested)
            if v is None:
                return None, 'a variant part of a type not imported'
            parts.append(v)
        if not packed and align < 8:
            return None, 'aligned to %d, which a script\'s record is not' % align
        if not parts:
            return None, 'a record of no fields'

        if any(m.kind in ('routine', 'property') for m in d.members):
            self.lose('methods and properties of %s' % d.name, 'not imported yet')
        return ('packed record ' if packed else 'record ') + ' '.join(parts) + ' end', {}

    def variant_decl(self, v, sset, nested):
        arms = []
        for a in v.arms:
            fs = []
            for f in a.fields:
                if empty_record(f.type, sset):
                    continue    # of no size: TMessage's WParamFiller on Win32
                t = self.field_type(f.type, sset, nested)
                if t is None:
                    return None
                fs.append('%s: %s' % (f.name, t))
            if a.variant is not None:
                sub = self.variant_decl(a.variant, sset, nested)
                if sub is None:
                    return None
                fs.append(sub)
            arms.append('%s: (%s);' % (a.labels.strip(), '; '.join(fs)))
        tt = self.field_type(v.type, sset, nested)
        if tt is None:
            return None
        return 'case %s%s of %s' % (v.name + ': ' if v.name else '', tt, ' '.join(arms))

    def field_type(self, t, sset, nested):
        """the script's text of a field's type, its named types registered; None where a script has none"""
        if not isinstance(t, str):
            if t.kind == 'record':
                decl, why = self.record_decl(t, sset)
                return decl
            return None
        tt = t.strip()
        m = re.fullmatch(r'(packed\s+)?array\s*(?:\[(.*)\])?\s+of\s+(.+)', tt, re.S | re.I)
        if m:
            of = self.field_type(m.group(3), sset, nested)
            if of is None:
                return None
            if not m.group(2):
                return 'array of ' + of
            dims = [self.dim(x, sset) for x in split_top(m.group(2))]
            if None in dims:
                return None
            return '%sarray[%s] of %s' % ('packed ' if m.group(1) else '', ', '.join(dims), of)
        m = re.fullmatch(r'set\s+of\s+([\w.]+)', tt, re.I)
        if m:
            return 'set of ' + bare(m.group(1)) if self.need(m.group(1), sset) else None
        if tt.startswith('^'):
            return 'Pointer'
        m = re.fullmatch(r'(?:System\.)?TArray<\s*([\w.]+)\s*>', tt)
        if m:
            of = self.field_type(m.group(1), sset, nested)
            return None if of is None else 'array of ' + of
        if not re.fullmatch(r'[\w.]+', tt):
            return None
        n = bare(tt).upper()
        if n in nested:
            return bare(tt) if self.need_nested(nested[n], sset) else None
        if self.need(tt, sset):
            return bare(tt)
        # a typed pointer is a Pointer to a script, of its size (PExceptionRecord, and its aliases in other units)
        kinds = {d.kind for u, g, _ in type_index().get(n, []) for x, ss, d in g.variants}
        if 'pointer' in kinds and kinds <= {'pointer', 'alias'}:
            return 'Pointer'

        return None

    def need_nested(self, m, sset):
        """a type declared in a record: registered under its own name"""
        key = (m.name.upper(), tuple(sorted(sset)))
        if key in self.nesting:
            return self.nesting[key]
        self.nesting[key] = True
        decl, flags = self.ps_type(m, sset)
        if decl is None:
            self.lose('type ' + m.name, flags)
            self.nesting[key] = False
            return False
        self.add_type(m.name, decl, sset, flags, True, sset)
        self.typed.setdefault(m.name.upper(), True)
        return True

    def dim(self, x, sset):
        """an array's index: an ordinal type, or a range of constants, evaluated (the same in every space)"""
        x = x.strip()
        if re.fullmatch(r'[A-Za-z_][\w.]*', x):
            return bare(x) if self.need(x, sset) else None
        if '..' not in x:
            return None
        out = set()
        for sp in sset:
            lo, hi = x.split('..', 1)
            a, b = const_eval(lo, sp), const_eval(hi, sp)
            if a is None or b is None:
                return None
            out.add('%d..%d' % (a, b))
        # ponytail: one bound for all of a variant's spaces; a bound that differs between them is not imported
        return out.pop() if len(out) == 1 else None

    def subrange_base(self, d):
        """the ordinal type a subrange is laid out as, Delphi's rule: the smallest that holds both bounds"""
        def val(x):
            x = x.strip()
            m = re.fullmatch(r'(?i)(low|high)\s*\(\s*(\w+)\s*\)', x)
            if m and m.group(2).upper() in INT_RANGES:
                return INT_RANGES[m.group(2).upper()][m.group(1).lower() == 'high']
            v = pasread.const_value(x, SYSTEM_CONSTS)
            if isinstance(v, int):
                return v
            m = re.fullmatch(r'-\s*(\$?\w+)', x)
            if m:
                v = pasread.const_value(m.group(1), SYSTEM_CONSTS)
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

    def twins(self):
        """where Free Pascal's WideString is its UnicodeString (Linux), an overload of each is one routine twice,
        and no procedural constant takes either (measured): those spaces go without both"""
        eq = [x.name for x in spaces.SPACES if 'FPC_WIDESTRING_EQUAL_UNICODESTRING' in x.predefined()[0]]
        byname = {}
        for g in self.groups:
            if g.key[0] == 'R':
                for i in range(len(g.variants)):
                    byname.setdefault(g.key[1], []).append((g, i))

        def norm(t):
            return merge.norm(t).replace('widestring', 'unicodestring') if isinstance(t, str) else repr(t)
        for name, entries in byname.items():
            for sp in eq:
                seen = {}
                for g, i in entries:
                    t, sset, d = g.variants[i]
                    if sp in sset:
                        k = (tuple((p.mode or '', norm(p.type)) for p in d.params), norm(d.result or ''))
                        seen.setdefault(k, []).append((g, i))
                for k, twins in seen.items():
                    if len(twins) < 2:
                        continue
                    for g, i in twins:
                        t, sset, d = g.variants[i]
                        g.variants[i] = (t, sset - {sp}, d)
                        self.lose('%s (%s)' % (pasread.render_routine(d), sp),
                                  'WideString is UnicodeString there: the overload of each is one routine twice')

    def name_routines(self):
        """the run time name of each routine's overloads"""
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
        for sname, imp, types in legacy.load(self.lib.legacy):
            old.setdefault(tuple(types), []).append((sname.upper(), imp))
        for name, gs in ordinal.items():
            gs.sort(key=lambda g: (first(g), str(g.key)))
            used = {}                   # upper name -> the spaces it is bound in: one name per routine there
            for g in gs:
                types = tuple(t for _, _, t in g.key[2][3])
                g.import_name, g.alias = None, None
                for sname, imp in old.get(types, []):
                    if sname == name or (sname[:-1] == name and sname[-1] in 'FS_DAB'):
                        if not used.get(imp.upper(), set()) & g.spaces():
                            used.setdefault(imp.upper(), set()).update(g.spaces())
                            if len(legacy_owners()[imp.upper()]) > 1:
                                # two hand-written units bound a routine so (IfThen of Math and of StrUtils):
                                # the run time keeps the old name for each, it loads where one of them is
                                # registered, and new bytecode names the unit's own
                                g.import_name, g.alias = '%s.%s' % (g.unit, imp), imp
                            else:
                                g.import_name = imp
                            break
            # one that had none is named by its unit, so no other library's can be taken for it
            for g in gs:
                if g.import_name is None:
                    k = 1
                    while used.get(name if k == 1 else '%s$%d' % (name, k), set()) & g.spaces():
                        k += 1
                    n = name if k == 1 else '%s$%d' % (name, k)
                    used.setdefault(n, set()).update(g.spaces())
                    g.import_name = '%s.%s' % (g.unit, n)
                # an overload too where another library has the name (RandomFrom of Math and of StrUtils): a
                # routine registered without overload hides those registered before it
                g.overloaded = len(gs) > 1 or any(name in lib_routines(o) for o in LIBS if o != self.lib.name)

    def collect(self):
        self.twins()
        self.name_routines()
        consts = legacy.load_consts(self.lib.legacy)
        for g in self.groups:
            k = g.key[0]
            if k == 'C' or k == 'V' and g.key[1] in consts:
                # an initialized variable the hand-written unit registered as a constant (Delphi's
                # ApproxDaysPerMonth: Double = 30.4375 is one, FPC's a typed constant): its value
                self.const(g)
            elif k == 'R':
                self.routine(g)
            elif k == 'T':
                for t, sset, d in g.variants:
                    if d.kind in ('enum', 'set', 'subrange', 'alias', 'strong', 'array', 'record', 'proc'):
                        self.need(d.name, None)

    def const(self, g):
        for t, sset, d in g.variants:
            if d.get('value') is None:
                self.lose('const ' + d.name, 'a variable without a value')
                continue
            # a typed constant of a simple type is a value too (MinDateTime: TDateTime = -657434.0)
            if d.type is not None and not (isinstance(d.type, str) and bare(d.type).upper() in SIMPLE_TYPED):
                self.lose('const ' + d.name, 'a typed constant is not imported yet')
                continue
            cls = merge.const_class(d.value)
            v = d.value.strip()
            # an expression the host's compiler evaluates (NaN = 0.0 / 0.0, OneHour = TDateTime(1) / HoursPerDay)
            # goes through AddConstant's overload of its type, as a literal does; a set does not
            if is_set_value(v, sset):
                self.lose('const ' + d.name, 'a set constant is not imported yet: ' + v)
                continue
            if re.fullmatch(r'[A-Za-z_][\w.]*', v) and v.lower() not in ('true', 'false') and \
                    bare(v).upper() not in const_index() and bare(v).upper() not in SYSTEM_CONSTS and \
                    not record_const(v):
                self.lose('const ' + d.name, 'a constant of an enumeration is not imported yet: ' + v)
                continue
            self.items.append(('C', d.name, cls, sset, g.unit))

    def routine(self, g):
        for t, sset, d in g.variants:
            if not sset:
                continue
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
                        if bare(n).upper() in self.proc_types and \
                                bare(n).upper() not in getattr(self, 'event_types', ()):
                            bad = 'a procedural parameter: native code cannot call a script routine'
                            break
                    if bad:
                        break
            if bad is None and any(merge.norm(p.type) == 'comp' and p.mode in ('var', 'out') for p in d.params):
                bad = 'a Comp by reference: a script\'s Comp is an Int64'
            if bad:
                self.lose(what, bad)
                continue
            d.home = g.unit
            self.items.append(('F', d, sset, g.import_name, g.overloaded, g.alias))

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
            name = 'A' + p.name if p.name.lower() in PS_RESERVED_PARAMS else p.name
            s = (p.mode + ' ' if p.mode else '') + name + ': ' + (bare(p.type) if re.fullmatch(r'[\w.]+', p.type)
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
    def comp_bridge(d, n, qual):
        """B<n>: d with an Int64 for each Comp, as a script passes it"""
        ps, args = [], []
        for p in d.params:
            t = 'Int64' if merge.norm(p.type) == 'comp' else p.type
            ps.append((p.mode + ' ' if p.mode else '') + p.name + ': ' + t)
            args.append(p.name)
        call = '%s(%s)' % (qual, ', '.join(args)) if args else qual
        head = '%s B%d%s' % (d.rkind, n, '(' + '; '.join(ps) + ')' if ps else '')
        if d.result is None:
            return '%s; begin %s; end;' % (head, call)
        if merge.norm(d.result) == 'comp':
            return '%s: Int64; begin Result := Trunc(%s); end;' % (head, call)
        return '%s: %s; begin Result := %s; end;' % (head, d.result, call)

    def qualified(self, t, sset, home=None):
        """type name t, qualified by its unit where two units the binding unit uses declare it there (Linux'
        UnixType has a TTime = Int64 of its own beside System's): the library's own, else System's. home: the unit
        whose declaration names t (a library of several units: SynEditMiscClasses sees Graphics' TBitmap)"""
        if not hasattr(self, '_used'):
            self._used = self.uses()
        m = re.fullmatch(r'([A-Za-z_][\w.]*)\.([A-Za-z_]\w*)', t)
        if m:
            unit = spaces.short(m.group(1)).lower()
            if all(any(n.lower() == unit and sp in ss for n, ss in self._used) for sp in sset):
                return t
            t = m.group(2)                    # Delphi 10's StdCtrls names it so, its uses have no UITypes
        if not re.fullmatch(r'[A-Za-z_]\w*', t):
            return t
        hits = type_index().get(t.upper(), [])
        per = []                              # for each space: the used units that declare t there
        for sp in sset:
            used = {n.lower() for n, ss in self._used if sp in ss} | {'system'}
            per.append({u for u, g, _ in hits if u.lower() in used and sp in g.spaces()})
        if all(len(x) < 2 for x in per):
            return t
        both = set.intersection(*per)
        if not both:
            return t                          # ponytail: no unit has it in every space of the variant
        # the one the library's unit sees (the LCL's Forms: LMessages' TWindowPos, not LCLType's)
        sc = {self.scope_unit(t, sp, home) for sp in sset}
        hit = [u for u in both if len(sc) == 1 and u.lower() == (next(iter(sc)) or '').lower()]
        if hit:
            return '%s.%s' % (hit[0], t)
        pref = [p[0] for p in self.lib.parts] + ['System'] + list(snapshot.TARGETS)
        # by name among the rest: a set's order is the hash seed's (Buttons' TImageIndex of ImgList and of UITypes)
        return '%s.%s' % (min(both, key=lambda u: (pref.index(u) if u in pref else len(pref), u)), t)

    def scope_unit(self, t, sp, home=None):
        """the unit whose type t the library's (first) unit, or home, sees in space sp: its own, else the last unit
        of its interface's uses that declares t; None where it has no model there"""
        home = home or self.lib.parts[0][0]
        um = _UNITS.get(home, {}).get(sp)
        if um is None:
            return None
        if node_in(home, sp, t) is not None:
            return home
        for x in reversed(um.uses):
            for n in (spaces.short(x), x):
                if node_in(n, sp, t) is not None:
                    return n
        return None

    def native_type(self, d, sset):
        """the procedural type of d's own signature, for the typed constant that binds it"""
        ps = []
        for p in d.params:
            ps.append((p.mode + ' ' if p.mode else '') + p.name + ': ' + self.qualified(p.type, sset, d.home))
        s = d.rkind
        if ps:
            s += '(' + '; '.join(ps) + ')'
        if d.result is not None:
            s += ': ' + self.qualified(d.result, sset, d.home)
        cc = [x for x in d.dirs if x in pasread.CALLCONV]
        if cc:
            s += '; ' + cc[0]
        return s, (cc[0] if cc else 'register')

    # ------------------------------------------------------------------ acceptance

    def accept(self):
        """run the candidates through psaccept, once per space with what that space has (the variants of other
        spaces may clash with them: SearchBuf's default against Free Pascal's form without it); a space that
        refuses one goes without it"""
        build_accept()
        refused = {}                                 # ('T'|'F', index) -> {space: message}
        d = os.path.join(spaces.HERE, 'loss')
        os.makedirs(d, exist_ok=True)
        for sp in sorted(self.universe):
            uni = unicode_in({sp})
            cmds, refs = [], []
            for i, (name, decl, sset, flags, foreign, u) in enumerate(self.types):
                if sp not in sset:
                    continue
                if flags.get('base'):
                    cmds.append('B %s|%s' % (name, flags['base']))
                else:
                    cmds.append('T %s|%s|%s' % (name, decl if uni else ansi(decl), enum_flags(flags)))
                refs.append(('T', i))
            for i, it in enumerate(self.items):
                if it[0] == 'F' and sp in it[2]:
                    decl = self.ps_decl(it[1], it[4])
                    cmds.append('F %s|%s' % (decl if uni else ansi(decl), it[3]))
                    refs.append(('F', i))
            p = os.path.join(d, '%s.%s.cmd' % (self.lib.name, sp))
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write('\n'.join(cmds) + '\n')
            subprocess.run([ACCEPT, p], check=True, timeout=300)
            res = [x for x in open(p[:-4] + '.out', encoding='utf-8').read().splitlines() if not x.startswith('#')]
            assert len(res) == len(refs), (sp, len(res), len(refs))
            for ref, r in zip(refs, res):
                if r != 'OK':
                    refused.setdefault(ref, {})[sp] = r
        types, items = [], []
        for i, t in enumerate(self.types):
            bad = refused.get(('T', i), {})
            if bad:
                self.lose('type %s (%s)' % (t[0], ', '.join(sorted(bad))), 'PascalScript refuses %s: %s'
                          % (t[1], sorted(bad.values())[0]))
            if t[2] - set(bad):
                types.append((t[0], t[1], t[2] - set(bad)) + t[3:])
        for i, it in enumerate(self.items):
            if it[0] != 'F':
                items.append(it)
                continue
            bad = refused.get(('F', i), {})
            if bad:
                self.lose('%s (%s)' % (pasread.render_routine(it[1]), ', '.join(sorted(bad))),
                          'PascalScript refuses %s: %s' % (self.ps_decl(it[1], it[4]), sorted(bad.values())[0]))
            if it[2] - set(bad):
                items.append(it[:2] + (it[2] - set(bad),) + it[3:])
        self.types, self.items = types, items

    # ------------------------------------------------------------------ the units

    def uses(self):
        """the units the binding constants need: the library's unit and those its interface uses, each with
        the spaces it is used in"""
        have = {}
        for unit, units in self.part_units:
            for sn, u in units.items():
                # Free Pascal has no unit scopes: the LCL's System.UITypes is not found as UITypes
                fpc = spaces.BY_NAME[sn].family == 'fpc'
                for n in [unit] + [x if fpc and '.' in x else spaces.short(x) for x in u.uses]:
                    have.setdefault(n.lower(), [n, set()])[1].add(sn)
        out = []
        # the library's own units last: a name they declare wins over another unit's (Linux' UnixType has a
        # TTime = Int64 of its own)
        own = [p[0].lower() for p in self.lib.parts][::-1]
        for key, (n, sset) in sorted(have.items(), key=lambda kv: own.index(kv[0]) + 1 if kv[0] in own else 0):
            if key in ('system', 'sysinit'):
                continue
            out.append((n, sset))
        return out

    def uses_lines(self):
        """the uses clause: each unit under the guard of its spaces, its comma inside the guard; the library's
        own units last, which every space has"""
        lines = ['uses']
        us = self.uses()
        own = {p[0].lower() for p in self.lib.parts}
        last = [n for n, sset in us if n.lower() in own and sset >= self.universe]
        tail = None
        if not last:
            # no unit of the library in every space (Mask: Delphi's Mask and MaskUtils, the LCL's MaskEdit): its units
            # last, those of one set of spaces, else the others
            groups = {}
            for n, sset in us:
                if n.lower() in own:
                    groups.setdefault(frozenset(sset), []).append(n)
            assert len(groups) == 2, 'the units of the library in more than two sets of spaces'
            (a, na), (b, nb) = sorted(groups.items(), key=lambda kv: (min(ORDER.index(x) for x in kv[0])))
            assert not a & b and a | b == self.universe, 'the units of the library overlap'
            o, c = merge.directives(a, self.universe)
            tail = '  %s%s{$ELSE}%s%s;' % (o, ', '.join(na), ', '.join(nb), c)
            last = na + nb
        for n, sset in us:
            if n in last:
                continue
            o, c = merge.directives(sset, self.universe)
            lines.append('  %s%s,%s' % (o, n, c))
        lines.append(tail or '  %s;' % ', '.join(last))
        return lines

    def guarded(self, out, sset, uni, body, ind='  '):
        o, c = merge.directives(sset, uni)
        if o:
            out.append(ind + o)
        out.extend(ind + b for b in body)
        if c:
            out.append(ind + c)

    def run_routines(self, r):
        """the typed constants that bind the routines, added to r, and their registrations on S"""
        reg = []
        n = 0
        if any(it[0] == 'F' and (it[1].home, it[1].name.upper()) in SCRIPT_SIDE for it in self.items):
            r.extend(SCRIPT_SIDE_CODE.splitlines() + [''])
        for it in self.items:
            if it[0] != 'F':
                continue
            _, d, sset, imp, ov, alias = it
            n += 1
            side = SCRIPT_SIDE.get((d.home, d.name.upper()))
            if side:
                body = ["S.RegisterFunctionName('%s', %s, nil, nil);" % (imp, side)]
                if alias:
                    body.append("S.RegisterFunctionName('%s', %s, nil, nil); { the hand-written unit's name }"
                                % (alias, side))
                self.guarded(reg, sset, self.universe, body)
                continue
            pt, cc = self.native_type(d, sset)
            # qualified: Free Pascal takes the first unit's routine of that name for a procedural constant, not
            # the overload of another unit (StrUtils.StringReplace, not SysUtils')
            qual = '%s.%s' % (d.home, d.name)
            fix = FIXES.get((d.home, d.name.upper(), tuple(merge.norm(p.type) for p in d.params)))
            comp = any(merge.norm(x) == 'comp' for x in [p.type for p in d.params] + [d.result or ''])
            if fix:
                where, body, why = fix
                fhead = pt.replace(d.rkind, '%s B%d' % (d.rkind, n), 1)
                if where is None:
                    self.guarded(r, sset, self.universe, ['{ %s }' % why, '%s; %s' % (fhead, body)], ind='')
                else:
                    self.guarded(r, sset, self.universe, [
                        '{ %s }' % why, '{$IF %s}' % where, '%s; %s' % (fhead, body), '{$ELSE}',
                        'const B%d: %s = %s;' % (n, pt, qual), '{$IFEND}'], ind='')
            elif comp:
                # a Comp goes in and comes back on the FPU stack, where a script's Comp is an Int64
                self.guarded(r, sset, self.universe, [self.comp_bridge(d, n, qual)], ind='')
                cc = 'register'
            else:
                self.guarded(r, sset, self.universe, ['const B%d: %s = %s;' % (n, pt, qual)], ind='')
            body = ["S.RegisterDelphiFunction(@B%d, '%s', cd%s);" % (n, imp, cc.capitalize())]
            if alias:
                body.append("S.RegisterDelphiFunction(@B%d, '%s', cd%s); { the hand-written unit's name }"
                            % (n, alias, cc.capitalize()))
            self.guarded(reg, sset, self.universe, body)
        return reg

    def write(self):
        lib = self.lib
        head = ['{ generated by Generator/emit.py from the interfaces of Delphi 7 to 13.2 and FPC 3.2.2 (api/merged/%s.api);'
                % lib.unit, '  do not edit: change the generator and run it again }']
        # a library some spaces have not (ComObj: Windows) is empty there, its entries stay
        wo, wc = merge.directives(self.universe, {x.name for x in spaces.SPACES})
        wo, wc = [wo] if wo else [], [wc] if wc else []
        c = head + ['unit %s;' % lib.cfile, '', '{$I PascalScript.inc}', '', 'interface', '', 'uses',
                    '  uPSCompiler, uPSUtils;', '', 'procedure %s(S: TPSPascalCompiler);' % lib.centry, '',
                    'implementation', ''] + wo + self.uses_lines() + ['']
        entry = ['procedure %s(S: TPSPascalCompiler);' % lib.centry, 'begin'] + wo
        blocks = []                    # the registrations, one list of lines each, in order
        # registered twice, the second does nothing: the mark is a constant of its own, which no script can name
        # (a type or constant of the library may come from another one: Classes registers fmOpenRead too)
        mark = '!LIB_' + lib.name.upper()
        entry += ["  if S.GetConstant('%s') <> nil then" % mark, '    Exit;', "  S.AddConstant('%s', 1);" % mark]
        for name, decl, sset, flags, foreign, uni in self.types:
            body = []
            if flags.get('scoped'):
                body.append('S.ScopedEnums := True;')
            if flags.get('minenum', 1) != 1:
                body.append('S.MinEnumSize := %d;' % flags['minenum'])
            if flags.get('base'):
                line = "S.AddType('%s', %s).ExportName := True;" % (name, flags['base'])
            else:
                line = "S.AddTypeS('%s', %s);" % (name, lit(decl))
            if foreign:
                line = "if S.FindType('%s') = nil then %s" % (name, line)
            body.append(line)
            if flags.get('scoped'):
                body.append('S.ScopedEnums := False;')
            if flags.get('minenum', 1) != 1:
                body.append('S.MinEnumSize := 1;')
            blocks.append([])
            self.guarded(blocks[-1], sset, self.universe, body)
        for it in self.items:
            if it[0] == 'C':
                _, name, cls, sset, unit = it
                if cls == 'bool':
                    body = ["S.AddConstantN('%s', 'Boolean').Value.tu8 := Ord(%s.%s);" % (name, unit, name)]
                elif cls.startswith('expr') and re.search(r'(?i)\b(trunc|round)\s*\(', cls):
                    # Free Pascal finds no AddConstant for a constant Trunc(UnixEpoch): its ordinal fits several
                    # (and Delphi 7 and FPC have no Int64 one)
                    body = ["S.AddConstant('%s', Integer(%s.%s));" % (name, unit, name)]
                elif cls in ('char', 'string'):
                    # a character or a text fits several overloads in Delphi 7: PascalScript's own type
                    body = ["S.AddConstant('%s', %s(%s.%s));" % (name, 'tbtChar' if cls == 'char' else 'tbtString',
                                                                 unit, name)]
                else:
                    body = ["S.AddConstant('%s', %s.%s);" % (name, unit, name)]
                blocks.append([])
                self.guarded(blocks[-1], sset, self.universe, body)
            else:
                _, d, sset, imp, ov, alias = it
                line = "S.AddDelphiFunction(%s).ImportName := '%s';" % (lit(self.ps_decl(d, ov)), imp)
                # one a library of deps has with these parameters only where that library is not registered
                # (ComObj's StringToGUID, SysUtils' too): two would be an ambiguous call, as the hand-written
                # unit had it
                key = (d.name.upper(), tuple(merge.norm(p.type) if p.type else '' for p in d.params))
                rest = set(sset)
                for dn in lib.deps:
                    dup = rest & lib_routine_sigs(dn).get(key, set())
                    if dup:
                        blocks.append([])
                        self.guarded(blocks[-1], dup, self.universe,
                                     ["if S.GetConstant('!LIB_%s') = nil then %s" % (LIBS[dn].name.upper(), line)])
                        rest -= dup
                if rest:
                    blocks.append([])
                    self.guarded(blocks[-1], rest, self.universe, [line])
        # ponytail: a fixed count of registrations per procedure, far below what Delphi 2009 counts as too many
        per = 120
        for k in range(0, len(blocks), per):
            c += ['procedure Register%d(S: TPSPascalCompiler);' % (k // per + 1), 'begin']
            for b in blocks[k:k + per]:
                c += b
            c += ['end;', '']
            entry.append('  Register%d(S);' % (k // per + 1))
        c += wc + [''] + entry + wc + ['end;', '', 'end.', '']

        r = head + ['unit %s;' % lib.rfile, '', '{$I PascalScript.inc}', '', 'interface', '', 'uses',
                    '  uPSRuntime, uPSUtils;', '', 'procedure %s(S: TPSExec);' % lib.rentry, '',
                    'implementation', ''] + wo + self.uses_lines() + [
                    '', '{ one typed constant per overload: it binds that overload and no other }', '']
        reg = self.run_routines(r)
        r += wc + ['', 'procedure %s(S: TPSExec);' % lib.rentry, 'begin'] + wo + reg + wc + ['end;', '', 'end.', '']

        for name, text in ((lib.cfile, c), (lib.rfile, r)):
            with open(os.path.join(SRC, name + '.pas'), 'w', encoding='utf-8', newline='\r\n') as f:
                f.write('\n'.join(text))
        # what was imported, for the test generator (TestCases/tools/libsig.py): kind, guard, text, spaces
        lines = ['# %s: kind, guard, declaration, run time name, spaces; generated by emit.py' % lib.name]
        for name, decl, sset, flags, foreign, uni in self.types:
            lines.append('T\t%s\t%s = %s\t\t%s' % (merge.guard(sset, self.universe) or '', name, decl,
                                                    ','.join(sorted(sset))))
        for it in self.items:
            if it[0] == 'C':
                lines.append('C\t%s\t%s: %s\t\t%s' % (merge.guard(it[3], self.universe) or '', it[1], it[2],
                                                       ','.join(sorted(it[3]))))
            else:
                _, d, sset, imp, ov, alias = it
                lines.append('F\t%s\t%s\t%s\t%s' % (merge.guard(sset, self.universe) or '', self.ps_decl(d, ov),
                                                     imp, ','.join(sorted(sset))))
        os.makedirs(os.path.join(spaces.HERE, 'emitted'), exist_ok=True)
        with open(os.path.join(spaces.HERE, 'emitted', lib.name + '.txt'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines) + '\n')
        with open(os.path.join(spaces.HERE, 'loss', lib.name + '.txt'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('# what of %s is not imported, and why\n' % lib.name)
            for what, why in sorted(set(self.loss)):
                f.write('%s\n    %s\n' % (what, why))
        return len([i for i in self.items if i[0] == 'F']), len(self.types), len(self.loss)


# ------------------------------------------------------------------ class libraries


def std_part(g):
    """uPSC_std's classes beside System's TObject"""
    return g.key in (('T', 'TPERSISTENT'), ('T', 'TCOMPONENT'))


def classes_consts(g):
    """a constant of another unit uPSC_classes registered (SysUtils' fmOpenRead ...): kept, for a host that
    registers Classes without SysUtils"""
    return g.key[0] == 'C' and g.key[1] in legacy.load_consts('uPSC_classes.pas')


EXTRA_TYPES = {'Std': ['TRect']}           # what a hand-written unit registered that no member of it needs
PUBLIC = {'public', 'published', 'default'}
DIRECT = {('TOBJECT', 'FREE')}             # bound by its own address: the run time knows TObject.Free (nil.Free)
LEGACY_STREAMS = {'TSTRINGS', 'TBITMAP'}   # the per-class entries of the hand-written units that took Streams
# entries of the hand-written units' interfaces the classes do not give: kept, so a host that calls them still
# compiles. (side, declaration, body)
LEGACY_ENTRIES = {
    'Controls': [
        ('R', 'procedure RIRegister_TDragObject(CL: TPSRuntimeClassImporter);',
         ['{ the hand-written unit\'s name of RIRegisterTDragObject }', 'begin', '  RIRegisterTDragObject(CL);',
          'end;']),
        ('R', 'procedure RIRegisterKeyPressHelper(aClass: TPSRuntimeClass);',
         ['{ nothing to do: OnKeyPress is registered with its class, and a script\'s Char is Delphi\'s }', 'begin',
          'end;'])],
    'Menus': [
        ('C', 'procedure SIRegisterTMENUITEMSTACK(CL: TPSPascalCompiler);',
         ['{ nothing: the LCL has no TMenuItemStack }', 'begin', 'end;']),
        ('R', 'procedure RIRegisterTMENUITEMSTACK(Cl: TPSRuntimeClassImporter);',
         ['{ nothing: the LCL has no TMenuItemStack }', 'begin', 'end;'])],
}
ORDER = [s.name for s in spaces.SPACES]
COUNT_PARAM = re.compile(r'(?i)count|size|len')
# the interfaces a script's compiler declares itself (unless PS_NOINTERFACES)
PS_INTERFACES = {'IUNKNOWN', 'IINTERFACE', 'IDISPATCH'}
# what the run time keeps for itself: a script that calls it breaks the heap (an instance's memory) or the C++ ABI
EXCLUDE = {('TOBJECT', n) for n in ('INITINSTANCE', 'CLEANUPINSTANCE', 'NEWINSTANCE', 'FREEINSTANCE', 'CPP_ABI_1',
                                    'CPP_ABI_2', 'CPP_ABI_3')}


def first_space(sset):
    return min(ORDER.index(s) for s in sset)


def uni_parts(sset):
    """sset split into the spaces of a Unicode Delphi and the others: a script's Char is Delphi's there only
    with native strings, so the declaration names WideChar where Delphi has Char"""
    u = {s for s in sset if unicode_in({s})}
    return [(True, u), (False, sset - u)]


def wrapper_type(t):
    """a type as a wrapper takes it: a ShortString (Free Pascal's ClassName) as a string, which converts to it"""
    return 'string' if merge.norm(t) == 'shortstring' else t


def script_type(t, uni):
    t = bare(t) if re.fullmatch(r'[\w.]+', t) else t
    t = wrapper_type(t)
    if uni:
        t = re.sub(r'(?i)\bPChar\b', 'PWideChar', re.sub(r'(?i)\bChar\b', 'WideChar', t))
    return t


_SELECTED = {}


def late_units():
    """the upper names of the late libraries' units"""
    return {u.upper() for x in LIBS.values() if x.late for u, _ in x.parts}


def lib_units(lib):
    """the upper names of the units the libraries import from, as library lib sees them: a late library after it
    is none (SynEdit's TCustomIniFile, ExtCtrls' TCustomMaskEdit stay bare there)"""
    order = list(LIBS)
    return {u.upper() for k, x in LIBS.items() if not (x.late and order.index(k) > order.index(lib.name))
            for u, _ in x.parts}


def selected(name):
    """the classes of class library name, selected once: each library selects the libraries before it, and they
    theirs (the VCL's chain would select Classes 2^7 times)"""
    if name not in _SELECTED:
        _SELECTED[name] = ClassEmitter(LIBS[name]).select()
    return _SELECTED[name]


class Cls:
    """a class of a class library: its declaration in each space, the spaces it is imported in"""

    def __init__(self, unit):
        self.unit, self.name = unit, None
        self.nodes, self.sset = {}, set()
        self.methods, self.props = [], []   # [Member]
        self.abstract, self.stream, self.stubs = set(), set(), set()
        self.nested = set()                 # upper names of the types nested in it or an ancestor
        self.bare = False                   # a parent of a unit no library imports: its name and parent only
        self.units = {}                     # a bare one's: space -> its unit there (Delphi's Mask, the LCL's MaskEdit)
        self.aliases = []                   # [Member] the hand-written plugin's run time names only (legacy_aliases)


class Member:
    def __init__(self, kind, d, sset):
        self.kind, self.d, self.sset = kind, d, sset
        self.ren = {}                       # its own types: upper name -> (script name, Delphi name)
        self.imp, self.ov, self.wrap, self.event, self.streams = None, False, None, False, False
        self.decls = []                     # [(script declaration, spaces)]
        self.alias = None                   # (Cls, Member): another name of that member (legacy_aliases)


class ClassEmitter(Emitter):
    """a class library: its classes with their public methods and properties, the types those need, the unit's
    constants. A member is bound through a wrapper of a subclass (TStrings_PS = class(TStrings)) that calls it as
    Delphi code does: the overload of the exact parameter types, through the VMT where it is virtual (an abstract
    one too), a constructor on the class the script names, which builds that class and runs its override of a
    virtual constructor once (measured: Delphi 7, 2009, 13.2 Win32 and Win64, FPC Win32 and Win64)."""

    def __init__(self, lib):
        super().__init__(lib)
        self.classes = None
        self.known, self.cunit = {}, {}      # upper class name -> its spaces; -> its unit (this library's and before)
        self.dep_classes = []                # the classes of the libraries before this one, in their order
        self.cls_lib = {}                    # upper class name -> the earlier library that has it
        self.bunits, self.bare_names = {}, set()   # the bare classes': upper name -> {space: unit}; their names
        self.my_bare = {}                    # the bare classes of a late library's unit: upper name -> (Cls, nodes,
                                             # units of every space), late_bare
        self.event_types = set()

    @staticmethod
    def parent(n, node):
        if node.get('parent'):
            return bare(node.parent).upper()
        return '' if n == 'TOBJECT' else 'TOBJECT'

    def need(self, name, owner_spaces):
        n = bare(name).upper()
        if n in PS_INTERFACES:
            return True
        if self.classes is not None and n in self.my_bare:
            if self.add_bare(n, sset=owner_spaces):  # where else a member names it
                return True
            return super().need(name, owner_spaces)
        if self.classes is not None and n in self.known:
            return True
        if self.classes is not None and self.add_bare(n, sset=owner_spaces):
            return True
        return super().need(name, owner_spaces)

    def add_bare(self, n, depth=0, sset=None):
        """a class of a unit no library imports that a member names (TMenu.Images: ImgList's TCustomImageList,
        Menus comes before Controls), registered bare after its bare parents; False where there is none. One of a
        late library's unit (late_bare) only where what names it is (sset)"""
        if n in self.my_bare:
            return self.late_bare(n, depth, sset)
        if n in self.known:
            return bool(self.known[n])
        nob = self.__dict__.setdefault('no_bare', set())   # names that are no such class, or are in work
        if n in nob or depth > 8:
            return False
        b = self.bare_class(n, member=depth == 0)
        if b is None:
            nob.add(n)
            return False
        if any(u.upper() in late_units() for u in b.units.values()):
            self.my_bare[n] = (b, b.nodes, b.units)
            b.nodes, b.units = {}, {}
            return self.late_bare(n, depth, sset)
        nob.add(n)
        ok = set()
        for sp, node in b.nodes.items():
            par = self.parent(n, node)
            if not par or self.add_bare(par, depth + 1) and sp in self.known.get(par, ()):
                ok.add(sp)
        if not ok:
            return False
        nob.discard(n)
        b.sset = ok
        self.known[n] = ok
        self.cunit[n], self.bunits[n] = b.unit, b.units
        self.bare_names.add(n)
        self.classes.append(b)
        return True

    def late_bare(self, n, depth, sset):
        """add_bare of a class of a late library's unit (SynEdit's TIniFile): registered only where what names it is
        (sset; all its spaces where None), as the snapshot of that unit had it while it was no target: it has every
        class of the unit now, also those a space had none of (Free Pascal's TIniFile beside Delphi's)"""
        b, nodes, units = self.my_bare[n]
        nob = self.__dict__.setdefault('no_bare', set())
        if n in nob or depth > 8:
            return bool(b.sset)
        want = [sp for sp in nodes if sp not in b.sset and (sset is None or sp in sset)]
        if not want:
            return bool(b.sset)
        nob.add(n)
        ok = set()
        by_par = {}
        for sp in want:
            by_par.setdefault(self.parent(n, nodes[sp]), set()).add(sp)
        for par, sps in by_par.items():
            if not par:
                ok |= sps
            elif self.add_bare(par, depth + 1, sps):
                ok |= sps & self.known.get(par, set())
        nob.discard(n)
        if not ok:
            return bool(b.sset)
        first = not b.sset
        b.sset = b.sset | ok
        b.nodes.update({sp: nodes[sp] for sp in nodes if sp in ok})
        b.units.update({sp: units[sp] for sp in units if sp in ok})
        self.known[n] = b.sset
        if first:
            self.cunit[n], self.bunits[n] = b.unit, b.units
            self.bare_names.add(n)
            self.classes.append(b)
        return True

    def foreign(self, u):
        """every type of a class library is registered where the compiler has none of that name yet: an earlier
        library may have it (Classes registers Forms' THelpEvent for TBasicAction), and two procedural types of
        one name are two types to the script's compiler (a property of one, a variable of the other: mismatch)"""
        return True

    def routine(self, g):
        """a routine an earlier library registers with these parameters (Forms' FreeObjectInstance of Delphi 7,
        Classes' again) is that one to a script: two would be an ambiguous call"""
        for i, (t, sset, d) in enumerate(g.variants):
            key = (d.name.upper(), tuple(merge.norm(p.type) if p.type else '' for p in d.params))
            for dep in self.lib.deps:
                dup = sset & lib_routine_sigs(dep).get(key, set())
                if dup:
                    self.lose('%s (%s)' % (pasread.render_routine(d), ', '.join(sorted(dup, key=ORDER.index))),
                              "%s's registers it: one routine to a script" % dep)
                    sset = sset - dup
            g.variants[i] = (t, sset, d)
        super().routine(g)

    def add_type(self, name, decl, sset, flags, foreign, uni):
        # an enum's flags as they change its registration: an inline one ({}) and a declared one (not scoped, of
        # the minimal size) are one type
        flags = {k: v for k, v in flags.items() if not (k == 'scoped' and not v or k == 'minenum' and v == 1)}
        super().add_type(name, decl, sset, flags, foreign, uni)

    def order_types(self):
        """each type after those it names, where their spaces meet (a set after its enum, which a later variant
        may have added)"""
        deps = [{x.upper() for x in names_in(t[1])} - {t[0].upper()} for t in self.types]
        out, pending = [], list(range(len(self.types)))
        while pending:
            for i in pending:
                if not any(j != i and self.types[j][0].upper() in deps[i] and self.types[j][2] & self.types[i][2]
                           for j in pending):
                    out.append(i)
                    pending.remove(i)
                    break
            else:
                out += pending                # a cycle: as it was
                break
        self.types = [self.types[i] for i in out]

    # PascalScript's own integer types (DefineStandardTypes), by what they are: a Pointer is an unsigned one of its
    # size, NativeInt and NativeUInt too
    PS_INTS = {'LONGWORD': 'U32', 'CARDINAL': 'U32', 'UINT': 'U32', 'ULONG': 'U32', 'ULONG32': 'U32',
               'LONGINT': 'S32', 'INTEGER': 'S32', 'LONG': 'S32', 'FIXEDINT': 'S32', 'INT64': 'S64', 'LONG64': 'S64',
               'LONGLONG': 'S64', 'UINT64': 'U64', 'ULONG64': 'U64', 'ULONGLONG': 'U64', 'DWORDLONG': 'U64',
               'WORD': 'U16', 'USHORT': 'U16', 'SMALLINT': 'S16', 'SHORT': 'S16', 'BYTE': 'U8', 'UCHAR': 'U8',
               'SHORTINT': 'S8'}

    def script_base(self, t, sp, depth=0):
        """what a script's compiler takes type t for in space sp: two overloads of one base in each parameter are
        one call to it"""
        n = bare(t).upper() if isinstance(t, str) else repr(t)
        wide = spaces.BY_NAME[sp].plat != 'w32'
        if n == 'POINTER' or n == 'NATIVEUINT':
            return 'U64' if wide else 'U32'
        if n == 'NATIVEINT':
            return 'S64' if wide else 'S32'
        if n in self.PS_INTS:
            return self.PS_INTS[n]
        if depth < 8:
            for name, decl, sset, flags, foreign, u in self.types:
                if name.upper() == n and sp in sset and re.fullmatch(r'[\w.]+', decl):
                    return self.script_base(decl, sp, depth + 1)
        return n

    def collisions(self, c):
        """overloads of c a script cannot tell apart in a space (ReadData(Buffer: Pointer; Count) and
        ReadData(var Buffer: UInt32; Count): a script's Pointer is a LongWord): one stays, the one without a
        Pointer first, in each space"""
        for sp in sorted(c.sset, key=ORDER.index):
            uni = unicode_in({sp})
            groups = {}
            for m in c.methods:
                if sp in m.sset:
                    key = (m.d.name.upper(), tuple(self.script_base(script_type(p.type, uni) if p.type else
                                                                     'AnyString', sp) for p in m.d.params))
                    groups.setdefault(key, []).append(m)
            for key, ms in groups.items():
                if len(ms) < 2:
                    continue
                ms = [m for i, m in sorted(enumerate(ms), key=lambda x: (
                    any(p.type and bare(p.type).upper() == 'POINTER' for p in x[1].d.params), x[0]))]
                for m in ms[1:]:
                    m.sset = m.sset - {sp}
                    self.lose('%s.%s (%s)' % (c.name, pasread.render_routine(m.d), sp),
                              'one call to a script with %s: a Pointer is an unsigned integer of its size there'
                              % pasread.render_routine(ms[0].d))
        c.methods = [m for m in c.methods if m.sset]

    def enum_values(self):
        out = set()
        for name, decl, sset, flags, foreign, u in self.types:
            if decl.startswith('('):
                out |= {x.split('=')[0].strip().upper() for x in decl.strip('()').split(',')}
        return out

    @staticmethod
    def number(text, sset):
        """the integer a default names in every space of sset (MB_OK), or None"""
        vals = {const_eval(text, sp) for sp in sset}
        return vals.pop() if len(vals) == 1 and None not in vals else None

    def default_ok(self, text):
        """whether a script's compiler reads default text: a literal, True, False, nil, a set or value of an
        enum registered here, a constant of the library; not a cast (TThreadID(-1)) nor another unit's
        variable (Free Pascal's DefaultStackSize)"""
        t = text.strip()
        if re.fullmatch(r"-?(\$[0-9A-Fa-f]+|\d+(\.\d+)?([eE][+-]?\d+)?)|'(?:[^']|'')*'|#\d+", t):
            return True
        if '(' in t:
            return False
        names = {x.upper() for x in re.findall(r'[A-Za-z_]\w*', re.sub(r"'(?:[^']|'')*'", '', t))}
        ok = {'TRUE', 'FALSE', 'NIL'} | self.enum_values() | {g for g in self.const_groups()}
        return names <= ok

    def is_exception(self, t, depth=0):
        """whether class t is Exception or one of its descendants (in the first space that declares it)"""
        n = bare(t).upper() if isinstance(t, str) else ''
        if n == 'EXCEPTION':
            return True
        if not n or depth > 12:
            return False
        for u, g, ss in type_index().get(n, []):
            for sp in sorted(ss, key=ORDER.index):
                node = node_in(u, sp, n)
                if node is not None and node.kind == 'class':
                    return bool(node.get('parent')) and self.is_exception(node.parent, depth + 1)
        return False

    def exc_free(self, d):
        """an event type whose parameter is of an exception class takes a TObject there (TDataSetErrorEvent's E:
        EDatabaseError): Exception is no script class, the handler gets the object, as the hand-written uPSC_DB
        declared it"""
        if not any(isinstance(p.type, str) and self.is_exception(p.type) for p in d.params):
            return d
        ps = []
        for p in d.params:
            q = pasread.Node(p.kind, p.name, **{k: v for k, v in p.__dict__.items() if k not in ('kind', 'name')})
            if isinstance(p.type, str) and self.is_exception(p.type):
                q.type = 'TObject'
            ps.append(q)
        r = pasread.Node(d.kind, d.name, **{k: v for k, v in d.__dict__.items() if k not in ('kind', 'name')})
        r.params = ps
        return r

    def ps_type(self, d, sset=None):
        if d.kind == 'proc' and d.ofobject and not d.reference:
            # an event type: what a script assigns to an event property (procedure(Sender: TObject))
            if any(not isinstance(p.type, str) for p in d.params) or not isinstance(d.result, (str, type(None))):
                return None, 'an inline type in a procedural type'
            if any(x in pasread.CALLCONV and x != 'register' for x in d.dirs):
                return None, 'an event of another calling convention than register'
            self.event_types.add(d.name.upper())
            return re.sub(r'\s+of\s+object\b', '', pasread.render_type_inline(d)), {}
        return super().ps_type(d, sset)

    # ------------------------------------------------------------------ which classes

    def select(self):
        """the library's classes, parents first, each with the spaces it is imported in"""
        if self.classes is not None:
            return self.classes
        for dep in self.lib.deps:
            for c in selected(dep):
                if c.bare:
                    self.bare_names.add(c.name.upper())
                    self.bunits[c.name.upper()] = c.units
                self.known[c.name.upper()] = set(c.sset)
                self.cunit[c.name.upper()] = c.unit
                self.cls_lib.setdefault(c.name.upper(), dep)
                self.dep_classes.append(c)
        per = {}
        for g in self.groups:
            if g.key[0] == 'T' and any(d.kind == 'class' for t, ss, d in g.variants):
                c = Cls(g.unit)
                for sp in sorted(g.spaces(), key=ORDER.index):
                    node = node_in(g.unit, sp, g.key[1])
                    if node is not None and node.kind == 'class':
                        c.nodes[sp] = node
                        c.name = node.name
                if c.nodes:
                    old = per.get(g.key[1])
                    if old is not None and not set(old.nodes) & set(c.nodes):
                        # one name in two units of the library, each in other spaces (SynEdit's TSynGutter:
                        # SynEditMiscClasses' in the Delphi lines, SynGutter's in Lazarus'): one class, its unit in each
                        # space where its ancestors are looked up (unit_in), the first unit's for the rest
                        n = g.key[1]
                        units = self.bunits.setdefault(n, {sp: self.cunit[n] for sp in old.nodes})
                        units.update({sp: g.unit for sp in c.nodes})
                        old.nodes.update(c.nodes)
                        continue
                    per[g.key[1]] = c
                    self.cunit[g.key[1]] = g.unit

        def spaces_of(n, stack):
            if n in self.known:
                return self.known[n]
            if n not in per:
                b = self.bare_class(n)
                if b is not None:
                    per[n] = b
                    self.cunit[n], self.bunits[n] = b.unit, b.units
                    self.bare_names.add(n)
            c = per.get(n)
            if c is None or n in stack:
                return set()
            ok, why = set(), {}
            for sp, node in c.nodes.items():
                par = self.parent(n, node)
                if '<' in c.name or node.get('generic'):
                    why.setdefault('a generic class', set()).add(sp)
                elif node.get('sealed'):
                    why.setdefault('sealed: no subclass can bind its members', set()).add(sp)
                elif par and sp not in spaces_of(par, stack | {n}):
                    why.setdefault('its parent is not imported: ' + par, set()).add(sp)
                else:
                    ok.add(sp)
            for w, sps in why.items():
                self.lose('class %s (%s)' % (c.name, ', '.join(sorted(sps, key=ORDER.index))), w)
            c.sset = ok
            self.known[n] = ok
            return ok
        for n in list(per):
            spaces_of(n, frozenset())
        depth = {}

        def dep(n):
            if n not in per:
                return 0
            if n not in depth:
                depth[n] = 0
                depth[n] = 1 + max(dep(self.parent(n, node)) for node in per[n].nodes.values())
            return depth[n]
        names = list(per)
        self.classes = sorted([c for c in per.values() if c.sset],
                              key=lambda c: (dep(c.name.upper()), names.index(c.name.upper())))
        return self.classes

    def bare_class(self, n, member=False):
        """class n of a unit no library imports, as a parent (the LCL's TLCLComponent of LCLClasses, TControl's;
        Delphi's TCustomMaskEdit of Mask, TInplaceEdit's): registered with its name and parent only, so that its
        descendants are classes of their own; None where no such unit declares it"""
        c = Cls(None)
        own = lib_units(self.lib)
        hits = type_index().get(n, [])
        # a member's type that some unit declares generic is none (TArray<Byte>: System's TArray<T> beside
        # Generics.Collections' TArray); a parent is the class its unit declares (Contnrs' TStack, not TStack<T>)
        if member and any(x is not None and x.get('generic')
                          for u, g, ss in hits for sp in ss for x in [node_in(u, sp, n)]):
            return None
        for u, g, ss in hits:
            if u.upper() in own:
                continue                      # SysUtils' Exception, System's TInterfacedObject: not this way
            # a later late library's unit is none where only a late root has it (Free Pascal's registry)
            gone = late_root_spaces(u) if u.upper() in late_units() else set()
            for sp in sorted(ss, key=ORDER.index):
                if sp in gone:
                    continue
                node = node_in(u, sp, n)
                if sp not in c.nodes and node is not None and node.kind == 'class' and not node.get('generic'):
                    c.nodes[sp], c.units[sp] = node, u      # not fgl's TFPGObjectList<T>: no class to a script
                    c.name, c.unit = node.name, c.unit or u
        if not c.nodes:
            return None
        c.bare = True
        return c

    def unit_in(self, n, sp):
        return self.bunits.get(n, {}).get(sp) or self.cunit.get(n)

    def chain(self, n, sp):
        """the declarations of class n and its ancestors in space sp, n's own first"""
        out = []
        while n:
            u = self.unit_in(n, sp)
            node = node_in(u, sp, n) if u else None
            if node is None or node.kind != 'class':
                break
            out.append(node)
            n = self.parent(n, node)
        return out

    @staticmethod
    def resolve_prop(chain, i, m):
        """property m of chain[i], what a redeclaration (property Foo;) leaves out taken from the nearest ancestor"""
        if m.type is not None:
            return m
        for anc in chain[i + 1:]:
            for x in anc.members:
                if x.kind == 'property' and x.name.upper() == m.name.upper() and x.type is not None:
                    r = pasread.Node('property', m.name, **{k: v for k, v in x.__dict__.items()
                                                            if k not in ('kind', 'name')})
                    r.vis = m.vis
                    r.home_cls = x.get('home_cls') or anc.name     # its type is named in that class's unit
                    if m.get('read'):
                        r.read = m.read
                    if m.get('write'):
                        r.write = m.write
                    r.isdefault = m.isdefault or x.isdefault
                    return r
        return None

    # ------------------------------------------------------------------ members

    def gather(self, c):
        """c's own public methods and properties, each with the spaces it is declared so in; an override of a
        public ancestor's is bound there, a property an ancestor has alike too"""
        out = {}
        if c.bare:
            return                            # its name and parent only
        for sp in sorted(c.sset, key=ORDER.index):
            ch = self.chain(c.name.upper(), sp)
            if any(x.name.upper() == 'TSTREAM' for x in ch):
                c.stream.add(sp)
            # not an alias of the unit's type of that name (TList.TDirection = System.Types.TDirection)
            c.nested |= {m.name.upper() for x in ch for m in x.members
                         if m.kind not in ('routine', 'property', 'const', 'field', 'var') and m.name and
                         not (m.kind in ('alias', 'strong') and bare(m.target).upper() == m.name.upper())}
            # an abstract method that no class of the chain overrides: Delphi warns where it is created
            abstract = set()
            for node in reversed(ch):
                for m in node.members:
                    if m.kind == 'routine':
                        if 'abstract' in m.dirs:
                            abstract.add(merge.text(m))
                        elif 'override' in m.dirs:
                            abstract.discard(merge.text(m))
            if abstract:
                c.abstract.add(sp)
            # what the ancestors bind: a routine with whether a call through that binding reaches an override (it is
            # virtual there); TObject.Create is bound and static, the LCL's TFont.Create overrides TFPCanvasHelper's,
            # a bare class
            anc = {}
            for i, a in enumerate(ch[1:], 1):
                if a.name.upper() in self.bare_names:
                    continue                  # binds nothing: a descendant binds its override
                for x in a.members:
                    if x.get('vis') not in PUBLIC:
                        continue
                    if x.kind == 'routine':
                        t = self.scoped_text(x, a.name, sp)
                        anc[t] = anc.get(t, False) or bool({'virtual', 'dynamic', 'override', 'abstract'} & set(x.dirs))
                    elif x.kind == 'property':
                        r = self.resolve_prop(ch, i, x)
                        if r is not None:
                            anc[self.scoped_text(r, r.get('home_cls') or a.name, sp)] = True
            ctors = False
            for m in ch[0].members:
                if m.get('vis') not in PUBLIC:
                    continue
                if m.kind == 'routine':
                    t = merge.text(m)
                    if 'override' in m.dirs and anc.get(self.scoped_text(m, ch[0].name, sp)):
                        continue
                    if m.rkind == 'constructor' and not m.get('cls'):
                        ctors = True
                    k = ('M', t, self.clash_key(c, m, sp))
                elif m.kind == 'property':
                    if m.get('cls'):
                        self.lose('property %s.%s' % (c.name, m.name), 'a class property')
                        continue
                    r = self.resolve_prop(ch, 0, m)
                    if r is None:
                        self.lose('property %s.%s' % (c.name, m.name), 'redeclared, and no ancestor declares its type')
                        continue
                    m = r
                    t = merge.text(m)
                    if self.scoped_text(m, m.get('home_cls') or ch[0].name, sp) in anc:
                        continue
                    k = ('P', t, self.clash_key(c, m, sp))
                elif m.kind == 'field':
                    self.lose('field %s.%s' % (c.name, m.name), 'a public field is not imported yet')
                    continue
                else:
                    continue
                e = out.get(k)
                if e is None:
                    out[k] = [m, {sp}]
                else:
                    e[1].add(sp)
                    if spaces.BY_NAME[sp].family == 'delphi':
                        e[0] = m
            if ctors:
                c.stubs.add(sp)          # until a constructor of its own is imported there
        for (k, t, _), (d, sset) in out.items():
            if k == 'M':
                self.method(c, d, sset)
            else:
                self.prop(c, d, sset)
        for m in c.methods:
            if m.d.rkind == 'constructor':
                c.stubs -= m.sset
        # a class made only from a stream (TParser.Create(Stream)) is one of the streams' too, as the hand-written
        # unit had it: without Streams there is none
        for sp in c.sset:
            ctors = [m for m in c.methods if m.d.rkind == 'constructor' and sp in m.sset]
            if ctors and all(m.streams for m in ctors):
                c.stream.add(sp)

    def usable(self, what, texts, sset, prop=False, quiet=False, skip=()):
        """the spaces of sset in which a script has every type texts name (but those of skip, the member's own);
        None, with the loss, where it has none"""
        lose = (lambda w, y: None) if quiet else self.lose
        for x in texts:
            if not isinstance(x, str):
                lose(what, 'an inline type')
                return None
            if merge.norm(x) == 'shortstring':
                continue                 # a string to a script, the wrapper converts (by value only)
            for n in names_in(x):
                u = bare(n).upper()
                if u in skip:
                    continue
                if u in self.my_bare:
                    self.add_bare(u, sset=sset)       # where else a member names it
                if u in self.known:
                    sset = sset & self.known[u]
                    if not sset:
                        lose(what, 'a class not imported in its spaces: ' + n)
                        return None
                    continue
                if not self.need(n, sset):
                    lose(what, 'a type not imported: ' + n)
                    return None
                if u in self.known:                    # a bare class need() has just made, in its spaces
                    sset = sset & self.known[u]
                    if not sset:
                        lose(what, 'a class not imported in its spaces: ' + n)
                        return None
                if u in self.proc_types and u not in self.event_types:
                    lose(what, 'a procedural parameter: native code cannot call a script routine')
                    return None
        return sset

    def clash_of(self, n, scope, sset):
        """unit scope's own declaration of type n where an earlier unit declares n otherwise (ExtCtrls'
        TCanResizeEvent of TSplitter, Controls' of TControl): the script's n is the earlier one; else None"""
        hits = type_index().get(n.upper(), [])
        for sp in sorted(sset, key=ORDER.index):
            first = next((u for u, g, _ in hits if sp in g.spaces()), None)
            own = node_in(scope, sp, n) if any(u == scope for u, g, _ in hits) else None
            if own is None or first is None or first == scope:
                continue
            other = node_in(first, sp, n)
            # an alias of the other unit's type of that name is that type (Classes' TDuplicates)
            if any(x is not None and x.kind in ('alias', 'strong') and bare(x.target).upper() == n.upper()
                   for x in (own, other)):
                continue
            if other is not None and merge.text(other) != merge.text(own):
                return own
        return None

    def enum_like(self, t, m, depth=0):
        """whether type t is an enum, a subrange of one or an alias of either, in the spaces of member m"""
        if not isinstance(t, str) or not re.fullmatch(r'[\w.]+', t) or depth > 5:
            return False
        if t.upper() in m.ren and len(m.ren[t.upper()]) > 2:
            d = m.ren[t.upper()][2]           # TCustomLinkLabel.TLinkAlignment = taLeftJustify..taRightJustify
            return d.kind == 'enum' or d.kind == 'subrange' and bool(enum_of(d.low, True)) or \
                d.kind in ('alias', 'strong') and self.enum_like(d.target, m, depth + 1)
        for u, g, _ in type_index().get(bare(t).upper(), []):
            for sp in m.sset:
                d = node_in(u, sp, bare(t)) if sp in g.spaces() else None
                if d is None:
                    continue
                if d.kind == 'enum' or d.kind == 'subrange' and enum_of(d.low):
                    return True
                if d.kind in ('alias', 'strong') and bare(d.target).upper() != bare(t).upper() and \
                        self.enum_like(d.target, m, depth + 1):
                    return True
                if d.kind in ('alias', 'strong') and bare(d.target).upper() == bare(t).upper():
                    continue
                return False
        return False

    def check_line(self, var, t):
        self.range_check = True
        # the bounds of the variable's type: a body names no type (TScrollBox's Controls[] hides the unit Controls)
        return 'PS_CheckRange(PS_Ord(@%s, SizeOf(%s)), Ord(Low(%s)), Ord(High(%s)));' % (var, var, var, var)

    def scoped_text(self, m, cls, sp):
        """a member's text as a comparison of two classes' sees it: with the class whose nested type it names
        (TCustomButton's Style: TButtonStyle is its own nested type, TBitBtn's Buttons' TButtonStyle)"""
        t = merge.text(m)
        texts = [m.type] + [p.type for p in m.params] if m.kind == 'property' else \
            [p.type for p in m.params] + [m.result]
        nested = self.nested_names(cls, sp)
        if any(bare(n).upper() in nested for x in texts if isinstance(x, str) for n in names_in(x)):
            t += ' |nested ' + cls
        return t

    def nested_names(self, cls, sp):
        """the upper names of the types nested in class cls itself in space sp, but an alias of the unit's type of
        the same name (TList.TDirection = System.Types.TDirection)"""
        u = self.unit_in(cls.upper(), sp)
        node = node_in(u, sp, cls) if u else None
        if node is None or node.kind != 'class':
            return {}
        return {m.name.upper(): m for m in node.members
                if m.kind not in ('routine', 'property', 'const', 'field', 'var') and m.name and
                not (m.kind in ('alias', 'strong') and bare(m.target).upper() == m.name.upper())}

    def local_types(self, c, what, texts, scope, sset, owner_cls=None):
        """the types texts name that a script must see under a name of their own: one nested in c or an ancestor
        (TCustomButton.TButtonStyle beside Buttons' TButtonStyle), one of unit scope whose name an earlier unit's
        type has (ExtCtrls' TCanResizeEvent beside Controls'). Each is registered as Owner_Name, its values are the
        script's (as a nested enum's are Delphi's), the member's declaration names it so and its wrapper as Delphi
        does: {upper name: (script name, Delphi name)}; None, with the loss, where one cannot be registered"""
        out = {}
        for x in texts:
            for n in names_in(x) if isinstance(x, str) else []:
                N = n.upper()
                if '.' in n or N in out or N in self.known:
                    continue
                node = owner = None
                nested = False
                for sp in sorted(sset, key=ORDER.index):
                    node = self.nested_names(owner_cls or c.name, sp).get(N)
                    if node is not None:
                        owner, nested = owner_cls or c.name, True
                        break
                if node is None:
                    node = self.clash_of(n, scope, sset)
                    owner = scope
                if node is None:
                    continue
                if nested and node.get('vis') not in PUBLIC:
                    # a protected nested type (TEditButton.TButtonPosition): no code outside the class names it
                    self.lose(what, 'its type %s.%s is %s' % (owner, node.name, node.get('vis')))
                    return None
                sn = '%s_%s' % (owner, node.name)
                if node.kind in ('alias', 'strong') and re.fullmatch(r'[\w.]+', node.target) and \
                        bare(node.target).upper() != N:
                    # an alias of a type of a name of its own (ExtCtrls' TCanResizeEvent = TSplitterCanResizeEvent)
                    if not self.need(bare(node.target), sset):
                        self.lose(what, 'its type %s.%s is a type not imported: %s' % (owner, node.name, node.target))
                        return None
                    out[N] = (bare(node.target), '%s.%s' % (owner, node.name))
                    continue
                if node.kind == 'record':
                    decl, flags = self.record_decl(node, sset)
                else:
                    decl, flags = self.ps_type(node, sset)
                if decl is None:
                    self.lose(what, 'its type %s.%s: %s' % (owner, node.name, flags))
                    return None
                if node.kind in ('enum', 'record'):
                    deps = []
                elif node.kind == 'proc':        # the types of its parameters, not their names
                    deps = [y for x in [q.type for q in node.params] + [node.result or ''] if isinstance(x, str)
                            for y in names_in(x)]
                else:
                    deps = [y for y in names_in(decl) if y.upper() not in (N, sn.upper())]
                bad = [y for y in deps if not self.need(y, sset)]
                if bad:
                    self.lose(what, 'its type %s.%s names a type not imported: %s' % (owner, node.name, bad[0]))
                    return None
                if sn.upper() not in self.typed:
                    self.typed[sn.upper()] = True
                    self.add_type(sn, decl, sset, flags if isinstance(flags, dict) else {}, True, sset)
                    if node.kind == 'proc':
                        self.proc_types.add(sn.upper())
                        if node.ofobject:
                            self.event_types.add(sn.upper())
                out[N] = (sn, '%s.%s' % (owner, node.name), node)
        return out

    def clash_key(self, c, m, sp):
        """the types member m names in space sp that its unit declares otherwise than an earlier unit: a member
        alike in two spaces is two where they differ (TApplication.OnHelp: the LCL's Forms declares a THelpEvent
        of its own beside Classes', Delphi's has Forms' only)"""
        texts = ([m.type] if m.kind == 'property' else [m.result]) + [p.type for p in m.params]
        scope = self.home_unit(c, m) if m.kind == 'property' else c.unit
        return tuple(sorted({bare(n).upper() for x in texts if isinstance(x, str) for n in names_in(x)
                             if self.clash_of(bare(n), scope, {sp}) is not None}))

    def home_unit(self, c, d):
        """the unit whose scope a member's types are named in: an inherited property's ancestor's"""
        h = d.get('home_cls')
        return self.cunit.get(h.upper(), c.unit) if h else c.unit

    def class_refs(self, name, decl, seen=None):
        """the classes a type's declaration names, and those of the types it names (registered here)"""
        seen = set() if seen is None else seen
        if name.upper() in seen:
            return set()
        seen.add(name.upper())
        out = set()
        for n in names_in(decl):
            b = bare(n).upper()
            if b in self.known:
                out.add(self.cname(b))
            else:
                for t in self.types:
                    if t[0].upper() == b:
                        out |= self.class_refs(t[0], t[1], seen)
        return out

    def dep_streams(self):
        """the stream classes of the libraries before this one (TStream and its descendants)"""
        if getattr(self, '_dep_streams', None) is None:
            self._dep_streams = {n for n, ss in self.known.items() if n in self.cls_lib and
                                 any(any(x.name.upper() == 'TSTREAM' for x in self.chain(n, sp)) for sp in ss)}
        return self._dep_streams

    def streams_in(self, texts):
        """whether a member or a type names a stream class, or a type that does (TGetDeltaStreamsEvent names
        TGetStreamProc, which names TStream): it is registered where the streams are (SIRegister_Classes' Streams)"""
        names = {c.name.upper() for c in (self.classes or []) if c.stream} | self.dep_streams()
        grown = True
        while grown:                      # the types that name them, to the end
            grown = False
            for t in self.types:
                if t[0].upper() not in names and any(bare(n).upper() in names for n in names_in(t[1])):
                    names.add(t[0].upper())
                    grown = True
        return any(bare(n).upper() in names for x in texts if isinstance(x, str) for n in names_in(x))

    def method(self, c, d, sset):
        what = '%s.%s' % (c.name, pasread.render_routine(d))
        if d.get('generic') or d.rkind == 'operator':
            return self.lose(what, 'no method a script can call')
        if (c.name.upper(), d.name.upper()) in EXCLUDE:
            return self.lose(what, "the run time's own: a script that calls it breaks the heap or the C++ ABI")
        if any(x.split()[0] in ('message', 'dispid') for x in d.dirs):
            return self.lose(what, 'a message handler')
        if d.rkind in ('constructor', 'destructor') and d.get('cls'):
            return self.lose(what, 'a class constructor or destructor')
        if d.rkind == 'destructor' and (c.name.upper(), d.name.upper()) != ('TOBJECT', 'DESTROY'):
            return self.lose(what, "a destructor: a script frees an object with Free or TObject's Destroy")
        # a default a script cannot read whose value is a number (TApplication.MessageBox's Flags = MB_OK): that
        if any(p.default is not None and not self.default_ok(p.default) and self.number(p.default, sset) is not None
               for p in d.params):
            d = pasread.Node('routine', d.name, **dict((k, v) for k, v in d.__dict__.items() if k not in ('kind', 'name')))
            ps = []
            for p in d.params:
                if p.default is not None and not self.default_ok(p.default) and \
                        self.number(p.default, sset) is not None:
                    p = pasread.Node(p.kind, p.name, **dict((k, v) for k, v in p.__dict__.items()
                                                            if k not in ('kind', 'name')))
                    p.default = str(self.number(p.default, sset))
                ps.append(p)
            d.params = ps
        # parameters a script cannot pass that all have defaults (TParser.Create's AOnError = nil): the script's
        # declaration ends before them, and the wrapper leaves them to their defaults
        for i, p in enumerate(d.params):
            if p.type is not None and isinstance(p.type, str) and p.default is not None and \
                    all(q.default is not None for q in d.params[i:]) and \
                    any(not self.usable(what, [q.type], sset, quiet=True) or not self.default_ok(q.default)
                        for q in d.params[i:]):
                self.lose(what, 'from %s on left to the defaults: of a type or a default a script has not' % p.name)
                d = pasread.Node('routine', d.name, **dict((k, v) for k, v in d.__dict__.items()
                                                           if k not in ('kind', 'name')))
                d.params = d.params[:i]
                break
        texts = []
        for p in d.params:
            if p.get('attr'):
                return self.lose(what, 'a [ref] parameter: ' + p.name)
            if p.type is None:
                # an untyped buffer with its count (TStream.Read(var Buffer; Count)): a script passes a string,
                # whose characters are the buffer, as the hand-written unit had it (AnyString)
                if p.mode not in ('var', 'const', 'out') or not any(COUNT_PARAM.search(q.name) for q in d.params
                                                                    if q is not p):
                    return self.lose(what, 'an untyped parameter: ' + p.name)
                continue
            if merge.norm(p.type) in ('comp', 'shortstring') and p.mode in ('var', 'out'):
                return self.lose(what, "a %s by reference: a script has none" % p.type)
            texts.append(p.type)
        if d.result is not None:
            texts.append(d.result)
        ren = self.local_types(c, what, texts, c.unit, sset)
        if ren is None:
            return
        sset = self.usable(what, texts, sset, skip=set(ren))
        if not sset:
            return
        m = Member('M', d, sset)
        m.ren = ren
        m.streams = self.streams_in(texts)
        c.methods.append(m)

    def prop(self, c, d, sset):
        what = 'property %s.%s' % (c.name, d.name)
        if not d.get('read') and not d.get('write'):
            return self.lose(what, 'neither read nor written')
        if any(p.type is None for p in d.params):
            return self.lose(what, 'an untyped index')
        ren = self.local_types(c, what, [d.type] + [p.type for p in d.params], self.home_unit(c, d), sset,
                               d.get('home_cls') or c.name)
        if ren is None:
            return
        sset = self.usable(what, [d.type], sset, prop=True, skip=set(ren))
        if sset:
            sset = self.usable(what, [p.type for p in d.params], sset, skip=set(ren))
        if not sset:
            return
        if not all(re.fullmatch(r'[\w.]+', x) for x in [d.type] + [p.type for p in d.params]):
            return self.lose(what, 'a type RegisterProperty cannot name: ' + d.type)
        m = Member('P', d, sset)
        m.ren = ren
        m.event = bare(d.type).upper() in self.event_types
        if m.event and d.params:
            return self.lose(what, 'an indexed event')
        m.streams = self.streams_in([d.type] + [p.type for p in d.params])
        c.props.append(m)

    def name_methods(self):
        """run time names: per class, the overloads of a name in a fixed order (oldest space first) NAME, NAME$2 ...;
        the wrapper of each PS_Name_k"""
        for c in self.classes:
            by = {}
            for m in c.methods:
                by.setdefault(m.d.name.upper(), []).append(m)
            for name, ms in by.items():
                ms.sort(key=lambda m: first_space(m.sset))
                for k, m in enumerate(ms, 1):
                    m.imp = name if k == 1 else '%s$%d' % (name, k)
                    m.ov = len(ms) > 1 or 'overload' in m.d.dirs
                    m.wrap = None if (c.name.upper(), name) in DIRECT else 'PS_%s_%d' % (m.d.name, k)

    def member_decl(self, c, m, uni):
        return renamed(m, self._member_decl(c, m, uni), 0)

    def _member_decl(self, c, m, uni):
        d = m.d
        if m.kind == 'P':
            return script_type(d.type, uni) + ''.join(' ' + script_type(p.type, uni) for p in d.params)
        ps = []
        for p in d.params:
            name = 'A' + p.name if p.name.lower() in PS_RESERVED_PARAMS else p.name
            if p.type is None:
                s = name + ': AnyString'
            else:
                s = (p.mode + ' ' if p.mode else '') + name + ': ' + script_type(p.type, uni)
            if p.default is not None:
                s += ' = ' + self.default(p.default)
            ps.append(s)
        s = '%s %s' % ('procedure' if d.rkind == 'destructor' else d.rkind, d.name)
        if ps:
            s += '(' + '; '.join(ps) + ')'
        if d.result is not None:
            s += ': ' + script_type(d.result, uni)
        s += ';'
        if m.ov:
            s += ' overload;'
        return s

    def const(self, g):
        keep = []
        for t, sset, d in g.variants:
            v = (d.get('value') or '').strip()
            if re.fullmatch(r'[A-Za-z_]\w*(\.\w+)+', v) and bare(v).upper() == d.name.upper() and enum_of(v, True):
                et = v.split('.')[-2]
                if scoped_enum(et) and self.need(et, sset):
                    # System.UITypes declares it scoped: the script's fpDefault is this constant, as Delphi's
                    self.items.append(('C', d.name, 'enum:' + et, sset, g.unit))
                    continue
                self.lose('const ' + d.name, 'a value of an enumeration, which its type registers: ' + v)
            elif any(bare(n).upper() in self.known for n in names_in(v)):
                self.lose('const ' + d.name, 'an object, which no AddConstant takes: ' + v)
            elif re.fullmatch(r'[A-Za-z_][\w.]*\s*\(.*\)', v) and pointer_type(re.match(r'[A-Za-z_][\w.]*', v).group(0)):
                # SynEdit's NullRange = TSynEditRange(-1), a Pointer
                self.lose('const ' + d.name, 'a pointer, which no AddConstant takes: ' + v)
            elif self.lib.late and re.fullmatch(r'\[\s*[A-Za-z_][\w.]*(\s*,\s*[A-Za-z_][\w.]*)*\s*\]', v):
                # a set of an enumeration's values (Dialogs' mbYesNoCancel = [mbYes, mbNo, mbCancel]): a constant of
                # the set type of that enumeration, of the host's value
                st = self.set_type_of(enum_of(v.strip('[] ').split(',')[0].strip()), sset)
                if st:
                    self.items.append(('C', d.name, 'set:' + st, sset, g.unit))
                else:
                    self.lose('const ' + d.name, 'a set of no set type imported: ' + v)
            elif re.fullmatch(r'[A-Za-z_][\w.]*\s*\(.*\)', v) and enum_type(re.match(r'[A-Za-z_][\w.]*', v).group(0)):
                # a value of an enumeration by a cast (Registry's rdNone of Delphi 12 = TRegDataType(... + 1)): a
                # constant of that type, of the host's value
                et = bare(re.match(r'[A-Za-z_][\w.]*', v).group(0))
                if self.need(et, sset):
                    self.items.append(('C', d.name, 'enum:' + et, sset, g.unit))
                else:
                    self.lose('const ' + d.name, 'a value of an enumeration not imported: ' + v)
            else:
                keep.append([t, sset, d])
        ng = merge.Group(g.key)
        ng.variants, ng.unit = keep, g.unit
        super().const(ng)

    def set_type_of(self, en, sset):
        """the name of a set type of enumeration en that the script has in the spaces sset, or None"""
        if not en:
            return None
        for n, hits in sorted(type_index().items()):
            for u, g, _ in hits:
                if any(d.kind == 'set' and bare(d.of.strip()).upper() == en.upper() for t, ss, d in g.variants
                       if ss & sset) and self.need(n, sset):
                    return next(d.name for t, ss, d in g.variants if d.kind == 'set')
        return None

    def collect(self):
        self.select()
        self.twins()
        self.name_routines()
        consts = legacy.load_consts(self.lib.legacy)
        for g in self.groups:
            k = g.key[0]
            if k == 'C' or k == 'V' and g.key[1] in consts:
                self.const(g)
            elif k == 'R':
                self.routine(g)
            elif k == 'T' and g.key[1] not in self.known:
                for t, sset, d in g.variants:
                    if d.kind in ('enum', 'set', 'subrange', 'alias', 'strong', 'array', 'record', 'proc'):
                        self.need(d.name, None)
        own = {g.key[1]: set(g.spaces()) for g in self.groups if g.key[0] == 'C'}
        for unit, names, typ in EXTRA_CONSTS.get(self.lib.name, ()):
            for g in merge.merge(unit)[1]:
                if g.key[0] == 'C' and g.key[1] in names:
                    for t, ss, d in g.variants:
                        ss = (ss & self.universe) - own.get(g.key[1], set())
                        if ss and self.need(typ, ss):
                            self.items.append(('C', d.name, 'uint:' + typ, ss, unit))
        for n in EXTRA_TYPES.get(self.lib.name, []):
            self.need(n, None)
        for c in self.classes:
            self.gather(c)
        for c in self.classes:
            self.collisions(c)
        self.name_methods()
        for c in self.classes:
            seen = {}
            for m in c.methods + c.props:
                for uni, part in uni_parts(m.sset):
                    if part:
                        decl = self.member_decl(c, m, uni)
                        key = (m.kind, m.d.name.upper(), re.sub(r'\s*overload;$', '', decl))
                        dup = part & seen.get(key, set())
                        if dup:
                            self.lose('%s.%s (%s)' % (c.name, decl, ', '.join(sorted(dup, key=ORDER.index))),
                                      'the same declaration as another overload there')
                            part = part - dup
                            if not part:
                                continue
                        seen.setdefault(key, set()).update(part)
                        for i, (dd, ss) in enumerate(m.decls):
                            if dd == decl:
                                m.decls[i] = (dd, ss | part)
                                break
                        else:
                            m.decls.append((decl, set(part)))
                m.sset = set().union(*[x[1] for x in m.decls]) if m.decls else set()
            c.methods = [m for m in c.methods if m.sset]
            c.props = [m for m in c.props if m.sset]

    # ------------------------------------------------------------------ acceptance

    def accept(self):
        build_accept()
        self.order_types()
        d = os.path.join(spaces.HERE, 'loss')
        os.makedirs(d, exist_ok=True)
        refused = {}                                  # key -> {space: message}
        for sp in sorted(self.universe, key=ORDER.index):
            uni = unicode_in({sp})
            cmds, refs = [], []
            for c in self.dep_classes + self.classes:
                if sp in c.sset:
                    cmds.append('K %s|%s' % (c.name, self.parent(c.name.upper(), c.nodes[sp]) if c.nodes else ''))
                    refs.append(None)
            for i, (name, decl, sset, flags, foreign, u) in enumerate(self.types):
                if sp not in sset:
                    continue
                cmds.append('B %s|%s' % (name, flags['base']) if flags.get('base') else
                            'T %s|%s|%s' % (name, decl if uni else ansi(decl), enum_flags(flags)))
                refs.append(('T', i))
            for i, it in enumerate(self.items):
                if it[0] == 'F' and sp in it[2]:
                    decl = self.ps_decl(it[1], it[4])
                    cmds.append('F %s|%s' % (decl if uni else ansi(decl), it[3]))
                    refs.append(('F', i))
            for c in self.classes:
                for m in c.methods + c.props:
                    for j, (decl, ss) in enumerate(m.decls):
                        if sp not in ss:
                            continue
                        dd = decl if uni else ansi(decl)
                        if m.kind == 'M':
                            cmds.append('M %s|%s|%s' % (c.name, dd, m.imp))
                        else:
                            acc = ('R' if m.d.get('read') else '') + ('W' if m.d.get('write') else '')
                            cmds.append('P %s|%s|%s|%s' % (c.name, m.d.name, dd, acc))
                        refs.append(('M', id(m), j))
                if sp in c.stubs:
                    cmds.append('M %s|constructor Create;|CREATE' % c.name)
                    refs.append(('S', c.name))
            p = os.path.join(d, '%s.%s.cmd' % (self.lib.name, sp))
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write('\n'.join(cmds) + '\n')
            subprocess.run([ACCEPT, p], check=True, timeout=300)
            res = [x for x in open(p[:-4] + '.out', encoding='utf-8').read().splitlines() if not x.startswith('#')]
            assert len(res) == len(refs), (sp, len(res), len(refs))
            for cmd, ref, r in zip(cmds, refs, res):
                if r == 'OK':
                    continue
                if ref is None:
                    raise SystemExit('psaccept refuses a class in %s: %s: %s' % (sp, cmd, r))
                refused.setdefault(ref, {})[sp] = (cmd, r)
        types = []
        for i, t in enumerate(self.types):
            bad = refused.get(('T', i), {})
            if bad:
                self.lose('type %s (%s)' % (t[0], ', '.join(sorted(bad))), 'PascalScript refuses %s: %s'
                          % (t[1], sorted(bad.values())[0][1]))
            if t[2] - set(bad):
                types.append((t[0], t[1], t[2] - set(bad)) + t[3:])
        self.types = types
        items = []
        for i, it in enumerate(self.items):
            bad = refused.get(('F', i), {}) if it[0] == 'F' else {}
            if bad:
                self.lose('%s (%s)' % (pasread.render_routine(it[1]), ', '.join(sorted(bad, key=ORDER.index))),
                          'PascalScript refuses %s: %s' % (self.ps_decl(it[1], it[4]),
                                                          sorted(x[1] for x in bad.values())[0]))
            if it[0] != 'F' or it[2] - set(bad):
                items.append(it if it[0] != 'F' else it[:2] + (it[2] - set(bad),) + it[3:])
        self.items = items
        for c in self.classes:
            for m in c.methods + c.props:
                for j, (decl, ss) in enumerate(m.decls):
                    bad = refused.get(('M', id(m), j), {})
                    if bad:
                        self.lose('%s.%s (%s)' % (c.name, decl, ', '.join(sorted(bad, key=ORDER.index))),
                                  'PascalScript refuses it: %s' % sorted(x[1] for x in bad.values())[0])
                        m.decls[j] = (decl, ss - set(bad))
                m.decls = [x for x in m.decls if x[1]]
                m.sset = set().union(*[x[1] for x in m.decls]) if m.decls else set()
            c.methods = [m for m in c.methods if m.sset]
            c.props = [m for m in c.props if m.sset]
            bad = refused.get(('S', c.name), {})
            if bad:
                self.lose('%s.Create (%s)' % (c.name, ', '.join(sorted(bad))), 'PascalScript refuses the stub')
                c.stubs -= set(bad)
        if self.lib.late:
            self.legacy_aliases()

    # the parameter types the hand-written plugins wrote otherwise than the compilers' sources
    LEGACY_SYN = {'longint': 'integer', 'longword': 'cardinal', 'dword': 'cardinal'}

    # what a register of Win32 holds: a parameter of these types a method does not read
    REGISTER_TYPES = {'hwnd', 'thandle', 'integer', 'longint', 'cardinal', 'longword', 'boolean', 'word', 'byte'}

    def legacy_score(self, m, types, sp=None):
        """(2, retyped) where method m takes the hand-written declaration's parameter types (some may take defaults),
        retyped: [(index, type)] of the untyped ones it typed (TRegistry.ReadBinaryData's var Buffer: Integer); else
        (0, None). (1, []) where m takes the declaration's first ones only, in space sp of Delphi Win32, and the rest
        is in a register m does not read (Self, then two; a result in EAX, none by a hidden parameter): the
        hand-written plugin bound it so (Delphi 7's TOpenDialog.Execute, of no parameter, as Execute(Parent: HWND))"""
        ps = m.d.params
        if types is not None and sp is not None and spaces.BY_NAME[sp].family == 'delphi' and sp.endswith('-w32') and \
                len(ps) < len(types) <= 2 and all(t in self.REGISTER_TYPES for t in types[len(ps):]) and \
                m.d.rkind != 'constructor' and not any(d in pasread.CALLCONV and d != 'register' for d in m.d.dirs) and \
                (m.d.result is None or bare(merge.norm(m.d.result)) in self.REGISTER_TYPES) and \
                self.legacy_score(m, types[:len(ps)])[0] == 2:
            return 1, []
        if types is None or not sum(1 for p in ps if p.default is None) <= len(types) <= len(ps):
            return 0, None

        def syn(t):
            return self.LEGACY_SYN.get(t, t)
        retyped = []
        for i, (p, t) in enumerate(zip(ps, types)):
            if p.type is None and p.mode in ('var', 'const', 'out'):
                retyped.append((i, t))
            elif p.type is None or syn(bare(merge.norm(p.type))) != syn(t):
                return 0, None
        return 2, retyped

    def legacy_target(self, by, h, kind, name, types, sp):
        """(class, member, renamed) a call of the hand-written member resolves to in space sp: of h's class or its
        nearest ancestor of this library, by its name, else by its name without UnitParser's overload number
        (TRegistry.Create1: Create); None where none takes its parameters"""
        chain = [x.name.upper() for x in self.chain(h.name.upper(), sp)]
        base = re.sub(r'\d+$', '', name)
        for renamed, nm in ((False, name.upper()), (True, base.upper())):
            if renamed and base == name:
                break
            best = None
            for cn in chain:
                c = by.get(cn)
                if c is None:
                    break                     # an earlier library's: its members are bound there
                for m in (c.props if kind == 'P' else c.methods):
                    if m.d.name.upper() != nm or sp not in m.sset or m.alias:
                        continue
                    score, rt = (2, []) if kind == 'P' else self.legacy_score(m, types, sp)
                    if score and (best is None or score > best[0]):
                        best = (score, c, m, rt)
            if best:
                return best[1], best[2], renamed, best[3]
        return None

    def legacy_aliases(self):
        """the members the hand-written plugin's compile side registered (legacy.load_members): compiled bytecode
        names each by that class and that name. Where the member a script's call resolves to is bound on another
        class (TIniFile.Create: TCustomIniFile's) or under another name (ReadInteger of Delphi 10: READINTEGER$2),
        the run time registers it on that class under the old name too (Cls.aliases); a name no compiler declares
        (UnitParser's TRegistry.Create1 for an overload of Create) is a member a script declares too"""
        by = {c.name.upper(): c for c in self.classes if not c.bare}
        acc, miss = {}, {}
        for h, kind, name, decl in legacy.load_members(self.lib.legacy):
            if kind == 'K':
                continue                      # the class itself (its parent): the tests' old compile side
            c = by.get(h.upper())
            what = "%s.%s, the hand-written plugin's" % (h, name)
            if c is None:
                self.lose(what, 'no class of this library')
                continue
            types = legacy.param_types(decl)[1] if kind == 'M' else None
            for sp in sorted(c.sset, key=ORDER.index):
                t = self.legacy_target(by, c, kind, name, types, sp)
                if t is None:
                    miss.setdefault((what, 'no member takes its parameters: ' + decl), set()).add(sp)
                    continue
                x, m, renamed, rt = t
                imp = (m.d.name if kind == 'P' else m.imp).upper()
                if x is c and imp == name.upper() and not rt:
                    continue
                own = c.props if kind == 'P' else c.methods
                if any(sp in y.sset and (y.d.name if kind == 'P' else y.imp or '').upper() == name.upper()
                       for y in own if y is not m):
                    miss.setdefault((what, 'its name is another member of the class there'), set()).add(sp)
                    continue
                acc.setdefault((h.upper(), kind, name.upper(), id(m), tuple(rt)),
                               [c, kind, name, x, m, renamed, rt, set()])[7].add(sp)
        for (what, why), sps in miss.items():
            self.lose('%s (%s)' % (what, ', '.join(sorted(sps, key=ORDER.index))), why)
        for c, kind, name, x, m, renamed, rt, sset in acc.values():
            a = Member(m.kind, m.d, sset)
            a.alias, a.imp, a.wrap = (x, m), name.upper(), m.wrap
            a.event, a.streams, a.ren = m.event, m.streams, m.ren
            if not (renamed or rt):
                c.aliases.append(a)
                continue
            # a member a script declares too: the member's declaration, named so, its untyped parameters typed as
            # the hand-written one had them, an overload beside the member there
            pat = r'(?i)^(\w+\s+)%s\b' % re.escape(m.d.name)
            a.decls = []
            for d, ss in m.decls:
                if ss & sset:
                    d = re.sub(r'\s*overload;$', '', d)
                    if renamed:
                        d = re.sub(pat, lambda r: r.group(1) + name, d)
                    if rt:
                        d = self.retype(d, rt) + ' overload;'
                    a.decls.append((d, ss & sset))
            if rt:
                m.ov = True
                m.decls = [(d if d.endswith(' overload;') else d + ' overload;', ss) for d, ss in m.decls]
            (c.props if kind == 'P' else c.methods).append(a)

    @staticmethod
    def retype(decl, rt):
        """a method's script declaration, the untyped parameters of rt [(index, type)] typed so, by reference: the
        native call takes the variable's address (a script's AnyString passes its characters')"""
        i, j = decl.index('('), decl.rindex(')')
        ps = decl[i + 1:j].split('; ')
        for k, t in rt:
            ps[k] = 'var ' + re.sub(r':\s*AnyString$', ': ' + t, re.sub(r'^(var|const|out)\s+', '', ps[k]))
        return decl[:i + 1] + '; '.join(ps) + decl[j:]

    # ------------------------------------------------------------------ the units

    def uses(self):
        out = super().uses()
        ownset = {p[0].lower() for p in self.lib.parts}
        own = [x for x in out if x[0].lower() in ownset]
        rest = [[n, set(ss)] for n, ss in out if n.lower() not in ownset]
        for dn in self.used_libs():
            for unit, which in LIBS[dn].parts:
                if unit == 'System' or unit.lower() in ownset:
                    continue
                ss = set(merge.load(unit)) & self.universe
                hit = next((x for x in rest if x[0].lower() == unit.lower()), None)
                if hit is None:
                    rest.append([unit, ss])
                else:
                    hit[1] |= ss          # the LCL's Buttons uses Menus, Delphi's does not
        # a bare class's unit, and those its interface uses: a redeclared property takes its type from there
        # (TCustomLabeledEdit.EditMask: Mask's TEditMask is MaskUtils'). A unit used nowhere yet goes first,
        # where it hides nothing
        for k in self.classes:
            for sp, u in k.units.items():
                if sp not in self.universe:
                    continue
                um = _UNITS.get(u, {}).get(sp)
                fpc = spaces.BY_NAME[sp].family == 'fpc'
                for n in [u] + [x if fpc and '.' in x else spaces.short(x) for x in (um.uses if um else [])]:
                    if n.lower() in ('system', 'sysinit'):
                        continue
                    hit = next((x for x in rest + [list(o) for o in own] if x[0].lower() == n.lower()), None)
                    if hit is None:
                        rest.insert(0, [n, {sp}])
                    else:
                        hit[1].add(sp)
        # ERangeError of PS_CheckRange in every space (the LCL's Buttons uses SysUtils, Delphi's does not); a unit
        # used nowhere yet goes first, where it hides nothing
        if not any(o[0].lower() == 'sysutils' for o in own):
            hit = next((x for x in rest if x[0].lower() == 'sysutils'), None)
            if hit is None:
                rest.insert(0, ['SysUtils', set(self.universe)])
            else:
                hit[1] |= self.universe
        return [tuple(x) for x in rest] + own

    @staticmethod
    def member_names(m):
        texts = ([m.d.type] if m.kind == 'P' else [m.d.result]) + [p.type for p in m.d.params]
        return {bare(n).upper() for x in texts if isinstance(x, str) for n in names_in(x)}

    def dep_plan(self):
        """(the libraries before this one whose classes its members and routines name, {class: its parent} of the
        classes registered only where their parent is). The compile side registers the first ones first (Forms
        names Menus' TMainMenu, as Delphi's Forms uses Menus); a class whose parent's library nothing else needs
        (Buttons' TBaseNavigator of ExtCtrls' TCustomPanel) waits for its parent instead of taking the library in,
        so a host leaves out what it does not want (TPSImport_StdCtrls.EnableExtCtrls)"""
        if getattr(self, '_plan', None) is not None:
            return self._plan
        names = set()
        for c in self.classes:
            for m in c.methods + c.props:
                names |= self.member_names(m)
        for it in self.items:
            if it[0] == 'F':
                names |= {bare(n).upper() for x in [p.type for p in it[1].params] + [it[1].result]
                          if isinstance(x, str) for n in names_in(x)}
        used = {self.cls_lib[n] for n in names if n in self.cls_lib}
        # a bare class of an earlier library that this one needs only as a parent is registered here too (Grids'
        # TInplaceEdit of Mask's TCustomMaskEdit, which ExtCtrls has): it is no reason to wait for that library
        mine, extra = {c.name.upper() for c in self.classes}, []

        def take(par):
            if par in self.bare_names and par not in mine and self.cls_lib.get(par) not in used:
                b = next(x for x in self.dep_classes if x.name.upper() == par)
                mine.add(par)
                for pp in {self.parent(par, b.nodes[sp]) for sp in b.sset}:
                    take(pp)                  # its own bare parent first (TCustomImageList's TBaseImageList)
                extra.append(b)
        for c in self.classes:
            for par in {self.parent(c.name.upper(), c.nodes[sp]) for sp in c.sset}:
                take(par)
        self.classes = extra + self.classes
        cond = {}
        for c in self.classes:                # parents first: a descendant of a waiting class waits too
            for par in {self.parent(c.name.upper(), c.nodes[sp]) for sp in c.sset}:
                if par in cond or (par in self.cls_lib and self.cls_lib[par] not in used and
                                   par not in {x.name.upper() for x in extra}):
                    cond[c.name.upper()] = next((x.name for x in self.dep_classes + self.classes
                                                 if x.name.upper() == par), par)
        self._plan = [dn for dn in self.lib.deps if dn in used], cond
        return self._plan

    def used_libs(self):
        return self.dep_plan()[0]

    def wrapper_params(self, d, sset, home=None):
        """the wrapper's parameters and the call's arguments"""
        ps, args = [], []
        for i, p in enumerate(d.params, 1):
            n = 'PSA%d' % i
            if p.type is None:
                ps.append(n + ': Pointer')
                args.append(n + '^')
            else:
                ps.append('%s%s: %s' % (p.mode + ' ' if p.mode else '', n,
                                        wrapper_type(self.qualified(p.type, sset, home))))
                args.append(n)
        return ps, args

    def class_lines(self, c):
        """the class's subclass with its wrappers (declaration, implementation)"""
        decl, impl = [], []
        cn = '%s_PS' % c.name
        for m in c.methods:
            if m.wrap is None or m.alias:
                continue
            d = m.d
            ps, args = self.wrapper_params(d, m.sset, c.unit)
            ps = [renamed(m, x, 1) for x in ps]
            call = d.name + ('(%s)' % ', '.join(args) if args else '')
            kind = 'procedure' if d.rkind == 'destructor' else d.rkind
            sig = '%s %%s%s%s;' % (kind, '(%s)' % '; '.join(ps) if ps else '',
                                   ': ' + renamed(m, wrapper_type(self.qualified(d.result, m.sset, c.unit)), 1)
                                   if d.result is not None else '')
            body = ('Result := %s;' % call) if d.result is not None else call + ';'
            checks = [self.check_line('PSA%d' % i, renamed(m, wrapper_type(self.qualified(p.type, m.sset, c.unit)), 1))
                      for i, p in enumerate(d.params, 1)
                      if p.type is not None and p.mode not in ('var', 'out') and self.enum_like(p.type, m)]
            if checks:
                body = ' '.join(checks) + ' ' + body
            o, cl = merge.directives(m.sset, c.sset)
            decl += [x for x in ['    ' + o if o else None, '    ' + sig % m.wrap, '    ' + cl if cl else None] if x]
            impl += [x for x in [o or None, sig % (cn + '.' + m.wrap), 'begin', '  ' + body, 'end;', cl or None, '']
                     if x is not None]
        for m in c.props:
            if m.alias:
                continue
            d = m.d
            home = self.home_unit(c, d)

            def q(t):
                if t.upper() in m.ren:
                    return m.ren[t.upper()][1]    # TCustomButton.TButtonStyle
                if home != c.unit and re.fullmatch(r'[A-Za-z_]\w*', t) and \
                        any(node_in(home, sp, t) is not None for sp in m.sset) and \
                        any(node_in(c.unit, sp, t) is not None for sp in m.sset):
                    return '%s.%s' % (home, t)    # TControlBar's OnCanResize: Controls', not ExtCtrls' own
                return self.qualified(t, m.sset, c.unit)
            idx = ['const PSA%d: %s' % (i, q(p.type)) for i, p in enumerate(d.params, 1)]
            sub = '[%s]' % ', '.join('PSA%d' % i for i in range(1, len(d.params) + 1)) if d.params else ''
            t = wrapper_type(q(d.type))
            o, cl = merge.directives(m.sset, c.sset)
            wbody = '%s%s := T;' % (d.name, sub)
            if self.enum_like(d.type, m):
                wbody = '%s %s' % (self.check_line('T', t), wbody)
            for acc, head, body in (('read', 'var T: ' + t, 'T := %s%s;' % (d.name, sub)),
                                    ('write', 'const T: ' + t, wbody)):
                if not d.get(acc):
                    continue
                sig = 'procedure %%s(%s);' % '; '.join([head] + idx)
                w = 'PS_%s_%s' % (d.name, 'R' if acc == 'read' else 'W')
                decl += [x for x in ['    ' + o if o else None, '    ' + sig % w, '    ' + cl if cl else None] if x]
                impl += [x for x in [o or None, sig % (cn + '.' + w), 'begin', '  ' + body, 'end;', cl or None, '']
                         if x is not None]
        head = ['  %s = class(%s)' % (cn, c.name), '  public'] + decl + ['  end;', '']
        return head, impl

    def block(self, sset, owner, body):
        out = []
        self.guarded(out, sset, owner, body, ind='')
        return out

    def reg_class_lines(self, c):
        """the runtime registrations of c's members, in a with Cl.Add(c): one block of lines each"""
        out = []
        meth = [m for m in c.aliases if m.kind == 'M']
        props = [m for m in c.aliases if m.kind == 'P']
        for ms, ps in ((c.methods, c.props), (meth, props)):
            if ms is meth and c.aliases:
                out.append(["{ under the hand-written plugin's names too, which compiled bytecode names }"])
            for m in ms:
                if m.alias and m.alias[0] is c and m.imp == m.alias[1].imp:
                    continue                  # a member's typed overload: the member's own registration binds it
                # an alias binds its member, of the class that declares it (TIniFile's CREATE: TCustomIniFile's Create)
                k = m.alias[0].name if m.alias else c.name
                ptr = '@%s.%s' % (k if m.wrap is None else k + '_PS', m.d.name if m.wrap is None else m.wrap)
                how = 'RegisterConstructor' if m.d.rkind == 'constructor' else 'RegisterMethod'
                out.append(self.block(m.sset, c.sset, ["%s(%s, '%s');" % (how, ptr, m.imp)]))
            for m in ps:
                k = (m.alias[0].name if m.alias else c.name) + '_PS'
                r = '@%s.PS_%s_R' % (k, m.d.name) if m.d.get('read') else 'nil'
                w = '@%s.PS_%s_W' % (k, m.d.name) if m.d.get('write') else 'nil'
                how = 'RegisterEventPropertyHelper' if m.event else 'RegisterPropertyHelper'
                out.append(self.block(m.sset, c.sset, ["%s(%s, %s, '%s');" % (how, r, w,
                                                                             (m.imp or m.d.name).upper())]))
        if c.stubs:
            out.append(self.block(c.stubs, c.sset, ["RegisterConstructor(@PS_Refuse_%s, 'CREATE');" % c.name]))
        return out

    def cname(self, n):
        return next((x.name for x in self.dep_classes + self.classes if x.name.upper() == n), n)

    def comp_member_lines(self, c):
        """the compile side registrations of c's members, on C: one block of lines each"""
        out = []
        if c.abstract:
            out.append(self.block(c.abstract, c.sset, ['C.IsAbstract := True;']))
        for m in c.methods + c.props:
            for decl, ss in m.decls:
                if m.kind == 'M':
                    line = 'C.RegisterMethod(%s, %s);' % (lit(decl), lit(m.imp))
                else:
                    acc = 'ipt' + ('R' if m.d.get('read') else '') + ('W' if m.d.get('write') else '')
                    line = "C.RegisterProperty('%s', %s, %s);" % (m.d.name, lit(decl), acc)
                if m.streams:
                    line = 'if lStreams then ' + line
                waits = sorted(n for n in self.member_names(m) if n in self.dep_plan()[1])
                if waits:
                    line = 'if %s then %s' % (' and '.join("(Cl.FindClass('%s') <> nil)" % self.cname(n) for n in waits),
                                              line)
                out.append(self.block(ss, c.sset, [line]))
            if m.kind == 'P' and m.d.get('isdefault'):
                out.append(self.block(m.sset, c.sset, ["C.SetDefaultPropery('%s');" % m.d.name]))
        if c.stubs:
            out.append(self.block(c.stubs, c.sset, ["C.RegisterMethod('constructor Create;', 'CREATE');"]))
        return out

    def add_class_lines(self, c, var=None, wait=False):
        """the compile side's AddClassN of c, under the guard of each parent it has; with wait, only where that
        parent is registered (dep_plan)"""
        by = {}
        for sp in c.sset:
            by.setdefault(self.parent(c.name.upper(), c.nodes[sp]), set()).add(sp)
        out = []
        for par, ss in sorted(by.items()):
            pc = next((x.name for x in self.dep_classes + self.classes if x.name.upper() == par), par)
            call = "Cl.AddClassN(%s, '%s')" % ("Cl.FindClass('%s')" % pc if par else 'nil', c.name)
            if var:
                line = '%s := %s;' % (var, call)
            elif wait and par:
                line = "if (Cl.FindClass('%s') = nil) and (Cl.FindClass('%s') <> nil) then %s;" % (c.name, pc, call)
            else:
                line = "if Cl.FindClass('%s') = nil then %s;" % (c.name, call)
            self.guarded(out, ss, c.sset, [line], ind='')
        return out

    def write(self):
        lib = self.lib
        uni = self.universe
        self.dep_plan()                       # it may take a bare parent of an earlier library in (self.classes)
        per = 100
        head = ['{ generated by Generator/emit.py from the interfaces of Delphi 7 to 13.2 and FPC 3.2.2 (api/merged);',
                '  do not edit: change the generator and run it again }']
        # a library with a stream class takes Streams too (SynEdit's TWideFileStream of the classic line's SynUnicode)
        streams_arg = lib.streams or any(k.stream for k in self.classes)
        sig_main = 'procedure %s(Cl: TPSPascalCompiler%s)' % (lib.centry, '; Streams: Boolean = True' if streams_arg
                                                                else '')
        rsig_main = 'procedure %s(Cl: TPSRuntimeClassImporter%s)' % (lib.rentry, '; Streams: Boolean = True'
                                                                    if streams_arg else '')
        tc = '%s_TypesAndConsts' % lib.centry

        def cls_sig(c, side):
            arg = '; Streams: Boolean' if c.name.upper() in LEGACY_STREAMS else ''
            return 'procedure %sRegister%s(Cl: %s%s)' % (side, c.name, 'TPSPascalCompiler' if side == 'SI' else
                                                         'TPSRuntimeClassImporter', arg)
        # ---- compile side
        c = head + ['unit %s;' % lib.cfile, '', '{$I PascalScript.inc}', '', 'interface', '', 'uses',
                    '  uPSCompiler, uPSUtils;', '', 'procedure %s(Cl: TPSPascalCompiler);' % tc]
        for k in self.classes:
            self.guarded(c, k.sset, uni, [cls_sig(k, 'SI') + ';'], ind='')
        ul = self.uses_lines()
        used_libs = self.used_libs()
        if used_libs:
            ul[-1] = ul[-1][:-1] + ','
            ul.append('  %s;' % ', '.join(LIBS[dn].cfile for dn in used_libs))
        # a hand-written entry of a class that is generated now (TMenuItemStack: its parent TStack is bare) stays
        # where the class is not (the LCL has none)
        gen = {('%sRegister%s' % (sd, k.name)).upper(): k.sset for k in self.classes for sd in ('SI', 'RI')}
        legacy = []
        for x in LEGACY_ENTRIES.get(lib.name, []):
            ss = uni - gen.get(re.match(r'procedure (\w+)', x[1]).group(1).upper(), set())
            if ss:
                o, cl = merge.directives(ss, uni)
                wrap = (lambda ls, o=o, cl=cl: ([o] if o else []) + ls + ([cl] if cl else []))
                legacy.append((x[0], wrap([x[1]]), wrap([x[1]] + x[2])))
        legacy_c = [x for x in legacy if x[0] == 'C']
        legacy_r = [x for x in legacy if x[0] == 'R']
        c += [y for x in legacy_c for y in x[1]]
        c += ['', sig_main + ';', '', 'implementation', ''] + ul + ['']
        if streams_arg:
            c += ['var', '  { the Streams of the entry, while it registers the classes; True for a class registered alone }',
                  '  lLibStreams: Boolean = True;', '']
        for x in legacy_c:
            c += x[2] + ['']
        blocks = []
        for name, decl, sset, flags, foreign, u in self.types:
            body = []
            if flags.get('scoped'):
                body.append('S.ScopedEnums := True;')
            if flags.get('minenum', 1) != 1:
                body.append('S.MinEnumSize := %d;' % flags['minenum'])
            line = ("S.AddType('%s', %s).ExportName := True;" % (name, flags['base']) if flags.get('base') else
                    "S.AddTypeS('%s', %s);" % (name, lit(decl)))
            if foreign:
                line = "if S.FindType('%s') = nil then %s" % (name, line)
            if self.streams_in([decl]):
                line = "if S.FindClass('TStream') <> nil then " + line     # TStreamProc names TStream
            refs = sorted(self.class_refs(name, decl))
            if refs and not self.streams_in([decl]):
                # TCMCancelMode's Sender: TControl; the entry registers the classes first, SIRegister_Controls_
                # TypesAndConsts alone has none
                line = 'if %s then %s' % (' and '.join("(S.FindClass('%s') <> nil)" % x for x in refs), line)
            body.append(line)
            if flags.get('scoped'):
                body.append('S.ScopedEnums := False;')
            if flags.get('minenum', 1) != 1:
                body.append('S.MinEnumSize := 1;')
            blocks.append([])
            self.guarded(blocks[-1], sset, uni, body)
        for it in self.items:
            if it[0] != 'C':
                continue
            _, name, cls, sset, unit = it
            if cls == 'bool':
                body = ["S.AddConstantN('%s', 'Boolean').Value.tu8 := Ord(%s.%s);" % (name, unit, name)]
            elif cls.startswith('expr') and re.search(r'(?i)\b(trunc|round)\s*\(', cls):
                body = ["S.AddConstant('%s', Integer(%s.%s));" % (name, unit, name)]
            elif cls in ('char', 'string') or cls.startswith('expr char('):
                body = ["S.AddConstant('%s', %s(%s.%s));" % (name, 'tbtString' if cls == 'string' else 'tbtChar',
                                                             unit, name)]
            elif cls.startswith('enum:'):
                et = cls[5:]
                body = ["if S.FindType('%s') <> nil then S.AddConstantN('%s', '%s').SetUInt(Ord(%s.%s));"
                        % (et, name, et, unit, name)]
            elif cls.startswith('set:'):
                st = cls[4:]
                body = ["if S.FindType('%s') <> nil then S.AddConstantN('%s', '%s').SetSet(%s.%s);"
                        % (st, name, st, unit, name)]
            elif cls.startswith('uint:'):
                # an unsigned integer of that type, of the pointer's size (EXTRA_CONSTS)
                et = cls[5:]
                body = ['{$IFDEF CPUX64}', "S.AddConstantN('%s', '%s').SetUInt64(%s.%s);" % (name, et, unit, name),
                        '{$ELSE}', "S.AddConstantN('%s', '%s').SetUInt(%s.%s);" % (name, et, unit, name), '{$ENDIF}']
            else:
                body = ["S.AddConstant('%s', %s.%s);" % (name, unit, name)]
            blocks.append([])
            self.guarded(blocks[-1], sset, uni, body)
        calls = []
        for k in range(0, len(blocks), per):
            c += ['procedure TypesAndConsts%d(S: TPSPascalCompiler);' % (k // per + 1), 'begin']
            for b in blocks[k:k + per]:
                c += b
            c += ['end;', '']
            calls.append('  TypesAndConsts%d(Cl);' % (k // per + 1))
        c += ['procedure %s(Cl: TPSPascalCompiler);' % tc, 'begin'] + calls + ['end;', '']
        fblocks = []
        for it in self.items:
            if it[0] == 'F':
                _, d, sset, imp, ov, alias = it
                line = "S.AddDelphiFunction(%s).ImportName := '%s';" % (lit(self.ps_decl(d, ov)), imp)
                # one naming a stream class (Classes' ObjectBinaryToText) where the streams are (Streams)
                if self.streams_in([p.type for p in d.params if p.type] + ([d.result] if d.result else [])):
                    line = "if S.FindClass('TStream') <> nil then " + line
                fblocks.append([])
                self.guarded(fblocks[-1], sset, uni, [line])
        fcalls = []
        for k in range(0, len(fblocks), per):
            c += ['procedure Routines%d(S: TPSPascalCompiler);' % (k // per + 1), 'begin']
            for b in fblocks[k:k + per]:
                c += b
            c += ['end;', '']
            fcalls.append('  Routines%d(Cl);' % (k // per + 1))
        for k in self.classes:
            body = self.comp_member_lines(k)
            o, cl = merge.directives(k.sset, uni)
            if o:
                c.append(o)
            parts = [sum(body[i:i + per], []) for i in range(0, len(body), per)] or [[]]
            for i, part in enumerate(parts[1:], 2):
                c += ['procedure %sMembers%d(C: TPSCompileTimeClass; lStreams: Boolean);' % (k.name, i), 'begin']
                c += ['  ' + x for x in part] + ['end;', '']
            c += [cls_sig(k, 'SI') + ';', 'var', '  C: TPSCompileTimeClass;', '  lStreams: Boolean;', 'begin',
                  "  C := Cl.FindClass('%s');" % k.name, '  if C = nil then', '  begin']
            c += ['    ' + x for x in self.add_class_lines(k, 'C')]
            c += ['  end;', "  lStreams := %s(Cl.FindClass('TStream') <> nil);" % (
                'Streams and ' if k.name.upper() in LEGACY_STREAMS else 'lLibStreams and ' if streams_arg else '')]
            c += ['  ' + x for x in parts[0]]
            c += ['  %sMembers%d(C, lStreams);' % (k.name, i) for i in range(2, len(parts) + 1)]
            c += ['end;']
            if cl:
                c.append(cl)
            c.append('')
        mark = '!LIB_' + lib.name.upper()
        c += [sig_main + ';', 'begin', "  if Cl.GetConstant('%s') <> nil then" % mark, '    Exit;',
              "  Cl.AddConstant('%s', 1);" % mark]
        if used_libs:
            c.append('  { the libraries whose classes this one names, each once }')
            for dn in used_libs:
                dl = LIBS[dn]
                c.append('  %s(Cl%s);' % (dl.centry, ', Streams' if dl.streams and streams_arg else ''))
        if streams_arg:
            c.append('  lLibStreams := Streams;')
        c.append('  { the classes first: the types and the members name them }')
        cond = self.dep_plan()[1]
        for k in self.classes:
            lines = self.add_class_lines(k, wait=k.name.upper() in cond)
            tests = ['Streams'] if k.stream else []
            if tests:
                cond_line = 'if %s then' % ' and '.join(tests)
                lines = [cond_line] + ['  ' + x for x in lines] if len(lines) == 1 else \
                    [cond_line, 'begin'] + ['  ' + x for x in lines] + ['end;']
            self.guarded(c, k.sset, uni, lines)
        c.append('  %s(Cl);' % tc)
        for k in self.classes:
            call = '%sRegister%s(Cl%s);' % ('SI', k.name, ', Streams' if k.name.upper() in LEGACY_STREAMS else '')
            if k.name.upper() in cond:
                call = "if Cl.FindClass('%s') <> nil then %s" % (k.name, call)     # registered where its parent is
            self.guarded(c, k.sset, uni, ['if Streams then ' + call] if k.stream else [call])
        if fcalls:
            c += ['  { the routines: they name the classes }'] + fcalls
        if streams_arg:
            c.append('  lLibStreams := True;')
        c += ['end;', '', 'end.', '']
        # ---- run time side
        r = head + ['unit %s;' % lib.rfile, '', '{$I PascalScript.inc}', '', 'interface', '', 'uses',
                    '  uPSRuntime, uPSUtils;', '']
        for k in self.classes:
            self.guarded(r, k.sset, uni, [cls_sig(k, 'RI') + ';'], ind='')
        rout = lib.rentry + '_Routines'
        if fblocks:
            r += ['procedure %s(S: TPSExec);' % rout]
        r += [y for x in legacy_r for y in x[1]]
        r += ['', rsig_main + ';', '', 'implementation', ''] + self.uses_lines() + ['']
        types, impls = ['type'], []
        self.range_check = False
        for k in self.classes:
            dl, il = self.class_lines(k)
            o, cl = merge.directives(k.sset, uni)
            types += ([o] if o else []) + dl + ([cl, ''] if cl else [])
            impls += ([o] if o else []) + il + ([cl, ''] if cl else [])
        if self.range_check:
            # read through a byte: Delphi takes a subrange variable's value for in range and drops the test
            r += ['{ a value outside an enum, or a subrange of one, is refused, as Delphi\'s range check does: the VCL',
                  '  indexes arrays by it. Read by its size: Delphi takes a subrange variable\'s value for in range and',
                  '  drops the test, and Free Pascal\'s objfpc enums are 4 bytes }',
                  'function PS_Ord(P: Pointer; Size: Integer): Integer;', 'begin', '  case Size of',
                  '    1: Result := PByte(P)^;', '    2: Result := PWord(P)^;', '  else', '    Result := PInteger(P)^;',
                  '  end;', 'end;', '',
                  'procedure PS_CheckRange(Value, Lo, Hi: Integer);', 'begin', '  if (Value < Lo) or (Value > Hi) then',
                  "    raise ERangeError.Create('Range check error');", 'end;', '']
        r += types + impls
        for k in self.classes:
            body = self.reg_class_lines(k)
            o, cl = merge.directives(k.sset, uni)
            if o:
                r.append(o)
            if k.stubs:
                r += ['{ %s declares a constructor and a script can call none of them: Delphi would not take '
                      'TObject.Create }' % k.name,
                      'function PS_Refuse_%s(Self: TClass; CreateNewInstance: Boolean): TObject;' % k.name, 'begin',
                      "  raise EInvalidOperation.Create('A script cannot create a %s: none of its constructors takes "
                      "what a script can pass');" % k.name, 'end;', '']
            parts = [sum(body[i:i + per], []) for i in range(0, len(body), per)] or [[]]
            for i, part in enumerate(parts[1:], 2):
                r += ['procedure %sRuntime%d(R: TPSRuntimeClass);' % (k.name, i), 'begin', '  with R do', '  begin']
                r += ['    ' + x for x in part] + ['  end;', 'end;', '']
            r += [cls_sig(k, 'RI') + ';', 'begin', '  with Cl.Add(%s) do' % k.name, '  begin']
            r += ['    ' + x for x in parts[0]] + ['  end;']
            r += ['  %sRuntime%d(Cl.Add(%s));' % (k.name, i, k.name) for i in range(2, len(parts) + 1)]
            r += ['end;']
            if cl:
                r.append(cl)
            r.append('')
        r += [rsig_main + ';', 'begin']
        for k in self.classes:
            call = 'RIRegister%s(Cl%s);' % (k.name, ', Streams' if k.name.upper() in LEGACY_STREAMS else '')
            self.guarded(r, k.sset, uni, ['if Streams then ' + call] if k.stream else [call])
        r += ['end;', '']
        for x in legacy_r:
            r += x[2] + ['']
        if fblocks:
            r += ['{ one typed constant per overload: it binds that overload and no other }', '']
            reg = self.run_routines(r)
            r += ['', 'procedure %s(S: TPSExec);' % rout, 'begin'] + reg + ['end;', '']
        r += ['end.', '']
        for name, text in ((lib.cfile, c), (lib.rfile, r)):
            with open(os.path.join(SRC, name + '.pas'), 'w', encoding='utf-8', newline='\r\n') as f:
                f.write('\n'.join(text))
        # what was imported, for the tests: kind, guard, text, run time name, spaces
        lines = ['# %s: kind, guard, declaration, run time name, spaces; generated by emit.py' % lib.name]
        for name, decl, sset, flags, foreign, u in self.types:
            lines.append('T\t%s\t%s = %s\t\t%s' % (merge.guard(sset, uni) or '', name, decl, ','.join(sorted(sset))))
        for it in self.items:
            if it[0] == 'C':
                lines.append('C\t%s\t%s: %s\t\t%s' % (merge.guard(it[3], uni) or '', it[1], it[2],
                                                       ','.join(sorted(it[3]))))
        for k in self.classes:
            for par in sorted({self.parent(k.name.upper(), k.nodes[sp]) for sp in k.sset}):
                ss = {sp for sp in k.sset if self.parent(k.name.upper(), k.nodes[sp]) == par}
                lines.append('K\t%s\t%s(%s)\t\t%s' % (merge.guard(ss, uni) or '', k.name, par, ','.join(sorted(ss))))
            for m in k.methods + k.props:
                for decl, ss in m.decls:
                    acc = '' if m.kind == 'M' else '|' + ('R' if m.d.get('read') else '') + \
                        ('W' if m.d.get('write') else '')
                    lines.append('%s\t%s\t%s|%s%s%s\t%s\t%s' % (m.kind, merge.guard(ss, uni) or '', k.name,
                                                               '' if m.kind == 'M' else m.d.name + ': ', decl, acc,
                                                               m.imp or '', ','.join(sorted(ss))))
            if k.stubs:
                lines.append('S\t%s\t%s|constructor Create;\tCREATE\t%s' % (merge.guard(k.stubs, uni) or '', k.name,
                                                                         ','.join(sorted(k.stubs))))
            # a run time name of the hand-written plugin: class|the member it binds, of the class that declares it
            for m in k.aliases:
                lines.append('A\t%s\t%s|%s.%s\t%s\t%s' % (merge.guard(m.sset, uni) or '', k.name, m.alias[0].name,
                                                          m.alias[1].imp or m.d.name.upper(), m.imp,
                                                          ','.join(sorted(m.sset))))
        for it in self.items:
            if it[0] == 'F':
                _, d, sset, imp, ov, alias = it
                lines.append('F\t%s\t%s\t%s\t%s' % (merge.guard(sset, uni) or '', self.ps_decl(d, ov), imp,
                                                     ','.join(sorted(sset))))
        os.makedirs(os.path.join(spaces.HERE, 'emitted'), exist_ok=True)
        with open(os.path.join(spaces.HERE, 'emitted', lib.name + '.txt'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines) + '\n')
        with open(os.path.join(spaces.HERE, 'loss', lib.name + '.txt'), 'w', encoding='utf-8', newline='\n') as f:
            f.write('# what of %s is not imported, and why\n' % lib.name)
            for what, why in sorted(set(self.loss)):
                f.write('%s\n    %s\n' % (what, why))
        n = sum(len(k.methods) + len(k.props) for k in self.classes) + len(fblocks)
        return n, len(self.types), len(self.loss)


def build_accept():
    """pshost/psaccept.exe, built with Delphi 13.2 Win32 where it is missing or older than its or the compiler's
    source"""
    srcs = [os.path.join(SRC, 'uPSCompiler.pas'), ACCEPT[:-4] + '.dpr']
    if os.path.isfile(ACCEPT) and os.path.getmtime(ACCEPT) > max(os.path.getmtime(x) for x in srcs):
        return
    import tempfile
    lib = spaces.DELPHI + '/13.2/lib/win32/release'
    d = tempfile.mkdtemp(prefix='psaccept_')
    subprocess.run([spaces.DELPHI + '/13.2/bin/dcc32.exe', '-B', '-Q', '-DPS_NATIVESTRINGS',
                    '-NSSystem.Win;Winapi;System;Vcl;Data', '-I%s;%s' % (SRC, lib), '-U%s;%s' % (SRC, lib),
                    '-R' + lib, '-E' + os.path.dirname(ACCEPT), '-N' + d, 'psaccept.dpr'],
                   cwd=os.path.dirname(ACCEPT), check=True, capture_output=True)


def emitter(name):
    return (ClassEmitter if LIBS[name].kind == 'classes' else Emitter)(LIBS[name])


def main(names):
    for n in names:
        e = emitter(n)
        e.collect()
        e.accept()
        f, t, l = e.write()
        print('%-10s %4d %s, %3d types, %4d left out (loss/%s.txt)' % (
            n, f, 'members' if LIBS[n].kind == 'classes' else 'routines', t, l, n))


if __name__ == '__main__':
    main(sys.argv[1:] or list(LIBS))
