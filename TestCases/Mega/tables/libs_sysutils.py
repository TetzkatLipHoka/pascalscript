"""uPSC_SysUtils, uPSR_SysUtils: every routine, constant and type against Delphi."""
from megagen import N
from libsig import finish, members, report, routines, samples, test, unique_names

SECTION = 'libs_sysutils'
COMP = 'CompLibsT'
EXEC = 'ExecLibsT'

ROUTINES = routines('uPSC_SysUtils.pas')

TEXT = ["'abc'", "''", "'Hello World'", "' x '", "'ABC'", "'it''s'"]
PATH = ["'C:\\dir\\file.txt'", "'file.tar.gz'", "''", "'\\\\srv\\share\\a.b'", "'C:\\'", "'dir\\'", "'.hidden'"]
NUM = ["'1.5'", "''", "'x'", "'-2.25e2'", "'1,5'", "' 3 '", "'INF'", "'NAN'", "'1e400'"]
INTS = ["'12'", "''", "'x'", "'-5'", "'$FF'", "'2147483648'", "' 7'", "'0x10'", "'9223372036854775807'", "'9223372036854775808'"]
UINTS = ["'12'", "''", "'-1'", "'4294967295'", "'4294967296'", "'18446744073709551615'", "'18446744073709551616'", "'x'"]
BOOLS = ["'True'", "'False'", "'1'", "'0'", "''", "'x'", "'-1'"]
FORMATS = [
    ("'%d %s'", "[1, 'a']"), ("'%5.2f'", '[1.5]'), ("'%x'", '[255]'), ("'%s'", '[]'), ("'%d'", "['x']"), ("''", '[]'), ("'%%'", '[]'),
    ("'%e'", '[1.5]'), ("'%g'", '[1.5]'), ("'%n'", '[1234.5]'), ("'%m'", '[1.5]'), ("'%u'", '[-1]'), ("'%-5s|'", "['a']"),
    ("'%*d'", '[3, 5]'), ("'%1:s %0:s'", "['a', 'b']"), ("'%s %s'", "['a', True]"), ("'%d'", '[9223372036854775807]'),
    ("'%s'", "['']"), ("'%.3s'", "['abcdef']"), ("'%08.3f'", '[-1.5]'), ("'%z'", '[1]'),
]

BY_ROUTINE = {
    'StrToBool': {'S': BOOLS}, 'StrToBoolDef': {'S': BOOLS, 'Default': ['True', 'False']}, 'TryStrToBool': {'S': BOOLS},
    'BoolToStr': {'B': ['True', 'False', 'True', 'False'], 'UseBoolStrs': ['False', 'False', 'True', 'True']},
    'FloatToCurr': {'Value': ['1.5', '0', '-1.25', '1E20', '922337203685477']},
    'TryFloatToCurr': {'Value': ['1.5', '0', '-1.25', '1E20', '922337203685477']},
    'FloatToStrF': {'Value': ['1234.5678', '0', '-0.5', '1E20', '1.5'], 'Format': ['ffGeneral', 'ffExponent', 'ffFixed', 'ffNumber', 'ffCurrency'],
                    'Precision': ['15', '5', '0', '18', '1'], 'Digits': ['2', '0', '4', '18', '-1']},
    'FloatToStrFS': {'Value': ['1234.5678', '0', '-0.5', '1E20', '1.5'], 'Format': ['ffGeneral', 'ffExponent', 'ffFixed', 'ffNumber', 'ffCurrency'],
                     'Precision': ['15', '5', '0', '18', '1'], 'Digits': ['2', '0', '4', '18', '-1']},
    'CurrToStrF': {'Value': ['1234.5678', '0', '-0.5', '922337203685477.5807', '1.5'],
                   'Format': ['ffGeneral', 'ffExponent', 'ffFixed', 'ffNumber', 'ffCurrency'], 'Digits': ['2', '0', '4', '18', '-1']},
    'CurrToStrFS': {'Value': ['1234.5678', '0', '-0.5', '922337203685477.5807', '1.5'],
                    'Format': ['ffGeneral', 'ffExponent', 'ffFixed', 'ffNumber', 'ffCurrency'], 'Digits': ['2', '0', '4', '18', '-1']},
    'FormatFloat': {'Format': ["'0.00'", "'#,##0.0'", "''", "'0.###E+00'", "'\"x\"0'", "'0;(0);zero'"], 'Value': ['1234.5', '0', '-1.5']},
    'FormatFloatS': {'Format': ["'0.00'", "'#,##0.0'", "''", "'0.###E+00'", "'\"x\"0'", "'0;(0);zero'"], 'Value': ['1234.5', '0', '-1.5']},
    'FormatCurr': {'Format': ["'0.00'", "'#,##0.0'", "''", "'0.###E+00'", "'\"x\"0'", "'0;(0);zero'"], 'Value': ['1234.5', '0', '-1.5']},
    'FormatCurrS': {'Format': ["'0.00'", "'#,##0.0'", "''", "'0.###E+00'", "'\"x\"0'", "'0;(0);zero'"], 'Value': ['1234.5', '0', '-1.5']},
    'IntToHexD': {'Value': ['255', '0', '-1', '2147483647'], 'Digits': ['4', '0', '8', '16']},
    'Int64ToHexD': {'Value': ['255', '0', '-1', '9223372036854775807'], 'Digits': ['4', '0', '8', '16']},
    'UInt64ToHexD': {'Value': ['255', '0', '18446744073709551615', '9223372036854775807'], 'Digits': ['4', '0', '8', '16']},
    'ShortIntToHex': {'Value': ['1', '0', '-1', '127', '-128']}, 'ByteToHex': {'Value': ['1', '0', '255']},
    'SmallIntToHex': {'Value': ['1', '0', '-1', '32767', '-32768']}, 'WordToHex': {'Value': ['1', '0', '65535']},
    'IntToHex': {'Value': ['1', '0', '-1', '2147483647', '-2147483648']}, 'CardinalToHex': {'Value': ['1', '0', '4294967295']},
    'Int64ToHex': {'Value': ['1', '0', '-1', '9223372036854775807']}, 'UInt64ToHex': {'Value': ['1', '0', '18446744073709551615']},
    'IsValidIdent': {'Ident': ["'abc'", "''", "'1a'", "'a.b'", "'_x'", "'a b'"], 'AllowDots': ['False', 'True']},
    'StringReplace': {'S': ["'aXbxc'", "'aXbxc'", "'aXbxc'", "'aXbxc'", "''", "'abc'"], 'OldPattern': ["'X'", "'X'", "'X'", "'X'", "'a'", "''"],
                      'NewPattern': ["'-'", "'-'", "'-'", "''", "'b'", "'x'"],
                      'Flags': ['[]', '[rfReplaceAll]', '[rfIgnoreCase]', '[rfReplaceAll, rfIgnoreCase]', '[]', '[rfReplaceAll]']},
    'AnsiQuotedStr': {'Quote': ["''''", "'\"'"]}, 'AnsiDequotedStr': {'S': ["'''a''''b'''", "''", "'abc'", "'\"x\"'"], 'AQuote': ["''''", "'\"'"]},
    'LastDelimiter': {'Delimiters': ["'.\\'", "''", "'x'"], 'S': ["'a.b\\c'", "''", "'abc'"]},
    'IsPathDelimiter': {'S': ["'a\\b'", "'a\\b'", "''", "'a'", "'a\\b'"], 'Index': ['2', '1', '1', '5', '0']},
    'IsDelimiter': {'Delimiters': ["'.,'", "'.,'", "''", "'x'"], 'S': ["'a.b'", "'a.b'", "'abc'", "''"], 'Index': ['2', '1', '1', '1']},
    'ByteToCharLen': {'S': TEXT, 'MaxLen': ['1', '2', '3', '0', '100', '-1']}, 'CharToByteLen': {'S': TEXT, 'MaxLen': ['1', '2', '3', '0', '100', '-1']},
    'ByteToCharIndex': {'S': TEXT, 'Index': ['1', '2', '3', '0', '100', '-1']}, 'CharToByteIndex': {'S': TEXT, 'Index': ['1', '2', '3', '0', '100', '-1']},
    'CharLength': {'S': ["'abc'", "'a'"], 'Index': ['1', '2']}, 'NextCharIndex': {'S': ["'abc'", "'a'"], 'Index': ['1', '2']},
    'ChangeFileExt': {'FileName': PATH, 'Extension': ["'.bak'", "''", "'x'"]}, 'ExtractRelativePath': {
        'BaseName': ["'C:\\a\\b\\'", "'C:\\a\\'", "''", "'D:\\x\\'", "'C:\\a\\b\\c.txt'"],
        'DestName': ["'C:\\a\\c\\d.txt'", "'C:\\a\\d.txt'", "'C:\\e.txt'", "'C:\\f.txt'", "'C:\\a\\b\\g.txt'"]},
    'ChangeFilePath': {'FileName': PATH, 'Path': ["'D:\\x'", "''", "'D:\\x\\'"]},
    'ExpandFileName': {'FileName': ["'C:\\a\\..\\b.txt'", "'C:\\x\\.\\y'", "'C:\\'"]},
    'ExpandFileNameCase': {'FileName': ["'C:\\nonexistent_megalib\\..\\nonexistent_megalib.txt'"], 'MatchFound': ['mkNone']},
    'ExpandUNCFileName': {'FileName': ["'C:\\a\\..\\b.txt'"]},
    'CheckWin32Version': {'AMajor': ['5', '99'], 'AMinor': ['0', '0']},
    'TextToExtended': {'S': NUM}, 'TextToExtendedS': {'S': NUM}, 'TextToDouble': {'S': NUM}, 'TextToDoubleS': {'S': NUM},
    'TextToCurrency': {'S': NUM}, 'TextToCurrencyS': {'S': NUM},
    'StrToFloatS': {'S': NUM}, 'StrToFloatDef': {'S': NUM, 'Default': ['0.5', '-1']}, 'StrToFloatDefS': {'S': NUM, 'Default': ['0.5', '-1']},
    'TryStrToFloat': {'S': NUM}, 'TryStrToFloatS': {'S': NUM}, 'StrToCurr': {'S': NUM}, 'StrToCurrS': {'S': NUM},
    'StrToCurrDef': {'S': NUM, 'Default': ['0.5', '-1']}, 'StrToCurrDefS': {'S': NUM, 'Default': ['0.5', '-1']},
    'TryStrToCurr': {'S': NUM}, 'TryStrToCurrS': {'S': NUM},
    'TryStrToInt': {'S': INTS}, 'TryStrToInt64': {'S': INTS},
    'StrToUInt': {'S': UINTS}, 'StrToUIntDef': {'S': UINTS, 'Default': ['7', '0']}, 'TryStrToUInt': {'S': UINTS},
    'StrToUInt64Def': {'S': UINTS, 'Default': ['7', '0']}, 'TryStrToUInt64': {'S': UINTS},
    'CurrToStr': {'Value': ['1.5', '0', '-1234.5678', '922337203685477.5807']}, 'CurrToStrS': {'Value': ['1.5', '0', '-1234.5678', '922337203685477.5807']},
    'FloatToStrS': {'Value': ['1.5', '0', '-1234.5678', '1E300', '1E-300']},
    'UpperCaseS': {'LocaleOptions': ['loInvariantLocale', 'loUserLocale']}, 'LowerCaseS': {'LocaleOptions': ['loInvariantLocale', 'loUserLocale']},
    'CompareStrS': {'LocaleOptions': ['loInvariantLocale', 'loUserLocale']}, 'SameStrS': {'LocaleOptions': ['loInvariantLocale', 'loUserLocale']},
    'CompareTextS': {'LocaleOptions': ['loInvariantLocale', 'loUserLocale']}, 'SameTextS': {'LocaleOptions': ['loInvariantLocale', 'loUserLocale']},
    'FileExists': {'FileName': ["'C:\\nonexistent_megalib.txt'", "''"], 'FollowLink': ['True', 'False']},
    'DirectoryExists': {'Directory': ["'C:\\nonexistent_megalib'", "''", "'C:\\'"], 'FollowLink': ['True', 'False']},
    'FileAge': {'FileName': ["'C:\\nonexistent_megalib.txt'", "''"]},
    'FileIsReadOnly': {'FileName': ["'C:\\nonexistent_megalib.txt'"]},
    'FileGetAttr': {'FileName': ["'C:\\nonexistent_megalib.txt'"], 'FollowLink': ['True', 'False']},
    'FileOpen': {'FileName': ["'C:\\nonexistent_megalib.txt'"], 'Mode': ['0']},
    'IsAssembly': {'FileName': ["'C:\\nonexistent_megalib.dll'"]},
    'IsRelativePath': {'Path': PATH},
    'AnsiCompareFileName': {'S1': PATH, 'S2': PATH}, 'SameFileName': {'S1': PATH, 'S2': PATH},
    'AnsiLowerCaseFileName': {'S': PATH}, 'AnsiUpperCaseFileName': {'S': PATH},
    'ExtractFilePath': {'FileName': PATH}, 'ExtractFileDir': {'FileName': PATH}, 'ExtractFileDrive': {'FileName': PATH},
    'ExtractFileName': {'FileName': PATH}, 'ExtractFileExt': {'FileName': PATH},
    'IncludeTrailingPathDelimiter': {'S': PATH}, 'IncludeTrailingBackslash': {'S': PATH},
    'ExcludeTrailingPathDelimiter': {'S': PATH}, 'ExcludeTrailingBackslash': {'S': PATH},
    'AnsiPos': {'Substr': ["'b'", "''", "'x'", "'bc'"], 'S': ["'abc'", "'abc'", "'abc'", "''"]},
}
FORMAT_ROUTINES = {'Format', 'FormatS', 'FmtStr', 'FmtStrS', 'WideFormat', 'WideFormatS', 'WideFmtStr', 'WideFmtStrS'}
SIGNED = {'AnsiCompareStr', 'AnsiCompareText', 'WideCompareStr', 'WideCompareText', 'AnsiCompareFileName', 'CompareStrS', 'CompareTextS'}


STRINGS = ('string', 'widestring', 'unicodestring', 'ansistring', 'rawbytestring', 'tfilename')
CHARS = ('char', 'widechar', 'ansichar')
INTEGERS = ('integer', 'cardinal', 'longword', 'word', 'byte', 'int64', 'uint64', 'shortint', 'smallint', 'nativeint',
            'nativeuint', 'longint', 'longbool')
# what a generated test cannot give a value of: a buffer, a handle, a record other than TFormatSettings, an interface;
# those routines are tested by hand below, or not
UNTESTABLE = ('pchar', 'pansichar', 'pwidechar', 'pointer', 'thandle', 'tbytes', 'iinterface', 'array of const')


def testable(r):
    if r.ret:
        try:
            report(r.ret, 'x')
        except ValueError:
            return False                      # a result no test can show: a record, a buffer
    for p in r.params:
        b = getattr(p, 'base', p.typ).lower()
        if b in UNTESTABLE and not (b == 'array of const' and r.name in FORMAT_ROUTINES) or \
                b.startswith('record') and p.typ.lower() != 'tformatsettings':
            return False
    return True


def values(r):
    spec = BY_ROUTINE.get(r.name, {})

    def choose(p):
        if p.name in spec:
            return spec[p.name]
        t = getattr(p, 'base', p.typ).lower()
        if p.mode in ('out',):
            if t == 'boolean':
                return ['False']
            if t in STRINGS:
                return ["''"]
            if t in CHARS:
                return ["' '"]
            return ['0']
        if t in STRINGS:
            return TEXT
        if t in CHARS:
            return ["'a'", "''''"]
        if t == 'boolean':
            return ['True', 'False']
        if t in INTEGERS:
            return ['1', '0', '7']
        if t in ('extended', 'double', 'single', 'currency'):
            return ['1.5', '0', '-1.25']
        if p.typ.lower() == 'tformatsettings':
            return ['fs']
        if t == 'enum':
            return members(p.typ)[:3]
        if t in ('set of ansichar', 'set of char'):
            return ['[]', "['a']", "['a', ' ']"]
        if t.startswith('set of '):
            m = members(p.typ)
            return ['[]'] + ['[' + x + ']' for x in m[:2]]
        raise ValueError(f'{r.name}: no values for {p.name}: {p.typ}')
    return samples(r.params, choose)


def format_rows(r):
    rows = []
    for fmt, args in FORMATS:
        row = []
        for p in r.params:
            n = p.name.lower()
            if n == 'format':
                row.append(fmt)
            elif p.typ.lower() == 'array of const':
                row.append(args)
            elif n == 'result':
                row.append("''")
            else:
                row.append('fs')
        rows.append(tuple(row))
    return rows


# what only runs against real files, a buffer or the machine: written out by hand below
CUSTOM = {
    'AnsiExtractQuotedStr', 'AnsiLastChar', 'AnsiStrComp', 'AnsiStrIComp', 'AnsiStrLComp', 'AnsiStrLIComp', 'AnsiStrLower', 'AnsiStrUpper',
    'AnsiStrLastChar', 'AnsiStrPos', 'CompareMem', 'GetCurrentDir', 'SetCurrentDir', 'CreateDir', 'RemoveDir', 'StrLen', 'StrEnd', 'StrMove',
    'StrCopy', 'StrECopy', 'StrLCopy', 'StrPCopy', 'StrPLCopy', 'StrCat', 'StrLCat', 'StrComp', 'StrIComp', 'StrLComp', 'StrLIComp', 'StrScan',
    'StrRScan', 'StrPos', 'StrUpper', 'StrLower', 'StrPas', 'StrAlloc', 'StrBufSize', 'StrNew', 'StrDispose', 'StrFmt', 'StrFmtS', 'StrLFmt',
    'StrLFmtS', 'StrCharLength', 'StrNextChar', 'GetModuleName', 'GetFileVersion', 'GetProductVersion', 'GetLocaleFormatSettings',
    'ForceDirectories', 'FindFirst', 'FindNext', 'FindClose', 'FileGetDate', 'FileSetDate', 'FileSetReadOnly', 'DeleteFile', 'RenameFile',
    'GetHomePath', 'ExtractShortPathName', 'FileSearch', 'DiskFree', 'DiskSize', 'LoadStr', 'FmtLoadStr', 'FileCreate', 'FileCreateA',
    'FileRead', 'FileWrite', 'FileSeek', 'FileClose', 'FileSetAttr', 'FileCreateSymLink', 'FileGetSymLinkTarget', 'FileSystemAttributes',
    'FileGetDateTimeInfo', 'GetLocaleFormatSettings', 'Sleep',
    'LCIDToCodePage',            # its LCID is Windows', which the oracle does not use
    'WideStrAlloc', 'AnsiStrAlloc',  # written out below, with StrAlloc
    'GetLocaleFile', 'GetLocaleDirectory',  # they look in the current folder
}

TESTS = []
for name, r in unique_names(ROUTINES):
    if r.name in CUSTOM or not testable(r):
        continue
    if r.name in FORMAT_ROUTINES:
        TESTS.append(test(r, format_rows(r), name='f.' + name, fmt=True))
    else:
        TESTS.append(test(r, values(r), name='f.' + name, fmt=True, sign=r.name in SIGNED, vars_if_true=r.name.startswith('TextTo')))


def C(name, body, decl='', **kw):
    TESTS.append(N('f.' + name, body, decl, **kw))


PC = 'var p, q: PChar; s, s2: string; i: Integer;'
# a buffer of 32 characters that belongs to the string s
BUF = "SetLength(s, 32); p := PChar(s);"
C('StrLen', "p := 'abc'; RI(StrLen(p)); p := ''; RI(StrLen(p));", PC)
C('StrEnd', "p := 'abc'; q := StrEnd(p); RS(q); RI(StrLen(q));", PC)
C('StrMove', BUF + " q := 'abcdef'; StrMove(p, q, 3); RS(Copy(s, 1, 3));", PC)
C('StrCopy', BUF + " q := 'abc'; RS(StrCopy(p, q)); RS(p); q := ''; RS(StrCopy(p, q));", PC)
C('StrECopy', BUF + " q := 'abc'; q := StrECopy(p, q); RS(p); RI(StrLen(q));", PC)
C('StrLCopy', BUF + " q := 'abcdef'; RS(StrLCopy(p, q, 3)); RS(StrLCopy(p, q, 0)); RS(StrLCopy(p, q, 100));", PC)
C('StrPCopy', BUF + " s2 := 'abc'; RS(StrPCopy(p, s2)); s2 := ''; RS(StrPCopy(p, s2));", PC)
C('StrPLCopy', BUF + " s2 := 'abcdef'; RS(StrPLCopy(p, s2, 3)); RS(StrPLCopy(p, s2, 0));", PC)
C('StrCat', BUF + " q := 'ab'; StrCopy(p, q); q := 'cd'; RS(StrCat(p, q));", PC)
C('StrLCat', BUF + " q := 'ab'; StrCopy(p, q); q := 'cdef'; RS(StrLCat(p, q, 4)); RS(StrLCat(p, q, 2));", PC)
for nm in ('StrComp', 'StrIComp', 'AnsiStrComp', 'AnsiStrIComp'):
    C(nm, f"p := 'abc'; q := 'abc'; RI({nm}(p, q)); q := 'ABC'; RB({nm}(p, q) = 0); q := 'abd'; RB({nm}(p, q) < 0); RB({nm}(q, p) > 0); q := ''; RB({nm}(p, q) > 0);", PC)
for nm in ('StrLComp', 'StrLIComp', 'AnsiStrLComp', 'AnsiStrLIComp'):
    C(nm, f"p := 'abcd'; q := 'abxx'; RI({nm}(p, q, 2)); RB({nm}(p, q, 3) < 0); RI({nm}(p, q, 0)); q := 'ABXX'; RB({nm}(p, q, 2) = 0);", PC)
C('StrScan', "p := 'abcb'; RS(StrScan(p, 'b')); RS(StrScan(p, 'x'));", PC)
C('StrRScan', "p := 'abcb'; RS(StrRScan(p, 'b')); RS(StrRScan(p, 'x'));", PC)
C('StrPos', "p := 'abcd'; q := 'bc'; RS(StrPos(p, q)); q := 'x'; RS(StrPos(p, q)); q := ''; RS(StrPos(p, q));", PC)
C('AnsiStrPos', "p := 'abcd'; q := 'bc'; RS(AnsiStrPos(p, q)); q := 'x'; RS(AnsiStrPos(p, q));", PC)
for nm, txt in (('StrUpper', 'abC'), ('StrLower', 'ABc'), ('AnsiStrUpper', 'abC'), ('AnsiStrLower', 'ABc')):
    C(nm, BUF + f" q := '{txt}'; StrCopy(p, q); RS({nm}(p)); RS(p);", PC)
C('StrPas', "p := 'abc'; RS(StrPas(p)); p := ''; RS(StrPas(p));", PC)
# a script's P-char is a text it owns, of which a native call sees a copy: the import runs these four on the script's
# side. A buffer of n characters is a text of n - 1 characters #0, as Delphi's holds n - 1 and the #0
C('StrAlloc', "p := StrAlloc(16); RI(StrBufSize(p)); StrDispose(p);", PC)
C('StrBufSize', "p := StrAlloc(1); RI(StrBufSize(p)); StrDispose(p); p := StrAlloc(100); RI(StrBufSize(p)); StrDispose(p);"
                " q := 'abc'; p := StrNew(q); RI(StrBufSize(p)); StrDispose(p);", PC)
C('StrNew', "q := 'abc'; p := StrNew(q); RS(p); StrDispose(p); q := ''; p := StrNew(q); RS(p); StrDispose(p);", PC)
C('StrDispose', "p := StrAlloc(4); StrDispose(p); RN('ok');", PC)
C('StrAlloc, a buffer', "p := StrAlloc(8); q := 'ab'; StrCopy(p, q); RS(p); RI(StrLen(p)); RI(StrBufSize(p)); q := p; RS(q); StrDispose(p);", PC)
C('StrNew of a buffer', "p := StrAlloc(8); q := 'abc'; StrCopy(p, q); q := StrNew(p); RS(q); RI(StrBufSize(q)); StrDispose(q); StrDispose(p);", PC)
C('AnsiStrAlloc', "pa := AnsiStrAlloc(16); RI(StrBufSize(pa)); StrDispose(pa);", 'var pa: PAnsiChar;', guard='UNICODE')
C('WideStrAlloc', "pw := WideStrAlloc(16); RI(StrBufSize(pw)); StrDispose(pw);", 'var pw: PWideChar;', guard='!VER150')
C('AnsiLastChar', "s := 'abc'; RS(AnsiLastChar(s)); s := ''; RS(AnsiLastChar(s));", PC)
C('AnsiStrLastChar', "p := 'abc'; RS(AnsiStrLastChar(p)); p := ''; RS(AnsiStrLastChar(p));", PC)
C('AnsiExtractQuotedStr', "s := '''a''''b''c'; p := PChar(s); RS(AnsiExtractQuotedStr(p, '''')); RS(p);\n"
                          "s := 'abc'; p := PChar(s); RS(AnsiExtractQuotedStr(p, '''')); RS(p);", PC)
C('StrCharLength', "p := 'abc'; RI(StrCharLength(p)); p := ''; RI(StrCharLength(p));", PC)
C('StrNextChar', "p := 'abc'; RS(StrNextChar(p)); p := ''; RS(StrNextChar(p));", PC)
C('StrFmt', "LibFmtOn; " + BUF + " q := '%d-%s'; RS(StrFmt(p, q, [1, 'a'])); RS(p); LibFmtOff;", PC)
C('StrLFmt', "LibFmtOn; " + BUF + " q := '%d-%s'; RS(StrLFmt(p, 2, q, [1, 'a'])); RS(StrLFmt(p, 30, q, [1, 'a'])); LibFmtOff;", PC)
FSV = 'var p, q: PChar; s: string; fs: TFormatSettings;'
from libsig import FS_DECL  # noqa: E402
# the forms with settings, under their Delphi name (the hand-written unit called them StrFmtS and StrLFmtS)
C('StrFmt(fs)', "InitFS(fs); " + BUF + " q := '%5.2f'; RS(StrFmt(p, q, [1.5], fs));", FS_DECL + FSV)
C('StrLFmt(fs)', "InitFS(fs); " + BUF + " q := '%5.2f'; RS(StrLFmt(p, 30, q, [1.5], fs));", FS_DECL + FSV)
C('GetLocaleFormatSettings', "GetLocaleFormatSettings(1033, fs); RS(fs.DecimalSeparator); RS(fs.ThousandSeparator); RS(fs.LongMonthNames[1]);", 'var fs: TFormatSettings;')
C('CompareMem', "s := 'abcd'; s2 := 'abxx'; RB(CompareMem(LibPtr(s), LibPtr(s2), 2)); RB(CompareMem(LibPtr(s), LibPtr(s2), 6)); RB(CompareMem(LibPtr(s), LibPtr(s2), 0));", PC)

# the machine: only that they answer, and what a wrong argument gives
C('Sleep', "Sleep(0); Sleep(1); RN('ok');")
C('GetCurrentDir', 'RB(Length(GetCurrentDir) > 0);')
C('GetHomePath', 'RB(Length(GetHomePath) > 0);', guard='LIB_CV28')
C('GetModuleName', 'RB(Length(GetModuleName(0)) >= 0);')
C('GetFileVersion', "RB(GetFileVersion('kernel32.dll') > 0); RI(GetFileVersion('C:\\nonexistent_megalib.dll'));")
C('GetProductVersion', "RB(GetProductVersion('kernel32.dll', a, b, c)); RB(a > 0); RB(GetProductVersion('C:\\nonexistent_megalib.dll', a, b, c));",
  'var a, b, c: Cardinal;', guard='LIB_CV28')
C('DiskFree', 'RB(DiskFree(0) > -2); RI(DiskFree(26 + 1));')
C('DiskSize', 'RB(DiskSize(0) > -2); RI(DiskSize(26 + 1));')
C('LoadStr', 'RS(LoadStr(1));')
C('FmtLoadStr', "RS(FmtLoadStr(1, [1, 'a']));")
FV = 'var h: THandle; s, s2: string; i: Integer; b: TBytes; sr: TSearchRec; k: Int64;'
# the file system, all in a folder of its own
C('CreateDir', "s := LibTemp('d1'); RB(CreateDir(s)); RB(LibDirExists(s)); RB(CreateDir(s)); RB(RemoveDir(s)); RB(RemoveDir(s)); LibTempDel;", FV)
C('RemoveDir', "s := LibTemp('d2'); RB(RemoveDir(s)); LibTempDel;", FV)
C('ForceDirectories', "s := LibTemp('d3\\e\\f'); RB(ForceDirectories(s)); RB(LibDirExists(s)); RB(ForceDirectories(s)); RemoveDir(s); RemoveDir(LibTemp('d3\\e')); RemoveDir(LibTemp('d3')); try RB(ForceDirectories('')); except RN('exc'); end; LibTempDel;", FV)
C('SetCurrentDir', "s := GetCurrentDir; RB(SetCurrentDir(LibTemp(''))); RB(SameText(IncludeTrailingPathDelimiter(GetCurrentDir), LibTemp(''))); RB(SetCurrentDir(LibTemp('none'))); RB(SetCurrentDir(s)); LibTempDel;", FV)
C('DeleteFile', "s := LibTouch('a.txt', 0); RB(DeleteFile(s)); RB(LibExists(s)); RB(DeleteFile(s)); LibTempDel;", FV)
C('RenameFile', "s := LibTouch('b.txt', 0); s2 := LibTemp('c.txt'); RB(RenameFile(s, s2)); RB(LibExists(s)); RB(LibExists(s2)); RB(RenameFile(s, s2)); DeleteFile(s2); LibTempDel;", FV)
C('FileCreate', "s := LibTemp('d.txt'); h := FileCreate(s); RB(h <> INVALID_HANDLE_VALUE); FileClose(h); RB(LibExists(s)); DeleteFile(s); LibTempDel;", FV, guard='LIB_CV28')
C('FileCreate(mode)', "s := LibTemp('e.txt'); h := FileCreate(s, fmOpenReadWrite, 0); RB(h <> INVALID_HANDLE_VALUE); FileClose(h); DeleteFile(s); LibTempDel;", FV, guard='LIB_CV28')
# FileCreate with rights, which the hand-written unit called FileCreateA
C('FileCreate(rights)', "s := LibTemp('f.txt'); h := FileCreate(s, 0); RB(h <> INVALID_HANDLE_VALUE); FileClose(h); RB(LibExists(s)); DeleteFile(s); LibTempDel;", FV, guard='LIB_CV28')
C('FileWrite', "s := LibTouch('g.txt', 0); h := FileOpen(s, fmOpenReadWrite); SetLength(b, 4); b[0] := 1; b[1] := 2; b[2] := 3; b[3] := 4; RI(FileWrite(h, b, 1, 2)); RI(FileSeek(h, 0, 2)); FileClose(h); DeleteFile(s); LibTempDel;", FV, guard='LIB_CV28')
C('FileRead', "s := LibTouch('h.txt', 0); h := FileOpen(s, fmOpenReadWrite); SetLength(b, 3); b[0] := 7; b[1] := 8; b[2] := 9; FileWrite(h, b, 0, 3); FileClose(h);\n"
              "h := FileOpen(s, fmOpenRead); SetLength(b, 5); b[0] := 0; b[1] := 0; b[2] := 0; RI(FileRead(h, b, 1, 2)); RI(b[1]); RI(b[2]); RI(b[0]); FileClose(h); DeleteFile(s); LibTempDel;", FV, guard='LIB_CV28')
C('FileSeek', "s := LibTouch('i.txt', 3); h := FileOpen(s, fmOpenReadWrite); k := 5; RI(FileSeek(h, k, 0)); k := 0; RI(FileSeek(h, k, 1)); RI(FileSeek(h, k, 2)); FileClose(h); DeleteFile(s); LibTempDel;", FV)
C('FileClose', "s := LibTouch('j.txt', 0); h := FileOpen(s, fmOpenRead); FileClose(h); RB(DeleteFile(s)); LibTempDel;", FV)
C('FileOpen(real)', "s := LibTouch('k.txt', 0); h := FileOpen(s, fmOpenRead or fmShareDenyNone); RB(h <> INVALID_HANDLE_VALUE); FileClose(h); DeleteFile(s); LibTempDel;", FV, guard='LIB_CV28')
C('FileAge(real)', "s := LibTouch('l.txt', 0); RB(FileAge(s) > 0); DeleteFile(s); LibTempDel;", FV)
C('FileGetDate', "s := LibTouch('m.txt', 0); h := FileOpen(s, fmOpenRead); RB(FileGetDate(h) > 0); FileClose(h); DeleteFile(s); LibTempDel;", FV)
C('FileSetDate', "s := LibTouch('n.txt', 0); i := DateTimeToFileDate(EncodeDate(2020, 1, 2)); RI(FileSetDate(s, i)); RB(FileAge(s) = i); DeleteFile(s); LibTempDel;", FV, guard='LIB_CV28')
C('FileSetReadOnly', "s := LibTouch('o.txt', 0); RB(FileIsReadOnly(s)); RB(FileSetReadOnly(s, True)); RB(FileIsReadOnly(s)); RB(FileSetReadOnly(s, False)); RB(FileIsReadOnly(s)); DeleteFile(s); LibTempDel;", FV)
C('FileSetAttr', "s := LibTouch('p.txt', 0); RI(FileSetAttr(s, faReadOnly, True)); RB(FileGetAttr(s, True) and faReadOnly <> 0); RI(FileSetAttr(s, 0, True)); RB(FileGetAttr(s, True) and faReadOnly <> 0); DeleteFile(s); LibTempDel;", FV, guard='LIB_CV28')
C('FindFirst', "LibTouch('q1.txt', 4); LibTouch('q2.txt', 4);\n"
               "RI(FindFirst(LibTemp('q*.txt'), faAnyFile, sr)); RI(sr.Size); RB(sr.Attr and faDirectory = 0); s := sr.Name; RI(FindNext(sr)); RB(sr.Name <> s); RB(FindNext(sr) <> 0); FindClose(sr);\n"
               "RB(FindFirst(LibTemp('none*.none'), faAnyFile, sr) <> 0); FindClose(sr); DeleteFile(LibTemp('q1.txt')); DeleteFile(LibTemp('q2.txt')); LibTempDel;", FV, guard='!FPC')
C('FindNext', "LibTouch('r.txt', 0); RI(FindFirst(LibTemp('r.txt'), faAnyFile, sr)); RB(FindNext(sr) <> 0); FindClose(sr); DeleteFile(LibTemp('r.txt')); LibTempDel;", FV, guard='!FPC')
C('FindClose', "LibTouch('s.txt', 0); RI(FindFirst(LibTemp('s.txt'), faAnyFile, sr)); FindClose(sr); RN('ok'); DeleteFile(LibTemp('s.txt')); LibTempDel;", FV, guard='!FPC')
C('ExtractShortPathName', "LibTouch('t.txt', 0); RB(Length(ExtractShortPathName(LibTemp('t.txt'))) > 0); RS(ExtractShortPathName('C:\\nonexistent_megalib.txt')); DeleteFile(LibTemp('t.txt')); LibTempDel;", FV)
C('FileSearch', "LibTouch('u.txt', 0); RB(FileSearch('u.txt', LibTemp('')) <> ''); RS(FileSearch('nonexistent_megalib.txt', LibTemp(''))); RS(FileSearch('', '')); DeleteFile(LibTemp('u.txt')); LibTempDel;", FV)
C('FileCreateSymLink', "try FileCreateSymLink(LibTemp('v.lnk'), LibTemp('none.txt')); RN('called'); except RN('exc'); end; DeleteFile(LibTemp('v.lnk')); LibTempDel;", FV, guard='LIB_CV28')
C('FileGetSymLinkTarget(String,TSymLinkRec)', "try RB(FileGetSymLinkTarget('C:\\nonexistent_megalib', lr)); except RN('exc'); end;", 'var lr: TSymLinkRec;', guard='LIB_CV28')
C('FileGetSymLinkTarget(String,string)', "try RB(FileGetSymLinkTarget('C:\\nonexistent_megalib', s)); except RN('exc'); end;", 'var s: string;', guard='LIB_CV28')
C('FileSystemAttributes', "fa := FileSystemAttributes('C:\\'); RB(fsLocal in fa); try fa := FileSystemAttributes('Q:\\nonexistent'); RB(fsRemovable in fa); except RN('exc'); end;", 'var fa: TFileSystemAttributes;', guard='LIB_CV28')
C('FileGetDateTimeInfo', "RB(FileGetDateTimeInfo('C:\\nonexistent_megalib', fi, True)); s := LibTouch('w.txt', 0); RB(FileGetDateTimeInfo(s, fi, True)); DeleteFile(s); LibTempDel;", 'var fi: TDateTimeInfoRec; s: string;', guard='LIB_CV28')

# before XE7 these have no parameter behind the first ones
OLD = '!LIB_CV28'
C('FileExists(old)', "RB(FileExists('C:\\nonexistent_megalib.txt')); RB(FileExists('')); s := LibTouch('x.txt', 0); RB(FileExists(s)); DeleteFile(s); LibTempDel;", FV, guard=OLD)
C('DirectoryExists(old)', "RB(DirectoryExists('C:\\nonexistent_megalib')); RB(DirectoryExists('')); RB(DirectoryExists('C:\\'));", FV, guard=OLD)
C('IsValidIdent(old)', "RB(IsValidIdent('abc')); RB(IsValidIdent('')); RB(IsValidIdent('1a')); RB(IsValidIdent('a.b'));", FV, guard=OLD)
C('FileGetAttr(old)', "RI(FileGetAttr('C:\\nonexistent_megalib.txt'));", FV, guard=OLD)
C('FileSetAttr(old)', "s := LibTouch('y.txt', 0); RI(FileSetAttr(s, faReadOnly)); RB(FileGetAttr(s) and faReadOnly <> 0); RI(FileSetAttr(s, 0)); DeleteFile(s); LibTempDel;", FV, guard=OLD)
C('FileSetDate(old)', "s := LibTouch('z.txt', 0); h := FileOpen(s, fmOpenReadWrite); i := DateTimeToFileDate(EncodeDate(2020, 1, 2)); RI(FileSetDate(h, i)); FileClose(h); RB(FileAge(s) = i); DeleteFile(s); LibTempDel;", FV, guard=OLD)

# constants
for c in ['fmOpenRead', 'fmOpenWrite', 'fmOpenReadWrite', 'fmExclusive', 'fmShareCompat', 'fmShareExclusive', 'fmShareDenyWrite', 'fmShareDenyRead',
          'fmShareDenyNone', 'faInvalid', 'faReadOnly', 'faHidden', 'faSysFile', 'faVolumeID', 'faDirectory', 'faArchive', 'faNormal', 'faTemporary',
          'faSymLink', 'faCompressed', 'faEncrypted', 'faVirtual', 'faAnyFile']:
    TESTS.append(N('c.' + c, f'RI({c});'))
TESTS.append(N('c.INVALID_HANDLE_VALUE', 'RU(INVALID_HANDLE_VALUE);', guard='LIB_CV28'))
for c in ['PathDelim', 'DriveDelim', 'PathSep', 'DefaultTrueBoolStr', 'DefaultFalseBoolStr']:
    TESTS.append(N('c.' + c, f'RS({c});'))
TESTS.append(N('lit.PChar compared with nil', "p := 'a'; RB(p = nil);", 'var p: PChar;'))
for c in ['MinCurrency', 'MaxCurrency']:
    TESTS.append(N('c.' + c, f'LibFmtOn; RF({c}); LibFmtOff;'))

# types
T = lambda name, body, decl: TESTS.append(N('t.' + name, body, decl))  # noqa: E731
T('TSysCharSet', "s := ['a', 'c'..'e']; RB('a' in s); RB('b' in s); RB('d' in s); s := []; RB('a' in s);", 'var s: TSysCharSet;')
T('TByteArray', 'a[0] := 1; a[32767] := 255; RI(a[0]); RI(a[32767]);', 'var a: TByteArray;')
T('TWordArray', 'a[0] := 1; a[16383] := 65535; RI(a[0]); RI(a[16383]);', 'var a: TWordArray;')
T('TFileName', "f := 'x.txt'; RS(f); RS(ExtractFileExt(f));", 'var f: TFileName;')
T('TFloatValue', 'v := fvCurrency; RI(Ord(v)); v := fvExtended; RI(Ord(v));', 'var v: TFloatValue;')
T('TFloatFormat', 'f := ffCurrency; RI(Ord(f)); f := ffGeneral; RI(Ord(f)); f := ffExponent; RI(Ord(f)); f := ffFixed; RI(Ord(f)); f := ffNumber; RI(Ord(f));', 'var f: TFloatFormat;')
# Digits holds Char before Delphi 10 and in FPC (19 of them there), Byte after
T('TFloatRec', 'r.Exponent := -3; r.Negative := True; r.Digits[0] := r.Digits[1]; RI(r.Exponent); RB(r.Negative); RI(Low(r.Digits));', 'var r: TFloatRec;')
T('TTimeStamp', 'r.Time := 1; r.Date := 2; RI(r.Time); RI(r.Date);', 'var r: TTimeStamp;')
T('TMbcsByteType', 'm := mbTrailByte; RI(Ord(m)); m := mbLeadByte; RI(Ord(m)); m := mbSingleByte; RI(Ord(m));', 'var m: TMbcsByteType;')
T('TBytes', 'SetLength(b, 2); b[0] := 7; b[1] := 255; RI(Length(b)); RI(b[1]); SetLength(b, 0); RI(Length(b));', 'var b: TBytes;')
T('HMODULE', 'h := 5; RI(h);', 'var h: HMODULE;')
T('TReplaceFlags', 'f := [rfIgnoreCase]; RB(rfReplaceAll in f); RB(rfIgnoreCase in f); f := f + [rfReplaceAll]; RB(rfReplaceAll in f);', 'var f: TReplaceFlags;')
T('TFilenameCaseMatch', 'm := mkAmbiguous; RI(Ord(m)); m := mkNone; RI(Ord(m)); m := mkExactMatch; RI(Ord(m)); m := mkSingleMatch; RI(Ord(m));', 'var m: TFilenameCaseMatch;')
TESTS.append(N('t.TLocaleOptions', 'l := loUserLocale; RI(Ord(l)); l := loInvariantLocale; RI(Ord(l));', 'var l: TLocaleOptions;', guard='LIB_CV28'))
TESTS.append(N('t.TFileSystemAttribute', 'a := fsSymLink; RI(Ord(a)); a := fsCaseSensitive; RI(Ord(a)); a := fsCasePreserving; RI(Ord(a)); a := fsLocal; RI(Ord(a)); a := fsNetwork; RI(Ord(a)); a := fsRemovable; RI(Ord(a));', 'var a: TFileSystemAttribute;', guard='LIB_CV28'))
T('TFormatSettings', "InitFS(f); RS(f.CurrencyString); RI(f.CurrencyFormat); RI(f.NegCurrFormat); RS(f.ThousandSeparator); RS(f.DecimalSeparator); RI(f.CurrencyDecimals); RS(f.DateSeparator); RS(f.TimeSeparator); RS(f.ListSeparator); RS(f.ShortDateFormat); RS(f.LongDateFormat); RS(f.TimeAMString); RS(f.TimePMString); RS(f.ShortTimeFormat); RS(f.LongTimeFormat); RS(f.ShortMonthNames[12]); RS(f.LongMonthNames[1]); RS(f.ShortDayNames[7]); RS(f.LongDayNames[1]); RI(f.TwoDigitYearCenturyWindow);", FS_DECL + 'var f: TFormatSettings;')
T('TReplaceFlag', 'f := rfIgnoreCase; RI(Ord(f)); f := rfReplaceAll; RI(Ord(f));', 'var f: TReplaceFlag;')
TESTS.append(N('t.TFileSystemAttributes', 's := [fsLocal, fsSymLink]; RB(fsLocal in s); RB(fsNetwork in s);', 'var s: TFileSystemAttributes;', guard='LIB_CV28'))
TESTS.append(N('t.TSymLinkRec', "r.TargetName := 'x'; r.Attr := 2; r.Size := 3; RS(r.TargetName); RI(r.Attr); RI(r.Size);", 'var r: TSymLinkRec;', guard='LIB_CV28'))
T('TWin32FindData', "r.dwFileAttributes := 7; r.nFileSizeLow := 8; r.cFileName[0] := 'x'; r.cFileName[259] := 'y'; r.cAlternateFileName[13] := 'z'; RI(r.dwFileAttributes); RI(r.nFileSizeLow); RC(r.cFileName[0]); RC(r.cFileName[259]); RC(r.cAlternateFileName[13]);", 'var r: TWin32FindData;')
T('TSearchRec', "r.Time := 1; r.Size := 2; r.Attr := 3; r.Name := 'n'; r.ExcludeAttr := 4; RI(r.Time); RI(r.Size); RI(r.Attr); RS(r.Name); RI(r.ExcludeAttr);", 'var r: TSearchRec;')

TESTS = finish(SECTION, TESTS)
