"""The opcodes of TPSExec.RunScript and the operand forms of ReadVariable, reached from scripts.

An operand is a global, a local or parameter on the stack, a pointer behind a var parameter, a constant, a field of a
record or an element of an array by a constant (form 2) or by a variable (form 3), and so on through them. Delphi judges.
What compiled code cannot reach is in sec_rtload.inc, from bytecode made by hand.
"""
from megagen import N, A, S
from rt_builtin import Twin

SECTION = 'rtops'
COMP = 'RtCompBt'
TESTS = []


def n(*a, **k):
    TESTS.append(N(*a, **k))


def s(*x, **k):
    TESTS.append(S(*x, **k))


# each type: its name, two values, its sink
TYPES = [('Byte', '200', '7', 'RI'), ('ShortInt', '-100', '7', 'RI'), ('Word', '60000', '7', 'RI'), ('SmallInt', '-30000', '7', 'RI'),
         ('Cardinal', '4000000000', '7', 'RI'), ('Integer', '-2000000000', '7', 'RI'), ('Int64', '5000000000', '7', 'RI'), ('UInt64', '6000000000', '7', 'RU'),
         ('Single', '1.5', '2.5', 'RF'), ('Double', '1.5', '2.5', 'RF'), ('Extended', '1.5', '2.5', 'RF'), ('Currency', '1.5', '2.5', 'RF'),
         ('string', "'abc'", "'de'", 'RS'), ('AnsiString', "'abc'", "'de'", 'RA'), ('WideString', "'abc'", "'de'", 'RW'),
         ('Char', "'a'", "'b'", 'RC'), ('AnsiChar', "'a'", "'b'", 'RS'), ('WideChar', "'a'", "'b'", 'RS'), ('Boolean', 'True', 'False', 'RB'), ('Variant', '5', "'x'", 'RS')]

TYPES += [('PChar', "'abc'", "'de'", 'RS'), ('PAnsiChar', "'abc'", "'de'", 'RS'), ('PWideChar', "'abc'", "'de'", 'RS')]
for t, v1, v2, sink in TYPES:
    d = f'var g, h: {t};'
    first = len(TESTS)
    # global from constant, from global
    n(f'A {t} constant into global', f'g := {v1}; {sink}(g);', d)
    n(f'A {t} global into global', f'g := {v1}; h := g; g := {v2}; {sink}(h); {sink}(g);', d)
    # local from constant, from global, to global
    n(f'A {t} into local', f'P;',
      f'procedure P;\nvar l, m: {t};\nbegin\n  l := {v1};\n  m := l;\n  {sink}(m);\nend;\n')
    n(f'A {t} parameter', f'g := {v1}; P(g);', f'var g: {t};\nprocedure P(x: {t});\nvar l: {t};\nbegin\n  l := x;\n  {sink}(l);\n  x := {v2};\n  {sink}(x);\nend;\n')
    n(f'A {t} const parameter', f'g := {v1}; P(g);', f'var g: {t};\nprocedure P(const x: {t});\nbegin\n  {sink}(x);\nend;\n')
    n(f'A {t} var parameter', f'g := {v1}; P(g); {sink}(g);', f'var g: {t};\nprocedure P(var x: {t});\nvar l: {t};\nbegin\n  l := x;\n  {sink}(l);\n  x := {v2};\nend;\n')
    n(f'A {t} var parameter passed on', f'g := {v1}; P(g); {sink}(g);',
      f'var g: {t};\nprocedure Q(var y: {t});\nbegin\n  y := {v2};\nend;\nprocedure P(var x: {t});\nbegin\n  Q(x);\nend;\n')
    n(f'A {t} function result', f'{sink}(F);', f'function F: {t};\nbegin\n  Result := {v1};\nend;\n')
    # record field
    n(f'A {t} record field', f'r.a := 1; r.f := {v1}; g := r.f; r.f := {v2}; {sink}(g); {sink}(r.f); RI(r.a);',
      f'var g: {t}; r: record a: Integer; f: {t}; end;')
    n(f'A {t} local record field', 'P;', f'procedure P;\nvar r: record a: Integer; f: {t}; end;\nbegin\n  r.a := 1;\n  r.f := {v1};\n  {sink}(r.f);\n  RI(r.a);\nend;\n')
    n(f'A {t} record whole', f'r.f := {v1}; q := r; r.f := {v2}; {sink}(q.f); {sink}(r.f);', f'type TR = record f: {t}; end;\nvar r, q: TR;')
    n(f'A {t} record var parameter', f'r.f := {v1}; P(r); {sink}(r.f);',
      f'type TR = record f: {t}; end;\nvar r: TR;\nprocedure P(var x: TR);\nbegin\n  {sink}(x.f);\n  x.f := {v2};\nend;\n')
    n(f'A {t} record value parameter', f'r.f := {v1}; P(r); {sink}(r.f);',
      f'type TR = record f: {t}; end;\nvar r: TR;\nprocedure P(x: TR);\nbegin\n  x.f := {v2};\n  {sink}(x.f);\nend;\n')
    n(f'A {t} record result', f'r := F; {sink}(r.f);', f'type TR = record f: {t}; end;\nvar r: TR;\nfunction F: TR;\nbegin\n  Result.f := {v1};\nend;\n')
    # array element, by constant and by variable
    n(f'A {t} array constant index', f'SetLength(a, 3); a[1] := {v1}; a[2] := {v2}; {sink}(a[1]); {sink}(a[2]);', f'var a: array of {t};')
    n(f'A {t} array variable index', f'SetLength(a, 3); i := 1; a[i] := {v1}; i := 2; a[i] := {v2}; {sink}(a[1]); {sink}(a[i]);', f'var a: array of {t}; i: Integer;')
    n(f'A {t} static constant index', f'a[1] := {v1}; a[2] := {v2}; {sink}(a[1]); {sink}(a[2]);', f'var a: array[0..2] of {t};')
    n(f'A {t} static variable index', f'i := 1; a[i] := {v1}; i := 2; a[i] := {v2}; {sink}(a[1]); {sink}(a[i]);', f'var a: array[0..2] of {t}; i: Integer;')
    n(f'A {t} static with offset', f'i := 6; a[i] := {v1}; a[7] := {v2}; {sink}(a[6]); {sink}(a[7]);', f'var a: array[5..7] of {t}; i: Integer;')
    n(f'A {t} local array', 'P;', f'procedure P;\nvar a: array of {t}; i: Integer;\nbegin\n  SetLength(a, 2);\n  i := 1;\n  a[i] := {v1};\n  {sink}(a[1]);\nend;\n')
    n(f'A {t} local static array', 'P;', f'procedure P;\nvar a: array[0..1] of {t}; i: Integer;\nbegin\n  i := 1;\n  a[i] := {v1};\n  {sink}(a[1]);\nend;\n')
    n(f'A {t} array element into a var parameter', f'SetLength(a, 2); a[1] := {v1}; P(a[1]); {sink}(a[1]);', f'var a: array of {t};\nprocedure P(var x: {t});\nbegin\n  {sink}(x);\n  x := {v2};\nend;\n')
    n(f'A {t} record field into a var parameter', f'r.f := {v1}; P(r.f); {sink}(r.f);', f'var r: record f: {t}; end;\nprocedure P(var x: {t});\nbegin\n  {sink}(x);\n  x := {v2};\nend;\n')
    n(f'A {t} array of record', f'SetLength(a, 2); a[1].f := {v1}; i := 1; {sink}(a[i].f);', f'type TR = record f: {t}; end;\nvar a: array of TR; i: Integer;')
    n(f'A {t} record of array', f'SetLength(r.a, 2); r.a[1] := {v1}; i := 1; {sink}(r.a[i]);', f'var r: record a: array of {t}; end; i: Integer;')
    n(f'A {t} record of static array', f'r.a[1] := {v1}; i := 1; {sink}(r.a[i]);', f'type TR = record a: array[0..1] of {t}; end;\nvar r: TR; i: Integer;')
    n(f'A {t} array of array', f'SetLength(a, 2); SetLength(a[1], 2); a[1][1] := {v1}; i := 1; {sink}(a[i][i]);', f'var a: array of array of {t}; i: Integer;')
    n(f'A {t} static of static', f'a[1][1] := {v1}; i := 1; {sink}(a[i][i]);', f'var a: array[0..1] of array[0..1] of {t}; i: Integer;')
    n(f'A {t} element of var parameter array', f'SetLength(a, 2); P(a); {sink}(a[1]);', f'type TA = array of {t};\nvar a: TA;\nprocedure P(var x: TA);\nvar i: Integer;\nbegin\n  i := 1;\n  x[i] := {v1};\n  x[0] := {v2};\nend;\n')
    n(f'A {t} element of value parameter array', f'SetLength(a, 2); a[1] := {v1}; P(a);', f'type TA = array of {t};\nvar a: TA;\nprocedure P(x: TA);\nvar i: Integer;\nbegin\n  i := 1;\n  {sink}(x[i]);\n  {sink}(x[1]);\nend;\n')
    # CopyArrayContents, each element type: an array shared and made unique, a static array and a record assigned whole
    n(f'A {t} array made unique', f'SetLength(a, 2); a[1] := {v1}; b := a; SetLength(b, 3); b[1] := {v2}; {sink}(a[1]); {sink}(b[1]);', f'var a, b: array of {t};')
    n(f'A {t} static array whole', f'a[1] := {v1}; b := a; a[1] := {v2}; {sink}(a[1]); {sink}(b[1]);', f'type TS = array[0..1] of {t};\nvar a, b: TS;')
    n(f'A {t} static array over a filled one', f'a[1] := {v1}; b[1] := {v2}; b := a; {sink}(b[1]);', f'type TS = array[0..1] of {t};\nvar a, b: TS;')
    n(f'A {t} static array onto itself', f'a[1] := {v1}; a := a; {sink}(a[1]);', f'type TS = array[0..1] of {t};\nvar a: TS;')
    n(f'A {t} record onto itself', f'r.f := {v1}; r := r; {sink}(r.f);', f'type TR = record f: {t}; end;\nvar r: TR;')
    n(f'A {t} record over a filled one', f'r.f := {v1}; q.f := {v2}; q := r; {sink}(q.f);', f'type TR = record f: {t}; end;\nvar r, q: TR;')
    n(f'A {t} array of record made unique', f'SetLength(a, 1); a[0].f := {v1}; b := a; SetLength(b, 2); b[0].f := {v2}; {sink}(a[0].f); {sink}(b[0].f);', f'type TR = record f: {t}; end;\nvar a, b: array of TR;')
    n(f'A {t} array of static made unique', f'SetLength(a, 1); a[0][1] := {v1}; b := a; SetLength(b, 2); b[0][1] := {v2}; {sink}(a[0][1]); {sink}(b[0][1]);', f'type TS = array[0..1] of {t};\nvar a, b: array of TS;')
    if t == 'string':
        for tt in list(TESTS[first:]):
            if tt.kind == 'N':
                TESTS.append(Twin(tt.name.replace('string', 'tbtString', 1), tt.body, tt.decl.replace('string', 'tbtString'), tt))
    if t == 'Char':
        for tt in list(TESTS[first:]):
            if tt.kind == 'N':
                TESTS.append(Twin(tt.name.replace('Char', 'RtbChar', 1), tt.body, tt.decl.replace('Char', 'RtbChar'), tt, guard='UNICODE'))
    if t == 'PChar':
        for tt in list(TESTS[first:]):
            if tt.kind == 'N':
                TESTS.append(Twin(tt.name.replace('PChar', 'RtbPChar', 1), tt.body, tt.decl.replace('PChar', 'RtbPChar'), tt))

# elements with a routine, a set, an array in them, which the list above leaves out
PV0 = 'type TF = function(x: Integer): Integer;\nfunction G(x: Integer): Integer;\nbegin\n  Result := x * 2;\nend;\n'
s('array of routines made unique', 'SetLength(a, 2); a[1] := @G; b := a; SetLength(b, 3); RI(b[1](4));', PV0 + 'var a, b: array of TF;\n', want='8')
s('static array of routines whole', 'a[1] := @G; b := a; RI(b[1](4));', PV0 + 'type TS = array[0..1] of TF;\nvar a, b: TS;\n', want='8')
s('record of a routine whole', 'r.f := @G; q := r; RI(q.f(4));', PV0 + 'type TR = record f: TF; end;\nvar r, q: TR;\n', want='8')
SETD = 'type TE = (e0, e1); TS = set of TE;\n'
n('array of sets made unique', 'SetLength(a, 2); a[1] := [e1]; b := a; SetLength(b, 3); RB(e1 in b[1]);', SETD + 'var a, b: array of TS;')
n('static array of sets whole', 'a[1] := [e1]; b := a; RB(e1 in b[1]);', SETD + 'type TA = array[0..1] of TS;\nvar a, b: TA;')
n('record of a set whole', 'r.f := [e1]; q := r; RB(e1 in q.f);', SETD + 'type TR = record f: TS; end;\nvar r, q: TR;')
n('static array of arrays whole', 'SetLength(a[1], 1); a[1][0] := 5; SetLength(b[1], 2); b := a; RI(b[1][0]); RI(Length(b[1]));', 'type TA = array[0..1] of array of Integer;\nvar a, b: TA;')
n('record of an array whole', 'SetLength(r.f, 1); r.f[0] := 5; SetLength(q.f, 2); q := r; RI(q.f[0]); RI(Length(q.f));', 'type TR = record f: array of Integer; end;\nvar r, q: TR;')
n('array of Variant whole', 'a[1] := 5; b[1] := 6; b := a; RS(b[1]);', 'type TA = array[0..1] of Variant;\nvar a, b: TA;')
n('array of interfaces whole', 'b := a; RB(Assigned(b[1]));', 'type TA = array[0..1] of IUnknown;\nvar a, b: TA;')
n('record of an interface whole', 'q := r; RB(Assigned(q.f));', 'type TR = record f: IUnknown; end;\nvar r, q: TR;')
n('array of interfaces made unique', 'SetLength(a, 1); b := a; SetLength(b, 2); RB(Assigned(b[0]));', 'var a, b: array of IUnknown;')
# leaving a frame with values of the statement still on the stack
n('exit from a loop in a try', "P; RN('c');", "procedure P;\nvar i: Integer;\nbegin\n  try\n    for i := 1 to 3 do\n      if i = 2 then Exit else RI(i);\n  finally\n    RN('f');\n  end;\n  RN('n');\nend;\n")
n('exit from a case in a try', "P; RN('c');", "procedure P;\nvar i: Integer;\nbegin\n  i := 1;\n  try\n    case i of\n      1: Exit;\n    end;\n  finally\n    RN('f');\n  end;\n  RN('n');\nend;\n")
n('exit from a case in a try except', "P; RN('c');", "procedure P;\nvar i: Integer;\nbegin\n  i := 1;\n  try\n    case i of\n      1: Exit;\n    end;\n  except\n    RN('x');\n  end;\n  RN('n');\nend;\n")
n('break from a case in a try', "for g := 1 to 2 do begin try case g of 1: Break; end; finally RN('f'); end; end; RN('c');", 'var g: Integer;')
n('continue from a case in a try', "for g := 1 to 2 do begin try case g of 1: Continue; end; RI(g); finally RN('f'); end; end; RN('c');", 'var g: Integer;')
n('break from a case in a try except', "for g := 1 to 2 do begin try case g of 1: Break; end; except RN('x'); end; end; RN('c');", 'var g: Integer;')
n('raise from a case in a try', "try case 1 of 1: StrToInt('x'); end; except RN('x'); end; RN('c');")

# the type of an index, form 3: as a global, a local, a var parameter
INDEX = [('Byte', 1), ('ShortInt', 1), ('Word', 1), ('SmallInt', 1), ('Cardinal', 1), ('Integer', 1), ('Int64', 1), ('UInt64', 1)]
for t, v in INDEX:
    n(f'index {t} global, dynamic', f'SetLength(a, 2); a[1] := 42; i := {v}; RI(a[i]); a[i] := 43; RI(a[1]);', f'var a: array of Integer; i: {t};')
    n(f'index {t} global, static', f'a[1] := 42; i := {v}; RI(a[i]); a[i] := 43; RI(a[1]);', f'var a: array[0..1] of Integer; i: {t};')
    n(f'index {t} local', 'P;', f'var a: array of Integer;\nprocedure P;\nvar i: {t};\nbegin\n  SetLength(a, 2);\n  a[1] := 42;\n  i := {v};\n  RI(a[i]);\nend;\n')
    n(f'index {t} value parameter', 'SetLength(a, 2); a[1] := 42; P(1);', f'var a: array of Integer;\nprocedure P(i: {t});\nbegin\n  RI(a[i]);\nend;\n')
    n(f'index {t} var parameter', 'SetLength(a, 2); a[1] := 42; j := 1; P(j);', f'var a: array of Integer; j: {t};\nprocedure P(var i: {t});\nbegin\n  RI(a[i]);\n  a[i] := 43;\n  RI(a[1]);\nend;\n')
    n(f'index {t} var parameter, static', 'a[1] := 42; j := 1; P(j);', f'var a: array[0..1] of Integer; j: {t};\nprocedure P(var i: {t});\nbegin\n  RI(a[i]);\nend;\n')
    n(f'index {t} into a record', 'SetLength(a, 2); a[1].f := 42; j := 1; P(j);', f'type TR = record f: Integer; end;\nvar a: array of TR; j: {t};\nprocedure P(var i: {t});\nbegin\n  RI(a[i].f);\nend;\n')

# CM_CA: each operator into each operand form
OPS = [('+', 7, 3), ('-', 7, 3), ('*', 7, 3), ('div', 7, 3), ('mod', 7, 3), ('shl', 7, 3), ('shr', 7, 1), ('and', 7, 3), ('or', 4, 3), ('xor', 7, 3)]
for op, x, y in OPS:
    n(f'CA {op} global, constant', f'g := {x}; g := g {op} {y}; RI(g);', 'var g: Integer;')
    n(f'CA {op} global, global', f'g := {x}; h := {y}; g := g {op} h; RI(g);', 'var g, h: Integer;')
    n(f'CA {op} local', 'P;', f'procedure P;\nvar l, m: Integer;\nbegin\n  l := {x};\n  m := {y};\n  l := l {op} m;\n  RI(l);\nend;\n')
    n(f'CA {op} var parameter', f'g := {x}; P(g); RI(g);', f'var g: Integer;\nprocedure P(var v: Integer);\nbegin\n  v := v {op} {y};\nend;\n')
    n(f'CA {op} array element', f'SetLength(a, 2); i := 1; a[i] := {x}; a[i] := a[i] {op} {y}; RI(a[1]);', 'var a: array of Integer; i: Integer;')
    n(f'CA {op} record field', f'r.f := {x}; r.f := r.f {op} {y}; RI(r.f);', 'var r: record f: Integer; end;')
    n(f'CA {op} right side a function', f'g := {x}; g := g {op} F; RI(g);', f'var g: Integer;\nfunction F: Integer;\nbegin\n  Result := {y};\nend;\n')
n('CA string + constant', "s := 'a'; s := s + 'b'; RS(s);", 'var s: string;')
n('CA string + Char', "s := 'a'; c := 'b'; s := s + c; RS(s);", 'var s: string; c: Char;')
n('CA string element', "SetLength(a, 2); a[1] := 'x'; a[1] := a[1] + 'y'; RS(a[1]);", 'var a: array of string;')
n('CA float', 'd := 1.5; d := d * 2; RF(d);', 'var d: Double;')
n('CA float /', 'd := 3; d := d / 2; RF(d);', 'var d: Double;')
n('CA Variant', 'v := 1; v := v + 2; RS(v);', 'var v: Variant;')
n('CA set union', 'x := [1]; x := x + [2]; RB(2 in x);', 'var x: set of Byte;')
n('CA set difference', 'x := [1, 2]; x := x - [2]; RB(2 in x); RB(1 in x);', 'var x: set of Byte;')
n('CA set intersection', 'x := [1, 2]; x := x * [2]; RB(2 in x); RB(1 in x);', 'var x: set of Byte;')

# CM_CO: each comparison, from each operand form
for op, nm in [('=', 'eq'), ('<>', 'ne'), ('<', 'lt'), ('<=', 'le'), ('>', 'gt'), ('>=', 'ge')]:
    n(f'CO {nm} global, constant', f'g := 2; b := g {op} 2; RB(b); b := g {op} 3; RB(b); b := g {op} 1; RB(b);', 'var g: Integer; b: Boolean;')
    n(f'CO {nm} into a local', 'P;', f'procedure P;\nvar l: Integer; b: Boolean;\nbegin\n  l := 2;\n  b := l {op} 3;\n  RB(b);\nend;\n')
    n(f'CO {nm} into a record field', f'g := 2; r.b := g {op} 3; RB(r.b);', 'var g: Integer; r: record b: Boolean; end;')
    n(f'CO {nm} into an array element', f'g := 2; SetLength(a, 1); a[0] := g {op} 3; RB(a[0]);', 'var g: Integer; a: array of Boolean;')
    n(f'CO {nm} into a var parameter', 'P(b); RB(b);', f'var b: Boolean;\nprocedure P(var r: Boolean);\nvar g: Integer;\nbegin\n  g := 2;\n  r := g {op} 3;\nend;\n')
    n(f'CO {nm} strings', f"x := 'a'; y := 'b'; RB(x {op} y); RB(x {op} 'a');", 'var x, y: string;')
    n(f'CO {nm} floats', f'x := 1.5; y := 2.5; RB(x {op} y); RB(x {op} 1.5);', 'var x, y: Double;')
    n(f'CO {nm} array elements', f'SetLength(a, 2); a[0] := 1; a[1] := 2; i := 1; RB(a[i] {op} a[0]);', 'var a: array of Integer; i: Integer;')
n('CO in', 'x := [1, 2]; i := 2; RB(i in x); i := 3; RB(i in x);', 'var x: set of Byte; i: Byte;')
n('CO in constant set', 'i := 2; RB(i in [1, 2]); i := 3; RB(i in [1, 2]);', 'var i: Byte;')

# Cm_C, the stack: parameters and results of each kind, nesting, recursion
n('C recursion', 'RI(F(10));', 'function F(x: Integer): Integer;\nbegin\n  if x = 0 then Result := 0 else Result := x + F(x - 1);\nend;\n')
n('C deep recursion', 'RI(F(10000));', 'function F(x: Integer): Integer;\nbegin\n  if x = 0 then Result := 0 else Result := 1 + F(x - 1);\nend;\n')
n('C mutual recursion', 'RI(A(9));', 'function B(x: Integer): Integer; forward;\nfunction A(x: Integer): Integer;\nbegin\n  if x = 0 then Result := 0 else Result := B(x - 1) + 1;\nend;\nfunction B(x: Integer): Integer;\nbegin\n  if x = 0 then Result := 0 else Result := A(x - 1) + 2;\nend;\n')
n('C string through levels', "RS(F('a', 3));", "function F(s: string; x: Integer): string;\nbegin\n  if x = 0 then Result := s else Result := F(s + 'b', x - 1) + 'c';\nend;\n")
n('C many parameters', 'RI(F(1, 2, 3, 4, 5, 6, 7, 8));', 'function F(a, b, c, d, e, f2, g, h: Integer): Integer;\nbegin\n  Result := a + 2 * b + 3 * c + 4 * d + 5 * e + 6 * f2 + 7 * g + 8 * h;\nend;\n')
n('C mixed parameters', "P(1, 'a', 2.5, True);", "procedure P(a: Integer; b: string; c: Double; d: Boolean);\nbegin\n  RI(a); RS(b); RF(c); RB(d);\nend;\n")
n('C big value parameter', 'x[3] := 7; P(x); RI(x[3]);', 'type TA = array[0..999] of Integer;\nvar x: TA;\nprocedure P(y: TA);\nbegin\n  RI(y[3]);\n  y[3] := 8;\n  RI(y[3]);\nend;\n')
n('C big local', 'P;', 'procedure P;\nvar a: array[0..9999] of Integer; i: Integer;\nbegin\n  for i := 0 to 9999 do a[i] := i;\n  RI(a[9999]);\nend;\n')
n('C exit keeps the result', 'RI(F);', 'function F: Integer;\nbegin\n  Result := 1;\n  Exit;\n  Result := 2;\nend;\n')
n('C discard a result', 'F; RI(1);', 'function F: Integer;\nbegin\n  Result := 5;\nend;\n')
n('C discard a string result', "F; RI(1);", "function F: string;\nbegin\n  Result := 'a';\nend;\n")

# Cm_CV: a procedural variable with each parameter kind
TESTS.append(A('function result by name', 'RI(F);', 'function F: Integer;\nbegin\n  F := 1;\nend;\n'))
PV = 'type TF = function(x: Integer): Integer;\nvar p: TF;\nfunction G(x: Integer): Integer;\nbegin\n  Result := x * 2;\nend;\n'
s('CV global', 'p := @G; RI(p(21));', PV, want='42')
s('CV local', 'P2;', PV + 'procedure P2;\nvar q: TF;\nbegin\n  q := @G;\n  RI(q(21));\nend;\n', want='42')
s('CV array element', 'SetLength(a, 2); a[1] := @G; i := 1; RI(a[i](21));', PV + 'var a: array of TF; i: Integer;\n', want='42')
s('CV record field', 'r.f := @G; RI(r.f(21));', PV + 'var r: record f: TF; end;\n', want='42')
s('CV var parameter', 'p := @G; P2(p);', PV + 'procedure P2(var q: TF);\nbegin\n  RI(q(21));\nend;\n', want='42')
s('CV value parameter', 'P2(@G);', PV + 'procedure P2(q: TF);\nbegin\n  RI(q(21));\nend;\n', want='42')
s('CV constant routine result', 'p := @H; RI(p(21));', PV + 'function H(x: Integer): Integer;\nbegin\n  Result := x + 1;\nend;\n', want='22')
s('CV string', "q := @G2; RS(q('a'));", "type TF = function(x: string): string;\nvar q: TF;\nfunction G2(x: string): string;\nbegin\n  Result := x + 'b';\nend;\n", want='ab')
s('CV var argument', "q := @G2; x := 1; q(x); RI(x);", "type TF = procedure(var y: Integer);\nvar q: TF; x: Integer;\nprocedure G2(var y: Integer);\nbegin\n  y := y + 1;\nend;\n", want='2')
s('CV host routine', "q := @UpperCase; RS(q('a'));", "type TF = function(S: string): string;\nvar q: TF;\n", want='?')
s('CV Assigned', 'RB(Assigned(p)); p := @G; RB(Assigned(p));', PV, want='F,T')
s('CV compared to nil', 'RB(p = nil); p := @G; RB(p = nil);', PV, want='?')
s('CV into a Cardinal', 'p := @G; c := Cardinal(p); RB(c <> 0);', PV + 'var c: Cardinal;\n', want='?')

# control flow: CM_G, CM_CG, CM_CNG, cm_sf, cm_fg, CM_PG, CM_P2G, cm_inc, cm_dec
n('if then', 'g := 1; if g = 1 then RI(1); if g = 2 then RI(2);', 'var g: Integer;')
n('if then else', 'g := 1; if g = 1 then RI(1) else RI(2); if g = 2 then RI(3) else RI(4);', 'var g: Integer;')
n('if of a Boolean variable', 'b := True; if b then RI(1); b := False; if b then RI(2); if not b then RI(3);', 'var b: Boolean;')
n('if of a Boolean field', 'r.b := True; if r.b then RI(1);', 'var r: record b: Boolean; end;')
n('if of an element', 'SetLength(a, 1); a[0] := True; if a[0] then RI(1);', 'var a: array of Boolean;')
n('if of a function', 'if F then RI(1) else RI(2);', 'function F: Boolean;\nbegin\n  Result := True;\nend;\n')
n('if of a var parameter', 'b := True; P(b);', 'var b: Boolean;\nprocedure P(var x: Boolean);\nbegin\n  if x then RI(1) else RI(2);\n  if not x then RI(3) else RI(4);\nend;\n')
n('while', 'g := 0; while g < 3 do begin RI(g); g := g + 1; end;', 'var g: Integer;')
n('while never', 'g := 5; while g < 3 do RI(g); RI(9);', 'var g: Integer;')
n('while Boolean', 'b := True; while b do begin RI(1); b := False; end;', 'var b: Boolean;')
n('while break', 'g := 0; while True do begin g := g + 1; if g = 3 then Break; end; RI(g);', 'var g: Integer;')
n('while continue', 'g := 0; while g < 3 do begin g := g + 1; if g = 2 then Continue; RI(g); end;', 'var g: Integer;')
n('repeat', 'g := 0; repeat RI(g); g := g + 1; until g = 2;', 'var g: Integer;')
n('repeat Boolean', 'b := False; repeat RI(1); b := True; until b;', 'var b: Boolean;')
n('repeat break', 'g := 0; repeat g := g + 1; if g = 3 then Break; until False; RI(g);', 'var g: Integer;')
n('repeat continue', 'g := 0; repeat g := g + 1; if g = 1 then Continue; RI(g); until g = 2;', 'var g: Integer;')
for t, lo, hi in [('Byte', 250, 255), ('ShortInt', 125, 127), ('Word', 65533, 65535), ('SmallInt', 32765, 32767), ('Cardinal', 4294967293, 4294967295),
                  ('Integer', 2147483645, 2147483647), ('Int64', 1, 3), ('UInt64', 1, 3)]:
    n(f'for to {t} to its end', f'c := 0; for g := {lo} to {hi} do c := c + 1; RI(c);', f'var g: {t}; c: Integer;')
for t, lo, hi in [('Byte', 0, 5), ('ShortInt', -128, -125), ('Word', 0, 3), ('SmallInt', -32768, -32765), ('Cardinal', 0, 3), ('Integer', -2147483648, -2147483645), ('Int64', 1, 3), ('UInt64', 1, 3)]:
    n(f'for downto {t} to its start', f'c := 0; for g := {hi} downto {lo} do c := c + 1; RI(c);', f'var g: {t}; c: Integer;')
n('for to', 'for g := 1 to 3 do RI(g);', 'var g: Integer;')
n('for downto', 'for g := 3 downto 1 do RI(g);', 'var g: Integer;')
n('for never', 'for g := 3 to 1 do RI(g); RI(9);', 'var g: Integer;')
n('for once', 'for g := 3 to 3 do RI(g);', 'var g: Integer;')
n('for break', 'for g := 1 to 3 do begin if g = 2 then Break; RI(g); end;', 'var g: Integer;')
n('for continue', 'for g := 1 to 3 do begin if g = 2 then Continue; RI(g); end;', 'var g: Integer;')
n('for local counter', 'P;', 'procedure P;\nvar l: Integer;\nbegin\n  for l := 1 to 2 do RI(l);\nend;\n')
n('for of variables', 'x := 1; y := 2; for g := x to y do RI(g);', 'var g, x, y: Integer;')
n('for over a nested for', 'for g := 1 to 2 do for h := 1 to 2 do RI(g * 10 + h);', 'var g, h: Integer;')
n('case', 'for g := 0 to 3 do case g of 0: RI(10); 1, 2: RI(20); else RI(30); end;', 'var g: Integer;')
n('case range', 'for g := 0 to 3 do case g of 0..1: RI(10); 2: RI(20); end;', 'var g: Integer;')
# a script evaluates both sides unless the host sets BooleanShortCircuit, which sec_rt.inc does
s('and full evaluation', 'c := 0; b := False; b := b and F; RB(b); RI(c);', 'var b: Boolean; c: Integer;\nfunction F: Boolean;\nbegin\n  c := 1;\n  Result := True;\nend;\n', want='F,1')
s('or full evaluation', 'c := 0; b := True; b := b or F; RB(b); RI(c);', 'var b: Boolean; c: Integer;\nfunction F: Boolean;\nbegin\n  c := 1;\n  Result := True;\nend;\n', want='T,1')
n('not Boolean', 'b := True; b := not b; RB(b);', 'var b: Boolean;')
for t, v in [('Byte', '5'), ('ShortInt', '5'), ('Word', '5'), ('SmallInt', '5'), ('Cardinal', '5'), ('Integer', '5'), ('Int64', '5'), ('UInt64', '5')]:
    sink = 'RU' if t == 'UInt64' else 'RI'
    # what goes past Int64 is not a value on Delphi 7, whose UInt64 is one
    g7 = '!VER150' if t == 'UInt64' else None
    n(f'not {t}', f'x := {v}; x := not x; {sink}(x);', f'var x: {t};', guard=g7)
    n(f'not {t} in an expression', f'x := {v}; {sink}(not x);', f'var x: {t};', guard=g7)
    n(f'minus {t}', f'x := {v}; x := -x; {sink}(x);', f'var x: {t};', guard=g7)
    n(f'not {t} element', f'SetLength(a, 1); a[0] := {v}; a[0] := not a[0]; {sink}(a[0]);', f'var a: array of {t};', guard=g7)
    n(f'minus {t} element', f'SetLength(a, 1); a[0] := {v}; a[0] := -a[0]; {sink}(a[0]);', f'var a: array of {t};', guard=g7)
    n(f'not {t} parameter', f'P({v});', f'procedure P(x: {t});\nbegin\n  x := not x;\n  {sink}(x);\nend;\n', guard=g7)
    n(f'minus {t} var parameter', f'x := {v}; P(x); {sink}(x);', f'var x: {t};\nprocedure P(var y: {t});\nbegin\n  y := -y;\nend;\n', guard=g7)
for t, v in [('Single', '1.5'), ('Double', '1.5'), ('Extended', '1.5'), ('Currency', '1.5')]:
    n(f'minus {t}', f'x := {v}; x := -x; RF(x);', f'var x: {t};')
n('minus Variant', 'v := 5; v := -v; RS(v);', 'var v: Variant;')
n('not Variant', 'i := 5; v := i; v := not v; RS(v);', 'var v: Variant; i: Integer;')
n('not Variant Boolean', 'v := True; v := not v; RB(v);', 'var v: Variant;')
# up to 10.2 Delphi itself loses the string of 'Variant(p^) := -Variant(p^)' when that raises, measured without the engine,
# and that is the statement of uPSRuntime: the leak check would count it here. See Delphi_Eigenheiten.md
VLEAK = ['!VER150', '!VER200', '!VER300', '!VER310', '!VER320']
s('minus Variant string', "v := 'x'; v := -v;", 'var v: Variant;', want='#R:ErTypeMismatch', guard=VLEAK)
s('not Variant string', "v := 'x'; v := not v;", 'var v: Variant;', want='#R:ErTypeMismatch', guard=VLEAK)

# exception frames: cm_puexh, cm_poexh with each position. Delphi judges, StrToInt('x') is what raises
BOOM = "procedure Boom;\nbegin\n  StrToInt('x');\nend;\n"
n('try except, none raised', "try RN('a'); except RN('b'); end; RN('c');")
n('try except, raised', "try Boom; RN('a'); except RN('b'); end; RN('c');", BOOM)
n('try finally, none raised', "try RN('a'); finally RN('b'); end; RN('c');")
n('try finally except', "try try Boom; RN('a'); finally RN('b'); end; RN('c'); except RN('d'); end; RN('e');", BOOM)
n('try except finally', "try try Boom; except RN('a'); end; RN('b'); finally RN('c'); end; RN('d');", BOOM)
n('try except finally, none', "try try RN('z'); except RN('a'); end; RN('b'); finally RN('c'); end; RN('d');", BOOM)
n('exit in try', "P; RN('d');", "procedure P;\nbegin\n  try\n    RN('a');\n    Exit;\n  finally\n    RN('b');\n  end;\n  RN('c');\nend;\n")
n('exit in try except', "P; RN('d');", "procedure P;\nbegin\n  try\n    RN('a');\n    Exit;\n  except\n    RN('b');\n  end;\n  RN('c');\nend;\n")
n('exit in except', "P; RN('d');", BOOM + "procedure P;\nbegin\n  try\n    Boom;\n  except\n    RN('b');\n    Exit;\n  end;\n  RN('c');\nend;\n")
n('exit through two finally', "P; RN('d');", "procedure P;\nbegin\n  try\n    try\n      Exit;\n    finally\n      RN('a');\n    end;\n  finally\n    RN('b');\n  end;\n  RN('c');\nend;\n")
n('exit in except, finally around', "P; RN('d');", BOOM + "procedure P;\nbegin\n  try\n    try\n      Boom;\n    except\n      Exit;\n    end;\n  finally\n    RN('b');\n  end;\n  RN('c');\nend;\n")
n('break in try finally', "for g := 1 to 3 do begin try if g = 2 then Break; RI(g); finally RN('f'); end; end; RN('e');", 'var g: Integer;')
n('continue in try finally', "for g := 1 to 3 do begin try if g = 2 then Continue; RI(g); finally RN('f'); end; end; RN('e');", 'var g: Integer;')
n('break in try except', "for g := 1 to 3 do begin try if g = 2 then Break; RI(g); except RN('x'); end; end; RN('e');", 'var g: Integer;')
n('continue in try except', "for g := 1 to 3 do begin try if g = 2 then Continue; RI(g); except RN('x'); end; end; RN('e');", 'var g: Integer;')
n('break in except', "for g := 1 to 3 do begin try Boom; except if g = 2 then Break; RI(g); end; end; RN('e');", 'var g: Integer;\n' + BOOM)
n('continue in except', "for g := 1 to 3 do begin try Boom; except if g = 2 then Continue; RI(g); end; RN('n'); end;", 'var g: Integer;\n' + BOOM)
n('break through two frames', "for g := 1 to 3 do begin try try Break; finally RN('a'); end; finally RN('b'); end; end; RN('e');", 'var g: Integer;')
n('break in while', "g := 0; while g < 3 do begin g := g + 1; try if g = 2 then Break; finally RN('f'); end; end; RI(g);", 'var g: Integer;')
n('continue in repeat', "g := 0; repeat g := g + 1; try if g = 1 then Continue; finally RN('f'); end; RI(g); until g = 2;", 'var g: Integer;')
n('raise in a called routine', "try P; except RN('c'); end; RN('d');", BOOM + "procedure P;\nbegin\n  RN('a');\n  Boom;\n  RN('b');\nend;\n")
n('raise through two levels with finally', "try P; except RN('c'); end;", BOOM + "procedure Q;\nbegin\n  try\n    Boom;\n  finally\n    RN('q');\n  end;\nend;\nprocedure P;\nbegin\n  try\n    Q;\n  finally\n    RN('p');\n  end;\nend;\n")
n('raise leaves locals behind', "try P; except RN('c'); end; RN('d');", BOOM + "procedure P;\nvar s: string; a: array of string;\nbegin\n  s := 'x';\n  SetLength(a, 2);\n  a[1] := s;\n  Boom;\nend;\n")
n('raise with parameters on the stack', "try F('a', G); except RN('c'); end;", "function G: Integer;\nbegin\n  Result := StrToInt('x');\nend;\nprocedure F(s: string; i: Integer);\nbegin\n  RN('no');\nend;\n")
n('handler keeps the stack', "P; RN('d');", BOOM + "procedure P;\nvar i: Integer;\nbegin\n  i := 7;\n  try\n    Boom;\n  except\n    RI(i);\n  end;\n  RI(i);\nend;\n")
n('function result in a finally', 'RI(F);', "function F: Integer;\nbegin\n  Result := 1;\n  try\n    Result := 2;\n  finally\n    Result := 3;\n  end;\nend;\n")
n('function result after a handler', 'RI(F);', BOOM + "function F: Integer;\nbegin\n  Result := 1;\n  try\n    Boom;\n    Result := 2;\n  except\n    Result := 3;\n  end;\nend;\n")
n('nested handlers', "try try Boom; except RN('a'); Boom; end; except RN('b'); end; RN('c');", BOOM)
n('handler in a handler', "try Boom; except try Boom; except RN('a'); end; RN('b'); end; RN('c');", BOOM)
n('finally in a handler', "try Boom; except try RN('a'); finally RN('b'); end; RN('c'); end; RN('d');", BOOM)
n('handler in a finally', "try RN('a'); finally try Boom; except RN('b'); end; RN('c'); end; RN('d');", BOOM)
n('raise in a finally', "try try RN('a'); finally Boom; end; RN('b'); except RN('c'); end;", BOOM)
n('raise in a finally while unwinding', "try try Boom; finally Boom; end; except RN('c'); end;", BOOM)
n('handled in a finally while unwinding', "try try Boom; finally try Boom; except RN('a'); end; end; RN('b'); except RN('c'); end;", BOOM)
n('loop in a try', "try for g := 1 to 2 do try Boom; except RI(g); end; finally RN('f'); end;", 'var g: Integer;\n' + BOOM)
n('try in a routine called in a finally', "try try Boom; finally P; end; except RN('c'); end;", BOOM + "procedure P;\nbegin\n  try\n    Boom;\n  except\n    RN('p');\n  end;\nend;\n")
# what Delphi refuses in a finally, which a script allows
s('exit in a finally', "P; RN('c');", "procedure P;\nbegin\n  try\n    RN('a');\n  finally\n    RN('b');\n    Exit;\n  end;\nend;\n", want='a,b,c')
s('exit in a finally while unwinding', "P; RN('c');", BOOM + "procedure P;\nbegin\n  try\n    Boom;\n  finally\n    RN('b');\n    Exit;\n  end;\nend;\n", want='b,c')
s('break in a finally', "for g := 1 to 2 do try RI(g); finally Break; end; RN('c');", 'var g: Integer;', want='1,c')
s('break in a finally while unwinding', "for g := 1 to 2 do try Boom; finally Break; end; RN('c');", 'var g: Integer;\n' + BOOM, want='c')
s('continue in a finally', "for g := 1 to 2 do begin try RI(g); finally Continue; end; RN('n'); end; RN('c');", 'var g: Integer;', want='1,2,c')
s('try except finally of one statement', "try Boom; except RN('a'); finally RN('b'); end; RN('c');", BOOM, want='?')
s('try finally except of one statement', "try Boom; finally RN('a'); except RN('b'); end; RN('c');", BOOM, want='?')
s('try except finally raising in except', "try try Boom; except Boom; finally RN('a'); end; except RN('b'); end; RN('c');", BOOM, want='?')
s('try except finally none raised', "try RN('z'); except RN('a'); finally RN('b'); end; RN('c');", BOOM, want='?')
s('try finally except raising', "try try Boom; finally RN('a'); except RN('b'); Boom; end; except RN('c'); end;", BOOM, want='?')
s('exit in one statement try finally except', "P; RN('d');", "procedure P;\nbegin\n  try\n    Exit;\n  finally\n    RN('a');\n  except\n    RN('b');\n  end;\n  RN('c');\nend;\n", want='?')
s('exit in one statement try except finally', "P; RN('d');", "procedure P;\nbegin\n  try\n    Exit;\n  except\n    RN('b');\n  finally\n    RN('a');\n  end;\n  RN('c');\nend;\n", want='?')
s('break in one statement try except finally', "for g := 1 to 2 do begin try Break; except RN('b'); finally RN('a'); end; end; RN('c');", 'var g: Integer;', want='?')
s('break in the handler of one statement', "for g := 1 to 2 do begin try Boom; except Break; finally RN('a'); end; end; RN('c');", 'var g: Integer;\n' + BOOM, want='?')
s('exit in the handler of one statement', "P; RN('d');", BOOM + "procedure P;\nbegin\n  try\n    Boom;\n  except\n    Exit;\n  finally\n    RN('a');\n  end;\n  RN('c');\nend;\n", want='?')
