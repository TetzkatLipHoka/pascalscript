"""Tests of the import libraries, generated from their own declarations: the tables tables/libs_*.py use this.

routines('uPSC_Math.pas') reads the AddDelphiFunction calls a compiler of Delphi 13.2's rank sees, each routine with
the conditions it stands under. test(r, rows) writes the N test of a routine: every argument in a typed variable, so
that Delphi takes the overload the script declares, every call in try/except, so that a refusal is compared too.

    python TestCases/tools/libsig.py     runs the checks at the end of this file
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'TestCases', 'Mega', 'tables'))
from megagen import N  # noqa: E402


class Param:
    def __init__(self, name, mode, typ):
        self.name, self.mode, self.typ = name, mode, typ

    @property
    def is_array(self):
        return self.typ.lower().startswith('array of')


class Routine:
    def __init__(self, name, params, ret, conds):
        self.name, self.params, self.ret, self.conds = name, params, ret, conds

    def __repr__(self):
        return f'{self.name}({", ".join(p.mode + " " + p.name + ":" + p.typ for p in self.params)}):{self.ret} {self.conds}'


def parse_sig(text):
    """'function X(const a, b: T; var c: U): R; platform;' as (name, params, result type or None)."""
    text = re.sub(r'\{.*?\}', '', text).strip()
    m = re.match(r'(function|procedure)\s+(\w+)\s*(\((.*?)\))?\s*(:\s*(\w+))?', text, re.S | re.I)
    if not m:
        raise ValueError(text)
    params = []
    for group in filter(None, (g.strip() for g in (m.group(4) or '').split(';'))):
        names, typ = group.rsplit(':', 1)
        names = names.strip()
        mode = ''
        g = re.match(r'(const|var|out)\s+(.*)', names, re.I)
        if g:
            mode, names = g.group(1).lower(), g.group(2)
        for n in names.split(','):
            params.append(Param(n.strip(), mode, typ.strip()))
    return m.group(2), params, m.group(6)


def eval_cond(text):
    """A condition of the import units on a compiler like Delphi 13.2, and the guard it asks of others."""
    t = text.strip()
    m = re.match(r'CompilerVersion\s*(>=|>|<)\s*(\d+)', t)
    if m:
        op, v = m.group(1), int(m.group(2))
        if op == '<':
            return False, None
        return True, f'LIB_CV{v if op == ">=" else v + 1}'
    m = re.match(r'Declared\s*\(\s*(\w+)\s*\)', t, re.I)
    if m:
        return True, None  # what is missing elsewhere is measured with matrix.py, see the tables
    raise ValueError('unknown condition ' + text)


def routines(unit, kinds=('AddDelphiFunction',)):
    text = open(os.path.join(ROOT, unit), 'rb').read().decode('latin1')
    text = re.sub(r'\(\*.*?\*\)', '', text, flags=re.S)
    stack = []
    out = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith('//'):
            continue
        d = re.match(r'\{\$(IF|IFDEF|IFNDEF|ELSE|IFEND|ENDIF)\b\s*(.*?)\}', s, re.I)
        if d:
            k, arg = d.group(1).upper(), d.group(2)
            if k == 'IF':
                stack.append(list(eval_cond(arg)))
            elif k == 'IFDEF':
                w = arg.split()[0]
                stack.append([w in ('UNICODE', 'MSWINDOWS'), 'UNICODE' if w == 'UNICODE' else None])
            elif k == 'IFNDEF':
                stack.append([False, None])
            elif k == 'ELSE':
                stack[-1][0] = not stack[-1][0]
                stack[-1][1] = None
            else:
                stack.pop()
            continue
        if not all(x[0] for x in stack):
            continue
        for kind in kinds:
            # an overload may name what the run time binds it by: ...').ImportName := 'X';
            m = re.search(kind + r"\(\s*'(.*)'\s*\)(?:\.ImportName\s*:=\s*'\w+')?\s*;", s, re.I)
            if m:
                name, params, ret = parse_sig(m.group(1))
                out.append(Routine(name, params, ret, [x[1] for x in stack if x[1]]))
    return out


def runtime_targets(unit):
    """script name -> the name behind the @ in a uPSR_*.pas."""
    text = open(os.path.join(ROOT, unit), 'rb').read().decode('latin1')
    res = {}
    for m in re.finditer(r"(?m)^\s*(?!//)\s*\w+\.RegisterDelphiFunction\(\s*@(\w+)\s*,\s*'(\w+)'", text):
        res[m.group(2).upper()] = m.group(1)
    return res


REPORT = {
    'integer': 'RI', 'longint': 'RI', 'cardinal': 'RI', 'longword': 'RI', 'word': 'RI', 'byte': 'RI', 'shortint': 'RI',
    'smallint': 'RI', 'int64': 'RI', 'nativeuint': 'RU', 'thandle': 'RU', 'uint64': 'RU', 'hmodule': 'RU', 'hresult': 'RI',
    'extended': 'RF', 'double': 'RF', 'single': 'RF', 'currency': 'RF', 'tdatetime': 'RF', 'tdate': 'RF', 'ttime': 'RF',
    'comp': 'RF', 'string': 'RS', 'tfilename': 'RS', 'pchar': 'RS', 'pansichar': 'RS', 'ansistring': 'RA',
    'widestring': 'RW', 'boolean': 'RB', 'char': 'RC',
}
ENUMS = {'tfilenamecasematch', 'tfloatformat', 'tlocaleoptions', 'tpaymenttime', 'tfloatvalue', 'tmbcsbytetype'}
RECORDS = {
    'ttimestamp': ['Time', 'Date'],
    'tsystemtime': ['wYear', 'wMonth', 'wDayOfWeek', 'wDay', 'wHour', 'wMinute', 'wSecond', 'wMilliseconds'],
}
ZERO = {'string': "''", 'tfilename': "''", 'ansistring': "''", 'widestring': "''", 'boolean': 'False', 'char': "' '", 'pchar': "''"}
FLOATS = {'extended', 'double', 'single', 'currency', 'tdatetime', 'tdate', 'ttime', 'comp'}


def report(typ, var):
    t = typ.lower()
    if t in RECORDS:
        return ' '.join(f'RI({var}.{f});' for f in RECORDS[t])
    if t in ENUMS:
        return f'RI(Ord({var}));'
    if t not in REPORT:
        raise ValueError('no report for ' + typ)
    return f'{REPORT[t]}({var});'


def zero(typ):
    t = typ.lower()
    if t in ZERO:
        return ZERO[t]
    if t in REPORT:
        return '0'
    return None


FS_DECL = """procedure InitFS(var f: TFormatSettings);
var i: Integer;
begin
  f.CurrencyString := 'EUR'; f.CurrencyFormat := 3; f.NegCurrFormat := 8; f.CurrencyDecimals := 3;
  f.ThousandSeparator := '.'; f.DecimalSeparator := ',';
  f.DateSeparator := '.'; f.TimeSeparator := '-'; f.ListSeparator := ';';
  f.ShortDateFormat := 'dd/mm/yyyy'; f.LongDateFormat := 'dddd d mmmm yyyy';
  f.TimeAMString := 'vm'; f.TimePMString := 'nm'; f.ShortTimeFormat := 'hh:nn'; f.LongTimeFormat := 'hh:nn:ss';
  f.TwoDigitYearCenturyWindow := 30;
  for i := 1 to 12 do begin f.ShortMonthNames[i] := 'M' + IntToStr(i); f.LongMonthNames[i] := 'Month' + IntToStr(i); end;
  for i := 1 to 7 do begin f.ShortDayNames[i] := 'D' + IntToStr(i); f.LongDayNames[i] := 'Day' + IntToStr(i); end;
end;
"""
SG_DECL = """function Sg(i: Integer): Integer;
begin
  if i < 0 then Result := -1 else if i > 0 then Result := 1 else Result := 0;
end;
"""


def set_arg(p, var, value):
    """The statements that give a parameter's variable this row's value; None, none."""
    if value is None:
        return ''
    if isinstance(value, (list, tuple)):
        st = [f'SetLength({var}, {len(value)});']
        st.extend(f'{var}[{i}] := {v};' for i, v in enumerate(value))
        return ' '.join(st)
    if p.typ.lower() == 'tformatsettings':
        return f'InitFS({var});'
    return f'{var} := {value};'


def var_type(p):
    t = p.typ
    low = t.lower()
    if low == 'array of extended':
        return 'TLibFloats'
    return t


def test(r, rows, name=None, guard=None, known=None, wrap=True, fmt=False, pre='', post='', after='', sign=False, vars_if_true=False):
    """The N test of routine r. rows: tuples of Pascal texts in the order of r.params; a list is an open array,
    the text of an 'array of const' parameter is written into the call. after: statements behind each call.
    sign: the result counts only by its sign, as the result of a locale's comparison.
    vars_if_true: the var parameters count only where the result is True: the RTL leaves garbage in them otherwise."""
    name = name or r.name
    decl = []
    for i, p in enumerate(r.params):
        if p.typ.lower() != 'array of const':
            decl.append(f'p{i}: {var_type(p)};')
    if r.ret:
        decl.append(f'res: {r.ret};')
    lines = []
    if fmt:
        lines.append('LibFmtOn;')
    if pre:
        lines.append(pre)
    for row in rows:
        if len(row) != len(r.params):
            raise ValueError(f'{r.name}: {len(r.params)} parameters, row {row}')
        args = []
        sets = []
        for i, (p, v) in enumerate(zip(r.params, row)):
            if p.typ.lower() == 'array of const':
                args.append(v)
            else:
                args.append(f'p{i}')
                if v is not None:
                    sets.append(set_arg(p, f'p{i}', v))
        call = r.name + ('(' + ', '.join(args) + ')' if args else '')
        rep = []
        if r.ret:
            rep.append('RI(Sg(res));' if sign else report(r.ret, 'res'))
            call = 'res := ' + call
        for i, p in enumerate(r.params):
            if p.mode in ('var', 'out'):
                rep.append(('if res then ' if vars_if_true else '') + report(p.typ, f'p{i}'))
        if after:
            rep.append(after)
        if sets:
            lines.append(' '.join(sets))
        if wrap:
            lines.append(f"try {call}; {' '.join(rep)} except RN('exc'); end;")
        else:
            lines.append(f"{call}; {' '.join(rep)}")
    if post:
        lines.append(post)
    if fmt:
        lines.append('LibFmtOff;')
    conds = [c for c in r.conds if c]
    g = conds + ([guard] if isinstance(guard, str) else list(guard or []))
    text = ''
    if sign:
        text += SG_DECL
    if any(p.typ.lower() == 'tformatsettings' for p in r.params):
        text += FS_DECL
    if decl:
        text += 'var ' + ' '.join(decl)
    return N(name, '\n'.join(lines), text, guard=g or None, known=known)


def samples(params, choose, extra=()):
    """Rows from lists of values per parameter: the i-th row takes the i-th value of each list, wrapping, as many rows as
    the longest list has, so that each value is seen and the combinations vary. Parameters that share a list see it
    shifted against each other, and one row more has them equal. extra rows are added as they are."""
    lists = [choose(p) for p in params]
    shift = []
    for j, x in enumerate(lists):
        shift.append(sum(1 for y in lists[:j] if y is x))
    n = max([len(x) for x in lists] or [1])
    rows = [tuple(x[(i + k) % len(x)] for x, k in zip(lists, shift)) for i in range(n)]
    if any(shift):
        rows.append(tuple(x[0] for x in lists))
    seen = []
    for row in rows + list(extra):
        if row not in seen:
            seen.append(row)
    return seen


def unique_names(rs):
    """Test names for routines; the names a library declares more than once are told apart by their parameters."""
    count = {}
    for r in rs:
        count[r.name] = count.get(r.name, 0) + 1
    seen = {}
    out = []
    for r in rs:
        key = (r.name, tuple(p.typ.lower() for p in r.params))
        if key in seen:
            continue  # the same declaration again
        seen[key] = 1
        n = r.name
        if count[r.name] > 1:
            n += '(' + ','.join(p.typ for p in r.params) + ')'
        out.append((n, r))
    return out


def finish(section, tests):
    """What libs_survey.py measured, for a table's TESTS: where a test fails it is known, with the reason; where it would
    take others with it, it is left out. A failure that holds everywhere needs no define."""
    import libs_known
    from libs_survey import CONFIGS, group_name
    for t in tests:
        tid = f'{section}.{t.name}'
        fails = libs_known.FAILS.get(tid)
        skips = libs_known.SKIPS.get(tid)
        if skips:
            g = [] if t.guard is None else ([t.guard] if isinstance(t.guard, str) else list(t.guard))
            t.guard = g + ['!' + group_name(sorted(skips))]
        if not fails:
            if 'LIB_HEAPWRITE' not in str(t.guard):  # that one nobody measures: it ruins what runs behind it
                t.known = None  # measured: it passes wherever it runs
            continue
        t.known = t.known or libs_known.REASON.get(tid, 'UNCLASSIFIED')
        ran = [c for c in CONFIGS if c not in (skips or ())]
        if not all(c in fails for c in ran):
            t.known_if = group_name(fails)
    return tests


if __name__ == '__main__':
    n, ps, ret = parse_sig("function X(const a, b: Integer; var c: string{ = ''}; D: array of const): Boolean; platform;")
    assert n == 'X' and ret == 'Boolean' and [p.name for p in ps] == ['a', 'b', 'c', 'D']
    assert ps[0].mode == 'const' and ps[2].mode == 'var' and ps[2].typ == 'string' and ps[3].is_array
    assert parse_sig('procedure Y;')[1] == [] and parse_sig('procedure Y;')[2] is None
    m = {r.name: r for r in routines('uPSC_Math.pas')}
    assert m['ArcCos'].ret == 'Extended' and 'LIB_CV23' in m['DegNormalize'].conds
    assert m['Mean'].params[0].typ == 'array of Extended', m['Mean']  # the branch of a new compiler
    s = {r.name: r for r in routines('uPSC_SysUtils.pas')}
    assert 'LIB_CV28' in s['UpperCaseS'].conds and 'FloatToStr' not in s  # commented out
    assert samples([Param('a', '', 'x'), Param('b', '', 'y')], lambda p: ['1', '2', '3'] if p.name == 'a' else ['z']) == \
        [('1', 'z'), ('2', 'z'), ('3', 'z')]
    both = ['1', '2']
    assert samples([Param('a', '', 'x'), Param('b', '', 'x')], lambda p: both) == [('1', '2'), ('2', '1'), ('1', '1')]
    dups = [n for n, _ in unique_names(routines('uPSC_SysUtils.pas')) if n.startswith('TryStrToFloat(')]
    assert len(dups) == 3, dups
    t = test(m['Tan'], [('0.5',)])
    assert 'res := Tan(p0)' in t.body and 'p0: Extended' in t.decl and 'RF(res)' in t.body
    print('libsig ok,', len(m), 'Math,', len(s), 'SysUtils')
