"""Casts over the type pairs, of a variable and of a constant, the sets and the in operator."""
from megagen import A, S
from ops_types import INTS, REALS, NUMS, BOOLS, CHARS, STRS, PCHARS, TEXTS, ALL, RV_DECL, LO, HI, MID, rep, types_decl, huge, apply_known

SECTION = 'ops_cast'
# what is cast: the value and its literal's form per type
SCALARS = NUMS + BOOLS + TEXTS + ['Variant', 'TE']


def value(t):
    if t in INTS:
        return ['65', HI[t], LO[t]] if t != 'ShortInt' else ['65', HI[t], LO[t]]
    if t in REALS:
        return ['2.5', '65']
    if t in BOOLS:
        return ['True', 'False']
    if t in CHARS:
        return ["'A'"]
    if t in STRS or t in PCHARS:
        return ["'Ab'", "'12'"]
    if t == 'Variant':
        return ['65', "'12'"]
    if t == 'TE':
        return ['e1', 'e2']
    raise ValueError(t)


WIDE_P = ('string', 'UnicodeString', 'WideString', 'PChar', 'PWideChar')
ANSI_P = ('AnsiString', 'PAnsiChar')
TESTS = []
for st in SCALARS:
    for dt in SCALARS:
        decl = types_decl(st, dt)
        if dt == 'Variant':
            decl += RV_DECL + ' '
        vals = value(st)
        if st in INTS and dt in ('TE', 'Currency'):
            vals = ['1', '2']  # past an enumeration's or a Currency's range there is no telling
        g = huge(*vals)
        body = ' '.join(f'a := {v}; {rep(dt, f"{dt}(a)")}' for v in vals)
        # a P-char of another width: Delphi takes the pointer as it is, here the text is converted
        other = (st in WIDE_P and dt == 'PAnsiChar') or (st in ANSI_P and dt in ('PChar', 'PWideChar'))
        TESTS.append((S if other else A)(f'var {st} as {dt}', body, decl + f'var a: {st};', guard=g))
        for i, v in enumerate(vals if st in INTS else vals[:1]):
            if st == 'Variant':
                break
            TESTS.append(A(f'const{i} {st} as {dt}', rep(dt, f'{dt}({st}({v}))'), decl, guard=huge(v)))
        if st in ('Integer', 'Double', 'Boolean', 'Char', 'string'):
            TESTS.append(A(f'lit {vals[0]} as {dt}', rep(dt, f'{dt}({vals[0]})'), decl))
# a cast's value in an expression and as the target of an assignment
TESTS += [
    A('cast in sum', 'a := 200; RI(Byte(a) + Byte(a)); RI(ShortInt(a) + 1); RI(Word(a) * Word(a));', 'var a: Integer;'),
    A('cast narrow', 'a := 300; RI(Byte(a)); RI(ShortInt(a)); a := 70000; RI(Word(a)); RI(SmallInt(a));', 'var a: Integer;'),
    A('cast widen', 'a := -1; RI(Int64(a)); RU(UInt64(a)); RI(Cardinal(a));', 'var a: Integer;'),
    A('cast nested', 'a := 300; RI(Integer(Byte(a))); RI(Word(Byte(a))); RI(Byte(Word(a)));', 'var a: Integer;'),
    A('cast of expr', 'a := 200; RI(Byte(a + a)); RI(Word(a * a)); RI(ShortInt(a + 100));', 'var a: Integer;'),
    A('cast const nested', 'RI(Byte(Word(300))); RI(Integer(Byte(300)));'),
    A('cast lhs', 'Byte(a) := 5; RI(a);', 'var a: Integer;'),
    A('cast string lhs', "string(a) := 'x';", 'var a: AnsiString;'),
    A('cast record', 'r.a := 1; s := TO(r); RI(s.b);', 'type TI = record a: Integer; end; TO = record b: Integer; end; var r: TI; s: TO;'),
    A('cast array', 'SetLength(a, 1); a[0] := 5; b := TB(a); RI(b[0]);', 'type TA = array of Integer; TB = array of Integer; var a: TA; b: TB;'),
    A('cast set', 'x := [e1]; y := TT(x); RB(f1 in y);', 'type TE = (e0, e1); TF = (f0, f1); TS = set of TE; TT = set of TF; var x: TS; y: TT;'),
    A('cast enum int', 'x := e1; RI(Integer(x)); x := TE(2); RI(Ord(x)); RI(Ord(TE(1)));', 'type TE = (e0, e1, e2); var x: TE;'),
    A('cast enum enum', 'x := e1; y := TF(x); RI(Ord(y));', 'type TE = (e0, e1); TF = (f0, f1); var x: TE; y: TF;'),
    A('cast pointer', 'p := nil; RI(Integer(p)); RB(Pointer(0) = nil);', 'var p: Pointer;'),
    A('cast func', 'RI(Byte(F(300)));', 'function F(x: Integer): Integer; begin Result := x; end;'),
    A('Ord all', "RI(Ord('A')); RI(Ord(True)); RI(Ord(False)); RI(Ord(5)); RI(Ord(e1));", 'type TE = (e0, e1);'),
    A('Chr', 'RI(Ord(Chr(65)));'),
    A('Boolean int', 'RB(Boolean(1)); RB(Boolean(0)); RB(Boolean(2)); RI(Ord(Boolean(2)));'),
    A('Boolean to Integer', 'RI(Integer(True)); RI(Byte(True)); RI(Integer(False));'),
    A('ByteBool normalised', 'b := ByteBool(2); RB(b); RI(Ord(b)); RI(Byte(b));', 'var b: ByteBool;'),
    A('WordBool normalised', 'b := WordBool(256); RB(b); RI(Ord(b)); RI(Word(b));', 'var b: WordBool;'),
    A('LongBool normalised', 'b := LongBool(65536); RB(b); RI(Ord(b)); RI(Integer(b));', 'var b: LongBool;'),
]

# in: a value of each type against literal sets, ranges, a set variable, through a const
for t in INTS:
    TESTS.append(A(f'in {t}', 'a := 3; RB(a in [1, 3]); RB(a in [1, 2]); RB(a in [0..5]); RB(a in [4..5]); RB(not (a in [3]));', f'var a: {t};'))
    TESTS.append(A(f'in {t} past', 'a := 100; RB(a in [99..101]); RB(a in [0, 255]);', f'var a: {t};'))
    TESTS.append(A(f'in {t} var set', 'a := 3; s := [1, 3]; RB(a in s); s := []; RB(a in s);', f'var a: {t}; s: set of Byte;'))
TESTS += [
    A('in enum', 'x := e1; RB(x in [e0, e1]); RB(x in [e2]); RB(x in [e0..e1]);', 'type TE = (e0, e1, e2); var x: TE;'),
    A('in enum var', 'x := e1; s := [e1]; RB(x in s); RB(e0 in s); s := s + [e0]; RB(e0 in s);', 'type TE = (e0, e1, e2); TS = set of TE; var x: TE; s: TS;'),
    A('in char lit', "RB('a' in ['a', 'b']); RB('c' in ['a', 'b']); RB('b' in ['a'..'c']);"),
    A('in int lit', 'RB(1 in [1, 2]); RB(3 in [1, 2]); RB(300 in [1, 2]);'),
    A('in bool', 'b := True; RB(b in [True]); RB(b in [False]);', 'var b: Boolean;'),
    A('in negative', 'a := -1; RB(a in [1, 2]);', 'var a: Integer;'),
    A('in big', 'a := 1000; RB(a in [1, 2]);', 'var a: Integer;'),
    A('in real', 'a := 1.5; RB(a in [1, 2]);', 'var a: Double;'),
    A('in string', "a := 'x'; RB(a in ['x']);", 'var a: string;'),
    A('in const set', 'RB(1 in [1..3]); RB(4 in [1..3]);'),
    A('in empty', 'a := 1; RB(a in []);', 'var a: Integer;'),
    A('in on int', 'a := 1; b := 3; RB(a in b);', 'var a, b: Integer;'),
]
# the sets: each size, each operator, with variables and with constants
for name, decl, x, y, m, om in [
    ('enum small', 'type TE = (e0, e1, e2); TS = set of TE;', '[e0, e1]', '[e1, e2]', 'e1', 'e2'),
    ('enum 16', 'type TE = (a0, a1, a2, a3, a4, a5, a6, a7, a8, a9); TS = set of TE;', '[a0, a9]', '[a9, a5]', 'a9', 'a5'),
    ('enum 40', 'type TE = (b00, b01, b02, b03, b04, b05, b06, b07, b08, b09, b10, b11, b12, b13, b14, b15, b16, b17, b18, b19, b20, b21, b22, b23, b24, b25, b26, b27, b28, b29, b30, b31, b32, b33, b34, b35, b36, b37, b38, b39); TS = set of TE;', '[b00, b39]', '[b39, b20]', 'b39', 'b20'),
    ('Byte', 'type TS = set of Byte;', '[1, 200]', '[200, 100]', '200', '100'),
    ('range', 'type TS = set of 0..15;', '[1, 15]', '[15, 7]', '15', '7'),
    ('Char', 'type TS = set of AnsiChar;', "['a', 'z']", "['z', 'm']", "'z'", "'m'"),
]:
    d = decl + ' var a, b, c: TS;'
    TESTS += [
        A(f'set {name} plus', f'a := {x}; b := {y}; c := a + b; RB({m} in c); RB({om} in c);', d),
        A(f'set {name} minus', f'a := {x}; b := {y}; c := a - b; RB({m} in c); RB({om} in c); c := b - a; RB({om} in c);', d),
        A(f'set {name} times', f'a := {x}; b := {y}; c := a * b; RB({m} in c); RB({om} in c);', d),
        A(f'set {name} compare', f'a := {x}; b := {y}; RB(a = b); RB(a <> b); RB(a <= b); RB(a >= b); b := a; RB(a = b); RB(a <> b); RB(a <= b); RB(a >= b);', d),
        A(f'set {name} order', f'a := {x}; b := {y}; RB(a < b);', d),
        A(f'set {name} order2', f'a := {x}; b := {y}; RB(a > b);', d),
        A(f'set {name} const', f'c := {x} + {y}; RB({m} in c); c := {x} - {y}; RB({m} in c); c := {x} * {y}; RB({m} in c);', d),
        A(f'set {name} const compare', f'a := {x}; RB(a = {x}); RB({x} = a); RB(a <> {y}); RB(a <= {x} + {y}); RB({x} >= a);', d),
        A(f'set {name} const const', f'RB({x} = {x}); RB({x} <> {y}); RB({x} <= {x}); RB({x} >= {y});', decl),
        A(f'set {name} empty', f'a := []; RB(a = []); RB([] = a); RB({m} in a); a := a + [{m}]; RB({m} in a); a := a - [{m}]; RB({m} in a); RB(a <= [{m}]);', d),
        A(f'set {name} self', f'a := {x}; a := a + a; RB({m} in a); a := a - a; RB({m} in a); a := {x}; a := a * a; RB({m} in a);', d),
        A(f'set {name} var elem', f'e := {m}; a := [e]; RB({m} in a); RB(e in a);', decl + f' var a: TS; e: {"Byte" if name in ("Byte",) else "Integer" if name == "range" else "AnsiChar" if name == "Char" else "TE"};'),
        A(f'set {name} param', f'a := {x}; P(a); RB({m} in a);', decl + f' var a: TS; procedure P(var s: TS); begin RB({m} in s); s := s - [{m}]; end;'),
        A(f'set {name} const param', f'a := {x}; P(a);', decl + f' var a: TS; procedure P(const s: TS); begin RB({m} in s); end;'),
        A(f'set {name} field', f'r.s := {x}; RB({m} in r.s); r.s := r.s + {y}; RB({om} in r.s);', decl + ' type TR = record s: TS; end; var r: TR;'),
        A(f'set {name} element', f'SetLength(d, 1); d[0] := {x}; RB({m} in d[0]);', decl + ' var d: array of TS;'),
        A(f'set {name} result', f'a := F; RB({m} in a); RB({om} in F);', decl + f' var a: TS; function F: TS; begin Result := {x}; end;'),
        A(f'set {name} int op', f'a := {x}; RB(a + 1 = a);', d),
        A(f'set {name} and', f'a := {x}; b := {y}; c := a and b;', d),
    ]
TESTS += [
    A('set other type', 'a := [e1]; b := [f1]; c := a + b;', 'type TE = (e0, e1); TF = (f0, f1); TS = set of TE; TT = set of TF; var a, c: TS; b: TT;'),
    A('set other type assign', 'a := [e1]; b := a;', 'type TE = (e0, e1); TF = (f0, f1); TS = set of TE; TT = set of TF; var a: TS; b: TT;'),
    A('set other type compare', 'a := [e1]; b := [f1]; RB(a = b);', 'type TE = (e0, e1); TF = (f0, f1); TS = set of TE; TT = set of TF; var a: TS; b: TT;'),
    A('set wrong elem', 'a := [f1];', 'type TE = (e0, e1); TF = (f0, f1); TS = set of TE; var a: TS;'),
    A('set int elem to enum', 'a := [1];', 'type TE = (e0, e1); TS = set of TE; var a: TS;'),
    A('set reversed range', 'a := [e1..e0]; RB(e0 in a); RB(e1 in a);', 'type TE = (e0, e1); TS = set of TE; var a: TS;'),
    A('set past Byte', 'a := [300];', 'var a: set of Byte;'),
    A('set negative', 'a := [-1];', 'var a: set of Byte;'),
    A('set var past Byte', 'i := 300; a := [i]; RB(44 in a);', 'var a: set of Byte; i: Integer;'),
    A('set var range', 'i := 1; j := 3; a := [i..j]; RB(1 in a); RB(2 in a); RB(3 in a); RB(4 in a);', 'var a: set of Byte; i, j: Integer;'),
    A('set Include', 'a := []; Include(a, 3); RB(3 in a); Exclude(a, 3); RB(3 in a);', 'var a: set of Byte;'),
    A('set Include var', 'a := []; b := 3; Include(a, b); RB(3 in a); Exclude(a, b); RB(3 in a);', 'var a: set of Byte; b: Byte;'),
    A('set Include enum', 'a := []; Include(a, e1); RB(e1 in a); Exclude(a, e1); RB(e1 in a);', 'type TE = (e0, e1); var a: set of TE;'),
    A('set to int', 'a := [1]; i := a;', 'var a: set of Byte; i: Integer;'),
    A('set int cast', 'a := [0]; RI(Byte(a));', 'type TS = set of 0..7; var a: TS;'),
    A('set of boolean', 'a := [True]; RB(True in a); RB(False in a);', 'var a: set of Boolean;'),
]
apply_known(SECTION, TESTS)
