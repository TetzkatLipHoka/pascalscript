# Upstream triage: open PRs and issues of remobjects/pascalscript

As of 2026-11-08, checked against branch `work/mega-suite` (HEAD 678f4ac) and the commits on top of it, not against upstream. All open PRs that were not yet in our tree were read, and all 52 open issues with their comments.

**Evidence.** `upstream.i<n>` is a test in the new hand-written section `TestCases/Mega/sec_upstream.inc` (commit 69dc25d), one repro per issue, as close as possible to how it was reported. Other names are existing MegaSuite tests (`-list` names them). A test with a known mark still fails here; its reason is given next to it. All `upstream.*` tests run on D7, D2009, 13.2 Win32/Win64 (Rtti), 12.3 Win32/Win64 classic and FPC Win32/Win64, on 13.2 also with `-dirty -leaks -strict`; in addition with FPC 3.2.2 on x86_64 Linux (see "Linux").

**Not testable here.** Delphi for Linux, macOS, iOS and Android: the compilers are installed, the RTL of the target platforms is not (`lib/linux64/release` and others without `System.dcu`). ARM is not built anywhere. FPC 3.2.2 for x86_64 Linux has been set up in the WSL user space since 2026-11-08 (`~/fpc`, downloaded with the user's OK).

## Pull Requests

| PR | Title | Year | Verdict | Evidence | Commit |
|---|---|---|---|---|---|
| #324 | Fpc linux x64 (dkounal) | 2026 | adopted except for the const flag (Block B) and the dunit runner; the rest was already present, see below | see below and "Linux" | a4624db, fa49bb6, 1690715, e540549 |
| #299 | Fix Delphi Linux StrToFloat build (MaxLogic) | 2026 | already present | `uPSUtils.StrToFloat` with the fix of the PR, guard `POSIX` instead of `LINUX` (Kylix defines `LINUX` and has no `TFormatSettings.Invariant`). Linux build not testable | – |
| #281 | Add full Delphi .gitignore | 2025 | already present | `.gitignore` = content of the PR plus `*.dcu`, `*.local`, `*.identcache`, `__pycache__/` | – |
| #210 | Add none-native calling for class methods/properties (User4martin) | 2019 | already present | `TPSRuntimeClass.RegisterMethodName`, `RegisterPropertyNameHelper` (both forms); `calls.form.named`, `calls.form.propnamehelper.one`, `.two` | – |
| #149 | Fix 20170321 x64call (pult) | 2017 | core already present, rest not adopted | The x64call with exceptions came upstream with 83b7ad08 (Jan. 2026) and in our tree is `REG_STACK_PTR_OFFSET0` in `x64.inc` (Delphi Win64). FPC Win64 keeps the old assembler; exceptions still arrive there: `calls.raise.*` green on fpc-w64. Not adopted: the Pascal version of x64call (not needed); `PSDebugExecClass` (the constructor of `TPSExec` is not virtual, so through the class reference only `TPSDebugExec.Create` would run, never that of a subclass; would only work with an API change); `TPSExceptionHandler` in the interface and `TPSScript` private→protected (opens internals without a reason); samples and reformatting | – |

### #324 in detail

The base of the merge is `merge-base(PR, upstream/master)` = 20c4c18; `classify.py` found 18 real conflict blocks, none that was only apparent.

| PR commit | Content | Verdict |
|---|---|---|
| e1aac6d | Build: `Inc`/`Dec` on Variant, `ResultAsRegister` before `empty_methods_handler` | already present (our #313), own form with `{$IFDEF FPC}` |
| 4afb77d | `FPC_UNICODE` builds | defines in `PascalScriptFPC.inc` **adopted**, plus `FindFirstFile` in `GetFileSize_` (FPC's Windows unit stays Ansi). `ReadString`/`UTF8Decode`, `TPSPluginItem.GetDisplayName` and `Dec(Byte(..))` in `uPSUtils` were already present in equivalent form. Evidence: `python TestCases/tools/fpcunits.py . <out> -dFPC_UNICODE -dPS_NATIVESTRINGS`: all core units build; **open** `uPSR_SysUtils` (3 places) and `uPSR_dateutils` (1): our TFormatSettings wrappers from 5c84ade call the RTL with `var string`/`PChar`, which stays Ansi under `FPC_UNICODE`. Run time under `FPC_UNICODE` untested; the MegaSuite runs on FPC only without it |
| 1b72dd3 | System V: script→native (Extended, Currency, records ≤ 16 bytes, dynarray by value) | **adopted** (fa49bb6, 3-way merge, 6 conflicts), plus corrections that only the Linux run revealed (1690715): method pointer as a value in two registers, records with an unaligned field (packed) are class MEMORY, records with a managed field and sets over 4 bytes come via the hidden result pointer. For the dynarray by value our version is already correct (`Dta^` without a guard, `calls.*` green on fpc-w64); the PR's version (`{$IF defined(FPC) and defined(WINDOWS)}` → slot address) breaks FPC Win64: inserted into our tree, 312 of 6969 `calls` tests fail there (e.g. `calls.free.reg.di.val`: garbage instead of `2,110000,110001`), measured 2026-11-08 |
| 5b82738 | System V: real `MyAllMethodsHandler` (`x64sysvhandler.inc`) | **adopted** (e540549): stub and System V interpretation from the PR, but parameters, method parameters, result and exception via our helpers as in `MyAllMethodsHandler64`; after that `CA_NOHANDLER` applied only to FPC Win64, which since 2026-11-14 has the stub of Delphi Win64 (frame and unwind data from the compiler) |
| d4efbf6 | `const` in declarations (`#2` in `ImportDecl`, `&` in the export) | not adopted: the const flag is part of Block B (bytecode build 24) |
| c053b3b | `uPSUtils.IntToStr` with Int64 | already present: our `uPSUtils` no longer has its own `IntToStr`, `SysUtils.IntToStr` applies |
| de39de5 | Constructors of `TStrings`/`TStringList` also under FPC | already present (`uPSC_classes`, `uPSR_classes`); `upstream.i154` on fpc-w32/w64 |
| 2bce5e3 | dunit runner for FPC, SysV tests | not adopted: our test framework is the MegaSuite, upstream's `dunit` folder is carried unchanged but not run here; the call matrix covers the same cases under Linux |

## Linux (FPC 3.2.2, x86_64)

First run of this tree under Linux. Neither the library nor the MegaSuite built:

| Commit | Finding |
|---|---|
| 4632377 | `uPSRuntime` called `OutputDebugStringA/W` (builtin 51) without a guard; the SysUtils imports `CheckWin32Version`, `GetFileVersion`, `GetProductVersion` and `GetLocaleFormatSettings` exist only under Windows |
| 08448b7 | `_FpuRestore` in `uPSCompiler` read its parameter from `ECX` (Win64) instead of `RDI` (System V): AV in the compiler at `s := 1.5`, otherwise unmasked FPU exceptions (ErMathError, "Out Of Range") |
| 4e88b99 | The call matrix declared `safecall` with open arrays, which FPC rejects outside Windows: new guard `CA_FPCUNIX` in the generator |

Measured with `TestCases/tools/linux_subset.sh` (call matrix and `upstream`): before fa49bb6 and the fixes 6735 tests, **1816 FAIL**; after them 8704 tests (1971 new, because the handler is now there), **329 FAIL**: 1593 fixed, none broken, 1907 of the new ones green. Under Windows none of these commits changes anything: everything new depends on "FPC and not `MSWINDOWS`" or on `sysv_methods_handler`.

Status after Block B and the Linux step (2026-11-08): **the full MegaSuite runs green under Linux**, 50523 tests, 0 FAIL, 276 known, 0 XPASS, 0 leaks; the 5 aborts are the known `ops_variant.vv … / empty` (RTE 200) as on FPC Win32. What it took:

- **Build:** The object file of the full suite has about 129000 sections, more than the internal ELF writer of FPC 3.2.2 can count (internal error 2012101204): `-Aas`. `cwstring` for WideString. Without a section list, `linux_subset.sh` builds the whole suite.
- **Extended:** The compiler wrote Extended constants as Double on every CPUX64; under Linux the run time reads 10 bytes. `_FpuMaskAll`/`_FpuRestore` also mask the x87 there.
- **#121:** `PS_NOIDISPATCH` switched off `CheckIntf` entirely; now it switches off only the Variant branch.
- **Calls (call matrix as its own configuration `lx64`):** managed records by value per System V (the routine makes the copy itself), class MEMORY as a copy on the stack, `const` by pointer, Extended and 16-byte values on the stack aligned to 8 only (FPC deviates from the ABI), method as result in RAX:RDX, WideString in array of const as `vtUnicodeString`. lx64 has 18 tests with findings, all in categories that every platform shares; before, 86.
- **Platform values:** THandle is a Longint, `DriveDelim` an empty string, a WideString property `tkUString`, `GetFileSize` without exception, Byte → WideChar by ordinal value, character literals up to `#255` as byte (UTF-8 as ANSI code page).
- **The suite:** LF as line break of the libraries, `{$IF SizeOf(Extended) = 8}` instead of CPUX64 for the x87 tests (Linux computes Extended on the x87 like Win32), IDispatch only under Windows, format settings of the Windows oracle, temp folder via `GetTempDir`; `libs_survey.py` measures `fpc-lx64` including the native comparison in WSL.

Still known: a PChar in a record or array result of a script event points to text that the script frees after the call (as on fpc32, `W_PEV`); under Linux, FPC reports an SSE `0/0` after an earlier masked division by zero as `EZeroDivide` (sticky MXCSR flags, natively the same).

## Issues

Verdicts: **fixed** (with evidence), **persists** (with repro), **not reproducible**, **feature request**, **old importer** (will be replaced by our own generator, only noted), **out of reach**.

| Issue | Title | Year | Verdict | Evidence | Commit |
|---|---|---|---|---|---|
| #296 | Array of const broken in 32bit, Stack issue in 64bit | 2026 | fixed | `upstream.i296`: `Format` on items of registered `TStrings` variables, Rtti and classic, Win32 and Win64 (through `PS_NATIVESTRINGS` and the array-of-const fixes) | – |
| #286 | Need Old Delphi 7 for Legacy App | 2025 | fixed (build), rest is a usage question | The MegaSuite builds and runs on D7 (matrix). The "strange number" is the bytecode position; `TPSDebugExec` provides the line: `hostcomp.script: TranslatePositionPos, TranslatePositionRC`, `hostdebug.table: TranslatePosition` | – |
| #279 | Using unit-importer on newer delphi versions | 2025 | fixed (build) | `unit-importing` (`imp`, `CMDimp`) builds on Delphi 7, 2009 and 10 to 13.2: two Unicode fixes in `bigini.pas`, and `ParserU`'s parameter `Options` renamed, which inside a `with` met `TStrings.Options` on 12.3 and 13.2. The parser is unchanged: before the generator it parsed 45 % of Delphi 12.3's units, and 24 % of what it wrote compiled (measured 2026-11-06). The libraries that ship are generated (`Generator/README.md`) | – |
| #276 | Universal support for any processor for Lazarus | 2025 | feature request, out of reach | needs FPC 3.3.1 (`ffi.manager` for `Rtti.Invoke`). `PascalScriptFPC.inc` already selects `InvokeCall.inc` on ARM; no FPC trunk, no ARM here | – |
| #275 | Dynamic Method Not Support? AV occured | 2025 | fixed | `upstream.i275` ×2 (`TPersistent.GetNamePath`, plus via the override in `TComponent`): `RegisterVirtualMethod` searched only the VMT. What is missing there, it now searches in the DMT of the class and its parents; the call resolves the selector via the class of the object, like `System.GetDynaMethod` (D7 does not have it, hence a search of our own). FPC: `dynamic` is `virtual` there, nothing to do | upstream step |
| #268 | Platform support FMX | 2023 | out of reach | Under Delphi only `cpuarm`/`cpuarm64` get `empty_methods_handler`; the target RTL of Android, iOS, macOS is missing here | – |
| #255 | delphi 11 is case sensitive | 2021 | fixed | The cause is not case sensitivity but an unregistered property type: `RegisterProperty` silently dropped the property. Now opt-in `StrictPropertyRegistration`, `RegisterPublishedProperty` returns False (our #307); `calls.register.errors` | – |
| #246 | packed and bitpacked records | 2021 | `packed` fixed, `bitpacked` feature request | Since bytecode build 24, `packed` lays out the fields without gaps, and a record without `packed` is aligned as in Delphi: `upstream.i246 packed record`, `lang_type.record packed`, `rtbuiltin.SizeOf record …`, `hostalign`; `upstream.i246 bitpacked record` pins `ecUnknownType` | – |
| #242 | Run at Linux64 bits on docker | 2021 | out of reach | Delphi Linux64 cannot be built here; see #208 | – |
| #208 | Unable to compile PascalScript_Core_D26.dpk for Linux64/MacOS64 | 2019 | out of reach, probably persists | The `Val` error in `uPSUtils` is fixed (#299). Open after reading: `MyAllMethodsHandler` and `PutOnFPUStackExtended` are assembler, but under Delphi they are switched off only for ARM; x86_64 POSIX (LLVM backend, no `asm`) would need `empty_methods_handler` and `InvokeCall.inc`; in addition, according to the comment by Vizit0r, `LongInt` is 64 bits wide on POSIX64 (Embarcadero docs, not re-measured here). Medium effort, needs the Linux64 RTL | – |
| #198 | Dynamic array result types cause Access Violation in FPC | 2019 | fixed | `upstream.i198` on fpc-w32/w64, Linux x86_64 and all Delphis (our #301, #315) | – |
| #154 | FPC 3 - Constructors doesn't work from script | 2017 | fixed | `upstream.i154` on fpc-w64 and Linux x86_64 (`TStringList.Create`, `TComponent.Create(nil)`) | – |
| #150 | AV: FPC X64 OPENARRAY | 2017 | fixed | `upstream.i150` ×2 (builtin `Format` and native cdRegister call) on fpc-w64 and Linux x86_64 | – |
| #148 | Idea: RTTI class import during compilation | 2017 | feature request | partly: `AddType(PTypeInfo)`, `AddRecordWithRTTI` (our #311) for types; not classes via RTTI | – |
| #145 | Character Encoding Problem (MessageBoxW) | 2017 | fixed | `upstream.i110 i145`: `lstrlenW` with `PWideChar`, `PChar` and `string`, non-ASCII text; `libs_dll.PWideChar` (Unicode Delphi with `PS_NATIVESTRINGS`) | – |
| #143 | Invalid pointer operation of TPSScript.OnFindUnknownFile | 2016 | fixed | `hostcomp.script: uses, OnFindUnknownFile` | – |
| #136 | PascalScript & Lazarus 1.6 | 2016 | fixed (1, 2), (3) not testable without LCL | (1) FPC builds, matrix fpc-w32/w64; (2) `upstream.i136` on FPC; (3) script events on controls on Delphi: `hostvcl.TScrollBox.OnClick` and others | – |
| #132 | Calling RaiseException in script lead to resource leak | 2016 | fixed | `upstream.i132` ×2, no leak under `-leaks -dirty`: the exception is freed after `ExceptionProc` | – |
| #131 | Class property helpers change | 2016 | feature request | helpers stay `procedure(Self; var Value)`; the generator can produce them | – |
| #121 | assignment expected for call | 2015 | fixed | `upstream.i121` (interface method as a statement, object to interface variable), `calls.assign.intf.fromobject`, on all Windows configurations and under Linux x86_64. There it was exactly the reported error (`ecAssignmentExpected`): `PS_NOIDISPATCH`, set outside Windows, switched off the whole `CheckIntf` resolution in `uPSCompiler`. Now it guards only the Variant branch | e540549 (marker), Linux step |
| #120 | btClass Return Type not implemented in arm | 2015 | fixed, by reading only | `arm.inc`: `btClass` in the result case. `arm.inc` is no longer part of any standard build (FPC ARM uses `InvokeCall.inc`) and is not built here | 5b0b186 |
| #112 | Possible bug with TDateTime type | 2015 | fixed | `upstream.i112` on all Windows configurations and under Linux x86_64; there it returned `NAN,NAN,NAN` before 08448b7 | 08448b7 |
| #110 | Add PWideChar type | 2015 | fixed | `upstream.i110 i145`, `ops_types`/`ops_str` with `PWideChar` (`PS_NATIVESTRINGS`) | – |
| #109 | Add support for COM enumerators/collections | 2015 | feature request | no for-in (#52); `IEnumVARIANT` only via a host import | – |
| #100 | No error message when dynamic dll does not exist | 2015 | fixed | `upstream.i100`: `LoadData` returns False, `erCannotImport`, the text names routine and DLL in plain words (`FindWindowA from user32.dll2`, a class method as `Class.Method`) instead of the raw import declaration. `TPSScript.Compile` adds the load error as a message to `CompilerMessages`, without a position in the script: `hostcomp.script: i100 the load error among the messages`. As a side effect, `Compile` without the preprocessor no longer loads in advance when `SuppressLoadData` is set: `hostcomp.script: SuppressLoadData without the preprocessor` | – |
| #88 | TFileStream not useable in FPC | 2014 | fixed | `upstream.i88` on fpc-w32/w64 and Linux x86_64, `libs_classes.TFileStream.Create` | – |
| #85 | 'Unable to register type TDrawItemEvent' | 2014 | fixed | `uPSC_stdctrls` registers `TDrawItemEvent` with `TOwnerDrawState`; `hostvcl.TListBox.OnDrawItem`, `hostvcl.TComboBox.OnDrawItem` | – |
| #74 | Support for local constants | 2014 | feature request, persists | `upstream.i74`, known; `lang_rout.local const` in `conformance.md` | – |
| #71 | Unicode version: Code type check bug | 2013 | fixed | `IsCompatibleType` let a class and a pointer-sized integer pass for each other, even without a cast. Now only in a cast (`Integer(o)`, `TObject(i)`), like Delphi: `upstream.i71` ×2, `ops_obj.object to int`, `ops_obj.int to object` | – |
| #59 | Clean up (PascalScriptFCL.lpk) | 2013 | out of reach | upstream's Lazarus packages are carried unchanged, not built here | – |
| #57 | FCL(runtime) package fix | 2013 | out of reach | patch no longer retrievable; upstream's `.lpk` files are carried unchanged, not built here | – |
| #54 | Demos and Lazarus | 2013 | out of reach | upstream's samples are carried unchanged, not built here | – |
| #52 | for X in Y do | 2013 | feature request | `upstream.i52` pins `ecTypeMismatch` | – |
| #35 | Record properties doesn't work in class | 2013 | fixed | `upstream.i35` (`lkomp.Value.dblResult`) | – |
| #33 | AV when we use delphi function with 'array of const' parameters in FPC | 2013 | fixed | `upstream.i33` on fpc-w32/w64 and Linux x86_64 | – |
| #27 | Unicode string concatenation | 2012 | fixed | `upstream.i27` (`'abc' + #1074#1099`, comparisons), Unicode builds | – |
| #21 | Check support of Int64 variables | 2012 | fixed | `upstream.i21` (up to `$7FFFFFFFFFFFFFFF`) | – |
| #20 | Add methods and properties for data navigation for data table | 2012 | fixed | `uPSC_DB`: `First`, `Last`, `Next`, `Prior`, `MoveBy`, `EOF`, `BOF`; `hostdb.TDataSet.First, Last, Next, Prior, MoveBy()`, `hostdb.TDataSet.EOF` | – |
| #19 | PascalScript isn't compiled with FPC 2.6.1+Win x64 | 2012 | fixed | `x64.inc` uses `PtrUInt` under FPC; matrix fpc-w64; constructors `upstream.i154` | – |
| #17 | Unit Importing new feature request | 2012 | old importer | to the generator | – |
| #16 | Invalid Jump? | 2012 | fixed | `upstream.i16`, `lang_stmt.goto *`: `goto` out of `for`, `while`, `repeat`, `case` and `with` is allowed as in Delphi and cleans up what these put on the stack (`cm_po`). A backward jump knows the depth of the label; a forward one reserves as many `cm_nop` as there are temporaries, and placing the label turns the needed ones into `cm_po`. Jumping out of a `try` stays forbidden (Delphi: E2127), as does jumping into a statement that holds temporaries (Delphi accepts that, undefined for `for`) | upstream step |
| #15 | Wrong error position for "period ('.') expected" | 2012 | fixed | `upstream.i15`: without and with a file name, line 3, column 4; `hostpp.*` | – |
| #14 | TBits methods doesn't work properly | 2012 | fixed | `upstream.i14`, `libs_classes.TBits.all` | – |
| #13 | Label/Goto unsupported? | 2012 | fixed | `upstream.i13` ×2, also after `uses` | – |
| #12 | TestApp sample is broken | 2012 | fixed (calculation), sample out of reach | `upstream.i12`; the sample app lacks `writeln`, the samples are carried unchanged, not built here | – |
| #10 | Retest PS samples on Linux | 2012 | out of reach | the samples are carried unchanged, not built here; the call matrix now runs under Linux, see "Linux" | – |
| #9 | Some methods declared incorrectly in SIRegisterTPARSER | 2012 | fixed | `uPSC_classes`: `Error(Ident: string)`, `TokenInt: Int64`; `libs_classes.TParser.Error`, `libs_classes.TParser.tokens` | – |
| #8 | AV when assign a new event to TDataSet.OnNewRecord | 2012 | fixed | `hostdb.TDataSet.OnNewRecord` | – |
| #6 | PChar bug | 2012 | fixed | `upstream.i6`, also on D7 in Ansi mode | – |
| #4 | TestApplication raises AV | 2012 | out of reach | a sample, carried unchanged, not built here | – |
| #2 | Add BCD variant support | 2012 | fixed | `upstream.i2`, `ops_variant`: since bytecode build 24, `div` of a Variant has its own arithmetic opcode 11, and `/` of a Variant divides like Delphi (also BCD, integer contents as real). Older bytecode keeps the old rule (`/` only for real contents). The QUIRK `var-slash` is gone, 52 fewer deviations in `conformance.md` | upstream step |
| #1 | Debug sample doesn't compile in 3.0.49.861 | 2012 | out of reach | a sample, carried unchanged, not built here | – |

## Count

| Verdict | Number | Issues |
|---|---|---|
| fixed | 35 | #296, #286, #279, #275, #255, #198, #154, #150, #145, #143, #136, #132, #121, #120, #112, #110, #100, #88, #85, #71, #35, #33, #27, #21, #20, #19, #16, #15, #14, #13, #12, #9, #8, #6, #2 |
| fixed except for one feature request | 1 | #246 (`packed` yes, `bitpacked` no) |
| persists | 0 | |
| not reproducible | 0 | |
| feature request | 6 | #52, #74, #109, #131, #148, #276 |
| old importer | 1 | #17 |
| out of reach | 9 | #1, #4, #10, #54, #57, #59, #208, #242, #268 |

## What remains to be done

1. **`FPC_UNICODE`:** `uPSR_SysUtils` and `uPSR_dateutils` without `var string`/`PChar` to the RTL (or straight from the generator), then a matrix entry for `FPC_UNICODE`.
2. **#208, Delphi POSIX64:** `empty_methods_handler` and `InvokeCall.inc` for x86_64 without Windows, `LongInt` width; needs the Linux64 RTL.

## Side finding

`TPSPascalCompiler.Compile` returns False **without any message** when `OnUses` rejects the name `SYSTEM`. Found while writing `upstream.i15`; no upstream issue, not fixed.
