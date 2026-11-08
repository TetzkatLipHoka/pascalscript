"""Every routine of TPSExec.RegisterStandardProcs: typical values, limits, empty input, by string type where it matters.

Delphi is the judge wherever it has the routine. What it lacks (PadL, StrGet, ...) carries a value worked out by hand.
Strings go through the sinks, so the type a routine answers with is part of what is compared.
"""
from megagen import N, A, S, Test

SECTION = 'rtbuiltin'
COMP = 'RtCompBt'
TESTS = []


class Twin(Test):
    """Script only, on a type Delphi has no name for: what Delphi says of the same statements on another type."""

    def __init__(self, name, body, decl, twin, guard=None, known=None):
        super().__init__('S', name, body, decl, guard=guard, known=known)
        self.twin = twin

    @property
    def want(self):
        return getattr(self.twin, 'want32', '?')

    @want.setter
    def want(self, value):
        pass


def twins(start, old, new):
    """the tests from number start on again, with the type old named new: tbtString has the base type no name of
    the language has on a Unicode compiler, and everything else in common with string"""
    for t in list(TESTS[start:]):
        name = t.name.replace(old, new, 1)
        decl = t.decl.replace(old, new)
        if t.kind == 'N':
            TESTS.append(Twin(name, t.body, decl, t, guard=t.guard, known=t.known))
        elif t.kind == 'S':
            TESTS.append(S(name, t.body, decl, want=t.want, guard=t.guard, known=t.known))


def n(*a, **k):
    TESTS.append(N(*a, **k))


def a(*x, **k):
    TESTS.append(A(*x, **k))


def s(*x, **k):
    TESTS.append(S(*x, **k))


STRS = [('string', 'string', 'RS'), ('AnsiString', 'AnsiString', 'RA'), ('WideString', 'WideString', 'RW')]
STRSU = STRS + [('UnicodeString', 'UnicodeString', 'RS')]

# ---- numbers to text and back
for v in ['0', '1', '-1', '2147483647', '-2147483647', '2147483648', '4294967296', '9223372036854775807', '-9223372036854775807']:
    n(f'IntToStr {v}', f's := IntToStr({v}); RS(s);', 'var s: string;')
n('IntToStr Low(Int64)', "i := -9223372036854775807; i := i - 1; RS(IntToStr(i));", 'var i: Int64;')
n('IntToStr of Byte', 'b := 200; RS(IntToStr(b));', 'var b: Byte;')
n('IntToStr of ShortInt', 'b := -100; RS(IntToStr(b));', 'var b: ShortInt;')
n('IntToStr of Cardinal', 'b := 4000000000; RS(IntToStr(b));', 'var b: Cardinal;')
# past Int64 there is no UInt64 on Delphi 7, whose name for it is Int64
D7 = '!VER150'
# and a literal past Int64 is no script's on 2009 either
OLD = ['!VER150', '!VER200']
s('a literal past Int64 on 2009', 'u := 18446744073709551615; RU(u);', 'var u: UInt64;', want='18446744073709551615', guard='VER200')
for v in ['0', '1', '4294967295', '4294967296', '18446744073709551615']:
    n(f'UIntToStr {v}', f'u := {v}; RS(UIntToStr(u));', 'var u: UInt64;', guard=OLD if len(v) > 19 else None)
for v in ['0', '1', '18446744073709551615']:
    s(f'UInt64ToStr {v}', f'u := {v}; RS(UInt64ToStr(u));', 'var u: UInt64;', want=v, guard=OLD if len(v) > 19 else None)
for v in ['0', '-1', '9223372036854775807']:
    s(f'Int64ToStr {v}', f'i := {v}; RS(Int64ToStr(i));', 'var i: Int64;', want=v)

for v in ['0', '-5', '+7', ' 12', '$FF', '0x10', 'x1F', '2147483647', '-2147483648']:
    n(f'StrToInt {v}', f"RI(StrToInt('{v}'));")
# StrToInt of Free Pascal's RTL does not see this one on x64
PAST = lambda v: '!FPC' if v == '2147483648' else None
for v in ['x', '', '2147483648', '1 ', '1.5', '--1', '$', '-']:
    n(f'StrToInt refuses {v!r}'.replace("'", ''), f"try RI(StrToInt('{v}')); except RN('caught'); end;", guard=PAST(v))
    s(f'StrToInt uncaught {v!r}'.replace("'", ''), f"RI(1); RI(StrToInt('{v}')); RI(2);", want='1#R:erException', guard=PAST(v))
for v, d in [('5', '9'), ('x', '9'), ('', '-9'), ('2147483648', '7'), ('$10', '0')]:
    n(f'StrToIntDef {v!r} {d}'.replace("'", ''), f"RI(StrToIntDef('{v}', {d}));", guard=PAST(v))
for v in ['0', '-5', '9223372036854775807', '-9223372036854775808', '$7FFFFFFFFFFFFFFF']:
    n(f'StrToInt64 {v}', f"RI(StrToInt64('{v}'));")
for v in ['x', '', '9223372036854775808']:
    n(f'StrToInt64 refuses {v!r}'.replace("'", ''), f"try RI(StrToInt64('{v}')); except RN('caught'); end;")
for v, d in [('5', '9'), ('x', '-9'), ('', '9223372036854775807')]:
    n(f'StrToInt64Def {v!r} {d}'.replace("'", ''), f"RI(StrToInt64Def('{v}', {d}));")
for v in ['0', '18446744073709551615', '$FFFFFFFFFFFFFFFF', '9223372036854775808']:
    n(f'StrToUInt64 {v}', f"RU(StrToUInt64('{v}'));", guard=D7 if len(v) > 1 else None)
n('StrToUInt64 by a past-Int32 value', "RU(StrToUInt64('5000000000'));")
for v in ['x', '', '-1', '18446744073709551616']:
    n(f'StrToUInt64 refuses {v!r}'.replace("'", ''), f"try RU(StrToUInt64('{v}')); except RN('caught'); end;")
for v, d in [('5', '9'), ('x', '18446744073709551615'), ('18446744073709551616', '3')]:
    n(f'StrToUInt64Def {v!r} {d}'.replace("'", ''), f"RU(StrToUInt64Def('{v}', {d}));", guard=OLD if d == '18446744073709551615' else None)

# StrToFloat and FloatToStr of a script always use the dot, on any locale: not Delphi's, so by hand
for v, w in [('0', '0'), ('1.5', '1.5'), ('-2.25', '-2.25'), ('1e3', '1000'), ('  7', '7')]:
    s(f'StrToFloat {v}', f"RF(StrToFloat('{v}'));", want=w)
for v in ['x', '', '1,5', '1.5x']:
    s(f'StrToFloat refuses {v!r}'.replace("'", ''), f"RI(1); RF(StrToFloat('{v}'));", want='1#R:erException')
OLDF = None
for v, w in [('0', '0'), ('1.5', '1.5'), ('-2.25', '-2.25'), ('1000', '1000'), ('1e20', '1E20')]:
    s(f'FloatToStr {v}', f'd := {v}; RS(FloatToStr(d));', 'var d: Double;', want=w, guard=['!VER150', '!VER200'])
    s(f'FloatToStr {v} before XE, 7', f'd := {v}; RS(FloatToStr(d));', 'var d: Double;', want=w, guard='VER150', known=OLDF)
    s(f'FloatToStr {v} before XE, 2009', f'd := {v}; RS(FloatToStr(d));', 'var d: Double;', want=w, guard='VER200', known=OLDF)

# ---- arithmetic routines
# the last digit of Sin(1) is the math library's
for f, vs in [('Sin', ['0', '0.5']), ('Cos', ['0', '1']), ('Sqrt', ['0', '1', '4', '2', '1e300'])]:
    for v in vs:
        n(f'{f} {v}', f'd := {v}; RF({f}(d));', 'var d: Double;')
# whether Sqrt(-1) raises is the host's floating point mask, 12 and 13 mask by default: see sec_rt.inc for both
MASKED = ['!VER150', '!VER200', '!VER300', '!VER310', '!VER320', '!VER330', '!VER340', '!VER350', '!FPC']
n('Sqrt -1', "d := -1; try RF(Sqrt(d)); except RN('caught'); end;", 'var d: Double;', guard=MASKED)
for v in ['0', '0.5', '1.5', '2.5', '-0.5', '-1.5', '-2.5', '2147483648.5', '3000000000', '-3000000000', '1e15']:
    n(f'Round {v}', f'd := {v}; RI(Round(d));', 'var d: Double;')
    n(f'Trunc {v}', f'd := {v}; RI(Trunc(d));', 'var d: Double;')
    n(f'Int {v}', f'd := {v}; RF(Int(d));', 'var d: Double;')
    n(f'Abs {v}', f'd := {v}; RF(Abs(d));', 'var d: Double;')
n('Round of Single', 'f := 2.5; RI(Round(f));', 'var f: Single;')
n('Round past Int64', "d := 1e30; try RI(Round(d)); except RN('caught'); end;", 'var d: Double;', guard=MASKED)
n('Trunc past Int64', "d := 1e30; try RI(Trunc(d)); except RN('caught'); end;", 'var d: Double;', guard=MASKED)
n('Pi', 'RF(Pi);')
n('Abs of a constant', 'RF(Abs(-3));')
n('Abs of an Integer', 'i := -3; RF(Abs(i));', 'var i: Integer;')

# ---- string routines, by type
for tn, t, sink in STRSU:
    gu = 'UNICODE' if tn == 'UnicodeString' else None
    d = f'var x: {t};'
    first = len(TESTS)
    for v, sub in [('abc', 'b'), ('abc', 'c'), ('abc', 'x'), ('', 'x'), ('abc', ''), ('abcabc', 'ca'), ('abc', 'abcd')]:
        n(f'Pos {tn} {sub!r} in {v!r}'.replace("'", ''), f"x := '{v}'; y := '{sub}'; RI(Pos(y, x));", f'var x, y: {t};', guard=gu)
    for fr, ct in [(1, 3), (2, 2), (0, 2), (-1, 2), (3, 100), (4, 1), (5, 1), (2, 0), (2, -1), (1, 2147483647)]:
        n(f'Copy {tn} {fr} {ct}', f"x := 'abc'; {sink}(Copy(x, {fr}, {ct}));", d, guard=gu)
    n(f'Copy {tn} of empty', f"x := ''; {sink}(Copy(x, 1, 1));", d, guard=gu)
    for fr, ct in [(1, 1), (2, 1), (3, 1), (2, 100), (0, 1), (-1, 1), (4, 1), (2, 0), (2, -1), (1, 2147483647)]:
        n(f'Delete {tn} {fr} {ct}', f"x := 'abc'; Delete(x, {fr}, {ct}); {sink}(x);", d, guard=gu)
    n(f'Delete {tn} of empty', f"x := ''; Delete(x, 1, 1); {sink}(x);", d, guard=gu)
    for ins, p in [('X', 1), ('X', 2), ('X', 3), ('X', 4), ('X', 100), ('X', 0), ('X', -1), ('', 2), ('XY', 2)]:
        n(f'Insert {tn} {ins!r} at {p}'.replace("'", ''), f"x := 'abc'; Insert('{ins}', x, {p}); {sink}(x);", d, guard=gu)
    n(f'Insert {tn} into empty', f"x := ''; Insert('Q', x, 1); {sink}(x);", d, guard=gu)
    n(f'Insert {tn} from a variable', f"x := 'abc'; y := 'Z'; Insert(y, x, 2); {sink}(x);", f'var x, y: {t};', guard=gu)
    for v in ['', 'abc', 'ABC', 'aBc1 ']:
        n(f'UpperCase {tn} {v!r}'.replace("'", ''), f"x := '{v}'; {sink}(UpperCase(x));", d, guard=gu)
        n(f'LowerCase {tn} {v!r}'.replace("'", ''), f"x := '{v}'; {sink}(LowerCase(x));", d, guard=gu)
    for v, nm in [("'  a  '", 'blanks'), ("''", 'empty'), ("'   '", 'only blanks'), ("#9#10'a b'#13#0", 'controls'), ("'a'", 'nothing')]:
        n(f'Trim {tn} {nm}', f"x := {v}; {sink}(Trim(x));", d, guard=gu)
    for v in ['', 'a', 'abc']:
        n(f'Length {tn} {v!r}'.replace("'", ''), f"x := '{v}'; RI(Length(x));", d, guard=gu)
    for ln in [0, 1, 2, 3]:
        n(f'SetLength {tn} {ln}', f"x := 'ab'; SetLength(x, {ln}); RI(Length(x)); {sink}(Copy(x, 1, 2));", d, guard=gu)
    n(f'SetLength {tn} negative', f"x := 'ab'; SetLength(x, -1); RI(Length(x));", d, guard=gu)
    n(f'SetLength {tn} grows', f"x := 'ab'; SetLength(x, 40); RI(Length(x)); {sink}(Copy(x, 1, 2));", d, guard=gu)
    n(f'index {tn}', f"x := 'abc'; RI(Ord(x[1])); RI(Ord(x[3]));", d, guard=gu)
    n(f'index store {tn}', f"x := 'abc'; x[2] := 'Q'; {sink}(x);", d, guard=gu)
    n(f'index store unique {tn}', f"x := 'abc'; y := x; y[1] := 'Q'; {sink}(x); {sink}(y);", f'var x, y: {t};', guard=gu)
    s(f'index 0 {tn}', "x := 'abc'; RI(Ord(x[0]));", d, want='#R:erCustomError:Out of string range', guard=gu)
    s(f'index past {tn}', "x := 'abc'; RI(Ord(x[4]));", d, want='#R:erCustomError:Out of string range', guard=gu)
    s(f'index of empty {tn}', "x := ''; RI(Ord(x[1]));", d, want='#R:erCustomError:Out of string range', guard=gu)
    s(f'index store 0 {tn}', "x := 'abc'; x[0] := 'Q';", d, want='#R:erCustomError:Out of string range', guard=gu)
    s(f'index store past {tn}', "x := 'abc'; x[4] := 'Q';", d, want='#R:erCustomError:Out of string range', guard=gu)
    s(f'index in try {tn}',
      "x := 'abc'; try RI(Ord(x[9])); except RI(Ord(ExceptionType)); RS(ExceptionParam); end;", d,
      want='24,Out of string range', guard=gu)
    if tn == 'string':
        twins(first, 'string', 'tbtString')

n('Pos of a Char', "c := 'b'; RI(Pos(c, 'abc'));", 'var c: Char;')
n('Pos wide in ansi', "a := 'abc'; w := 'c'; RI(Pos(w, a));", 'var a: AnsiString; w: WideString;')
n('Pos ansi in wide', "a := 'c'; w := 'abc'; RI(Pos(a, w));", 'var a: AnsiString; w: WideString;')
n('Pos char code past 255', "w := 'a' + #$20AC + 'b'; RI(Pos(#$20AC, w));", 'var w: WideString;')
n('UpperCase leaves non-ASCII in string', "x := 'a' + #228; RS(UpperCase(x));", 'var x: string;')
n('LowerCase leaves non-ASCII in string', "x := 'A' + #196; RS(LowerCase(x));", 'var x: string;')
# where the ANSI code page is UTF-8 (Linux) the byte of an umlaut is no character: it stays, as in a native program there
n('AnsiUpperCase', "x := 'a' + #228 + 'b'; RS(AnsiUpperCase(x));", 'var x: string;', unix='A\E4B')
n('AnsiLowerCase', "x := 'A' + #196 + 'B'; RS(AnsiLowerCase(x));", 'var x: string;', unix='a\C4b')
n('AnsiUpperCase empty', "RS(AnsiUpperCase(''));")
n('AnsiLowerCase empty', "RS(AnsiLowerCase(''));")
n('Delete of a record field', "r.s := 'abc'; Delete(r.s, 1, 1); RS(r.s);", 'var r: record s: string; end;')
n('Delete of an array element', "SetLength(a, 2); a[1] := 'abc'; Delete(a[1], 2, 1); RS(a[1]);", 'var a: array of string;')
n('Insert into a record field', "r.s := 'abc'; Insert('X', r.s, 1); RS(r.s);", 'var r: record s: string; end;')
n('SetLength of a record field', "r.s := 'abc'; SetLength(r.s, 1); RS(r.s);", 'var r: record s: string; end;')
n('Length of a constant', "RI(Length('abcd'));")
n('Length of an empty constant', "RI(Length(''));")
a('Length of a Char', "c := 'x'; RI(Length(c));", 'var c: Char;')
a('Length of an AnsiChar', "c := 'x'; RI(Length(c));", 'var c: AnsiChar;')
a('Length of a WideChar', "c := 'x'; RI(Length(c));", 'var c: WideChar;')
a('Length of a Variant string', "v := 'abc'; RI(Length(v));", 'var v: Variant;')
a('Length of an Integer', 'i := 1; RI(Length(i));', 'var i: Integer;')
for t in ['Integer', 'string', 'Byte', 'Variant', 'Double']:
    n(f'Length of array of {t}', f'SetLength(x, 3); RI(Length(x)); SetLength(x, 0); RI(Length(x));', f'var x: array of {t};')
n('Length of an empty array', 'RI(Length(x));', 'var x: array of Integer;')
n('Length of a static array', 'RI(Length(x));', 'var x: array[0..4] of Integer;')
n('Length of a static array with offset', 'RI(Length(x));', 'var x: array[5..9] of string;')

# StrGet and friends, which Delphi does not have
s('StrGet', "x := 'abc'; RI(Ord(StrGet(x, 2)));", 'var x: string;', want='98')
s('StrGet2', "RI(Ord(StrGet2('abc', 3)));", want='99')
s('StrGet 0', "x := 'abc'; RI(Ord(StrGet(x, 0)));", 'var x: string;', want='#R:erCustomError:Out of string range')
s('StrGet2 past', "RI(Ord(StrGet2('abc', 4)));", want='#R:erCustomError:Out of string range')
# the parameter is an Integer: the call narrows it as a Delphi call would, an index expression does not
s('StrGet past Longint', "x := 'abc'; i := 4294967297; RI(Ord(StrGet(x, i)));", 'var x: string; i: Int64;', want='97')
s('index past Longint', "x := 'abc'; i := 4294967297; RI(Ord(x[i]));", 'var x: string; i: Int64;', want='#R:erCustomError:Out of string range')
s('index store past Longint', "x := 'abc'; i := 4294967297; x[i] := 'Q';", 'var x: string; i: Int64;', want='#R:erCustomError:Out of string range')
s('StrSet', "x := 'abc'; StrSet('Z', 2, x); RS(x);", 'var x: string;', want='aZc')
s('StrSet 0', "x := 'abc'; StrSet('Z', 0, x);", 'var x: string;', want='#R:erCustomError:Out of string range')
s('StrSet past', "x := 'abc'; StrSet('Z', 4, x);", 'var x: string;', want='#R:erCustomError:Out of string range')
s('StrSet empty', "x := ''; StrSet('Z', 1, x);", 'var x: string;', want='#R:erCustomError:Out of string range')
s('WStrGet wide', "w := 'abc'; RI(Ord(WStrGet(w, 2)));", 'var w: WideString;', want='98')
s('WStrGet wide 0', "w := 'abc'; RI(Ord(WStrGet(w, 0)));", 'var w: WideString;', want='#R:erCustomError:Out of string range')
s('WStrGet wide past', "w := 'abc'; RI(Ord(WStrGet(w, 4)));", 'var w: WideString;', want='#R:erCustomError:Out of string range')
s('WStrGet unicode', "w := 'abc'; RI(Ord(WStrGet(w, 3)));", 'var w: UnicodeString;', want='99', guard='UNICODE')
s('WStrGet unicode 0', "w := 'abc'; RI(Ord(WStrGet(w, 0)));", 'var w: UnicodeString;', want='#R:erCustomError:Out of string range', guard='UNICODE')
s('WStrGet of an AnsiString', "a := 'abc'; RI(Ord(WStrGet(a, 1)));", 'var a: AnsiString;', want='#R:erCouldNotCallProc')
s('WStrSet wide', "w := 'abc'; WStrSet('Z', 2, w); RW(w);", 'var w: WideString;', want='w:aZc')
s('WStrSet wide Char', "w := 'abc'; c := 'Y'; WStrSet(c, 1, w); RW(w);", 'var w: WideString; c: Char;', want='w:Ybc')
s('WStrSet wide WideChar', "w := 'abc'; c := #$20AC; WStrSet(c, 3, w); RI(Ord(w[3]));", 'var w: WideString; c: WideChar;', want='8364')
s('WStrSet wide 0', "w := 'abc'; WStrSet('Z', 0, w);", 'var w: WideString;', want='#R:erCustomError:Out of string range')
s('WStrSet wide past', "w := 'abc'; WStrSet('Z', 4, w);", 'var w: WideString;', want='#R:erCustomError:Out of string range')
s('WStrSet empty character', "w := 'abc'; WStrSet('', 1, w);", 'var w: WideString;', want='#R:erException')
s('WStrSet unicode', "w := 'abc'; WStrSet('Z', 2, w); RS(w);", 'var w: UnicodeString;', want='aZc', guard='UNICODE')
s('WStrSet unicode 0', "w := 'abc'; WStrSet('Z', 0, w);", 'var w: UnicodeString;', want='#R:erCustomError:Out of string range', guard='UNICODE')
s('WStrSet of an AnsiString', "a := 'abc'; WStrSet('Z', 1, a);", 'var a: AnsiString;', want='#R:erCouldNotCallProc')

# ---- PadL, PadR, PadZ: padding only, a longer text stays whole
PADW = None
for tn, t, sink in STRSU:
    gu = 'UNICODE' if tn == 'UnicodeString' else None
    pre = {'RA': 'a:', 'RW': 'w:'}.get(sink, '')
    d = f'var x: {t};'
    first = len(TESTS)
    for f, ch, left in [('PadL', ' ', True), ('PadR', ' ', False), ('PadZ', '0', True)]:
        for v, ln, w in [('ab', 4, None), ('ab', 2, 'ab'), ('ab', 1, 'ab'), ('ab', 0, 'ab'), ('ab', -1, 'ab'), ('', 2, None), ('', 0, '')]:
            if w is None:
                pad = ch * (ln - len(v))
                w = pad + v if left else v + pad
            neg = tn == 'WideString' and ln < len(v)
            s(f'{f} {tn} {v!r} {ln}'.replace("'", ''), f"x := '{v}'; {sink}({f}(x, {ln}));", d, want=pre + w, guard='!VER150' if neg else gu)
            if neg:
                s(f'{f} {tn} {v!r} {ln} on 7'.replace("'", ''), f"x := '{v}'; {sink}({f}(x, {ln}));", d, want=pre + w, guard='VER150', known=PADW)
    if tn == 'string':
        twins(first, 'string', 'tbtString')

# ---- StringOfChar, Replicate
s('StringOfChar of a RtbChar', "c := 'q'; RS(StringOfChar(c, 2));", 'var c: RtbChar;', want='qq')
s('High of a RtbChar', 'RI(Ord(High(c)));', 'var c: RtbChar;', want='65535', guard='UNICODE')
s('Low of a RtbChar', 'RI(Ord(Low(c)));', 'var c: RtbChar;', want='0')
n('StringOfChar', "RS(StringOfChar('x', 3));")
n('StringOfChar 0', "RS(StringOfChar('x', 0));")
n('StringOfChar negative', "RS(StringOfChar('x', -1));")
n('StringOfChar of a Char', "c := 'q'; RS(StringOfChar(c, 2));", 'var c: Char;')
n('StringOfChar of a past-ANSI WideChar', "c := #$20AC; x := StringOfChar(c, 2); RI(Length(x)); RI(Ord(x[2]));", 'var c: WideChar; x: string;', guard='UNICODE')
a('StringOfChar of an empty string', "x := StringOfChar('', 2); RI(Length(x));", 'var x: string;')
a('StringOfChar of a longer string', "x := StringOfChar('ab', 2); RS(x);", 'var x: string;')
s('Replicate', "RS(Replicate('x', 3));", want='xxx')
s('Replicate 0', "RS(Replicate('x', 0));", want='')
s('Replicate negative', "RS(Replicate('x', -1));", want='')
s('Replicate of a WideChar', "c := 'w'; RS(Replicate(c, 2));", 'var c: WideChar;', want='ww')
# the character has to be a character, though the parameter's type is AnyString
s('Replicate of an empty constant', "x := Replicate('', 2);", 'var x: string;', want='#C:ecTypeMismatch@3:22')
s('Replicate of a string variable', "y := ''; x := Replicate(y, 2);", 'var x, y: string;', want='#C:ecTypeMismatch@3:30')
s('StringOfChar of a string variable', "y := 'ab'; x := StringOfChar(y, 2);", 'var x, y: string;', want='#C:ecTypeMismatch@3:35')
s('Replicate of #0', "c := #0; x := Replicate(c, 2); RI(Length(x)); RI(Ord(x[2]));", 'var x: string; c: Char;', want='2,0')

# ---- Low, High
INTS = [('Byte', 'Byte'), ('ShortInt', 'ShortInt'), ('Word', 'Word'), ('SmallInt', 'SmallInt'), ('Cardinal', 'Cardinal'),
        ('Integer', 'Integer'), ('Int64', 'Int64')]
for tn, t in INTS:
    n(f'Low of a {tn}', 'RI(Low(x));', f'var x: {t};')
    n(f'High of a {tn}', 'RI(High(x));', f'var x: {t};')
n('Low of a UInt64', 'RU(Low(x));', 'var x: UInt64;')
a('High of a UInt64', 'RU(High(x));', 'var x: UInt64;', guard=D7)
for tn in ['Char', 'AnsiChar', 'WideChar']:
    a(f'Low of a {tn}', 'RI(Ord(Low(x)));', f'var x: {tn};')
    a(f'High of a {tn}', 'RI(Ord(High(x)));', f'var x: {tn};', guard='UNICODE' if tn == 'Char' else None)
for tn in ['string', 'AnsiString', 'WideString']:
    a(f'Low of a {tn}', "x := 'abc'; RI(Low(x));", f'var x: {tn};')
    a(f'High of a {tn}', "x := 'abc'; RI(High(x));", f'var x: {tn};')
    a(f'High of an empty {tn}', "x := ''; RI(High(x));", f'var x: {tn};')
n('Low of an array', 'SetLength(x, 3); RI(Low(x));', 'var x: array of Integer;')
n('High of an array', 'SetLength(x, 3); RI(High(x));', 'var x: array of Integer;')
n('High of an empty array', 'RI(High(x));', 'var x: array of Integer;')
n('Low of a static array', 'RI(Low(x));', 'var x: array[5..9] of Integer;')
n('High of a static array', 'RI(High(x));', 'var x: array[5..9] of Integer;')
n('Low of a negative static array', 'RI(Low(x));', 'var x: array[-2..2] of string;')
n('High of a negative static array', 'RI(High(x));', 'var x: array[-2..2] of string;')
n('High of an array element', 'RI(High(x[1]));', 'var x: array[0..1] of array[3..4] of Byte;')
a('Low of a Double', 'RI(Low(x));', 'var x: Double;')
a('High of a Double', 'RI(High(x));', 'var x: Double;')
a('High of an enumeration', 'RI(Ord(High(x)));', 'type TE = (e0, e1, e2);\nvar x: TE;')
a('Low of an enumeration', 'RI(Ord(Low(x)));', 'type TE = (e0, e1, e2);\nvar x: TE;')
a('High of a type', 'RI(High(Byte));')
a('Low of a type', 'RI(Low(ShortInt));')

# ---- Inc, Dec
for tn, lo, hi in [('Byte', 0, 255), ('ShortInt', -128, 127), ('Word', 0, 65535), ('SmallInt', -32768, 32767),
                   ('Cardinal', 0, 4294967295), ('Integer', -2147483648, 2147483647)]:
    for v in [lo, hi, 5]:
        n(f'Inc {tn} {v}', f'x := {v}; Inc(x); RI(x);', f'var x: {tn};')
        n(f'Dec {tn} {v}', f'x := {v}; Dec(x); RI(x);', f'var x: {tn};')
for v in ['9223372036854775807', '0', '-9223372036854775807']:
    n(f'Inc Int64 {v}', f'x := {v}; Inc(x); RI(x);', 'var x: Int64;')
    n(f'Dec Int64 {v}', f'x := {v}; Dec(x); RI(x);', 'var x: Int64;')
for v in ['18446744073709551615', '0', '5']:
    n(f'Inc UInt64 {v}', f'x := {v}; Inc(x); RU(x);', 'var x: UInt64;', guard=OLD if len(v) > 1 else None)
    n(f'Dec UInt64 {v}', f'x := {v}; Dec(x); RU(x);', 'var x: UInt64;', guard=OLD if len(v) > 1 else (D7 if v == '0' else None))
n('Inc of a record field', 'r.a := 1; Inc(r.a); RI(r.a);', 'var r: record a: Integer; end;')
n('Inc of an array element', 'SetLength(x, 2); x[1] := 7; Inc(x[1]); RI(x[1]);', 'var x: array of Integer;')
n('Dec of a static array element', 'x[1] := 7; Dec(x[1]); RI(x[1]);', 'var x: array[0..2] of Word;')
n('Inc by a variable index', 'i := 2; x[i] := 7; Inc(x[i]); RI(x[2]);', 'var x: array[0..2] of Word; i: Integer;')
n('Inc of a var parameter', 'x := 1; P(x); RI(x);', 'var x: Integer;\nprocedure P(var y: Integer);\nbegin\n  Inc(y);\nend;\n')
a('Inc by two', 'x := 1; Inc(x, 2); RI(x);', 'var x: Integer;')
a('Dec by two', 'x := 1; Dec(x, 2); RI(x);', 'var x: Integer;')
a('Inc of a Char', "c := 'a'; Inc(c); RS(c);", 'var c: Char;')
a('Dec of a Char', "c := 'b'; Dec(c); RS(c);", 'var c: Char;')
a('Inc of an enumeration', 'e := e0; Inc(e); RI(Ord(e));', 'type TE = (e0, e1);\nvar e: TE;')
a('Inc of a Double', 'd := 1; Inc(d); RF(d);', 'var d: Double;')
a('Dec of a string', "x := 'a'; Dec(x); RS(x);", 'var x: string;')

# ---- Include, Exclude
EN = 'type TE = (e0, e1, e2, e3);\nvar x: set of TE;'
n('Include enum', 'x := []; Include(x, e1); RB(e1 in x); RB(e0 in x);', EN)
n('Exclude enum', 'x := [e0, e1]; Exclude(x, e1); RB(e1 in x); RB(e0 in x);', EN)
n('Include enum twice', 'x := []; Include(x, e3); Include(x, e3); RB(e3 in x);', EN)
n('Exclude enum not in it', 'x := [e0]; Exclude(x, e3); RB(e0 in x);', EN)
n('Include enum by variable', 'y := e2; x := []; Include(x, y); RB(e2 in x);', EN + ' y: TE;')
n('Exclude enum by variable', 'y := e2; x := [e2]; Exclude(x, y); RB(e2 in x);', EN + ' y: TE;')
INCK = None
n('Include Byte set', 'x := []; Include(x, 200); RB(200 in x); RB(201 in x);', 'var x: set of Byte;', known=INCK)
n('Exclude Byte set', 'x := [200, 201]; Exclude(x, 200); RB(200 in x); RB(201 in x);', 'var x: set of Byte;', known=INCK)
n('Include Byte set by Integer', 'i := 200; x := []; Include(x, i); RB(200 in x);', 'var x: set of Byte; i: Integer;', known=INCK)
n('Exclude Byte set by Integer', 'i := 200; x := [200]; Exclude(x, i); RB(200 in x);', 'var x: set of Byte; i: Integer;', known=INCK)
n('Include Byte set by Word', 'i := 200; x := []; Include(x, i); RB(200 in x);', 'var x: set of Byte; i: Word;', known=INCK)
n('Include Byte set by variable', 'b := 255; x := []; Include(x, b); RB(255 in x);', 'var x: set of Byte; b: Byte;')
n('Include Char set', "x := []; Include(x, 'a'); RB('a' in x); RB('b' in x);", 'var x: set of AnsiChar;')
n('Exclude Char set', "x := ['a', 'b']; Exclude(x, 'a'); RB('a' in x); RB('b' in x);", 'var x: set of AnsiChar;')
n('Include record field', 'r.x := []; Include(r.x, e1); RB(e1 in r.x);', 'type TE = (e0, e1);\nvar r: record x: set of TE; end;')
s('Include past the enum set', 'x := []; b := 200; Include(x, TE(b));', EN + ' b: Byte;', want='#R:erException')
s('Exclude past the enum set', 'x := []; b := 200; Exclude(x, TE(b));', EN + ' b: Byte;', want='#R:erException')
s('Include of a ShortInt, negative', 's8 := -1; x := []; Include(x, s8);', 'var x: set of Byte; s8: ShortInt;', want='?')
s('Exclude of a ShortInt, negative', 's8 := -1; x := []; Exclude(x, s8);', 'var x: set of Byte; s8: ShortInt;', want='?')
s('Include of a ShortInt', 's8 := 5; x := []; Include(x, s8); RB(5 in x);', 'var x: set of Byte; s8: ShortInt;', want='?')
s('Exclude of a ShortInt', 's8 := 5; x := [5]; Exclude(x, s8); RB(5 in x);', 'var x: set of Byte; s8: ShortInt;', want='?')
s('Include of a WideChar', "c := 'a'; x := []; Include(x, c); RB('a' in x);", 'var x: set of AnsiChar; c: WideChar;', want='T')
s('Exclude of a WideChar', "c := 'a'; x := ['a']; Exclude(x, c); RB('a' in x);", 'var x: set of AnsiChar; c: WideChar;', want='F')
s('Include of a Char by variable', "c := 'a'; x := []; Include(x, c); RB('a' in x);", 'var x: set of AnsiChar; c: AnsiChar;', want='T')
s('Exclude of a Char by variable', "c := 'a'; x := ['a']; Exclude(x, c); RB('a' in x);", 'var x: set of AnsiChar; c: AnsiChar;', want='F')

# ---- FillChar
n('FillChar Integer', 'x := 1; FillChar(x, 4, 255); RI(x);', 'var x: Integer;')
n('FillChar part of an Integer', 'x := 0; FillChar(x, 2, 255); RI(x);', 'var x: Integer;')
n('FillChar 0 bytes', 'x := 7; FillChar(x, 0, 255); RI(x);', 'var x: Integer;')
n('FillChar negative', 'x := 7; FillChar(x, -1, 255); RI(x);', 'var x: Integer;')
n('FillChar value past a byte', 'x := 0; FillChar(x, 1, 257); RI(x);', 'var x: Integer;')
n('FillChar static array', 'x[2] := 0; FillChar(x, 2, 7); RI(x[0]); RI(x[1]); RI(x[2]);', 'var x: array[0..2] of Byte;')
n('FillChar SizeOf', 'FillChar(x, SizeOf(x), 3); RI(x[2]);', 'var x: array[0..2] of Byte;')
n('FillChar array element', 'SetLength(x, 2); FillChar(x[1], 1, 9); RI(x[0]); RI(x[1]);', 'var x: array of Byte;')
n('FillChar record', 'FillChar(r, SizeOf(r), 0); RI(r.a);', 'type TR = record a: Integer; end;\nvar r: TR;')
n('FillChar Double', 'FillChar(d, SizeOf(d), 0); RF(d);', 'var d: Double;')

# ---- SizeOf
for t in ['Byte', 'ShortInt', 'Word', 'SmallInt', 'Cardinal', 'Integer', 'Int64', 'UInt64', 'Single', 'Double', 'Extended', 'Currency',
          'Boolean', 'Char', 'AnsiChar', 'WideChar', 'string', 'AnsiString', 'WideString', 'Variant', 'PChar', 'PAnsiChar']:
    n(f'SizeOf {t} variable', 'RI(SizeOf(x));', f'var x: {t};', guard='UNICODE' if t == 'Char' else None)
n('SizeOf array', 'RI(SizeOf(x));', 'var x: array of Integer;')
n('SizeOf static array', 'RI(SizeOf(x));', 'var x: array[0..3] of Word;')
n('SizeOf nested static array', 'RI(SizeOf(x));', 'var x: array[0..1] of array[0..3] of Word;')
n('SizeOf small set', 'RI(SizeOf(x));', 'type TE = (e0, e1);\nvar x: set of TE;')
n('SizeOf set of Byte', 'RI(SizeOf(x));', 'var x: set of Byte;')
n('SizeOf record of one field', 'RI(SizeOf(x));', 'var x: record a: Integer; end;')
n('SizeOf record of two Integers', 'RI(SizeOf(x));', 'var x: record a, b: Integer; end;')
# a record's fields on their alignment, as Delphi lays them out (bytecode build 24)
for nm, fields in [('with a gap', 'a: Byte; b: Integer;'), ('with a gap at the end', 'a: Integer; b: Byte;'),
                   ('of a Word and a Byte', 'a: Word; b: Byte;'), ('with a Double', 'a: Byte; b: Double;'),
                   ('with an Int64 between', 'a: Byte; b: Int64; c: Byte;'), ('with a Currency', 'a: Byte; c: Currency;'),
                   ('with a string', 'a: Byte; s: string; b: Byte;'), ('with a Variant', 'a: Byte; v: Variant;'),
                   ('with a static array', 'a: Byte; w: array[0..2] of Word;'),
                   ('with a record', 'a: Byte; r: record b: Byte; d: Double; end;'),
                   ('with a packed record', 'a: Byte; r: packed record b: Byte; i: Integer; end; c: Word;')]:
    n(f'SizeOf record {nm}', 'RI(SizeOf(x));', f'var x: record {fields} end;')
# a set of 2 bytes: Delphi aligns it on 1, Free Pascal on 2, the Integer behind it lands on 4 either way
n('SizeOf record with a small set', 'RI(SizeOf(x));', 'type TE = (e0, e1, e2, e3, e4, e5, e6, e7, e8, e9);\nvar x: record a: Byte; st: set of TE; c: Integer; end;')
# Free Pascal aligns an Extended of Win32 on 16, Delphi on 8: the run time takes what the compiler that built it does
n('SizeOf record with an Extended', 'RI(SizeOf(x));', 'var x: record a: Byte; e: Extended; b: Byte; end;', guard='!FPC')
n('SizeOf packed record with a Double', 'RI(SizeOf(x));', 'var x: packed record a: Byte; d: Double; end;')
n('SizeOf record of a named type', 'RI(SizeOf(x));', 'type R = record a: Byte; d: Double; end;\nvar x: R;')
n('record fields behind a gap', 'x.a := 1; x.d := 2.5; x.c := 3; RI(x.a); RF(x.d); RI(x.c);',
  'var x: record a: Byte; d: Double; c: Byte; end;')
n('SizeOf packed record', 'RI(SizeOf(x));', 'var x: packed record a: Byte; b: Integer; end;')
a('SizeOf of a type', 'RI(SizeOf(Integer));')
a('SizeOf of a string type', 'RI(SizeOf(string));')
# Delphi measures the constant's smallest type
s('SizeOf of a constant', 'RI(SizeOf(1));', want='4')

# ---- Assigned
n('Assigned nil array', 'RB(Assigned(x));', 'var x: array of Integer;')
n('Assigned filled array', 'SetLength(x, 1); RB(Assigned(x));', 'var x: array of Integer;')
n('Assigned emptied array', 'SetLength(x, 1); SetLength(x, 0); RB(Assigned(x));', 'var x: array of Integer;')
n('Assigned nil procedural', 'x := nil; RB(Assigned(x));', 'type TP = procedure;\nvar x: TP;')
s('Assigned procedural', 'x := @Q; RB(Assigned(x));', 'type TP = procedure;\nvar x: TP;\nprocedure Q;\nbegin\nend;\n', want='T')
for t, v, nm in [('Integer', '1', '1'), ('Integer', '0', '0'), ('Byte', '1', '1'), ('Word', '1', '1'), ('Cardinal', '0', '0'), ('ShortInt', '-1', '-1'), ('SmallInt', '-1', '-1')]:
    a(f'Assigned {t} {nm}', f'x := {v}; RB(Assigned(x));', f'var x: {t};')
for t in ['string', 'AnsiString', 'WideString']:
    a(f'Assigned empty {t}', "x := ''; RB(Assigned(x));", f'var x: {t};')
    a(f'Assigned filled {t}', "x := 'a'; RB(Assigned(x));", f'var x: {t};')
for t in ['PChar', 'PAnsiChar']:
    a(f'Assigned empty {t}', "x := ''; RB(Assigned(x));", f'var x: {t};',
      known='LIMIT: a script PChar owns its text in a string, so empty and nil are one; Delphi asks whether the pointer is nil')
    a(f'Assigned filled {t}', "x := 'a'; RB(Assigned(x));", f'var x: {t};')
a('Assigned UnicodeString', "x := 'a'; RB(Assigned(x));", 'var x: UnicodeString;', guard='UNICODE')
a('Assigned PWideChar', "x := 'a'; RB(Assigned(x));", 'var x: PWideChar;')
a('Assigned empty Variant', 'RB(Assigned(v));', 'var v: Variant;')
a('Assigned null Variant', 'v := Null; RB(Assigned(v));', 'var v: Variant;')
a('Assigned Variant', 'v := 1; RB(Assigned(v));', 'var v: Variant;')
a('Assigned AnsiChar', "c := 'a'; RB(Assigned(c));", 'var c: AnsiChar;')
a('Assigned Double', 'd := 1; RB(Assigned(d));', 'var d: Double;')
# nil into an interface is an imported routine of the class library: without it the script does not load
s('Assigned interface without the class library', 'x := nil; RB(Assigned(x));', 'var x: IUnknown;', want='#L:erCannotImport')
s('Assigned fresh interface', 'RB(Assigned(x));', 'var x: IUnknown;', want='F')

# ---- Variant routines
n('VarIsEmpty fresh', 'RB(VarIsEmpty(v));', 'var v: Variant;')
n('VarIsEmpty set', 'v := 1; RB(VarIsEmpty(v));', 'var v: Variant;')
n('VarIsEmpty Unassigned', 'v := 1; v := Unassigned; RB(VarIsEmpty(v));', 'var v: Variant;')
n('VarIsEmpty Null', 'v := Null; RB(VarIsEmpty(v));', 'var v: Variant;')
n('VarIsNull', 'v := Null; RB(VarIsNull(v));', 'var v: Variant;')
n('VarIsNull fresh', 'RB(VarIsNull(v));', 'var v: Variant;')
n('VarIsNull value', 'v := 1; RB(VarIsNull(v));', 'var v: Variant;')
n('VarIsClear fresh', 'RB(VarIsClear(v));', 'var v: Variant;', guard=['!VER140', '!FPC'])
n('VarIsClear value', 'v := 1; RB(VarIsClear(v));', 'var v: Variant;', guard=['!VER140', '!FPC'])
for val, nm in [('Unassigned', 'Empty'), ('Null', 'Null'), ("'a'", 'string'), ('True', 'Boolean')]:
    n(f'VarType {nm}', f'v := {val}; RI(VarType(v));', 'var v: Variant;', guard='UNICODE' if nm == 'string' else None)
# Delphi gives a constant the smallest type that holds it: 1 is a Byte, 1.5 a Currency. A script keeps the constant's type
s('VarType of the constant 1', 'v := 1; RI(VarType(v));', 'var v: Variant;', want='3')
s('VarType of the constant 1.5', 'v := 1.5; RI(VarType(v));', 'var v: Variant;', want='5')
for t, val in [('Byte', '200'), ('ShortInt', '-5'), ('Word', '60000'), ('SmallInt', '-300'), ('Cardinal', '4000000000'), ('Integer', '7'), ('Int64', '5000000000'),
               ('Single', '1.5'), ('Double', '1.5'), ('Currency', '1.5')]:
    n(f'VarType from {t}', f'x := {val}; v := x; RI(VarType(v));', f'var x: {t}; v: Variant;')
n('VarType from AnsiString', "x := 'a'; v := x; RI(VarType(v));", 'var x: AnsiString; v: Variant;')
n('VarType from WideString', "x := 'a'; v := x; RI(VarType(v));", 'var x: WideString; v: Variant;')
n('VarToStr Empty', 'RS(VarToStr(v));', 'var v: Variant;')
n('VarToStr Null', 'v := Null; RS(VarToStr(v));', 'var v: Variant;')
n('VarToStr Integer', 'v := 5; RS(VarToStr(v));', 'var v: Variant;')
n('VarToStr string', "v := 'x'; RS(VarToStr(v));", 'var v: Variant;')
n('VarToStr empty string', "v := ''; RS(VarToStr(v));", 'var v: Variant;')
n('VarToStr Boolean', 'v := True; RS(VarToStr(v));', 'var v: Variant;')
n('VarIsArray no', 'v := 1; RB(VarIsArray(v));', 'var v: Variant;')
n('VarIsArray empty', 'RB(VarIsArray(v));', 'var v: Variant;')
ARR = 'var v: Variant; a: array of Integer;'
n('VarIsArray from array', 'SetLength(a, 2); v := a; RB(VarIsArray(v));', ARR)
n('VarArrayDimCount', 'SetLength(a, 2); v := a; RI(VarArrayDimCount(v));', ARR)
n('VarArrayDimCount no array', 'v := 1; RI(VarArrayDimCount(v));', ARR)
n('VarArrayLowBound', 'SetLength(a, 3); v := a; RI(VarArrayLowBound(v, 1));', ARR)
n('VarArrayHighBound', 'SetLength(a, 3); v := a; RI(VarArrayHighBound(v, 1));', ARR)
n('Variant array element', 'SetLength(a, 2); a[1] := 42; v := a; RI(v[1]);', ARR)
n('VarArrayLowBound no array', "v := 1; try RI(VarArrayLowBound(v, 1)); except RN('caught'); end;", ARR)
n('VarArrayHighBound dim 2', "SetLength(a, 2); v := a; try RI(VarArrayHighBound(v, 2)); except RN('caught'); end;", ARR)
s('VarArrayGet', 'SetLength(a, 2); a[1] := 42; v := a; RI(VarArrayGet(v, 1));', ARR, want='42')
s('VarArrayGet past', 'SetLength(a, 2); v := a; RI(VarArrayGet(v, 5));', ARR, want='#R:erException')
s('VarArrayGet no array', 'v := 1; RI(VarArrayGet(v, 0));', ARR, want='#R:erException')
s('VarArraySet', 'SetLength(a, 2); v := a; VarArraySet(7, 0, v); RI(VarArrayGet(v, 0));', ARR, want='7')
s('VarArraySet past', 'SetLength(a, 2); v := a; VarArraySet(7, 5, v);', ARR, want='#R:erException')
s('VarArraySet leaves the array', 'SetLength(a, 2); a[0] := 1; v := a; VarArraySet(7, 0, v); RI(a[0]);', ARR, want='1')

# ---- GetArrayLength, SetArrayLength
s('GetArrayLength', 'SetLength(x, 3); RI(GetArrayLength(x));', 'var x: array of Integer;', want='3')
s('GetArrayLength empty', 'RI(GetArrayLength(x));', 'var x: array of Integer;', want='0')
s('GetArrayLength static', 'RI(GetArrayLength(x));', 'var x: array[1..7] of Integer;', want='7')
s('SetArrayLength', 'SetArrayLength(x, 3); RI(Length(x));', 'var x: array of Integer;', want='3')
s('SetArrayLength to 0', 'SetArrayLength(x, 3); SetArrayLength(x, 0); RI(Length(x));', 'var x: array of Integer;', want='0')
s('SetArrayLength negative', 'SetArrayLength(x, 3); SetArrayLength(x, -1); RI(Length(x));', 'var x: array of Integer;', want='0')
s('SetArrayLength of array of string', "SetArrayLength(x, 2); x[1] := 'a'; SetArrayLength(x, 3); RS(x[1]); RS(x[2]);", 'var x: array of string;', want='a,')
s('SetArrayLength of an Integer', 'SetArrayLength(i, 3);', 'var i: Integer;', want='?')
s('GetArrayLength of an Integer', 'RI(GetArrayLength(i));', 'var i: Integer;', want='?')

# ---- SetLength of an array
n('SetLength array keeps', 'SetLength(x, 2); x[1] := 5; SetLength(x, 3); RI(x[1]); RI(x[2]);', 'var x: array of Integer;')
n('SetLength array shrinks', 'SetLength(x, 3); x[0] := 5; x[2] := 6; SetLength(x, 1); RI(x[0]); RI(Length(x));', 'var x: array of Integer;')
n('SetLength array of string', "SetLength(x, 2); x[0] := 'a'; x[1] := 'b'; SetLength(x, 1); SetLength(x, 2); RS(x[0]); RS(x[1]);", 'var x: array of string;')
n('SetLength array of Variant', 'SetLength(x, 2); x[0] := 1; SetLength(x, 3); RI(x[0]); RB(VarIsEmpty(x[2]));', 'var x: array of Variant;')
n('SetLength unshares', 'SetLength(x, 2); x[0] := 1; y := x; SetLength(y, 2); y[0] := 2; RI(x[0]); RI(y[0]);', 'var x, y: array of Integer;')
n('SetLength unshares growing', 'SetLength(x, 2); x[0] := 1; y := x; SetLength(y, 3); y[0] := 2; RI(x[0]); RI(y[0]);', 'var x, y: array of Integer;')
n('SetLength unshares shrinking', 'SetLength(x, 2); x[0] := 1; y := x; SetLength(y, 1); y[0] := 2; RI(x[0]); RI(y[0]);', 'var x, y: array of Integer;')
n('SetLength unshares strings', "SetLength(x, 2); x[0] := 'a'; y := x; SetLength(y, 3); y[0] := 'b'; RS(x[0]); RS(y[0]);", 'var x, y: array of string;')
n('SetLength shared to 0', 'SetLength(x, 2); x[0] := 1; y := x; SetLength(y, 0); RI(x[0]); RI(Length(y));', 'var x, y: array of Integer;')
n('SetLength of nested', 'SetLength(x, 2); SetLength(x[1], 3); x[1][2] := 9; RI(x[1][2]); RI(Length(x[0]));', 'var x: array of array of Integer;')
n('SetLength nested shrink', 'SetLength(x, 2); SetLength(x[1], 3); SetLength(x, 1); RI(Length(x));', 'var x: array of array of Integer;')
n('SetLength array of record', "SetLength(x, 2); x[1].s := 'a'; SetLength(x, 3); RS(x[1].s); RS(x[2].s);", 'type TR = record s: string; end;\nvar x: array of TR;')
n('SetLength array of static', "SetLength(x, 2); x[1][0] := 'a'; SetLength(x, 3); RS(x[1][0]); RS(x[2][1]);", 'var x: array of array[0..1] of string;')
n('SetLength to the same', 'SetLength(x, 2); x[0] := 1; SetLength(x, 2); RI(x[0]);', 'var x: array of Integer;')
n('SetLength 0 of nil', 'SetLength(x, 0); RI(Length(x));', 'var x: array of Integer;')
n('SetLength array negative', "SetLength(x, 2); try SetLength(x, -1); except RN('caught'); end; RI(Length(x));", 'var x: array of Integer;')
s('SetLength array negative uncaught', 'SetLength(x, -1);', 'var x: array of Integer;', want='#R:erException')
s('SetLength array past Longint size', "try SetLength(x, 2147483647); except RN('caught'); end;", 'var x: array of Int64;', want='caught')
s('SetLength array past Longint size uncaught', 'SetLength(x, 2147483647);', 'var x: array of Int64;', want='#R:erException')
n('assign array shares', 'SetLength(x, 1); x[0] := 1; y := x; y[0] := 2; RI(x[0]);', 'var x, y: array of Integer;')
n('assign array onto itself', 'SetLength(x, 1); x[0] := 1; x := x; RI(x[0]);', 'var x: array of Integer;')

# ---- ParamCount, ParamStr: only what no command line changes
s('ParamCount', 'RB(ParamCount >= 0);', want='T')
s('ParamStr 0', 'RB(Length(ParamStr(0)) > 0);', want='T')
s('ParamStr past', 'RI(Length(ParamStr(100000)));', want='0')
s('ParamStr negative', 'RI(Length(ParamStr(-1)));', want='0')
s('OutputDebugString', "OutputDebugString('from the suite'); RI(1);", want='1')
s('OutputDebugString empty', "OutputDebugString(''); RI(1);", want='1')
