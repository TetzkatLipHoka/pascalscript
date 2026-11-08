"""Operators over the pairs no other table has: a number with a text, an enumeration, a set, a pointer, a record or an array. Mostly refused on both sides;
what one side takes is the point. Reported through a Variant's text, whatever the result's type."""
from megagen import A, S
from ops_types import BOOLS, CHARS, STRS, PCHARS, TEXTS, INTS, MID, types_decl, apply_known

SECTION = 'ops_mix'
GROUPS = {
    'num': ['Byte', 'ShortInt', 'Word', 'SmallInt', 'Cardinal', 'Integer', 'Int64', 'UInt64', 'Single', 'Double', 'Extended', 'Currency'],
    'bool': ['Boolean', 'ByteBool', 'WordBool', 'LongBool'],
    'text': TEXTS,
    'other': ['TE', 'TS', 'Pointer', 'TR', 'TA', 'TSA'],
}
OPS = ['+', '-', '*', 'and', '=', '<']


def fill(t, n):
    if t in MID:
        # whole numbers: a Variant's text of a fraction depends on the locale
        return f'{n} := {MID[t] if t in INTS else 2};'
    if t in BOOLS:
        return f'{n} := True;'
    if t in CHARS:
        return f"{n} := 'A';"
    if t in STRS or t in PCHARS:
        return f"{n} := 'Ab';"
    return {'TE': f'{n} := e1;', 'TS': f'{n} := [e1];', 'Pointer': f'{n} := nil;', 'TR': f'{n}.x := 5;', 'TA': f'SetLength({n}, 1); {n}[0] := 5;', 'TSA': f'{n}[0] := 5; {n}[1] := 6;'}[t]


def grp(t):
    for g, ts in GROUPS.items():
        if t in ts:
            return g


ALLT = [t for ts in GROUPS.values() for t in ts]
TESTS = []
for lt in ALLT:
    for rt in ALLT:
        gl, gr = grp(lt), grp(rt)
        # those of one group are in the other tables, except for the others among themselves
        if gl == gr and gl != 'other':
            continue
        decl = types_decl(lt, rt) + f'var a: {lt}; b: {rt}; d: Variant;'
        for op in OPS:
            body = f"{fill(lt, 'a')} {fill(rt, 'b')} try d := a {op} b; RS(d); except RN('err'); end;"
            TESTS.append(A(f'{lt} {op} {rt}', body, decl))
# an enumeration's arithmetic, with its width, and a big enumeration
BIG = (',' + chr(10)).join(f'x{i}' for i in range(300))  # a line each: Delphi takes no line past 1023 characters
TESTS += [
    A('enum plus', 'e := e1; f := e + 1; RI(Ord(f)); f := 1 + e; RI(Ord(f));', 'type TE = (e0, e1, e2); var e, f: TE;'),
    A('enum minus', 'e := e2; f := e - 1; RI(Ord(f)); i := e - 1; RI(i);', 'type TE = (e0, e1, e2); var e, f: TE; i: Integer;'),
    A('enum const plus', 'f := e1 + 1; RI(Ord(f));', 'type TE = (e0, e1, e2); var f: TE;'),
    A('enum const minus', 'f := e2 - 1; RI(Ord(f));', 'type TE = (e0, e1, e2); var f: TE;'),
    A('enum compare', 'e := e1; f := e2; RB(e < f); RB(e > f); RB(e <= f); RB(e >= f); RB(e = f); RB(e <> f); RB(e = e1); RB(e1 < e2);', 'type TE = (e0, e1, e2); var e, f: TE;'),
    A('enum other compare', 'e := e1; g := g1; RB(e = g);', 'type TE = (e0, e1); TG = (g0, g1); var e: TE; g: TG;'),
    A('enum other assign', 'e := e1; g := e;', 'type TE = (e0, e1); TG = (g0, g1); var e: TE; g: TG;'),
    A('enum to int', 'e := e1; i := e; RI(i);', 'type TE = (e0, e1); var e: TE; i: Integer;'),
    A('int to enum', 'i := 1; e := i; RI(Ord(e));', 'type TE = (e0, e1); var e: TE; i: Integer;'),
    A('big enum plus', 'e := x200; f := e + 1; RI(Ord(f)); f := e - 1; RI(Ord(f)); RB(e > f); RB(e = x200); RI(Ord(High(TE)));', f'type TE = ({BIG}); var e, f: TE;'),
    A('Succ Pred enum', 'e := e1; RI(Ord(Succ(e))); RI(Ord(Pred(e)));', 'type TE = (e0, e1, e2); var e: TE;'),
    A('Low High enum', 'RI(Ord(Low(TE))); RI(Ord(High(TE)));', 'type TE = (e0, e1, e2);'),
    A('case enum', "e := e1; case e of e0: RN('0'); e1: RN('1'); else RN('x'); end;", 'type TE = (e0, e1); var e: TE;'),
    A('record equal', 'a.x := 1; b.x := 1; RB(a = b);', 'type TR = record x: Integer; end; var a, b: TR;'),
    A('array equal', 'SetLength(a, 1); b := a; RB(a = b); RB(a <> b);', 'type TA = array of Integer; var a, b: TA;'),
    A('array nil', 'RB(a = nil); SetLength(a, 1); RB(a = nil); a := nil; RI(Length(a));', 'type TA = array of Integer; var a: TA;'),
    A('array other', 'SetLength(a, 1); a[0] := 7; b := a; RI(b[0]);', 'type TA = array of Integer; TB = array of Integer; var a: TA; b: TB;'),
    A('array of other element', 'SetLength(a, 1); b := a;', 'var a: array of Integer; b: array of Int64;'),
    A('static to dynamic', 's[0] := 1; s[1] := 2; d := s; RI(Length(d)); RI(d[1]);', 'var s: array[0..1] of Integer; d: array of Integer;'),
    A('dynamic to static', 'SetLength(d, 2); s := d; RI(s[0]);', 'var s: array[0..1] of Integer; d: array of Integer;'),
    A('static other size', 't[0] := 1; s := t;', 'var s: array[0..1] of Integer; t: array[0..2] of Integer;'),
    A('static same shape', 't[0] := 7; t[1] := 8; s := t; RI(s[1]); t[1] := 9; RI(s[1]);', 'type TS = array[0..1] of Integer; var s, t: TS;'),
    A('record other', 'a.x := 1; b := a;', 'type TR = record x: Integer; end; TQ = record x: Integer; end; var a: TR; b: TQ;'),
    A('record copy deep', "a.s := 'x'; SetLength(a.v, 1); a.v[0] := 3; b := a; a.s := 'y'; a.v[0] := 4; RS(b.s); RI(b.v[0]);", 'type TR = record s: string; v: array of Integer; end; var a, b: TR;'),
    A('pointer nil', 'p := nil; RB(p = nil); RB(p <> nil); RB(nil = p);', 'var p: Pointer;'),
    A('pointer to int', 'p := nil; i := Integer(p); RI(i);', 'var p: Pointer; i: Integer;'),
    A('pointer from int', 'i := 0; p := Pointer(i); RB(p = nil);', 'var p: Pointer; i: Integer;'),
    A('pointer assign int', 'i := 0; p := i; RB(p = nil);', 'var p: Pointer; i: Integer;'),
    A('pointer plus', 'p := nil; q := p + 1;', 'var p, q: Pointer;'),
    A('nil to string', 's := nil; RS(s);', 'var s: string;'),
    A('nil to int', 'i := nil; RI(i);', 'var i: Integer;'),
    A('nil to record', 'r := nil;', 'type TR = record x: Integer; end; var r: TR;'),
    A('string = nil', "s := ''; RB(s = nil);", 'var s: string;'),
    A('Pchar = nil', "s := ''; RB(s = nil);", 'var s: PChar;'),
    A('nil = nil', 'RB(nil = nil);'),
    # a procedure type: local procedures do not go into a variable in Delphi, so these are the script's
    S('proc copy', "p := @Foo; q := p; q(); RB(p = q); RB(p = nil); q := nil; RB(q = nil); RB(p = q); RB(p <> q);", "type TP = procedure; procedure Foo; begin RN('foo'); end; var p, q: TP;", want='foo,T,F,T,F,T'),
    S('proc nil call', 'p := nil; p();', 'type TP = procedure; var p: TP;'),
    S('proc to int', 'p := @Foo; i := Cardinal(p); RB(i <> 0);', "type TP = procedure; procedure Foo; begin end; var p: TP; i: Cardinal;", guard='!CPUX64'),
    S('proc from int', 'p := @Foo; i := Cardinal(p); q := TP(i); q();', "type TP = procedure; procedure Foo; begin RN('foo'); end; var p, q: TP; i: Cardinal;", guard='!CPUX64'),
    S('proc as param', 'R(@Foo);', "type TP = procedure; procedure Foo; begin RN('foo'); end; procedure R(x: TP); begin x(); end;", want='foo'),
    S('proc var param', 'p := nil; R(p); p();', "type TP = procedure; procedure Foo; begin RN('foo'); end; procedure R(var x: TP); begin x := @Foo; end; var p: TP;", want='foo'),
    S('proc compare other', 'p := @Foo; q := @Bar; RB(p = q); RB(p <> q);', "type TP = procedure; procedure Foo; begin end; procedure Bar; begin end; var p, q: TP;", want='F,T'),
    # Inc, Dec, Include: what the compiler takes and the run time does
    A('Inc Double', 'd := 1.5; Inc(d); RF(d);', 'var d: Double;'),
    A('Dec Double', 'd := 1.5; Dec(d); RF(d);', 'var d: Double;'),
    A('Inc string', "s := 'a'; Inc(s);", 'var s: string;'),
    A('Dec string', "s := 'a'; Dec(s);", 'var s: string;'),
    A('Inc enum', 'e := e0; Inc(e); RI(Ord(e)); Dec(e); RI(Ord(e));', 'type TE = (e0, e1); var e: TE;'),
    A('Inc Boolean', 'b := False; Inc(b); RB(b);', 'var b: Boolean;'),
    A('Inc var param', 'i := 1; P(i); RI(i);', 'procedure P(var x: Integer); begin Inc(x); end; var i: Integer;'),
    A('Inc field', 'r.x := 1; Inc(r.x); RI(r.x);', 'type TR = record x: Integer; end; var r: TR;'),
    A('Inc element', 'SetLength(d, 1); Inc(d[0]); RI(d[0]);', 'var d: array of Integer;'),
    A('Inc literal', 'Inc(1);'),
    A('Include ShortInt', 'a := []; b := 3; Include(a, b); RB(3 in a); Exclude(a, b); RB(3 in a);', 'var a: set of Byte; b: ShortInt;'),
    A('Include Integer', 'a := []; b := 3; Include(a, b); RB(3 in a); Exclude(a, b); RB(3 in a);', 'var a: set of Byte; b: Integer;'),
    A('Include AnsiChar', "a := []; c := 'x'; Include(a, c); RB('x' in a); Exclude(a, c); RB('x' in a);", 'var a: set of AnsiChar; c: AnsiChar;'),
    A('Include Char', "a := []; c := 'x'; Include(a, c); RB('x' in a); Exclude(a, c); RB('x' in a);", 'var a: set of AnsiChar; c: Char;'),
    A('Include char literal', "a := []; Include(a, 'x'); RB('x' in a); Exclude(a, 'x'); RB('x' in a);", 'var a: set of AnsiChar;'),
    S('Include past', 'a := []; b := 200; Include(a, b);', 'type TE = (e0, e1); var a: set of TE; b: Byte;'),
    S('Exclude past', 'a := []; b := 200; Exclude(a, b);', 'type TE = (e0, e1); var a: set of TE; b: Byte;'),
    S('Include negative', 'a := []; b := -1; Include(a, b);', 'var a: set of Byte; b: ShortInt;'),
    S('Exclude negative', 'a := []; b := -1; Exclude(a, b);', 'var a: set of Byte; b: ShortInt;'),
]
apply_known(SECTION, TESTS)
