"""uPSC_StrUtils, uPSR_StrUtils: every routine and type against Delphi."""
from megagen import N
from libsig import finish, members, routines, samples, test, unique_names

SECTION = 'libs_strutils'
COMP = 'CompStrUtilsT'
EXEC = 'ExecStrUtilsT'

ROUTINES = routines('uPSC_StrUtils.pas')

TEXT = ["'Hello World'", "'hello'", "''", "'World'", "'lo'", "'aXbXc'"]
ARR = [["'a'", "'b'"], [], ["'hello'", "'Hello World'", "''"], ["'X'"]]
COUNT = ['2', '0', '-1', '100', '5']
BY_NAME = {'acount': COUNT, 'astart': ['1', '0', '-1', '100', '3'], 'abytecount': COUNT, 'abytestart': ['1', '0', '-1', '100', '3'],
           'alength': ['1', '0', '100'], 'offset': ['1', '0', '-1', '100', '3'], 'avalue': ['True', 'False']}
LIMITED = {'DupeString': ['2', '0', '-1', '3']}


# the literals of the LiteralTo family: decimal, hexadecimal both ways, binary, signs, and what is none
LITERAL = ["'123'", "'$1F'", "'0x1F'", "'0b101'", "'-5'", "'abc'", "''", "'4294967295'", "'9223372036854775807'",
           "'18446744073709551615'"]
DEFAULT = {'integer': ['-1', '0', '7'], 'cardinal': ['7', '0'], 'int64': ['-1', '7'], 'uint64': ['7', '0']}


def choose_for(r):
    def choose(p):
        n = p.name.lower()
        t = getattr(p, 'base', p.typ).lower()
        if r.name in LIMITED and p.name == 'ACount':
            return LIMITED[r.name]
        if p.mode == 'out':
            return ['0']
        if 'literalto' in r.name.lower() and n == 's':
            return LITERAL
        if n == 'default' and t in DEFAULT:
            return DEFAULT[t]
        if r.name.startswith('Soundex') and n == 'alength':
            return ['4', '1', '8']
        if n == 'avalue' and t in ('integer', 'word'):
            return ['0', '1234', '-1', '30000'] if t == 'integer' else ['0', '1234', '65535']
        if r.name == 'StuffString' and p.name in ('AStart', 'ALength'):
            return ['1', '0', '3', '100']
        if t.startswith('array of'):
            return ARR
        if n in BY_NAME:
            return BY_NAME[n]
        if t in ('string', 'ansistring'):
            return TEXT
        raise ValueError(f'{r.name}: no values for {p.name}: {p.typ}')
    return choose


CUSTOM = {'RandomFrom', 'SearchBuf', 'SplitString'}
KNOWN_BY_INTENT = {
    'DecodeSoundexWord': "by intent: Delphi's DecodeSoundexWord prepends to Result without clearing it, so a variable "
                         "the result is assigned to again keeps its old text in front; a script's result is fresh",
}
TESTS = []
for name, r in unique_names(ROUTINES):
    if r.name in CUSTOM:
        continue
    # the Resembles family compares by Soundex: fixed in the RTL, the same for all of the values
    TESTS.append(test(r, samples(r.params, choose_for(r)), name='f.' + name, fmt=True, known=KNOWN_BY_INTENT.get(name)))

TESTS.append(N('f.RandomFrom', "SetLength(a, 2); a[0] := 'x'; a[1] := 'y'; s := RandomFrom(a); RB((s = 'x') or (s = 'y'));\n"
               "try SetLength(a, 0); s := RandomFrom(a); RN('none'); except RN('exc'); end;", 'var a: array of string; s: string;'))
TESTS.append(N('f.SplitString', "a := SplitString('a,b;c', ',;'); RI(Length(a)); RS(a[0]); RS(a[2]);\n"
               "a := SplitString('', ','); RI(Length(a)); a := SplitString('abc', ''); RI(Length(a)); RS(a[0]); a := SplitString('a,,b', ','); RI(Length(a)); RS(a[1]);",
               'var a: TStringDynArray;', guard='LIB_CV21'))
TESTS.append(N('f.SearchBuf', "s := 'Hello World hello'; p := PChar(s);\n"
               "q := SearchBuf(p, Length(s), 0, 0, 'hello', [soDown]); RB(q <> nil); RS(q);\n"
               "q := SearchBuf(p, Length(s), 0, 0, 'hello', [soDown, soMatchCase]); RS(q);\n"
               "q := SearchBuf(p, Length(s), 0, 0, 'World', [soDown, soWholeWord]); RS(q);\n"
               "q := SearchBuf(p, Length(s), 0, 0, 'Wor', [soDown, soWholeWord]); RB(q = nil);\n"
               "q := SearchBuf(p, Length(s), Length(s), 0, 'hello', []); RS(q);\n"
               "q := SearchBuf(p, 0, 0, 0, 'hello', [soDown]); RB(q = nil);\n"
               "q := SearchBuf(p, Length(s), 0, 0, 'World'); RS(q);", 'var s: string; p, q: PChar;'))
TESTS.append(N('t.TStringSeachOption', 'o := soWholeWord; RI(Ord(o)); o := soDown; RI(Ord(o)); o := soMatchCase; RI(Ord(o));', 'var o: TStringSeachOption;'))
TESTS.append(N('t.TStringSearchOptions', 'o := [soDown, soWholeWord]; RB(soDown in o); RB(soMatchCase in o); o := []; RB(soDown in o);', 'var o: TStringSearchOptions;'))
TESTS.append(N('t.TStringDynArray', "SetLength(a, 2); a[1] := 'x'; RI(Length(a)); RS(a[1]);", 'var a: TStringDynArray;'))
# literal open arrays, the way a script most often writes them
for nm in ('AnsiMatchStr', 'AnsiMatchText'):
    TESTS.append(N('lit.' + nm, f"RB({nm}('b', ['a', 'B', 'b'])); RB({nm}('x', ['a']));"))
for nm in ('AnsiIndexStr', 'AnsiIndexText'):
    TESTS.append(N('lit.' + nm, f"RI({nm}('b', ['a', 'B', 'b'])); RI({nm}('x', ['a']));"))
for nm in ('MatchStr', 'MatchText'):
    TESTS.append(N('lit.' + nm, f"RB({nm}('b', ['a', 'B', 'b'])); RB({nm}('x', ['a']));", guard='UNICODE'))
for nm in ('IndexStr', 'IndexText'):
    TESTS.append(N('lit.' + nm, f"RI({nm}('b', ['a', 'B', 'b'])); RI({nm}('x', ['a']));", guard='UNICODE'))

TESTS = finish(SECTION, TESTS)
