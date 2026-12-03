"""uPSStdLib: the uses resolver. The host hands the script's uses to StdLibRegisterUses and nothing else, as the unit's
header shows, and registers the run time with StdLibRegisterRuntime. The import analysis before the generator found that this fails
for Classes, as StdLibRegisterUses does not call SIRegister_Std: those tests hold what a host would expect."""
from libsig import finish
from megagen import E

SECTION = 'libs_stdlib'
COMP = 'CompStdLib'
EXEC = 'ExecStdLib'
NOSTD = 'BUG: StdLibRegisterUses does not call SIRegister_Std, so TNotifyEvent and TObject are unknown to SIRegister_Classes'
TESTS = []


def U(name, src, want, **kw):
    TESTS.append(E(name, src, want=want, **kw))


U('uses System', "uses System;\nbegin\n  RN('ok');\nend.", 'ok')
U('uses SYSTEM upper', "uses SYSTEM;\nbegin\n  RN('ok');\nend.", 'ok')
U('uses SysUtils', "uses SysUtils;\nbegin\n  RS(ExtractFileExt('a.txt'));\nend.", '.txt')
U('uses sysutils lower', "uses sysutils;\nbegin\n  RS(ExtractFileExt('a.txt'));\nend.", '.txt')
U('uses DateUtils', "uses DateUtils;\nbegin\n  RI(DaysInAMonth(2024, 2));\nend.", '29')
U('uses Math', "uses Math;\nbegin\n  RF(ArcCos(1));\nend.", '0')
U('uses mAtH mixed', "uses mAtH;\nbegin\n  RF(ArcCos(1));\nend.", '0')
U('uses StrUtils', "uses StrUtils;\nbegin\n  RS(DupeString('ab', 2));\nend.", 'abab')
U('uses Classes', "uses Classes;\nvar s: TStringList;\nbegin\n  s := TStringList.Create; s.Add('a'); RI(s.Count); s.Free;\nend.", '1', known=NOSTD)
U('uses Classes, nothing used', "uses Classes;\nbegin\n  RN('ok');\nend.", 'ok', known=NOSTD)
U('uses all five', "uses SysUtils, DateUtils, Math, StrUtils;\nbegin\n  RS(ExtractFileExt('a.txt')); RI(DaysInAMonth(2024, 2)); RF(ArcCos(1)); RS(DupeString('a', 2));\nend.", '.txt,29,0,aa')
U('uses Classes last', "uses SysUtils, Math, Classes;\nbegin\n  RN('ok');\nend.", 'ok', known=NOSTD)
U('uses the same twice', "uses Math, Math;\nbegin\n  RF(ArcCos(1));\nend.", '0')
U('uses SysUtils twice', "uses SysUtils, sysutils;\nbegin\n  RS(ExtractFileExt('a.b'));\nend.", '.b')
U('uses DateUtils after SysUtils', "uses SysUtils, DateUtils;\nbegin\n  RI(DaysInAMonth(2024, 2)); RS(ExtractFileExt('a.b'));\nend.", '29,.b')
U('uses SysUtils after DateUtils', "uses DateUtils, SysUtils;\nbegin\n  RI(DaysInAMonth(2024, 2)); RS(ExtractFileExt('a.b'));\nend.", '29,.b')
U('uses Classes twice', "uses Classes, Classes;\nbegin\n  RN('ok');\nend.", 'ok', known=NOSTD)
U('two uses clauses', "uses Math;\nuses StrUtils;\nbegin\n  RN('ok');\nend.", '?')
U('uses unknown', "uses NoSuchUnit;\nbegin\n  RN('ok');\nend.", '?')
U('uses unknown after known', "uses Math, NoSuchUnit;\nbegin\n  RN('ok');\nend.", '?')
U('uses Graphics, not compiled in', "uses Graphics;\nbegin\n  RN('ok');\nend.", '?')
U('uses ComObj, not compiled in', "uses ComObj;\nbegin\n  RN('ok');\nend.", '?')
U('uses nothing, so nothing is known', "begin\n  RF(ArcCos(1));\nend.", '?')
U('a routine of a unit not used', "uses Math;\nbegin\n  RS(DupeString('a', 2));\nend.", '?')
U('uses after a declaration', "var i: Integer;\nuses Math;\nbegin\n  RN('ok');\nend.", '?')

TESTS = finish(SECTION, TESTS)
