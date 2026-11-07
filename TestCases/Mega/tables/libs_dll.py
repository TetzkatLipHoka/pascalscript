"""uPSC_dll, uPSR_dll: a script's external declarations, on Windows' own libraries.

Nothing to compare with: Delphi's own external syntax differs. The wants are written down from what the Windows
functions are documented to give. MulDiv rounds a * b / c; a stdcall routine called with convention pascal gets its
arguments in the opposite order, which is what tells the conventions apart on Win32 (Win64 has only one).
"""
from libsig import finish
from megagen import S, E

SECTION = 'libs_dll'
COMP = 'CompDll'
EXEC = 'ExecDll'
G = 'MSWINDOWS'
TESTS = []


def D(name, decls, body, want='?', **kw):
    TESTS.append(S(name, body, decls, want=want, guard=[G] + ([kw.pop('guard')] if 'guard' in kw else []), **kw))


def X(name, src, want='?', **kw):
    TESTS.append(E(name, src, want=want, guard=G, **kw))


MULDIV = "function MulDiv(a, b, c: Integer): Integer; external 'MulDiv@kernel32.dll {cc}';\n"
LASTERR = "procedure SetLastError(c: Cardinal); external 'SetLastError@kernel32.dll stdcall';\nfunction GetLastError: Cardinal; external 'GetLastError@kernel32.dll stdcall';\n"
# conventions
D('stdcall', MULDIV.format(cc='stdcall'), 'RI(MulDiv(6, 7, 2)); RI(MulDiv(0, 7, 2)); RI(MulDiv(1, 1, 0));', '21,0,-1')
D('STDCALL upper case', MULDIV.format(cc='STDCALL'), 'RI(MulDiv(6, 7, 2));', '21')
D('pascal', MULDIV.format(cc='pascal'), 'RI(MulDiv(12, 3, 4));', '{$IFDEF CPUX64}9{$ELSE}1{$ENDIF}' if False else '?')
D('cdecl', "function abs(x: Integer): Integer; external 'abs@msvcrt.dll cdecl';\n", 'RI(abs(-5)); RI(abs(5)); RI(abs(0));', '5,5,0')
D('cdecl labs', "function labs(x: LongInt): LongInt; external 'labs@msvcrt.dll cdecl';\n", 'RI(labs(-2147483647));', '2147483647')
D('register without parameters', "function GetCurrentThreadId: Cardinal; external 'GetCurrentThreadId@kernel32.dll register';\n", 'RB(GetCurrentThreadId > 0);', 'T')
D('no convention named', "function GetCurrentThreadId: Cardinal; external 'GetCurrentThreadId@kernel32.dll';\n", 'RB(GetCurrentThreadId > 0);', 'T')
D('a space, then no convention', "function GetCurrentThreadId: Cardinal; external 'GetCurrentThreadId@kernel32.dll ';\n", 'RB(GetCurrentThreadId > 0);', 'T')
D('quoted library', "function MulDiv(a, b, c: Integer): Integer; external 'MulDiv@\"kernel32.dll\" stdcall';\n", 'RI(MulDiv(6, 7, 2));', '21')
D('quoted library, no options', "function GetCurrentThreadId: Cardinal; external 'GetCurrentThreadId@\"kernel32.dll\"';\n", 'RB(GetCurrentThreadId > 0);', 'T')
D('library in utf8 mark', "function MulDiv(a, b, c: Integer): Integer; external 'MulDiv@<utf8>kernel32.dll stdcall';\n", 'RI(MulDiv(6, 7, 2));', '21')
D('delayload', "function MulDiv(a, b, c: Integer): Integer; external 'MulDiv@kernel32.dll stdcall delayload';\n", 'RI(MulDiv(6, 7, 2)); RI(MulDiv(1, 2, 1));', '21,2')
D('loadwithalteredsearchpath', "function MulDiv(a, b, c: Integer): Integer; external 'MulDiv@kernel32.dll stdcall loadwithalteredsearchpath';\n", 'RI(MulDiv(6, 7, 2));', '21')
D('both options', "function MulDiv(a, b, c: Integer): Integer; external 'MulDiv@kernel32.dll stdcall delayload loadwithalteredsearchpath';\n", 'RI(MulDiv(6, 7, 2));', '21')
# types
D('Int64 result', "function GetTickCount64: Int64; external 'GetTickCount64@kernel32.dll stdcall';\n", 'RB(GetTickCount64 > 0);', 'T')
D('var Int64', "function QueryPerformanceFrequency(var f: Int64): LongBool; external 'QueryPerformanceFrequency@kernel32.dll stdcall';\nvar x: Int64;\n", 'x := 0; QueryPerformanceFrequency(x); RB(x > 0);', 'T')
D('Int64 argument and result', "function _abs64(x: Int64): Int64; external '_abs64@msvcrt.dll cdecl';\nvar x: Int64;\n", 'x := -9000000000; RI(_abs64(x));', '9000000000')
D('double result from text', "function atof(s: PAnsiChar): Double; external 'atof@msvcrt.dll cdecl';\n", "RF(atof('2.5'));", '2.5')
D('double args and result', "function pow(x, y: Double): Double; external 'pow@msvcrt.dll cdecl';\n", 'RF(pow(2, 10)); RF(pow(9, 0.5)); RF(pow(2, -1));', '1024,3,0.5')
D('double, one arg', "function sqrt(x: Double): Double; external 'sqrt@msvcrt.dll cdecl';\n", 'RF(sqrt(16));', '4')
D('PAnsiChar', "function lstrlenA(s: PAnsiChar): Integer; external 'lstrlenA@kernel32.dll stdcall';\n", "RI(lstrlenA('abc')); RI(lstrlenA(''));", '3,0')
D('AnsiString as PAnsiChar', "function lstrlenA(s: AnsiString): Integer; external 'lstrlenA@kernel32.dll stdcall';\n", "RI(lstrlenA('abcd'));", '4')
D('PWideChar', "function lstrlenW(s: PWideChar): Integer; external 'lstrlenW@kernel32.dll stdcall';\n", "RI(lstrlenW('abc')); RI(lstrlenW(''));", '3,0', guard='!FPC')
D('WideString as PWideChar', "function lstrlenW(s: WideString): Integer; external 'lstrlenW@kernel32.dll stdcall';\n", "RI(lstrlenW('abcd'));", '4')
D('PChar matches the script', "function atoi(s: PAnsiChar): Integer; external 'atoi@msvcrt.dll cdecl';\n", "RI(atoi('42')); RI(atoi('x'));", '42,0')
D('Byte and Word', "function toupper(c: Integer): Integer; external 'toupper@msvcrt.dll cdecl';\nfunction LOWORD_(a, b, c: Word): Integer; external 'MulDiv@kernel32.dll stdcall';\n", "RI(toupper(97)); RI(LOWORD_(6, 7, 2));", '65,21')
D('Boolean result', "function IsDebuggerPresent: LongBool; external 'IsDebuggerPresent@kernel32.dll stdcall';\nfunction IsValidLocale(l: Cardinal; f: Cardinal): Boolean; external 'IsValidLocale@kernel32.dll stdcall';\n", "RB(IsValidLocale(1033, 1)); RB(IsValidLocale(99999, 1));", 'T,F')
D('record by var', "type TFt = record a, b: Cardinal; end; TSt = record y, m, w, d, h, n, s, ms: Word; end;\nfunction SystemTimeToFileTime(var st: TSt; var ft: TFt): LongBool; external 'SystemTimeToFileTime@kernel32.dll stdcall';\nfunction FileTimeToSystemTime(var ft: TFt; var st: TSt): LongBool; external 'FileTimeToSystemTime@kernel32.dll stdcall';\nvar st: TSt; ft: TFt;\n",
  "st.y := 2024; st.m := 2; st.d := 29; st.h := 12; RB(SystemTimeToFileTime(st, ft)); RB(ft.b > 0); st.y := 0; RB(FileTimeToSystemTime(ft, st)); RI(st.y); RI(st.m); RI(st.d); RI(st.w); RI(st.h);", 'T,T,T,2024,2,29,4,12')
D('var string buffer', "function GetEnvironmentVariableA(n: PAnsiChar; b: PAnsiChar; size: Cardinal): Cardinal; external 'GetEnvironmentVariableA@kernel32.dll stdcall';\n", "RI(GetEnvironmentVariableA('MEGALIB_NOT_SET', '', 0));", '0')
# the last error, kept per executor
D('SetLastError', LASTERR, 'SetLastError(5); RI(GetLastError); SetLastError(0); RI(GetLastError);', '5,0')
D('DllGetLastError', LASTERR, 'RI(DllGetLastError); SetLastError(5); RI(DllGetLastError); SetLastError(87); RI(DllGetLastError); RN(\'x\');', '?')
# what cannot load
NOLIB = "function Nope(a: Integer): Integer; external 'Nope@nonexistent_megalib.dll stdcall{o}';\n"
NOFUN = "function Nope(a: Integer): Integer; external 'NoSuchFunction_megalib@kernel32.dll stdcall{o}';\n"
D('no such library', NOLIB.format(o=''), 'RN(\'ran\');', '#L:erCouldNotCallProc' if False else '?')
D('no such library, delayload unused', NOLIB.format(o=' delayload'), "RN('ran');", 'ran')
D('no such library, delayload called', NOLIB.format(o=' delayload'), "RN('before'); RI(Nope(1)); RN('after');", 'before#R:erCouldNotCallProc')
D('no such library, caught', NOLIB.format(o=' delayload'), "try RI(Nope(1)); except RN('exc'); end; RI(DllGetLastError);", 'exc,126')
D('no such library, called twice', NOLIB.format(o=' delayload'), "try RI(Nope(1)); except RN('exc'); end; try RI(Nope(1)); except RN('exc'); end; RI(DllGetLastError);", 'exc,exc,126')
D('no such function', NOFUN.format(o=''), "RN('ran');", '?')
D('no such function, delayload called', NOFUN.format(o=' delayload'), "try RI(Nope(1)); except RN('exc'); end; RI(DllGetLastError);", 'exc,127')
D('empty library name', "function Nope: Integer; external 'Nope@ stdcall delayload';\n", "try RI(Nope); except RN('exc'); end; RI(DllGetLastError);", 'exc,126')
# UnloadDll
D('UnloadDll, loaded again', MULDIV.format(cc='stdcall'), "RI(MulDiv(6, 7, 2)); UnloadDll('kernel32.dll'); RI(MulDiv(1, 2, 1));", '21,2')
D('UnloadDll, not loaded', MULDIV.format(cc='stdcall delayload'), "UnloadDll('nonexistent_megalib.dll'); UnloadDll(''); RI(MulDiv(6, 7, 2));", '21')
D('UnloadDll, delayload', MULDIV.format(cc='stdcall delayload'), "RI(MulDiv(6, 7, 2)); UnloadDll('kernel32.dll'); UnloadDll('kernel32.dll'); RI(MulDiv(6, 7, 3));", '21,14')
D('UnloadDll forgets a failed load', NOLIB.format(o=' delayload'), "try Nope(1); except RN('exc'); end; UnloadDll('nonexistent_megalib.dll'); try Nope(1); except RN('exc'); end;", 'exc,exc')
D('two libraries', MULDIV.format(cc='stdcall') + "function abs(x: Integer): Integer; external 'abs@msvcrt.dll cdecl';\n", "RI(MulDiv(6, 7, 2)); RI(abs(-1)); UnloadDll('msvcrt.dll'); RI(MulDiv(1, 1, 1)); RI(abs(-2));", '21,1,1,2')
# what does not compile
for name, ext in [('no at sign', 'MulDiv'), ('empty text', ''), ('unknown convention', 'MulDiv@kernel32.dll fastcall'), ('unknown option', 'MulDiv@kernel32.dll stdcall nonsense'),
                  ('at at the end', 'MulDiv@'), ('two unknown options', 'MulDiv@kernel32.dll stdcall delayload nonsense')]:
    X('compile: ' + name, f"function MulDiv(a, b, c: Integer): Integer; external '{ext}';\nbegin\n  RN('ran');\nend.")
X('compile: procedure', "procedure SetLastError(c: Cardinal); external 'SetLastError@kernel32.dll stdcall';\nbegin\n  SetLastError(0); RN('ok');\nend.", 'ok')
X('compile: forward use', "function F: Integer;\nbegin\n  Result := MulDiv(2, 3, 1);\nend;\nfunction MulDiv(a, b, c: Integer): Integer; external 'MulDiv@kernel32.dll stdcall';\nbegin\n  RI(F);\nend.")
X('compile: name with a quote', "function X: Integer; external 'a\"b@kernel32.dll stdcall delayload';\nbegin\n  try RI(X); except RN('exc'); end;\nend.", 'exc')

TESTS = finish(SECTION, TESTS)
