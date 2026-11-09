"""uPSC_dateutils, uPSR_dateutils: every routine, constant and type against Delphi, on fixed moments."""
from megagen import N
from libsig import finish, members, routines, samples, test, unique_names

SECTION = 'libs_dateutils'
COMP = 'CompLibsT'
EXEC = 'ExecLibsT'

ROUTINES = routines('uPSC_dateutils.pas')

# 29 Feb 2024 noon, the epoch, 1 Jan 2000 18:00, before the epoch, the end of a year, an hour of a day
MOMENTS = ['45351.5', '0', '36526.75', '-1.5', '45657.75', '0.25', '2958465.5']
WORDS = {
    'year': ['2024', '2023', '1', '9999', '0', '10000'], 'ayear': ['2024', '2023', '1', '9999', '0', '10000'],
    'month': ['2', '12', '1', '13', '0'], 'amonth': ['2', '12', '1', '13', '0'],
    'day': ['29', '31', '1', '32', '0'], 'aday': ['29', '31', '1', '32', '0'],
    'hour': ['12', '23', '0', '24'], 'ahour': ['12', '23', '0', '24'],
    'min': ['30', '59', '0', '60'], 'aminute': ['30', '59', '0', '60'],
    'sec': ['30', '59', '0', '60'], 'asecond': ['30', '59', '0', '60'],
    'msec': ['500', '999', '0', '1000'], 'amillisecond': ['500', '999', '0', '1000'],
    'adayofyear': ['60', '366', '1', '367', '0'], 'aweekofyear': ['9', '52', '1', '54', '0'],
    'adayofweek': ['4', '7', '1', '8', '0'], 'aweekofmonth': ['2', '5', '1', '6', '0'], 'anthdayofweek': ['2', '5', '1', '6', '0'],
}
DATE_TEXT = ["'2024-02-29'", "''", "'x'", "'2023-02-29'", "'2024-02-29 12:30:15'", "'12:30'", "'12:30:15'", "'25:00'", "'1'"]
FMT = ["'yyyy-mm-dd hh:nn:ss.zzz'", "''", "'c'", "'ddddd'", "'dddddd'", "'t'", "'tt'", "'am/pm h'", "'dddd mmmm d'", "'''x''yy'", "'ampm'"]
INTS = ['1', '-1', '0', '12', '1000', '100000']
BIGS = ['1', '-1', '0', '100000', '9000000000']
UNIX = ['0', '86400', '-86400', '1709208000', '253402300799']
JULIAN = ['2460000.5', '0', '60000.25', '-1', '5373484.5']
NOW = {'Date', 'Time', 'Now', 'CurrentYear', 'Today', 'Yesterday', 'Tomorrow', 'GetTime'}
CUSTOM = NOW | {'DateTimeToFileDate', 'FileDateToDateTime', 'MSecsToTimeStamp', 'TimeStampToDateTime', 'TimeStampToMSecs',
                'SystemTimeToDateTime', 'TrySystemTimeToDateTime', 'DateTimeToUnix', 'UnixToDateTime', 'ISO8601ToDate', 'TryISO8601ToDate', 'DateToISO8601',
                'IsToday'}


def choose_for(r):
    def choose(p):
        n = p.name.lower()
        t = p.typ.lower()
        b = getattr(p, 'base', t).lower()
        if t == 'tsystemtime':
            return [None]
        if b == 'enum':
            return members(p.typ)[:3]
        if b.startswith('set of '):
            return ['[]'] + ['[' + x + ']' for x in members(p.typ)[:2]]
        if p.mode == 'out' or (p.mode == 'var' and r.name.startswith(('Decode', 'Try'))):
            return ["' '"] if t == 'char' else ['0']
        if t in ('tdatetime', 'tdate', 'ttime', 'double') and not (r.name.endswith('JulianDateToDateTime')):
            return MOMENTS
        if t == 'double':
            return JULIAN
        if t == 'extended':
            return ['45351.5', '0', '1E20', '-1E20']
        if t == 'word':
            if n in WORDS:
                return WORDS[n]
            raise ValueError(f'{r.name}: no values for {p.name}')
        if t == 'integer':
            return INTS
        if t == 'int64':
            return BIGS
        if t == 'longint':
            return ['0', '1']
        if t == 'boolean':
            return ['True', 'False']
        if t == 'tformatsettings':
            return ['fs']
        if t == 'string':
            if n in ('fmt', 'format'):
                return FMT
            return DATE_TEXT
        raise ValueError(f'{r.name}: no values for {p.name}: {p.typ}')
    return choose


TESTS = []
for name, r in unique_names(ROUTINES):
    if r.name in CUSTOM:
        continue
    rows = samples(r.params, choose_for(r))
    TESTS.append(test(r, rows, name='f.' + name, fmt=True))


def C(name, body, decl='', **kw):
    TESTS.append(N('f.' + name, body, decl, **kw))


# the clock: that they answer and that the answers fit each other
C('Now', 'd := Now; RB(d > 40000);', 'var d: TDateTime;')
C('Date', 'd := Date; RB(d > 40000); RB(d = Int(d));', 'var d: TDateTime;')
C('Time', 'd := Time; RB((d >= 0) and (d < 1));', 'var d: TDateTime;')
C('Today', 'd := Today; RB(d > 40000); RB(d = Int(d));', 'var d: TDateTime;')
C('Yesterday', 'RB(Yesterday < Today);')
C('Tomorrow', 'RB(Tomorrow > Today);')
C('CurrentYear', 'RB(CurrentYear >= 2024);')
C('IsToday', 'RB(IsToday(Now)); RB(IsToday(0));')
# the local time zone must not show: only the UTC forms are compared
# the forms of one parameter count in UTC everywhere; the second parameter came after Delphi 2009
C('DateTimeToUnix', 'd := 45351.5; RI(DateTimeToUnix(d)); d := 0; RI(DateTimeToUnix(d)); d := 25569; RI(DateTimeToUnix(d)); d := -1.5; RI(DateTimeToUnix(d));', 'var d: TDateTime;')
C('DateTimeToUnix(UTC)', 'd := 45351.5; RI(DateTimeToUnix(d, True)); RB(DateTimeToUnix(d, False) <> 0);', 'var d: TDateTime;', guard='LIB_UTCARG')
C('UnixToDateTime', 'i := 0; RF(UnixToDateTime(i)); i := 86400; RF(UnixToDateTime(i)); i := -86400; RF(UnixToDateTime(i)); i := 1709208000; RF(UnixToDateTime(i)); i := -3000000000; RF(UnixToDateTime(i)); i := -2209161600; RF(UnixToDateTime(i));', 'var i: Int64;')
C('UnixToDateTime(UTC)', 'i := -86400; RF(UnixToDateTime(i, True)); i := 1709208000; RF(UnixToDateTime(i, True)); i := 1709208000; RB(UnixToDateTime(i, False) > 0);', 'var i: Int64;', guard='LIB_UTCARG')
C('DateToISO8601', 'd := 45351.5; RS(DateToISO8601(d, True)); d := 0; RS(DateToISO8601(d, True)); d := 45351.5; RB(Length(DateToISO8601(d, False)) > 0);', 'var d: TDateTime;', guard='LIB_CV24')
C('ISO8601ToDate', "try RF(ISO8601ToDate('2024-02-29T12:00:00.000Z', True)); RF(ISO8601ToDate('2000-01-01T00:00:00Z', True)); except RN('exc'); end; try RF(ISO8601ToDate('x', True)); except RN('exc'); end; RB(ISO8601ToDate('2024-02-29T12:00:00.000Z', False) > 0);", guard='LIB_CV24')
C('TryISO8601ToDate', "RB(TryISO8601ToDate('2024-02-29T12:00:00.000Z', d, True)); RF(d); RB(TryISO8601ToDate('x', d, True));", 'var d: TDateTime;', guard='LIB_CV24')
C('DateTimeToFileDate', 'd := 45351.5; RI(DateTimeToFileDate(d)); d := EncodeDate(1980, 1, 1); RI(DateTimeToFileDate(d)); d := 0; RI(DateTimeToFileDate(d));', 'var d: TDateTime;')
C('FileDateToDateTime', 'i := 1482293248; RF(FileDateToDateTime(i)); i := 0; try RF(FileDateToDateTime(i)); except RN(\'exc\'); end;', 'var i: LongInt;')
C('MSecsToTimeStamp', 't := MSecsToTimeStamp(86400000); RI(t.Time); RI(t.Date); t := MSecsToTimeStamp(1); RI(t.Time); RI(t.Date); try t := MSecsToTimeStamp(0); RI(t.Date); except RN(\'exc\'); end;', 'var t: TTimeStamp;')
C('TimeStampToDateTime', 't.Date := 693596; t.Time := 43200000; RF(TimeStampToDateTime(t)); t.Date := 739000; t.Time := 0; RF(TimeStampToDateTime(t)); t.Date := 0; try RF(TimeStampToDateTime(t)); except RN(\'exc\'); end;', 'var t: TTimeStamp;')
# on Win32 a Comp result stays on the FPU stack behind the script's back, and ruins what follows
TSM = 't.Date := 1; t.Time := 5; RF(TimeStampToMSecs(t)); t.Date := 0; t.Time := 0; try RF(TimeStampToMSecs(t)); except RN(\'exc\'); end;'
C('TimeStampToMSecs', TSM, 'var t: TTimeStamp;')
C('SystemTimeToDateTime', 'st.wYear := 2024; st.wMonth := 2; st.wDay := 29; st.wHour := 12; st.wMinute := 30; st.wSecond := 15; st.wMilliseconds := 500; st.wDayOfWeek := 0; RF(SystemTimeToDateTime(st)); st.wMonth := 13; try RF(SystemTimeToDateTime(st)); except RN(\'exc\'); end;', 'var st: TSystemTime;', guard='MSWINDOWS')
C('TrySystemTimeToDateTime', 'st.wYear := 2024; st.wMonth := 2; st.wDay := 29; st.wHour := 12; st.wMinute := 30; st.wSecond := 15; st.wMilliseconds := 500; st.wDayOfWeek := 0; RB(TrySystemTimeToDateTime(st, d)); RF(d); st.wMonth := 13; RB(TrySystemTimeToDateTime(st, d));', 'var st: TSystemTime; d: TDateTime;', guard=['MSWINDOWS', 'LIB_CV28'])

for c in ['HoursPerDay', 'MinsPerHour', 'SecsPerMin', 'MSecsPerSec', 'MinsPerDay', 'SecsPerDay', 'DateDelta', 'UnixDateDelta', 'DaysPerWeek', 'WeeksPerFortnight',
          'MonthsPerYear', 'YearsPerDecade', 'YearsPerCentury', 'YearsPerMillennium', 'DayMonday', 'DayTuesday', 'DayWednesday', 'DayThursday', 'DayFriday',
          'DaySaturday', 'DaySunday', 'RecodeLeaveFieldAsIs']:
    TESTS.append(N('c.' + c, f'RI({c});'))
for c in ['SecsPerHour', 'MSecsPerDay', 'MonthJanuary', 'MonthFebruary', 'MonthMarch', 'MonthApril', 'MonthMay', 'MonthJune', 'MonthJuly', 'MonthAugust', 'MonthSeptember',
          'MonthOctober', 'MonthNovember', 'MonthDecember']:
    TESTS.append(N('c.' + c, f'RI({c});', guard='LIB_CV28'))
for c in ['MinDateTime', 'MaxDateTime', 'OneHour', 'OneMinute', 'OneSecond', 'OneMillisecond', 'ApproxDaysPerMonth', 'ApproxDaysPerYear']:
    TESTS.append(N('c.' + c, f'RF({c});'))
for c in ['EpochAsJulianDate', 'EpochAsUnixDate']:
    TESTS.append(N('c.' + c, f'RF({c});', guard='LIB_CV28'))

# the Win64 RTL's Val is a unit in the last place off where the compiler is not, and the script compiler uses Val
TESTS.append(N('lit.float literal', 'x := 45657.999988425925; y := 45657; RF(x - y);', 'var x, y: Double;'))
TESTS.append(N('t.Comp', 'c := 5; RF(c); c := -7; RF(c);', 'var c: Comp;'))
TESTS.append(N('t.TLocalTimeType', 'a := lttInvalid; RI(Ord(a)); a := lttStandard; RI(Ord(a)); a := lttDaylight; RI(Ord(a)); a := lttAmbiguous; RI(Ord(a));', 'var a: TLocalTimeType;', guard='LIB_CV28'))
TESTS.append(N('t.TEraInfo', "e.EraName := 'x'; e.EraOffset := 2; e.EraStart := 1.5; e.EraEnd := 2.5; RS(e.EraName); RI(e.EraOffset); RF(e.EraStart); RF(e.EraEnd);", 'var e: TEraInfo;', guard='LIB_CV28'))
TESTS.append(N('t.TDateTime', 'd := 1.5; RF(d); d := d + 1; RF(d);', 'var d: TDateTime;'))
TESTS.append(N('t.TDate', 'd := 1.5; RF(d);', 'var d: TDate;', guard='LIB_CV28'))
TESTS.append(N('t.TTime', 'd := 0.5; RF(d);', 'var d: TTime;', guard='LIB_CV28'))
TESTS.append(N('t.TTimeStamp', 'd.Time := 1; d.Date := 2; RI(d.Time); RI(d.Date);', 'var d: TTimeStamp;'))
TESTS.append(N('t.TSystemTime', 'd.wYear := 1; d.wMonth := 2; d.wDayOfWeek := 3; d.wDay := 4; d.wHour := 5; d.wMinute := 6; d.wSecond := 7; d.wMilliseconds := 8; RI(d.wYear); RI(d.wMonth); RI(d.wDayOfWeek); RI(d.wDay); RI(d.wHour); RI(d.wMinute); RI(d.wSecond); RI(d.wMilliseconds);', 'var d: TSystemTime;'))

TESTS = finish(SECTION, TESTS)
