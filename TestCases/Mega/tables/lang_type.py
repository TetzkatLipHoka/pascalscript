"""Types: records, arrays, sets, enumerations, aliases, classes, interfaces."""
from megagen import N, A, S, H

SECTION = 'lang_type'
COMP = 'CompLibs'
EXEC = 'ExecLibs'
TESTS = []
add = TESTS.append

# ---- records --------------------------------------------------------------------------------------------------------

REC = ('type TIn = record x, y: Integer; end;\n'
       '  TOut = record a: Byte; s: string; i: TIn; v: array[1..3] of TIn; d: array of TIn; e: (ea, eb); end;\n'
       'var r, q: TOut;\n')
for name, body in [
    ('fields', "r.a := 200; r.s := 'x'; r.i.x := 1; r.i.y := 2; RI(r.a); RS(r.s); RI(r.i.x + r.i.y);"),
    ('static array of records in it', 'r.v[2].y := 5; RI(r.v[2].y);'),
    ('dynamic array of records in it', 'SetLength(r.d, 2); r.d[1].x := 5; RI(r.d[1].x); RI(Length(r.d));'),
    ('inline enum in it', 'r.e := eb; RI(Ord(r.e));'),
    ('copy is deep for the static part', 'r.v[1].x := 1; q := r; q.v[1].x := 2; RI(r.v[1].x); RI(q.v[1].x);'),
    ('copy shares the dynamic part', 'SetLength(r.d, 1); r.d[0].x := 1; q := r; q.d[0].x := 2; RI(r.d[0].x);'),
    ('copy of strings', "r.s := 'a'; q := r; q.s := 'b'; RS(r.s); RS(q.s);"),
    ('inner copied', 'r.i.x := 1; q.i := r.i; q.i.x := 2; RI(r.i.x); RI(q.i.x);'),
    ('element copied', 'r.v[1].x := 1; r.v[2] := r.v[1]; r.v[2].x := 2; RI(r.v[1].x); RI(r.v[2].x);'),
    ('whole array copied', 'r.v[1].x := 1; q.v := r.v; q.v[1].x := 2; RI(r.v[1].x); RI(q.v[1].x);'),
]:
    add(N('record ' + name, body, REC))

for name, body, decl, *k in [
    ('of every simple type', "r.b := 1; r.w := 2; r.c := 3; r.q := 4; r.f := 1.5; r.g := 2.5; r.h := 'a'; r.t := 's'; r.o := True; RI(r.b + r.w + r.c + r.q); RF(r.f + r.g); RC(r.h); RS(r.t); RB(r.o);",
     'type TR = record b: Byte; w: Word; c: Cardinal; q: Int64; f: Single; g: Double; h: Char; t: string; o: Boolean; end;\nvar r: TR;'),
    ('declared several per line', 'r.a := 1; r.b := 2; r.c := 3; RI(r.a + r.b + r.c);', 'type TR = record a, b: Integer; c: Integer; end;\nvar r: TR;'),
    ('in a variable', 'r.a := 1; RI(r.a);', 'var r: record a: Integer; end;'),
    ('two in a variable list', 'r.a := 1; q.a := 2; RI(r.a + q.a);', 'var r, q: record a: Integer; end;'),
    ('in a record', 'r.i.a := 1; RI(r.i.a);', 'type TR = record i: record a: Integer; end; end;\nvar r: TR;'),
    ('in an array', 'a[1].x := 1; RI(a[1].x);', 'var a: array[0..1] of record x: Integer; end;'),
    ('in a dynamic array', 'SetLength(a, 1); a[0].x := 1; RI(a[0].x);', 'var a: array of record x: Integer; end;'),
    ('packed', 'r.a := 1; RI(r.a);', 'type TR = packed record a: Byte; b: Integer; end;\nvar r: TR;'),
    ('packed in a field', 'r.i.a := 1; RI(r.i.a);', 'type TR = record i: packed record a: Byte; end; end;\nvar r: TR;'),
    ('packed in a variable', 'r.a := 1; RI(r.a);', 'var r: packed record a: Byte; end;'),
    ('function result field', 'RS(F.s);', "type TR = record s: string; end;\nfunction F: TR;\nbegin\n  Result.s := 'a';\nend;"),
    ('function result char', "RC(F.s[1]);", "type TR = record s: string; end;\nfunction F: TR;\nbegin\n  Result.s := 'a';\nend;"),
    ('function result as an argument', 'RI(G(F.a));', 'type TR = record a: Integer; end;\nfunction F: TR;\nbegin\n  Result.a := 2;\nend;\nfunction G(x: Integer): Integer;\nbegin\n  Result := x + 1;\nend;'),
    ('function result after a parameter list', 'RI(F(1).a);', 'type TR = record a: Integer; end;\nfunction F(x: Integer): TR;\nbegin\n  Result.a := x;\nend;'),
]:
    add(N('record ' + name, body, decl))

for name, body, decl, *k in [
    ('function result deep field', 'RI(F.i.a);', 'type TI = record a: Integer; end;\n  TR = record i: TI; end;\nfunction F: TR;\nbegin\n  Result.i.a := 2;\nend;'),
    ('function result static element', 'RI(F.v[1]);', 'type TR = record v: array[0..1] of Integer; end;\nfunction F: TR;\nbegin\n  Result.v[1] := 2;\nend;'),
    ('function result dynamic element', 'RI(F.d[0]);', 'type TR = record d: array of Integer; end;\nfunction F: TR;\nbegin\n  SetLength(Result.d, 1);\n  Result.d[0] := 2;\nend;'),
    ('empty', 'RI(1);', 'type TR = record end;\nvar r: TR;'),
    ('last field without semicolon', 'r.a := 1; RI(r.a);', 'type TR = record a: Integer end;\nvar r: TR;'),
    ('field twice', 'RI(1);', 'type TR = record a: Integer; a: Byte; end;'),
    ('field twice in a list', 'RI(1);', 'type TR = record a, a: Integer; end;'),
    ('field in another case', 'RI(1);', 'type TR = record a: Integer; A: Byte; end;'),
    ('field named as a type', 'r.Integer := 1; RI(r.Integer);', 'type TR = record Integer: Integer; end;\nvar r: TR;'),
    ('field named as a keyword', 'RI(1);', 'type TR = record begin: Integer; end;'),
    ('variant part', 'r.a := 1; RI(r.b);', 'type TR = record case Integer of 0: (a: Integer); 1: (b: Integer); end;\nvar r: TR;'),
    ('method', 'RI(1);', 'type TR = record procedure P; end;'),
    ('compare', 'RB(r = q);', 'type TR = record a: Integer; end;\nvar r, q: TR;'),
    ('add', 'r := r + q;', 'type TR = record a: Integer; end;\nvar r, q: TR;'),
    ('self reference', 'RI(1);', 'type TR = record n: TR; end;'),
    ('forward to a later type', 'RI(1);', 'type TR = record n: TQ; end;\n  TQ = Integer;'),
    ('field of another shape', 'r := q;', 'type TR = record a: Integer; end;\n  TQ = record a: Integer; end;\nvar r: TR; q: TQ;'),
    ('anonymous records', 'r.a := 1; q := r;', 'var r: record a: Integer; end;\n  q: record a: Integer; end;'),
    ('const with a record value', 'RI(C.a);', 'type TR = record a: Integer; end;\nconst C: TR = (a: 1);'),
    ('typed constant', 'RI(C);', 'const C: Integer = 1;'),
    ('initialized variable', 'RI(x);', 'var x: Integer = 1;'),
    ('object type', 'RI(1);', 'type TO = object a: Integer; end;'),
    ('class type', 'RI(1);', 'type TC = class a: Integer; end;'),
    ('pointer type', 'RI(1);', 'type TP = ^Integer;'),
    ('subrange type', 'x := 1; RI(x);', 'type TP = 0..5;\nvar x: TP;'),
    ('string with a length', "x := 'a'; RS(x);", 'var x: string[5];'),
    ('type type', 'x := 1; RI(x);', 'type TP = type Integer;\nvar x: TP;'),
    ('file type', 'RI(1);', 'var x: file;'),
    ('class of', 'RI(1);', 'type TC = class of TObject;'),
]:
    add(A('record ' + name, body, decl))

# ---- arrays ---------------------------------------------------------------------------------------------------------

for name, body, decl, *k in [
    ('static, from zero', 'a[0] := 1; a[2] := 3; RI(a[0] + a[2]); RI(Length(a)); RI(Low(a)); RI(High(a));', 'var a: array[0..2] of Integer;'),
    ('static, from one', 'a[1] := 1; a[3] := 3; RI(a[1] + a[3]); RI(Length(a)); RI(Low(a)); RI(High(a));', 'var a: array[1..3] of Integer;'),
    ('static, negative bounds', 'a[-1] := 1; a[1] := 3; RI(a[-1] + a[1]); RI(Length(a)); RI(Low(a)); RI(High(a));', 'var a: array[-1..1] of Integer;'),
    ('static, one element', 'a[5] := 1; RI(a[5]); RI(Length(a));', 'var a: array[5..5] of Integer;'),
    ('static, const bounds', 'a[1] := 1; a[2] := 2; RI(a[C]); RI(High(a));', 'const C = 2;\nvar a: array[1..C] of Integer;'),
    ('static, const expression bounds', 'a[2] := 2; RI(a[2]); RI(High(a));', 'const C = 2;\nvar a: array[0..C + 1] of Integer;'),
    ('static, variable index', 'for i := 1 to 3 do a[i] := i * i; for i := 3 downto 1 do RI(a[i]);', 'var a: array[1..3] of Integer; i: Integer;'),
    ('static, index with an offset', 'i := 2; a[i - 1] := 1; a[i + 1] := 3; RI(a[1] + a[3]);', 'var a: array[1..3] of Integer; i: Integer;'),
    ('static, int64 variable index', 'i := 2; a[i] := 2; RI(a[i]);', 'var a: array[1..3] of Integer; i: Int64;'),
    ('static, byte variable index', 'i := 2; a[i] := 2; RI(a[i]);', 'var a: array[1..3] of Integer; i: Byte;'),
    ('static, enum bounds', 'a[e1] := 1; RI(a[e1]); RI(Length(a));', 'type TE = (e0, e1, e2);\nvar a: array[e0..e2] of Integer;'),
    ('static, enum variable index', 'e := e1; a[e] := 1; RI(a[e1]);', 'type TE = (e0, e1, e2);\nvar a: array[e0..e2] of Integer; e: TE;'),
    ('static, enum type index', 'a[e1] := 1; RI(a[e1]); RI(Length(a));', 'type TE = (e0, e1, e2);\nvar a: array[TE] of Integer;'),
    ('static, inline enum index', 'a[b] := 1; RI(a[b]); RI(Length(a));', 'var a: array[(x, b, c)] of Integer;'),
    ('static, boolean type index', 'a[True] := 1; RI(a[True]); RI(Length(a));', 'var a: array[Boolean] of Integer;'),
    ('static of strings', "a[1] := 'x'; a[2] := a[1] + 'y'; RS(a[2]);", 'var a: array[1..2] of string;'),
    ('static of records', 'a[1].x := 5; RI(a[1].x);', 'type TR = record x: Integer; end;\nvar a: array[1..2] of TR;'),
    ('static two dimensions', 'a[1][2] := 5; RI(a[1][2]); RI(Length(a)); RI(Length(a[1]));', 'var a: array[1..2] of array[1..3] of Integer;'),
    ('static in a type', 'a[1][2] := 5; b := a; b[1][2] := 6; RI(a[1][2]); RI(b[1][2]);', 'type TV = array[1..3] of Integer;\n  TM = array[1..2] of TV;\nvar a, b: TM;'),
    ('static three dimensions', 'a[1][2][3] := 5; RI(a[1][2][3]);', 'var a: array[1..2] of array[1..2] of array[1..3] of Integer;'),
    ('dynamic', 'SetLength(a, 3); a[2] := 5; RI(a[2]); RI(Length(a)); RI(Low(a)); RI(High(a));', 'var a: array of Integer;'),
    ('dynamic, empty', 'RI(Length(a)); RI(High(a));', 'var a: array of Integer;'),
    ('dynamic, cleared', 'SetLength(a, 3); SetLength(a, 0); RI(Length(a));', 'var a: array of Integer;'),
    ('dynamic, grown keeps', 'SetLength(a, 1); a[0] := 5; SetLength(a, 3); RI(a[0]); RI(a[2]);', 'var a: array of Integer;'),
    ('dynamic, shrunk keeps', 'SetLength(a, 3); a[0] := 5; SetLength(a, 1); RI(a[0]); RI(Length(a));', 'var a: array of Integer;'),
    ('dynamic, shared', 'SetLength(a, 1); b := a; b[0] := 5; RI(a[0]);', 'var a, b: array of Integer;'),
    ('dynamic, type shared', 'SetLength(a, 1); b := a; b[0] := 5; RI(a[0]);', 'type TA = array of Integer;\nvar a, b: TA;'),
    ('dynamic of strings', "SetLength(a, 2); a[1] := 'x'; RS(a[0]); RS(a[1]);", 'var a: array of string;'),
    ('dynamic of records', "SetLength(a, 2); a[1].s := 'x'; RS(a[1].s);", 'type TR = record s: string; end;\nvar a: array of TR;'),
    ('dynamic of static', 'SetLength(a, 2); a[1][1] := 5; RI(a[1][1]);', 'var a: array of array[0..1] of Integer;'),
    ('static of dynamic', 'SetLength(a[1], 2); a[1][1] := 5; RI(a[1][1]); RI(Length(a[0]));', 'var a: array[0..1] of array of Integer;'),
    ('dynamic two dimensions', 'SetLength(a, 2); SetLength(a[1], 3); a[1][2] := 5; RI(a[1][2]); RI(Length(a[0]));', 'var a: array of array of Integer;'),
    ('dynamic three dimensions', 'SetLength(a, 1); SetLength(a[0], 1); SetLength(a[0][0], 1); a[0][0][0] := 5; RI(a[0][0][0]);', 'var a: array of array of array of Integer;'),
    ('dynamic jagged', 'SetLength(a, 2); SetLength(a[0], 1); SetLength(a[1], 2); RI(Length(a[0])); RI(Length(a[1]));', 'type TM = array of array of Integer;\nvar a: TM;'),
    ('dynamic of a named dynamic', 'SetLength(a, 1); SetLength(a[0], 1); a[0][0] := 5; RI(a[0][0]);', 'type TV = array of Integer;\nvar a: array of TV;'),
    ('element of a byte array', 'SetLength(a, 1); a[0] := 200; RI(a[0]);', 'var a: array of Byte;'),
    ('element of a boolean array', 'SetLength(a, 1); a[0] := True; RB(a[0]);', 'var a: array of Boolean;'),
    ('element of a set array', 'SetLength(a, 1); a[0] := [1]; RB(1 in a[0]);', 'type TS = set of Byte;\nvar a: array of TS;'),
    ('element of a double array', 'SetLength(a, 1); a[0] := 1.5; RF(a[0]);', 'var a: array of Double;'),
    ('char from an array of strings', "SetLength(a, 1); a[0] := 'xy'; RC(a[0][2]);", 'var a: array of string;'),
    ('swap with a temporary', 'a[0] := 1; a[1] := 2; t := a[0]; a[0] := a[1]; a[1] := t; RI(a[0]); RI(a[1]);', 'var a: array[0..1] of Integer; t: Integer;'),
    ('sum', 's := 0; for i := 0 to 9 do a[i] := i; for i := 0 to 9 do s := s + a[i]; RI(s);', 'var a: array[0..9] of Integer; s, i: Integer;'),
    ('packed array', 'a[1] := 1; RI(a[1]);', 'var a: packed array[0..1] of Byte;'),
    ('packed dynamic array', 'SetLength(a, 1); a[0] := 1; RI(a[0]);', 'var a: packed array of Byte;'),
    ('packed in a type', 'a[1] := 1; RI(a[1]);', 'type TA = packed array[0..1] of Byte;\nvar a: TA;'),
    ('array alias', 'a[1] := 1; RI(a[1]);', 'type TA = array[0..1] of Byte;\n  TB = TA;\nvar a: TB;'),
    ('array of an alias', 'a[1] := 1; RI(a[1]);', 'type TI = Integer;\n  TA = array[0..1] of TI;\nvar a: TA;'),
    ('low and high of a type', 'RI(Low(a)); RI(High(a)); RI(Length(a));', 'var a: array[3..7] of Byte;'),
    ('hex bounds', 'RI(High(a));', 'var a: array[$1..$A] of Byte;'),
    ('byte bounds', 'RI(High(a));', 'var a: array[0..3] of Byte;'),
    ('bounds of an enum of 300 members', 'a[m299] := 1; RI(a[m299]); RI(Length(a));', 'type TB = (' + ',\n'.join(f'm{i}' for i in range(300)) + ');\nvar a: array[m0..m299] of Byte;'),
]:
    add(N('array ' + name, body, decl))

for name, body, decl, *k in [
    ('copy of a dynamic array', 'SetLength(a, 2); a[1] := 5; b := Copy(a, 0, 2); b[1] := 6; RI(a[1]); RI(b[1]);', 'type TA = array of Integer;\nvar a, b: TA;'),
    ('cardinal cast past a longint', 'RI(1);', 'var a: array[0..Cardinal(4000000000)] of Byte;'),
    ('int64 cast past a longint', 'RI(1);', 'var a: array[0..Int64(5000000000)] of Byte;'),
    ('uint64 cast past a longint', 'RI(1);', 'var a: array[0..UInt64(5000000000)] of Byte;'),
    ('byte cast bounds', 'RI(Low(a)); RI(High(a));', 'var a: array[Byte(1)..Byte(3)] of Byte;'),
    ('shortint cast bounds', 'RI(Low(a)); RI(High(a));', 'var a: array[ShortInt(-1)..ShortInt(3)] of Byte;'),
    ('word cast bounds', 'RI(Low(a)); RI(High(a));', 'var a: array[Word(1)..Word(3)] of Byte;'),
    ('smallint cast bounds', 'RI(Low(a)); RI(High(a));', 'var a: array[SmallInt(-1)..SmallInt(3)] of Byte;'),
    ('cardinal cast bounds', 'RI(Low(a)); RI(High(a));', 'var a: array[Cardinal(1)..Cardinal(3)] of Byte;'),
    ('int64 cast bounds', 'RI(Low(a)); RI(High(a));', 'var a: array[Int64(1)..Int64(3)] of Byte;'),
    ('uint64 cast bounds', 'RI(Low(a)); RI(High(a));', 'var a: array[UInt64(1)..UInt64(3)] of Byte;'),
    ('comma dimensions', 'a[1, 2] := 5; RI(a[1, 2]);', 'var a: array[1..2, 1..3] of Integer;'),
    ('integer type index', 'RI(1);', 'var a: array[Byte] of Integer;'),
    ('char type index', 'RI(1);', 'var a: array[Char] of Integer;'),
    ('char bounds', "a['b'] := 1; RI(a['b']);", "var a: array['a'..'c'] of Integer;"),
    ('boolean bounds', 'a[True] := 1; RI(a[True]);', 'var a: array[False..True] of Integer;'),
    ('float bound', 'RI(1);', 'var a: array[0..1.5] of Integer;'),
    ('float start', 'RI(1);', 'var a: array[1.5..2] of Integer;'),
    ('string bound', 'RI(1);', "var a: array[0..'x'] of Integer;"),
    ('inverted bounds', 'RI(1);', 'var a: array[5..1] of Integer;'),
    ('empty bounds', 'RI(High(a));', 'var a: array[1..0] of Integer;'),
    ('huge', 'RI(1);', 'var a: array[0..2147483647] of Integer;'),
    ('past a longint', 'RI(1);', 'var a: array[0..2147483648] of Integer;'),
    ('past a cardinal', 'RI(1);', 'var a: array[0..4294967296] of Integer;'),
    ('negative past a longint', 'RI(1);', 'var a: array[-2147483649..0] of Integer;'),
    ('a variable as a bound', 'RI(1);', 'var i: Integer;\n  a: array[0..i] of Integer;'),
    ('other enum as an index', 'a[f1] := 1;', 'type TE = (e0, e1);\n  TF = (f0, f1);\nvar a: array[TE] of Integer;'),
    ('integer index on an enum array', 'a[1] := 1; RI(a[e1]);', 'type TE = (e0, e1);\nvar a: array[TE] of Integer;'),
    ('anonymous arrays assigned', 'SetLength(a, 1); b := a; RI(Length(b));', 'var a: array of Integer;\n  b: array of Integer;'),
    ('named and anonymous assigned', 'SetLength(a, 1); b := a; RI(Length(b));', 'type TA = array of Integer;\nvar a: TA;\n  b: array of Integer;'),
    ('two named assigned', 'SetLength(a, 1); b := a; RI(Length(b));', 'type TA = array of Integer;\n  TB = array of Integer;\nvar a: TA;\n  b: TB;'),
    ('two static assigned', 'a[0] := 1; b := a; RI(b[0]);', 'type TA = array[0..1] of Integer;\n  TB = array[0..1] of Integer;\nvar a: TA;\n  b: TB;'),
    ('static of another size assigned', 'b := a;', 'var a: array[0..1] of Integer;\n  b: array[0..2] of Integer;'),
    ('dynamic to static assigned', 'b := a;', 'var a: array of Integer;\n  b: array[0..1] of Integer;'),
    ('static to dynamic assigned', 'b := a;', 'var a: array[0..1] of Integer;\n  b: array of Integer;'),
    ('compare dynamic with nil', 'RB(a = nil);', 'var a: array of Integer;'),
    ('compare two dynamic', 'RB(a = b);', 'type TA = array of Integer;\nvar a, b: TA;', None),
    ('setlength of a static', 'SetLength(a, 1);', 'var a: array[0..1] of Integer;'),
    ('setlength with a float', 'SetLength(a, 1.5);', 'var a: array of Integer;'),
    ('setlength of a constant', "SetLength('a', 1);", ''),
    ('setlength with two dimensions', 'SetLength(a, 2, 2); RI(Length(a[1]));', 'var a: array of array of Integer;'),
    ('length of an integer', 'RI(Length(i));', 'var i: Integer;'),
    ('field on an element', 'a[0].x := 1;', 'var a: array[0..1] of Integer;'),
    ('array as a value parameter of integer', 'P(a);', 'var a: array[0..1] of Integer;\nprocedure P(x: Integer);\nbegin\nend;'),
    ('element count from a function', 'RI(1);', 'function F: Integer;\nbegin\n  Result := 1;\nend;\nvar a: array[0..F] of Integer;'),
    ('of nothing', 'RI(1);', 'var a: array of ;'),
    ('without of', 'RI(1);', 'var a: array[0..1];'),
    ('without bounds or of', 'RI(1);', 'var a: array;'),
    ('of an unknown', 'RI(1);', 'var a: array of TNothing;'),
    ('of a variable', 'RI(1);', 'var i: Integer;\n  a: array of i;'),
    ('dynamic of unknown in a list', 'RI(1);', 'var a, b: array of TNothing;'),
    ('static of a const array', 'a[0] := 1; RI(a[0]);', 'const C = 1;\nvar a: array[0..C] of Integer;'),
    ('a type as an index', 'a[Integer] := 1;', 'var a: array[0..1] of Integer;'),
    ('nil as an index', 'a[nil] := 1;', 'var a: array[0..1] of Integer;'),
    ('set as an index', 'a[[1]] := 1;', 'var a: array[0..1] of Integer;'),
]:
    add(A('array ' + name, body, decl, known=k[0] if k else None))

# Delphi takes a constant index past the bounds and writes there: no judge
add(S('array index out of the bounds, constant', 'a[5] := 1; RI(1);', 'var a: array[0..1] of Integer;'))
add(S('array index below the bounds, constant', 'a[-1] := 1; RI(1);', 'var a: array[0..1] of Integer;'))
add(S('array index out of the bounds, variable', 'i := 5; a[i] := 1; RI(1);', 'var a: array[0..1] of Integer; i: Integer;'))
add(S('array dynamic index out of the bounds', 'SetLength(a, 1); i := 1; a[i] := 1; RI(1);', 'var a: array of Integer; i: Integer;'))
add(S('array dynamic nil index', 'a[0] := 1; RI(1);', 'var a: array of Integer;'))
add(S('array string index out of the bounds', "s := 'a'; i := 2; s[i] := 'b'; RI(1);", 'var s: string; i: Integer;'))
add(S('array string read out of the bounds', "s := 'a'; i := 2; RC(s[i]);", 'var s: string; i: Integer;'))
add(S('array string read at zero', "s := 'a'; i := 0; RC(s[i]);", 'var s: string; i: Integer;'))

# ---- sets -----------------------------------------------------------------------------------------------------------

SETB = 'type TS = set of Byte;\nvar s, t: TS;\n'
SETE = 'type TE = (e0, e1, e2, e3);\n  TS = set of TE;\nvar s, t: TS; x: TE;\n'
SETC = 'type TS = set of Char;\nvar s, t: TS; c: Char;\n'
for name, body, decl, *k in [
    ('of byte', 's := [1, 2]; RB(1 in s); RB(3 in s);', SETB),
    ('of byte, bounds', 's := [0, 255]; RB(0 in s); RB(255 in s); RB(1 in s); RB(254 in s);', SETB),
    ('empty', 's := []; RB(1 in s); RB(s = []);', SETB),
    ('range', 's := [2..4]; RB(1 in s); RB(2 in s); RB(4 in s); RB(5 in s);', SETB),
    ('range and items', 's := [1, 3..5, 7]; RB(1 in s); RB(2 in s); RB(4 in s); RB(7 in s); RB(6 in s);', SETB),
    ('inverted range is empty', 's := [5..2]; RB(s = []);', SETB),
    ('one element range', 's := [3..3]; RB(3 in s); RB(2 in s);', SETB),
    ('whole range', 's := [0..255]; RB(0 in s); RB(255 in s);', SETB),
    ('const bounds', 's := [A..B]; RB(2 in s); RB(5 in s);', 'const A = 1;\n  B = 3;\n' + SETB),
    ('union', 's := [1]; t := [2]; s := s + t; RB(1 in s); RB(2 in s);', SETB),
    ('difference', 's := [1, 2]; t := [2]; s := s - t; RB(1 in s); RB(2 in s);', SETB),
    ('intersection', 's := [1, 2]; t := [2, 3]; s := s * t; RB(1 in s); RB(2 in s); RB(3 in s);', SETB),
    ('union with a literal', 's := [1]; s := s + [2]; RB(2 in s);', SETB),
    ('difference with a literal', 's := [1, 2]; s := s - [2]; RB(2 in s);', SETB),
    ('intersection with a literal', 's := [1, 2]; s := s * [2]; RB(1 in s); RB(2 in s);', SETB),
    ('equal', 's := [1]; t := [1]; RB(s = t); t := [2]; RB(s = t); RB(s <> t);', SETB),
    ('subset', 's := [1]; t := [1, 2]; RB(s <= t); RB(t <= s);', SETB),
    ('superset', 's := [1]; t := [1, 2]; RB(s >= t); RB(t >= s);', SETB),
    ('in with a variable', 's := [1]; i := 1; RB(i in s); i := 2; RB(i in s);', SETB + 'var i: Integer;'),
    ('in with a literal set', 'i := 2; RB(i in [1, 2]); RB(i in [3..5]); RB(i in []);', 'var i: Integer;'),
    ('not in', 's := [1]; RB(not (2 in s));', SETB),
    ('include', 's := []; Include(s, 1); RB(1 in s);', SETB, None),
    ('exclude', 's := [1, 2]; Exclude(s, 1); RB(1 in s); RB(2 in s);', SETB, None),
    ('of enum', 's := [e1, e3]; RB(e1 in s); RB(e2 in s);', SETE),
    ('of enum, range', 's := [e1..e2]; RB(e0 in s); RB(e1 in s); RB(e2 in s); RB(e3 in s);', SETE),
    ('of enum, variable', 's := [e1]; x := e1; RB(x in s); x := e2; RB(x in s);', SETE),
    ('of enum, include', 's := []; Include(s, e2); RB(e2 in s);', SETE),
    ('of enum, union', 's := [e0]; t := [e1]; s := s + t; RB(e1 in s);', SETE),
    ('of enum, inverted range', 's := [e2..e0]; RB(s = []);', SETE),
    ('of char', "s := ['a', 'b']; RB('a' in s); RB('c' in s);", SETC, None, True),
    ('of char, range', "s := ['a'..'c']; RB('b' in s); RB('d' in s);", SETC, None, True),
    ('of char, variable', "s := ['a']; c := 'a'; RB(c in s);", SETC, None, True),
    ('of char, union', "s := ['a']; s := s + ['b']; RB('b' in s);", SETC, None, True),
    ('of char, literal', "c := 'x'; RB(c in ['a'..'z']); RB(c in ['0'..'9']);", 'var c: Char;'),
    ('of char, ranges and items', "c := '5'; RB(c in ['a'..'z', '0'..'9', '_']);", 'var c: Char;'),
    ('of ansichar', "s := ['a']; RB('a' in s); RB('b' in s);", 'type TS = set of AnsiChar;\nvar s: TS;'),
    ('of boolean', 's := [True]; RB(True in s); RB(False in s);', 'type TS = set of Boolean;\nvar s: TS;'),
    ('as a value parameter', 's := [1]; P(s); RB(1 in s);', SETB + 'procedure P(x: TS);\nbegin\n  RB(1 in x);\n  x := [];\nend;'),
    ('as a var parameter', 's := [1]; P(s); RB(1 in s);', SETB + 'procedure P(var x: TS);\nbegin\n  x := [];\nend;'),
    ('as a const parameter', 'P([1, 2]);', SETB + 'procedure P(const x: TS);\nbegin\n  RB(2 in x);\nend;'),
    ('in a record', 'r.s := [1]; RB(1 in r.s);', 'type TS = set of Byte;\n  TR = record s: TS; end;\nvar r: TR;'),
    ('in an array', 'a[1] := [1]; RB(1 in a[1]);', 'type TS = set of Byte;\nvar a: array[0..1] of TS;'),
    ('a variable in a set literal', 'i := 3; s := [i]; RB(3 in s);', SETB + 'var i: Integer;'),
    ('an expression in a set literal', 'i := 3; s := [i + 1]; RB(4 in s);', SETB + 'var i: Integer;'),
    ('a variable bound in a set literal', 'i := 3; s := [i..5]; RB(4 in s);', SETB + 'var i: Integer;'),
    ('an anonymous set', 's := [1]; RB(1 in s);', 'var s: set of Byte;'),
    ('an inline enum set', 's := [b]; RB(b in s);', 'var s: set of (a, b);'),
    ('packed set', 's := [1]; RB(1 in s);', 'type TS = packed set of Byte;\nvar s: TS;'),
]:
    if len(k) > 1:
        # a set of the wide Char is a set of its low bytes in Delphi, and refused by the script
        add(A('set ' + name + ', wide', body, decl, guard='UNICODE'))
        add(N('set ' + name, body, decl, guard='!UNICODE'))
    else:
        add(A('set ' + name, body, decl, known=k[0] if k else None))

for name, body, decl, *k in [
    ('of integer', 'RI(1);', 'type TS = set of Integer;'),
    ('of word', 'RI(1);', 'type TS = set of Word;'),
    ('of string', 'RI(1);', 'type TS = set of string;'),
    ('of a record', 'RI(1);', 'type TR = record a: Integer; end;\n  TS = set of TR;'),
    ('of unknown', 'RI(1);', 'type TS = set of TNothing;'),
    ('of a subrange', 's := [1]; RB(1 in s);', 'type TS = set of 0..5;\nvar s: TS;'),
    ('element too big', 's := [256];', 'type TS = set of Byte;\nvar s: TS;'),
    ('element below', 's := [-1];', 'type TS = set of Byte;\nvar s: TS;'),
    ('range too long', 's := [0..256];', 'type TS = set of Byte;\nvar s: TS;'),
    ('wrong element type', "s := ['a'];", 'type TS = set of Byte;\nvar s: TS;'),
    ('float element', 's := [1.5];', 'type TS = set of Byte;\nvar s: TS;'),
    ('other enum', 's := [f0];', 'type TE = (e0, e1);\n  TF = (f0, f1);\n  TS = set of TE;\nvar s: TS;'),
    ('float bound', 's := [1.5..2];', 'type TS = set of Byte;\nvar s: TS;'),
    ('mixed bounds', "s := [1..'a'];", 'type TS = set of Byte;\nvar s: TS;'),
    ('mixed enum bounds', 's := [e0..f1];', 'type TE = (e0, e1);\n  TF = (f0, f1);\n  TS = set of TE;\nvar s: TS;'),
    ('unclosed', 's := [1;', 'type TS = set of Byte;\nvar s: TS;'),
    ('space separated', 's := [1 2];', 'type TS = set of Byte;\nvar s: TS;'),
    ('in with a string', "RB('ab' in ['a']);", ''),
    ('in with a float', 'RB(1.5 in [1]);', ''),
    ('in with an integer right', 'RB(1 in 1);', ''),
    ('other enum in', 's := [e0]; RB(f0 in s);', 'type TE = (e0, e1);\n  TF = (f0, f1);\n  TS = set of TE;\nvar s: TS;'),
    ('set to integer', 'i := s;', 'type TS = set of Byte;\nvar s: TS; i: Integer;'),
    ('integer to set', 's := 1;', 'type TS = set of Byte;\nvar s: TS;'),
    ('other set', 's := t; RI(1);', 'type TS = set of Byte;\n  TT = set of Byte;\nvar s: TS; t: TT;', None),
    ('other set of enum', 's := t; RI(1);', 'type TE = (e0, e1);\n  TS = set of TE;\n  TT = set of TE;\nvar s: TS; t: TT;', None),
    ('include a char in a set of byte', "Include(s, 'a');", 'type TS = set of Byte;\nvar s: TS;'),
    ('include a char in a set of enum', "Include(s, 'a');", 'type TE = (e0, e1);\n  TS = set of TE;\nvar s: TS;'),
    ('include wrong element', 'Include(s, e0);', 'type TE = (e0, e1);\n  TS = set of Byte;\nvar s: TS;'),
    ('compare with lesser', 'RB(s < t);', 'type TS = set of Byte;\nvar s, t: TS;'),
    ('multiplied by an integer', 's := s * 2;', 'type TS = set of Byte;\nvar s: TS;'),
    ('set literal alone as a statement', '[1];', ''),
]:
    add(A('set ' + name, body, decl, known=k[0] if k else None))

# ---- enumerations, aliases ------------------------------------------------------------------------------------------

E3 = 'type TE = (e0, e1, e2);\nvar e, f: TE;\n'
for name, body, decl, *k in [
    ('ord', 'e := e2; RI(Ord(e)); RI(Ord(e1));', E3),
    ('compare', 'e := e1; RB(e = e1); RB(e <> e1); RB(e < e2); RB(e > e0); RB(e <= e1); RB(e >= e2);', E3),
    ('succ and pred', 'e := e1; RI(Ord(Succ(e))); RI(Ord(Pred(e)));', E3),
    ('cast from integer', 'e := TE(2); RI(Ord(e));', E3),
    ('cast to integer', 'e := e2; RI(Integer(e));', E3),
    ('assign', 'e := e1; f := e; e := e2; RI(Ord(f));', E3),
    ('low and high', 'RI(Ord(Low(TE))); RI(Ord(High(TE)));', E3),
    ('low and high of a variable', 'RI(Ord(Low(e))); RI(Ord(High(e)));', E3),
    ('inline in a variable', 'x := b; RI(Ord(x));', 'var x: (a, b, c);'),
    ('case of the name', 'e := E1; RI(Ord(e));', E3),
    ('as a parameter', 'P(e1);', E3 + 'procedure P(x: TE);\nbegin\n  RI(Ord(x));\nend;'),
    ('as a constant', 'RI(Ord(C));', E3 + 'const C = e2;'),
    ('of one', 'x := o; RI(Ord(x));', 'type TO = (o);\nvar x: TO;'),
    ('of 300 members', 'x := m299; RI(Ord(x));', 'type TB = (' + ',\n'.join(f'm{i}' for i in range(300)) + ');\nvar x: TB;'),
    ('boolean as an enumeration', 'b := True; RI(Ord(b)); RB(Succ(False)); RB(Pred(True));', 'var b: Boolean;'),
    ('boolean high and low', 'RB(Low(Boolean)); RB(High(Boolean));', ''),
    ('alias', 'x := 1; RI(x);', 'type TI = Integer;\nvar x: TI;'),
    ('alias of an alias', 'x := 1; RI(x);', 'type TI = Integer;\n  TJ = TI;\nvar x: TJ;'),
    ('alias mixes', 'x := 1; y := x; x := y + 1; RI(x);', 'type TI = Integer;\nvar x: TI; y: Integer;'),
    ('alias of a string', "x := 'a'; RS(x + 'b');", 'type TI = string;\nvar x: TI;'),
    ('alias of a record', 'x.a := 1; y := x; RI(y.a);', 'type TR = record a: Integer; end;\n  TI = TR;\nvar x: TI; y: TR;'),
    ('alias of an enum', 'x := e1; RI(Ord(x));', E3 + 'type TI = TE;\nvar x: TI;'),
    ('alias of a set', 'x := [1]; RB(1 in x);', 'type TS = set of Byte;\n  TI = TS;\nvar x: TI;'),
    ('alias of an array', 'SetLength(x, 1); RI(Length(x));', 'type TA = array of Integer;\n  TI = TA;\nvar x: TI;'),
    ('alias as a var argument', 'x := 1; P(x); RI(x);', 'type TI = Integer;\nvar x: TI;\nprocedure P(var y: Integer);\nbegin\n  y := 2;\nend;'),
    ('alias in a parameter', 'P(1);', 'type TI = Integer;\nprocedure P(y: TI);\nbegin\n  RI(y);\nend;'),
    ('alias as a result', 'RI(F);', 'type TI = Integer;\nfunction F: TI;\nbegin\n  Result := 1;\nend;'),
    ('alias as a cast', 'RI(TI(1.0 < 2));', 'type TI = Integer;'),
    ('several type blocks', 'x := 1; y := 2; RI(x + y);', 'type TA = Integer;\ntype TB = Byte;\nvar x: TA;\nvar y: TB;'),
    ('type uses an earlier one', 'x[0].a := 1; RI(x[0].a);', 'type TR = record a: Integer; end;\n  TA = array[0..1] of TR;\nvar x: TA;'),
    ('variable hides a type', 'RI(1);', 'var Word: Integer;'),
    ('variable hides a host routine', 'Length := 1; RI(Length);', 'var Length: Integer;'),
    ('variable hides a host constant', 'erCustomError := 1; RI(erCustomError);', 'var erCustomError: Integer;'),
    ('const hides a host constant', 'RI(erCustomError);', 'const erCustomError = 1;'),
    ('type hides a host type', 'x := 1; RI(x);', 'type TObject = Integer;\nvar x: TObject;'),
    ('member hides a host constant', 'x := erCustomError; RI(Ord(x));', 'type TE = (a, erCustomError);\nvar x: TE;'),
]:
    add(A('names ' + name, body, decl))

# enumerations with values, measured with Delphi 13.2: a member without one is the one before plus 1, a for
# runs over every ordinal value between Low and High, Succ gives the next one; the size is the least of 1, 2
# and 4 bytes that holds Low..High, signed below 0, at least what $Z or $MINENUMSIZE asks
TG = 'type TG = (gA = 1, gB = 5, gC, gD = 10);\nvar g: TG; n: Integer;\n'
for name, body, decl in [
    ('with gaps', 'RI(Ord(gA)); RI(Ord(gB)); RI(Ord(gC)); RI(Ord(gD)); RI(Ord(Low(TG))); RI(Ord(High(TG)));', TG),
    ('a for over the gaps', 'n := 0; for g := Low(TG) to High(TG) do Inc(n); RI(n);', TG),
    ('a downto over the gaps', 'n := 0; for g := High(TG) downto Low(TG) do Inc(n); RI(n);', TG),
    ('succ and pred over a gap', 'g := gA; g := Succ(g); RI(Ord(g)); g := Pred(gA); RI(Ord(g)); g := gB; Inc(g); RI(Ord(g));', TG),
    ('low and high of a variable', 'RI(Ord(Low(g))); RI(Ord(High(g)));', TG),
    ('negative', 'e := cm1; RI(Ord(e)); RB(e < c1); RI(Ord(Low(TM))); RI(Ord(High(TM)));', 'type TM = (cm1 = -1, c1 = 1);\nvar e: TM;'),
    ('all negative', 'RI(Ord(Low(TN))); RI(Ord(High(TN))); e := nb; RI(Ord(e)); RI(SizeOf(e));', 'type TN = (na = -5, nb = -2);\nvar e: TN;'),
    ('size 0..255', 'RI(SizeOf(x));', 'type TA = (a0 = 0, a1 = 255);\nvar x: TA;'),
    ('size 0..256', 'RI(SizeOf(x));', 'type TA = (a0 = 0, a1 = 256);\nvar x: TA;'),
    ('size -1..1', 'RI(SizeOf(x));', 'type TA = (a0 = -1, a1 = 1);\nvar x: TA;'),
    ('size -128..127', 'RI(SizeOf(x));', 'type TA = (a0 = -128, a1 = 127);\nvar x: TA;'),
    ('size -129..0', 'RI(SizeOf(x));', 'type TA = (a0 = -129, a1 = 0);\nvar x: TA;'),
    ('size 0..65535', 'RI(SizeOf(x));', 'type TA = (a0 = 0, a1 = 65535);\nvar x: TA;'),
    ('size 0..65536', 'RI(SizeOf(x));', 'type TA = (a0 = 0, a1 = 65536);\nvar x: TA;'),
    ('size -32768..0', 'RI(SizeOf(x));', 'type TA = (a0 = -32768, a1 = 0);\nvar x: TA;'),
    ('size -32769..0', 'RI(SizeOf(x));', 'type TA = (a0 = -32769, a1 = 0);\nvar x: TA;'),
    ('size of the extremes', 'x := a1; RI(Ord(x)); x := a0; RI(Ord(x)); RI(SizeOf(x));', 'type TA = (a0 = -2147483648, a1 = 2147483647);\nvar x: TA;'),
    ('duplicates', 'RI(Ord(dX)); RI(Ord(dY)); RI(Ord(dZ)); RB(dX = dY);', 'type TD = (dX = 1, dY = 1, dZ);'),
    ('from an expression', 'RI(Ord(xB)); RI(Ord(xC));', 'type TX = (xA = 3, xB = xA + 2, xC = xB * 2);'),
    ('from Ord in an expression', 'RI(Ord(xB));', 'type TX = (xA = 3, xB = Ord(xA) * 2);'),
    ('from a constant', 'RI(Ord(xA));', 'const C = 7;\ntype TX = (xA = C, xB);'),
    ('out of order', 'RI(Ord(Low(TX))); RI(Ord(High(TX))); RI(Ord(xA));', 'type TX = (xA = 5, xB = 1);'),
    ('a real value', 'RI(1);', 'type TX = (xA = 1.5, xB);'),
    ('a string value', 'RI(1);', "type TX = (xA = 'a', xB);"),
    ('in an array', 'RI(Length(a)); RI(Ord(Low(a))); RI(Ord(High(a))); a[gB] := 7; RI(a[gB]);', 'type TG = (gA = 1, gB = 5);\nvar a: array[TG] of Byte;'),
    ('in a set', 's := [gA, gB]; RB(gB in s); RB(gC in s); Include(s, gC); RB(gC in s); RI(SizeOf(s));', 'type TG = (gA = 1, gB = 5, gC);\n  TS = set of TG;\nvar s: TS;'),
    ('in a set from 8', 'RI(1);', 'type TG = (gA = 8, gB);\n  TS = set of TG;'),
    ('in a set below 0', 'RI(1);', 'type TG = (gA = -1, gB);\n  TS = set of TG;'),
    ('in a set past 255', 'RI(1);', 'type TG = (gA = 0, gB = 256);\n  TS = set of TG;'),
    ('in a case', 'e := b; case e of a: RI(1); b: RI(2); end; e := a; case e of a: RI(1); b: RI(2); end;', 'type TE = (a = -5, b = 7);\nvar e: TE;'),
    ('cast', 'e := TM(-1); RI(Ord(e)); e := TM(255); RI(Ord(e)); e := TM(1); RI(Ord(e));', 'type TM = (m = -2, n = 2);\nvar e: TM;'),
    ('as a parameter', 'P(cm1); P(c1);', 'type TM = (cm1 = -1, c1 = 1);\nprocedure P(x: TM);\nbegin\n  RI(Ord(x));\nend;'),
    ('as a constant', 'RI(Ord(C));', 'type TM = (cm1 = -1, c1 = 1);\nconst C = cm1;'),
    ('qualified', 'e := TE.e1; RI(Ord(e)); RB(e = TE.e1);', E3),
    ('qualified unknown', 'e := TE.e9;', E3),
    ('scoped', 'a := T1.Center; b := T2.L2; RI(Ord(a)); RI(Ord(b));', '{$SCOPEDENUMS ON}\ntype T1 = (Center, L1);\n  T2 = (Center, L2);\n{$SCOPEDENUMS OFF}\nvar a: T1; b: T2;'),
    ('scoped member alone', 'RI(Ord(Center));', '{$SCOPEDENUMS ON}\ntype T1 = (Center, L1);\n{$SCOPEDENUMS OFF}'),
    ('scoped beside a variable', 'Center := 1; RI(Center); RI(Ord(T1.Center));', '{$SCOPEDENUMS ON}\ntype T1 = (Center, L1);\n{$SCOPEDENUMS OFF}\nvar Center: Integer;'),
    ('scoped off again', 'RI(Ord(c));', '{$SCOPEDENUMS ON}\ntype T1 = (a, b);\n{$SCOPEDENUMS OFF}\ntype T2 = (c, d);'),
    ('scoped with values', 'RI(Ord(T1.b));', '{$SCOPEDENUMS ON}\ntype T1 = (a = 3, b = 7);\n{$SCOPEDENUMS OFF}'),
    ('min size 4', 'RI(SizeOf(x)); RI(SizeOf(y));', '{$Z4}\ntype TE = (a, b);\n{$Z1}\ntype TF = (c, d);\nvar x: TE; y: TF;'),
    ('min size 2', 'RI(SizeOf(x));', '{$MINENUMSIZE 2}\ntype TE = (a, b);\n{$MINENUMSIZE 1}\nvar x: TE;'),
    ('min size 4 below 0', 'RI(SizeOf(x));', '{$Z4}\ntype TE = (a = -1, b);\n{$Z1}\nvar x: TE;'),
]:
    add(A('names value ' + name, body, decl))

# variant records, measured with Delphi 13.2 and 12.3, 10 to 10.3, 2009 and 7 and FPC 3.2.2: Delphi from 10 on puts the
# tag on its own alignment and the arms after it on the largest alignment of their own fields; 2009 that alignment
# for the tag, the arms right after it; 7 the part on 4; FPC counts the fields of nested parts too. The run time
# lays a record out as its own compiler does, which a host's records need: those compilers differ here, known
VWHERE = ('  TV = record case Integer of 0: (r: TI); 1: (x: array[0..31] of Byte) end;\nvar v: TV;\n'
          'procedure Clear;\nvar i: Integer;\nbegin\n  for i := 0 to 31 do\n    v.x[i] := 0;\nend;\n'
          'function FirstNZ: Integer;\nvar i: Integer;\nbegin\n  Result := -1;\n  for i := 0 to 31 do\n'
          '    if v.x[i] <> 0 then\n    begin\n      Result := i;\n      Exit;\n    end;\nend;')
# a test's variables are Delphi's locals, not cleared: Clear clears the bytes through TV's other arm
VD7 = 'Delphi 7 lays a variant part out on 4, the arms right after the tag'
V2009 = 'Delphi 2009 aligns the tag to the arms, which follow it unaligned'
VFPC = 'Free Pascal aligns a variant part to the fields of its nested parts too'
for name, ti, fields, kif in [
    ('after a byte', 'record b: Byte; case Integer of 0: (w: Word); 1: (d: Double) end', 'b w d', 'VER150'),
    ('of a later field', 'record b: Byte; case Integer of 0: (c: Byte; i: Int64); 1: (f: Byte) end', 'c i f', 'VER150'),
    ('nested', 'record a: Byte; case Integer of 0: (b: Byte; case Integer of 0: (c: Word); 1: (e: Double)); 1: (f: Byte) end',
     'a b c e f', 'defined(VER150) or defined(FPC)'),
    ('with a tag', 'record b: Byte; case t: Word of 0: (c: Byte); 1: (i: Integer) end', 'b t c i', 'defined(VER150) or defined(VER200)'),
    ('with a tag before a double', 'record b: Byte; case t: Byte of 0: (c: Byte); 1: (d: Double) end', 'b t c d',
     'defined(VER150) or defined(VER200)'),
    ('with a tag first', 'record case t: Byte of 0: (x: Integer); 1: (y: Word) end', 't x y', 'defined(VER150) or defined(VER200)'),
    ('nested with tags', 'record b: Byte; case t: Byte of 0: (c: Byte; case u: Byte of 0: (d: Double)) end', 'b t c u d',
     'defined(VER150) or defined(VER200) or defined(FPC)'),
    ('packed', 'packed record b: Byte; case Integer of 0: (w: Word); 1: (d: Double) end', 'b w d', None),
    ('small', 'record b: Byte; case Integer of 0: (b2: Byte); 1: (w: Word) end', 'b b2 w', 'VER150'),
    ('a single arm', 'record b: Byte; case Integer of 0: (c: Byte; w: Word) end', 'b c w', 'VER150'),
    ('an empty arm', 'record b: Byte; case Integer of 0: (); 1: (i: Integer) end', 'b i', None),
    ('arms of two lists', 'record b: Byte; case Integer of 0: (x, y: Word); 1: (i: Int64) end', 'b x y i', 'VER150'),
]:
    body = ''.join(f'Clear; v.r.{f} := 1; RI(FirstNZ); ' for f in fields.split()) + 'RI(SizeOf(v.r));'
    t = A('variant ' + name, body, f'type TI = {ti};\n' + VWHERE,
          known=None if kif is None else '; '.join(w for d, w in (('VER150', VD7), ('VER200', V2009), ('FPC', VFPC)) if d in kif))
    if kif:
        t.known_if = kif
    add(t)

TP = 'type TP = record x, y: Integer; end;\n'
for name, body, decl in [
    ('overlay', 'r.i := $01020304; RI(r.b[0]); RI(r.b[3]); r.b[1] := 0; RI(r.i);',
     'type TR = record case Integer of 0: (i: Integer); 1: (b: array[0..3] of Byte) end;\nvar r: TR;'),
    ('of records', 'r.Left := 1; r.Top := 2; r.Right := 3; r.Bottom := 4; RI(r.TopLeft.y); RI(r.BottomRight.x); RI(SizeOf(r));',
     TP + '  TR = record case Integer of 0: (Left, Top, Right, Bottom: Integer); 1: (TopLeft, BottomRight: TP) end;\nvar r: TR;'),
    ('a Boolean tag', 'r.s := 1; RI(r.c[3]); RI(SizeOf(r));',
     'type TR = record case Boolean of False: (s: Single); True: (c: array[0..3] of Byte) end;\nvar r: TR;'),
    ('an enumeration tag', 'r.k := eb; RI(Ord(r.k)); r.b := 7; RI(r.b); RI(SizeOf(r));',
     'type TE = (ea, eb);\n  TR = record case k: TE of ea: (a: Integer); eb: (b: Byte) end;\nvar r: TR;'),
    ('a character tag', "r.a := 5; RI(r.b); RI(SizeOf(r));",
     "type TR = record case Char of 'a': (a: Integer); 'b': (b: Byte) end;\nvar r: TR;"),
    ('labels', 'r.a := 1; RI(r.b); RI(SizeOf(r));',
     'type TR = record case Integer of 0, 1: (a: Integer); 2, 3, 4: (b: Byte); end;\nvar r: TR;'),
    ('a string before it', "r.s := 'ab'; r.i := 3; RS(r.s); RI(r.b);",
     'type TR = record s: string; case Integer of 0: (i: Integer); 1: (b: Byte) end;\nvar r: TR;'),
    ('an object', 'r.o := nil; RB(r.p = 0);',
     'type TR = record case Integer of 0: (o: TObject); 1: (p: NativeInt) end;\nvar r: TR;'),
    ('assigned', 'r.d := 2.5; q := r; RI(q.i[1]); RB(q.d = 2.5);',
     'type TR = record case Integer of 0: (d: Double); 1: (i: array[0..1] of Integer) end;\nvar r, q: TR;'),
    ('as a parameter', 'r.i := 9; P(r); RI(r.i);',
     'type TR = record case Integer of 0: (i: Integer); 1: (b: Byte) end;\nvar r: TR;\nprocedure P(var x: TR);\nbegin\n  RI(x.b);\n  x.b := 1;\nend;'),
    ('in an array', 'SetLength(a, 2); a[1].i := 258; RI(a[1].b);',
     'type TR = record case Integer of 0: (i: Integer); 1: (b: Byte) end;\nvar a: array of TR;'),
    ('with', 'with r do begin i := 260; RI(b); end;',
     'type TR = record case Integer of 0: (i: Integer); 1: (b: Byte) end;\nvar r: TR;'),
    ('with a string', 'RI(1);', 'type TR = record case Integer of 0: (s: string); 1: (i: Integer) end;'),
    ('with a Variant', 'RI(1);', 'type TR = record case Integer of 0: (v: Variant); 1: (i: Integer) end;'),
    ('with a dynamic array', 'RI(1);', 'type TR = record case Integer of 0: (a: array of Integer); 1: (i: Integer) end;'),
    ('with a pointer', 'RI(SizeOf(r));', 'type TR = record case Integer of 0: (p: Pointer); 1: (i: NativeInt) end;\nvar r: TR;'),
    ('with a PChar', 'RI(SizeOf(r));', 'type TR = record case Integer of 0: (p: PChar); 1: (i: NativeInt) end;\nvar r: TR;'),
    ('with a duplicate label', 'RI(1);', 'type TR = record case Integer of 0, 1: (a: Integer); 0: (b: Byte) end;'),
    ('with a label of another type', 'RI(1);', "type TR = record case Integer of 'x': (a: Integer) end;"),
    ('with a field twice', 'RI(1);', 'type TR = record case Integer of 0: (a: Integer); 1: (a: Byte) end;'),
    ('with a range label', 'RI(1);', 'type TR = record case Integer of 0..3: (a: Integer) end;'),
    ('with a real tag', 'RI(1);', 'type TR = record case Double of 0: (a: Integer) end;'),
    ('not last', 'RI(1);', 'type TR = record case Integer of 0: (a: Integer); b: Byte end;'),
]:
    add(A('variant ' + name, body, decl))

for name, body, decl, *k in [
    ('integer to enum', 'e := 1;', E3),
    ('enum to integer', 'i := e1; RI(i);', E3 + 'var i: Integer;'),
    ('other enum', 'e := f0;', E3 + 'type TF = (f0, f1);'),
    ('enum plus integer', 'e := e1 + 1;', E3),
    ('compare with another', 'RB(e1 = f0);', E3 + 'type TF = (f0, f1);'),
    ('compare with an integer', 'RB(e1 = 1);', E3),
    ('member twice', 'RI(1);', 'type TE = (a, a);'),
    ('member as a variable', 'RI(1);', 'var a: Integer;\ntype TE = (a, b);'),
    ('member as a type', 'RI(1);', 'type TE = (Integer, b);'),
    ('member as a constant', 'RI(1);', 'const a = 1;\ntype TE = (a, b);'),
    ('member as a routine', 'RI(1);', 'procedure a;\nbegin\nend;\ntype TE = (a, b);'),
    ('member as another member', 'RI(1);', 'type TE = (a, b);\n  TF = (b, c);'),
    ('member with a value', 'RI(Ord(b));', 'type TE = (a = 1, b = 5);'),
    ('member as a keyword', 'RI(1);', 'type TE = (begin, b);'),
    ('empty', 'RI(1);', 'type TE = ();'),
    ('unclosed', 'RI(1);', 'type TE = (a, b;'),
    ('trailing comma', 'RI(1);', 'type TE = (a, b,);'),
    ('a number in it', 'RI(1);', 'type TE = (a, 1);'),
    ('set before', 'RI(1);', 'type TE = set;'),
    ('type twice', 'RI(1);', 'type T = Integer;\n  T = Byte;'),
    ('type in another block twice', 'RI(1);', 'type T = Integer;\ntype T = Byte;'),
    ('type as a variable', 'RI(1);', 'var T: Integer;\ntype T = Byte;'),
    ('type as a constant', 'RI(1);', 'const T = 1;\ntype T = Byte;'),
    ('type as a routine', 'RI(1);', 'procedure T;\nbegin\nend;\ntype T = Byte;'),
    ('variable as a type', 'RI(1);', 'type T = Byte;\nvar T: Integer;'),
    ('constant as a type', 'RI(1);', 'type T = Byte;\nconst T = 1;'),
    ('routine as a type', 'RI(1);', 'type T = Byte;\nprocedure T;\nbegin\nend;'),
    ('variable twice', 'RI(1);', 'var x: Integer;\nvar x: Byte;'),
    ('variable twice in a list', 'RI(1);', 'var x, x: Integer;'),
    ('variable as a constant', 'RI(1);', 'const x = 1;\nvar x: Byte;'),
    ('variable as a routine', 'RI(1);', 'procedure x;\nbegin\nend;\nvar x: Byte;'),
    ('constant twice', 'RI(1);', 'const x = 1;\n  x = 2;'),
    ('constant as a variable', 'RI(1);', 'var x: Byte;\nconst x = 2;'),
    ('constant as a routine', 'RI(1);', 'procedure x;\nbegin\nend;\nconst x = 2;'),
    ('routine as a variable', 'RI(1);', 'var x: Byte;\nprocedure x;\nbegin\nend;'),
    ('routine as a constant', 'RI(1);', 'const x = 2;\nprocedure x;\nbegin\nend;'),
    ('local twice', 'P;', 'procedure P;\nvar\n  x: Integer;\n  x: Byte;\nbegin\nend;'),
    ('local as a parameter', 'P(1);', 'procedure P(x: Integer);\nvar\n  x: Byte;\nbegin\nend;'),
    ('local as a label', 'P;', 'procedure P;\nlabel\n  x;\nvar\n  x: Byte;\nbegin\nend;'),
    ('local as its routine', 'P;', 'procedure P;\nvar\n  P: Byte;\nbegin\nend;'),
    ('local as another routine', 'P;', 'procedure Q;\nbegin\nend;\nprocedure P;\nvar\n  Q: Byte;\nbegin\n  Q := 1;\n  RI(Q);\nend;'),
    ('local as a global', 'P;', 'var x: Integer;\nprocedure P;\nvar\n  x: Byte;\nbegin\n  x := 1;\n  RI(x);\nend;'),
    ('local as a constant', 'P;', 'const x = 2;\nprocedure P;\nvar\n  x: Byte;\nbegin\n  x := 1;\n  RI(x);\nend;'),
    ('local as a host routine', 'P;', 'procedure P;\nvar\n  RI: Integer;\nbegin\n  RI := 1;\nend;'),
    ('local as a host constant', 'P;', 'procedure P;\nvar\n  erCustomError: Integer;\nbegin\n  erCustomError := 1;\n  RI(erCustomError);\nend;'),
    ('local as a type', 'P;', 'procedure P;\nvar\n  Integer: Byte;\nbegin\n  Integer := 1;\n  RI(Integer);\nend;'),
    ('label as a global', 'P;', 'var x: Integer;\nprocedure P;\nlabel\n  x;\nbegin\n  goto x;\n  x:\n  RI(1);\nend;'),
    ('label as a parameter', 'P(1);', 'procedure P(x: Integer);\nlabel\n  x;\nbegin\nend;'),
    ('label as a local', 'P;', 'procedure P;\nvar\n  x: Integer;\nlabel\n  x;\nbegin\nend;'),
    ('label as a constant', 'P;', 'const x = 1;\nprocedure P;\nlabel\n  x;\nbegin\nend;'),
    ('label as a routine', 'P;', 'procedure x;\nbegin\nend;\nprocedure P;\nlabel\n  x;\nbegin\nend;'),
    ('label as result', 'RI(F);', 'function F: Integer;\nlabel\n  Result;\nbegin\nend;'),
    ('parameter twice', 'P(1, 2);', 'procedure P(x: Integer; x: Integer);\nbegin\nend;'),
    ('parameter twice in a group', 'P(1, 2);', 'procedure P(x, x: Integer);\nbegin\nend;'),
    ('parameter in another case', 'P(1, 2);', 'procedure P(x, X: Integer);\nbegin\nend;'),
    ('parameter named result', 'RI(F(1));', 'function F(Result: Integer): Integer;\nbegin\nend;'),
    ('parameter named result in a procedure', 'P(1);', 'procedure P(Result: Integer);\nbegin\n  RI(Result);\nend;'),
    ('variable named result', 'RI(1);', 'var Result: Integer;'),
    ('constant named result', 'RI(1);', 'const Result = 1;'),
    ('type named result', 'RI(1);', 'type Result = Integer;'),
    ('routine named result', 'RI(1);', 'procedure Result;\nbegin\nend;'),
    ('field named result', 'r.Result := 1; RI(r.Result);', 'type TR = record Result: Integer; end;\nvar r: TR;'),
    ('member named result', 'RI(1);', 'type TE = (Result, b);'),
    ('break as a variable', 'Break := 1; RI(Break);', 'var Break: Integer;'),
    ('continue as a variable', 'Continue := 1; RI(Continue);', 'var Continue: Integer;'),
    ('break as a procedure', 'for i := 1 to 2 do begin Break; RI(i); end;', 'var i: Integer;\nprocedure Break;\nbegin\n  RI(0);\nend;'),
    ('continue as a procedure', 'for i := 1 to 2 do begin Continue; RI(i); end;', 'var i: Integer;\nprocedure Continue;\nbegin\n  RI(0);\nend;'),
    ('succ as a variable', 'Succ := 1; RI(Succ);', 'var Succ: Integer;'),
    ('pred as a variable', 'Pred := 1; RI(Pred);', 'var Pred: Integer;'),
    ('assigned as a variable', 'Assigned := 1; RI(Assigned);', 'var Assigned: Integer;'),
    ('succ as a function', 'RI(Succ(1));', 'function Succ(x: Integer): Integer;\nbegin\n  Result := x + 10;\nend;'),
    ('pred as a local', 'P;', 'procedure P;\nvar\n  Pred: Integer;\nbegin\n  Pred := 1;\n  RI(Pred);\nend;'),
    ('assigned as a parameter', 'P(1);', 'procedure P(Assigned: Integer);\nbegin\n  RI(Assigned);\nend;'),
    ('raise as a variable', 'RI(1);', 'var Raise: Integer;'),
    ('ord as a variable', 'RI(1);', 'var Ord: Integer;'),
    ('chr as a variable', 'RI(1);', 'var Chr: Integer;'),
    ('packed as a variable', 'Packed := 1; RI(Packed);', 'var Packed: Integer;'),
    ('a type named packed', 'x := 1; RI(x);', 'type Packed = Integer;\nvar x: Packed;'),
    ('packed integer', 'RI(1);', 'type T = packed Integer;'),
    ('packed enum', 'RI(1);', 'type T = packed (a, b);'),
    ('packed of a number', 'RI(1);', 'type T = packed 1;'),
    ('safecall as a variable', 'SafeCall := 1; RI(SafeCall);', 'var SafeCall: Integer;'),
    ('procedure type in a type block', 'P;', 'type procedure P;\nbegin\n  RI(1);\nend;'),
    ('function in a type block', 'RI(F);', 'type T = Integer;\nfunction F: Integer;\nbegin\n  Result := 1;\nend;'),
]:
    add(A('names ' + name, body, decl))

# reserved words of the script, each as a variable: Delphi's own list is shorter
for kw in ['and', 'array', 'as', 'begin', 'case', 'chr', 'const', 'div', 'do', 'downto', 'else', 'end', 'except', 'exit', 'export',
           'external', 'finalization', 'finally', 'for', 'forward', 'function', 'goto', 'if', 'implementation', 'in', 'initialization',
           'interface', 'is', 'label', 'mod', 'nil', 'not', 'of', 'or', 'ord', 'out', 'procedure', 'program', 'record', 'repeat', 'set',
           'shl', 'shr', 'then', 'to', 'try', 'type', 'unit', 'until', 'uses', 'var', 'while', 'with', 'xor']:
    add(A(f'reserved {kw} as a variable', 'RI(1);', f'var {kw}: Integer;'))
    add(A(f'reserved {kw} as a field', 'RI(1);', f'type TR = record {kw}: Integer; end;'))

for kw in ['absolute', 'abstract', 'assembler', 'at', 'automated', 'cdecl', 'class', 'constructor', 'contains', 'default', 'deprecated',
           'destructor', 'dispid', 'dispinterface', 'dynamic', 'experimental', 'far', 'file', 'final', 'helper', 'implements', 'index', 'inherited',
           'inline', 'library', 'message', 'name', 'near', 'nodefault', 'object', 'on', 'operator', 'overload', 'override', 'package',
           'pascal', 'platform', 'private', 'property', 'protected', 'public', 'published', 'read', 'readonly', 'reference', 'register',
           'reintroduce', 'requires', 'resident', 'resourcestring', 'safecall', 'sealed', 'static', 'stdcall', 'stored', 'strict',
           'threadvar', 'unsafe', 'varargs', 'virtual', 'winapi', 'write', 'writeonly']:
    add(A(f'word {kw} as a variable', f'{kw} := 1; RI({kw});', f'var {kw}: Integer;'))

# ---- classes --------------------------------------------------------------------------------------------------------

for name, body, decl, want in [
    ('is', "o := TStringList.Create; RB(o is TStringList); RB(o is TStrings); RB(o is TObject); RB(o is TComponent); o.Free;", 'var o: TObject;', 'T,T,T,F'),
    ('is, nil', 'o := nil; RB(o is TObject);', 'var o: TObject;', 'F'),
    ('as down', "o := TStringList.Create; s := o as TStrings; s.Add('a'); RI(s.Count); o.Free;", 'var o: TObject; s: TStrings;', '1'),
    ('as to itself', "o := TStringList.Create; s := o as TStringList; RI(s.Count); s.Free;", 'var o, s: TStringList;', '0'),
    ('as up', "s := TStringList.Create; o := s as TObject; RB(o = s); s.Free;", 'var o: TObject; s: TStringList;', 'T'),
    ('as fails', "o := TObject.Create; try s := o as TStringList; RI(1); finally o.Free; end;", 'var o: TObject; s: TStringList;', '#R:ErTypeMismatch'),
    ('as nil', 'o := nil; s := o as TStringList; RB(s = nil);', 'var o: TObject; s: TStringList;', 'T'),
    ('as then a member', "o := TStringList.Create; (o as TStringList).Add('a'); RI((o as TStringList).Count); o.Free;", 'var o: TObject;', '1'),
    ('cast', "o := TStringList.Create; TStringList(o).Add('a'); RI(TStringList(o).Count); o.Free;", 'var o: TObject;', '1'),
    ('cast up', "s := TStringList.Create; o := TObject(s); RB(o = s); s.Free;", 'var o: TObject; s: TStringList;', 'T'),
    ('compare with itself', 'o := TStringList.Create; p := o; RB(o = p); RB(o <> p); o.Free;', 'var o, p: TObject;', 'T,F'),
    ('compare with nil', 'o := nil; RB(o = nil); RB(o <> nil); RB(nil = o); o := TObject.Create; RB(o = nil); o.Free;', 'var o: TObject;', 'T,F,T,F'),
    ('compare two objects', 'o := TObject.Create; p := TObject.Create; RB(o = p); o.Free; p.Free;', 'var o, p: TObject;', 'F'),
    ('compare base and derived', 's := TStringList.Create; o := s; RB(o = s); RB(s = o); s.Free;', 'var o: TObject; s: TStringList;', 'T,T'),
    ('assigned', 'RB(Assigned(o)); o := TObject.Create; RB(Assigned(o)); o.Free;', 'var o: TObject;', 'F,T'),
    ('nil assigned', 'o := TObject.Create; o.Free; o := nil; RB(Assigned(o));', 'var o: TObject;', 'F'),
    ('nil argument', 'P(nil);', 'procedure P(x: TObject);\nbegin\n  RB(x = nil);\nend;', 'T'),
    ('nil to a var argument', 'P(nil);', 'procedure P(var x: TObject);\nbegin\nend;', '?'),
    ('derived to a base parameter', 's := TStringList.Create; P(s); s.Free;', 'var s: TStringList;\nprocedure P(x: TObject);\nbegin\n  RB(x is TStringList);\nend;', 'T'),
    ('base to a derived parameter', 'o := nil; P(o);', 'var o: TObject;\nprocedure P(x: TStringList);\nbegin\nend;', '?'),
    ('derived to a base var', 's := TStringList.Create; P(s); s.Free;', 'var s: TStringList;\nprocedure P(var x: TObject);\nbegin\nend;', '?'),
    ('base to a derived variable', 'o := nil; s := o;', 'var o: TObject; s: TStringList;', '?'),
    ('as a result', 'o := F; RI(o.Count); o.Free;', 'var o: TStringList;\nfunction F: TStringList;\nbegin\n  Result := TStringList.Create;\nend;', '0'),
    ('result member', 'o := nil; RI(F.Count);', 'var o: TStringList;\nfunction F: TStringList;\nbegin\n  Result := o;\nend;', '#R:erCouldNotCallProc'),
    ('in a record', 'r.o := TStringList.Create; r.o.Add(\'a\'); RI(r.o.Count); r.o.Free;', 'type TR = record o: TStringList; end;\nvar r: TR;', '1'),
    ('in an array', 'a[1] := TStringList.Create; a[1].Add(\'a\'); RI(a[1].Count); a[1].Free;', 'var a: array[0..1] of TStringList;', '1'),
    ('in an open array', 'o := TStringList.Create; P([o, o]); o.Free;', 'var o: TStringList;\nprocedure P(const x: array of TStringList);\nbegin\n  RI(Length(x));\n  RI(x[1].Count);\nend;', '2,0'),
    ('wrong element in an open array', 'P([1]);', 'procedure P(const x: array of TStringList);\nbegin\nend;', '?'),
    ('other class in an open array', 'o := TObject.Create; P([o]); o.Free;', 'var o: TObject;\nprocedure P(const x: array of TStringList);\nbegin\nend;', '?'),
    ('with', "o := TStringList.Create; with o do Add('a'); RI(o.Count); o.Free;", 'var o: TStringList;', '1'),
    ('default property', "o := TStringList.Create; o.Add('a'); RS(o[0]); o[0] := 'b'; RS(o[0]); o.Free;", 'var o: TStringList;', 'a,b'),
    ('named array property', "o := TStringList.Create; o.Add('a'); RS(o.Strings[0]); o.Strings[0] := 'b'; RS(o.Strings[0]); o.Free;", 'var o: TStringList;', 'a,b'),
    ('property', "o := TStringList.Create; o.Sorted := True; RB(o.Sorted); o.Free;", 'var o: TStringList;', 'T'),
    ('read only property', 'o := TStringList.Create; o.Count := 1; o.Free;', 'var o: TStringList;', '?'),
    ('method through a method result', "o := TStringList.Create; o.Add('a'); RI(Length(o.Strings[0])); o.Free;", 'var o: TStringList;', '1'),
    ('unknown member', 'o := nil; o.Nothing;', 'var o: TObject;', '?'),
    ('unknown class function', 'TObject.Nothing;', '', '?'),
    ('a member that is a keyword', 'o := nil; o.begin;', 'var o: TObject;', '?'),
    ('an index on a class without a default', 'o := nil; o[0];', 'var o: TObject;', '?'),
    ('class name as a value', 'RI(TObject);', '', '?'),
    ('class name then nothing', 'TObject;', '', '?'),
    ('class name then a period and nothing', 'TObject.;', '', '?'),
    ('a type with a period', 'Integer.Create;', '', '?'),
    ('is with a variable right', 'o := nil; RB(o is o);', 'var o: TObject;', '?'),
    ('is with a non-class right', 'o := nil; RB(o is Integer);', 'var o: TObject;', '?'),
    ('is with a non-class left', 'RB(1 is TObject);', '', '?'),
    ('as with a non-class left', 'o := 1 as TObject;', 'var o: TObject;', '?'),
    ('as with a variable right', 'o := nil; o := o as o;', 'var o: TObject;', '?'),
    ('cast integer to class', 'o := TObject(1);', 'var o: TObject;', '?'),
    ('cast class to integer', 'o := nil; RI(Integer(o));', 'var o: TObject;', '?'),
    ('cast string to class', "o := TObject('a');", 'var o: TObject;', '?'),
    ('cast without its value', 'o := TObject();', 'var o: TObject;', '?'),
    ('cast unclosed', 'o := TObject(o;', 'var o: TObject;', '?'),
    ('create of a non-class type', 'i := Integer.Create;', 'var i: Integer;', '?'),
    ('a statement of a member value', 'o := TStringList.Create; o.Count; o.Free; RI(1);', 'var o: TStringList;', '1'),
    ('free twice is not the compiler\'s business', 'o := TObject.Create; o.Free; RI(1);', 'var o: TObject;', '1'),
    ('string to an object', "o := 'a';", 'var o: TObject;', '?'),
    ('integer to an object', 'o := 1;', 'var o: TObject;', '?'),
    ('object to an integer', 'o := nil; i := o;', 'var o: TObject; i: Integer;', '?'),
    ('case over objects', 'o := nil; case o of nil: RI(1); else RI(2); end;', 'var o: TObject;', '?'),
    ('a local object', 'P;', "procedure P;\nvar\n  o: TStringList;\nbegin\n  o := TStringList.Create;\n  try\n    o.Add('a');\n    RI(o.Count);\n  finally\n    o.Free;\n  end;\nend;", '1'),
    ('a parameter object', "o := TStringList.Create; P(o); RI(o.Count); o.Free;", "var o: TStringList;\nprocedure P(x: TStringList);\nbegin\n  x.Add('a');\nend;", '1'),
    ('a var parameter object', 'P(o); RI(o.Count); o.Free;', 'var o: TStringList;\nprocedure P(var x: TStringList);\nbegin\n  x := TStringList.Create;\nend;', '0'),
    ('an out parameter object', 'P(o); RI(o.Count); o.Free;', 'var o: TStringList;\nprocedure P(out x: TStringList);\nbegin\n  x := TStringList.Create;\nend;', '0'),
    ('a result object in with', "with F do begin Add('a'); RI(Count); Free; end;", 'function F: TStringList;\nbegin\n  Result := TStringList.Create;\nend;', '1'),
]:
    add(S('class ' + name, body, decl, want=want))

# ---- interfaces, declared in a script -------------------------------------------------------------------------------

G = "'{01234567-89AB-CDEF-0123-456789ABCDEF}'"
for name, body, decl, want in [
    ('nil', 'i := nil; RB(i = nil);', 'var i: IUnknown;', 'T'),
    ('assigned', 'RB(Assigned(i));', 'var i: IUnknown;', 'F'),
    ('compare two', 'RB(i = j);', 'var i, j: IUnknown;', 'T'),
    ('declared', 'i := nil; RB(i = nil);', f'type IFoo = interface(IUnknown) [{G}] procedure Bar; stdcall; end;\nvar i: IFoo;', 'T'),
    ('method types', 'i := nil; RB(i = nil);',
     f'type IFoo = interface(IUnknown) [{G}] procedure A; stdcall; function B: Integer; stdcall; procedure C(x: Integer; var y: string; const z: Double; out w: Byte); cdecl; function D(a, b: Integer): string; pascal; procedure E; register; end;\nvar i: IFoo;', 'T'),
    ('safecall method', 'i := nil; RB(i = nil);', f'type IFoo = interface(IUnknown) [{G}] procedure A; safecall; function B: Integer; safecall; end;\nvar i: IFoo;', 'T'),
    ('stdcall method', 'i := nil; RB(i = nil);', f'type IFoo = interface(IUnknown) [{G}] procedure A; stdcall; end;\nvar i: IFoo;', 'T'),
    ('open array method', 'i := nil; RB(i = nil);', f'type IFoo = interface(IUnknown) [{G}] procedure A(const x: array of Integer); stdcall; procedure B(x: array of string); stdcall; procedure C(x: array of const); stdcall; end;\nvar i: IFoo;', 'T'),
    ('derived', 'i := nil; RB(i = nil);', f'type IFoo = interface(IUnknown) [{G}] procedure A; stdcall; end;\n  IBar = interface(IFoo) [{G}] procedure B; stdcall; end;\nvar i: IBar;', 'T'),
    ('call on nil', 'try i.Bar; except RI(1); end; RI(2);', f'type IFoo = interface(IUnknown) [{G}] procedure Bar; stdcall; end;\nvar i: IFoo;', '1,2'),
    ('function on nil in an expression', 'try RI(i.Bar + 1); except RI(1); end;', f'type IFoo = interface(IUnknown) [{G}] function Bar: Integer; stdcall; end;\nvar i: IFoo;', '1'),
    ('with parameters on nil', "try i.Bar(1, 'a'); except RI(1); end;", f'type IFoo = interface(IUnknown) [{G}] procedure Bar(x: Integer; const s: string); stdcall; end;\nvar i: IFoo;', '1'),
    ('inherited method on nil', 'try i.A; except RI(1); end;', f'type IFoo = interface(IUnknown) [{G}] procedure A; stdcall; end;\n  IBar = interface(IFoo) [{G}] procedure B; stdcall; end;\nvar i: IBar;', '1'),
    ('as to a base', 'j := IUnknown(i); RB(j = nil);', f'type IFoo = interface(IUnknown) [{G}] procedure A; stdcall; end;\nvar i: IFoo; j: IUnknown;', 'T'),
    ('cast', 'j := IFoo(i); RB(j = nil);', f'type IFoo = interface(IUnknown) [{G}] procedure A; stdcall; end;\nvar i: IUnknown; j: IFoo;', 'T'),
    ('base to derived', 'j := i;', f'type IFoo = interface(IUnknown) [{G}] procedure A; stdcall; end;\nvar i: IUnknown; j: IFoo;', '?'),
    ('derived to base', 'j := i; RI(1);', f'type IFoo = interface(IUnknown) [{G}] procedure A; stdcall; end;\nvar i: IFoo; j: IUnknown;', '1'),
    ('as a parameter', 'P(i); P(nil);', 'var i: IUnknown;\nprocedure P(x: IUnknown);\nbegin\n  RB(x = nil);\nend;', 'T,T'),
    ('as a var parameter', 'P(i); RB(i = nil);', 'var i: IUnknown;\nprocedure P(var x: IUnknown);\nbegin\n  x := nil;\nend;', 'T'),
    ('as a result', 'RB(F = nil);', 'function F: IUnknown;\nbegin\n  Result := nil;\nend;', 'T'),
    ('in a record', 'r.i := nil; RB(r.i = nil);', 'type TR = record i: IUnknown; end;\nvar r: TR;', 'T'),
    ('in an array', 'a[0] := nil; RB(a[0] = nil);', 'var a: array[0..1] of IUnknown;', 'T'),
    ('in an open array, nil is no element', 'P([nil]);', 'procedure P(const x: array of IUnknown);\nbegin\n  RI(Length(x));\nend;', '?'),
    ('integer to it', 'i := 1;', 'var i: IUnknown;', '?'),
    ('it to integer', 'x := i;', 'var i: IUnknown; x: Integer;', '?'),
    ('unknown method', 'i.Nothing;', 'var i: IUnknown;', '?'),
    ('no member', 'i.;', 'var i: IUnknown;', '?'),
    ('method with a wrong argument', "try i.Bar('a'); except end;", f'type IFoo = interface(IUnknown) [{G}] procedure Bar(x: Integer); stdcall; end;\nvar i: IFoo;', '?'),
    ('method without an argument', 'try i.Bar; except end;', f'type IFoo = interface(IUnknown) [{G}] procedure Bar(x: Integer); stdcall; end;\nvar i: IFoo;', '?'),
    ('with on an interface', 'with i do RI(1);', 'var i: IUnknown;', '?'),
    ('interface in a type alias', 'j := nil; RB(j = nil);', 'type TI = IUnknown;\nvar j: TI;', 'T'),
    ('compare with an object', 'o := nil; RB(i = o);', 'var i: IUnknown; o: TObject;', '?'),
    ('is on an interface', 'RB(i is IUnknown);', 'var i: IUnknown;', '?'),
    ('as on an interface', 'j := i as IUnknown; RB(j = nil);', 'var i, j: IUnknown;', '?'),
    ('object as an interface', "o := TInterfacedObject.Create; i := o; RB(i = nil);", 'var i: IUnknown; o: TObject;', '?'),
]:
    add(S('interface ' + name, body, decl, want=want))

PLAIN = None
add(S('interface method without a calling convention', 'i := nil; RB(i = nil);', f'type IFoo = interface(IUnknown) [{G}] procedure Bar; end;\nvar i: IFoo;', want='T', known=PLAIN))
add(S('interface two methods without a calling convention', 'i := nil; RB(i = nil);', f'type IFoo = interface(IUnknown) [{G}] procedure A; function B: Integer; end;\nvar i: IFoo;', want='T', known=PLAIN))
add(S('interface other token behind', 'i := nil; RB(i = nil);', f'type IFoo = interface(IUnknown) [{G}] procedure A(x: Integer); end;\nvar i: IFoo;', want='T', known=PLAIN))
# compiled only: run, it never ends
add(H('interface a keyword as a member', 'var i: IUnknown;\nbegin\n  i.begin;\nend.', want='ecUnknownIdentifier@3:5',
      known=None))
add(S('interface safecall on its own line', 'i := nil; RB(i = nil);', f'type IFoo = interface(IUnknown) [{G}] procedure A; stdcall; safecall; function B: Integer; safecall; safecall; end;\nvar i: IFoo;', want='T'))
# ---- Pointer --------------------------------------------------------------------------------------------------------
# a script's Pointer is a number of an address's size, which takes nil and the cast of a text, as Delphi's Pointer does
# (nil, comparisons and integer casts: ops_mix)
PV = 'var p, q: Pointer; s: string; a: AnsiString; i: Integer;'
add(N('pointer nil and a value', 'p := Pointer(5); RB(p = nil); RB(p <> nil); q := p; RB(q = p); p := nil; RB(q = p);', PV))
add(N('pointer a text cast', "s := 'ab'; p := Pointer(s); RB(p <> nil); s := ''; p := Pointer(s); RB(p = nil); a := 'x'; p := Pointer(a); RB(p <> nil);", PV))
add(N('pointer nil as an argument', 'Q(nil); Q(Pointer(1));', 'procedure Q(x: Pointer); begin RB(x = nil); end;'))
add(N('pointer nil as a default', 'Q; Q(Pointer(1));', 'procedure Q(x: Pointer = nil); begin RB(x = nil); end;'))
add(N('pointer an open array', 'p := nil; q := Pointer(5); QP([p, q]); SetLength(a, 3); a[0] := q; QP(a);',
      'var p, q: Pointer; a: array of Pointer;\nprocedure QP(const x: array of Pointer); var k, n: Integer; begin n := 0; '
      'for k := 0 to High(x) do if x[k] = nil then n := n + 1; RI(Length(x)); RI(n); end;'))
add(N('pointer an object cast', 'o := TObject.Create; p := Pointer(o); RB(p <> nil); RB(TObject(p) = o); o.Free;', 'var o: TObject; p: Pointer;'))
add(A('pointer nil to an integer', 'i := nil; RI(i);', PV))
add(A('pointer a text cast to an integer', "s := 'ab'; i := Integer(s); RI(i);", PV))

add(A('array past an int64', 'RI(1);', 'var a: array[0..18446744073709551615] of Integer;', guard=['!VER150', '!VER200']))
