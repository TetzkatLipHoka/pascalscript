"""The types of the ops tables and what they are reported through; its own tests look at each type alone."""
import os
from megagen import A

SECTION = 'ops_types'

INTS = ['Byte', 'ShortInt', 'Word', 'SmallInt', 'Cardinal', 'Integer', 'Int64', 'UInt64', 'NativeInt']
REALS = ['Single', 'Double', 'Extended', 'Currency']
NUMS = INTS + REALS
BOOLS = ['Boolean', 'ByteBool', 'WordBool', 'LongBool']
CHARS = ['Char', 'AnsiChar', 'WideChar']
STRS = ['string', 'AnsiString', 'WideString', 'UnicodeString']
PCHARS = ['PChar', 'PAnsiChar', 'PWideChar']
TEXTS = CHARS + STRS + PCHARS
OTHERS = ['Variant', 'TE', 'TS', 'Pointer', 'TR', 'TA', 'TSA']
ALL = NUMS + BOOLS + TEXTS + OTHERS

# a value of each type: least, largest, one in between that is no 0 and no -1
LO = {'Byte': '1', 'ShortInt': '-128', 'Word': '1', 'SmallInt': '-32768', 'Cardinal': '1', 'Integer': '-2147483648',
      'Int64': '-9223372036854775808', 'UInt64': '1', 'NativeInt': '-2147483648',
      'Single': '-1.5', 'Double': '-1.5', 'Extended': '-1.5', 'Currency': '-1.5'}
HI = {'Byte': '255', 'ShortInt': '127', 'Word': '65535', 'SmallInt': '32767', 'Cardinal': '4294967295', 'Integer': '2147483647',
      'Int64': '9223372036854775807', 'UInt64': '18446744073709551615', 'NativeInt': '2147483647',
      'Single': '1024.5', 'Double': '1048576.25', 'Extended': '1048576.25', 'Currency': '1048576.25'}
MID = {'Byte': '7', 'ShortInt': '-3', 'Word': '300', 'SmallInt': '-300', 'Cardinal': '100000', 'Integer': '-100000',
       'Int64': '5000000000', 'UInt64': '5000000000', 'NativeInt': '-100000',
       'Single': '0.5', 'Double': '0.25', 'Extended': '0.25', 'Currency': '0.25'}

# the declarations a test needs for the named types
TYPE_DECL = {'TE': 'TE = (e0, e1, e2);', 'TS': 'TS = set of TE;', 'TR': 'TR = record x: Integer; s: string; end;',
             'TA': 'TA = array of Integer;', 'TSA': 'TSA = array[0..1] of Integer;'}
# a Variant, reported with what it holds: the text of a real depends on the locale, a string's VarType on the compiler
RV_DECL = ('procedure RV(const v: Variant); var t: Integer; begin t := VarType(v); '
           'if (t = 8) or (t = 256) or (t = 258) then RS(v) else if (t = 0) or (t = 1) then RI(t) else if t = 11 then RB(v) '
           "else if (t = 4) or (t = 5) or (t = 6) then RF(v) else if t >= 8192 then RN('array') else RI(v); end;")


def types_decl(*ts):
    """The type section for these types."""
    need = []
    for t in ts:
        if t == 'TS' and 'TE' not in need:
            need.append('TE')
        if t in TYPE_DECL and t not in need:
            need.append(t)
    return 'type ' + ' '.join(TYPE_DECL[t] for t in need) + ' ' if need else ''


def rep(t, x):
    """The statements that report expression x of type t."""
    if t in INTS:
        return f'RU({x});' if t == 'UInt64' else f'RI({x});'
    if t in REALS:
        return f'RF({x});'
    if t in BOOLS:
        return f'RB({x});'
    if t in CHARS:
        return f'RI(Ord({x}));'
    if t in ('string', 'UnicodeString', 'PChar'):
        return f'RS({x});'
    if t in ('AnsiString', 'PAnsiChar'):
        return f'RA({x});'
    if t in ('WideString', 'PWideChar'):
        return f'RW({x});'
    if t == 'Variant':
        return f'RV({x});'
    if t == 'TE':
        return f'RI(Ord({x}));'
    if t == 'TS':
        return f'RB(e0 in {x}); RB(e1 in {x}); RB(e2 in {x});'
    if t == 'Pointer':
        return f'RB({x} = nil);'
    if t == 'TR':
        return f'RI({x}.x); RS({x}.s);'
    if t == 'TA':
        return f'RI(Length({x})); RI({x}[0]);'
    if t == 'TSA':
        return f'RI({x}[0]); RI({x}[1]);'
    raise ValueError(t)


def huge(*vals):
    """A UInt64 past High(Int64): a negative Int64 on Delphi 7, whose UInt64 is signed; a literal Val cannot read on Delphi 2009."""
    for v in vals:
        if v.lstrip('(').startswith('18446744073709551615') or v == '9223372036854775808':
            return ['!VER150', '!VER200']
    return None


# Known differences: tables/ops_known.txt names each test, with its reason here. A fix deletes the reason's lines.
# Its guard: lines are the tests a compiler has a view of its own on: a RTL's Variants, Char without Unicode.
REASONS = {
    'fold-left': "BUG: DoPreCalc folds in the left operand's type, the run time as IntResultType says: Byte(255) + Byte(7) gives 6",
    'hex-huge': 'BUG: ReadInteger reads a hex literal past High(Int64) as a negative Int64, not as a UInt64: RF($FFFFFFFFFFFFFFFF) gives -1',
    'shl-unsigned': 'BUG: Byte or Word shl is a Cardinal in Delphi, an Integer here: RI(b shl 31) gives -2147483648',
    'minus-dest': "BUG: unary minus is computed in the destination's type, not the operand's: RI(-a) of the least Integer gives +2147483648",
    'real-left': "BUG: a real operation has the left operand's type here, Extended in Delphi: Single + Double loses the Double's digits",
    'char-cast': 'BUG: PSGetAnsiString reads no integer but Byte, PSGetWideString no ShortInt or SmallInt: AnsiChar(i) raises at the run time',
    'var-wide-bool': 'BUG: a ByteBool, WordBool or LongBool into a Variant becomes a Byte, Word or Cardinal, a Boolean in Delphi',
    'set-cast': 'BUG: IsCompatibleType takes two different set types, the run time refuses them: erTypeMismatch',
    'inc-ansi': 'BUG: the compiler takes Inc and Dec of an AnsiChar, Inc_ refuses it: erCouldNotCallProc',
    'include-int': 'BUG: the compiler takes Include and Exclude with an Integer, Include_ refuses it: erCouldNotCallProc',
    'var-narrow': 'BUG: a Variant past a Cardinal into a Byte or Word is cut here, Delphi raises: PSGetUInt reads it as a Cardinal',
    'var-bool': "BUG: a Variant into a Boolean takes the low byte, in an if too: 256 and 0.5 give False, Delphi True",
    'single-cur': "BUG: Win64 only, Single op Currency in DoCalc divides by the Currency's value as a Single: -1.5 / Currency(0.5) gives -3.00000023841858",
    'fold-bool': 'BUG: a constant cast to a Boolean type takes the low bytes, Delphi the truth: Boolean(Integer(-2147483648)) gives False',
    'array-compare': 'BUG: the compiler takes = and <> of two dynamic arrays, the run time refuses them: erTypeMismatch',
    'intf-as': 'BUG: as on a nil interface raises erTypeMismatch, Delphi gives nil',
    'single-prec': 'QUIRK: an operation with a Single is computed in Single here, in Extended by Delphi on Win32',
    'cur-prec': 'QUIRK: Currency operations stay in Currency here, Delphi hands on the real: RF(c / 3) has 4 decimals',
    'bool-ord': 'QUIRK: the True of a ByteBool, WordBool or LongBool is 1 here, all bits in Delphi',
    'var-slash': 'QUIRK: / and div of Variants holding integers both divide as integers here, as without PS_DELPHIDIV for integers',
    'var-other': 'QUIRK: a Variant with a Boolean or a P-char operand converts differently from Delphi',
    'int-slash': 'QUIRK: / of two integers divides as integers without PS_DELPHIDIV, in a constant too',
    'pchar-empty': 'LIMIT: a script PChar owns its text in a string, so empty and nil are one; Delphi asks whether the pointer is nil',
    'fold-not': 'QUIRK: Delphi folds not of a Byte or Word constant as an Integer, here it stays in its type',
}


def apply_known(section, tests):
    """Sets the reason of each test named in ops_known.txt, and the guard of those a compiler has its own view of."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ops_known.txt')
    if not os.path.exists(path):
        return tests
    names = {}
    guards = {}
    for line in open(path, encoding='ascii'):
        parts = line.rstrip('\r\n').split('\t')
        if len(parts) == 2:
            if parts[0].startswith('guard:'):
                guards.setdefault(parts[1], []).append(parts[0][6:])
            else:
                names[parts[1]] = parts[0]
    for t in tests:
        key = section + '.' + t.name
        if key in names:
            t.known = REASONS[names[key]]
        if key in guards:
            g = [t.guard] if isinstance(t.guard, str) else list(t.guard or [])
            t.guard = g + guards[key]
    return tests


TESTS = []
for t in NUMS:
    for name, val in (('lo', LO[t]), ('hi', HI[t]), ('mid', MID[t])):
        TESTS.append(A(f'{t} {name}', f'a := {val}; {rep(t, "a")}', f'var a: {t};', guard=huge(val)))
    TESTS.append(A(f'{t} zero', f'a := 0; {rep(t, "a")}', f'var a: {t};'))
for t in INTS:
    TESTS.append(A(f'{t} past high', f'a := {HI[t]}; a := a + 1; {rep(t, "a")}', f'var a: {t};', guard=huge(HI[t])))
    TESTS.append(A(f'{t} below low', f'a := {LO[t]}; a := a - 2; {rep(t, "a")}', f'var a: {t};'))
    TESTS.append(A(f'{t} Inc Dec', f'a := {MID[t]}; Inc(a); {rep(t, "a")} Dec(a); {rep(t, "a")}', f'var a: {t};'))
    TESTS.append(A(f'{t} Inc by', f'a := {MID[t]}; Inc(a, 2); {rep(t, "a")} Dec(a, 3); {rep(t, "a")}', f'var a: {t};'))
    TESTS.append(A(f'{t} Low High', f'{rep(t, f"Low({t})")} {rep(t, f"High({t})")}', guard=huge(HI[t])))
for t in BOOLS:
    TESTS.append(A(f'{t} values', f'a := True; {rep(t, "a")} a := False; {rep(t, "a")} a := not a; {rep(t, "a")} RI(Ord(a));', f'var a: {t};'))
for t in CHARS:
    TESTS.append(A(f'{t} values', f"a := 'A'; {rep(t, 'a')} a := #0; {rep(t, 'a')} a := #127; {rep(t, 'a')}", f'var a: {t};'))
for t in STRS + PCHARS:
    TESTS.append(A(f'{t} values', f"a := 'xy'; {rep(t, 'a')} a := ''; {rep(t, 'a')} a := 'x'; {rep(t, 'a')}", f'var a: {t};'))
apply_known(SECTION, TESTS)
