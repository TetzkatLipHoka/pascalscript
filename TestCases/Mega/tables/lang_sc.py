"""Boolean evaluation: complete by default, unlike Delphi's default; short with the compiler's option, as Delphi's."""
from megagen import N, S

SECTION = 'lang_sc'
COMP = 'LangCompSC'
EXEC = 'LangExec'
TESTS = []
add = TESTS.append

F = 'function F(x: Integer; r: Boolean): Boolean;\nbegin\n  RI(x);\n  Result := r;\nend;'
for l in ['True', 'False']:
    for r in ['True', 'False']:
        for op in ['and', 'or']:
            add(N(f'{l} {op} {r}, if', f'if F(1, {l}) {op} F(2, {r}) then RI(9) else RI(8);', F))
            add(N(f'{l} {op} {r}, value', f'b := F(1, {l}) {op} F(2, {r}); RB(b);', 'var b: Boolean;\n' + F))
for name, body, decl in [
    ('three and', 'if F(1, True) and F(2, False) and F(3, True) then RI(9) else RI(8);', F),
    ('three or', 'if F(1, False) or F(2, True) or F(3, True) then RI(9) else RI(8);', F),
    ('and in or', 'if F(1, False) and F(2, True) or F(3, True) then RI(9) else RI(8);', F),
    ('or in and', 'if (F(1, True) or F(2, True)) and F(3, False) then RI(9) else RI(8);', F),
    ('not', 'if not F(1, False) and F(2, True) then RI(9);', F),
    ('nil check', 'o := nil; if (o <> nil) and (o.Count = 0) then RI(1) else RI(2);', 'var o: TStringList;'),
    ('string check', "s := ''; if (Length(s) > 0) and (s[1] = 'a') then RI(1) else RI(2);", 'var s: string;'),
    ('in a while', 'i := 0; while (i < 2) and F(i, True) do i := i + 1;', 'var i: Integer;\n' + F),
    ('in a repeat', 'i := 0; repeat i := i + 1; until (i > 1) or F(i, False);', 'var i: Integer;\n' + F),
    ('xor evaluates both', 'if F(1, True) xor F(2, True) then RI(9) else RI(8);', F),
    ('integers are not short', 'i := 0; j := 3; RI(i and j); RI(i or j);', 'var i, j: Integer;'),
    ('in an argument', 'RB(F(1, False) and F(2, True));', F),
    ('in a condition with a record result', 'if R.b and F(1, True) then RI(9) else RI(8);', 'type TR = record b: Boolean; end;\nfunction R: TR;\nbegin\n  Result.b := False;\nend;\n' + F),
    ('in a case', 'b := True; case b of True: if F(1, False) and F(2, True) then RI(9) else RI(8); end;', 'var b: Boolean;\n' + F),
]:
    add(N(name, body, decl))
