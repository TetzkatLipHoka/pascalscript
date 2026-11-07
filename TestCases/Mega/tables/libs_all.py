"""All the libraries registered together. A building error in one library breaks every script of a host, which TFieldChars
did, so the empty script compiles first, then one that calls into each."""
from libsig import finish
from megagen import N, S, E

SECTION = 'libs_all'
COMP = 'CompAll'
EXEC = 'ExecAll'

TESTS = [
    E('empty script', "begin\nend.", ''),
    E('empty script, comment', "{ nothing }\nbegin\nend.", ''),
    S('one call each', "RS(ExtractFileExt('a.txt')); RI(DaysInAMonth(2024, 2)); RF(ArcCos(1)); RS(DupeString('a', 2));\n"
      "sl := TStringList.Create; sl.Add('a'); RI(sl.Count); sl.Free; c := TComponent.Create(nil); RI(c.ComponentCount); c.Free;",
      'var sl: TStringList; c: TComponent;', want='.txt,29,0,aa,1,0'),
    S('dll', "RI(MulDiv(6, 7, 2));", "function MulDiv(a, b, c: Integer): Integer; external 'MulDiv@kernel32.dll stdcall';\n", want='21', guard='MSWINDOWS'),
    S('comobj', "g := StringToGUID('{01234567-89AB-CDEF-0123-456789ABCDEF}'); RS(GUIDToString(g));", 'var g: TGUID;', want='{01234567-89AB-CDEF-0123-456789ABCDEF}', guard=['MSWINDOWS', '!FPC']),
    S('const record of 1 byte', 'r.a := 7; RI(LibRec1(r));', 'var r: TLibRec1;', want='7'),
    S('const record of 2 bytes', 'r.a := 7; RI(LibRec2(r));', 'var r: TLibRec2;', want='7'),
    S('const record of 4 bytes', 'r.a := 7; RI(LibRec4(r));', 'var r: TLibRec4;', want='7'),
    S('const record of 8 bytes', 'r.a := 6; r.b := 7; RI(LibRec8(r));', 'var r: TLibRec8;', want='7'),
    S('const record of 16 bytes', 'r.a := 6; r.d := 7; RI(LibRec16(r));', 'var r: TLibRec16;', want='7'),
    # the same name in two libraries: a script has no overloads, one of them is gone without a word
    N('IfThen of Math beside StrUtils', 'x := 1.5; y := 2.5; RF(IfThen(True, x, y));', 'var x, y: Extended;',
      known='BUG: IfThen is registered by uPSC_Math and uPSC_StrUtils, the compiler finds only the later one, Math\'s cannot be called beside StrUtils'),
    N('IfThen of StrUtils beside Math', "RS(IfThen(True, 'a', 'b'));"),
    N('RandomFrom of Math beside StrUtils', 'SetLength(a, 1); a[0] := 1.5; RF(RandomFrom(a));', 'var a: TLibFloats;',
      known='BUG: RandomFrom is registered by uPSC_Math and uPSC_StrUtils, the compiler finds only the later one, Math\'s cannot be called beside StrUtils'),
    N('RandomFrom of StrUtils beside Math', "SetLength(a, 1); a[0] := 'x'; RS(RandomFrom(a));", 'var a: array of string;'),
]

TESTS = finish(SECTION, TESTS)
