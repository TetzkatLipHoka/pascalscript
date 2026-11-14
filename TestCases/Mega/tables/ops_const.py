"""Literals in all their forms, const declarations and their expressions, typed constants, a host's constants."""
from megagen import A, S, E
from ops_types import INTS, REALS, NUMS, BOOLS, CHARS, STRS, PCHARS, TEXTS, rep, huge, apply_known

SECTION = 'ops_const'
COMP = 'CompOpsConsts'

INT_LITS = ['0', '1', '127', '128', '255', '256', '32767', '32768', '65535', '65536', '2147483647', '2147483648', '4294967295', '4294967296',
            '9223372036854775807', '-1', '-128', '-129', '-32768', '-32769', '-2147483648', '-2147483649', '-9223372036854775807', '-9223372036854775808',
            '$0', '$7F', '$80', '$FF', '$ff', '$100', '$FFFF', '$7FFFFFFF', '$80000000', '$FFFFFFFF', '$100000000', '$7FFFFFFFFFFFFFFF', '-$80', '-$7FFFFFFF', '-$FFFFFFFF']
HUGE_LITS = ['9223372036854775808', '18446744073709551615', '$8000000000000000', '$FFFFFFFFFFFFFFFF']
BAD_LITS = ['18446744073709551616', '-9223372036854775809', '$10000000000000000', '99999999999999999999999']

TESTS = []
# each literal into each numeric type, and in a constant
for lit in INT_LITS + HUGE_LITS:
    g = huge('18446744073709551615') if lit in HUGE_LITS else None
    for t in NUMS:
        s = rep(t, 'a')
        TESTS.append(A(f'lit {lit} to {t}', f'a := {lit}; {s}', f'var a: {t};', guard=g))
    TESTS.append(A(f'decl {lit}', f'RI(C); RF(C); RU(C);', f'const C = {lit};', guard=g))
    TESTS.append(A(f'bare {lit}', f'RI({lit}); RF({lit});', guard=g))
for lit in BAD_LITS:
    TESTS.append(A(f'bad {lit}', f'RI({lit});'))
    TESTS.append(A(f'bad decl {lit}', 'RI(C);', f'const C = {lit};'))
    TESTS.append(A(f'bad to real {lit}', f'd := {lit}; RF(d);', 'var d: Double;'))

# const expressions: ReadConstant and the folding without used types
INT_VALS = ['7', '-3', '200', '60000', '100000', '4000000000', '5000000000', '-5000000000', '9223372036854775807']
BIN = ['+', '-', '*', 'div', 'mod', 'and', 'or', 'xor', 'shl', 'shr', '=', '<>', '<', '<=', '>', '>=']
for x in INT_VALS:
    for y in INT_VALS:
        for op in BIN:
            sink = 'RB' if op in ('=', '<>', '<', '<=', '>', '>=') else 'RI'
            if op in ('shl', 'shr') and y not in ('7', '-3'):
                continue
            if (x, y) == ('100000', '4000000000') and op in ('<', '<=', '>', '>='):
                # Delphi 13.2 folds these wrong, reading the 4000000000 as a negative Integer
                TESTS.append(S(f'expr {x} {op} {y}', f'{sink}(C);', f'const C = {x} {op} {y};', want='T' if op in ('<', '<=') else 'F'))
                continue
            TESTS.append(A(f'expr {x} {op} {y}', f'{sink}(C);', f'const C = {x} {op} {y};'))
for x, y in [('7', '2'), ('7.5', '2'), ('7', '2.5'), ('7.5', '2.5')]:
    for op in ('+', '-', '*', '/', '=', '<>', '<', '<=', '>', '>='):
        sink = 'RB' if op in ('=', '<>', '<', '<=', '>', '>=') else 'RF'
        TESTS.append(A(f'expr real {x} {op} {y}', f'{sink}(C);', f'const C = {x} {op} {y};'))
for op in ('and', 'or', 'xor', '=', '<>', '<', '<=', '>', '>='):
    for x in ('True', 'False'):
        for y in ('True', 'False'):
            TESTS.append(A(f'expr {x} {op} {y}', 'RB(C);', f'const C = {x} {op} {y};'))
TESTS += [
    A('expr not True', 'RB(C);', 'const C = not True;'),
    A('expr not False', 'RB(C);', 'const C = not False;'),
    A('expr not 5', 'RI(C);', 'const C = not 5;'),
    A('expr not 0', 'RI(C);', 'const C = not 0;'),
    A('expr not card', 'RI(C);', 'const C = not 4000000000;'),
    A('expr not int64', 'RI(C);', 'const C = not 5000000000;'),
    A('expr not uint64', 'RU(C);', 'const C = not 18446744073709551615;', guard=huge('18446744073709551615')),
    A('expr not real', 'RF(C);', 'const C = not 1.5;'),
    A('expr not string', "RS(C);", "const C = not 'x';"),
    A('expr minus 5', 'RI(C);', 'const C = -5;'),
    A('expr minus paren', 'RI(C);', 'const C = -(5);'),
    A('expr minus minus', 'RI(C);', 'const C = - -5;'),
    A('expr minus real', 'RF(C);', 'const C = -1.5;'),
    A('expr minus paren real', 'RF(C);', 'const C = -(1.5);'),
    A('expr minus card', 'RI(C);', 'const C = -(4000000000);'),
    A('expr minus int64', 'RI(C);', 'const C = -(5000000000);'),
    A('expr minus low int', 'RI(C);', 'const C = -(-2147483648);'),
    A('expr minus low int64', 'RI(C);', 'const C = -(-9223372036854775808);'),
    A('expr minus uint64', 'RI(C);', 'const C = -(18446744073709551615);', guard=huge('18446744073709551615')),
    A('expr minus string', 'RS(C);', "const C = -'x';"),
    A('expr minus True', 'RB(C);', 'const C = -True;'),
    A('expr minus bin', 'RI(C);', 'const C = -2 * 3;'),
    A('expr minus term', 'RI(C);', 'const C = -2 * 3 + 4;'),
    A('expr paren', 'RI(C);', 'const C = (1 + 2) * (3 + 4);'),
    A('expr paren open', 'RI(C);', 'const C = (1 + 2;'),
    A('expr empty', 'RI(C);', 'const C = ;'),
    A('expr bad token', 'RI(C);', 'const C = 1 + ;'),
    A('expr bad after not', 'RI(C);', 'const C = not ;'),
    A('expr bad after minus', 'RI(C);', 'const C = - ;'),
    A('expr bad after paren', 'RI(C);', 'const C = ( ;'),
    A('expr bad right term', 'RI(C);', 'const C = 2 * ;'),
    A('expr bad right compare', 'RB(C);', 'const C = 2 = ;'),
    A('expr no semicolon', 'RI(C);', 'const C = 5 D = 6;'),
    A('expr unknown', 'RI(C);', 'const C = Nope;'),
    A('expr unknown right', 'RI(C);', 'const C = 1 + Nope;'),
    A('expr var', 'RI(C);', 'var V: Integer; const C = V;'),
    A('expr func', 'RI(C);', 'const C = Length(\'abc\');'),
    A('expr cast', 'RI(C);', 'const C = Byte(200);'),
    A('expr Ord', 'RI(C);', "const C = Ord('A');"),
    A('expr two', 'RI(C); RI(D);', 'const C = 5; D = C * 2;'),
    A('expr three', 'RI(E);', 'const C = 5; D = C * 2; E = C + D;'),
    A('expr char', 'RI(Ord(C));', "const C = 'A';"),
    A('expr char num', 'RI(Ord(C));', 'const C = #65;'),
    A('expr wide char', 'RI(Ord(C));', 'const C = #$20AC;'),
    A('expr string', 'RS(C);', "const C = 'abc';"),
    A('expr empty string', 'RS(C); RI(Length(C));', "const C = '';"),
    A('expr concat', 'RS(C);', "const C = 'ab' + 'cd';"),
    A('expr concat char', 'RS(C);', "const C = 'ab' + 'c';"),
    A('expr char concat', 'RS(C);', "const C = 'a' + 'bc';"),
    A('expr char char', 'RS(C);', "const C = 'a' + 'b';"),
    A('expr concat const', 'RS(D);', "const C = 'ab'; D = C + C + 'x';"),
    A('expr concat wide', 'RI(Length(C)); RI(Ord(C[3]));', "const C = 'ab' + #$20AC;"),
    A('expr wide concat', 'RI(Length(C)); RI(Ord(C[1]));', "const C = #$20AC + 'ab';"),
    A('expr wide wide', 'RI(Length(C)); RI(Ord(C[2]));', 'const C = #$20AC + #$20AD;'),
    A('expr wide string concat', 'RI(Length(C)); RI(Ord(C[2]));', "const C = #$20AC#$20AD + 'a';"),
    A('expr string compare', 'RB(C); RB(D); RB(E);', "const C = 'a' = 'a'; D = 'a' < 'b'; E = 'abc' > 'abd';"),
    A('expr wide compare', 'RB(C); RB(D); RB(E);', "const C = 'a' = #$20AC; D = 'a' < #$20AC; E = #$20AC > 'a';"),
    A('expr string * 2', 'RS(C);', "const C = 'a' * 2;"),
    A('expr string - string', 'RS(C);', "const C = 'a' - 'b';"),
    A('expr string + int', 'RS(C);', "const C = 'a' + 1;"),
    A('expr int + string', 'RS(C);', "const C = 1 + 'a';"),
    A('expr real + string', 'RS(C);', "const C = 1.5 + 'a';"),
    A('expr bool + int', 'RI(C);', 'const C = True + 1;'),
    A('expr int and bool', 'RI(C);', 'const C = 1 and True;'),
    A('expr real div', 'RF(C);', 'const C = 7.5 div 2;'),
    A('expr real mod', 'RF(C);', 'const C = 7.5 mod 2;'),
    A('expr real and', 'RF(C);', 'const C = 7.5 and 2;'),
    A('expr real shl', 'RF(C);', 'const C = 7.5 shl 2;'),
    A('expr shl real', 'RF(C);', 'const C = 7 shl 2.5;'),
    A('expr div 0', 'RI(C);', 'const C = 1 div 0;'),
    A('expr mod 0', 'RI(C);', 'const C = 1 mod 0;'),
    A('expr / 0', 'RF(C);', 'const C = 1 / 0;'),
    A('expr real / 0', 'RF(C);', 'const C = 1.5 / 0;'),
    A('expr 0 / 0', 'RF(C);', 'const C = 0.0 / 0.0;'),
    A('expr past int', 'RI(C);', 'const C = 2147483647 + 1;'),
    A('expr past int64', 'RI(C);', 'const C = 9223372036854775807 + 1;'),
    A('expr past int64 *', 'RI(C);', 'const C = 9223372036854775807 * 2;'),
    A('expr past uint64', 'RU(C);', 'const C = 18446744073709551615 + 1;', guard=huge('18446744073709551615')),
    A('expr real past', 'RF(C);', 'const C = 1e308 * 1e308;'),
    A('expr used in bound', 'RI(High(d)); RI(Low(d));', 'const C = 2; D = C + 1; var d: array[C..D] of Integer;'),
    A('expr used as index', 'd[C] := 5; RI(d[C]);', 'const C = 1; var d: array[0..2] of Integer;'),
    A('expr used as arg', 'RI(F(C));', 'const C = 5; function F(x: Integer): Integer; begin Result := x * 2; end;'),
    A('expr in body', 'a := 3; RI(a + C); RI(C + a); RI(a * C); RI(C - a);', 'const C = 5; var a: Integer;'),
    A('expr real in body', 'a := 3; RF(a + C); RF(C + a); RF(a * C); RF(C - a);', 'const C = 1.5; var a: Integer;'),
    A('expr real in real', 'a := 3.5; RF(a + C); RF(C + a);', 'const C = 2; var a: Double;'),
    A('expr string in body', "a := 'x'; RS(a + C); RS(C + a);", "const C = 'ab'; var a: string;"),
    A('expr bool in body', 'RB(C and True); RB(C or False); RB(not C);', 'const C = True;'),
    A('expr local const', 'P;', 'procedure P; const C = 5; D = C + 1; begin RI(C); RI(D); end;'),
    A('expr local shadow', 'RI(C); P;', 'const C = 5; procedure P; const C = 6; begin RI(C); end;'),
    A('expr hides type', 'RI(Integer);', 'const Integer = 5;'),
    A('expr twice', 'RI(C);', 'const C = 5; C = 6;'),
    A('expr hex minus', 'RI(C);', 'const C = -$10;'),
    A('expr no identifier', 'RI(1);', 'const 5 = 6;'),
    A('expr no equal', 'RI(C);', 'const C 5;'),
    # typed constants: the script has no such thing
    A('typed Integer', 'RI(C);', 'const C: Integer = 5;'),
    A('typed string', 'RS(C);', "const C: string = 'x';"),
    A('typed array', 'RI(C[1]);', 'const C: array[0..1] of Integer = (1, 2);'),
    A('typed record', 'RI(C.a);', 'type T = record a: Integer; end; const C: T = (a: 1);'),
]
# what each integer type's constant expression gives by a cast in a declaration of a later constant
for t in INTS:
    TESTS.append(A(f'expr cast {t}', 'RI(C);', f'const C = {t}(5);'))
# the real literals in all their forms, into each real type and on their own
REAL_LITS = ['1.5', '0.5', '100.25', '1e3', '1E3', '1e+3', '1E+3', '1.5e3', '1.5E3', '1.5e+3', '25e-2', '25E-2', '2.5e-1', '0.0', '0e0', '1e0', '1e1', '1.0e-1', '123456789012345678.0',
             '1e15', '1e18', '1e19', '1e300', '1e308', '1e-300', '5e-324', '1e-400', '1e4000', '1.5e4932', '1e5000', '1e-5000', '1e99999999999', '1e-99999999999', '-1.5', '-1e3', '-1e-3', '-0.0']
for lit in REAL_LITS:
    for t in ('Single', 'Double', 'Extended', 'Currency'):
        TESTS.append(A(f'real {lit} to {t}', f'a := {lit}; RF(a);', f'var a: {t};'))
    TESTS.append(A(f'real bare {lit}', f'RF({lit});'))
    TESTS.append(A(f'real decl {lit}', 'RF(C);', f'const C = {lit};'))
    TESTS.append(A(f'real decl to cur {lit}', 'a := C; RF(a);', f'const C = {lit}; var a: Currency;'))
    TESTS.append(A(f'real to int {lit}', f'i := {lit}; RI(i);', 'var i: Integer;'))
for lit in ['1.', '.5', '1.e3', '1e', '1e+', '1e-', '1.5.5', '1..2', '0x10', '$', '$G', '1_000', '1_000.5', '%101', '&17', '1e3e3', '1 e3']:
    TESTS.append(A(f'real form {lit}', f'RF({lit});'))

# Currency's literals: read from their text, exact to the last digit, ties to even, past the range refused
CUR_LITS = ['0.0001', '0.00005', '0.00015', '0.00025', '0.00006', '0.000049', '0.000051', '1.00005', '1.00015', '2.5e-4', '1.5e-4', '5e-5', '4.9e-5', '1e-4', '1e-5', '1e-20', '1e-400', '1e4', '1e14', '9e14', '922337203685477.0',
            '922337203685477.5807', '922337203685477.5808', '922337203685477.58', '922337203685477.58074', '922337203685477.58075', '922337203685477.58076', '922337203685478.0', '1e15', '1e19', '1e400', '-922337203685477.5807', '-922337203685477.5808', '-922337203685477.58', '-922337203685477.58075', '-1e15',
            '0.10', '0.1000', '0.10000000', '1.000000000000000000000000000000', '100000000000000.0000', '0.000150000000000000000000', '12345.6789', '12345.67895', '12345.67885', '0e400', '0.0e-400', '00000000000000000000000000000.5', '5000000000e-14', '5000000000000000000000e-25', '5e+0']
PAST_CUR = ('922337203685477.0', '922337203685477.5807', '922337203685477.5808', '922337203685477.58', '922337203685477.58074', '922337203685477.58075', '922337203685477.58076', '922337203685478.0', '1e15', '1e19', '1e400',
            '-922337203685477.5807', '-922337203685477.5808', '-922337203685477.58', '-922337203685477.58075', '-1e15', '9e14')
ROUNDS_ON_WIN64 = ('0.00015', '0.000150000000000000000000', '1.5e-4')
for lit in CUR_LITS:
    if lit in ROUNDS_ON_WIN64:
        TESTS.append(S(f'cur lit {lit}', f'a := {lit}; RI(Trunc(a)); RI(Trunc((a - Trunc(a)) * 10000)); RF(a);', 'var a: Currency;', want='0,2,0.0002'))
    else:
        TESTS.append(A(f'cur lit {lit}', f'a := {lit}; RI(Trunc(a)); RI(Trunc((a - Trunc(a)) * 10000)); RF(a);', 'var a: Currency;'))
    if lit in ROUNDS_ON_WIN64:
        # Delphi on Win64 goes through a Double there and rounds 0.00015 down; the script reads the text, as Delphi on Win32
        TESTS.append(S(f'cur const {lit}', f'a := Currency({lit}); RF(a);', 'var a: Currency;', want='0.0002'))
        TESTS.append(S(f'cur decl {lit}', 'a := C; RF(a);', f'const C = {lit}; var a: Currency;', want='0.0002'))
    else:
        TESTS.append(A(f'cur const {lit}', f'a := Currency({lit}); RF(a);', 'var a: Currency;'))
        TESTS.append(A(f'cur decl {lit}', 'a := C; RF(a);', f'const C = {lit}; var a: Currency;'))
    if lit in ROUNDS_ON_WIN64:
        TESTS.append(S(f'cur func {lit}', f'RF(F({lit}));', 'function F(c: Currency): Currency; begin Result := c; end;', want='0.0002'))
        TESTS.append(S(f'cur minus {lit}', f'a := -({lit}); RF(a);', 'var a: Currency;', want='-0.0002'))
    else:
        TESTS.append(A(f'cur func {lit}', f'RF(F({lit}));', 'function F(c: Currency): Currency; begin Result := c; end;'))
        TESTS.append(A(f'cur minus {lit}', f'a := -({lit}); RF(a);', 'var a: Currency;'))
    if lit not in PAST_CUR:
        TESTS.append(A(f'cur plus {lit}', f'a := 1; b := a + {lit}; RF(b); b := a - {lit}; RF(b);', 'var a, b: Currency;'))
# a real literal right past a tie: the text is exact, Delphi reads it as an Extended first and meets the tie
for lit, val in (('0.000050000000000000000001', '0.0001'), ('0.00004999999999999999999', '0')):
    TESTS.append(S(f'cur text {lit}', f'a := {lit}; RF(a);', 'var a: Currency;', want=val))
    TESTS.append(S(f'cur text decl {lit}', 'a := C; RF(a);', f'const C = {lit}; var a: Currency;', want=val))
TESTS += [
    S('cur decl neg const', 'a := -C; RF(a);', 'const C = 0.00015; var a: Currency;', want='-0.0002'),
    S('cur decl neg neg', 'a := - - C; RF(a);', 'const C = 0.00015; var a: Currency;', want='0.0002'),
    A('cur int decl', 'a := C; RF(a);', 'const C = 5; var a: Currency;'),
    A('cur int64 decl', 'a := C; RF(a);', 'const C = 5000000000; var a: Currency;'),
    A('cur int64 past decl', 'a := C; RF(a);', 'const C = 9223372036854775807; var a: Currency;'),
    A('cur int past', 'a := 922337203685478; RF(a);', 'var a: Currency;'),
    A('cur int edge', 'a := 922337203685477; RF(a); a := -922337203685477; RF(a);', 'var a: Currency;'),
    A('cur real expr', 'a := 0.00005 + 0.0001; RF(a);', 'var a: Currency;'),
    S('cur array', 'd[0] := 0.00015; RF(d[0]);', 'var d: array[0..0] of Currency;', want='0.0002'),
    S('cur field', 'r.c := 0.00015; RF(r.c);', 'type T = record c: Currency; end; var r: T;', want='0.0002'),
]

# a host's constants: every setter on every type it takes, read back by the script
CONSTS = [
    ('Int8', 'RI', '-5'), ('IntU8', 'RI', '200'), ('Int16', 'RI', '-30000'), ('IntU16', 'RI', '60000'), ('Int32', 'RI', '-100000'), ('IntU32', 'RI', '4000000000'), ('Int64v', 'RI', '-5'), ('IntU64', 'RU', '5'), ('Int64w', 'RI', '-5000000000'), ('IntU64w', 'RU', '5000000000'),
    ('IntS', 'RF', '2'), ('IntD', 'RF', '-2'), ('IntX', 'RF', '2'), ('IntC', 'RF', '2'), ('IntE', 'RI', '1'),
    ('I64Enum', 'RI', '2'), ('I64S32', 'RI', '-7'), ('I64S16', 'RI', '-7'), ('I64S8', 'RI', '-7'), ('I64Single', 'RF', '-7'), ('I64Double', 'RF', '-7'), ('I64Ext', 'RF', '-7'), ('I64Cur', 'RF', '-7'), ('I64S64', 'RI', '-7'), ('I64U64', 'RU', '7'),
    ('U64Enum', 'RI', '2'), ('U64S32', 'RI', '9'), ('U64S16', 'RI', '9'), ('U64S8', 'RI', '9'), ('U64Single', 'RF', '9'), ('U64Double', 'RF', '9'), ('U64Ext', 'RF', '9'), ('U64Cur', 'RF', '9'), ('U64S64', 'RI', '9'), ('U64U64', 'RU', '9'),
    ('UEnum', 'RI', '2'), ('US32', 'RI', '11'), ('US16', 'RI', '11'), ('US8', 'RI', '11'), ('USingle', 'RF', '11'), ('UDouble', 'RF', '11'), ('UExt', 'RF', '11'), ('UCur', 'RF', '11'), ('US64', 'RI', '11'), ('UU64', 'RU', '11'),
    ('XSingle', 'RF', '1.5'), ('XDouble', 'RF', '1.5'), ('XExt', 'RF', '1.5'), ('XCur', 'RF', '1.5'),
    ('ChChar', 'RS', 'x'), ('ChAnsi', 'RA', 'a:x'), ('ChStr', 'RS', 'x'), ('ChAStr', 'RA', 'a:x'), ('ChWide', 'RI', '120'), ('ChWStr', 'RW', 'w:x'), ('ChUStr', 'RS', 'x'),
    ('StChar', 'RS', 'x'), ('StAnsi', 'RA', 'a:x'), ('StStr', 'RS', 'xy'), ('StAStr', 'RA', 'a:xy'), ('StWide', 'RI', '120'), ('StWideE', 'RI', '0'), ('StWStr', 'RW', 'w:xy'), ('StUStr', 'RS', 'xy'),
    ('WcStr', 'RS', 'x'), ('WcAStr', 'RA', 'a:x'), ('WcWide', 'RI', '120'), ('WcWStr', 'RW', 'w:x'), ('WcUStr', 'RS', 'x'),
    ('WsStr', 'RS', 'xy'), ('WsAStr', 'RA', 'a:xy'), ('WsWStr', 'RW', 'w:xy'), ('WsUStr', 'RS', 'xy'),
    ('UsStr', 'RS', 'xy'), ('UsAStr', 'RA', 'a:xy'), ('UsWStr', 'RW', 'w:xy'), ('UsUStr', 'RS', 'xy'),
]
for name, sink, want in CONSTS:
    arg = f'Ord(H{name})' if sink == 'RI' and name.endswith(('Wide', 'WideE', 'Enum', 'E')) and not name.startswith('Int') else f'H{name}'
    if name == 'IntE':
        arg = 'Ord(HIntE)'
    TESTS.append(S(f'host {name}', f'{sink}({arg});', want=want))
# a constant of each width, only a host's can be one without a cast, in declarations and in expressions
HOSTS = [('HIntU8', 200), ('HInt8', -5), ('HIntU16', 60000), ('HInt16', -30000), ('HIntU32', 4000000000), ('HInt32', -100000), ('HInt64w', -5000000000), ('HIntU64w', 5000000000)]
for n, v in HOSTS:
    # not and minus of the constant, in a declaration
    bits = {'HIntU8': 8, 'HInt8': 8, 'HIntU16': 16, 'HInt16': 16, 'HIntU32': 32, 'HInt32': 32, 'HInt64w': 64, 'HIntU64w': 64}[n]
    unsigned = 'U' in n
    nv = (~v) & ((1 << bits) - 1) if unsigned else ~v
    # not of a Byte or Word constant is computed as an Integer, as Delphi folds it
    if n in ('HIntU8', 'HIntU16'):
        nv = ~v
    sink = 'RU' if n == 'HIntU64w' else 'RI'
    TESTS.append(S(f'host not {n}', f'{sink}(C);', f'const C = not {n};', want=str(nv)))
    TESTS.append(S(f'host not expr {n}', f'{sink}(not {n});', want=str(nv)))
    if n == 'HIntU64w':
        TESTS.append(S(f'host minus {n}', 'RI(C);', f'const C = -{n};', want='#C:ecCustomError@1:20', guard=huge('18446744073709551615')))
    else:
        TESTS.append(S(f'host minus {n}', 'RI(C);', f'const C = -{n};', want=str(-v)))
        TESTS.append(S(f'host minus expr {n}', f'RI(-{n});', want=str(-v)))
    # a compare with a text is refused, whatever the width
    for op in ('>=', '<=', '>', '<', '<>', '='):
        TESTS.append(S(f'host {n} {op} text', 'RB(C);', f"const C = {n} {op} 'a';"))
    for m, w in HOSTS:
        for op, val in (('=', v == w), ('<>', v != w), ('<', v < w), ('<=', v <= w), ('>', v > w), ('>=', v >= w)):
            TESTS.append(S(f'host {n} {op} {m}', f'RB({n} {op} {m});', want='T' if val else 'F'))
for lit, v in (('HXSingle', 1.5), ('HXDouble', 1.5), ('HXExt', 1.5), ('HXCur', 1.5)):
    TESTS.append(S(f'host minus {lit}', 'RF(C);', f'const C = -{lit};', want='-1.5'))
    TESTS.append(S(f'host minus expr {lit}', f'RF(-{lit});', want='-1.5'))
    TESTS.append(S(f'host not {lit}', 'RF(C);', f'const C = not {lit};'))
    for op, w in (('+', '2.5'), ('-', '0.5'), ('*', '1.5')):
        TESTS.append(S(f'host {lit} {op} 1', f'RF({lit} {op} 1);', want=w))
        TESTS.append(S(f'host decl {lit} {op} 1', 'RF(C);', f'const C = {lit} {op} 1;', want=w))
    for op, val in (('=', False), ('<>', True), ('<', False), ('<=', False), ('>', True), ('>=', True)):
        TESTS.append(S(f'host {lit} {op} 1', f'RB({lit} {op} 1);', want='T' if val else 'F'))
        TESTS.append(S(f'host decl {lit} {op} 1', 'RB(C);', f'const C = {lit} {op} 1;', want='T' if val else 'F'))
        TESTS.append(S(f'host 1 {op} {lit}', f'RB(1 {op} {lit});', want={'=': 'F', '<>': 'T', '<': 'T', '<=': 'T', '>': 'F', '>=': 'F'}[op]))
# Currency's limit, held only by a host's constant
TESTS += [
    S('host cur min read', 'RF(HCurMin);', want='-922337203685478'),
    S('host cur min minus', 'RF(-HCurMin);', want='#C:ecCustomError@2:12'),
    S('host cur min decl minus', 'RF(C);', 'const C = -HCurMin;', want='#C:ecCustomError@1:19'),
    S('host cur min plus', 'RF(HCurMin + 1);', want='-922337203685477', guard='!CPUX64'),
    S('host cur min plus Win64', 'RF(HCurMin + 1);', want='-922337203685476', guard='CPUX64'),
    S('host cur minus min', 'RF(HXCur - HCurMin);', want='#C:ecCustomError@2:19'),
    S('host cur min minus min', 'RF(HCurMin - HCurMin);', want='0'),
    S('host cur int step', 'RF(HCurMin + Int64(1000000000000000));', want='77662796314522.4'),
]
# real operand kinds, with folding
for t in ('Single', 'Double', 'Extended', 'Currency'):
    TESTS.append(A(f'minus cast {t}', f'RF(-{t}(1.5));'))
    TESTS.append(A(f'cast {t} + int64', f'RF({t}(1.5) + Int64(2));'))
TESTS += [
    A('cur int past step', 'RF(Int64(1000000000000000) + Currency(-900000000000000));'),
    A('cur int past step neg', 'RF(Int64(-1000000000000000) + Currency(900000000000000));'),
    A('cur int past sub', 'RF(Int64(1000000000000000) - Currency(900000000000000));'),
    A('cur sub int past', 'RF(Currency(900000000000000) - Int64(1000000000000000));'),
    A('cur int past mul', 'RF(Int64(2000000000000000) * Currency(0.25));'),
    A('cur int past div', 'RF(Int64(2000000000000000) / Currency(4));'),
    A('int64 0 mul', 'RI(Int64(0) * 5); RI(Int64(5000000000) * 0);'),
    A('uint64 literal past', 'RU(UInt64(5000000000) * UInt64(5000000000));', guard=huge('18446744073709551615')),
    A('uint64 cross mul', 'RU(UInt64(4294967296) * UInt64(4294967295));', guard=huge('18446744073709551615')),
    A('uint64 carry mul', 'RU(UInt64(6442450944) * UInt64(3221225472));', guard=huge('18446744073709551615')),
    A('uint64 sub past', 'RU(UInt64(1) - UInt64(2));', guard=huge('18446744073709551615')),
    A('uint64 add past', 'RU(UInt64(18446744073709551615) + UInt64(2));', guard=huge('18446744073709551615')),
    A('uint64 mod', 'RU(UInt64(18446744073709551615) mod UInt64(10)); RU(UInt64(18446744073709551615) div UInt64(10));', guard=huge('18446744073709551615')),
    A('uint64 shift', 'RU(UInt64(18446744073709551615) shr 60); RU(UInt64(1) shl 63);', guard=huge('18446744073709551615')),
    A('uint64 logic', 'RU(UInt64(18446744073709551615) and UInt64(255)); RU(UInt64(18446744073709551615) xor UInt64(255)); RU(UInt64(1) or UInt64(2));', guard=huge('18446744073709551615')),
]
# a text constant of each kind against each, in both kinds of folding; the host's are x and xy
TEXT = [('HStChar', 'x'), ('HStAnsi', 'x'), ('HStWide', 'x'), ('HStStr', 'xy'), ('HStAStr', 'xy'), ('HStWStr', 'xy'), ('HStUStr', 'xy'), ("'xy'", 'xy'), ("'x'", 'x'), ("'z'", 'z')]
for ln, lv in TEXT:
    for rn, rv in TEXT:
        if ln.startswith("'") and rn.startswith("'"):
            continue
        for op, val in (('=', lv == rv), ('<>', lv != rv), ('<', lv < rv), ('<=', lv <= rv), ('>', lv > rv), ('>=', lv >= rv)):
            TESTS.append(S(f'text {ln} {op} {rn}', f'RB({ln} {op} {rn});', want='T' if val else 'F'))
            TESTS.append(S(f'text decl {ln} {op} {rn}', 'RB(C);', f'const C = {ln} {op} {rn};', want='T' if val else 'F'))
        TESTS.append(S(f'text {ln} + {rn}', f'RS({ln} + {rn});', want=lv + rv))
        TESTS.append(S(f'text decl {ln} + {rn}', 'RS(C);', f'const C = {ln} + {rn};', want=lv + rv))
    for op in ('-', '*', '/', 'div', 'mod', 'and', 'or', 'xor', 'shl', 'shr'):
        TESTS.append(S(f'text decl {ln} {op} 2', 'RS(C);', f'const C = {ln} {op} 2;'))
for x in ('1.5', 'True', 'HIntE'):
    for y in ('2', "'b'", '2.5', 'True', 'oa'):
        for op in ('+', '-', '*', '/', 'div', 'mod', 'and', 'or', 'xor', 'shl', 'shr', '=', '<>', '<', '<=', '>', '>='):
            TESTS.append(S(f'kinds decl {x} {op} {y}', 'RI(Ord(C));', f'const C = {x} {op} {y};'))
# an integer of each width against a text, a Boolean and a real, in a declaration
for x in ('7', '4000000000', '5000000000', '18446744073709551615', 'HIntU8', 'HInt8', 'HIntU16', 'HInt16'):
    for y in ("'a'", "'ab'", '#$20AC', 'True', 'oa'):
        for op in ('+', '-', '*', 'div', 'and', '<'):
            TESTS.append(S(f'int decl {x} {op} {y}', 'RS(C);', f'const C = {x} {op} {y};', guard=huge(x)))
# sets and P-chars in constants, and the types of two constants that do not meet
TESTS += [
    S('host set plus', 'RB(oa in (HSet + HSetB)); RB(ob in (HSet + HSetB)); RB(oc in (HSet + HSetB));', want='T,T,T'),
    S('host set minus', 'RB(oa in (HSet - HSetB)); RB(oc in (HSet - HSetB));', want='T,T'),
    S('host set times', 'RB(oa in (HSet * HSetB)); RB(oc in (HSet * HSetB));', want='F,F'),
    S('host set = set', 'RB(HSet = HSet); RB(HSet = HSetB); RB(HSet <> HSet); RB(HSet <> HSetB);', want='T,F,F,T'),
    S('host set order', 'RB(HSet >= HSetB); RB(HSet <= HSetB); RB(HSet >= HSet); RB(HSet <= HSet);', want='F,F,T,T'),
    S('host set decl', 'x := C; RB(oa in x);', 'const C = HSet + HSetB; var x: TOpsSet;', want='T'),
    S('host set decl minus', 'x := C; RB(oa in x);', 'const C = HSet - HSetB; var x: TOpsSet;', want='T'),
    S('host set decl times', 'x := C; RB(oa in x);', 'const C = HSet * HSetB; var x: TOpsSet;', want='F'),
    S('host set decl =', 'RB(C);', 'const C = HSet = HSetB;', want='F'),
    S('host set decl <>', 'RB(C);', 'const C = HSet <> HSetB;', want='T'),
    S('host set decl >=', 'RB(C);', 'const C = HSet >= HSetB;', want='F'),
    S('host set decl <=', 'RB(C);', 'const C = HSet <= HSetB;', want='F'),
    S('host set decl >', 'RB(C);', 'const C = HSet > HSetB;'),
    S('host set decl <', 'RB(C);', 'const C = HSet < HSetB;'),
    S('host other set +', 'RI(1);', 'const C = HSet + HOtherSet;'),
    S('host other set -', 'RI(1);', 'const C = HSet - HOtherSet;'),
    S('host other set *', 'RI(1);', 'const C = HSet * HOtherSet;'),
    S('host other set =', 'RI(1);', 'const C = HSet = HOtherSet;'),
    S('host other set <>', 'RI(1);', 'const C = HSet <> HOtherSet;'),
    S('host other set >=', 'RI(1);', 'const C = HSet >= HOtherSet;'),
    S('host other set <=', 'RI(1);', 'const C = HSet <= HOtherSet;'),
    S('host enum compare', 'RB(HIntE = ob); RB(HIntE < oc); RB(HIntE <= ob); RB(HIntE > oa); RB(HIntE >= oc); RB(HIntE <> oa);', want='T,T,T,T,F,T'),
    S('host enum other', 'RI(1);', 'const C = HIntE = True;'),
    S('host enum not', 'RI(1);', 'const C = not HIntE;'),
    S('host enum minus', 'RI(1);', 'const C = -HIntE;'),
    S('host enum not expr', 'RI(Ord(not HIntE));'),
    S('host one char string', 'RS(D); RI(Length(D));', 'const D = HOneChar;', want='q,1'),
    S('host one char tbtString', 'RS(D); RI(Length(D));', 'const D = HOneTbt;', want='q,1'),
    S('host tbtString setters', 'RS(HTbtChar); RS(HTbtStr); RS(HTbtWide);', want='x,xy,x'),
    S('host P-char', 'RS(HPc);', want=''),       # nil: the host gives a P-char constant no text
    S('host P-char compare', "RB(HPc = 'a');"),
    S('host P-char decl', 'RB(C);', "const C = HPc = 'a';"),
    S('host P-char decl lt', 'RB(C);', "const C = HPc < 'a';"),
    S('host P-char decl le', 'RB(C);', "const C = HPc <= 'a';"),
    S('host P-char decl gt', 'RB(C);', "const C = HPc > 'a';"),
    S('host P-char decl ge', 'RB(C);', "const C = HPc >= 'a';"),
    S('host P-char decl ne', 'RB(C);', "const C = HPc <> 'a';"),
    S('host P-char decl plus', 'RS(C);', "const C = HPc + 'a';"),
    S('host variant plus', 'RI(1);', 'const C = HVarC + 1;'),
    S('host variant compare', 'RI(1);', 'const C = HVarC = 1;'),
    S('host tbtString wide setters', 'RS(HTbtWs); RS(HTbtUs);', want='xy,xy'),
    S('bad char in decl', 'RS(C);', 'const C = #$110000;'),
    S('bad char in decl 2', 'RS(C);', "const C = 'a' + #$110000;"),
    S('hex char lower', 'RI(Ord(C)); RI(Ord(D));', 'const C = #$ff; D = #$a;', want='255,10', guard='UNICODE'),
]
TESTS += [
    S('host set', 'RB(oa in HSet); RB(ob in HSet); RB(oc in HSet);', want='T,F,T'),
    S('host set op', 'RB(ob in (HSet + [ob])); RB(oa in (HSet - [oa])); RB(oc in (HSet * [oc]));', want='T,F,T'),
    S('host set compare', 'RB(HSet = [oa, oc]); RB(HSet <> [oa]);', want='T,T'),
    S('host mismatch', 'RS(HMismatch);', want='fine'),
    # the narrow folded constants only a host's constant is without a cast
    S('host folding', 'RI(HIntU8 + HIntU8); RI(HInt8 - HIntU8); RI(HIntU16 * HIntU16); RI(HInt16 + HInt16);', want='400,-205,3600000000,-60000'),
]
apply_known(SECTION, TESTS)
