"""Routines: declarations, parameters of every type in every mode, results, calls."""
from megagen import N, A, S

SECTION = 'lang_rout'
COMP = 'CompLibs'
EXEC = 'ExecLibs'
TESTS = []
add = TESTS.append

# type, two values, how it is reported, declarations it needs
TYPES = [
    ('Byte', '7', '200', 'RI(%s)', ''),
    ('ShortInt', '7', '-100', 'RI(%s)', ''),
    ('Word', '7', '60000', 'RI(%s)', ''),
    ('SmallInt', '7', '-30000', 'RI(%s)', ''),
    ('Cardinal', '7', '4000000000', 'RI(%s)', ''),
    ('LongWord', '7', '4000000000', 'RI(%s)', ''),
    ('Integer', '7', '-2000000000', 'RI(%s)', ''),
    ('LongInt', '7', '-2000000000', 'RI(%s)', ''),
    ('Int64', '7', '-9000000000000000000', 'RI(%s)', ''),
    ('UInt64', '7', '18000000000000000000', 'RU(%s)', ''),
    ('Single', '1.5', '-0.25', 'RF(%s)', ''),
    ('Double', '1.5', '-0.25', 'RF(%s)', ''),
    ('Extended', '1.5', '-0.25', 'RF(%s)', ''),
    ('Currency', '1.5', '-0.25', 'RF(%s)', ''),
    ('Boolean', 'False', 'True', 'RB(%s)', ''),
    ('Char', "'a'", "'b'", 'RC(%s)', ''),
    ('AnsiChar', "'a'", "'b'", 'RC(Char(%s))', ''),
    ('WideChar', "'a'", "'b'", 'RC(Char(%s))', ''),
    ('string', "'ab'", "'cd'", 'RS(%s)', ''),
    ('AnsiString', "'ab'", "'cd'", 'RA(%s)', ''),
    ('WideString', "'ab'", "'cd'", 'RW(%s)', ''),
    ('UnicodeString', "'ab'", "'cd'", 'RS(%s)', ''),
    ('Variant', '7', "'x'", 'RS(%s)', ''),
    ('TE', 'e1', 'e2', 'RI(Ord(%s))', 'type TE = (e0, e1, e2);\n'),
    ('TS', '[1]', '[2, 3]', 'RI(Ord(3 in %s))', 'type TS = set of Byte;\n'),
    ('TC', "['a']", "['b']", "RB('a' in %s)", 'type TC = set of Char;\n'),
    ('TAlias', '7', '8', 'RI(%s)', 'type TAlias = Integer;\n'),
]

for ty, a, b, rep, tdecl in TYPES:
    show = lambda x: rep % x
    if ty == 'TS':
        show = lambda x: 'RB(3 in ' + x + ')'
    # a set of the wide Char is a set of its low bytes in Delphi, and refused by the script
    g = '!UNICODE' if ty == 'TC' else (['!VER150', '!VER200'] if ty == 'UInt64' else None)
    add(N(f'value {ty}', f'x := {a}; P(x); {show("x")};',
          tdecl + f'var x: {ty};\nprocedure P(y: {ty});\nbegin\n  {show("y")};\n  y := {b};\n  {show("y")};\nend;', guard=g))
    add(N(f'var {ty}', f'x := {a}; P(x); {show("x")};',
          tdecl + f'var x: {ty};\nprocedure P(var y: {ty});\nbegin\n  {show("y")};\n  y := {b};\nend;', guard=g))
    add(N(f'out {ty}', f'P(x); {show("x")};',
          tdecl + f'var x: {ty};\nprocedure P(out y: {ty});\nbegin\n  y := {b};\nend;', guard=g))
    add(N(f'const {ty}', f'x := {a}; P(x); P({b});',
          tdecl + f'var x: {ty};\nprocedure P(const y: {ty});\nbegin\n  {show("y")};\nend;', guard=g))
    add(N(f'result {ty}', f'x := F; {show("x")}; {show("F")};',
          tdecl + f'var x: {ty};\nfunction F: {ty};\nbegin\n  Result := {b};\nend;', guard=g))
    add(N(f'local {ty}', 'P;',
          tdecl + f'procedure P;\nvar\n  x, y: {ty};\nbegin\n  x := {a};\n  y := x;\n  x := {b};\n  {show("x")};\n  {show("y")};\nend;', guard=g))
    add(N(f'two of {ty}', f'P({a}, {b});',
          tdecl + f'procedure P(x, y: {ty});\nbegin\n  {show("y")};\n  {show("x")};\nend;', guard=g))
    add(N(f'var through var {ty}', f'x := {a}; P(x); {show("x")};',
          tdecl + f'var x: {ty};\nprocedure Q(var z: {ty});\nbegin\n  z := {b};\nend;\nprocedure P(var y: {ty});\nbegin\n  Q(y);\nend;', guard=g))

add(A('set of char', "x := ['a']; RB('a' in x);", 'type TC = set of Char;\nvar x: TC;', guard='UNICODE'))

STRUCT = ('type TR = record a: Integer; s: string; end;\n'
          '  TA = array of Integer;\n'
          '  TF = array[0..2] of Integer;\n'
          '  TM = array of array of Integer;\n'
          '  TN = record r: TR; f: TF; d: TA; end;\n'
          'var r: TR; a: TA; f: TF; m: TM; n: TN;\n')
for name, body, decl in [
    ('value record', "r.a := 1; r.s := 'x'; P(r); RI(r.a); RS(r.s);",
     "procedure P(y: TR);\nbegin\n  RI(y.a);\n  y.a := 2;\n  y.s := 'y';\n  RS(y.s);\nend;"),
    ('var record', "r.a := 1; r.s := 'x'; P(r); RI(r.a); RS(r.s);", "procedure P(var y: TR);\nbegin\n  y.a := 2;\n  y.s := 'y';\nend;"),
    ('out record', "P(r); RI(r.a); RS(r.s);", "procedure P(out y: TR);\nbegin\n  y.a := 2;\n  y.s := 'y';\nend;"),
    ('const record', "r.a := 1; r.s := 'x'; P(r);", "procedure P(const y: TR);\nbegin\n  RI(y.a);\n  RS(y.s);\nend;"),
    ('result record', "r := G(3); RI(r.a); RS(r.s);", "function G(x: Integer): TR;\nbegin\n  Result.a := x;\n  Result.s := 'z';\nend;"),
    ('value dynamic array', 'SetLength(a, 2); a[0] := 1; P(a); RI(a[0]); RI(Length(a));',
     'procedure P(y: TA);\nbegin\n  y[0] := 2;\n  SetLength(y, 5);\n  y[0] := 3;\nend;'),
    ('var dynamic array', 'SetLength(a, 2); a[0] := 1; P(a); RI(a[0]); RI(Length(a));', 'procedure P(var y: TA);\nbegin\n  SetLength(y, 5);\n  y[0] := 3;\nend;'),
    ('out dynamic array', 'P(a); RI(a[0]); RI(Length(a));', 'procedure P(out y: TA);\nbegin\n  SetLength(y, 5);\n  y[0] := 3;\nend;'),
    ('const dynamic array', 'SetLength(a, 2); a[0] := 1; P(a);', 'procedure P(const y: TA);\nbegin\n  RI(y[0]);\n  RI(Length(y));\nend;'),
    ('result dynamic array', 'a := G(3); RI(Length(a)); RI(a[2]);', 'function G(x: Integer): TA;\nbegin\n  SetLength(Result, x);\n  Result[x - 1] := x;\nend;'),
    ('value static array', 'f[0] := 1; P(f); RI(f[0]);', 'procedure P(y: TF);\nbegin\n  y[0] := 2;\n  RI(y[0]);\nend;'),
    ('var static array', 'f[0] := 1; P(f); RI(f[0]);', 'procedure P(var y: TF);\nbegin\n  y[0] := 2;\nend;'),
    ('out static array', 'P(f); RI(f[0]);', 'procedure P(out y: TF);\nbegin\n  y[0] := 2;\nend;'),
    ('const static array', 'f[0] := 1; P(f);', 'procedure P(const y: TF);\nbegin\n  RI(y[0]);\nend;'),
    ('result static array', 'f := G(3); RI(f[2]);', 'function G(x: Integer): TF;\nbegin\n  Result[2] := x;\nend;'),
    ('value matrix', 'SetLength(m, 1); SetLength(m[0], 1); m[0][0] := 1; P(m); RI(m[0][0]);', 'procedure P(y: TM);\nbegin\n  y[0][0] := 2;\nend;'),
    ('var matrix', 'P(m); RI(m[1][1]);', 'procedure P(var y: TM);\nbegin\n  SetLength(y, 2);\n  SetLength(y[1], 2);\n  y[1][1] := 2;\nend;'),
    ('nested record by value', 'n.r.a := 1; n.f[1] := 2; SetLength(n.d, 1); n.d[0] := 3; P(n); RI(n.r.a); RI(n.f[1]); RI(n.d[0]);',
     'procedure P(y: TN);\nbegin\n  y.r.a := 9;\n  y.f[1] := 9;\n  y.d[0] := 7;\nend;'),
    ('nested record by reference', 'n.r.a := 1; n.f[1] := 2; P(n); RI(n.r.a); RI(n.f[1]);',
     'procedure P(var y: TN);\nbegin\n  y.r.a := 9;\n  y.f[1] := 8;\nend;'),
    ('field as a var argument', 'r.a := 1; P(r.a); RI(r.a);', 'procedure P(var y: Integer);\nbegin\n  y := 2;\nend;'),
    ('element as a var argument', 'f[1] := 1; P(f[1]); RI(f[1]);', 'procedure P(var y: Integer);\nbegin\n  y := 2;\nend;'),
    ('dynamic element as a var argument', 'SetLength(a, 2); P(a[1]); RI(a[1]);', 'procedure P(var y: Integer);\nbegin\n  y := 2;\nend;'),
    ('deep field as a var argument', 'n.f[1] := 1; P(n.f[1]); RI(n.f[1]);', 'procedure P(var y: Integer);\nbegin\n  y := 2;\nend;'),
    ('char of a string as a value', "r.s := 'abc'; P(r.s[2]);", 'procedure P(y: Char);\nbegin\n  RC(y);\nend;'),
    ('expression arguments', 'RI(G(1 + 2, 3 * 4));', 'function G(x, y: Integer): Integer;\nbegin\n  Result := x * 100 + y;\nend;'),
    ('byte to integer parameter', 'RI(G(200));', 'function G(x: Integer): Integer;\nbegin\n  Result := x + 1;\nend;'),
    ('integer to byte parameter', 'RI(G(257));', 'function G(x: Byte): Integer;\nbegin\n  Result := x;\nend;'),
    ('integer to double parameter', 'RF(G(2));', 'function G(x: Double): Double;\nbegin\n  Result := x / 4;\nend;'),
    ('char to string parameter', "RS(G('a'));", "function G(const x: string): string;\nbegin\n  Result := x + x;\nend;"),
    ('enum to integer through ord', 'RI(G(Ord(e1)));', 'type TQ = (e0, e1);\nfunction G(x: Integer): Integer;\nbegin\n  Result := x + 1;\nend;'),
]:
    add(N(name, body, STRUCT + decl))

# ---- result and name ------------------------------------------------------------------------------------------------

for name, body, decl in [
    ('result read back', 'RI(F);', 'function F: Integer;\nbegin\n  Result := 1;\n  Result := Result + 1;\nend;'),
    ('result never set in a string', "RS(F); RI(Length(F));", "function F: string;\nbegin\nend;"),
    ('result of an array never set', 'RI(Length(F));', 'type TA = array of Integer;\nfunction F: TA;\nbegin\nend;'),
    ('result as var argument', 'RI(F);', 'procedure P(var x: Integer);\nbegin\n  x := 5;\nend;\nfunction F: Integer;\nbegin\n  P(Result);\nend;'),
    ('result field', 'RI(F.a);', 'type TR = record a: Integer; end;\nfunction F: TR;\nbegin\n  Result.a := 3;\nend;'),
    ('result char', "RC(F[1]);", "function F: string;\nbegin\n  Result := 'a';\n  Result[1] := 'b';\nend;"),
    ('result in an expression', 'RI(F);', 'function F: Integer;\nbegin\n  Result := 2;\n  Result := Result * Result + Result;\nend;'),
    ('result in a loop', 'RI(F);', 'function F: Integer;\nvar\n  i: Integer;\nbegin\n  Result := 0;\n  for i := 1 to 3 do\n    Result := Result + i;\nend;'),
    ('result in with', 'RI(F.a);', 'type TR = record a: Integer; end;\nfunction F: TR;\nbegin\n  with Result do\n    a := 3;\nend;'),
    ('result as a parameter of itself', 'RI(F(3));', 'function F(x: Integer): Integer;\nbegin\n  if x = 0 then\n    Result := 0\n  else\n    Result := x + F(x - 1);\nend;'),
    ('call without parentheses', 'RI(F); P;', 'function F: Integer;\nbegin\n  Result := 1;\nend;\nprocedure P;\nbegin\n  RI(2);\nend;'),
    ('call with empty parentheses', 'RI(F()); P();', 'function F: Integer;\nbegin\n  Result := 1;\nend;\nprocedure P;\nbegin\n  RI(2);\nend;'),
    ('function as a statement', 'F; RI(c);', 'var c: Integer;\nfunction F: Integer;\nbegin\n  c := 1;\n  Result := 1;\nend;'),
    ('function with string result as a statement', 'F; RI(c);', "var c: Integer;\nfunction F: string;\nbegin\n  c := 1;\n  Result := 'x';\nend;"),
    ('function with record result as a statement', 'F; RI(c);', 'type TR = record s: string; end;\nvar c: Integer;\nfunction F: TR;\nbegin\n  c := 1;\n  Result.s := \'x\';\nend;'),
    ('declaration without parameter list', 'P; RI(F);', 'procedure P;\nbegin\n  RI(1);\nend;\nfunction F: Integer;\nbegin\n  Result := 2;\nend;'),
    ('declaration with empty parameter list', 'P; RI(F);', 'procedure P();\nbegin\n  RI(1);\nend;\nfunction F(): Integer;\nbegin\n  Result := 2;\nend;'),
    ('groups of parameters', 'P(1, 2, 3, 4);', 'procedure P(a, b: Integer; c: Integer; d: Integer);\nbegin\n  RI(a * 1000 + b * 100 + c * 10 + d);\nend;'),
    ('modes in one list', 'x := 1; P(x, 2, y, z); RI(x); RI(y); RI(z);', 'var x, y, z: Integer;\nprocedure P(var a: Integer; const b: Integer; out c: Integer; var d: Integer);\nbegin\n  a := a + b;\n  c := 7;\n  d := 8;\nend;'),
    ('many parameters', 'RI(F(1, 2, 3, 4, 5, 6, 7, 8, 9, 10));', 'function F(a, b, c, d, e, p, g, h, i, j: Integer): Integer;\nbegin\n  Result := a + b * 2 + c * 3 + d * 4 + e * 5 + p * 6 + g * 7 + h * 8 + i * 9 + j * 10;\nend;'),
    ('parameter shadows a variable', 'x := 1; P(2); RI(x);', 'var x: Integer;\nprocedure P(x: Integer);\nbegin\n  RI(x);\n  x := 3;\nend;'),
    ('local shadows a variable', 'x := 1; P; RI(x);', 'var x: Integer;\nprocedure P;\nvar\n  x: Integer;\nbegin\n  x := 3;\n  RI(x);\nend;'),
    ('parameter shadows a function', 'P(3);', 'function G: Integer;\nbegin\n  Result := 1;\nend;\nprocedure P(G: Integer);\nbegin\n  RI(G);\nend;'),
    ('case differs', 'RI(f(1)); RI(F(1)); x := 2; RI(X);', 'var x: Integer;\nfunction F(A: Integer): Integer;\nbegin\n  result := a + 1;\nend;'),
    ('locals are initialized on each call: strings', 'P; P;', "procedure P;\nvar\n  s: string;\nbegin\n  RI(Length(s));\n  s := 'abc';\nend;"),
    ('recursion', 'RI(Fib(15));', 'function Fib(n: Integer): Integer;\nbegin\n  if n < 2 then\n    Result := n\n  else\n    Result := Fib(n - 1) + Fib(n - 2);\nend;'),
    ('recursion, deep', 'RI(D(5000));', 'function D(n: Integer): Integer;\nbegin\n  if n = 0 then\n    Result := 0\n  else\n    Result := 1 + D(n - 1);\nend;'),
    ('recursion with locals', 'RS(S(3));', "function S(n: Integer): string;\nvar\n  t: string;\nbegin\n  t := IntToStr(n);\n  if n > 0 then\n    t := t + S(n - 1);\n  Result := t;\nend;"),
    ('recursion with a var parameter', 'x := 0; R(4, x); RI(x);', 'var x: Integer;\nprocedure R(n: Integer; var t: Integer);\nbegin\n  if n = 0 then\n    Exit;\n  t := t + n;\n  R(n - 1, t);\nend;'),
    ('forward', 'P;', 'procedure Q; forward;\nprocedure P;\nbegin\n  Q;\nend;\nprocedure Q;\nbegin\n  RI(1);\nend;'),
    ('forward function', 'RI(F(2));', 'function G(x: Integer): Integer; forward;\nfunction F(x: Integer): Integer;\nbegin\n  Result := G(x) + 1;\nend;\nfunction G(x: Integer): Integer;\nbegin\n  Result := x * 2;\nend;'),
    ('mutual recursion', 'RB(IsEven(10)); RB(IsOdd(10));', 'function IsOdd(n: Integer): Boolean; forward;\nfunction IsEven(n: Integer): Boolean;\nbegin\n  if n = 0 then\n    Result := True\n  else\n    Result := IsOdd(n - 1);\nend;\nfunction IsOdd(n: Integer): Boolean;\nbegin\n  if n = 0 then\n    Result := False\n  else\n    Result := IsEven(n - 1);\nend;'),
    ('forward with modes', 'x := 1; P(x, 2); RI(x);', 'var x: Integer;\nprocedure P(var a: Integer; const b: Integer); forward;\nprocedure P(var a: Integer; const b: Integer);\nbegin\n  a := a + b;\nend;'),
    ('forward with array parameter', 'RI(P([1, 2]));', 'function P(const a: array of Integer): Integer; forward;\nfunction P(const a: array of Integer): Integer;\nbegin\n  Result := Length(a);\nend;'),
    ('nested calls', 'RI(F(G(H(1))));', 'function H(x: Integer): Integer;\nbegin\n  Result := x + 1;\nend;\nfunction G(x: Integer): Integer;\nbegin\n  Result := H(x) * 2;\nend;\nfunction F(x: Integer): Integer;\nbegin\n  Result := G(x) * 3;\nend;'),
    ('two calls in an expression', 'RI(F(1) + F(2) * F(3));', 'function F(x: Integer): Integer;\nbegin\n  Result := x + 1;\nend;'),
    ('call in an index', 'a[F(0)] := 5; RI(a[F(0)]);', 'var a: array[0..1] of Integer;\nfunction F(x: Integer): Integer;\nbegin\n  Result := x + 1;\nend;'),
    ('strings between calls', "RS(F('a') + F('b'));", 'function F(const s: string): string;\nbegin\n  Result := s + s;\nend;'),
    ('string result into its argument', "s := 'a'; s := F(s); RS(s);", 'var s: string;\nfunction F(const x: string): string;\nbegin\n  Result := x + x;\nend;'),
    ('record result into its argument', 'r.a := 1; r := F(r); RI(r.a);', 'type TR = record a: Integer; end;\nvar r: TR;\nfunction F(x: TR): TR;\nbegin\n  Result.a := x.a + 1;\nend;'),
    ('host and script calls mixed', "RS(UpperCase(F('a')));", 'function F(const s: string): string;\nbegin\n  Result := s + s;\nend;'),
    ('set from a function', 'RB(2 in F); RB(3 in F);', 'type TS = set of Byte;\nfunction F: TS;\nbegin\n  Result := [1, 2];\nend;'),
    ('var parameter set', 's := [1]; P(s); RB(2 in s);', 'type TS = set of Byte;\nvar s: TS;\nprocedure P(var x: TS);\nbegin\n  x := x + [2];\nend;'),
    ('var parameter set, include', 's := [1]; b := 2; P(s); RB(2 in s);', 'type TS = set of Byte;\nvar s: TS; b: Byte;\nprocedure P(var x: TS);\nbegin\n  Include(x, b);\nend;'),
    ('exit before the result', 'RI(F(1)); RI(F(2));', 'function F(x: Integer): Integer;\nbegin\n  Result := 0;\n  if x = 1 then\n    Exit;\n  Result := 5;\nend;'),
    ('local arrays', 'P; P;', 'procedure P;\nvar\n  a: array[0..1] of string;\n  d: array of string;\nbegin\n  RI(Length(a[0]));\n  RI(Length(d));\n  a[0] := \'x\';\n  SetLength(d, 1);\nend;'),
    ('locals in several blocks', 'P;', 'procedure P;\nvar\n  a: Integer;\nvar\n  b: Integer;\nvar\n  c, d: Integer;\nbegin\n  a := 1;\n  b := 2;\n  c := 3;\n  d := 4;\n  RI(a + b + c + d);\nend;'),
]:
    add(N(name, body, decl))

for name, body, decl, *g in [
    ('result element', 'RI(F[1]);', 'type TF = array[0..1] of Integer;\nfunction F: TF;\nbegin\n  Result[1] := 3;\nend;'),
    ('local shadows a function', 'P;', 'function G: Integer;\nbegin\n  Result := 1;\nend;\nprocedure P;\nvar\n  G: Integer;\nbegin\n  G := 3;\n  RI(G);\nend;'),
    ('local shadows a constant', 'P; RI(C);', 'const C = 1;\nprocedure P;\nvar\n  C: Integer;\nbegin\n  C := 3;\n  RI(C);\nend;'),
    ('host function as a statement', "Length('a'); RI(1);", ''),
    ('name as result', 'RI(F);', 'function F: Integer;\nbegin\n  F := 5;\nend;'),
    ('name as result of a parameterless call', 'RI(F(0));', 'function F(x: Integer): Integer;\nbegin\n  F := x + 1;\nend;'),
    ('result in a procedure', 'P;', 'procedure P;\nbegin\n  Result := 1;\nend;'),
    ('result in main', 'Result := 1;', ''),
    ('a variable named result', 'Result := 1; RI(Result);', 'var Result: Integer;'),
    ('a parameter named result', 'RI(F(1));', 'function F(Result: Integer): Integer;\nbegin\n  RI(Result);\nend;'),
    ('a local named result', 'P;', 'procedure P;\nvar\n  Result: Integer;\nbegin\n  Result := 1;\n  RI(Result);\nend;'),
    ('a function named result', 'Result;', 'procedure Result;\nbegin\n  RI(1);\nend;'),
    ('a local named as its function', 'RI(F);', 'function F: Integer;\nvar\n  F: Integer;\nbegin\n  F := 5;\n  Result := F;\nend;'),
    ('a parameter named as its function', 'RI(F(1));', 'function F(F: Integer): Integer;\nbegin\n  Result := F;\nend;'),
    ('a label named as its function', 'P;', 'procedure P;\nlabel\n  P;\nbegin\n  RI(1);\n  goto P;\n  P:\nend;'),
    ('call without its parameters', 'RI(F);', 'function F(x: Integer): Integer;\nbegin\n  Result := x;\nend;'),
    ('call with too many', 'RI(F(1, 2));', 'function F(x: Integer): Integer;\nbegin\n  Result := x;\nend;'),
    ('call with parameters of a parameterless', 'RI(F(1));', 'function F: Integer;\nbegin\n  Result := 1;\nend;'),
    ('call with an empty argument', 'RI(F(1, ));', 'function F(x, y: Integer): Integer;\nbegin\n  Result := x;\nend;'),
    ('call with a lone comma', 'RI(F(,));', 'function F(x, y: Integer): Integer;\nbegin\n  Result := x;\nend;'),
    ('call unclosed', 'RI(F(1);', 'function F(x: Integer): Integer;\nbegin\n  Result := x;\nend;'),
    ('call with a space list', 'RI(F(1 2));', 'function F(x, y: Integer): Integer;\nbegin\n  Result := x;\nend;'),
    ('procedure as a value', 'RI(P);', 'procedure P;\nbegin\nend;'),
    ('procedure as an argument', 'RI(F(P));', 'procedure P;\nbegin\nend;\nfunction F(x: Integer): Integer;\nbegin\n  Result := x;\nend;'),
    ('procedure into a variable', 'i := P;', 'var i: Integer;\nprocedure P;\nbegin\nend;'),
    ('literal to var', 'P(1);', 'procedure P(var x: Integer);\nbegin\nend;'),
    ('expression to var', 'i := 1; P(i + 1);', 'var i: Integer;\nprocedure P(var x: Integer);\nbegin\nend;'),
    ('call to var', 'P(F);', 'function F: Integer;\nbegin\n  Result := 1;\nend;\nprocedure P(var x: Integer);\nbegin\nend;'),
    ('const to var', 'P(C);', 'const C = 1;\nprocedure P(var x: Integer);\nbegin\nend;'),
    ('byte to integer var', 'b := 1; P(b);', 'var b: Byte;\nprocedure P(var x: Integer);\nbegin\nend;'),
    ('integer to byte var', 'i := 1; P(i);', 'var i: Integer;\nprocedure P(var x: Byte);\nbegin\nend;'),
    ('integer to cardinal var', 'i := 1; P(i);', 'var i: Integer;\nprocedure P(var x: Cardinal);\nbegin\nend;'),
    ('alias to var', 'i := 1; P(i); RI(i);', 'type TI = Integer;\nvar i: TI;\nprocedure P(var x: Integer);\nbegin\n  x := 2;\nend;'),
    ('other record to var', 'P(q);', 'type TR = record a: Integer; end;\n  TQ = record a: Integer; end;\nvar q: TQ;\nprocedure P(var x: TR);\nbegin\nend;'),
    ('other array to var', 'P(q);', 'type TR = array of Integer;\n  TQ = array of Integer;\nvar q: TQ;\nprocedure P(var x: TR);\nbegin\nend;'),
    ('other element array to var', 'P(q);', 'type TR = array of Integer;\n  TQ = array of Byte;\nvar q: TQ;\nprocedure P(var x: TR);\nbegin\nend;'),
    ('string to var char', "s := 'a'; P(s);", 'var s: string;\nprocedure P(var x: Char);\nbegin\nend;'),
    ('char to var string', "c := 'a'; P(c);", 'var c: Char;\nprocedure P(var x: string);\nbegin\nend;'),
    ('ansistring to var string', "s := 'a'; P(s); RA(s);", "var s: AnsiString;\nprocedure P(var x: string);\nbegin\n  x := x + 'b';\nend;", 'UNICODE'),
    ('widestring to var string', "s := 'a'; P(s); RW(s);", "var s: WideString;\nprocedure P(var x: string);\nbegin\n  x := x + 'b';\nend;", 'UNICODE'),
    ('string to value integer', "RI(F('a'));", 'function F(x: Integer): Integer;\nbegin\n  Result := x;\nend;'),
    ('integer to value string', 'RS(F(1));', 'function F(x: string): string;\nbegin\n  Result := x;\nend;'),
    ('record to value integer', 'F(r);', 'type TR = record a: Integer; end;\nvar r: TR;\nprocedure F(x: Integer);\nbegin\nend;'),
    ('double to value integer', 'F(1.5);', 'procedure F(x: Integer);\nbegin\n  RI(x);\nend;'),
    ('nil to value integer', 'F(nil);', 'procedure F(x: Integer);\nbegin\n  RI(x);\nend;'),
    ('nil to value string', 'F(nil);', 'procedure F(x: string);\nbegin\n  RS(x);\nend;'),
    ('forward without its body', 'RI(1);', 'procedure P; forward;'),
    ('forward twice', 'RI(1);', 'procedure P; forward;\nprocedure P; forward;\nprocedure P;\nbegin\nend;'),
    ('forward, body with another parameter', 'RI(1);', 'procedure P(a: Integer); forward;\nprocedure P(a: Byte);\nbegin\nend;'),
    ('forward, body with another name', 'RI(1);', 'procedure P(a: Integer); forward;\nprocedure P(b: Integer);\nbegin\nend;'),
    ('forward, body with fewer', 'RI(1);', 'procedure P(a: Integer); forward;\nprocedure P;\nbegin\nend;'),
    ('forward, body with more', 'RI(1);', 'procedure P; forward;\nprocedure P(a: Integer);\nbegin\nend;'),
    ('forward, body with another mode', 'RI(1);', 'procedure P(a: Integer); forward;\nprocedure P(var a: Integer);\nbegin\nend;'),
    ('forward, body with another result', 'RI(1);', 'function P: Integer; forward;\nfunction P: Byte;\nbegin\n  Result := 1;\nend;'),
    ('forward, function then procedure', 'RI(1);', 'function P: Integer; forward;\nprocedure P;\nbegin\nend;'),
    ('forward, procedure then function', 'RI(1);', 'procedure P; forward;\nfunction P: Integer;\nbegin\n  Result := 1;\nend;'),
    ('forward, no list in the body', 'P(2);', 'procedure P(a: Integer); forward;\nprocedure P;\nbegin\n  RI(a);\nend;'),
    ('declared twice', 'RI(1);', 'procedure P;\nbegin\nend;\nprocedure P;\nbegin\nend;'),
    ('overload', 'P(1);', 'procedure P(a: Integer); overload;\nbegin\nend;\nprocedure P(a: string); overload;\nbegin\nend;'),
    ('default parameter', 'P;', 'procedure P(a: Integer = 1);\nbegin\n  RI(a);\nend;'),
    ('stdcall', 'P;', 'procedure P; stdcall;\nbegin\n  RI(1);\nend;'),
    ('inline', 'P;', 'procedure P; inline;\nbegin\n  RI(1);\nend;'),
    ('export', 'P;', 'procedure P; export;\nbegin\n  RI(1);\nend;'),
    ('nested routine', 'P;', 'procedure P;\n  procedure Q;\n  begin\n    RI(1);\n  end;\nbegin\n  Q;\nend;'),
    ('local const', 'P;', 'procedure P;\nconst\n  C = 1;\nbegin\n  RI(C);\nend;'),
    ('local type', 'P;', 'procedure P;\ntype\n  T = Integer;\nvar\n  x: T;\nbegin\n  x := 1;\n  RI(x);\nend;'),
    ('record of a local type in a local var', 'P;', 'procedure P;\nvar\n  r: record a: Integer; end;\nbegin\n  r.a := 1;\n  RI(r.a);\nend;'),
    ('untyped var parameter', 'P(i);', 'var i: Integer;\nprocedure P(var x);\nbegin\nend;'),
    ('untyped const parameter', 'P(i);', 'var i: Integer;\nprocedure P(const x);\nbegin\nend;'),
    ('string[n] parameter', 'P(\'a\');', 'procedure P(x: string[3]);\nbegin\nend;'),
    ('inline array parameter', 'P(a);', 'var a: array[0..1] of Integer;\nprocedure P(x: array[0..1] of Integer);\nbegin\nend;'),
    ('inline record parameter', 'P;', 'procedure P(x: record a: Integer; end);\nbegin\nend;'),
    ('inline enum parameter', 'P(b);', 'procedure P(x: (a, b));\nbegin\n  RI(Ord(x));\nend;'),
    ('procedural parameter', 'P(Q);', 'type TP = procedure;\nprocedure Q;\nbegin\n  RI(1);\nend;\nprocedure P(x: TP);\nbegin\n  x;\nend;'),
    ('inline set result', 'F;', 'function F: set of Byte;\nbegin\nend;'),
    ('statement after a function body', 'RI(1);', 'procedure P;\nbegin\nend'),
    ('body end with a period', 'RI(1);', 'procedure P;\nbegin\nend.'),
    ('a routine named as a host routine', 'RI(1);', 'procedure RI(v: Int64);\nbegin\nend;'),
    ('a routine named as a host type', 'P;', 'procedure Integer;\nbegin\nend;\nprocedure P;\nbegin\nend;'),
    ('a routine named as a host constant', 'RI(1);', 'procedure erCustomError;\nbegin\nend;'),
    ('a routine named as a builtin', 'RI(Length);', 'function Length: Integer;\nbegin\n  Result := 7;\nend;'),
]:
    add(A(name, body, decl, guard=g[0] if g else None))

# in Delphi this recurses without an end, reading the name calls the function
add(S('name as result, then read', 'RI(F);', 'function F: Integer;\nbegin\n  F := 5;\n  F := F + 1;\nend;'))

# ---- open arrays, array of const ------------------------------------------------------------------------------------

for ty, lits, rep in [
    ('Integer', '1, 2', 'RI(a[i])'), ('Byte', '1, 2', 'RI(a[i])'), ('ShortInt', '1, 2', 'RI(a[i])'), ('Word', '1, 2', 'RI(a[i])'),
    ('SmallInt', '1, 2', 'RI(a[i])'), ('Cardinal', '1, 2', 'RI(a[i])'), ('Int64', '1, 2', 'RI(a[i])'), ('UInt64', '1, 2', 'RU(a[i])'),
    ('Single', '1.5, 2.5', 'RF(a[i])'), ('Double', '1.5, 2.5', 'RF(a[i])'), ('Extended', '1.5, 2.5', 'RF(a[i])'),
    ('Currency', '1.5, 2.5', 'RF(a[i])'), ('Boolean', 'True, False', 'RB(a[i])'), ('Char', "'a', 'b'", 'RC(a[i])'),
    ('string', "'a', 'b'", 'RS(a[i])'), ('AnsiString', "'a', 'b'", 'RA(a[i])'), ('WideString', "'a', 'b'", 'RW(a[i])'),
]:
    d = f'var d: array of {ty}; s: array[0..1] of {ty};\n'
    head = f'(const a: array of {ty});\nvar\n  i: Integer;\nbegin\n  RI(Length(a));\n  RI(High(a));\n  RI(Low(a));\n  for i := 0 to High(a) do\n    {rep};\nend;'
    add(N(f'open array of {ty}, literal', f'P([{lits}]);', d + 'procedure P' + head))
    add(N(f'open array of {ty}, dynamic', f'SetLength(d, 2); P(d);', d + 'procedure P' + head))
    add(N(f'open array of {ty}, empty', 'P([]);', d + 'procedure P' + head))
    add(N(f'open array of {ty}, by value', f'P([{lits}]);', d + 'procedure P' + head.replace('(const a', '(a')))
    if ty not in ('string', 'AnsiString', 'WideString', 'Boolean', 'Char', 'Single', 'Double', 'Extended', 'Currency', 'UInt64'):
        v = f'(var a: array of {ty});\nbegin\n  a[1] := 5;\nend;'
        add(N(f'open array of {ty}, var', 'SetLength(d, 2); P(d); RI(d[1]);', d + 'procedure P' + v))

for name, body, decl in [
    ('open array of records', 'r.a := 1; P([r, r]);', 'type TR = record a: Integer; end;\nvar r: TR;\nprocedure P(const x: array of TR);\nbegin\n  RI(Length(x));\n  RI(x[1].a);\nend;'),
    ('open array of enums', 'P([e1, e0]);', 'type TE = (e0, e1);\nprocedure P(const x: array of TE);\nbegin\n  RI(Ord(x[0]));\nend;'),
    ('open array of variables', 'i := 3; j := 4; P([i, j, i + j]);', 'var i, j: Integer;\nprocedure P(const x: array of Integer);\nbegin\n  RI(x[0] + x[1] + x[2]);\nend;'),
    ('open array of calls', 'P([F(1), F(2)]);', 'function F(x: Integer): Integer;\nbegin\n  Result := x * 2;\nend;\nprocedure P(const x: array of Integer);\nbegin\n  RI(x[0] + x[1]);\nend;'),
    ('open array passed on', 'P([1, 2, 3]);', 'procedure Q(const y: array of Integer);\nbegin\n  RI(Length(y));\nend;\nprocedure P(const x: array of Integer);\nbegin\n  Q(x);\nend;'),
    ('open array, then more parameters', "P('a', [1, 2], 'b');", 'procedure P(const s: string; const x: array of Integer; const t: string);\nbegin\n  RS(s + t);\n  RI(Length(x));\nend;'),
    ('open array of a function', 'RI(F([1, 2, 3]));', 'function F(const x: array of Integer): Integer;\nvar\n  i: Integer;\nbegin\n  Result := 0;\n  for i := 0 to High(x) do\n    Result := Result + x[i];\nend;'),
    ('static array as open array', 'a[0] := 1; a[1] := 2; P(a);', 'var a: array[0..1] of Integer;\nprocedure P(const x: array of Integer);\nbegin\n  RI(x[1]);\nend;'),
    ('format with array of const', "RS(Format('%d-%s', [1, 'a']));", ''),
    ('format with variables', "i := 1; s := 'a'; RS(Format('%d-%s', [i, s]));", 'var i: Integer; s: string;'),
    ('format with an expression', "i := 1; RS(Format('%d', [i + 1]));", 'var i: Integer;'),
]:
    add(N(name, body, decl))

for name, body, decl in [
    ('array of const', "P([1, 'a', 2.5, True]);", 'procedure P(const x: array of const);\nbegin\n  RI(Length(x));\nend;'),
    ('array of const empty', 'P([]);', 'procedure P(const x: array of const);\nbegin\n  RI(Length(x));\nend;'),
    ('array literal for dynamic array', 'a := [1, 2]; RI(a[1]);', 'var a: array of Integer;'),
    ('array literal for a dynamic parameter', 'P([1, 2]);', 'type TA = array of Integer;\nprocedure P(x: TA);\nbegin\n  RI(Length(x));\nend;'),
    ('array literal for a static array', 'a := [1, 2]; RI(a[1]);', 'var a: array[0..1] of Integer;'),
    ('array literal for a string', "s := ['a'];", 'var s: string;'),
    ('array literal for a variant', 'v := [1, 2]; RI(1);', 'var v: Variant;'),
    ('array literal, wrong element', "P(['a']);", 'procedure P(const x: array of Integer);\nbegin\nend;'),
    ('array literal, no result element', 'P([Q]);', 'procedure Q;\nbegin\nend;\nprocedure P(const x: array of Integer);\nbegin\nend;'),
    ('array of const, no result element', 'P([Q]);', 'procedure Q;\nbegin\nend;\nprocedure P(const x: array of const);\nbegin\nend;'),
    ('array of const elements', "P([1, 'a']);", 'procedure P(const x: array of const);\nbegin\n  RI(x[0]);\nend;'),
    ('array of array parameter', 'P(m);', 'type TA = array of Integer;\nvar m: array of TA;\nprocedure P(const x: array of TA);\nbegin\n  RI(Length(x));\nend;'),
    ('open array to var open array, literal', 'P([1]);', 'procedure P(var x: array of Integer);\nbegin\nend;'),
    ('other element to open array', 'P(d);', 'var d: array of Byte;\nprocedure P(const x: array of Integer);\nbegin\nend;'),
    ('other element to var open array', 'P(d);', 'var d: array of Byte;\nprocedure P(var x: array of Integer);\nbegin\nend;'),
    ('set for an open array', 'P(s);', 'type TS = set of Byte;\nvar s: TS;\nprocedure P(const x: array of Byte);\nbegin\nend;'),
    ('open array result', 'F;', 'function F: array of Integer;\nbegin\nend;'),
    ('setlength of open array', 'P([1]);', 'procedure P(x: array of Integer);\nbegin\n  SetLength(x, 2);\nend;'),
    ('assign to an element of a const open array', 'P([1]);', 'procedure P(const x: array of Integer);\nbegin\n  x[0] := 2;\n  RI(x[0]);\nend;'),
]:
    add(A(name, body, decl))

# ---- procedural types: Delphi refuses a nested routine as a value, and the oracle nests what a test declares, so these
# carry their own expected values -----------------------------------------------------------------------------------

PROCS = ('type TP = procedure(x: Integer);\n  TF = function(x: Integer): Integer;\n  TV = procedure(var x: Integer);\n  TS = function(const s: string): string;\n'
         'procedure Show(x: Integer);\nbegin\n  RI(x);\nend;\n'
         'function Twice(x: Integer): Integer;\nbegin\n  Result := x * 2;\nend;\n'
         'procedure Inc1(var x: Integer);\nbegin\n  x := x + 1;\nend;\n'
         'function Dup(const s: string): string;\nbegin\n  Result := s + s;\nend;\n')
for name, body, decl, want in [
    ('procedure variable', 'p := @Show; p(1);', 'var p: TP;', '1'),
    ('procedure variable, dereference', 'p := @Show; p^(1);', 'var p: TP;', '1'),
    ('function variable', 'f := @Twice; RI(f(2));', 'var f: TF;', '4'),
    ('function variable in an expression', 'f := @Twice; RI(f(2) + f(3));', 'var f: TF;', '10'),
    ('var parameter through a variable', 'v := @Inc1; i := 1; v(i); RI(i);', 'var v: TV; i: Integer;', '2'),
    ('string function through a variable', "s := @Dup; RS(s('a'));", 'var s: TS;', 'aa'),
    ('as a parameter', 'Call(@Show);', 'procedure Call(p: TP);\nbegin\n  p(5);\nend;', '5'),
    ('as a function parameter', 'RI(Call(@Twice));', 'function Call(p: TF): Integer;\nbegin\n  Result := p(5);\nend;', '10'),
    ('as a var parameter', 'Setit(p); p(5);', 'var p: TP;\nprocedure Setit(var q: TP);\nbegin\n  q := @Show;\nend;', '5'),
    ('as a result', 'f := Get; RI(f(3));', 'var f: TF;\nfunction Get: TF;\nbegin\n  Result := @Twice;\nend;', '6'),
    ('in a record', 'r.f := @Twice; RI(r.f(3));', 'type TR = record f: TF; end;\nvar r: TR;', '6'),
    ('in an array', 'a[1] := @Twice; RI(a[1](3));', 'var a: array[0..1] of TF;', '6'),
    ('in a dynamic array', 'SetLength(a, 1); a[0] := @Twice; RI(a[0](3));', 'var a: array of TF;', '6'),
    ('copied', 'f := @Twice; g := f; RI(g(3));', 'var f, g: TF;', '6'),
    ('assigned', 'RB(Assigned(f)); f := @Twice; RB(Assigned(f));', 'var f: TF;', 'F,T'),
    ('set to nil', 'f := @Twice; f := nil; RB(Assigned(f));', 'var f: TF;', 'F'),
    ('compared with nil', 'RB(f = nil); f := @Twice; RB(f <> nil);', 'var f: TF;', 'T,T'),
    ('nil as an argument', 'Call(nil);', 'procedure Call(p: TF);\nbegin\n  RB(Assigned(p));\nend;', 'F'),
    ('forward as a value', 'f := @Later; RI(f(1));', 'var f: TF;\nfunction Later(x: Integer): Integer; forward;\nfunction Later(x: Integer): Integer;\nbegin\n  Result := x + 9;\nend;', '10'),
    ('recursive through a variable', 'f := @Down; RI(f(3));', 'var f: TF;\nfunction Down(x: Integer): Integer;\nbegin\n  if x = 0 then\n    Result := 0\n  else\n    Result := f(x - 1) + 1;\nend;', '3'),
    ('call a nil one', 'try f(1); except RI(1); end;', 'var f: TF;', '1'),
    ('no parentheses', 'q := @Hello; q;', 'type TQ = procedure;\nvar q: TQ;\nprocedure Hello;\nbegin\n  RI(1);\nend;', '?'),
    ('no parameters, empty parentheses', 'q := @Hello; q();', 'type TQ = procedure;\nvar q: TQ;\nprocedure Hello;\nbegin\n  RI(1);\nend;', '1'),
    ('function without parameters', 'q := @One; RI(q());', 'type TQ = function: Integer;\nvar q: TQ;\nfunction One: Integer;\nbegin\n  Result := 1;\nend;', '1'),
    ('function without parameters, no parentheses', 'q := @One; RI(q);', 'type TQ = function: Integer;\nvar q: TQ;\nfunction One: Integer;\nbegin\n  Result := 1;\nend;', '#C:?'),
    ('type with modes', 'q := @M; i := 0; j := 0; q(i, 1, j); RI(i + j);', 'type TQ = procedure(var a: Integer; const b: Integer; out c: Integer);\nvar q: TQ; i, j: Integer;\nprocedure M(var a: Integer; const b: Integer; out c: Integer);\nbegin\n  a := b;\n  c := 2;\nend;', '3'),
    ('type with groups', 'q := @M; q(1, 2, 3);', 'type TQ = procedure(a, b: Integer; c: Integer);\nvar q: TQ;\nprocedure M(a, b: Integer; c: Integer);\nbegin\n  RI(a + b + c);\nend;', '6'),
    ('type with empty list', 'q := @H; q();', 'type TQ = procedure();\nvar q: TQ;\nprocedure H;\nbegin\n  RI(1);\nend;', '1'),
    ('function type with empty list', 'q := @H; RI(q());', 'type TQ = function(): Integer;\nvar q: TQ;\nfunction H: Integer;\nbegin\n  Result := 1;\nend;', '1'),
    ('other signature', 'f := @Show;', 'var f: TF;', '?'),
    ('other signature: parameter count', 'q := @Show;', 'type TQ = procedure;\nvar q: TQ;', '?'),
    ('other signature: result', 'q := @Twice;', 'type TQ = procedure(x: Integer);\nvar q: TQ;', '?'),
    ('other signature: mode', 'q := @Inc1;', 'type TQ = procedure(x: Integer);\nvar q: TQ;', '?'),
    ('other signature: parameter type', 'q := @Dup;', 'type TQ = function(const x: Integer): string;\nvar q: TQ;', '?'),
    ('address of a host routine', 'p := @RI;', 'type TQ = procedure(v: Int64);\nvar p: TQ;', '?'),
    ('address of a variable', 'p := @i;', 'var p: TP; i: Integer;', '?'),
    ('address of a local', 'P2;', 'var p: TP;\nprocedure P2;\nvar\n  Show: Integer;\nbegin\n  p := @Show;\nend;', '?'),
    ('address of a parameter', 'P2(1);', 'var p: TP;\nprocedure P2(Show: Integer);\nbegin\n  p := @Show;\nend;', '?'),
    ('address of nothing', 'p := @;', 'var p: TP;', '?'),
    ('address of an unknown', 'p := @Nothing;', 'var p: TP;', '?'),
    ('address into an integer', 'i := @Show;', 'var i: Integer;', '?'),
    ('address as a statement', '@Show;', '', '?'),
    ('address without a target', 'RI(Ord(@Show));', '', '?'),
    ('call of an address', '(@Show)(1);', '', '?'),
    ('wrong argument', "p := @Show; p('a');", 'var p: TP;', '?'),
    ('too many arguments', 'p := @Show; p(1, 2);', 'var p: TP;', '?'),
    ('too few arguments', 'p := @Show; p();', 'var p: TP;', '?'),
    ('literal to a var parameter', 'v := @Inc1; v(1);', 'var v: TV;', '?'),
    ('dereference of a function result', 'p := @Show; Get^(1);', 'var p: TP;\nfunction Get: TP;\nbegin\n  Result := p;\nend;', '1'),
    ('nil to a non procedural', 'i := nil;', 'var i: Integer;', '?'),
    ('compare two', 'f := @Twice; g := @Twice; RB(f = g);', 'var f, g: TF;', '?'),
    ('compare with a routine', 'f := @Twice; RB(f = @Twice);', 'var f: TF;', '?'),
    ('as a case selector', 'case f of nil: RI(1); end;', 'var f: TF;', '?'),
    ('method event, other signature', 'o := TStringList.Create; o.OnChange := @Show; o.Free;', 'var o: TStringList;', '?'),
]:
    add(S('procedural ' + name, body, PROCS + decl, want=want if want != '#C:?' else '?'))

# ---- default parameter values, against Delphi -----------------------------------------------------------------------

for name, body, decl in [
    ('default: one left out', "P(1); P(2, 'y');", "procedure P(a: Integer; b: string = 'x');\nbegin\n  RI(a);\n  RS(b);\nend;"),
    ('default: two left out', 'P; P(5); P(5, 6);', 'procedure P(a: Integer = 1; b: Integer = 2);\nbegin\n  RI(a);\n  RI(b);\nend;'),
    ('default: empty parentheses', 'P();', 'procedure P(a: Integer = 1);\nbegin\n  RI(a);\nend;'),
    ('default: const parameter', 'P;', 'procedure P(const a: Integer = 3);\nbegin\n  RI(a);\nend;'),
    ('default: nil', 'P;', 'procedure P(a: TObject = nil);\nbegin\n  RB(a = nil);\nend;'),
    ('default: a constant expression', 'P;', 'const C = 3;\nprocedure P(a: Integer = C * 2);\nbegin\n  RI(a);\nend;'),
    ('default: a real', 'P;', 'procedure P(a: Double = 1.5);\nbegin\n  RF(a);\nend;'),
    ('default: an integer for a real', 'P;', 'procedure P(a: Double = 2);\nbegin\n  RF(a);\nend;'),
    ('default: a Boolean', 'P;', 'procedure P(a: Boolean = True);\nbegin\n  RB(a);\nend;'),
    ('default: a character', 'P;', "procedure P(a: Char = 'z');\nbegin\n  RC(a);\nend;"),
    ('default: a string of a character', 'P;', "procedure P(a: string = 'z');\nbegin\n  RS(a);\nend;"),
    ('default: an enumeration', 'P;', 'type TE = (e1, e2, e3);\nprocedure P(a: TE = e2);\nbegin\n  RI(Ord(a));\nend;'),
    ('default: a function', 'RI(F(1)); RI(F);', 'function F(a: Integer = 10): Integer;\nbegin\n  Result := a * 2;\nend;'),
    ('default: in an expression', 'RI(F + F(1));', 'function F(a: Integer = 10): Integer;\nbegin\n  Result := a;\nend;'),
    ('default: forward, repeated', 'P;', 'procedure P(a: Integer = 4); forward;\nprocedure P(a: Integer = 4);\nbegin\n  RI(a);\nend;'),
    ('default: required after one', 'RI(1);', 'procedure P(a: Integer = 1; b: string);\nbegin\nend;'),
    ('default: of a var parameter', 'RI(1);', 'procedure P(var a: Integer = 1);\nbegin\nend;'),
    ('default: of two names', 'RI(1);', 'procedure P(a, b: Integer = 1);\nbegin\nend;'),
    ('default: of the wrong type', 'RI(1);', "procedure P(a: Integer = 'x');\nbegin\nend;"),
    ('default: nil for an integer', 'RI(1);', 'procedure P(a: Integer = nil);\nbegin\nend;'),
    ('default: no constant', 'RI(1);', 'var v: Integer;\nprocedure P(a: Integer = v);\nbegin\nend;'),
    ('default: too many arguments still', 'P(1, 2);', 'procedure P(a: Integer = 1);\nbegin\nend;'),
]:
    add(A(name, body, decl))

# a set constant as the default
SETP = 'type TE = (e1, e2, e3, e4);\n  TS = set of TE;\nprocedure P(a: TS = [e2, e4]);\nbegin\n  RB(e1 in a); RB(e2 in a); RB(e3 in a); RB(e4 in a);\nend;'
for name, body, decl in [
    ('default: a set', 'P; P([e1]);', SETP),
    ('default: the empty set', 'P;', 'type TE = (e1, e2);\n  TS = set of TE;\nprocedure P(a: TS = []);\nbegin\n  RB(e1 in a); RB(a = []);\nend;'),
    ('default: a set of a range', 'P;', 'type TE = (e1, e2, e3, e4);\n  TS = set of TE;\nprocedure P(a: TS = [e2..e4]);\nbegin\n  RB(e1 in a); RB(e3 in a); RB(e4 in a);\nend;'),
    ('default: a set of bytes', 'P;', 'type TS = set of Byte;\nprocedure P(a: TS = [1, 3..5, 200]);\nbegin\n  RB(1 in a); RB(2 in a); RB(4 in a); RB(200 in a);\nend;'),
    ('default: a set of characters', 'P;', "type TS = set of AnsiChar;\nprocedure P(a: TS = ['a', 'c'..'e']);\nbegin\n  RB('a' in a); RB('b' in a); RB('d' in a);\nend;"),
    ('default: a set of constants', 'P;', 'type TE = (e1, e2, e3);\n  TS = set of TE;\nconst C = e3;\nprocedure P(a: TS = [C]);\nbegin\n  RB(e3 in a); RB(e1 in a);\nend;'),
    ('default: a set of the wrong type', 'RI(1);', 'type TE = (e1, e2);\n  TF = (f1, f2);\n  TS = set of TE;\nprocedure P(a: TS = [f1]);\nbegin\nend;'),
    ('default: a set for an integer', 'RI(1);', 'type TE = (e1, e2);\nprocedure P(a: Integer = [e1]);\nbegin\nend;'),
    ('default: a set of a variable', 'RI(1);', 'type TE = (e1, e2);\n  TS = set of TE;\nvar v: TE;\nprocedure P(a: TS = [v]);\nbegin\nend;'),
    ('default: a set, by const', 'P;', 'type TE = (e1, e2);\n  TS = set of TE;\nprocedure P(const a: TS = [e2]);\nbegin\n  RB(e2 in a);\nend;'),
]:
    add(A(name, body, decl))

# ---- a script's own overloads, against Delphi -----------------------------------------------------------------------

I = "procedure P(a: Integer); overload;\nbegin\n  RS('I');\nend;\n"
S = "procedure P(a: string); overload;\nbegin\n  RS('S');\nend;\n"
for name, body, decl in [
    ('overload: by the type', "RS(F(1)); RS(F('a')); RS(F(1.5));", "function F(a: Integer): string; overload;\nbegin\n  Result := 'I';\nend;\nfunction F(a: string): string; overload;\nbegin\n  Result := 'S';\nend;\nfunction F(a: Double): string; overload;\nbegin\n  Result := 'D';\nend;"),
    ('overload: by the number of parameters', 'P; P(1); P(1, 2);', "procedure P; overload;\nbegin\n  RS('0');\nend;\nprocedure P(a: Integer); overload;\nbegin\n  RS('1');\nend;\nprocedure P(a, b: Integer); overload;\nbegin\n  RS('2');\nend;"),
    ('overload: Byte or Integer', 'P(1); P(300); P(-1);', "procedure P(a: Byte); overload;\nbegin\n  RS('B');\nend;\n" + I),
    ('overload: Integer or Int64', 'P(1); P(5000000000);', I + "procedure P(a: Int64); overload;\nbegin\n  RS('L');\nend;"),
    ('overload: Single or Double', 'P(1.5); P(1);', "procedure P(a: Single); overload;\nbegin\n  RS('S');\nend;\nprocedure P(a: Double); overload;\nbegin\n  RS('D');\nend;"),
    ('overload: Char or string', "P('a'); P('ab');", "procedure P(a: Char); overload;\nbegin\n  RS('C');\nend;\n" + S),
    ('overload: a variable of its type', "i := 1; b := 2; P(i); P(b);", "var i: Integer; b: Byte;\nprocedure P(a: Integer); overload;\nbegin\n  RS('I');\nend;\nprocedure P(a: Double); overload;\nbegin\n  RS('D');\nend;"),
    ('overload: a var parameter', "i := 1; P(i); RI(i); P('s');", "var i: Integer;\nprocedure P(var a: Integer); overload;\nbegin\n  a := a + 1;\n  RS('V');\nend;\n" + S),
    ('overload: a call in a call', "RS(F(F(1)));", "function F(a: Integer): string; overload;\nbegin\n  Result := 'I';\nend;\nfunction F(a: string): string; overload;\nbegin\n  Result := 'S' + a;\nend;"),
    ('overload: one calls the other', "P(3);", "procedure P(a: string); overload;\nbegin\n  RS(a);\nend;\nprocedure P(a: Integer); overload;\nbegin\n  P(IntToStr(a + 1));\nend;"),
    ('overload: recursion', "RI(F(4));", "function F(a: Integer): Integer; overload;\nbegin\n  if a <= 1 then\n    Result := 1\n  else\n    Result := a * F(a - 1);\nend;\nfunction F(a: string): Integer; overload;\nbegin\n  Result := 0;\nend;"),
    ('overload: forward', "P(1); P('a');", "procedure P(a: Integer); overload; forward;\nprocedure P(a: string); overload; forward;\nprocedure P(a: Integer);\nbegin\n  RS('I');\nend;\nprocedure P(a: string);\nbegin\n  RS('S');\nend;"),
    ('overload: forward, then one more', "P(1); P('a');", "procedure P(a: Integer); overload; forward;\n" + S + "procedure P(a: Integer);\nbegin\n  RS('I');\nend;"),
    ('overload: with a default the call is ambiguous', 'P(1);', I + "procedure P(a: Integer; b: string = 'x'); overload;\nbegin\n  RS(b);\nend;"),
    ('overload: with a default, all arguments', "P(1, 'y');", I + "procedure P(a: Integer; b: string = 'x'); overload;\nbegin\n  RS(b);\nend;"),
    ('overload: none takes the arguments', 'P(1.5);', I + S),
    ('overload: the second not marked', 'RI(1);', I + "procedure P(a: string);\nbegin\nend;"),
    ('overload: the first not marked', 'RI(1);', "procedure P(a: Integer);\nbegin\nend;\n" + S),
    ('overload: the same parameters', 'RI(1);', I + "procedure P(b: Integer); overload;\nbegin\nend;"),
    ('overload: only the result differs', 'RI(1);', "function P(a: Integer): Integer; overload;\nbegin\n  Result := 1;\nend;\nfunction P(a: Integer): string; overload;\nbegin\n  Result := '';\nend;"),
    ('overload: a var and a value parameter', 'RI(1);', I + "procedure P(var a: Integer); overload;\nbegin\nend;"),
    ('overload: of a variable name', 'RI(1);', "var P: Integer;\n" + I),
    ('overload: alone', 'P(2);', I),
    # a class argument takes the parameter of its nearest ancestor, a set constructor a set its elements fit
    ('overload: the nearest ancestor', 'o := TStringList.Create; P(o); Q(o); o.Free;',
     "var o: TStringList;\nprocedure P(a: TObject); overload;\nbegin\n  RS('O');\nend;\nprocedure P(a: TStrings); overload;\nbegin\n  RS('S');\nend;\n"
     "procedure Q(a: TPersistent); overload;\nbegin\n  RS('P');\nend;\nprocedure Q(a: TObject); overload;\nbegin\n  RS('O');\nend;"),
    ('overload: the class itself before its ancestor', 'o := TStringList.Create; P(o); o.Free;',
     "var o: TStringList;\nprocedure P(a: TStrings); overload;\nbegin\n  RS('S');\nend;\nprocedure P(a: TStringList); overload;\nbegin\n  RS('L');\nend;"),
    ('overload: a set by its elements', 'P([a1]); P([b2, b1]); P([a2, a1]);',
     "type\n  TA = (a1, a2);\n  TB = (b1, b2);\n  TSA = set of TA;\n  TSB = set of TB;\nprocedure P(s: TSA); overload;\nbegin\n  RS('A');\nend;\n"
     "procedure P(s: TSB); overload;\nbegin\n  RS('B');\nend;"),
    ('overload: an empty set for two sets', 'P([]);',
     "type\n  TA = (a1, a2);\n  TB = (b1, b2);\n  TSA = set of TA;\n  TSB = set of TB;\nprocedure P(s: TSA); overload;\nbegin\n  RS('A');\nend;\n"
     "procedure P(s: TSB); overload;\nbegin\n  RS('B');\nend;"),
]:
    add(A(name, body, decl))

# @P of an overloaded routine is the overload that fits the procedural type; Delphi takes the first one whatever the
# type, and r('a') runs P(Integer) with a string
add(A('overload: @P into a procedural type', "q := @P; q(1); r := @P; r('a');",
      "type\n  TQ = procedure(a: Integer);\n  TR = procedure(a: string);\nvar\n  q: TQ;\n  r: TR;\n" + I + S,
      known='by intent: @P of an overloaded routine is the overload that fits the procedural type, Delphi takes the first one'))
