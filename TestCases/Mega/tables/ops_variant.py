"""A Variant in every operator and in assignments both ways, Null and Unassigned too. A failure is caught in the statements themselves, so Delphi judges it as well."""
from megagen import A, S
from ops_types import INTS, REALS, NUMS, BOOLS, CHARS, STRS, PCHARS, TEXTS, RV_DECL, LO, HI, MID, rep, huge, apply_known

SECTION = 'ops_variant'
OPS = ['+', '-', '*', '/', 'div', 'mod', 'and', 'or', 'xor', 'shl', 'shr']
COMPARE = ['=', '<>', '<', '<=', '>', '>=']
# what a Variant can hold: name, its value's expression
HOLDS = [('int', 'Integer(7)'), ('neg', 'Integer(-3)'), ('real', 'Double(2.5)'), ('str', "'12'"), ('text', "'abc'"), ('bool', 'True'), ('null', 'Null'), ('empty', 'Unassigned'), ('big', 'Int64(5000000000)')]

TESTS = []
DECL = RV_DECL + ' var a, b: Variant;'
for ln, lv in HOLDS:
    for rn, rv in HOLDS:
        for op in OPS:
            if rn == 'empty' and (op == '/' or ln == 'real' and op == 'div'):
                continue  # a real by 0: the host's exception mask decides, see ops_float (Delphi up to 10.3 raises, 12.3 gives INF)
            TESTS.append(A(f'vv {ln} {op} {rn}', f"a := {lv}; b := {rv}; try RV(a {op} b); except RN('err'); end;", DECL))
        for op in COMPARE:
            TESTS.append(A(f'vv {ln} {op} {rn}', f"a := {lv}; b := {rv}; try RB(a {op} b); except RN('err'); end;", DECL))
for n, v in HOLDS:
    TESTS.append(A(f'minus {n}', f"a := {v}; try RV(-a); except RN('err'); end;", DECL))
    TESTS.append(A(f'not {n}', f"a := {v}; try RV(not a); except RN('err'); end;", DECL))
    TESTS.append(A(f'copy {n}', f"a := {v}; b := a; RV(b); a := 1; RV(b);", DECL))
    TESTS.append(A(f'param {n}', f"a := {v}; P(a);", RV_DECL + ' procedure P(x: Variant); begin RV(x); end; var a: Variant;'))
    TESTS.append(A(f'const param {n}', f"a := {v}; P(a);", RV_DECL + ' procedure P(const x: Variant); begin RV(x); end; var a: Variant;'))
    TESTS.append(A(f'var param {n}', f"a := {v}; P(a); RV(a);", RV_DECL + ' procedure P(var x: Variant); begin RV(x); x := 9; end; var a: Variant;'))
    TESTS.append(A(f'result {n}', f"RV(F);", RV_DECL + f' function F: Variant; begin Result := {v}; end;'))
    TESTS.append(A(f'VarIsNull {n}', f"a := {v}; RB(VarIsNull(a)); RB(VarIsEmpty(a));", 'var a: Variant;'))
    TESTS.append(A(f'if {n}', f"a := {v}; try if a then RN('yes') else RN('no'); except RN('err'); end;", 'var a: Variant;'))
    # into each type, the failure caught
    for t in NUMS + BOOLS + STRS + CHARS + PCHARS:
        TESTS.append(A(f'{n} to {t}', f"a := {v}; try d := a; {rep(t, 'd')} except RN('err'); end;", f'var a: Variant; d: {t};'))

# each type with a Variant on either side of each operator
for t in NUMS + BOOLS + TEXTS:
    if t in INTS:
        val = MID[t]
    elif t in REALS:
        val = '2.5'
    elif t in BOOLS:
        val = 'True'
    elif t in CHARS:
        val = "'7'"
    else:
        val = "'12'"
    decl = RV_DECL + f' var x: {t}; a: Variant;'
    for op in OPS:
        TESTS.append(A(f'{t} {op} var', f"x := {val}; a := 3; try RV(x {op} a); except RN('err'); end;", decl))
        TESTS.append(A(f'var {op} {t}', f"x := {val}; a := 3; try RV(a {op} x); except RN('err'); end;", decl))
        TESTS.append(A(f'{t} {op} var text', f"x := {val}; a := 'q'; try RV(x {op} a); except RN('err'); end;", decl))
    for op in COMPARE:
        # by intent: Delphi orders a P-char and a Variant as pointers, the Variant through a temporary string, so its answer
        # follows the addresses and turns with the layout of the program (measured on 13.2 Win64); the script compares the
        # texts. Delphi is no judge there: the engine's value is pinned
        kind = S if t in PCHARS and op not in ('=', '<>') else A
        TESTS.append(kind(f'{t} {op} var', f"x := {val}; a := 3; try RB(x {op} a); except RN('err'); end;", decl))
        TESTS.append(kind(f'var {op} {t}', f"x := {val}; a := 3; try RB(a {op} x); except RN('err'); end;", decl))
        TESTS.append(A(f'{t} {op} var null', f"x := {val}; a := Null; try RB(x {op} a); except RN('err'); end;", decl))
    # into a Variant, what it holds then, from a variable and from a constant
    TESTS.append(A(f'{t} to var', f'x := {val}; a := x; RV(a);', decl))
    TESTS.append(A(f'const {t} to var', f'a := {t}({val}); RV(a);', RV_DECL + ' var a: Variant;'))
    # the sum of a variable and a Variant into each width
    TESTS.append(A(f'{t} + var into', f"x := {val}; a := 3; try d := x + a; RF(d); except RN('err'); end;", f'var x: {t}; a: Variant; d: Double;'))
for t in NUMS:
    for v in (LO[t], HI[t]):
        TESTS.append(A(f'limit {t} {v} to var', f'x := {v}; a := x; RV(a); y := a; {rep(t, "y")}', RV_DECL + f' var x, y: {t}; a: Variant;', guard=huge(v)))
TESTS += [
    A('text from var', "a := 'abc'; s := a; RS(s); RI(Length(s));", 'var a: Variant; s: string;'),
    A('wide text from var', "a := 'abc'; s := a; RW(s);", 'var a: Variant; s: WideString;'),
    A('ansi text from var', "a := 'abc'; s := a; RA(s);", 'var a: Variant; s: AnsiString;'),
    A('text index', "a := 'abc'; s := a; RI(Ord(s[2]));", 'var a: Variant; s: string;'),
    A('concat', "a := 'ab'; a := a + 'c'; RS(a); a := 'x1'; try a := a + 1; RS(a); except RN('err'); end;", 'var a: Variant;'),
    A('concat left', "a := 'ab'; a := 'c' + a; RS(a);", 'var a: Variant;'),
    A('sum grows', 'a := Integer(2147483647); a := a + 1; RI(a);', 'var a: Variant;'),
    A('Boolean from Variant', 'a := 256; b := a; RB(b); a := 1; b := a; RB(b); a := True; b := a; RB(b); RB(not b); a := 0; b := a; RB(b);', 'var a: Variant; b: Boolean;'),
    A('if Variant 256', "a := 256; if a then RN('y') else RN('n');", 'var a: Variant;'),
    A('if Variant real', "a := Double(0.5); if a then RN('y') else RN('n');", 'var a: Variant;'),
    A('if Variant true', "a := True; if a then RN('y') else RN('n'); a := False; if a then RN('y') else RN('n');", 'var a: Variant;'),
    A('while Variant', "a := Integer(2); while a > 0 do begin RI(a); a := a - 1; end;", 'var a: Variant;'),
    A('not Variant Boolean', "a := True; b := not a; RB(b); a := False; b := not a; RB(b);", 'var a: Variant; b: Boolean;'),
    A('Variant in array', 'SetLength(d, 2); d[0] := 1; d[1] := \'x\'; RV(d[0]); RV(d[1]);', RV_DECL + ' var d: array of Variant;'),
    A('Variant in record', "r.v := 1; RV(r.v); r.v := 'x'; RV(r.v); r.v := Null; RV(r.v);", RV_DECL + ' type T = record v: Variant; end; var r: T;'),
    A('Null compare', 'a := Null; RB(a = Null); RB(a <> Null); RB(VarIsNull(a));', 'var a: Variant;'),
    A('Unassigned compare', 'a := Unassigned; RB(a = Unassigned); RB(VarIsEmpty(a));', 'var a: Variant;'),
    A('default', 'RI(VarType(a)); RB(VarIsEmpty(a));', 'var a: Variant;'),
    A('VarType ints', 'a := Byte(1); RI(VarType(a)); a := ShortInt(1); RI(VarType(a)); a := Word(1); RI(VarType(a)); a := SmallInt(1); RI(VarType(a)); a := Cardinal(1); RI(VarType(a)); a := Integer(1); RI(VarType(a)); a := Int64(1); RI(VarType(a));', 'var a: Variant;'),
    A('VarType reals', 'a := Single(1.5); RI(VarType(a)); a := Double(1.5); RI(VarType(a)); a := Currency(1.5); RI(VarType(a));', 'var a: Variant;'),
    A('VarType bool', 'a := True; RI(VarType(a)); a := False; RI(VarType(a));', 'var a: Variant;'),
    A('in set', "a := 1; RB(a in [1, 2]);", 'var a: Variant;'),
    A('Variant as index', 'SetLength(d, 2); a := 1; d[a] := 5; RI(d[1]); RI(d[a]);', 'var a: Variant; d: array of Integer;'),
    A('Variant as string index', "s := 'abc'; a := 2; RI(Ord(s[a]));", 'var a: Variant; s: string;'),
    A('Variant array assign', "try d := a; RN('fine'); except RN('err'); end;", 'var a: Variant; d: array of Integer;'),
    A('array to Variant', "SetLength(d, 2); d[0] := 3; d[1] := 4; a := d; try RI(VarArrayHighBound(a, 1)); RI(a[1]); except RN('err'); end;", 'var a: Variant; d: array of Integer;'),
    A('record from Variant', "try r := a; RN('fine'); except RN('err'); end;", 'type T = record v: Integer; end; var a: Variant; r: T;'),
    A('Variant from record', "try a := r; RN('fine'); except RN('err'); end;", 'type T = record v: Integer; end; var a: Variant; r: T;'),
    A('enum to Variant', 'x := e1; a := x; RI(a);', 'type TE = (e0, e1); var x: TE; a: Variant;'),
    A('Variant to enum', 'a := 1; x := a; RI(Ord(x));', 'type TE = (e0, e1); var x: TE; a: Variant;'),
    A('set to Variant', "x := [e1]; try a := x; RI(VarType(a)); except RN('err'); end;", 'type TE = (e0, e1); TS = set of TE; var x: TS; a: Variant;'),
    A('Variant to set', "a := 1; try x := a; RB(e0 in x); except RN('err'); end;", 'type TE = (e0, e1); TS = set of TE; var x: TS; a: Variant;'),
    S('uncaught text to int', "a := 'abc'; i := a;", 'var a: Variant; i: Integer;', want='?'),
    S('uncaught null to int', 'a := Null; i := a;', 'var a: Variant; i: Integer;', want='?'),
    S('uncaught null plus text', "a := 'x'; a := a * 2;", 'var a: Variant;', want='?'),
    S('uncaught minus text', "a := 'x'; a := -a;", 'var a: Variant;', want='?'),
    S('uncaught not text', "a := 'x'; a := not a;", 'var a: Variant;', want='?'),
    S('uncaught compare text', "a := 'x'; RB(a > 1);", 'var a: Variant;', want='?'),
    S('uncaught if text', "a := 'x'; if a then RN('y');", 'var a: Variant;', want='?'),
]
apply_known(SECTION, TESTS)
# the engine divides a Variant with the host's Variant RTL, and Free Pascal's answers otherwise
FPC_RTL = {
    'vv int / bool': 'a Boolean divisor raises', 'vv neg / bool': 'a Boolean divisor raises', 'vv str / bool': 'a Boolean divisor raises',
    'vv bool / bool': 'a Boolean divisor raises', 'vv bool / str': 'a Boolean dividend raises',
    'vv real div big': 'the real is narrowed to an Int64 without the range check',
    'var / Cardinal': 'VarToStr writes 0.00003 for 3E-5', 'var / Integer': 'VarToStr writes 0.00003 for 3E-5',
    'var / NativeInt': 'VarToStr writes 0.00003 for 3E-5',
}
for t in TESTS:
    if t.name in FPC_RTL:
        t.known = "Free Pascal's Variant RTL: " + FPC_RTL[t.name]
        t.known_if = 'FPC'
    elif t.name == 'Currency div var':
        t.known = "Free Pascal's Variant RTL on Win64 rounds the Currency 2.5 to 3 for div, the x87 to 2"
        t.known_if = 'defined(FPC) and defined(CPUX64) and defined(MSWINDOWS)'
