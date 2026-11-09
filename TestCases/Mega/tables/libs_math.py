"""uPSC_Math, uPSR_Math: every routine and constant against Delphi."""
from megagen import N
from libsig import finish, members, routines, samples, test, unique_names

SECTION = 'libs_math'
COMP = 'CompMathT'
EXEC = 'ExecMathT'

ROUTINES = routines('uPSC_Math.pas')

# boundaries and the empty value are in the lists: a refusal is part of the comparison
FLOAT = ['0.5', '0', '1', '-1.5', '2.5', '1000000', '0.001', '-1']
BY_NAME = {
    'theta': ['0.5', '0', '1.5'],
    'guess': ['0.1'],
    'epsilon': ['0', '0.01'],
    'digit': ['0'],
    'rate': ['0.05', '0', '-0.1'],
    'cost': ['1000', '0', '1'],
    'salvage': ['100', '0', '10'],
    'life': ['5', '1', '0'],
    'period': ['1', '2', '6'],
    'nperiods': ['10', '1', '0'],
    'presentvalue': ['1000', '0', '-500'],
    'futurevalue': ['0', '1000'],
    'payment': ['100', '0', '-50'],
    'paymenttime': ['ptEndOfPeriod', 'ptStartOfPeriod'],
    'p': ['1', '0', '-1', '100'],
    'dividend': ['17', '0', '65536', '100000'],
    'divisor': ['5', '1', '0', '65535'],
    'adigit': ['2', '0', '-2', '-20', '20'],
    'avalue': ['True', 'False'],
    'afrom': ['1', '5'],
    'ato': ['1', '5'],
}
ARRAYS_F = [['1.5', '2.5', '3'], [], ['-1', '1'], ['7.5'], ['0', '0', '0']]
ARRAYS_I = [['1', '2', '3'], [], ['-5', '5'], ['2147483647', '1'], ['7']]


def choose(p):
    n = p.name.lower()
    t = getattr(p, 'base', p.typ).lower()
    raw = p.typ.lower()
    if raw.startswith(('array of integer', 'array of int64')):
        return ARRAYS_I
    if raw.startswith('array of'):
        return ARRAYS_F
    if t == 'enum':
        return members(p.typ)[:3]
    if t.startswith('set of '):
        m = members(p.typ)
        return ['[]'] + ['[' + x + ']' for x in m[:2]]
    if t == 'uint64':
        return ['1', '0', '18446744073709551615', '4294967296']
    if t in ('nativeint', 'longint'):
        return ['1', '0', '-1', '7']
    if n == 'exponent':  # IntPower's and Frexp's are integers
        return ['2', '0', '-1', '16'] if t == 'integer' else ['2', '0', '-1', '0.5', '16']
    if n in BY_NAME and not (n == 'avalue' and t != 'boolean'):
        return BY_NAME[n]
    if t == 'int64':
        return ['1', '-1', '0', '9223372036854775807', '-9223372036854775807', '4294967296']
    if t == 'integer':
        return ['1', '0', '-1', '7', '2147483647', '-2147483647']
    if t == 'shortint':
        return ['2', '0', '-2']
    if t == 'word':
        return ['5', '1', '0', '65535']
    if t == 'cardinal':
        return ['17', '0', '4294967295']
    if t == 'boolean':
        return ['True', 'False']
    if t == 'extended' or t == 'double':
        return FLOAT
    if t in ('single',):
        return ['0.5', '0', '-1.5']
    # the further types of the generated unit's overloads
    more = {'byte': ['1', '0', '255'], 'smallint': ['5', '0', '-32768'], 'nativeuint': ['1', '0', '4294967295'],
            'longword': ['17', '0', '4294967295'], 'currency': ['1.5', '0', '-2.25']}
    if t in more:
        return more[t]
    raise ValueError(f'no values for {p.name}: {p.typ}')


# what changes the FPU's state for every test after it is not called by a generated test
FPU_STATE = {'SetRoundMode', 'SetPrecisionMode', 'SetExceptionMask', 'SetFPURoundMode', 'SetFPUPrecisionMode',
             'SetFPUExceptionMask', 'SetSSERoundMode', 'SetSSEExceptionMask', 'ClearExceptions', 'RaiseExceptions',
             'ClearFPUExceptions', 'ClearSSEExceptions', 'SetMXCSR', 'SetMXCSRExceptionFlags', 'SetExceptionFlags',
             'SetFPUExceptionFlags', 'SetSSEExceptionFlags'}

# random numbers are only called and checked for their range
TESTS = []
RANDOM_DONE = set()
for name, r in unique_names(ROUTINES):
    if r.name in FPU_STATE:
        continue
    if r.name in ('RandG', 'RandomRange', 'RandomFrom'):
        if r.name in RANDOM_DONE:
            continue                   # one range check per random routine, its first overload's
        RANDOM_DONE.add(r.name)
    if r.name == 'RandG':
        TESTS.append(N('f.RandG', "p0 := 0; p1 := 1; res := RandG(p0, p1); RB(res = res);", 'var p0, p1, res: Extended;'))
    elif r.name == 'RandomRange':
        TESTS.append(N('f.RandomRange', 'p0 := 5; p1 := 10; res := RandomRange(p0, p1); RB((res >= 5) and (res < 10));\n'
                                        'p0 := 3; p1 := 3; res := RandomRange(p0, p1); RI(res);', 'var p0, p1, res: Integer;'))
    elif r.name == 'RandomFrom':
        TESTS.append(N('f.RandomFrom', "SetLength(p0, 2); p0[0] := 1.5; p0[1] := 2.5; res := RandomFrom(p0); RB((res = 1.5) or (res = 2.5));",
                       'var p0: TLibFloats; res: Extended;'))
    else:
        t = test(r, samples(r.params, choose), name='f.' + name, fmt=True)
        if r.name == 'LnXP1' and r.params[0].typ.lower() in ('single', 'double'):
            # by intent: Delphi Win32 reads the exponent of a Single or a Double at X+8, past the value, so its answer
            # follows the stack; the import binds the Extended form there (Generator/emit.py FIXES). Delphi is no
            # judge: the engine's value is pinned
            t.kind, t.want = 'S', '?'
        TESTS.append(t)

FLOAT_CONSTS = ['MinSingle', 'MaxSingle', 'MinDouble', 'MaxDouble', 'MinExtended', 'MaxExtended', 'MinComp', 'MaxComp', 'NaN',
                'Infinity', 'NegInfinity']
INT_CONSTS = ['NegativeValue', 'ZeroValue', 'PositiveValue', 'seSSE', 'seSSE2', 'seSSE3', 'seSSSE3', 'seSSE41', 'seSSE42', 'sePOPCNT',
              'seAESNI', 'sePCLMULQDQ']
for c in FLOAT_CONSTS:
    TESTS.append(N('c.' + c, f'LibFmtOn; RF({c}); LibFmtOff;'))
for c in INT_CONSTS:
    TESTS.append(N('c.' + c, f'RI({c});', guard='LIB_CV24' if c.startswith('se') else None))
TESTS.append(N('t.TPaymentTime', 'p := ptStartOfPeriod; RI(Ord(p)); p := ptEndOfPeriod; RI(Ord(p));', 'var p: TPaymentTime;'))
# literal arguments too, where Delphi can pick among its overloads
TESTS.append(N('lit.MaxIntValue', 'RI(MaxIntValue([1, 5, 3]));'))
TESTS.append(N('lit.MinIntValue', 'RI(MinIntValue([1, -5, 3]));'))
TESTS.append(N('lit.SumInt', 'RI(SumInt([1, 2, 3]));'))

TESTS = finish(SECTION, TESTS)
