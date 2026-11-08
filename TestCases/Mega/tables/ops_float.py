"""Floating point at the run time: conversion, overflow and the division by zero, each with the exceptions unmasked and masked:
the default differs between the compilers, so every statement here sets it, in Delphi and in the script alike. A failure caught in
the statements is judged by Delphi; an uncaught one has an expected value of its own, since Delphi's output is an exception class
there and the script's an error code."""
from megagen import A, S
from ops_types import INTS, REALS, apply_known, huge

SECTION = 'ops_float'
COMP = 'CompOpsFloat'
EXEC = 'ExecOpsFloat'
MASKED = '[exInvalidOp, exDenormalized, exZeroDivide, exOverflow, exUnderflow, exPrecision]'
UNMASKED = '[exDenormalized, exUnderflow, exPrecision]'
OLD = 'old: TArithmeticExceptionMask;'
TESTS = []


def both(name, body, decl, guard=None):
    """The statements in a try, once with the exceptions raised and once masked: masked a real's limit is INF or NAN."""
    v = f'var {OLD} ' + decl
    for tag, mask in (('raised', UNMASKED), ('masked', MASKED)):
        TESTS.append(A(f'{name} {tag}', f"old := SetExceptionMask({mask}); try try {body} except RN('err'); end; finally SetExceptionMask(old); end;", v, guard=guard))


def uncaught(name, body, decl, want):
    """Stops the script, with the exceptions raised. The reason for S: Delphi's output is an exception class, the engine's an error code."""
    TESTS.append(S(name, f'old := SetExceptionMask({UNMASKED}); try {body} finally SetExceptionMask(old); end;', f'var {OLD} ' + decl, want=want))
    if ' 0 / 0 ' in name and not name.startswith('Extended'):
        # Free Pascal on Linux names the exception by the sticky flags of MXCSR: after an earlier masked division by zero
        # an invalid operation comes as EZeroDivide, in its native code as well (measured with 3.2.2)
        TESTS[-1].known = 'Linux: Free Pascal names an SSE exception by the sticky flags of MXCSR, a division by zero left there wins'
        TESTS[-1].known_if = 'UNIX'


for t in REALS:
    if t == 'Currency':
        # handed on as a real the quotient is INF in Delphi on Win32 and an error on Win64: only stored it has a meaning
        both(f'{t} 0 / 0 store', 'a := 0; b := 0; a := a / b; RF(a);', f'a, b: {t};')
    else:
        both(f'{t} / 0', 'a := 1.5; b := 0; RF(a / b);', f'a, b: {t};')
        both(f'{t} 0 / 0', 'a := 0; b := 0; RF(a / b);', f'a, b: {t};')
        both(f'{t} / 0 int', 'a := 1.5; b := 0; RF(a / b);', f'a: {t}; b: Integer;')
        both(f'int / 0 {t}', 'a := 1; b := 0; RF(a / b);', f'a: Integer; b: {t};')
    both(f'{t} / 0 store', 'a := 1.5; b := 0; a := a / b; RF(a);', f'a, b: {t};')
    uncaught(f'{t} / 0 uncaught', "a := 1; b := 0; RF(a / b); RN('after');", f'a, b: {t};', '?')
    uncaught(f'{t} 0 / 0 uncaught', "a := 0; b := 0; RF(a / b); RN('after');", f'a, b: {t};', '?')
    uncaught(f'{t} / 0 in expression', "a := 1; b := 0; d := a / b + 1; RF(d);", f'a, b, d: {t};', '?')
    # the error is over: the next ones work
    TESTS.append(A(f'{t} goes on after', f"old := SetExceptionMask({UNMASKED}); try a := 1.5; b := 0; try RF(a / b); except RN('err'); end; a := 1.5; b := 2; RF(a / b); RF(a * b); RF(a + b); finally SetExceptionMask(old); end;", f'var {OLD} a, b: {t};'))
    for d in REALS:
        TESTS.append(A(f'{t} to {d} exact', 'a := 1.5; b := a; RF(b); a := -2.25; b := a; RF(b);', f'var a: {t}; b: {d};'))
for t in ('Double', 'Extended'):
    both(f'{t} big to Single', 'a := 1e300; s := a; RF(s);', f'a: {t}; s: Single;')
    both(f'{t} small to Single', 'a := 1e-300; s := a; RF(s);', f'a: {t}; s: Single;')
    both(f'{t} big to Currency', 'a := 1e300; c := a; RF(c);', f'a: {t}; c: Currency;')
    both(f'{t} past cur', 'a := 1e15; c := a; RF(c);', f'a: {t}; c: Currency;')
    both(f'{t} past cur negative', 'a := -1e15; c := a; RF(c);', f'a: {t}; c: Currency;')
    TESTS.append(A(f'{t} ties to Currency', 'a := 0.5; c := a; RF(c); a := 0.25; c := a; RF(c); a := 0.75; c := a; RF(c); a := 0.00005; c := a; RF(c); a := 0.00015; c := a; RF(c);', f'var a: {t}; c: Currency;'))
    both(f'{t} mul past', 'a := 1e300; a := a * a; RF(a);', f'a: {t};')
    both(f'{t} mul past negative', 'a := -1e300; a := a * 1e300; RF(a);', f'a: {t};')
    both(f'{t} div tiny', 'a := 1e300; b := 1e-300; a := a / b; RF(a);', f'a, b: {t};')
both('Double mul past in Double', 'a := 1e300; d := a * a; RF(d);', 'a, d: Double;')
both('Single mul past', 's := 1e30; s := s * s; RF(s);', 's: Single;')
both('Single small past', 's := 1e-30; s := s * s; RF(s);', 's: Single;')
both('Currency from Int64 past', 'i := 9223372036854775807; s := i; RF(s);', 'i: Int64; s: Currency;')
both('Currency from UInt64 past', 'i := 18446744073709551615; s := i; RF(s);', 'i: UInt64; s: Currency;')
both('Currency mul past', 'c := 922337203685477; c := c * c; RF(c);', 'c: Currency;')
both('Currency add past', 'c := 922337203685477; c := c + c; RF(c);', 'c: Currency;')
both('Currency sub past', 'c := -922337203685477; c := c - 922337203685477; RF(c);', 'c: Currency;')
both('Currency mul int past', 'c := 922337203685477; i := 2; c := c * i; RF(c);', 'c: Currency; i: Integer;')
both('Currency mul Int64 past', 'c := 2; i := 9223372036854775807; c := c * i; RF(c);', 'c: Currency; i: Int64;')
both('Currency add Int64 past', 'c := 2; i := 9223372036854775807; c := c + i; RF(c);', 'c: Currency; i: Int64;')
both('trunc past', 'd := 1e30; RI(Trunc(d));', 'd: Double;')
both('round past', 'd := 1e30; RI(Round(d));', 'd: Double;')
both('after error twice', "a := 1; b := 0; try RF(a / b); except RN('e1'); end; try RF(a / b); except RN('e2'); end; RF(a + 1);", 'a, b: Double;')
TESTS += [
    A('Single from Int64', 'i := 9223372036854775807; s := i; RF(s);', 'var i: Int64; s: Single;'),
    A('Double from Int64', 'i := 9223372036854775807; s := i; RF(s);', 'var i: Int64; s: Double;'),
    A('Extended from Int64', 'i := 9223372036854775807; s := i; RF(s);', 'var i: Int64; s: Extended;'),
    A('Double from UInt64', 'i := 18446744073709551615; s := i; RF(s);', 'var i: UInt64; s: Double;', guard=huge('18446744073709551615')),
    A('Extended from UInt64', 'i := 18446744073709551615; s := i; RF(s);', 'var i: UInt64; s: Extended;', guard=huge('18446744073709551615')),
    A('Currency from Int64 small', 'i := 5000000000; s := i; RF(s);', 'var i: Int64; s: Currency;'),
    A('Currency exact', 'c := 0.0001; d := 3; RF(c * d); RF(c + c + c); d := 1000; c := c * d; RF(c);', 'var c, d: Currency;'),
    A('Currency round store', 'c := 0.0001; d := 0.5; e := c * d; RF(e); c := 1; d := 3; e := c / d; RF(e);', 'var c, d, e: Currency;'),
    A('Currency frac', 'c := 1.2345; RI(Trunc(c)); RI(Round(c)); RF(Frac(c)); RF(Int(c));', 'var c: Currency;'),
    A('Currency in double', 'c := 1.25; d := c; RF(d);', 'var c: Currency; d: Double;'),
    A('real to int refused', 'd := 1.5; i := d; RI(i);', 'var d: Double; i: Integer;'),
    A('real to int64 refused', 'd := 1.5; i := d; RI(i);', 'var d: Double; i: Int64;'),
    A('trunc round', 'd := 2.5; RI(Trunc(d)); RI(Round(d)); d := 3.5; RI(Round(d)); d := -2.5; RI(Trunc(d)); RI(Round(d));', 'var d: Double;'),
    A('precision double', 'd := 0.1; e := 0.2; f := d + e; RF(f); RB(f = 0.3);', 'var d, e, f: Double;'),
    A('precision extended', 'd := 0.1; e := 0.2; RF(d + e);', 'var d, e: Extended;'),
    A('single keeps', 's := 16777217; RF(s);', 'var s: Single;'),
    A('double keeps', 's := 9007199254740993.0; RF(s);', 'var s: Double;'),
    A('real compare', 'a := 1.5; b := 2.5; RB(a < b); RB(a > b); RB(a = b); RB(a <> b); RB(a <= b); RB(a >= b); RB(a = 1.5); RB(1.5 = a);', 'var a, b: Double;'),
    A('real compare mixed', 'a := 1.5; b := 1.5; RB(a = b); RB(a <> b); RB(a < b);', 'var a: Single; b: Double;'),
    A('real compare ext', 'a := 1.5; b := 1.5; RB(a = b); RB(a <> b); RB(a < b);', 'var a: Double; b: Extended;'),
    A('real compare cur', 'a := 1.5; b := 1.5; RB(a = b); RB(a <> b); RB(a < b); RB(b > a);', 'var a: Currency; b: Extended;'),
    A('int compare real', 'i := 1; d := 1.5; RB(i < d); RB(d > i); RB(i = d); RB(i <> d);', 'var i: Integer; d: Double;'),
    A('int64 compare real', 'i := 5000000000; d := 1.5; RB(i > d); RB(d < i); RB(i = d);', 'var i: Int64; d: Double;'),
    A('uint64 compare real', 'i := 18446744073709551615; d := 1.5; RB(i > d); RB(d < i); RB(i = d);', 'var i: UInt64; d: Double;', guard=huge('18446744073709551615')),
]
# an integer's division: uncaught it stops the script with this error, caught it is Delphi's too
for t in INTS:
    TESTS.append(A(f'{t} div 0 caught', "a := 1; b := 0; try RI(a div b); except RN('err'); end;", f'var a, b: {t};'))
    TESTS.append(A(f'{t} mod 0 caught', "a := 1; b := 0; try RI(a mod b); except RN('err'); end;", f'var a, b: {t};'))
    # the reason for S: in Delphi this is an EDivByZero, here the engine's error code
    TESTS.append(S(f'{t} div 0', "a := 1; b := 0; RI(a div b); RN('after');", f'var a, b: {t};', want='#R:ErDivideByZero'))
    TESTS.append(S(f'{t} mod 0', "a := 1; b := 0; RI(a mod b); RN('after');", f'var a, b: {t};', want='#R:ErDivideByZero'))
    TESTS.append(S(f'{t} / 0', "a := 1; b := 0; RI(a / b); RN('after');", f'var a, b: {t};', want='#R:ErDivideByZero'))
    TESTS.append(S(f'{t} div 0 const', "a := 1; RI(a div 0); RN('after');", f'var a: {t};'))
for t in ('Integer', 'Int64'):
    lo = '-2147483648' if t == 'Integer' else '-9223372036854775808'
    TESTS.append(A(f'{t} low div -1 caught', f"a := {lo}; b := -1; try RI(a div b); except RN('err'); end;", f'var a, b: {t};'))
    TESTS.append(A(f'{t} low mod -1 caught', f"a := {lo}; b := -1; try RI(a mod b); except RN('err'); end;", f'var a, b: {t};'))
apply_known(SECTION, TESTS)
