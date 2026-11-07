"""Characters and strings: concatenation of mixed widths, comparison, reading and writing an index, the literals."""
from megagen import A, S, E
from ops_types import CHARS, STRS, PCHARS, TEXTS, INTS, REALS, BOOLS, rep, apply_known

SECTION = 'ops_str'
COMPARE = ['=', '<>', '<', '<=', '>', '>=']


def val(t, s):
    """A literal of type t from text s; a character's is the first."""
    return "'" + (s[0] if t in CHARS else s) + "'"


TESTS = []
for lt in TEXTS:
    for rt in TEXTS:
        decl = f'var a: {lt}; b: {rt};'
        # the sum in a string and each width, from variables and with a literal
        TESTS.append(A(f'concat {lt} + {rt}', f"a := {val(lt, 'ab')}; b := {val(rt, 'cd')}; RS(a + b);", decl))
        TESTS.append(A(f'concat ansi {lt} + {rt}', f"a := {val(lt, 'ab')}; b := {val(rt, 'cd')}; RA(a + b);", decl))
        TESTS.append(A(f'concat wide {lt} + {rt}', f"a := {val(lt, 'ab')}; b := {val(rt, 'cd')}; RW(a + b);", decl))
        TESTS.append(A(f'concat store {lt} + {rt}', f"a := {val(lt, 'ab')}; b := {val(rt, 'cd')}; s := a + b; RS(s); t := b + a; RW(t);", decl + ' s: string; t: WideString;'))
        for op in COMPARE:
            # ordered and equal values, a prefix, and a case difference
            body = ''
            for x, y in (('ab', 'ab'), ('ab', 'ac'), ('b', 'ab')):
                body += f"a := {val(lt, x)}; b := {val(rt, y)}; RB(a {op} b); "
            if lt in PCHARS and rt in PCHARS:
                # Delphi compares the addresses, here the texts
                TESTS.append(S(f'cmp {lt} {op} {rt}', body, decl))
            else:
                TESTS.append(A(f'cmp {lt} {op} {rt}', body, decl))
    # with a literal of each kind on either side
    for lit in ("'cd'", "'c'", '#65', "''"):
        TESTS.append(A(f'concat {lt} + {lit}', f"a := {val(lt, 'ab')}; RS(a + {lit}); RW(a + {lit});", f'var a: {lt};'))
        TESTS.append(A(f'concat {lit} + {lt}', f"a := {val(lt, 'ab')}; RS({lit} + a); RA({lit} + a);", f'var a: {lt};'))
        for op in COMPARE:
            TESTS.append(A(f'cmp {lt} {op} {lit}', f"a := {val(lt, 'ab')}; RB(a {op} {lit});", f'var a: {lt};'))
            TESTS.append(A(f'cmp {lit} {op} {lt}', f"a := {val(lt, 'ab')}; RB({lit} {op} a);", f'var a: {lt};'))
    # a text with the arithmetic it does not have, and with each other kind of type
    for op in ('-', '*', '/', 'div', 'mod', 'and', 'or', 'xor', 'shl', 'shr'):
        TESTS.append(A(f'{lt} {op} self', f"a := {val(lt, 'ab')}; RS(a {op} a);", f'var a: {lt};'))
    for ot in ('Integer', 'Int64', 'Double', 'Boolean'):
        lit = {'Integer': '65', 'Int64': '65', 'Double': '1.5', 'Boolean': 'True'}[ot]
        # Delphi moves a P-char by an integer
        kind = S if lt in PCHARS and ot in ('Integer', 'Int64') else A
        TESTS.append(kind(f'{lt} + {ot}', f"a := {val(lt, 'ab')}; b := {lit}; RS(a + b);", f'var a: {lt}; b: {ot};'))
        TESTS.append(A(f'{ot} + {lt}', f"a := {val(lt, 'ab')}; b := {lit}; RS(b + a);", f'var a: {lt}; b: {ot};'))
        TESTS.append(A(f'{lt} = {ot}', f"a := {val(lt, 'ab')}; b := {lit}; RB(a = b);", f'var a: {lt}; b: {ot};'))
    TESTS.append(A(f'minus {lt}', f"a := {val(lt, 'ab')}; RS(-a);", f'var a: {lt};'))
    TESTS.append(A(f'not {lt}', f"a := {val(lt, 'ab')}; RS(not a);", f'var a: {lt};'))

# two literals, folded: a string, a character, a number's character, a wide one
FOLD = ["'ab'", "'ac'", "'b'", '#65', '#$20AC', '#$20AC#$20AD', "''", "'a'#$20AC"]
for x in FOLD:
    for y in FOLD:
        if x == "''" and y == "''":
            TESTS.append(A(f'fold {x} + {y}', f'C := {x} + {y}; RI(Length(C));', 'var C: WideString;'))
        else:
            TESTS.append(A(f'fold {x} + {y}', f'C := {x} + {y}; RI(Length(C)); RI(Ord(C[1]));', 'var C: WideString;'))
        for op in COMPARE:
            TESTS.append(A(f'fold {x} {op} {y}', f'RB({x} {op} {y});', guard='UNICODE' if '$' in x + y else None))
# wide characters survive a wide path, whatever the code page; reported by number
WIDE = ['WideChar', 'WideString', 'UnicodeString', 'PWideChar']
for lt in WIDE:
    for rt in WIDE:
        TESTS.append(A(f'wide {lt} + {rt}', "a := #$20AC; b := #$20AD; s := a + b; RI(Length(s)); RI(Ord(s[1])); RI(Ord(s[2]));", f'var a: {lt}; b: {rt}; s: WideString;'))
        TESTS.append(A(f'wide cmp {lt} {rt}', 'a := #$20AC; b := #$20AD; RB(a = b); RB(a < b); RB(a > b); RB(a <> b);', f'var a: {lt}; b: {rt};'))
# through a Unicode string, on Unicode compilers only: an ANSI string or Char has no euro everywhere
for t in ('string', 'Char', 'PChar'):
    for w in WIDE:
        TESTS.append(A(f'native {t} {w}', 'a := #$20AC; b := a; s := b; RI(Length(s)); RI(Ord(s[1]));', f'var a: {t}; b: {w}; s: UnicodeString;', guard='UNICODE'))

# the index, read and written, at each place of each string type and with each integer type
for t in STRS:
    TESTS.append(A(f'index read {t}', f"s := 'abc'; {rep('Char', 's[1]')} {rep('Char', 's[3]')}", f'var s: {t};'))
    TESTS.append(A(f'index write {t}', "s := 'abc'; s[2] := 'x'; RI(Length(s)); RI(Ord(s[2])); RI(Ord(s[3]));", f'var s: {t};'))
    TESTS.append(A(f'index copy on write {t}', "s := 'abc'; c := s; s[2] := 'x'; RI(Ord(c[2])); RI(Ord(s[2]));", f'var s, c: {t};'))
    TESTS.append(A(f'index in compare {t}', "s := 'abc'; RB(s[1] = 'a'); RB(s[1] < 'b'); RB(s[1] = s[2]);", f'var s: {t};'))
    TESTS.append(A(f'index in concat {t}', "s := 'abc'; RS(s[1] + s[2]); RS(s[1] + 'x'); RS('x' + s[1]);", f'var s: {t};'))
    TESTS.append(A(f'index var param {t}', "s := 'abc'; P(s); RI(Ord(s[1]));", f"procedure P(var q: {t}); begin q[1] := 'z'; RI(Ord(q[1])); end; var s: {t};"))
    TESTS.append(A(f'index const param {t}', "s := 'abc'; P(s);", f"procedure P(const q: {t}); begin RI(Ord(q[2])); end; var s: {t};"))
    TESTS.append(A(f'index wide value {t}', "s := 'abc'; c := #65; s[2] := c; RI(Ord(s[2]));", f'var s: {t}; c: WideChar;'))
    TESTS.append(A(f'index ansi value {t}', "s := 'abc'; c := #65; s[2] := c; RI(Ord(s[2]));", f'var s: {t}; c: AnsiChar;'))
    TESTS.append(A(f'index of literal {t}', "RI(Ord('abc'[2]));"))
    TESTS.append(A(f'index int value {t}', "s := 'abc'; s[2] := 65; RI(Ord(s[2]));", f'var s: {t};'))
    TESTS.append(A(f'index string value {t}', "s := 'abc'; s[2] := 'xy'; RI(Ord(s[2]));", f'var s: {t};'))
    TESTS.append(A(f'length empty {t}', "s := ''; RI(Length(s)); s := s + 'x'; RI(Length(s));", f'var s: {t};'))
    TESTS.append(A(f'set length {t}', "SetLength(s, 2); s[1] := 'a'; s[2] := 'b'; RI(Length(s)); RI(Ord(s[2]));", f'var s: {t};'))
    TESTS.append(A(f'copy {t}', "s := 'abcd'; RS(Copy(s, 2, 2)); RI(Pos('c', s)); Delete(s, 1, 1); RS(s); Insert('x', s, 1); RS(s);", f'var s: {t};'))
    # past the bounds the script checks, Delphi with $R- does not
    TESTS.append(S(f'index past read {t}', "s := 'abc'; RI(Ord(s[4]));", f'var s: {t};', want='#R:erCustomError:Out of string range'))
    TESTS.append(S(f'index zero read {t}', "s := 'abc'; RI(Ord(s[0]));", f'var s: {t};', want='#R:erCustomError:Out of string range'))
    TESTS.append(S(f'index past write {t}', "s := 'abc'; s[4] := 'x';", f'var s: {t};', want='#R:erCustomError:Out of string range'))
    TESTS.append(S(f'index zero write {t}', "s := 'abc'; s[0] := 'x';", f'var s: {t};', want='#R:erCustomError:Out of string range'))
    TESTS.append(S(f'index empty read {t}', "s := ''; RI(Ord(s[1]));", f'var s: {t};', want='#R:erCustomError:Out of string range'))
    for i in INTS:
        TESTS.append(A(f'index {t} by {i}', "s := 'abc'; k := 2; RI(Ord(s[k])); s[k] := 'x'; RI(Ord(s[k]));", f'var s: {t}; k: {i};'))
for t in PCHARS:
    TESTS.append(A(f'index read {t}', "s := 'abc'; RI(Ord(s[0])); RI(Ord(s[2]));", f'var s: {t};'))
    TESTS.append(A(f'index end {t}', "s := 'abc'; RI(Ord(s[3]));", f'var s: {t};'))
    # Delphi moves the pointer, here the number is a character to append
    TESTS.append(S(f'plus int {t}', "s := 'abc'; RS(s + 1);", f'var s: {t};'))
    TESTS.append(A(f'nil {t}', 's := nil; RB(s = nil); RS(s);', f'var s: {t};'))
    TESTS.append(A(f'empty is {t}', "s := ''; RB(s = nil); RS(s);", f'var s: {t};'))
    TESTS.append(A(f'from string {t}', "x := 'abc'; s := {0}(x); RS(s); x := 'def'; RS(x);".format(t), f"var s: {t}; x: {dict(PChar='string', PAnsiChar='AnsiString', PWideChar='WideString')[t]};"))
for t in CHARS:
    TESTS.append(A(f'char arith {t}', "c := 'A'; RI(Ord(c) + 1); c := Chr(Ord(c) + 1); RI(Ord(c));", f'var c: {t};'))
    TESTS.append(A(f'char succ {t}', "c := 'A'; c := Succ(c); RI(Ord(c)); c := Pred(c); RI(Ord(c));", f'var c: {t};'))
    TESTS.append(A(f'char inc {t}', "c := 'A'; Inc(c); RI(Ord(c)); Dec(c); RI(Ord(c));", f'var c: {t};'))
    TESTS.append(A(f'char from int {t}', 'i := 65; c := i; RI(Ord(c));', f'var c: {t}; i: Integer;'))
    TESTS.append(A(f'char from lit int {t}', 'c := 65; RI(Ord(c));', f'var c: {t};'))
    TESTS.append(A(f'char from long {t}', "c := 'xy'; RI(Ord(c));", f'var c: {t};'))
    TESTS.append(A(f'char from empty {t}', "c := ''; RI(Ord(c));", f'var c: {t};'))
    TESTS.append(A(f'char case {t}', "c := 'b'; case c of 'a': RN('a'); 'b': RN('b'); else RN('z'); end;", f'var c: {t};'))
    TESTS.append(A(f'char in {t}', "c := 'b'; RB(c in ['a', 'b']); RB(c in ['x'..'z']);", f'var c: {t};'))
    TESTS.append(A(f'upcase {t}', "c := 'b'; RI(Ord(UpCase(c)));", f'var c: {t};'))
    TESTS.append(A(f'char param {t}', "RI(F('A')); c := 'B'; RI(F(c));", f'function F(x: {t}): Integer; begin Result := Ord(x); end; var c: {t};'))

# the character literals past ASCII: as a Unicode string holds them, whatever the ANSI code page
for lit in ('#228', '#$E4', '#$e4', '#255', '#$FF', "'a'#228'b'"):
    TESTS.append(A(f'high lit {lit}', f's := {lit}; RI(Length(s)); RI(Ord(s[Length(s)]));', 'var s: UnicodeString;', guard='UNICODE'))
# a number against a string: refused or not, per width
for t in INTS + ['Single', 'Double', 'Currency']:
    for op in COMPARE:
        TESTS.append(A(f'{t} {op} text', f"a := 7; s := '7'; RB(a {op} s);", f'var a: {t}; s: string;'))
        TESTS.append(A(f'text {op} {t}', f"a := 7; s := '7'; RB(s {op} a);", f'var a: {t}; s: string;'))
        TESTS.append(A(f'{t} {op} char', f"a := 65; s := 'A'; RB(a {op} s);", f'var a: {t}; s: Char;'))
        TESTS.append(A(f'char {op} {t}', f"a := 65; s := 'A'; RB(s {op} a);", f'var a: {t}; s: Char;'))
# the literals
LITS = ["'abc'", "''", "''''", "'a''b'", "''''''", "'a''''b'", '#65', '#$41', '#$0041', '#065', "#65#66", "'a'#66", "#65'b'", "'a'#66'c'", "#65'b'#67", "'a'#13#10'b'", "#13#10", "#39", "#39#39", "'a'#39'b'", "#$41#$42", "'x'#$41'y'", "#0", "'a'#0'b'", "#127", "#9'tab'#9", "'  spaces  '", "' '", "'{not a comment}'", "'(* no comment *)'", "'// no comment'", "'end.'",
        "'1'", "'-1'", "'1.5'", "'a,b'", "'a\\b'"]
for lit in LITS:
    TESTS.append(A(f'lit {lit}', f's := {lit}; RS(s); RI(Length(s));', 'var s: string;'))
    TESTS.append(A(f'lit ansi {lit}', f's := {lit}; RA(s); RI(Length(s));', 'var s: AnsiString;'))
    TESTS.append(A(f'lit wide {lit}', f's := {lit}; RW(s); RI(Length(s));', 'var s: WideString;'))
    TESTS.append(A(f'lit param {lit}', f'RS({lit});'))
    TESTS.append(A(f'lit decl {lit}', 'RS(C);', f'const C = {lit};'))
    TESTS.append(A(f'lit concat {lit}', f"RS('<' + {lit} + '>');"))
for lit in ['#$20AC', '#8364', "#$20AC'x'", "'x'#$20AC", '#$20AC#$20AD', '#256', '#$100', '#$FFFF', '#65535', '#$D83D#$DE00', '#$10000', '#65536', '#$10FFFF', '#1114111', '#$1F600']:
    # by number, a wide character's way through any string is the point
    TESTS.append(A(f'wide lit {lit}', f's := {lit}; RI(Length(s)); RI(Ord(s[1]));', 'var s: WideString;'))
    TESTS.append(A(f'unicode lit {lit}', f's := {lit}; RI(Length(s)); RI(Ord(s[1]));', 'var s: UnicodeString;'))
    TESTS.append(A(f'lit decl {lit}', 'RI(Length(C));', f'const C = {lit};', guard='UNICODE'))
for lit in ['#$110000', '#1114112', '#$FFFFFFFF', '#99999999999', '#$', '#', '#x', '#$G', '#-1', '#1.5']:
    TESTS.append(A(f'bad lit {lit}', f's := {lit}; RS(s);', 'var s: string;'))
TESTS += [
    A('lit adjoining', "s := 'a' 'b'; RS(s);", 'var s: string;'),
    A('lit adjoining plus', "s := 'a' + #66 + 'c'; RS(s);", 'var s: string;'),
    A('lit not closed', "s := 'abc; RS(s);", 'var s: string;'),
    A('lit over lines', "s := 'ab\ncd'; RS(s);", 'var s: string;'),
    A('lit line continues', "s := 'ab' +\n 'cd'; RS(s);", 'var s: string;'),
    A('lit char then line', "s := #65\n#66; RS(s);", 'var s: string;'),
    A('lit in comment', "s := 'a' { 'b' } + 'c'; RS(s);", 'var s: string;'),
    A('lit long', "s := '" + 'x' * 250 + "'; RI(Length(s));", 'var s: string;'),
    S('lit very long', "s := '" + 'x' * 2000 + "'; RI(Length(s));", 'var s: string;', want='2000'),
    A('lit multi line', "s := '''\n  ab\n  cd\n  '''; RS(s);", 'var s: string;'),
    A('lit empty to char', "c := ''; RI(Ord(c));", 'var c: Char;'),
    A('lit one to string', "s := 'x'; RI(Length(s)); RS(s);", 'var s: string;'),
    A('lit one to wide', "s := 'x'; RI(Length(s)); RW(s);", 'var s: WideString;'),
    A('lit one to Pchar', "s := 'x'; RS(s);", 'var s: PChar;'),
    A('lit two to Pchar', "s := 'xy'; RS(s);", 'var s: PChar;'),
    A('lit to int', "i := 'x'; RI(i);", 'var i: Integer;'),
    A('lit to real', "d := 'x'; RF(d);", 'var d: Double;'),
    A('lit to bool', "b := 'x'; RB(b);", 'var b: Boolean;'),
    A('int to string', 's := 65; RS(s);', 'var s: string;'),
    A('real to string', 's := 1.5; RS(s);', 'var s: string;'),
    A('bool to string', 's := True; RS(s);', 'var s: string;'),
    A('string empty compare', "s := ''; RB(s = ''); RB(s <> ''); RB(s < 'a'); RB('a' > s); RB(s <= ''); RB(s >= '');", 'var s: string;'),
    A('string empty const compare', "RB('' = ''); RB('' < 'a'); RB('a' > ''); RB('' <> '');"),
    A('string case compare', "RB('a' = 'A'); RB('a' > 'A'); RB('a' < 'B');"),
    A('string nul compare', "s := 'a'#0'b'; t := 'a'#0'c'; RB(s < t); RB(s = t); RI(Length(s));", 'var s, t: string;'),
    A('char string compare', "s := 'a'; c := 'a'; RB(s = c); RB(c = s); s := 'ab'; RB(s = c); RB(c < s);", 'var s: string; c: Char;'),
    A('long sums', "s := 'a'; s := s + s + s + s; RS(s); s := s + 'b' + s; RS(s); RI(Length(s));", 'var s: string;'),
    A('self append', "s := 'a'; s := s + s; RS(s); s := 'x' + s; RS(s); s := s + 'y'; RS(s);", 'var s: string;'),
    A('field concat', "r.s := 'a'; r.s := r.s + 'b'; RS(r.s); RS(r.s + r.s);", 'type T = record s: string; end; var r: T;'),
    A('array concat', "SetLength(d, 1); d[0] := 'a'; d[0] := d[0] + 'b'; RS(d[0]); RS(d[0] + d[0]);", 'var d: array of string;'),
    A('array of int to string', 'SetLength(d, 2); d[0] := 65; d[1] := 66; s := d; RS(s);', 'var d: array of Byte; s: AnsiString;'),
    A('string to array of int', "s := 'AB'; d := s; RI(Length(d)); RI(d[0]);", 'var d: array of Byte; s: AnsiString;'),
    A('wide to array of word', "s := 'AB'; d := s; RI(Length(d)); RI(d[0]);", 'var d: array of Word; s: WideString;'),
    A('array of word to wide', 'SetLength(d, 2); d[0] := 65; d[1] := 66; s := d; RW(s);', 'var d: array of Word; s: WideString;'),
    A('array of word to unicode', 'SetLength(d, 2); d[0] := 65; d[1] := 66; s := d; RS(s);', 'var d: array of Word; s: UnicodeString;'),
    S('TBytes from string', "s := 'AB'; d := TBytes(s); RI(Length(d));", 'var d: array of Byte; s: AnsiString;', want='2'),
    A('char in array of char', "c := 'b'; SetLength(d, 2); d[0] := 'a'; d[1] := c; RI(Ord(d[1]));", 'var c: Char; d: array of Char;'),
    A('static array to string', "d[0] := 'a'; d[1] := 'b'; s := d; RS(s);", 'var d: array[0..1] of Char; s: string;'),
]
apply_known(SECTION, TESTS)
