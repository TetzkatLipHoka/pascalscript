"""Statements: the same text in Delphi and in a script."""
from megagen import N, A, S

SECTION = 'lang_stmt'
COMP = 'CompLibs'
EXEC = 'ExecLibs'
TESTS = []
add = TESTS.append

# name, low, high: every integer a for or a case can count in
INTS = [('Byte', 0, 255), ('ShortInt', -128, 127), ('Word', 0, 65535), ('SmallInt', -32768, 32767),
        ('Cardinal', 0, 4294967295), ('LongWord', 0, 4294967295), ('Integer', -2147483648, 2147483647),
        ('LongInt', -2147483648, 2147483647), ('Int64', -9223372036854775808, 9223372036854775807),
        ('UInt64', 0, 18446744073709551615)]


def sink(ty):
    return 'RU' if ty == 'UInt64' else 'RI'


# Delphi 7 and 2009: no 64-bit unsigned type, no literal past Int64
def g64(ty):
    return ['!VER150', '!VER200'] if ty == 'UInt64' else None


# ---- if ------------------------------------------------------------------------------------------------------------

for name, body, decl in [
    ('true', 'if 1 < 2 then RI(1); RI(2);', ''),
    ('false', 'if 1 > 2 then RI(1); RI(2);', ''),
    ('else taken', 'if 1 > 2 then RI(1) else RI(2); RI(3);', ''),
    ('else not taken', 'if 1 < 2 then RI(1) else RI(2); RI(3);', ''),
    ('blocks', 'if 1 < 2 then begin RI(1); RI(2); end else begin RI(3); RI(4) end;', ''),
    ('blocks else', 'if 1 > 2 then begin RI(1); RI(2); end else begin RI(3); RI(4) end; RI(5);', ''),
    ('empty then', 'if 1 < 2 then ; RI(1);', ''),
    ('empty then with else', 'if 1 > 2 then else RI(1); RI(2);', ''),
    ('empty else', 'if 1 < 2 then RI(1) else ; RI(2);', ''),
    ('empty block', 'if 1 < 2 then begin end else begin end; RI(1);', ''),
    ('dangling else inner', 'if 1 < 2 then if 1 > 2 then RI(1) else RI(2); RI(3);', ''),
    ('dangling else outer', 'if 1 > 2 then begin if 1 < 2 then RI(1) end else RI(2); RI(3);', ''),
    ('dangling else skipped', 'if 1 > 2 then if 1 < 2 then RI(1) else RI(2); RI(3);', ''),
    ('variable', 'b := True; if b then RI(1); b := False; if b then RI(2) else RI(3);', 'var b: Boolean;'),
    ('not', 'b := False; if not b then RI(1); if not (1 > 2) then RI(2);', 'var b: Boolean;'),
    ('and', 'a := 1; b := 2; if (a = 1) and (b = 2) then RI(1); if (a = 2) and (b = 2) then RI(2);', 'var a, b: Integer;'),
    ('or', 'a := 1; b := 2; if (a = 2) or (b = 2) then RI(1); if (a = 2) or (b = 3) then RI(2);', 'var a, b: Integer;'),
    ('xor', 'a := 1; if (a = 1) xor (a = 2) then RI(1); if (a = 1) xor (a = 1) then RI(2);', 'var a: Integer;'),
    ('strings', "s := 'ab'; if s = 'ab' then RI(1); if s < 'b' then RI(2); if s > 'b' then RI(3);", 'var s: string;'),
    ('function', 'if F(1) then RI(1); if F(0) then RI(2) else RI(3);',
     'function F(x: Integer): Boolean;\nbegin\n  Result := x = 1;\nend;'),
    ('in else chain', 'if a = 1 then RI(1) else if a = 2 then RI(2) else if a = 3 then RI(3) else RI(4);', 'const a = 3;'),
    ('in loop', 'for i := 1 to 4 do if i mod 2 = 0 then RI(i) else RN(\'o\');', 'var i: Integer;'),
    ('statement in then: loop', 'if 1 < 2 then for i := 1 to 2 do RI(i) else RI(9);', 'var i: Integer;'),
    ('statement in then: while', 'i := 0; if 1 < 2 then while i < 2 do i := i + 1 else RI(9); RI(i);', 'var i: Integer;'),
    ('statement in then: repeat', 'i := 0; if 1 < 2 then repeat i := i + 1; until i = 2 else RI(9); RI(i);', 'var i: Integer;'),
    ('statement in then: case', 'i := 1; if 1 < 2 then case i of 1: RI(1); end else RI(9);', 'var i: Integer;'),
    ('statement in then: try', 'if 1 < 2 then try RI(1); finally RI(2); end else RI(9);', ''),
    ('statement in then: with', 'if 1 < 2 then with r do a := 1 else RI(9); RI(r.a);', 'type TR = record a: Integer; end;\nvar r: TR;'),
    ('statement in then: exit', 'RI(1); if 1 < 2 then Exit else RI(9); RI(2);', ''),
    ('statement in then: goto', 'if 1 < 2 then goto L else RI(9); RI(1); L: RI(2);', 'label L;'),
    ('if in else', 'if 1 > 2 then RI(1) else if 1 < 2 then RI(2); RI(3);', ''),
    ('begin in else', 'if 1 > 2 then RI(1) else begin RI(2); RI(3); end;', ''),
]:
    add(N('if ' + name, body, decl))

for ty in ['ByteBool', 'WordBool', 'LongBool']:
    add(N(f'if {ty}', f'b := {ty}(2); if b then RI(1); b := {ty}(0); if b then RI(2) else RI(3); if not b then RI(4);', f'var b: {ty};'))

for name, body, decl in [
    ('integer condition', 'if 1 then RI(1);', ''),
    ('string condition', "if 'a' then RI(1);", ''),
    ('variant condition', 'v := True; if v then RI(1);', 'var v: Variant;'),
    ('record condition', 'if r then RI(1);', 'type TR = record a: Integer; end;\nvar r: TR;'),
    ('no result condition', 'if P then RI(1);', 'procedure P;\nbegin\nend;'),
]:
    add(A('if ' + name, body, decl))

# ---- while, repeat --------------------------------------------------------------------------------------------------

for name, body, decl in [
    ('never', 'while 1 > 2 do RI(1); RI(2);', ''),
    ('count', 'i := 0; while i < 3 do begin RI(i); i := i + 1; end;', 'var i: Integer;'),
    ('one statement', 'i := 0; while i < 3 do i := i + 1; RI(i);', 'var i: Integer;'),
    ('empty body', 'c := 0; while F < 3 do ; RI(c);', 'var c: Integer;\nfunction F: Integer;\nbegin\n  c := c + 1;\n  Result := c;\nend;'),
    ('break', 'i := 0; while True do begin i := i + 1; if i = 3 then Break; end; RI(i);', 'var i: Integer;'),
    ('continue', 'i := 0; while i < 5 do begin i := i + 1; if i mod 2 = 0 then Continue; RI(i); end;', 'var i: Integer;'),
    ('nested break', 'i := 0; while i < 2 do begin j := 0; while True do begin j := j + 1; if j = 2 then Break; end; RI(j); i := i + 1; end;', 'var i, j: Integer;'),
    ('nested continue', 'i := 0; while i < 2 do begin i := i + 1; j := 0; while j < 3 do begin j := j + 1; if j = 2 then Continue; RI(i * 10 + j); end; end;', 'var i, j: Integer;'),
    ('function condition, each round', 'c := 0; while F do RI(c);', 'var c: Integer;\nfunction F: Boolean;\nbegin\n  c := c + 1;\n  Result := c < 3;\nend;'),
    ('record result condition', 'c := 0; while F.b do RI(c);',
     'type TR = record a: Integer; b: Boolean; end;\nvar c: Integer;\nfunction F: TR;\nbegin\n  c := c + 1;\n  Result.a := 0;\n  Result.b := c < 3;\nend;'),
    ('continue past record result', 'c := 0; while F.b do begin if c = 1 then Continue; RI(c); end;',
     'type TR = record a: Integer; b: Boolean; end;\nvar c: Integer;\nfunction F: TR;\nbegin\n  c := c + 1;\n  Result.a := 0;\n  Result.b := c < 3;\nend;'),
    ('exit in body', 'i := 0; while True do begin i := i + 1; RI(i); if i = 2 then Exit; end; RI(9);', 'var i: Integer;'),
    ('in function', 'RI(F(4));', 'function F(n: Integer): Integer;\nbegin\n  Result := 0;\n  while n > 0 do\n  begin\n    Result := Result + n;\n    n := n - 1;\n  end;\nend;'),
    ('string condition', "s := ''; while Length(s) < 3 do s := s + 'x'; RS(s);", 'var s: string;'),
    ('float condition', 'd := 0; while d < 1 do d := d + 0.25; RF(d);', 'var d: Double;'),
    ('stacks up nothing', 's := 0; i := 0; while i < 100000 do begin s := s + 1; i := i + 1; end; RI(s);', 'var i, s: Integer;'),
]:
    add(N('while ' + name, body, decl))

for name, body, decl in [
    ('integer condition', 'while 0 do RI(1);', ''),
    ('no result', 'while P do RI(1);', 'procedure P;\nbegin\nend;'),
    ('break outside', 'Break;', ''),
    ('continue outside', 'Continue;', ''),
]:
    add(A('while ' + name, body, decl))

for name, body, decl in [
    ('once', 'repeat RI(1); until True; RI(2);', ''),
    ('count', 'i := 0; repeat RI(i); i := i + 1; until i = 3;', 'var i: Integer;'),
    ('empty', 'c := 0; repeat until F > 2; RI(c);', 'var c: Integer;\nfunction F: Integer;\nbegin\n  c := c + 1;\n  Result := c;\nend;'),
    ('no semicolon before until', 'i := 0; repeat i := i + 1 until i = 3; RI(i);', 'var i: Integer;'),
    ('several statements', 'i := 0; repeat i := i + 1; RI(i); i := i + 1; until i > 3;', 'var i: Integer;'),
    ('break', 'i := 0; repeat i := i + 1; if i = 2 then Break; RI(i); until i = 5; RN(\'e\');', 'var i: Integer;'),
    ('continue checks the condition', 'i := 0; repeat i := i + 1; if i < 3 then Continue; RI(i); until i >= 3;', 'var i: Integer;'),
    ('nested', 'i := 0; repeat j := 0; repeat j := j + 1; if j = 2 then Break; until False; i := i + j; until i > 3; RI(i);', 'var i, j: Integer;'),
    ('record result condition', 'c := 0; repeat RI(c); until F.b;',
     'type TR = record a: Integer; b: Boolean; end;\nvar c: Integer;\nfunction F: TR;\nbegin\n  c := c + 1;\n  Result.a := 0;\n  Result.b := c > 2;\nend;'),
    ('continue reads record result', 'c := 0; repeat if c = 1 then Continue; RI(c); until F.b;',
     'type TR = record a: Integer; b: Boolean; end;\nvar c: Integer;\nfunction F: TR;\nbegin\n  c := c + 1;\n  Result.a := 0;\n  Result.b := c > 2;\nend;'),
    ('exit', 'repeat RI(1); Exit; until False;', ''),
    ('as a branch', 'i := 0; if i = 0 then repeat i := i + 1; until i = 2 else i := 9; RI(i);', 'var i: Integer;'),
    ('try in body with break', 'i := 0; repeat try i := i + 1; if i = 2 then Break; finally RI(i); end; until i = 5;', 'var i: Integer;'),
    ('try in body with continue', 'i := 0; repeat try i := i + 1; if i = 1 then Continue; RI(i * 10); finally RI(i); end; until i = 2;', 'var i: Integer;'),
]:
    add(N('repeat ' + name, body, decl))

add(A('repeat integer condition', 'repeat RI(1); until 1;'))

# ---- for -----------------------------------------------------------------------------------------------------------

for ty, lo, hi in INTS:
    v = f'var i: {ty};'
    v2 = f'var i, a, b: {ty};'
    r = sink(ty)
    add(N(f'for {ty} up', f'for i := {lo} to {lo + 2} do {r}(i);', v, guard=g64(ty)))
    add(N(f'for {ty} down', f'for i := {lo + 2} downto {lo} do {r}(i);', v, guard=g64(ty)))
    add(N(f'for {ty} up to high', f"for i := {hi - 2} to {hi} do {r}(i); RN('e');", v, guard=g64(ty)))
    add(N(f'for {ty} down from high', f"for i := {hi} downto {hi - 2} do {r}(i); RN('e');", v, guard=g64(ty)))
    add(N(f'for {ty} down to low', f"for i := {lo + 2} downto {lo} do {r}(i); RN('e');", v, guard=g64(ty)))
    add(N(f'for {ty} up from low', f"for i := {lo} to {lo + 1} do {r}(i); RN('e');", v, guard=g64(ty)))
    add(N(f'for {ty} high only', f"for i := {hi} to {hi} do {r}(i); RN('e');", v, guard=g64(ty)))
    add(N(f'for {ty} low only', f"for i := {lo} downto {lo} do {r}(i); RN('e');", v, guard=g64(ty)))
    add(N(f'for {ty} empty up', f"for i := {lo + 1} to {lo} do {r}(i); RN('e');", v, guard=g64(ty)))
    add(N(f'for {ty} empty down', f"for i := {lo} downto {lo + 1} do {r}(i); RN('e');", v, guard=g64(ty)))
    add(N(f'for {ty} variables', f"a := {hi - 1}; b := {hi}; for i := a to b do {r}(i); for i := b downto a do {r}(i);", v2, guard=g64(ty)))
    add(N(f'for {ty} high variable', f"a := {hi}; b := {hi}; for i := a to b do {r}(i); RN('e');", v2, guard=g64(ty)))
    add(N(f'for {ty} low variable', f"a := {lo}; b := {lo}; for i := b downto a do {r}(i); RN('e');", v2, guard=g64(ty)))
    add(N(f'for {ty} break', f"for i := {lo} to {lo + 5} do begin if i = {lo + 2} then Break; {r}(i); end;", v, guard=g64(ty)))
    add(N(f'for {ty} continue', f"for i := {lo} to {lo + 3} do begin if i = {lo + 1} then Continue; {r}(i); end;", v, guard=g64(ty)))

for name, body, decl in [
    ('end computed once', 'n := 3; for i := 1 to n do begin n := 1; RI(i); end; RI(n);', 'var i, n: Integer;'),
    ('start before end', 'for i := F(1) to F(3) do RI(i);', 'var i: Integer;\nfunction F(x: Integer): Integer;\nbegin\n  RI(x * 100);\n  Result := x;\nend;'),
    ('down start before end', 'for i := F(3) downto F(1) do RI(i);', 'var i: Integer;\nfunction F(x: Integer): Integer;\nbegin\n  RI(x * 100);\n  Result := x;\nend;'),
    ('function end once', 'c := 0; for i := 1 to F do RI(i); RI(c);', 'var i, c: Integer;\nfunction F: Integer;\nbegin\n  c := c + 1;\n  Result := 3;\nend;'),
    ('record result bounds', 'for i := F.a to F.b do RI(i);', 'type TR = record a, b: Integer; end;\nvar i: Integer;\nfunction F: TR;\nbegin\n  Result.a := 1;\n  Result.b := 2;\nend;'),
    ('record result bounds and locals', 'x := 5; for i := F.a to F.b do begin RI(i + x); x := x + 1; end; RI(x);', 'type TR = record a, b: Integer; end;\nvar i, x: Integer;\nfunction F: TR;\nbegin\n  Result.a := 1;\n  Result.b := 2;\nend;'),
    ('expressions', 'n := 2; for i := n - 1 to n * 2 do RI(i);', 'var i, n: Integer;'),
    ('length bound', "s := 'abc'; for i := Length(s) downto 1 do RC(s[i]);", 'var i: Integer; s: string;'),
    ('element bounds', 'a[0] := 1; a[1] := 2; for i := a[0] to a[1] do RI(i);', 'var i: Integer; a: array[0..1] of Integer;'),
    ('field bounds', 'r.a := 1; r.b := 2; for i := r.a to r.b do RI(i);', 'type TR = record a, b: Integer; end;\nvar i: Integer; r: TR;'),
    ('nested', 'for i := 1 to 2 do for j := 1 to 2 do RI(i * 10 + j);', 'var i, j: Integer;'),
    ('nested down', 'for i := 2 downto 1 do for j := 2 downto 1 do RI(i * 10 + j);', 'var i, j: Integer;'),
    ('nested break', 'for i := 1 to 2 do begin for j := 1 to 3 do begin if j = 2 then Break; RI(j); end; RI(i * 10); end;', 'var i, j: Integer;'),
    ('nested continue', 'for i := 1 to 2 do begin for j := 1 to 3 do begin if j = 2 then Continue; RI(i * 10 + j); end; end;', 'var i, j: Integer;'),
    ('empty body', 'for i := 1 to 3 do ; RI(1);', 'var i: Integer;'),
    ('block', 'for i := 1 to 2 do begin RI(i); RI(-i); end;', 'var i: Integer;'),
    ('integer counter, int64 bound', 'n := 2; for i := 1 to n do RI(i);', 'var i: Integer; n: Int64;'),
    ('int64 counter, byte bound', 'n := 2; for i := 1 to n do RI(i);', 'var i: Int64; n: Byte;'),
    ('byte counter, integer bound', 'n := 2; for i := 1 to n do RI(i);', 'var i: Byte; n: Integer;'),
    ('byte counter, whole range', 'c := 0; for i := 0 to 255 do c := c + 1; RI(c);', 'var i: Byte; c: Integer;'),
    ('shortint counter, whole range', 'c := 0; for i := -128 to 127 do c := c + 1; RI(c);', 'var i: ShortInt; c: Integer;'),
    ('byte counter down, whole range', 'c := 0; for i := 255 downto 0 do c := c + 1; RI(c);', 'var i: Byte; c: Integer;'),
    ('local in function', 'RI(F(3));', 'function F(n: Integer): Integer;\nvar\n  i: Integer;\nbegin\n  Result := 0;\n  for i := 1 to n do\n    Result := Result + i;\nend;'),
    ('exit in function', 'RI(F(3));', 'function F(n: Integer): Integer;\nvar\n  i: Integer;\nbegin\n  Result := 0;\n  for i := 1 to n do\n  begin\n    Result := i;\n    if i = 2 then\n      Exit;\n  end;\nend;'),
    ('case in body with break', 'for i := 1 to 3 do case i of 1: RI(1); 2: Break; else RI(9); end; RN(\'e\');', 'var i: Integer;'),
    ('case in body with continue', 'for i := 1 to 3 do begin case i of 2: Continue; end; RI(i); end;', 'var i: Integer;'),
    ('with in body with break', 'for i := 1 to 3 do with r do begin a := i; if i = 2 then Break; end; RI(r.a); RI(i * 0);', 'type TR = record a: Integer; end;\nvar i: Integer; r: TR;'),
    ('with in body with continue', 'for i := 1 to 3 do with r do begin a := i; if i = 2 then Continue; RI(a); end;', 'type TR = record a: Integer; end;\nvar i: Integer; r: TR;'),
    ('try in body with break', 'for i := 1 to 3 do try RI(i); if i = 2 then Break; finally RI(i * 10); end; RN(\'e\');', 'var i: Integer;'),
    ('try in body with continue', 'for i := 1 to 3 do try if i = 2 then Continue; RI(i); finally RI(i * 10); end;', 'var i: Integer;'),
    ('except in body with continue', 'for i := 1 to 3 do try if i = 2 then raise Exception.Create(\'x\'); RI(i); except RN(\'c\'); Continue; end; RN(\'e\');', 'var i: Integer;'),
    ('except in body with break', 'for i := 1 to 3 do try if i = 2 then raise Exception.Create(\'x\'); RI(i); except RN(\'c\'); Break; end; RN(\'e\');', 'var i: Integer;'),
    ('try with temporaries, break', 'for i := 1 to 3 do with r do try if i = 2 then Break; a := i; finally RN(\'f\'); end; RI(r.a);', 'type TR = record a: Integer; end;\nvar i: Integer; r: TR;'),
    ('try with temporaries, continue', 'for i := 1 to 3 do with r do try if i = 2 then Continue; a := i; finally RN(\'f\'); end; RI(r.a);', 'type TR = record a: Integer; end;\nvar i: Integer; r: TR;'),
    ('try in a case in a loop, continue', 'for i := 1 to 3 do case i of 2: try Continue; finally RN(\'f\'); end; else RI(i); end;', 'var i: Integer;'),
    ('try in a case in a loop, break', 'for i := 1 to 3 do case i of 2: try Break; finally RN(\'f\'); end; else RI(i); end; RN(\'e\');', 'var i: Integer;'),
    ('except in a with in a loop, continue', "for i := 1 to 2 do with r do try raise Exception.Create('x'); except a := i; Continue; end; RI(r.a);", 'type TR = record a: Integer; end;\nvar i: Integer; r: TR;'),
    ('two tries, break', 'for i := 1 to 2 do try try Break; finally RN(\'a\'); end; finally RN(\'b\'); end; RN(\'e\');', 'var i: Integer;'),
    ('loop in try, break stays in', 'try for i := 1 to 3 do begin RI(i); Break; end; RN(\'a\'); finally RN(\'b\'); end;', 'var i: Integer;'),
    ('loop in except', 'try raise Exception.Create(\'x\'); except for i := 1 to 2 do begin if i = 2 then Break; RI(i); end; end; RN(\'e\');', 'var i: Integer;'),
    ('loop in finally', 'try RI(0); finally for i := 1 to 3 do begin if i = 2 then Continue; RI(i); end; end; RN(\'e\');', 'var i: Integer;'),
    ('string temp in bounds', "s := 'abc'; for i := 1 to Length(s + s) do RI(i);", 'var i: Integer; s: string;'),
]:
    add(N('for ' + name, body, decl))

ENUM = 'type TE = (e0, e1, e2);\nvar e: TE;'
for name, body in [
    ('up', 'for e := e0 to e2 do RI(Ord(e));'),
    ('down', 'for e := e2 downto e0 do RI(Ord(e));'),
    ('high only', 'for e := e2 to e2 do RI(Ord(e)); RN(\'e\');'),
    ('low only', 'for e := e0 downto e0 do RI(Ord(e)); RN(\'e\');'),
    ('empty', 'for e := e2 to e0 do RI(Ord(e)); RN(\'e\');'),
    ('empty down', 'for e := e0 downto e2 do RI(Ord(e)); RN(\'e\');'),
    ('break', 'for e := e0 to e2 do begin if e = e1 then Break; RI(Ord(e)); end;'),
    ('continue', 'for e := e0 to e2 do begin if e = e1 then Continue; RI(Ord(e)); end;'),
]:
    add(N('for enum ' + name, body, ENUM))

for name, body, decl in [
    ('boolean', 'for b := False to True do RB(b);', 'var b: Boolean;'),
    ('boolean down', 'for b := True downto False do RB(b);', 'var b: Boolean;'),
    ('char', "for c := 'a' to 'c' do RC(c);", 'var c: Char;'),
    ('char down', "for c := 'c' downto 'a' do RC(c);", 'var c: Char;'),
    ('ansichar', "for c := 'a' to 'c' do RC(Char(c));", 'var c: AnsiChar;'),
    ('widechar', "for c := 'a' to 'c' do RC(Char(c));", 'var c: WideChar;'),
    ('float counter', 'for d := 1 to 3 do RF(d);', 'var d: Double;'),
    ('string counter', "for s := 'a' to 'b' do RS(s);", 'var s: string;'),
    ('variant counter', 'for v := 1 to 2 do RI(v);', 'var v: Variant;'),
    ('variant end', 'v := 2; for i := 1 to v do RI(i);', 'var i: Integer; v: Variant;'),
    ('variant start', 'v := 1; for i := v to 2 do RI(i);', 'var i: Integer; v: Variant;'),
    ('float start', 'for i := 1.5 to 3 do RI(i);', 'var i: Integer;'),
    ('float end', 'for i := 1 to 3.5 do RI(i);', 'var i: Integer;'),
    ('string end', "for i := 1 to 'a' do RI(i);", 'var i: Integer;'),
    ('no result end', 'for i := 1 to P do RI(i);', 'var i: Integer;\nprocedure P;\nbegin\nend;'),
    ('nil end', 'for i := 1 to nil do RI(i);', 'var i: Integer;'),
    ('enum counter, integer bounds', 'for e := 0 to 1 do RI(Ord(e));', 'type TE = (e0, e1);\nvar e: TE;'),
    ('integer counter, enum bounds', 'for i := e0 to e1 do RI(i);', 'type TE = (e0, e1);\nvar i: Integer;'),
    ('other enum bound', 'for e := f0 to f1 do RI(Ord(e));', 'type TE = (e0, e1);\n  TF = (f0, f1);\nvar e: TE;'),
    ('assign to counter', 'for i := 1 to 3 do begin RI(i); i := 3; end;', 'var i: Integer;'),
    ('field counter', 'for r.a := 1 to 2 do RI(r.a);', 'type TR = record a: Integer; end;\nvar r: TR;'),
    ('element counter', 'for a[0] := 1 to 2 do RI(a[0]);', 'var a: array[0..1] of Integer;'),
    ('function counter', 'for F := 1 to 2 do RI(1);', 'function F: Integer;\nbegin\n  Result := 1;\nend;'),
    ('type counter', 'for Integer := 1 to 2 do RI(1);', ''),
    ('const counter', 'for c := 1 to 2 do RI(1);', 'const c = 1;'),
    ('const start out of range', 'c := 0; for b := -1 to 1 do c := c + 1; RI(c);', 'var b: Byte; c: Integer;'),
    ('with field counter', 'with r do for a := 1 to 2 do RI(a);', 'type TR = record a: Integer; end;\nvar r: TR;'),
    ('global counter in function', 'F; RI(i);', 'var i: Integer;\nprocedure F;\nbegin\n  for i := 1 to 2 do\n    RI(i);\nend;'),
    ('param counter', 'F(0);', 'procedure F(i: Integer);\nbegin\n  for i := 1 to 2 do\n    RI(i);\nend;'),
    ('var param counter', 'j := 0; F(j); RI(j);', 'var j: Integer;\nprocedure F(var i: Integer);\nbegin\n  for i := 1 to 2 do\n    RI(i);\nend;'),
    ('result counter', 'RI(F);', 'function F: Integer;\nbegin\n  for Result := 1 to 2 do\n    RI(Result);\nend;'),
]:
    add(A('for ' + name, body, decl))

# the counter after a loop is undefined in Delphi: what the engine leaves there, pinned
add(S('for const end out of range', 'c := 0; for b := 0 to 300 do c := c + 1; RI(c);', 'var b: Byte; c: Integer;', want='256'))
add(S('for counter after the loop', 'for i := 1 to 3 do ; RI(i); for i := 3 downto 1 do ; RI(i); for i := 5 to 1 do ; RI(i);', 'var i: Integer;', want='4,0,5'))
add(S('for counter after a break', 'for i := 1 to 3 do if i = 2 then Break; RI(i);', 'var i: Integer;', want='2'))
add(S('for byte counter after the top', 'for i := 254 to 255 do ; RI(i);', 'var i: Byte;', want='255'))

# ---- case -----------------------------------------------------------------------------------------------------------

for ty, lo, hi in INTS:
    r = sink(ty)
    labels = f'{lo}: RI(1); {lo + 1}, {lo + 2}: RI(2); {lo + 3}..{lo + 5}: RI(3); {hi}: RI(4); else RI(5); end;'
    for val in [lo, lo + 1, lo + 2, lo + 3, lo + 5, lo + 6, hi]:
        add(N(f'case {ty} {val}', f'x := {val}; case x of {labels}', f'var x: {ty};', guard=g64(ty)))
    add(N(f'case {ty} no match no else', f"x := {lo + 9}; case x of {lo}: RI(1); end; RN('e');", f'var x: {ty};', guard=g64(ty)))

CASE_CHAR = "'a': RI(1); 'b', 'c': RI(2); 'd'..'f': RI(3); else RI(4); end;"
for ty in ['Char', 'AnsiChar', 'WideChar']:
    for val in 'abdfz':
        add(N(f'case {ty} {val}', f"x := '{val}'; case x of {CASE_CHAR}", f'var x: {ty};'))

for val in ['e0', 'e1', 'e2', 'e3', 'e4']:
    add(N(f'case enum {val}', f'x := {val}; case x of e0: RI(1); e1, e2: RI(2); e3..e4: RI(3); end; RN(\'e\');', 'type TE = (e0, e1, e2, e3, e4);\nvar x: TE;'))
for val in ['True', 'False']:
    add(N(f'case boolean {val}', f'b := {val}; case b of True: RI(1); False: RI(2); end;', 'var b: Boolean;'))
    add(N(f'case boolean else {val}', f'b := {val}; case b of True: RI(1); else RI(2); end;', 'var b: Boolean;'))

for name, body, decl in [
    ('expression', 'i := 2; case i * 2 of 4: RI(1); else RI(2); end;', 'var i: Integer;'),
    ('function once', 'c := 0; case F of 0: RI(0); 1: RI(1); 2: RI(2); end; RI(c);', 'var c: Integer;\nfunction F: Integer;\nbegin\n  c := c + 1;\n  Result := c;\nend;'),
    ('record result', 'case F.a of 1: RI(1); else RI(2); end; RN(\'e\');', 'type TR = record a: Integer; end;\nfunction F: TR;\nbegin\n  Result.a := 1;\nend;'),
    ('field', 'r.a := 2; case r.a of 2: RI(1); end;', 'type TR = record a: Integer; end;\nvar r: TR;'),
    ('element', 'a[1] := 2; case a[1] of 2: RI(1); end;', 'var a: array[0..1] of Integer;'),
    ('semicolon before else', 'i := 9; case i of 1: RI(1); else RI(2); end;', 'var i: Integer;'),
    ('no semicolon before else', 'i := 9; case i of 1: RI(1) else RI(2); end;', 'var i: Integer;'),
    ('no semicolon before end', 'i := 1; case i of 1: RI(1) end;', 'var i: Integer;'),
    ('else without semicolon before end', 'i := 9; case i of 1: RI(1); else RI(2) end;', 'var i: Integer;'),
    ('else, several statements', 'i := 9; case i of 1: RI(1); else RI(2); RI(3); end; RI(4);', 'var i: Integer;'),
    ('else, a block', 'i := 9; case i of 1: RI(1); else begin RI(2); RI(3); end; end; RI(4);', 'var i: Integer;'),
    ('else, nothing', 'i := 9; case i of 1: RI(1); else end; RI(4);', 'var i: Integer;'),
    ('arm is a block', 'i := 1; case i of 1: begin RI(1); RI(2); end; 2: begin RI(3); end; end;', 'var i: Integer;'),
    ('arm is empty', 'i := 1; case i of 1: ; 2: RI(1); end; RI(2);', 'var i: Integer;'),
    ('arm is an if', 'i := 1; case i of 1: if i = 1 then RI(1) else RI(2); 2: RI(3); end;', 'var i: Integer;'),
    ('arm is a loop', 'i := 1; case i of 1: for j := 1 to 2 do RI(j); 2: RI(3); end;', 'var i, j: Integer;'),
    ('arm is a try', 'i := 1; case i of 1: try RI(1); finally RI(2); end; 2: RI(3); end;', 'var i: Integer;'),
    ('nested', 'i := 1; j := 2; case i of 1: case j of 1: RI(11); 2: RI(12); end; 2: RI(2); end;', 'var i, j: Integer;'),
    ('nested with else', 'i := 1; j := 3; case i of 1: case j of 1: RI(11); else RI(19); end; else RI(9); end;', 'var i, j: Integer;'),
    ('in function exit', 'RI(F(1)); RI(F(2));', 'function F(i: Integer): Integer;\nbegin\n  Result := 0;\n  case i of\n    1: begin Result := 10; Exit; end;\n  end;\n  Result := 20;\nend;'),
    ('in loop break', 'for i := 1 to 5 do begin case i of 3: Break; else RI(i); end; end; RN(\'e\');', 'var i: Integer;'),
    ('in loop continue', 'for i := 1 to 3 do begin case i of 2: Continue; end; RI(i); end;', 'var i: Integer;'),
    ('in while with selector temp', 'i := 0; while i < 3 do begin i := i + 1; case i + 0 of 2: Continue; end; RI(i); end;', 'var i: Integer;'),
    ('byte selector, integer labels', 'b := 200; case b of 200: RI(1); end;', 'var b: Byte;'),
    ('integer selector, byte value', 'i := 200; case i of 200: RI(1); end;', 'var i: Integer;'),
    ('hex labels', 'i := 16; case i of $10: RI(1); end;', 'var i: Integer;'),
    ('const labels', 'i := 2; case i of A: RI(1); B: RI(2); end;', 'const A = 1;\n  B = 2;\nvar i: Integer;'),
    ('const expression labels', 'i := 3; case i of 1 + 2: RI(1); else RI(2); end;', 'var i: Integer;'),
    ('negative labels', 'i := -2; case i of -3..-2: RI(1); -1: RI(2); end;', 'var i: Integer;'),
    ('char from string', "s := 'bc'; case s[2] of 'c': RI(1); end;", 'var s: string;'),
    ('ord of char', "c := 'a'; case Ord(c) of 97: RI(1); end;", 'var c: Char;'),
]:
    add(N('case ' + name, body, decl))

for name, body, decl in [
    ('string', "s := 'b'; case s of 'a': RI(1); 'b', 'c': RI(2); else RI(3); end;", 'var s: string;'),
    ('string range', "s := 'b'; case s of 'a'..'c': RI(1); else RI(3); end;", 'var s: string;'),
    ('string no match', "s := 'z'; case s of 'a': RI(1); end; RN('e');", 'var s: string;'),
    ('float', 'd := 1.5; case d of 1.5: RI(1); else RI(2); end;', 'var d: Double;'),
    ('variant', 'v := 1; case v of 1: RI(1); else RI(2); end;', 'var v: Variant;'),
    ('variable label', 'i := 1; j := 1; case i of j: RI(1); else RI(2); end;', 'var i, j: Integer;'),
    ('function label', 'i := 1; case i of F: RI(1); else RI(2); end;', 'var i: Integer;\nfunction F: Integer;\nbegin\n  Result := 1;\nend;'),
    ('no result selector', 'case P of 1: RI(1); end;', 'procedure P;\nbegin\nend;'),
    ('no result label', 'i := 1; case i of P: RI(1); end;', 'var i: Integer;\nprocedure P;\nbegin\nend;'),
    ('no result range end', 'i := 1; case i of 1..P: RI(1); end;', 'var i: Integer;\nprocedure P;\nbegin\nend;'),
    ('nil label', 'i := 1; case i of nil: RI(1); end;', 'var i: Integer;'),
    ('nil range end', 'i := 1; case i of 0..nil: RI(1); end;', 'var i: Integer;'),
    ('type mismatch label', "i := 1; case i of 'a': RI(1); end;", 'var i: Integer;'),
    ('duplicate label', 'i := 1; case i of 1: RI(1); 1: RI(2); end;', 'var i: Integer;'),
    ('overlapping ranges', 'i := 3; case i of 1..3: RI(1); 3..5: RI(2); end;', 'var i: Integer;'),
    ('inverted range', 'i := 3; case i of 5..1: RI(1); else RI(2); end;', 'var i: Integer;'),
    ('nothing at all', 'i := 1; case i of end; RI(1);', 'var i: Integer;'),
    ('only else', 'i := 1; case i of else RI(1); end;', 'var i: Integer;'),
    ('record selector', 'case r of 1: RI(1); end;', 'type TR = record a: Integer; end;\nvar r: TR;'),
    ('set selector', 'case s of 1: RI(1); end;', 'type TS = set of Byte;\nvar s: TS;'),
    ('enum selector, integer label', 'x := e1; case x of 1: RI(1); end;', 'type TE = (e0, e1);\nvar x: TE;'),
    ('integer selector, enum label', 'i := 1; case i of e1: RI(1); end;', 'type TE = (e0, e1);\nvar i: Integer;'),
    ('char selector, string label', "c := 'a'; case c of 'ab': RI(1); else RI(2); end;", 'var c: Char;'),
    ('statement after end of arm', 'i := 1; case i of 1: RI(1); RI(2); 2: RI(3); end;', 'var i: Integer;'),
]:
    add(A('case ' + name, body, decl))

# ---- try ------------------------------------------------------------------------------------------------------------

X = "raise Exception.Create('x')"
RAISER = "procedure P;\nbegin\n  " + X + ";\nend;"
for name, body, decl in [
    ('except not taken', 'try RI(1); except RI(2); end; RI(3);', ''),
    ('except taken', f'try RI(1); {X}; RI(2); except RI(3); end; RI(4);', ''),
    ('finally', 'try RI(1); finally RI(2); end; RI(3);', ''),
    ('finally with raise, caught outside', f'try try {X}; RI(1); finally RI(2); end; RI(3); except RI(4); end; RI(5);', ''),
    ('empty except', f'try {X}; except end; RI(1);', ''),
    ('empty finally', 'try RI(1); finally end; RI(2);', ''),
    ('empty try except', 'try except RI(1); end; RI(2);', ''),
    ('empty try finally', 'try finally RI(1); end; RI(2);', ''),
    ('no semicolon', 'try RI(1) finally RI(2) end; RI(3);', ''),
    ('no semicolon except', f'try {X} except RI(2) end; RI(3);', ''),
    ('reraise', f'try try {X}; except RI(1); raise; end; RI(2); except RI(3); end; RI(4);', ''),
    ('raise other in except', f"try try {X}; except RI(1); raise Exception.Create('y'); end; RI(2); except RI(3); end; RI(4);", ''),
    ('raise in finally', f"try try RI(1); finally raise Exception.Create('y'); end; RI(2); except RI(3); end; RI(4);", ''),
    ('raise in finally during raise', f"try try {X}; finally RI(1); raise Exception.Create('y'); end; except RI(3); end; RI(4);", ''),
    
    ('three levels, caught', f'try try try {X}; finally RI(1); end; finally RI(2); end; except RI(3); end;', ''),
    ('except in except', f"try {X}; except try raise Exception.Create('y'); except RI(1); end; RI(2); end; RI(3);", ''),
    ('finally in except', f"try {X}; except try RI(1); finally RI(2); end; RI(3); end; RI(4);", ''),
    ('except in finally', f"try RI(0); finally try {X}; except RI(1); end; RI(2); end; RI(3);", ''),
    ('finally in finally', 'try RI(1); finally try RI(2); finally RI(3); end; RI(4); end; RI(5);', ''),
    ('after an except, again', f'try {X}; except RI(1); end; try {X}; except RI(2); end; RI(3);', ''),
    ('from a procedure', 'try P; RI(1); except RI(2); end; RI(3);', RAISER),
    ('through a finally of a procedure', 'try Q; RI(1); except RI(2); end; RI(3);', RAISER + '\nprocedure Q;\nbegin\n  try\n    P;\n    RI(10);\n  finally\n    RI(11);\n  end;\nend;'),
    ('through two levels', 'try Q; except RI(2); end;', RAISER + '\nprocedure Q;\nbegin\n  P;\n  RI(10);\nend;'),
    ('function result after an exception', 'RI(F);', 'function F: Integer;\nbegin\n  Result := 1;\n  try\n    ' + X + ';\n  except\n    Result := 2;\n  end;\nend;'),
    ('finally sees the result', 'RI(F);', 'function F: Integer;\nbegin\n  Result := 1;\n  try\n    Result := 2;\n  finally\n    Result := Result + 10;\n  end;\nend;'),
    ('exit in try runs finally', 'P; RI(2);', 'procedure P;\nbegin\n  try\n    Exit;\n  finally\n    RI(1);\n  end;\n  RI(9);\nend;'),
    ('exit in except', 'P; RI(2);', 'procedure P;\nbegin\n  try\n    ' + X + ';\n  except\n    RI(1);\n    Exit;\n  end;\n  RI(9);\nend;'),
    ('exit in try except', 'P; RI(2);', 'procedure P;\nbegin\n  try\n    RI(1);\n    Exit;\n  except\n    RI(8);\n  end;\n  RI(9);\nend;'),
    ('exit through two finally', 'P; RI(3);', 'procedure P;\nbegin\n  try\n    try\n      Exit;\n    finally\n      RI(1);\n    end;\n  finally\n    RI(2);\n  end;\n  RI(9);\nend;'),
    ('exit in a loop in try', 'P; RI(2);', 'procedure P;\nvar\n  i: Integer;\nbegin\n  try\n    for i := 1 to 3 do\n      Exit;\n    RI(8);\n  finally\n    RI(1);\n  end;\n  RI(9);\nend;'),
    ('exit in main in try', 'try RI(1); Exit; finally RI(2); end; RI(3);', ''),
    ('while with raise', f'i := 0; while i < 3 do begin i := i + 1; try if i = 2 then {X}; RI(i); except RN(\'c\'); end; end;', 'var i: Integer;'),
    ('divide by zero', 'i := 0; try j := 1 div i; RI(j); except RI(1); end; RI(2);', 'var i, j: Integer;'),
    ('mod by zero', 'i := 0; try j := 1 mod i; RI(j); except RI(1); end; RI(2);', 'var i, j: Integer;'),
    ('conversion error', "try i := StrToInt('x'); RI(i); except RI(1); end; RI(2);", 'var i: Integer;'),
    ('strings stay right after raise', f"s := 'a'; try s := s + 'b'; {X}; s := s + 'c'; except s := s + 'd'; end; RS(s);", 'var s: string;'),
    ('locals stay right after raise', 'RI(F);', 'function F: Integer;\nvar\n  a, b: Integer;\nbegin\n  a := 1;\n  b := 2;\n  try\n    a := 10;\n    ' + X + ';\n  except\n    b := 20;\n  end;\n  Result := a + b;\nend;'),
    ('stack is back after a deep raise', 'try Rec(50); except RI(1); end; RI(F(2));', 'procedure Rec(n: Integer);\nvar\n  s: string;\nbegin\n  s := IntToStr(n);\n  if n = 0 then\n    ' + X + ';\n  Rec(n - 1);\n  RS(s);\nend;\nfunction F(x: Integer): Integer;\nbegin\n  Result := x * 2;\nend;'),
    ('as a branch', f'if 1 < 2 then try {X}; except RI(1); end else RI(2); RI(3);', ''),
    ('in else', f'if 1 > 2 then RI(1) else try {X}; except RI(2); end; RI(3);', ''),
    ('as a loop body', f'for i := 1 to 2 do try {X}; except RI(i); end;', 'var i: Integer;'),
    ('with in try', f'try with r do begin a := 1; {X}; end; except RI(r.a); end;', 'type TR = record a: Integer; end;\nvar r: TR;'),
    ('case in try', f'i := 1; try case i of 1: {X}; end; except RI(2); end;', 'var i: Integer;'),
    ('break out of a try in except', f'for i := 1 to 3 do begin try {X}; except try RI(i); finally RN(\'f\'); end; Break; end; end; RN(\'e\');', 'var i: Integer;'),
]:
    add(N('try ' + name, body, decl))

for name, body, decl in [
    ('except then finally', 'try RI(1); except RI(2); finally RI(3); end; RI(4);', ''),
    ('except then finally, raising', f'try {X}; except RI(2); finally RI(3); end; RI(4);', ''),
    ('finally then except', 'try RI(1); finally RI(2); except RI(3); end; RI(4);', ''),
    ('finally then except, raising', f'try {X}; finally RI(2); except RI(3); end; RI(4);', ''),
    ('exit in finally', 'P; RI(2);', 'procedure P;\nbegin\n  try\n    RI(1);\n  finally\n    Exit;\n  end;\n  RI(9);\nend;'),
    ('break in finally', 'for i := 1 to 3 do try RI(i); finally Break; end; RN(\'e\');', 'var i: Integer;'),
    ('continue in finally', 'for i := 1 to 2 do try RI(i); finally Continue; end; RN(\'e\');', 'var i: Integer;'),
    ('goto in finally', 'try RI(1); finally goto L; end; L: RI(2);', 'label L;'),
    ('goto out of try', 'try goto L; finally RI(1); end; L: RI(2);', 'label L;'),
    ('goto out of except', f'try {X}; except goto L; end; L: RI(2);', 'label L;'),
    ('goto into try', 'goto L; try L: RI(1); finally RI(2); end;', 'label L;'),
    ('goto into except', f'goto L; try {X}; except L: RI(1); end;', 'label L;'),
    ('goto within try', 'try goto L; RI(1); L: RI(2); finally RI(3); end;', 'label L;'),
    ('goto within except', f'try {X}; except goto L; RI(1); L: RI(2); end;', 'label L;'),
    ('goto within finally', 'try RI(0); finally goto L; RI(1); L: RI(2); end;', 'label L;'),
    ('reraise without exception', 'raise;', ''),
    ('reraise without exception, caught', 'try raise; except RI(1); end;', ''),
    ('raise a class never declared', "try raise TNoSuchClass.Create('x'); except RI(1); end;", ''),
    ('raise another constructor', "try raise Exception.CreateFmt('x', []); except RI(1); end;", ''),
    ('raise without a message', 'try raise Exception.Create; except RI(1); end;', ''),
    ('raise an integer', 'try raise 1; except RI(1); end;', ''),
    ('raise a variable', 'try raise r; except RI(1); end;', 'var r: Integer;'),
    ('raise integer message', 'try raise Exception.Create(1); except RI(1); end;', ''),
    ('raise with two messages', "try raise Exception.Create('a', 'b'); except RI(1); end;", ''),
    ('raise at', "try raise Exception.Create('a') at nil; except RI(1); end;", ''),
    ('on clause', "try raise Exception.Create('a'); except on E: Exception do RI(1); end;", ''),
    ('on clause without a name', "try raise Exception.Create('a'); except on Exception do RI(1); end;", ''),
    ('raise before until', "i := 0; try repeat raise Exception.Create('a') until i = 1; except RI(1); end;", 'var i: Integer;'),
    ('bare raise before else', "try try raise Exception.Create('a'); except if 1 < 2 then raise else RI(1); end; except RI(2); end;", ''),
    ('bare raise before until', "i := 0; try try raise Exception.Create('a'); except repeat raise until i = 1; end; except RI(1); end;", 'var i: Integer;'),
    ('bare raise before end', "try try raise Exception.Create('a'); except begin raise end; end; except RI(1); end;", ''),
    ('bare raise before except', "try raise except RI(1); end;", ''),
    ('bare raise before finally', "try try raise finally RI(1); end; except RI(2); end;", ''),
]:
    add(A('try ' + name, body, decl))

# what stays in the report after an uncaught exception
add(S('try uncaught', f'RI(1); {X}; RI(2);', want='1#R:erCustomError:x'))
add(S('try uncaught runs finally', f'try {X}; finally RI(1); end; RI(2);', want='1#R:erCustomError:x'))
add(S('try uncaught from a procedure', 'RI(1); P; RI(2);', RAISER, want='1#R:erCustomError:x'))
add(S('try uncaught reraised', f"try {X}; except RI(1); raise; end; RI(2);", want='1#R:erCustomError:x'))
add(S('try uncaught, other message', f"try {X}; except raise Exception.Create('y'); end;", want='#R:erCustomError:y'))
add(S('try uncaught in finally replaces', f"try {X}; finally raise Exception.Create('y'); end;", want='#R:erCustomError:y'))
add(S('try uncaught, expression message', "s := 'a'; raise Exception.Create(s + 'b');", 'var s: string;', want='#R:erCustomError:ab'))
add(S('try uncaught divide by zero', 'i := 0; RI(1 div i);', 'var i: Integer;', want='#R:ErDivideByZero'))
add(S('try message in except', f"try {X}; except RS(ExceptionToString(ExceptionType, ExceptionParam)); end;", want='x'))

# ---- exit -----------------------------------------------------------------------------------------------------------

for name, body, decl in [
    ('in main', 'RI(1); Exit; RI(2);', ''),
    ('in procedure', 'P; RI(2);', 'procedure P;\nbegin\n  RI(1);\n  Exit;\n  RI(9);\nend;'),
    ('in function keeps result', 'RI(F);', 'function F: Integer;\nbegin\n  Result := 1;\n  Exit;\n  Result := 2;\nend;'),
    ('in if', 'P(1); P(2);', 'procedure P(x: Integer);\nbegin\n  if x = 1 then\n    Exit;\n  RI(x);\nend;'),
    ('in if else', 'P(1); P(2);', 'procedure P(x: Integer);\nbegin\n  if x = 1 then\n    Exit\n  else\n    RI(x);\n  RI(x * 10);\nend;'),
    ('in loops', 'RI(F);', 'function F: Integer;\nvar\n  i, j: Integer;\nbegin\n  Result := 0;\n  for i := 1 to 3 do\n    for j := 1 to 3 do\n    begin\n      Result := Result + 1;\n      if j = 2 then\n        Exit;\n    end;\nend;'),
    ('in with', 'P; RI(r.a);', 'type TR = record a: Integer; end;\nvar r: TR;\nprocedure P;\nbegin\n  with r do\n  begin\n    a := 1;\n    Exit;\n  end;\nend;'),
    ('in case', 'P(1); P(2);', 'procedure P(x: Integer);\nbegin\n  case x of\n    1: Exit;\n  end;\n  RI(x);\nend;'),
    ('in repeat', 'P; RI(2);', 'procedure P;\nbegin\n  repeat\n    RI(1);\n    Exit;\n  until False;\nend;'),
    ('with locals', 'RS(F);', "function F: string;\nvar\n  s: string;\nbegin\n  s := 'a';\n  Result := s + 'b';\n  Exit;\nend;"),
    ('then a call', 'P; P;', 'procedure P;\nbegin\n  RI(1);\n  Exit;\nend;'),
]:
    add(N('exit ' + name, body, decl))

for name, body, decl in [
    ('with a value', 'RI(F);', 'function F: Integer;\nbegin\n  Exit(1);\nend;'),
    ('with empty parentheses', 'RI(1); Exit(); RI(2);', ''),
    ('in procedure with a value', 'P; RI(2);', 'procedure P;\nbegin\n  Exit(1);\nend;'),
    ('as a variable', 'Exit := 1; RI(Exit);', 'var Exit: Integer;'),
]:
    add(A('exit ' + name, body, decl))

# ---- goto -----------------------------------------------------------------------------------------------------------

for name, body, decl in [
    ('forward', 'goto L; RI(1); L: RI(2);', 'label L;'),
    ('backward', 'i := 0; L: i := i + 1; if i < 3 then goto L; RI(i);', 'label L;\nvar i: Integer;'),
    ('two labels', 'goto B; A: RI(1); goto C; B: RI(2); goto A; C: RI(3);', 'label A, B, C;'),
    ('two label blocks', 'goto B; A: RI(1); Exit; B: RI(2); goto A;', 'label A;\nlabel B;'),
    ('label before end', 'goto L; RI(1); L: end_;\n', 'label L;\nprocedure end_;\nbegin\n  RI(2);\nend;'),
    ('label before a block', 'goto L; RI(1); L: begin RI(2); end;', 'label L;'),
    ('label before a loop', 'goto L; RI(1); L: for i := 1 to 2 do RI(i);', 'label L;\nvar i: Integer;'),
    ('label before an if', 'goto L; RI(1); L: if 1 < 2 then RI(2);', 'label L;'),
    ('in a procedure', 'P;', 'procedure P;\nlabel\n  L;\nbegin\n  goto L;\n  RI(1);\n  L:\n  RI(2);\nend;'),
    ('same name in two procedures', 'P; Q;', 'procedure P;\nlabel\n  L;\nbegin\n  goto L;\n  RI(1);\n  L:\n  RI(2);\nend;\nprocedure Q;\nlabel\n  L;\nbegin\n  goto L;\n  RI(3);\n  L:\n  RI(4);\nend;'),
    ('in a case arm', 'i := 1; case i of 1: begin goto L; RI(1); L: RI(2); end; end;', 'label L;\nvar i: Integer;'),
    ('as an if branch', 'if 1 < 2 then goto L; RI(1); L: RI(2);', 'label L;'),
    ('as an else branch', 'if 1 > 2 then RI(0) else goto L; RI(1); L: RI(2);', 'label L;'),
    ('inside a begin', 'begin goto L; RI(1); L: RI(2); end; RI(3);', 'label L;'),
    ('out of a begin', 'begin goto L; RI(1); end; RI(2); L: RI(3);', 'label L;'),
    # what the jump leaves is popped: a thousand calls keep the stack as it was
    ('out of nested statements in a routine', 'c := 0; for k := 1 to 1000 do P(c); RI(c);',
     'type TR = record a: Integer; end;\nprocedure P(var c: Integer);\nlabel L;\nvar i, j: Integer; r: TR;\nbegin\n'
     '  for i := 1 to 3 do case i of 2: with r do begin for j := 1 to 2 do goto L; end; end;\n  L: c := c + 1;\nend;\nvar c, k: Integer;'),
    ('back out of a for', 'n := 0; L: n := n + 1; for i := 1 to 3 do if n < 5 then goto L; RI(n);', 'label L;\nvar i, n: Integer;'),
    ('back out of a case and a for', 'n := 0; L: n := n + 1; case n of 1, 2, 3: for i := 1 to 3 do begin s := IntToStr(i); goto L; end; end; RI(n); RS(s);',
     'label L;\nvar i, n: Integer; s: string;'),
]:
    add(N('goto ' + name, body, decl))

for name, body, decl in [
    ('out of a for', 'for i := 1 to 3 do begin RI(i); goto L; end; RI(8); L: RI(9);', 'label L;\nvar i: Integer;'),
    ('out of a while', 'i := 0; while True do begin i := i + 1; if i = 2 then goto L; end; RI(8); L: RI(i);', 'label L;\nvar i: Integer;'),
    ('out of a repeat', 'i := 0; repeat i := i + 1; if i = 2 then goto L; until False; RI(8); L: RI(i);', 'label L;\nvar i: Integer;'),
    ('into a begin', 'goto L; begin RI(1); L: RI(2); end;', 'label L;'),
    ('into a case arm', 'i := 2; goto L; case i of 1: begin L: RI(1); end; end;', 'label L;\nvar i: Integer;'),
    ('as a case arm', 'i := 1; case i of 1: goto L; end; RI(1); L: RI(2);', 'label L;\nvar i: Integer;'),
    ('out of a case arm', 'i := 1; case i of 1: begin goto L; end; end; RI(8); L: RI(9);', 'label L;\nvar i: Integer;'),
    ('out of a with', 'with r do begin a := 1; goto L; end; RI(8); L: RI(r.a);', 'label L;\ntype TR = record a: Integer; end;\nvar r: TR;'),
    ('into a with', 'goto L; with r do begin L: a := 1; end; RI(r.a);', 'label L;\ntype TR = record a: Integer; end;\nvar r: TR;'),
    ('inside a for', 'for i := 1 to 2 do begin goto L; RI(9); L: RI(i); end;', 'label L;\nvar i: Integer;'),
    ('inside a while', 'i := 0; while i < 2 do begin i := i + 1; goto L; RI(9); L: RI(i); end;', 'label L;\nvar i: Integer;'),
    ('inside a repeat', 'i := 0; repeat i := i + 1; goto L; RI(9); L: RI(i); until i = 2;', 'label L;\nvar i: Integer;'),
    ('inside a with', 'with r do begin goto L; a := 9; L: a := 1; end; RI(r.a);', 'label L;\ntype TR = record a: Integer; end;\nvar r: TR;'),
    ('numeric label', 'goto 1; RI(1); 1: RI(2);', 'label 1;'),
    ('unknown label', 'goto L; RI(1);', ''),
    ('variable as a label', 'goto i; RI(1);', 'var i: Integer;'),
    ('label twice in a list', 'goto L; L: RI(1);', 'label L, L;'),
    ('label set twice', 'goto L; L: RI(1); L: RI(2);', 'label L;'),
    ('label as a variable', 'L := 1;', 'label L;'),
    ('variable like a label', 'RI(1);', 'var L: Integer;\nlabel L;'),
    ('label without a colon', 'goto L; L RI(1);', 'label L;'),
    ('goto a label of the main', 'P; L: RI(1);', 'label L;\nprocedure P;\nbegin\n  goto L;\nend;'),
    ('goto nothing', 'goto ;', 'label L;'),
]:
    add(A('goto ' + name, body, decl))

# not set: noticed where TbtString has 8 bits only, see lang_err
add(A('goto unset label', 'RI(1);', 'label L;', guard='UNICODE'))
add(A('goto unset label, used', 'goto L; RI(1);', 'label L;', guard='UNICODE'))
add(A('goto label like a variable', 'RI(1);', 'label L;\nvar L: Integer;', guard='UNICODE'))
add(S('goto unset label, 8 bits', 'RI(1);', 'label L;', want='#C:ecUnSetLabel@4:5', guard='!UNICODE'))
add(S('goto unset label, used, 8 bits', 'goto L; RI(1);', 'label L;', want='#C:ecUnSetLabel@4:5', guard='!UNICODE'))
add(S('goto label like a variable, 8 bits', 'RI(1);', 'label L;\nvar L: Integer;', want='#C:ecUnSetLabel@5:5', guard='!UNICODE'))

# Delphi takes these and its program then runs on an uninitialized loop: no judge
add(S('goto into an if', 'goto L; if 1 > 2 then begin L: RI(1); end;', 'label L;'))
add(S('goto into a for', 'goto L; for i := 1 to 2 do begin L: RI(i); end;', 'label L;\nvar i: Integer;'))
add(S('goto into a while', 'i := 1; goto L; while i < 2 do begin L: i := i + 1; end; RI(i);', 'label L;\nvar i: Integer;'))
add(S('goto into a repeat', 'i := 0; goto L; repeat i := i + 1; L: until i > 0; RI(i);', 'label L;\nvar i: Integer;'))

# ---- with -----------------------------------------------------------------------------------------------------------

R = 'type TR = record a, b: Integer; end;\n'
R2 = 'type TI = record x, y: Integer; end;\n  TR = record a: Integer; i: TI; end;\n'
for name, body, decl in [
    ('assigns', 'with r do begin a := 1; b := 2; end; RI(r.a); RI(r.b);', R + 'var r: TR;'),
    ('reads', 'r.a := 1; r.b := 2; with r do RI(a + b);', R + 'var r: TR;'),
    ('field hides a variable', 'a := 5; r.a := 1; with r do RI(a); RI(a);', R + 'var r: TR; a: Integer;'),
    ('variable still seen', 'c := 5; r.a := 1; with r do RI(a + c);', R + 'var r: TR; c: Integer;'),
    ('routine still seen', 'r.a := 1; with r do RI(F(a));', R + 'var r: TR;\nfunction F(x: Integer): Integer;\nbegin\n  Result := x + 1;\nend;'),
    ('field hides a routine', 'r.a := 1; with r do RI(a);', R + 'var r: TR;\nfunction a: Integer;\nbegin\n  Result := 9;\nend;'),
    ('field hides a constant', 'r.a := 1; with r do RI(a); RI(a);', R + 'const a = 9;\nvar r: TR;'),
    ('nested', 'r.a := 0; r.b := 0; s.a := 0; s.b := 0; with r do with s do begin a := 1; b := 2; end; RI(r.a); RI(s.a); RI(r.b); RI(s.b);', R + 'var r, s: TR;'),
    ('two subjects', 'r.a := 0; r.b := 0; s.a := 0; s.b := 0; with r, s do begin a := 1; b := 2; end; RI(r.a); RI(s.a); RI(r.b); RI(s.b);', R + 'var r, s: TR;'),
    ('two subjects of two types', 'with r, q do begin a := 1; c := 2; end; RI(r.a); RI(q.c);', R + '  TQ = record c: Integer; end;\nvar r: TR; q: TQ;'),
    ('three subjects', 'with r, q, p do begin a := 1; c := 2; d := 3; end; RI(r.a); RI(q.c); RI(p.d);', R + '  TQ = record c: Integer; end;\n  TP = record d: Integer; end;\nvar r: TR; q: TQ; p: TP;'),
    ('inner record', 'with r.i do begin x := 1; y := 2; end; RI(r.i.x + r.i.y);', R2 + 'var r: TR;'),
    ('inner through outer', 'with r do with i do begin x := 1; a := 2; end; RI(r.i.x); RI(r.a);', R2 + 'var r: TR;'),
    ('inner field path', 'with r do begin i.x := 1; i.y := 2; end; RI(r.i.x + r.i.y);', R2 + 'var r: TR;'),
    ('array element', 'a[0].x := 0; with a[1] do x := 5; RI(a[1].x); RI(a[0].x);', 'type TI = record x: Integer; end;\nvar a: array[0..1] of TI;'),
    ('element address once', 'a[0].x := 0; a[1].x := 0; n := 0; with a[n] do begin n := 1; x := 5; end; RI(a[0].x); RI(a[1].x);', 'type TI = record x: Integer; end;\nvar a: array[0..1] of TI; n: Integer;'),
    ('dynamic element', 'SetLength(a, 2); with a[1] do x := 5; RI(a[1].x);', 'type TI = record x: Integer; end;\nvar a: array of TI;'),
    ('array in a field', 'with r do begin v[1] := 5; RI(v[1]); end; RI(r.v[1]);', 'type TR = record v: array[0..1] of Integer; end;\nvar r: TR;'),
    ('string in a field', "with r do begin s := 'ab'; s[1] := 'x'; RS(s); end;", 'type TR = record s: string; end;\nvar r: TR;'),
    ('function result', 'with F do RI(a + b);', R + 'function F: TR;\nbegin\n  Result.a := 1;\n  Result.b := 2;\nend;'),
    ('function result, two reads', 'c := 0; with F do begin RI(a); RI(b); end; RI(c);', R + 'var c: Integer;\nfunction F: TR;\nbegin\n  c := c + 1;\n  Result.a := 1;\n  Result.b := 2;\nend;'),
    ('function result in a loop', 'for i := 1 to 2 do with F(i) do RI(a + b);', R + 'var i: Integer;\nfunction F(x: Integer): TR;\nbegin\n  Result.a := x;\n  Result.b := 2;\nend;'),
    ('parameter', 'r.a := 1; P(r);', R + 'var r: TR;\nprocedure P(q: TR);\nbegin\n  with q do\n  begin\n    a := a + 1;\n    RI(a);\n  end;\nend;'),
    ('value parameter stays', 'r.a := 1; P(r); RI(r.a);', R + 'var r: TR;\nprocedure P(q: TR);\nbegin\n  with q do\n    a := 9;\nend;'),
    ('var parameter', 'r.a := 1; P(r); RI(r.a);', R + 'var r: TR;\nprocedure P(var q: TR);\nbegin\n  with q do\n    a := 9;\nend;'),
    ('const parameter', 'r.a := 1; P(r);', R + 'var r: TR;\nprocedure P(const q: TR);\nbegin\n  with q do\n    RI(a);\nend;'),
    ('local', 'P;', R + 'procedure P;\nvar\n  q: TR;\nbegin\n  with q do\n  begin\n    a := 7;\n    RI(a);\n  end;\nend;'),
    ('result', 'RI(F.a);', R + 'function F: TR;\nbegin\n  with Result do\n  begin\n    a := 7;\n    b := 8;\n  end;\nend;'),
    ('in a loop, break', 'for i := 1 to 3 do with r do begin a := i; if i = 2 then Break; end; RI(r.a);', R + 'var r: TR; i: Integer;'),
    ('in a loop, continue', 'for i := 1 to 3 do with r do begin if i = 2 then Continue; a := i; end; RI(r.a);', R + 'var r: TR; i: Integer;'),
    ('loop in it', 'r.a := 0; with r do for i := 1 to 3 do a := a + i; RI(r.a);', R + 'var r: TR; i: Integer;'),
    ('call in it', 'with r do begin a := 1; P(a); b := a; end; RI(r.b);', R + 'var r: TR;\nprocedure P(var x: Integer);\nbegin\n  x := x + 1;\nend;'),
    ('exit in it', 'P; RI(r.a); RI(F(1));', R + 'var r: TR;\nprocedure P;\nbegin\n  with r do\n  begin\n    a := 1;\n    Exit;\n  end;\nend;\nfunction F(x: Integer): Integer;\nbegin\n  Result := x + 1;\nend;'),
    ('try in it', "with r do try a := 1; raise Exception.Create('x'); except b := 2; end; RI(r.a + r.b);", R + 'var r: TR;'),
    ('in try', "try with r do begin a := 1; raise Exception.Create('x'); end; except RI(r.a); end;", R + 'var r: TR;'),
    ('stack is back after it', 'with r do a := 1; with r do b := 2; RI(F(r.a + r.b));', R + 'var r: TR;\nfunction F(x: Integer): Integer;\nbegin\n  Result := x + 1;\nend;'),
    ('empty body', 'with r do ; RI(1);', R + 'var r: TR;'),
    ('whole record through the other', 'with r do begin a := 1; b := 2; end; s := r; RI(s.a + s.b);', R + 'var r, s: TR;'),
    ('as a branch', 'if 1 < 2 then with r do a := 1 else RI(9); RI(r.a);', R + 'var r: TR;'),
    ('in an arm', 'i := 1; case i of 1: with r do a := 1; else RI(9); end; RI(r.a);', R + 'var r: TR; i: Integer;'),
    ('object', "o := TStringList.Create; with o do begin Add('a'); Add('b'); RI(Count); end; o.Free;", 'var o: TStringList;'),
    ('object method hides a routine', "o := TStringList.Create; with o do begin Clear; RI(Count); end; o.Free;", 'var o: TStringList;\nprocedure Clear;\nbegin\n  RI(9);\nend;'),
    ('object property write', "o := TStringList.Create; with o do Text := 'a'; RI(o.Count); o.Free;", 'var o: TStringList;'),
    ('new object', "with TStringList.Create do begin Add('a'); RI(Count); Free; end;", ''),
]:
    add(N('with ' + name, body, decl))

for name, body, decl in [
    ('subject in a subject', 'with r, i do begin a := 1; x := 2; y := 3; end; RI(r.a); RI(r.i.x); RI(r.i.y);', R2 + 'var r: TR;'),
    ('integer', 'with i do RI(1);', 'var i: Integer;'),
    ('string', 'with s do RI(1);', 'var s: string;'),
    ('array', 'with a do RI(1);', 'var a: array[0..1] of Integer;'),
    ('constant', 'with 1 do RI(1);', ''),
    ('procedure', 'with P do RI(1);', 'procedure P;\nbegin\nend;'),
    ('unknown', 'with x do RI(1);', ''),
    ('type', 'with TR do RI(1);', R),
    ('no do', 'with r RI(1);', R + 'var r: TR;'),
    ('field unknown', 'with r do z := 1;', R + 'var r: TR;'),
    ('host constant', 'with C do RI(a);', 'const C = 1;'),
    ('empty list', 'with do RI(1);', ''),
    ('comma then do', 'with r, do RI(1);', R + 'var r: TR;'),
]:
    add(A('with ' + name, body, decl))

# ---- assignment, in depth -------------------------------------------------------------------------------------------

DEEP = ('type TI = record v: array[0..2] of Integer; s: string; end;\n'
        '  TW = record i: TI; d: array of TI; end;\n'
        'var o: array[1..2] of TW; n: Integer; m: array of array of TW;')
for name, body in [
    ('static in record in array', 'o[2].i.v[2] := 0; o[1].i.v[1] := 0; o[1].i.v[2] := 7; RI(o[1].i.v[2]); RI(o[2].i.v[2]); RI(o[1].i.v[1]);'),
    ('index from a variable', 'n := 2; o[n].i.v[n] := 7; RI(o[2].i.v[2]);'),
    ('index from an expression', 'n := 1; o[n + 1].i.v[n * 2] := 7; RI(o[2].i.v[2]);'),
    ('index from an element', 'o[1].i.v[0] := 2; o[o[1].i.v[0]].i.v[o[1].i.v[0]] := 7; RI(o[2].i.v[2]);'),
    ('dynamic in record in array', 'SetLength(o[1].d, 2); o[1].d[1].v[2] := 7; RI(o[1].d[1].v[2]); RI(o[1].d[0].v[2]);'),
    ('string in dynamic', "SetLength(o[1].d, 2); o[1].d[1].s := 'ab'; RS(o[1].d[1].s); RC(o[1].d[1].s[2]);"),
    ('char in string in dynamic', "SetLength(o[1].d, 2); o[1].d[1].s := 'ab'; o[1].d[1].s[2] := 'x'; RS(o[1].d[1].s);"),
    ('two dimensions', 'SetLength(m, 2); SetLength(m[1], 2); m[1][1].i.v[2] := 7; RI(m[1][1].i.v[2]);'),
    ('three dimensions of dynamics', 'SetLength(m, 1); SetLength(m[0], 1); SetLength(m[0][0].d, 1); m[0][0].d[0].v[1] := 5; RI(m[0][0].d[0].v[1]);'),
    ('record copied whole', "o[1].i.v[0] := 1; o[1].i.s := 'a'; o[2].i := o[1].i; o[2].i.v[0] := 2; o[2].i.s := 'b'; RI(o[1].i.v[0]); RS(o[1].i.s); RI(o[2].i.v[0]); RS(o[2].i.s);"),
    ('static array copied whole', 'o[1].i.v[0] := 1; o[2].i.v := o[1].i.v; o[2].i.v[0] := 2; RI(o[1].i.v[0]); RI(o[2].i.v[0]);'),
    ('dynamic array shared', 'SetLength(o[1].d, 1); o[2].d := o[1].d; o[2].d[0].v[0] := 2; RI(o[1].d[0].v[0]);'),
    ('array element of records copied', 'o[1].i.v[0] := 1; o[2] := o[1]; o[2].i.v[0] := 2; RI(o[1].i.v[0]); RI(o[2].i.v[0]);'),
    ('field from a function', 'o[1].i.v[0] := F(1); RI(o[1].i.v[0]);'),
    ('field to a var parameter', 'P(o[1].i.v[2]); RI(o[1].i.v[2]);'),
    ('record to a var parameter', 'Q(o[1].i); RI(o[1].i.v[2]);'),
    ('field by string index', "o[1].i.s := 'abc'; RC(o[1].i.s[2]); RI(Length(o[1].i.s));"),
    ('add to itself', 'o[1].i.v[1] := 1; o[1].i.v[1] := o[1].i.v[1] + o[1].i.v[1]; RI(o[1].i.v[1]);'),
]:
    add(N('assign ' + name, body, DEEP + '\nfunction F(x: Integer): Integer;\nbegin\n  Result := x + 1;\nend;\nprocedure P(var x: Integer);\nbegin\n  x := 9;\nend;\nprocedure Q(var x: TI);\nbegin\n  x.v[2] := 9;\nend;'))

for name, body, decl in [
    ('string char', "s := 'abc'; s[2] := 'x'; RS(s);", 'var s: string;'),
    ('string char, first and last', "s := 'abc'; s[1] := 'x'; s[Length(s)] := 'y'; RS(s);", 'var s: string;'),
    ('string shared, then changed', "s := 'abc'; t := s; t[1] := 'x'; RS(s); RS(t);", 'var s, t: string;'),
    ('ansistring char', "s := 'abc'; s[2] := 'x'; RA(s);", 'var s: AnsiString;'),
    ('widestring char', "s := 'abc'; s[2] := 'x'; RW(s);", 'var s: WideString;'),
    ('string elements', "SetLength(a, 2); a[1] := 'ab'; a[1][2] := 'x'; RS(a[1]);", 'var a: array of string;'),
    ('static string elements', "a[1] := 'ab'; a[1][2] := 'x'; RS(a[1]);", 'var a: array[0..1] of string;'),
    ('record to record', 'r.a := 1; s := r; s.a := 2; RI(r.a); RI(s.a);', R + 'var r, s: TR;'),
    ('record from function', 's := F; RI(s.a);', R + 'var s: TR;\nfunction F: TR;\nbegin\n  Result.a := 1;\nend;'),
    ('field of function result', 'RI(F.a);', R + 'function F: TR;\nbegin\n  Result.a := 1;\nend;'),
    ('field of function result, then more', 'RI(F.a + F.a);', R + 'function F: TR;\nbegin\n  Result.a := 1;\nend;'),
    ('char of function result', "RC(F[1]);", "function F: string;\nbegin\n  Result := 'ab';\nend;"),
    ('byte in integer', 'i := 300; b := i; RI(b);', 'var i: Integer; b: Byte;'),
    ('integer in byte', 'b := 200; i := b; RI(i);', 'var i: Integer; b: Byte;'),
    ('shortint from byte', 'b := 200; s := b; RI(s);', 'var s: ShortInt; b: Byte;'),
    ('int64 in integer', 'x := 4294967297; i := x; RI(i);', 'var i: Integer; x: Int64;'),
    ('integer to double', 'i := 3; d := i; RF(d);', 'var i: Integer; d: Double;'),
    ('char to string', "c := 'a'; s := c; RS(s);", 'var c: Char; s: string;'),
    ('nil to string', "s := 'a'; s := ''; RI(Length(s));", 'var s: string;'),
    ('enum', 'e := e1; RI(Ord(e));', 'type TE = (e0, e1);\nvar e: TE;'),
    ('set', 's := [1, 2]; if 2 in s then RI(1);', 'type TS = set of Byte;\nvar s: TS;'),
    ('variant', 'v := 1; RI(v); v := 2; RI(v);', 'var v: Variant;'),
    ('parenthesized source', 'i := (1 + 2) * 3; RI(i);', 'var i: Integer;'),
]:
    add(N('assign ' + name, body, decl))

for name, body, decl in [
    ('element of function result', 'RI(F[1]);', 'type TA = array of Integer;\nfunction F: TA;\nbegin\n  SetLength(Result, 2);\n  Result[1] := 5;\nend;'),
    ('field of element of function result', 'RI(F[1].a);', R + '  TA = array of TR;\nfunction F: TA;\nbegin\n  SetLength(Result, 2);\n  Result[1].a := 5;\nend;'),
    ('nil to array', 'SetLength(a, 1); a := nil; RI(Length(a));', 'var a: array of Integer;'),
    ('two dimensions, comma', 'SetLength(m, 2); SetLength(m[1], 2); m[1, 1].a := 7; RI(m[1, 1].a);', R + 'var m: array of array of TR;'),
    ('to a constant', 'c := 1;', 'const c = 1;'),
    ('to a function', 'F := 1;', 'function F: Integer;\nbegin\n  Result := 1;\nend;'),
    ('to a procedure', 'P := 1;', 'procedure P;\nbegin\nend;'),
    ('to a type', 'Integer := 1;', ''),
    ('to a literal', '1 := 1;', ''),
    ('to a string literal', "'a' := 'b';", ''),
    ('to a parenthesized variable', '(i) := 1;', 'var i: Integer;'),
    ('to a function result field', 'F.a := 1;', R + 'function F: TR;\nbegin\nend;'),
    ('to a function result element', 'F[0] := 1;', 'type TA = array of Integer;\nfunction F: TA;\nbegin\n  SetLength(Result, 1);\nend;'),
    ('to a function result char', "F[1] := 'a';", 'function F: string;\nbegin\nend;'),
    ('to a call of a function result char', "RI(1); F()[1] := 'a';", 'function F: string;\nbegin\nend;'),
    ('to a call', 'F(1) := 1;', 'function F(x: Integer): Integer;\nbegin\n  Result := x;\nend;'),
    ('to a const parameter', 'P(1);', 'procedure P(const x: Integer);\nbegin\n  x := 2;\n  RI(x);\nend;'),
    ('to a const record parameter field', 'P(r);', R + 'var r: TR;\nprocedure P(const x: TR);\nbegin\n  x.a := 2;\n  RI(x.a);\nend;'),
    ('value of a statement', 'i := 1 RI(i);', 'var i: Integer;'),
    ('no value', 'i := ;', 'var i: Integer;'),
    ('wrong operator', 'i = 1;', 'var i: Integer;'),
    ('compare alone', 'i;', 'var i: Integer;'),
    ('literal alone', '1;', ''),
    ('parenthesized literal alone', '(1);', ''),
    ('string to integer', "i := 'x'; RI(i);", 'var i: Integer;'),
    ('integer to string', 's := 1; RS(s);', 'var s: string;'),
    ('double to integer', 'i := 1.5; RI(i);', 'var i: Integer;'),
    ('record to integer', 'i := r; RI(i);', R + 'var r: TR; i: Integer;'),
    ('integer to record', 'r := 1;', R + 'var r: TR;'),
    ('other record of the same shape', 'r.a := 1; s := r; RI(s.a);', R + '  TS = record a, b: Integer; end;\nvar r: TR; s: TS;'),
    ('no result to a variable', 'i := P;', 'var i: Integer;\nprocedure P;\nbegin\nend;'),
    ('char from a two char string', "c := 'ab';", 'var c: Char;'),
    ('index on an integer', 'i[0] := 1;', 'var i: Integer;'),
    ('index on a record', 'r[0] := 1;', R + 'var r: TR;'),
    ('field on an integer', 'i.a := 1;', 'var i: Integer;'),
    ('field on an array', 'a.x := 1;', 'var a: array[0..1] of Integer;'),
    ('field on a string', 's.x := 1;', 'var s: string;'),
    ('unknown field', 'r.z := 1;', R + 'var r: TR;'),
    ('float index', 'a[1.5] := 1;', 'var a: array[0..1] of Integer;'),
    ('string index', "a['x'] := 1;", 'var a: array[0..1] of Integer;'),
    ('no result index', 'a[P] := 1;', 'var a: array[0..1] of Integer;\nprocedure P;\nbegin\nend;'),
    ('string with a float index', 's[1.5] := #65;', 'var s: string;'),
    ('string with a no result index', 's[P] := #65;', 'var s: string;\nprocedure P;\nbegin\nend;'),
    ('string with a string index', "RC(s['a']);", 'var s: string;'),
    ('char from an integer into a string', 's[1] := 65;', 'var s: string;'),
    ('unclosed index', 'a[0 := 1;', 'var a: array[0..1] of Integer;'),
    ('unclosed string index', 's[1 := #65;', 'var s: string;'),
    ('index on a function result of integer', 'RI(F[0]);', 'function F: Integer;\nbegin\n  Result := 1;\nend;'),
    ('field on a function result of integer', 'RI(F.a);', 'function F: Integer;\nbegin\n  Result := 1;\nend;'),
    ('element, unknown left', 'x[0] := 1;', ''),
    ('variable as a call', 'i(1);', 'var i: Integer;'),
    ('dereference of an integer', 'i^ := 1;', 'var i: Integer;'),
    ('call of a constant', 'c(1);', 'const c = 1;'),
]:
    add(A('assign ' + name, body, decl))
