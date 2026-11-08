"""The text itself: numbers, strings, comments, directives, names, the shape of a program."""
from megagen import N, A, S, E

SECTION = 'lang_parse'
TESTS = []
add = TESTS.append

# ---- numbers --------------------------------------------------------------------------------------------------------

for lit in ['0', '1', '007', '2147483647', '2147483648', '4294967295', '4294967296', '9223372036854775807', '-1', '-2147483648', '-2147483649', '-9223372036854775808',
            '$0', '$F', '$f', '$FF', '$7FFFFFFF', '$80000000', '$FFFFFFFF', '$100000000', '$7FFFFFFFFFFFFFFF', '-$F', '-$7FFFFFFF', '- 1', '+1', '+ 1', '- - 1', '-(-1)', '1 - -1', '1 + +1', '1--1', '1++1']:
    add(N('integer ' + lit, f'RI({lit});'))
for lit in ['18446744073709551615', '9223372036854775808', '$8000000000000000', '$FFFFFFFFFFFFFFFF']:
    add(N('unsigned ' + lit, f'RU({lit});', guard=['!VER150', '!VER200']))
for lit, sink in [('18446744073709551616', 'RU'), ('99999999999999999999', 'RU'), ('$10000000000000000', 'RU'), ('-9223372036854775809', 'RI'), ('$', 'RI'), ('-$', 'RI')]:
    add(A('integer out of range ' + lit, f'{sink}({lit});'))

for lit in ['0.5', '1.5', '1.0', '100.25', '1e2', '1E2', '1e+2', '1E+2', '1e-2', '1E-2', '1.5e2', '1.5E2', '1.5e+2', '1.5e-2', '0e0', '0.0', '1.25e0', '12.5e1',
            '-1.5', '-1e2', '+1.5', '- 1.5']:
    add(N('real ' + lit.replace('+', 'plus'), f'RF({lit});'))

for name, body, decl in [
    ('a period after a number', 'RI(1.);', ''),
    ('a period and an exponent', 'RF(1.e2);', ''),
    ('a number then a name', 'RI(1a);', ''),
    ('a hex number then a name', 'RI($1g);', ''),
    ('an exponent without digits', 'RF(1e);', ''),
    ('an exponent without digits, sign', 'RF(1e+);', ''),
    ('an exponent then a name', 'RF(1e2a);', ''),
    ('two periods in a number', 'RF(1.2.3);', ''),
    ('a number then two periods', 's := [1..2]; RB(2 in s);', 'type TS = set of Byte;\nvar s: TS;'),
    ('a real then two periods', 's := [1.5..2];', 'type TS = set of Byte;\nvar s: TS;'),
    ('a leading period', 'RF(.5);', ''),
    ('a bare hex sign in an expression', 'RI($ + 1);', ''),
]:
    add(A(name, body, decl))

# ---- strings and characters -----------------------------------------------------------------------------------------

for name, lit in [
    ('empty', "''"), ('one char', "'a'"), ('two chars', "'ab'"), ('a quote', "''''"), ('a quote inside', "'a''b'"), ('two quotes', "''''''"), ('quote at the start', "'''a'"), ('quote at the end', "'a'''"),
    ('char code', '#65'), ('char code, hex', '#$41'), ('char code, hex lower', '#$4a'), ('two char codes', '#65#66'), ('char and string', "#65'b'"), ('string and char', "'a'#66"),
    ('string, char, string', "'a'#66'c'"), ('codes, strings, codes', "#65'b'#67'd'#69"), ('char code zero', '#0'), ('char code, leading zeros', '#065'), ('char code 13 10', "'a'#13#10'b'"),
    ('a comment sign in a string', "'{ a }'"), ('a star comment sign in a string', "'(* a *)'"), ('a line comment sign in a string', "'// a'"), ('a directive in a string', "'{$I x}'"),
    ('spaces kept', "'  a  '"), ('a tab in a string', "'a\tb'"), ('upper and lower kept', "'aBc'"), ('code above ascii', '#200'),
]:
    add(N('string ' + name, f'RS({lit});'))
for name, body, decl in [
    ('concat by plus', "RS('a' + 'b' + 'c');", ''),
    ('concat chars', "RS(#65 + #66);", ''),
    ('char into char', 'c := #65; RC(c);', 'var c: Char;'),
    ('hex char into char', 'c := #$41; RC(c);', 'var c: Char;'),
    ('one char string into char', "c := 'a'; RC(c);", 'var c: Char;'),
    ('a quote into char', "c := ''''; RC(c);", 'var c: Char;'),
    ('char to byte', "RI(Ord('a'));", ''),
    ('char code to byte', 'RI(Ord(#65));', ''),
    ('char expression', 'RS(Chr(65) + Chr(66));', ''),
    ('char from a variable', 'i := 65; RS(Chr(i));', 'var i: Integer;'),
    ('empty string length', "RI(Length(''));", ''),
    ('length of a char', "RI(Length('a'));", ''),
    # a code up to 255 is the byte it names for an AnsiChar and an AnsiString, whatever the code page: as a
    # character #$80 is U+20AC on cp1252, and $C8 is none alone in UTF-8
    ('ansi char of code 128', 'c := #$80; RI(Ord(c));', 'var c: AnsiChar;'),
    ('ansi char against its literal', 'c := #$80; RB(c = #$80);', 'var c: AnsiChar;'),
    ('ansi string of codes above ascii', "s := 'x'#$80#200; RI(Length(s)); RI(Ord(s[2])); RI(Ord(s[3]));", 'var s: AnsiString;'),
]:
    add(N('string ' + name, body, decl))
# a WideChar constant narrowed to an AnsiChar: the code page's character, best fit (W1061)
add(N('string ansi char of a wide constant', 'c := #$20AC; RI(Ord(c)); c := #$100; RI(Ord(c)); c := Chr(128); RI(Ord(c));',
      'var c: AnsiChar;', guard='UNICODE'))
for name, body, decl in [
    ('char code 256', 'RI(Ord(#256));', ''),
    ('two strings side by side', "RS('a' 'b');", ''),
    ('a space between code and string', "RS(#65 'b');", ''),
    ('a space between codes', 'RS(#65 #66);', ''),
    ('a double quote string', 'RS("a");', ''),
    ('char from two chars', "c := 'ab';", 'var c: Char;'),
    ('char from an empty string', "c := '';", 'var c: Char;'),
    ('string with a line break', "RS('a\nb');", ''),
]:
    add(A('string ' + name, body, decl))

# past a character of 16 bits: a surrogate pair where characters have 16, two question marks in a string of 8
add(A('string char code too big', 'RS(#70000);', guard='UNICODE'))
add(A('string char code hex too big', 'RS(#$10000);', guard='UNICODE'))

# ---- comments -------------------------------------------------------------------------------------------------------

for name, body in [
    ('brace', 'RI(1); { a } RI(2);'),
    ('star', 'RI(1); (* a *) RI(2);'),
    ('line', 'RI(1); // a\nRI(2);'),
    ('empty brace', 'RI(1); {} RI(2);'),
    ('empty star', 'RI(1); (**) RI(2);'),
    ('empty line', 'RI(1); //\nRI(2);'),
    ('line at the very end', 'RI(1); //'),
    ('brace over lines', 'RI(1); { a\nb\nc } RI(2);'),
    ('star over lines', 'RI(1); (* a\nb\nc *) RI(2);'),
    ('in an expression', 'RI(1 { a } + (* b *) 2);'),
    ('between tokens', 'RI{a}(1)(*b*);'),
    ('in a name is two names', 'RI(1); RI{ a }(2);'),
    ('star in a brace', 'RI(1); { (* } RI(2); { *) } RI(3);'),
    ('brace in a star', 'RI(1); (* { *) RI(2); (* } *) RI(3);'),
    ('line in a brace', 'RI(1); { // } RI(2);'),
    ('line in a star', 'RI(1); (* // *) RI(2);'),
    ('brace in a line', 'RI(1); // {\nRI(2);'),
    ('star in a line', 'RI(1); // (*\nRI(2);'),
    ('a star alone in a star', 'RI(1); (* * *) RI(2);'),
    ('stars in a star', 'RI(1); (*** ***) RI(2);'),
    ('a paren in a star', 'RI(1); (* ) *) RI(2);'),
    ('a star paren is not the end of a brace', 'RI(1); { *) } RI(2);'),
    ('a closing brace in a star', 'RI(1); (* } *) RI(2);'),
    ('an opening brace in a brace', 'RI(1); { { } RI(2);'),
    ('an opening star in a star', 'RI(1); (* (* *) RI(2);'),
    ('a quote in a brace', "RI(1); { ' } RI(2);"),
    ('a quote in a star', "RI(1); (* ' *) RI(2);"),
    ('a quote in a line', "RI(1); // '\nRI(2);"),
    ('a slash alone is a division', 'RF(4 / 2);'),
    ('a paren then a star is not a product', 'RI((2) * 3);'),
    ('a paren, a space, a star', 'RI(2 * ( 3 ));'),
    ('a semicolon in comments', 'RI(1) { ; } ; RI(2);'),
    ('after end', 'RI(1); { before the end }'),
]:
    add(N('comment ' + name, body))

for name, src, want in [
    ('before the program', '{ a } (* b *) // c\nprogram x; begin RI(1); end.', '1'),
    ('after the end', 'begin RI(1); end. { a } (* b *) // c', '1'),
    ('not closed after the end is not read', 'begin RI(1); end. { a', '1'),
    ('only comments', '{ a } (* b *) // c', '#C:ecUnexpectedEndOfFile@1:19'),
    ('star paren alone is no comment', '(*)', '#C:ecCommentError@1:1'),
    ('star paren with the rest', '(*) begin RI(1); end. *) begin RI(2); end.', '2'),
    ('nested braces end at the first', 'begin { { } RI(1); } RI(2); end.', '#C:ecSyntaxError@1:20'),
    ('nested stars end at the first', 'begin (* (* *) RI(1); *) RI(2); end.', '#C:ecIdentifierExpected@1:23'),
    ('a closing brace alone', 'begin } end.', '#C:ecSyntaxError@1:7'),
    ('a star paren alone', 'begin *) end.', '#C:ecIdentifierExpected@1:7'),
    ('a directive is a comment', '{$I nothing.inc} begin RI(1); end.', '1'),
    ('a star directive is a comment', '(*$I nothing.inc*) begin RI(1); end.', '1'),
    ('an ifdef is a comment', 'begin {$IFDEF NOTHING} RI(1); {$ELSE} RI(2); {$ENDIF} RI(3); end.', '1,2,3'),
    ('an ifndef is a comment', 'begin {$IFNDEF NOTHING} RI(1); {$ENDIF} RI(3); end.', '1,3'),
    ('a define is a comment', '{$DEFINE X} begin {$IFDEF X} RI(1); {$ENDIF} end.', '1'),
    ('the bool switch does nothing', '{$B+} function F(x: Integer): Boolean; begin RI(x); Result := False; end; begin if F(1) and F(2) then ; end.', '1,2'),
    ('the bool switch off does nothing', '{$B-} function F(x: Integer): Boolean; begin RI(x); Result := False; end; begin if F(1) and F(2) then ; end.', '1,2'),
    ('apptype is a comment', '{$APPTYPE CONSOLE} begin RI(1); end.', '1'),
    ('a mode is a comment', '{$MODE DELPHI} begin RI(1); end.', '1'),
    ('a null character ends the text', 'begin RI(1); end.\x00 not read', '1'),
    ('a null character inside', 'begin RI(1); \x00 end.', '#C:ecUnexpectedEndOfFile@1:14'),
    ('a character past ascii', 'begin \xe4; end.', '#C:ecSyntaxError@1:7'),
    ('form feed', 'begin\x0c RI(1); end.', '#C:ecSyntaxError@1:6'),
]:
    add(E('text ' + name, src, want))

# ---- names, case, shape ---------------------------------------------------------------------------------------------

for name, body, decl in [
    ('keywords in any case', 'FOR i := 1 TO 2 DO RI(i); If i = 2 ThEn RI(9);', 'VAR i: INTEGER;'),
    ('names in any case', 'aBc := 1; RI(ABC); RI(abc);', 'var abc: Integer;'),
    ('a type in any case', 'x := 1; RI(x);', 'var x: iNtEgEr;'),
    ('a routine in any case', 'ri(1); RI(2); rI(3);', ''),
    ('a long name', 'abcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyz := 1; RI(abcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyz);', 'var abcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyzabcdefghijklmnopqrstuvwxyz: Integer;'),
    ('an underscore', '_a := 1; a_b := 2; _ := 3; RI(_a + a_b + _);', 'var _a, a_b, _: Integer;'),
    ('digits in a name', 'a1 := 1; RI(a1);', 'var a1: Integer;'),
    ('double semicolons', 'RI(1);; RI(2);;;', ''),
    ('nothing at all', '', ''),
    ('a lone semicolon', ';', ''),
    ('an empty block', 'begin end;', ''),
    ('nested blocks', 'begin begin RI(1); end; begin end; end;', ''),
    ('no last semicolon', 'RI(1); RI(2)', ''),
    ('no semicolon before end, in a block', 'begin RI(1) end;', ''),
    ('tabs and spaces', '\t RI(1)\t;\t', ''),
    ('line breaks everywhere', 'RI\n(\n1\n)\n;', ''),
    ('operators without spaces', 'i:=1+2*3;RI(i);if i>6then RI(1);', 'var i:Integer;'),
    ('a comparison glued', 'i:=1;if i<>2then RI(1);if i<=2then RI(2);if i>=1then RI(3);', 'var i:Integer;'),
    ('a period after a field', 'r.a := 1; RI(r . a);', 'type TR = record a: Integer; end;\nvar r: TR;'),
    ('a range with spaces', 's := [1 .. 3]; RB(2 in s);', 'type TS = set of Byte;\nvar s: TS;'),
    ('an assignment apart is refused elsewhere', 'i := 1; RI(i);', 'var i: Integer;'),
    ('a block after then', 'if True then begin end; RI(1);', ''),
    ('precedence: not over and', 'RB(not False and False);', ''),
    ('precedence: and over or', 'RB(True or False and False);', ''),
    ('precedence: comparison last', 'RB(1 + 1 = 2);', ''),
    ('precedence: unary minus', 'RI(-2 * 3); RI(2 * -3); RI(-2 + 3);', ''),
    ('precedence: div and mod', 'RI(7 div 2 * 2); RI(7 mod 3 + 1);', ''),
    ('precedence: shifts', 'RI(1 shl 2 + 1); RI(8 shr 1 * 2);', ''),
    ('parentheses', 'RI((1 + 2) * (3 + 4)); RI(((1)));', ''),
    ('not of an integer', 'RI(not 0); RI(not 1);', ''),
    ('no result needed of a host function in an expression', "RI(Length('ab') + 1);", ''),
]:
    add(N(name, body, decl))

for name, body, decl, *k in [
    ('no semicolon between statements', 'RI(1) RI(2);', ''),
    ('no semicolon, then an assignment', 'i := 1; RI(i) i := 2; RI(i);', 'var i: Integer;'),
    ('no semicolon after a block', 'begin RI(1) end RI(2);', ''),
    ('no semicolon after a loop', 'for i := 1 to 2 do begin end RI(1);', 'var i: Integer;'),
    ('no semicolon after an if', 'if True then begin end RI(1);', ''),
    ('no semicolon after an else', 'if False then else begin end RI(1);', ''),
    ('no semicolon after a try', 'try finally end RI(1);', ''),
    ('no semicolon after a case', 'i := 1; case i of 1: ; end RI(1);', 'var i: Integer;'),
    ('no semicolon after a while', 'while False do begin end RI(1);', ''),
    ('no semicolon after a repeat', 'repeat until True RI(1);', ''),
    ('no semicolon after a with', 'with r do begin end RI(1);', 'type TR = record a: Integer; end;\nvar r: TR;'),
    ('no semicolon after an exit', 'if False then Exit; RI(1); Exit RI(2);', ''),
    ('no semicolon after a goto', 'goto L L: RI(1);', 'label L;'),
    ('a period in a block', 'begin RI(1); end.', ''),
    ('a statement in parentheses', '(RI(1));', ''),
    ('a call in parentheses as a statement', '(F);', 'function F: Integer;\nbegin\n  Result := 1;\nend;'),
    ('an assignment to a parenthesized field', '(r).a := 1;', 'type TR = record a: Integer; end;\nvar r: TR;'),
    ('a name glued to a number', 'i := 1; if i = 1then RI(1);', 'var i: Integer;'),
    ('a keyword glued to a number', 'for i := 1to 2do RI(i);', 'var i: Integer;'),
    ('a colon and an equal apart', 'i : = 1; RI(i);', 'var i: Integer;'),
    ('a less and a greater apart', 'RB(1 < > 2);', ''),
    ('two periods apart', 's := [1 . . 2];', 'type TS = set of Byte;\nvar s: TS;'),
    ('a comment splits a word', 'be{x}gin end;', ''),
    ('less than or equal, reversed', 'RB(1 =< 2);', ''),
    ('greater or equal, reversed', 'RB(1 => 2);', ''),
    ('double equals', 'RB(1 == 1);', ''),
    ('c not equal', 'RB(1 != 1);', ''),
    ('power', 'RI(2 ** 3);', ''),
    ('increment', 'i := 1; i += 1; RI(i);', 'var i: Integer;'),
    ('an ampersand name', '&begin := 1; RI(&begin);', 'var &begin: Integer;'),
    ('an ampersand octal', 'RI(&17);', ''),
    ('a percent binary', 'RI(%101);', ''),
    ('an underscore in a number', 'RI(1_000);', ''),
    ('a hex with a binary marker', 'RI($FF_FF);', ''),
    ('a unit-qualified type', 'x := 1; RI(x);', 'var x: System.Integer;'),
    ('a unit-qualified call', 'System.RI(1);', ''),
    ('a label as a value', 'RI(L);', 'label L;'),
    ('dereference of a pointer type', 'RI(1);', 'var p: PChar;'),
    ('a generic', 'RI(1);', 'var a: TArray<Integer>;'),
    ('an inline variable', 'var i := 1; RI(i);', ''),
    ('an inline variable with a type', 'var i: Integer := 1; RI(i);', ''),
    ('a for with an inline variable', 'for var i := 1 to 2 do RI(i);', ''),
    ('an in loop', 'for i in [1, 2] do RI(i);', 'var i: Integer;'),
    ('a constant in a body', 'const c = 1; RI(c);', ''),
    ('a type in a body', 'type T = Integer;', ''),
    ('a label declared in a body', 'label L;', ''),
    ('a routine in a body', 'procedure P; begin end;', ''),
    ('a shift by a negative', 'RI(1 shl -1);', ''),
    ('a string multiplied', "RS('a' * 2);", ''),
    ('a string divided', "RS('a' / 2);", ''),
    ('not of a string', "RB(not 'a');", ''),
    ('minus of a string', "RS(-'a');", ''),
    ('minus of nil', 'RI(-nil);', ''),
    ('not of nil', 'RB(not nil);', ''),
    ('plus of a string', "RS(+'a');", ''),
    ('ord of nothing', 'RI(Ord());', ''),
    ('chr of a big number', 'RI(Ord(Chr(70000)));', ''),
    ('succ of a string', "RS(Succ('a'));", ''),
    ('pred of a char', "RC(Pred('b'));", ''),
    ('succ of a char', "RC(Succ('a'));", ''),
    ('succ of a boolean', 'RB(Succ(False));', ''),
    ('succ of an enum literal', 'RI(Ord(Succ(e0)));', 'type TE = (e0, e1);'),
    ('pred of an enum literal', 'RI(Ord(Pred(e1)));', 'type TE = (e0, e1);'),
    ('succ of a byte', 'b := 255; RI(Succ(b));', 'var b: Byte;', None),
    ('pred of a byte', 'b := 0; RI(Pred(b));', 'var b: Byte;', None),
    ('assigned of a string', "s := 'a'; RB(Assigned(s));", 'var s: string;'),
    ('assigned of a variant', 'RB(Assigned(v));', 'var v: Variant;'),
    ('assigned of an array', 'RB(Assigned(a));', 'var a: array of Integer;'),
    ('assigned of a function', 'RB(Assigned(F));', 'function F: TObject;\nbegin\n  Result := nil;\nend;'),
]:
    add(A(name, body, decl, known=k[0] if k else None))
