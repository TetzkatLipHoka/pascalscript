"""Binary and unary operators over the numeric type pairs: variables at the run time, literals and casts folded by the compiler.
ProbeIntOps and ProbeBooleans hold the small values of the integer pairs with variables, here are the limits, constants and the rest."""
from megagen import A, S
from ops_types import INTS, REALS, NUMS, BOOLS, LO, HI, MID, REASONS, huge, apply_known

SECTION = 'ops_arith'
ARITH = ['+', '-', '*', '/', 'div', 'mod', 'and', 'or', 'xor', 'shl', 'shr']
COMPARE = ['=', '<>', '<', '<=', '>', '>=']
OPS = ARITH + COMPARE


def sink(lt, rt, op):
    if op in COMPARE:
        return 'RB'
    if op == '/' or lt in REALS or rt in REALS:
        return 'RF'
    return 'RI'


# a Single has not the digits and a Currency not the range of a big integer: their limits are in ops_float
SMALL = {'Byte': '200', 'ShortInt': '-100', 'Word': '1000', 'SmallInt': '-1000', 'Cardinal': '100000', 'Integer': '-100000',
         'Int64': '-100000', 'UInt64': '100000', 'NativeInt': '-100000'}


def pairs(lt, rt, op):
    """The value pairs of a test. The divisors are no 0 and no -1, a shift counts within its width."""
    if op in ('shl', 'shr'):
        return [(HI[lt], '1'), (LO[lt], '3'), (MID[lt], '31')]
    if op in ('div', 'mod', 'and', 'or', 'xor') and (lt in REALS or rt in REALS):
        # no such operator for a real, but the script may take it: whole quotients, a small one's text differs between the RTLs
        return [('-1.5' if lt in REALS else '8', '2' if rt in INTS else '0.5'), ('1024.5' if lt in REALS else '100', '2' if rt in INTS else '0.5')]
    lo, hi, mid = LO[lt], HI[lt], MID[lt]
    rmid, rhi = MID[rt], HI[rt]
    if lt in INTS and rt in ('Single', 'Currency'):
        lo = hi = mid = SMALL[lt]
    if rt in INTS and lt in ('Single', 'Currency'):
        rmid = rhi = SMALL[rt]
    if 'Single' in (lt, rt) and lt in REALS and rt in REALS:
        # in the type of its left operand here: only what a Single holds
        lo, hi, mid, rmid, rhi = ('-1.5', '1024.5', '0.5', '0.5', '0.5')
    if op == '/':
        # a quotient is exact in every real type with a power of two below
        if rt in INTS and lt in REALS:
            rmid = '2'
        elif rt in REALS and lt in INTS:
            rmid = '0.5'
        return [(lo, rmid), (hi, rmid), (mid, rmid)]
    return [(lo, rmid), (hi, rmid), (mid, rhi), (lo, rhi)]


TESTS = []
for lt in NUMS:
    for rt in NUMS:
        decl = f'var a: {lt}; b: {rt};'
        for op in OPS:
            s = sink(lt, rt, op)
            vv = ' '.join(f'a := {x}; b := {y}; {s}(a {op} b);' for x, y in pairs(lt, rt, op))
            g = huge(HI[lt], HI[rt])
            TESTS.append(A(f'vv {lt} {op} {rt}', vv, decl, guard=g))
            if 'NativeInt' in (lt, rt):
                continue  # at a variable it is the Integer or the Int64 of the platform, folded the same as they
            # no such operator for a real: one folded case says enough
            nope = (lt in REALS or rt in REALS) and op in ('div', 'mod', 'and', 'or', 'xor', 'shl', 'shr')
            for i, (x, y) in enumerate(pairs(lt, rt, op)[:1 if nope else 2]):
                TESTS.append(A(f'cc{i} {lt} {op} {rt}', f'{s}({lt}({x}) {op} {rt}({y}));', guard=huge(x, y)))
            if nope or op not in ('+', '-', '*', 'div', 'and', 'shl', '=', '<'):
                continue
            # a variable and a constant of the other type, on either side
            x, y = pairs(lt, rt, op)[1]
            TESTS.append(A(f'vc {lt} {op} {rt}', f'a := {x}; {s}(a {op} {rt}({y}));', f'var a: {lt};', guard=huge(x, y)))
            TESTS.append(A(f'cv {lt} {op} {rt}', f'b := {y}; {s}({lt}({x}) {op} b);', f'var b: {rt};', guard=huge(x, y)))
# the value in a destination of another type: a temporary of the operation's type or the destination itself
for lt in NUMS:
    for dt in NUMS:
        for op in ('+', '*', '-'):
            x, y = MID[lt], '2'
            s = 'RF' if dt in REALS else 'RI'
            if lt == 'UInt64' and op == '-' and dt == 'Currency':
                continue  # 2 - a wraps past Currency's range: the host's exception mask decides
            TESTS.append(A(f'into {lt} {op} 2 to {dt}', f'a := {x}; d := a {op} {y}; {s}(d); d := {y} {op} a; {s}(d);', f'var a: {lt}; d: {dt};'))
            TESTS.append(A(f'selfop {lt} {op} {dt}', f'a := 3; d := 2; a := a {op} d; RF(a); d := a {op} d; RF(d);', f'var a: {lt}; d: {dt};'))
# a comparison's result in each kind of destination: the destination takes it directly
for dt in BOOLS + ['Byte', 'ShortInt', 'Word', 'SmallInt', 'Cardinal', 'Integer', 'Int64', 'UInt64', 'Single', 'Double', 'Currency', 'Variant', 'string']:
    r = {'Variant': 'RB(d);', 'string': 'RS(d);', 'Single': 'RF(d);', 'Double': 'RF(d);', 'Currency': 'RF(d);'}.get(dt, 'RB(d);' if dt in BOOLS else 'RI(d);')
    TESTS.append(A(f'compare into {dt}', f"a := 1; b := 2; d := a < b; {r} d := a > b; {r} d := a = 1; {r} d := a <> 1; {r}", f'var a, b: Integer; d: {dt};'))
    TESTS.append(A(f'compare text into {dt}', f"s := 'a'; d := s = 'a'; {r} d := s > 'b'; {r}", f'var s: string; d: {dt};'))
    TESTS.append(A(f'compare const into {dt}', f"d := 1 < 2; {r} d := 1 > 2; {r}", f'var d: {dt};'))
    TESTS.append(A(f'in into {dt}', f"a := 1; d := a in [1, 2]; {r} d := a in [2, 3]; {r}", f'var a: Integer; d: {dt};'))
    TESTS.append(A(f'not into {dt}', f"b := True; d := not b; {r} b := False; d := not b; {r}", f'var b: Boolean; d: {dt};'))
    TESTS.append(A(f'and into {dt}', f"b := True; c := False; d := b and c; {r} d := b or c; {r} d := b xor c; {r}", f'var b, c: Boolean; d: {dt};'))
# a shift of each type by 0, by its width and past it; a count that is a variable of each type
for t in INTS:
    for n in ('0', '7', '8', '15', '16', '31', '32', '63', '64'):
        TESTS.append(A(f'shift {t} {n}', f'a := {HI[t]}; RI(a shl {n}); RI(a shr {n}); a := {LO[t]}; RI(a shl {n}); RI(a shr {n});', f'var a: {t};', guard=huge(HI[t])))
    TESTS.append(A(f'shift cast {t}', f'RI({t}(7) shl 31); RI({t}(7) shr 1); RI({t}({HI[t]}) shr 1);', guard=huge(HI[t])))
    for c in INTS:
        TESTS.append(A(f'shift {t} by var {c}', f'a := {MID[t]}; n := 3; RI(a shl n); RI(a shr n);', f'var a: {t}; n: {c};'))
# unary minus and not, on a variable, on a constant, into another width
for t in NUMS:
    if t == 'NativeInt':
        continue  # the Integer or the Int64 of the platform
    for v in (LO[t], HI[t], MID[t]):
        s = 'RF' if t in REALS else 'RI'
        g = huge(v)
        TESTS.append(A(f'minus var {t} {v}', f'a := {v}; {s}(-a); b := -a; {s}(b); a := -a; {s}(a);', f'var a, b: {t};', guard=g))
        TESTS.append(A(f'minus const {t} {v}', f'{s}(-{t}({v}));', guard=g))
        TESTS.append(A(f'not var {t} {v}', f'a := {v}; {s}(not a); b := not a; {s}(b); a := not a; {s}(a);', f'var a, b: {t};', guard=g))
        TESTS.append(A(f'not const {t} {v}', f'{s}(not {t}({v}));', guard=g))
        TESTS.append(A(f'plus var {t} {v}', f'a := {v}; {s}(+a);', f'var a: {t};', guard=g))
        for d in ('Integer', 'Int64', 'Double'):
            if d != t:
                sd = 'RF' if d == 'Double' else 'RI'
                TESTS.append(A(f'minus {t} {v} into {d}', f'a := {v}; d := -a; {sd}(d);', f'var a: {t}; d: {d};', guard=g))
                TESTS.append(A(f'not {t} {v} into {d}', f'a := {v}; d := not a; {sd}(d);', f'var a: {t}; d: {d};', guard=g))
for t in BOOLS:
    TESTS.append(A(f'not var {t}', 'a := True; RB(not a); a := False; RB(not a); b := not a; RB(b);', f'var a, b: {t};'))
    TESTS.append(A(f'not const {t}', f'RB(not {t}(True)); RB(not {t}(False)); RB(not {t}(0));'))
    TESTS.append(A(f'minus {t}', 'a := True; RB(-a);', f'var a: {t};'))
    TESTS.append(A(f'plus {t}', 'a := True; RB(a + a);', f'var a: {t};'))
    for r in BOOLS:
        for op in ('and', 'or', 'xor', '=', '<>', '<', '>', '<=', '>='):
            TESTS.append(A(f'bool const {t} {op} {r}', f'RB({t}(True) {op} {r}(False)); RB({t}(False) {op} {r}(True)); RB({t}(True) {op} {r}(True));'))
    # a Boolean operator with an integer on the other side
    for op in ('and', 'or', 'xor', '=', '+'):
        TESTS.append(A(f'bool {t} {op} int', f'a := True; i := 1; RB(a {op} i);', f'var a: {t}; i: Integer;'))
# integers past each other's range against each other, Currency's limits, and the failures Delphi folds to an error
TESTS += [
    A('lit huge minus', 'RI(-9223372036854775807 - 1);'),
    A('lit int64 plus 1', 'RI(9223372036854775807 - 1 + 1);'),
    A('lit max int + 1', 'RI(2147483647 + 1);'),
    A('lit min int - 1', 'RI(-2147483648 - 1);'),
    A('lit card max', 'RI(4294967295 + 1); RI(4294967295 * 2);'),
    A('lit int * int past', 'RI(2147483647 * 2147483647);'),
    A('lit int64 * past', 'RI(9223372036854775807 * 2);'),
    A('lit uint64 max', 'RU(18446744073709551615);', guard=huge('18446744073709551615')),
    A('lit uint64 + 1', 'RU(18446744073709551615 + 1);', guard=huge('18446744073709551615')),
    A('lit div 0', 'RI(1 div 0);'),
    A('lit mod 0', 'RI(1 mod 0);'),
    A('lit real / 0', 'RF(1.5 / 0);'),
    A('lit real / 0.0', 'RF(1.5 / 0.0);'),
    A('lit int / 0', 'RF(1 / 0);'),
    A('lit 0.0 / 0.0', 'RF(0.0 / 0.0);'),
    A('lit low int div -1', 'RI(Integer(-2147483648) div -1);'),
    A('lit low int mod -1', 'RI(Integer(-2147483648) mod -1);'),
    A('lit low int64 div -1', 'RI(Int64(-9223372036854775808) div -1);'),
    A('lit minus low int', 'RI(-Integer(-2147483648));'),
    A('lit minus low int64', 'RI(-Int64(-9223372036854775808));'),
    A('lit minus uint64', 'RI(-UInt64(1));'),
    A('lit minus uint64 0', 'RI(-UInt64(0));'),
    A('lit minus cardinal', 'RI(-Cardinal(1));'),
    A('cur + cur', 'RF(Currency(1.5) + Currency(2.25)); RF(Currency(1.5) - Currency(2.25));'),
    A('cur * cur', 'RF(Currency(1.5) * Currency(2.25)); RF(Currency(1.5) / Currency(0.25));'),
    A('cur past', 'RF(Currency(922337203685477) + Currency(922337203685477));'),
    A('cur * past', 'RF(Currency(922337203685477) * Currency(922337203685477));'),
    A('cur / 0', 'RF(Currency(1) / Currency(0));'),
    A('cur int compare', 'RB(Currency(5) = 5); RB(5 = Currency(5)); RB(Currency(5.5) > 5); RB(5 > Currency(5.5));'),
    A('cur huge int compare', 'RB(Currency(5) < UInt64(18446744073709551615)); RB(UInt64(18446744073709551615) > Currency(5));', guard=huge('18446744073709551615')),
    A('cur int64 compare', 'RB(Currency(5) < Int64(9223372036854775807)); RB(Int64(-9223372036854775807) < Currency(5));'),
    # Delphi on Win64 takes the integer into a Currency first and wraps: not to be followed
    S('cur var huge compare', 'c := 5; i := 9223372036854775807; RB(c < i); RB(i > c); i := -9223372036854775807; RB(c > i); RB(i < c);', 'var c: Currency; i: Int64;', want='T,T,T,T'),
    S('cur var uint compare', 'c := 5; i := 18446744073709551615; RB(c < i); RB(i > c);', 'var c: Currency; i: UInt64;', guard=huge('18446744073709551615'), want='T,T'),
    A('cur var eq int', 'c := 5; i := 5; RB(c = i); RB(i = c); RB(c <> i); RB(c <= i); RB(c >= i); RB(c < i); RB(c > i);', 'var c: Currency; i: Integer;'),
    A('cur var real compare', 'c := 1.5; d := 1.5; RB(c = d); RB(d = c); RB(c < d); RB(c > d); RB(c <= d); RB(c >= d); RB(c <> d);', 'var c: Currency; d: Double;'),
    A('cur + real lit exact', 'c := 1.5; RF(c + 0.25); RF(c - 0.25); RF(0.25 + c);', 'var c: Currency;'),
    A('cur + real lit inexact', 'c := 1.5; RF(c + 0.00001); RF(c - 0.00001);', 'var c: Currency;'),
    A('cur const + real lit exact', 'RF(Currency(1.5) + 0.25); RF(Currency(1.5) - 0.25);'),
    A('cur const + real lit inexact', 'RF(Currency(1.5) + 0.00001); RF(Currency(1.5) - 0.00001);'),
    A('nan compare const', 'RB((0.0 / 0.0) = 1.0);'),
    A('int64 and uint64: unsigned', 'a := -100; b := 8; RI(a div b); RI(a mod b); RI(b div 2);', 'var a: Int64; b: UInt64;', guard=huge('18446744073709551615')),
    A('integer and uint64: unsigned', 'a := -100; b := 8; r := a div b; RI(r); r := a mod b; RI(r); a := a div b; RI(a);', 'var a: Integer; b: UInt64; r: Int64;', guard=huge('18446744073709551615')),
    A('smallint and uint64: unsigned', 'a := -100; b := 8; a := a div b; RI(a); a := -100; a := a mod b; RI(a);', 'var a: SmallInt; b: UInt64;', guard=huge('18446744073709551615')),
    A('int64 and cardinal: signed', 'a := -100; b := 8; RI(a div b); RI(a mod b);', 'var a: Int64; b: Cardinal;'),
    A('uint compare', 'a := 18446744073709551615; i := -1; RB(a = i); RB(a > i); RB(a < i); RB(i < a); b := 1; RB(a > b); RB(b < a); RB(a = a);', 'var a, b: UInt64; i: Int64;', guard=huge('18446744073709551615')),
    A('uint compare const', 'RB(UInt64(18446744073709551615) > UInt64(1)); RB(UInt64(1) < UInt64(18446744073709551615)); RB(UInt64(18446744073709551615) > -1); RB(-1 < UInt64(18446744073709551615));', guard=huge('18446744073709551615')),
    A('uint compare real', 'RB(UInt64(18446744073709551615) > 1.5); RB(UInt64(1) < 1.5); RB(1.5 < UInt64(18446744073709551615));', guard=huge('18446744073709551615')),
]
# the result's type: Delphi computes in Extended, a Double keeps its digits with a Single or a Currency on the left
for lt in REALS:
    for rt in REALS:
        if lt != rt:
            TESTS.append(A(f'prec {lt} + {rt}', 'a := 1.5; b := 0.1; RF(a + b); RF(a * b); RF(b + a); RF(b * a);', f'var a: {lt}; b: {rt};'))
            TESTS.append(A(f'prec const {lt} + {rt}', f'RF({lt}(1.5) + {rt}(0.1));'))
TESTS += [
    A('prec Single Int', 'a := 0.5; i := 16777217; RF(a + i); RF(i + a); RF(a * i);', 'var a: Single; i: Integer;'),
    A('prec Single div', 'a := 1; b := 3; RF(a / b);', 'var a, b: Single;'),
    A('prec Single store', 'a := 1; b := 3; a := a / b; RF(a);', 'var a, b: Single;'),
    A('prec Currency div', 'a := 1; b := 3; RF(a / b); a := a / b; RF(a);', 'var a, b: Currency;'),
    A('prec Currency mul', 'a := 0.0001; b := 0.5; a := a * b; RF(a);', 'var a, b: Currency;'),
    A('prec Double store', 'a := 1; b := 3; a := a / b; RF(a);', 'var a, b: Double;'),
]
# the operators' precedence and folding of mixed chains
for e in ['1 + 2 * 3', '(1 + 2) * 3', '10 - 2 - 3', '100 div 7 mod 5', '2 * 3 + 4 * 5', '1 shl 2 + 1', '1 + 1 shl 2', '6 and 3 or 8', '6 or 3 and 8', '6 xor 3 and 1',
          '-2 * -3', '- 2 + 3', '-(2 + 3)', '- - 2', 'not 0', 'not not 5', 'not -1', '-not 5', '+5', '+ -5', '- + 5', '$FF and not $0F', '1 + 2 - 3 * 4 div 5 mod 6']:
    TESTS.append(A(f'chain {e}', f'RI({e});'))
    TESTS.append(A(f'chain var {e}', f'a := 1; RI(a * ({e}));', 'var a: Integer;'))
for e in ['1.5 + 2', '2 + 1.5', '1.5 * 2 - 0.5', '(1.5 + 2.5) * 2', '-1.5 + 2', '-(1.5)', '- - 1.5', '3 / 1.5', '3.0 / 2']:
    TESTS.append(A(f'chain {e}', f'RF({e});'))
for e in ['1 = 1', '1 <> 1', '1 < 2', '1 > 2', '1 <= 1', '1 >= 2', '1.5 = 1.5', '1 = 1.0', '1.0 = 1', '1 < 1.5', '1.5 < 1', '1 + 1 = 2', 'not (1 = 2)', '(1 = 1) and (2 = 2)', '(1 = 1) or (1 = 2)', '(1 = 1) xor (2 = 2)',
          'True', 'False', 'not True', 'not False', 'True and False', 'True or False', 'True xor True', 'True = True', 'True <> False', 'False < True', 'True >= False']:
    TESTS.append(A(f'chain {e}', f'RB({e});'))
for t in TESTS:
    if t.name in ('vc UInt64 * ShortInt', 'vc UInt64 * SmallInt', 'vc UInt64 * Integer', 'cv ShortInt * UInt64', 'cv SmallInt * UInt64', 'cv Integer * UInt64', 'vc UInt64 * Int64', 'cv Int64 * UInt64'):
        t.guard = ['!CPUX64', '!VER150', '!VER200']  # Delphi's own Win32 and Win64 differ: -300 against 300, see gen_intops.py
apply_known(SECTION, TESTS)
# / of two integers is an Extended: computed on the x87 where Extended is its type (Win32, Linux), whatever the text says
for t in TESTS:
    w = t.name.split()
    if len(w) == 4 and w[2] == '/' and w[1] in INTS and w[3] in INTS:
        t.x87 = True
# the oracle's digits: Delphi 13.2 Win64 writes the Double $41C249249236DB6E as 613566756.428572, a digit off;
# Win32 and Free Pascal Win64 write 613566756.428571 (measured)
for t in TESTS:
    if t.name in ('vv Cardinal / Byte', 'cc1 Cardinal / Byte'):
        t.known = "Delphi Win64's FloatToStrF writes 4294967295 / 7 as 613566756.428572, Free Pascal the right 613566756.428571"
        t.known_if = 'defined(FPC) and defined(CPUX64) and defined(MSWINDOWS)'
