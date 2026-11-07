"""Assignment of each type to each type, and every place a value can be read from or written to."""
from megagen import A, S
from ops_types import INTS, REALS, BOOLS, CHARS, STRS, PCHARS, ALL, OTHERS, NUMS, LO, HI, MID, RV_DECL, rep, types_decl, huge, apply_known

SECTION = 'ops_assign'
SCALARS = NUMS + BOOLS + CHARS + STRS + PCHARS + ['Variant']


def fill(t, name='a'):
    """Statement groups that give variable name of type t a value each."""
    if t in INTS:
        vals = [LO[t], HI[t], MID[t]]
        if t not in ('ShortInt',):
            vals.append('65')
        return [f'{name} := {v};' for v in vals]
    if t in REALS:
        return [f'{name} := {v};' for v in ('1.5', '-2.25', '65', '0')]
    if t in BOOLS:
        return [f'{name} := True;', f'{name} := False;']
    if t in CHARS:
        return [f"{name} := 'A';", f'{name} := #122;']
    if t in STRS or t in PCHARS:
        return [f"{name} := 'Ab';", f"{name} := '12';", f"{name} := 'Z';"]
    if t == 'Variant':
        return [f'{name} := 65;', f'{name} := 1.5;', f"{name} := '12';", f'{name} := True;']
    if t == 'TE':
        return [f'{name} := e1;', f'{name} := e2;']
    if t == 'TS':
        return [f'{name} := [e0, e2];', f'{name} := [];']
    if t == 'Pointer':
        return [f'{name} := nil;']
    if t == 'TR':
        return [f"{name}.x := 5; {name}.s := 'q';"]
    if t == 'TA':
        return [f'SetLength({name}, 2); {name}[0] := 65; {name}[1] := 66;']
    if t == 'TSA':
        return [f'{name}[0] := 65; {name}[1] := 66;']
    raise ValueError(t)


def gflags(st):
    return huge(HI[st]) if st in INTS else None


TESTS = []
for st in ALL:
    for dt in ALL:
        decl = types_decl(st, dt)
        if dt == 'Variant':
            decl += RV_DECL + ' '
        decl += f'var a: {st}; b: {dt};'
        vals = fill(st)
        if st == 'Variant' and dt == 'TE':
            vals = ['a := 1;', 'a := 2;']  # past an enumeration's range there is no telling
        if st in ('Int64', 'UInt64') and dt == 'Currency':
            vals = vals[2:]  # past Currency's range: it depends on the host's exception mask, see ops_float
        body = ' '.join(f'{f} b := a; {rep(dt, "b")}' for f in vals)
        if 'Variant' in (st, dt) and (st in OTHERS and dt in OTHERS):
            body = f"try {body} except RN('err'); end;"
        TESTS.append(A(f'var {st} to {dt}', body, decl, guard=gflags(st)))

# a by-reference destination and a const source: the same conversions through the stack's pointers
for st in SCALARS:
    for dt in SCALARS:
        if not (st in ('Byte', 'Int64', 'Double', 'Char', 'string', 'WideString', 'Variant') or dt in ('Byte', 'Int64', 'Double', 'Char', 'string', 'WideString', 'Variant')):
            continue
        decl = RV_DECL + ' ' if dt == 'Variant' else ''
        decl += f'procedure P(var d: {dt}; const s: {st}); begin d := s; end; var a: {st}; b: {dt};'
        body = ' '.join(f'{f} P(b, a); {rep(dt, "b")}' for f in (fill(st)[2:] if st in ('Int64', 'UInt64') and dt == 'Currency' else fill(st)))
        TESTS.append(A(f'byref {st} to {dt}', body, decl, guard=gflags(st)))

# a by-value parameter and a function's result
for st in SCALARS:
    for dt in SCALARS:
        if st not in ('Integer', 'Double', 'string', 'Variant') and dt not in ('Integer', 'Double', 'string', 'Variant'):
            continue
        decl = RV_DECL + ' ' if dt == 'Variant' else ''
        decl += f'function F(s: {st}): {dt}; begin Result := s; end; var a: {st};'
        body = ' '.join(f'{f} {rep(dt, "F(a)")}' for f in (fill(st)[2:] if st in ('Int64', 'UInt64') and dt == 'Currency' else fill(st)))
        TESTS.append(A(f'param {st} to {dt}', body, decl, guard=gflags(st)))

# the places: a record's field, an array's element by a constant and by each integer type, nested, through var
RECT = 'type TI = record a: Integer; b: string; c: Double; end; TO = record i: TI; q: Byte; end;'
TESTS += [
    A('place global', 'a := 5; RI(a);', 'var a: Integer;'),
    A('place field', "r.a := 5; r.b := 'x'; r.c := 1.5; RI(r.a); RS(r.b); RF(r.c);", RECT + ' var r: TI;'),
    A('place field of field', "o.i.a := 5; o.i.b := 'x'; o.q := 200; RI(o.i.a); RS(o.i.b); RI(o.q);", RECT + ' var o: TO;'),
    A('place copy record', "r.a := 5; r.b := 'x'; r.c := 0.5; s := r; r.a := 6; r.b := 'y'; RI(s.a); RS(s.b); RF(s.c); RI(r.a);", RECT + ' var r, s: TI;'),
    A('place field of array', "SetLength(d, 2); d[1].a := 7; d[1].b := 'q'; RI(d[1].a); RS(d[1].b); RI(d[0].a);", RECT + ' var d: array of TI;'),
    A('place array of field', 'r.v[0] := 2; r.v[1] := 3; RI(r.v[1]); RI(r.v[0]);', 'type TF = record v: array[0..1] of Integer; end; var r: TF;'),
    A('place dyn array in field', 'SetLength(r.v, 2); r.v[1] := 3; RI(r.v[1]); RI(Length(r.v));', 'type TF = record v: array of Integer; end; var r: TF;'),
    A('place array const index', 'SetLength(d, 3); d[2] := 9; d[0] := 1; RI(d[2]); RI(d[0]); RI(d[1]);', 'var d: array of Integer;'),
    A('place static const index', 'd[2] := 9; d[0] := 1; RI(d[2]); RI(d[0]);', 'var d: array[0..2] of Integer;'),
    A('place static offset bound', 'd[5] := 9; d[7] := 1; RI(d[5]); RI(d[7]);', 'var d: array[5..7] of Integer;'),
    A('place 2d', 'SetLength(d, 2); SetLength(d[1], 2); d[1][1] := 4; RI(d[1][1]); RI(Length(d[0]));', 'var d: array of array of Integer;'),
    A('place string in array', "SetLength(d, 2); d[1] := 'x'; d[1] := d[1] + 'y'; RS(d[1]); RS(d[0]);", 'var d: array of string;'),
]
for t in INTS:
    TESTS.append(A(f'place dyn index {t}', f'SetLength(d, 3); i := 2; d[i] := 9; RI(d[i]); i := 0; d[i] := 1; RI(d[i]); RI(d[2]);', f'var d: array of Integer; i: {t};'))
    TESTS.append(A(f'place static index {t}', 'i := 2; d[i] := 9; RI(d[i]); i := 0; d[i] := 1; RI(d[i]); RI(d[2]);', f'var d: array[0..2] of Integer; i: {t};'))
    TESTS.append(A(f'place var index {t}', 'SetLength(d, 3); i := 2; P(d, i); RI(d[2]);',
                   f'type TD = array of Integer; procedure P(var x: TD; var k: {t}); begin x[k] := 9; RI(x[k]); end; var d: TD; i: {t};'))
    TESTS.append(A(f'place const index {t}', 'SetLength(d, 3); d[2] := 9; i := 2; P(d, i);',
                   f'type TD = array of Integer; procedure P(const x: TD; const k: {t}); begin RI(x[k]); end; var d: TD; i: {t};'))
TESTS += [
    A('place var field', "r.a := 1; P(r); RI(r.a); RS(r.b);", RECT + " procedure P(var x: TI); begin x.a := x.a + 4; x.b := 'y'; end; var r: TI;"),
    A('place var element', 'SetLength(d, 2); d[1] := 4; P(d[1]); RI(d[1]);', 'procedure P(var x: Integer); begin x := x + 1; end; var d: array of Integer;'),
    A('place var static element', 'd[1] := 4; P(d[1]); RI(d[1]);', 'procedure P(var x: Integer); begin x := x + 1; end; var d: array[0..1] of Integer;'),
    A('place var field arg', 'r.a := 4; P(r.a); RI(r.a);', RECT + ' procedure P(var x: Integer); begin x := x + 1; end; var r: TI;'),
    A('place var of var', 'a := 4; P(a); RI(a);', 'procedure Q(var x: Integer); begin x := x * 2; end; procedure P(var y: Integer); begin Q(y); y := y + 1; end; var a: Integer;'),
    A('place var array field', 'SetLength(d, 2); P(d); RI(d[1].a);', RECT + ' type TD = array of TI; procedure P(var x: TD); begin x[1].a := 8; end; var d: TD;'),
    A('place local', 'P;', 'procedure P; var a: Integer; s: string; begin a := 5; s := \'x\'; RI(a); RS(s); end;'),
    A('place result', 'RI(F); RS(G);', "function F: Integer; begin Result := 5; end; function G: string; begin Result := 'x'; Result := Result + 'y'; end;"),
    A('place string index var', "s := 'abc'; i := 2; RI(Ord(s[i])); s[i] := 'x'; RS(s);", 'var s: string; i: Integer;'),
    A('place string in record', "r.b := 'abc'; RI(Ord(r.b[2])); r.b[2] := 'x'; RS(r.b);", RECT + ' var r: TI;'),
]
# past the bounds: Delphi does not check with $R-, the script does
RANGE = "'Array index out of bounds (%s). Length is %s.'"
TESTS += [
    S('bounds dyn const', 'SetLength(d, 2); RI(d[2]);', 'var d: array of Integer;', want='#R:erCustomError:Array index out of bounds (2). Length is 2.'),
    S('bounds dyn var', 'SetLength(d, 2); i := 2; RI(d[i]);', 'var d: array of Integer; i: Integer;', want='#R:erCustomError:Array index out of bounds (2). Length is 2.'),
    S('bounds dyn negative', 'SetLength(d, 2); i := -1; RI(d[i]);', 'var d: array of Integer; i: Integer;', want='#R:erCustomError:Array index out of bounds (-1). Length is 2.'),
    S('bounds dyn Int64', 'SetLength(d, 2); i := 5000000000; RI(d[i]);', 'var d: array of Integer; i: Int64;', want='#R:erCustomError:Array index out of bounds (-1). Length is 2.'),
    S('bounds dyn UInt64', 'SetLength(d, 2); i := 5000000000; RI(d[i]);', 'var d: array of Integer; i: UInt64;', want='#R:erCustomError:Array index out of bounds (-1). Length is 2.'),
    S('bounds nil array', 'RI(d[0]);', 'var d: array of Integer;', want='#R:erCustomError:Array index out of bounds (0). Length is 0.'),
    S('bounds static var', 'i := 3; RI(d[i]);', 'var d: array[0..2] of Integer; i: Integer;', want='#R:erCustomError:Static array index out of bounds (3). Length is 3.'),
    S('bounds static byref index', 'i := 3; P(i);', 'var d: array[0..2] of Integer; i: Integer; procedure P(var k: Integer); begin RI(d[k]); end;', want='#R:erCustomError:Static array index out of bounds (3). Length is 3.'),
    S('bounds dyn byref Int64', 'i := -1; SetLength(d, 1); P(i);', 'var d: array of Integer; i: Int64; procedure P(var k: Int64); begin RI(d[k]); end;', want='#R:erCustomError:Array index out of bounds (-1). Length is 1.'),
]
apply_known(SECTION, TESTS)
