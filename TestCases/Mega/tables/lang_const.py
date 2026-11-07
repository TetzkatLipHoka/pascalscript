"""Constant expressions in statements: every cast of every constant kind, the unary operators on them, what a Boolean
of another size does, the string routines on characters."""
from megagen import N, A, S

SECTION = 'lang_const'
COMP = 'CompLibs'
EXEC = 'ExecLibs'
TESTS = []
add = TESTS.append

INT = ['Byte', 'ShortInt', 'Word', 'SmallInt', 'Cardinal', 'Integer', 'Int64', 'UInt64']
REAL = ['Single', 'Double', 'Extended', 'Currency']
CH = ['Char', 'AnsiChar', 'WideChar']
# Delphi 7 and 2009: no 64-bit unsigned type, no literal past Int64
G64 = ['!VER150', '!VER200']


def show(ty, x):
    if ty == 'UInt64':
        return f'RU({x})'
    if ty in INT:
        return f'RI({x})'
    if ty in REAL:
        return f'RF({x})'
    return f'RI(Ord({x}))'


for to in INT + CH + REAL + ['Boolean']:
    for fr in INT + CH + REAL:
        v = "'A'" if fr in CH else ('1.5' if fr in REAL else '65')
        name = f'cast {to} of {fr}'
        # the narrow character is a type of its own only where Char is wide
        g = ['UNICODE'] if 'AnsiChar' in (to, fr) else []
        if 'UInt64' in (to, fr):
            g.extend(G64)
        add(A(name, 'RB(%s(%s(%s)));' % (to, fr, v) if to == 'Boolean' else show(to, f'{to}({fr}({v}))') + ';', guard=g or None))

for to, big in [('Byte', 300), ('ShortInt', 200), ('Word', 70000), ('SmallInt', 40000), ('Cardinal', 5000000000), ('Integer', 3000000000)]:
    add(N(f'cast {to} truncates', show(to, f'{to}({big})') + ';'))
    add(N(f'cast {to} truncates a variable', f'x := {big}; ' + show(to, f'{to}(x)') + ';', 'var x: Int64;'))
add(N('cast Integer of negative to Cardinal', 'RI(Cardinal(-1));'))
add(N('cast Cardinal to Integer', 'RI(Integer(Cardinal(4294967295)));'))
add(N('cast negative to Byte', 'RI(Byte(-1));'))
add(N('cast negative to UInt64', 'RU(UInt64(-1));', guard=G64))
add(N('cast Int64 to UInt64', 'RU(UInt64(Int64(-1)));', guard=G64))

for ty in ['Byte', 'ShortInt', 'Word', 'SmallInt', 'Cardinal', 'Integer', 'Int64', 'UInt64']:
    add(N(f'not of {ty}', show(ty, f'not {ty}(1)') + ';',
          known='BUG: not of a cast constant keeps the narrow type, Delphi computes it as an Integer: -2 became 254' if ty in ('Byte', 'Word') else None,
          guard=G64 if ty == 'UInt64' else None))
    add(A(f'minus of {ty}', f'RI(-{ty}(1));'))
    add(N(f'not of a {ty} variable', f'x := 1; ' + show(ty, 'not x') + ';', f'var x: {ty};', guard=G64 if ty == 'UInt64' else None))
    add(A(f'minus of a {ty} variable', f'x := 1; RI(-x);', f'var x: {ty};'))
    add(N(f'plus of a {ty} variable', f'x := 1; RI(+x);', f'var x: {ty};'))
for ty in REAL:
    add(N(f'minus of {ty}', f'RF(-{ty}(1.5));'))
    add(N(f'minus of a {ty} variable', 'x := 1.5; RF(-x);', f'var x: {ty};'))
for name, body, decl, *g in [
    ('minus of the lowest int64', 'RI(-(-9223372036854775807 - 1));', ''),
    ('a real divided by zero', 'd := 1.5 / 0; RB(d > 1e300);', 'var d: Double;'),
    ('zero divided by zero', 'd := 0.0 / 0; RB(d = d);', 'var d: Double;'),
    ('a constant divided by zero', 'RB(c > 1e300);', 'const c = 1.5 / 0;'),
    ('a real past its range', 'd := 1e300 * 1e300; RB(d > 1e300);', 'var d: Double;'),
    ('minus of the lowest integer', 'RI(-(-2147483647 - 1));', ''),
    ('minus of the lowest int64, cast', 'RI(-Int64(-9223372036854775808));', ''),
    ('minus of an unsigned zero', 'RU(-UInt64(0));', ''),
    ('minus of an unsigned one', 'RU(-UInt64(1));', ''),
    ('minus of the lowest currency', 'RF(-Currency(-922337203685477.5807));', ''),
    ('not of a literal', 'RI(not 1);', ''),
    ('not of true', 'RB(not True);', ''),
    ('not of a float', 'RF(not 1.5);', ''),
    ('not of a string', "RS(not 'a');", ''),
    ('minus of true', 'RB(-True);', ''),
    ('minus of a char', "RI(-'a');", ''),
    ('a cast past currency', 'RF(Currency(1e300));', ''),
    ('a past currency into a currency', 'c := 1e300; RF(c);', 'var c: Currency;'),
    ('an int64 past currency into a currency', 'c := 9223372036854775807; RF(c);', 'var c: Currency;'),
    ('an uint64 past currency into a currency', 'c := 18446744073709551615; RF(c);', 'var c: Currency;', G64),
    ('an int64 into a currency', 'c := 5000000000; RF(c);', 'var c: Currency;'),
    ('an uint64 into a currency', 'c := UInt64(5000000000); RF(c);', 'var c: Currency;'),
    ('a single into a currency', 'c := Single(1.5); RF(c);', 'var c: Currency;'),
    ('a double into a currency', 'c := Double(1.5); RF(c);', 'var c: Currency;'),
    ('a double into a single', 's := Double(1.5); RF(s);', 'var s: Single;'),
    ('a real into a single', 's := 1.5; RF(s);', 'var s: Single;'),
    ('a real past single', 's := 1e300; RB(s > 1e30);', 'var s: Single;'),
    ('a real past double', 'd := 1e4000; RB(d > 1e300);', 'var d: Double;'),
    ('currency literal plus', 'RF(Currency(1.5) + 0.25);', ''),
    ('currency literal minus', 'RF(Currency(1.5) - 0.25);', ''),
    ('currency variable plus literal', 'c := 1.5; RF(c + 0.25); RF(c - 0.25);', 'var c: Currency;'),
    ('set of byte casts', 's := [Byte(1)..Byte(3)]; RB(2 in s);', 'type TS = set of Byte;\nvar s: TS;'),
    ('set of shortint casts', 's := [ShortInt(1)..ShortInt(3)]; RB(2 in s);', 'type TS = set of Byte;\nvar s: TS;'),
    ('set of word casts', 's := [Word(1)..Word(3)]; RB(2 in s);', 'type TS = set of Byte;\nvar s: TS;'),
    ('set of smallint casts', 's := [SmallInt(1)..SmallInt(3)]; RB(2 in s);', 'type TS = set of Byte;\nvar s: TS;'),
    ('set of cardinal casts', 's := [Cardinal(1)..Cardinal(3)]; RB(2 in s);', 'type TS = set of Byte;\nvar s: TS;'),
    ('set of wide chars', 'c := #66; RB(c in [#65..#67]);', 'var c: Char;'),
    ('set of a const char range', "c := 'b'; RB(c in [Chr(97)..Chr(99)]);", 'var c: Char;'),
    ('set with a variable of a set range', 'i := 1; s := [i, 2..3]; RB(1 in s);', 'type TS = set of Byte;\nvar s: TS; i: Integer;'),
    ('array of a literal: booleans', 'a := [True, False]; RB(a[0]);', 'type TA = array of Boolean;\nvar a: TA;'),
    ('array literal element of a wider boolean', 'w := WordBool(256); a := [w]; RB(a[0]);', 'type TA = array of Boolean;\nvar a: TA; w: WordBool;'),
    ('array literal of doubles', 'a := [1.5, 2.5]; RF(a[1]);', 'type TA = array of Double;\nvar a: TA;'),
    ('array literal of singles', 'a := [1.5, 2.5]; RF(a[1]);', 'type TA = array of Single;\nvar a: TA;'),
    ('array literal of currencies', 'a := [1.5, 2.5]; RF(a[1]);', 'type TA = array of Currency;\nvar a: TA;'),
    ('array literal of currency past range', 'a := [1e300];', 'type TA = array of Currency;\nvar a: TA;'),
    ('array literal of sets', 'a := [[1], [2, 3]]; RB(3 in a[1]);', 'type TS = set of Byte;\n  TA = array of TS;\nvar a: TA;'),
    ('array literal of arrays', 'a := [[1], [2, 3]]; RI(a[1][1]);', 'type TB = array of Integer;\n  TA = array of TB;\nvar a: TA;'),
    ('array literal of static arrays', 'a := [[1, 2]];', 'type TB = array[0..1] of Integer;\n  TA = array of TB;\nvar a: TA;'),
    ('array literal, element fails', 'a := [1, x];', 'var a: array of Integer;'),
    ('array literal, element fails in a set', 'a := [[x]];', 'type TS = set of Byte;\n  TA = array of TS;\nvar a: TA;'),
    ('nil into a string', "s := 'a'; s := nil; RI(Length(s));", 'var s: string;'),
    ('nil into an ansistring', "s := 'a'; s := nil; RI(Length(s));", 'var s: AnsiString;'),
    ('nil into a widestring', "s := 'a'; s := nil; RI(Length(s));", 'var s: WideString;'),
    ('nil into a unicodestring', "s := 'a'; s := nil; RI(Length(s));", 'var s: UnicodeString;'),
    ('nil into a pchar', 'p := nil; RB(p = nil);', 'var p: PChar;'),
    ('nil into a variant', 'v := nil; RB(True);', 'var v: Variant;'),
    ('nil into a record', 'r := nil;', 'var r: record a: Integer; end;'),
    ('a string compared with nil', "s := ''; RB(s = nil); RB(nil = s);", 'var s: string;', 'UNICODE'),
    ('a widestring compared with nil', "s := ''; RB(s = nil); RB(nil <> s);", 'var s: WideString;'),
    ('a unicodestring compared with nil', "s := ''; RB(s <> nil);", 'var s: UnicodeString;'),
    ('an ansistring compared with nil', "s := ''; RB(s = nil);", 'var s: AnsiString;', 'UNICODE'),
    ('an integer compared with nil', 'i := 0; RB(i = nil);', 'var i: Integer;'),
    ('nil compared with nil', 'RB(nil = nil);', ''),
    ('nil as a statement', 'nil;', ''),
    ('string index of a variant', 'v := \'abc\'; try RS(v[1]); except RN(\'x\'); end;', 'var v: Variant;'),
    ('variant array element', 'v := VarArrayCreate([0, 1], varVariant); v[0] := 5; RI(v[0]);', 'var v: Variant;'),
    ('variant, a field', 'v := 1; try v.x := 1; except RN(\'x\'); end;', 'var v: Variant;'),
    ('variant, a method', 'v := 1; try v.x; except RN(\'x\'); end;', 'var v: Variant;'),
    ('variant, a keyword as a method', 'v := 1; try v.begin; except RN(\'x\'); end;', 'var v: Variant;'),
    ('variant, a number after the period', 'v := 1; v.1;', 'var v: Variant;'),
    ('char from an ansistring', "s := 'ab'; RC(Char(s[2]));", 'var s: AnsiString;'),
    ('char from a widestring', "s := 'ab'; RC(Char(s[2]));", 'var s: WideString;'),
    ('char from a unicodestring', "s := 'ab'; RC(Char(s[2]));", 'var s: UnicodeString;'),
    ('char into an ansistring', "s := 'ab'; c := 'x'; s[2] := c; RA(s);", 'var s: AnsiString; c: AnsiChar;', 'UNICODE'),
    ('char from a function result', "RC(F[2]);", "function F: AnsiString;\nbegin\n  Result := 'ab';\nend;"),
    ('field of a call, wrong argument', "RI(F('a').x);", 'type TR = record x: Integer; end;\nfunction F(i: Integer): TR;\nbegin\nend;'),
    ('index fails in a string', 's := \'a\'; RC(s[x]);', 'var s: string;'),
    ('index fails in an array', 'RI(a[x]);', 'var a: array[0..1] of Integer;'),
    ('char value fails', 's := \'a\'; s[1] := x;', 'var s: string;'),
    ('a call of a variable fails in its argument', 'p(x);', 'type TP = procedure(i: Integer);\nvar p: TP;'),
    ('with of a call, wrong argument', "with F('a') do RI(x);", 'type TR = record x: Integer; end;\nfunction F(i: Integer): TR;\nbegin\nend;'),
    ('for from a string variable', "s := 'a'; for i := s to 2 do RI(i);", 'var i: Integer; s: string;'),
    ('a default property fails in its index', 'o := TStringList.Create; RS(o[x]);', 'var o: TStringList;'),
    ('a default property fails in its value', "o := TStringList.Create; o[0] := x;", 'var o: TStringList;'),
    ('a property fails in its index', 'o := TStringList.Create; RS(o.Strings[x]);', 'var o: TStringList;'),
    ('a property fails in its value', "o := TStringList.Create; o.Text := x;", 'var o: TStringList;'),
    ('a class as a counter property', 'o := TStringList.Create; for o.Count := 1 to 2 do;', 'var o: TStringList;'),
]:
    add(A(name, body, decl, guard=g[0] if g else None))

# Boolean types
BOOLS = ['Boolean', 'ByteBool', 'WordBool', 'LongBool']
for t1 in BOOLS:
    for t2 in BOOLS:
        d = f'var a: {t1}; b: {t2}; c: Boolean;'
        for v1, v2 in [(1, 0), (0, 0), (1, 1)]:
            init = f'a := {t1}({v1}); b := {t2}({v2}); '
            add(N(f'{t1} {v1} and {t2} {v2}', init + 'c := a and b; RB(c);', d))
            add(N(f'{t1} {v1} or {t2} {v2}', init + 'c := a or b; RB(c);', d))
            add(N(f'{t1} {v1} xor {t2} {v2}', init + 'c := a xor b; RB(c);', d))
            add(N(f'{t1} {v1} = {t2} {v2}', init + 'c := a = b; RB(c);', d))
            add(N(f'{t1} {v1} <> {t2} {v2}', init + 'c := a <> b; RB(c);', d))
        add(N(f'{t2} into {t1}', f'b := {t2}(1); a := b; if a then RI(1) else RI(0); b := {t2}(0); a := b; if a then RI(1) else RI(0);', d))
for t in BOOLS:
    d = f'var a, b: {t}; c: Boolean;'
    add(N(f'not {t}', f'a := {t}(1); c := not a; RB(c); a := {t}(0); c := not a; RB(c);', d))
    add(N(f'not {t}, into itself', f'a := {t}(1); b := not a; if b then RI(1) else RI(0);', d))
    add(N(f'{t} from a comparison', f'a := 1 < 2; if a then RI(1) else RI(0);', d))
    add(N(f'{t} as a parameter', f'a := {t}(1); P(a);', d + f'\nprocedure P(x: {t});\nbegin\n  if x then RI(1) else RI(0);\nend;'))
    add(N(f'{t} to a Boolean parameter', f'a := {t}(1); P(a);', d + '\nprocedure P(x: Boolean);\nbegin\n  RB(x);\nend;'))
    add(N(f'{t} in a record', f'r.a := {t}(1); if r.a then RI(1) else RI(0); r.a := not r.a; if r.a then RI(1) else RI(0);', f'type TR = record a: {t}; end;\nvar r: TR;'))
    add(N(f'{t} element', f'x[0] := {t}(1); c := x[0]; RB(c);', f'var x: array[0..1] of {t}; c: Boolean;'))
add(N('wide truth into a Boolean array element', 'w := WordBool(256); x[0] := w; RB(x[0]);', 'var x: array[0..1] of Boolean; w: WordBool;'))
add(N('a Boolean into a wide element', 'b := True; x[0] := b; if x[0] then RI(1);', 'var x: array[0..1] of WordBool; b: Boolean;'))
add(N('a wider into a field with an index computed', 'i := 0; w := WordBool(256); x[F] := w; RB(x[0]); RI(i);', 'var x: array[0..1] of Boolean; w: WordBool; i: Integer;\nfunction F: Integer;\nbegin\n  i := i + 1;\n  Result := 0;\nend;'))
add(N('a wider truth into a byte bool field with an index computed', 'i := 0; w := WordBool(256); x[F] := w; if x[0] then RI(1); RI(i);', 'var x: array[0..1] of ByteBool; w: WordBool; i: Integer;\nfunction F: Integer;\nbegin\n  i := i + 1;\n  Result := 0;\nend;'))

# ---- the string routines take what is of a string's kind --------------------------------------------------------------

for ty, lit in [('Char', "'a'"), ('AnsiChar', "'a'"), ('WideChar', "'a'")]:
    d = f'var c: {ty};'
    add(A(f'copy of a {ty}', f'c := {lit}; RS(Copy(c, 1, 1));', d))
    add(A(f'pos of a {ty}', f"c := {lit}; RI(Pos(c, 'bab'));", d))
    add(A(f'delete of a {ty}', f"c := {lit}; Delete(c, 1, 1);", d, guard='UNICODE'))
    add(A(f'uppercase of a {ty}', f'c := {lit}; RS(UpperCase(c));', d))
    add(A(f'trim of a {ty}', f'c := {lit}; RS(Trim(c));', d))
    add(A(f'length of a {ty}', f'c := {lit}; RI(Length(c));', d))
    add(A(f'string of {ty}', f'c := {lit}; RS(StringOfChar(c, 2));', d))
for name, body, decl, *g in [
    ('copy of a pchar', "s := 'abc'; p := PChar(s); RS(Copy(p, 1, 1));", 'var s: string; p: PChar;'),
    ('stringofchar of a string', "RS(StringOfChar('ab', 2));", ''),
    ('stringofchar of an empty string', "RS(StringOfChar('', 2));", ''),
    ('stringofchar of an integer', 'RS(StringOfChar(1, 2));', ''),
    ('copy of nothing', 'RS(Copy(nil, 1, 1));', ''),
    ('copy of an integer', 'RS(Copy(1, 1, 1));', ''),
    ('copy of a variable of the wrong type', 'RS(Copy(i, 1, 1));', 'var i: Integer;'),
    ('length of nothing', 'RI(Length(nil));', ''),
    ('low of nothing', 'RI(Low(nil));', ''),
    ('high of nothing', 'RI(High(nil));', ''),
    ('low of an integer', 'RI(Low(i));', 'var i: Integer;'),
    ('high of an integer', 'RI(High(i));', 'var i: Integer;'),
    ('high of a byte', 'RI(High(b)); RI(Low(b));', 'var b: Byte;'),
    ('high of a type name', 'RI(High(Byte)); RI(Low(ShortInt));', ''),
    ('high of an uint64', 'RU(High(u)); RU(Low(u));', 'var u: UInt64;', G64),
    ('high of a word bool', 'RB(High(w));', 'var w: WordBool;'),
    ('high of an enum variable', 'RI(Ord(High(e)));', 'type TE = (e0, e1, e2);\nvar e: TE;'),
    ('high of an enum, into an integer', 'i := High(e); RI(i);', 'type TE = (e0, e1, e2);\nvar e: TE; i: Integer;'),
    ('high of an enum as a statement', 'High(e); RI(1);', 'type TE = (e0, e1, e2);\nvar e: TE;'),
    ('include a char in a set of char', "Include(s, 'a'); RB('a' in s);", 'var s: set of AnsiChar;'),
    ('exclude a char', "s := ['a']; Exclude(s, 'a'); RB('a' in s);", 'var s: set of AnsiChar;'),
    ('include a byte variable', 'b := 3; Include(s, b); RB(3 in s); Exclude(s, b); RB(3 in s);', 'var s: set of Byte; b: Byte;'),
    ('include of nothing', 'Include(s);', 'var s: set of Byte;'),
    ('include into no set', 'Include(i, 1);', 'var i: Integer;'),
]:
    add(A(name, body, decl, guard=g[0] if g else None))
