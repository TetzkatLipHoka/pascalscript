# NexusDB series: independent check suite

Checks the roughly 690 fixes of the NexusDB series ([remobjects/pascalscript#325](https://github.com/remobjects/pascalscript/pull/325) to #333, ref `refs/pr/333`). The series itself brings no tests. The expectations come from the fix descriptions, not from a merge result. The same source runs on upstream, #333, the Workdir and the combined tree that adopted the series.

## Usage

The entry point is `NexusChecks.dpr`; the checks are in `chk_*.inc` (one file per area). Build like the other test programs, with the source tree in the search and include path:

```bash
C:/Delphi/12.3/bin/dcc32.exe -B -Q "-NSSystem.Win;Winapi;System;Vcl;Data" -I<tree>/Source -U<tree>/Source -E<out> -N<out> [-DPS_NATIVESTRINGS] NexusChecks.dpr
```

| Switch | Effect |
|---|---|
| (none) | all checks; a bug found reports `SKIP [bug: ...]`, exit code 0 |
| `-strict` | a bug found is `FAIL`, exit code 1 |
| `-only C24` | one check |
| `-list` | ids and titles |
| `-eval f.pas` | run a script with the host of the checks and show its output |
| `-timeout 30` | seconds per check, default 20 |

Each check runs in its own child process. A crash, a corrupted stack or a hang therefore affects only that check. A `SKIP` without `bug:` means that the check does not apply here (platform, missing API).

A line reads `FAIL: C24 f0c425e | Title [observation]`: id, commit of the fix list, title. In the source, the quoted fix line stands above each check.

To repeat the whole measurement:

```bash
python TestCases/NexusDB/measure.py <fork-clone> <empty-work-folder>
```

The script extracts the trees with `git archive` into the work folder, builds there and writes the raw outputs. A third parameter replaces the ref of the combined tree. Individual results of all configurations are in [matrix.md](matrix.md).

## Result

Status: Delphi 12.3, `-strict`, 328 checks. Workdir `6401752` and combined tree `8a101b6` (the commit that added ProbeNexusNonCore), both with `-DPS_NATIVESTRINGS`; upstream `20c4c18`, #333 `ffbea65`. Each cell is PASS/FAIL/SKIP. The letter of an id names the area: C compiler, U uPSUtils, R runtime, K call layer, D debugger, L DLL, B DB, P preprocessor, H Classes/DateUtils, V VCL, M components.

**Standard configuration** (on D12 the RTTI call path `InvokeCall.inc`):

| Area | Checks | Upstream 32 | Upstream 64 | #333 32 | #333 64 | Workdir 32 | Workdir 64 | Combined 32 | Combined 64 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Compiler | 132 | 13/115/4 | 10/119/3 | 127/1/4 | 128/1/3 | 21/110/1 | 18/114/0 | 122/9/1 | 123/9/0 |
| uPSUtils | 4 | 0/4/0 | 0/4/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 |
| Runtime | 71 | 12/59/0 | 10/60/1 | 67/4/0 | 66/4/1 | 14/57/0 | 14/56/1 | 66/5/0 | 65/5/1 |
| Call layer | 22 | 15/7/0 | 15/7/0 | 18/4/0 | 18/4/0 | 15/7/0 | 15/7/0 | 21/1/0 | 21/1/0 |
| Debugger | 9 | 4/5/0 | 4/5/0 | 9/0/0 | 9/0/0 | 5/4/0 | 5/4/0 | 9/0/0 | 9/0/0 |
| DLL | 7 | 2/4/1 | 2/4/1 | 7/0/0 | 7/0/0 | 2/4/1 | 2/4/1 | 7/0/0 | 7/0/0 |
| DB | 11 | 1/10/0 | 1/10/0 | 11/0/0 | 11/0/0 | 0/11/0 | 0/11/0 | 10/1/0 | 10/1/0 |
| Preprocessor | 20 | 3/17/0 | 3/17/0 | 20/0/0 | 20/0/0 | 4/16/0 | 4/16/0 | 20/0/0 | 20/0/0 |
| Classes/DateUtils | 17 | 1/16/0 | 1/16/0 | 17/0/0 | 17/0/0 | 4/13/0 | 4/13/0 | 17/0/0 | 17/0/0 |
| VCL | 23 | 2/21/0 | 2/21/0 | 23/0/0 | 23/0/0 | 6/17/0 | 6/17/0 | 22/1/0 | 22/1/0 |
| Components | 12 | 0/12/0 | 0/12/0 | 12/0/0 | 12/0/0 | 1/11/0 | 1/11/0 | 12/0/0 | 12/0/0 |
| **Total** | **328** | **53/270/5** | **48/275/5** | **315/9/4** | **315/9/4** | **76/250/2** | **73/253/2** | **310/17/1** | **310/17/1** |

**Configuration of the NexusDB hosts** (`-DPS_USECLASSICINVOKE -DPS_USESSUPPORT`, call path `x86.inc`/`x64.inc`):

| Area | Checks | Upstream 32 | Upstream 64 | #333 32 | #333 64 | Workdir 32 | Workdir 64 | Combined 32 | Combined 64 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Compiler | 132 | 11/120/1 | 8/124/0 | 131/0/1 | 132/0/0 | 21/110/1 | 18/114/0 | 122/9/1 | 123/9/0 |
| uPSUtils | 4 | 0/4/0 | 0/4/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 |
| Runtime | 71 | 11/60/0 | 9/61/1 | 69/2/0 | 68/2/1 | 15/56/0 | 15/55/1 | 68/3/0 | 67/3/1 |
| Call layer | 22 | 9/13/0 | 14/8/0 | 22/0/0 | 22/0/0 | 9/13/0 | 14/8/0 | 22/0/0 | 22/0/0 |
| Debugger | 9 | 4/5/0 | 4/5/0 | 9/0/0 | 9/0/0 | 5/4/0 | 5/4/0 | 9/0/0 | 9/0/0 |
| DLL | 7 | 2/4/1 | 2/4/1 | 7/0/0 | 7/0/0 | 2/4/1 | 2/4/1 | 7/0/0 | 7/0/0 |
| DB | 11 | 1/10/0 | 1/10/0 | 11/0/0 | 11/0/0 | 0/11/0 | 0/11/0 | 10/1/0 | 10/1/0 |
| Preprocessor | 20 | 3/17/0 | 3/17/0 | 20/0/0 | 20/0/0 | 4/16/0 | 4/16/0 | 20/0/0 | 20/0/0 |
| Classes/DateUtils | 17 | 1/16/0 | 1/16/0 | 17/0/0 | 17/0/0 | 4/13/0 | 4/13/0 | 17/0/0 | 17/0/0 |
| VCL | 23 | 2/21/0 | 2/21/0 | 23/0/0 | 23/0/0 | 6/17/0 | 6/17/0 | 22/1/0 | 22/1/0 |
| Components | 12 | 0/12/0 | 0/12/0 | 12/0/0 | 12/0/0 | 1/11/0 | 1/11/0 | 12/0/0 | 12/0/0 |
| **Total** | **328** | **44/282/2** | **44/282/2** | **325/2/1** | **325/2/1** | **71/255/2** | **73/253/2** | **313/14/1** | **313/14/1** |

How to read the numbers:

- In the NexusDB configuration, #333 passes everything except two checks (R23, R25). In the standard configuration the gaps in the RTTI path come on top, see "Bugs in the series".
- So far the Workdir has adopted only uPSUtils from the series, which can be seen in the uPSUtils row. The core of the series is still missing, which is why it is close to upstream.
- The combined tree is close to #333. The next section explains the remaining differences.
- Several consecutive runs gave the same verdicts for all checks.

## Combined tree vs. #333

The combined tree (`8a101b6`) fails 17 checks in the standard configuration and 14 in the NexusDB configuration, each on Win32 and Win64. **Not a single one fails because of the width of the script Char.** The causes were checked in the source, the proposals measured in a scratch copy.

| Checks | Observation | Kind | Cause and measured proposal |
|---|---|---|---|
| R49, B11, V11 | Reading an event property stops with "Could not call proc", all configurations | **Gap in the merge**, consequence of `PS_NATIVESTRINGS` | `uPSRuntime.pas:14854` takes `FindType2(btPChar)` as a raw pointer carrier. In native mode a script does not have this type. The adopted nil fix only turns the AV of the Workdir into a refusal. With `btPWideChar` in native mode all three pass. |
| C42, C72–C78, C83 | `if wb`, `b := wb`, `RB(wb)` and `[wb]` report Type mismatch, all configurations | **Tree rule, not the series:** the rule was there before the merge | `uPSCompiler.pas:4047` allows enums only with the same name (`p1.Name = p2.Name`, since the baseline `cd9f820`). Upstream and #333 allow any enum to any enum. The WordBool fixes of the series therefore have no effect. Delphi accepts `if wb` (measured). With `(p1.Name = p2.Name) or (IsBoolean(p1) and IsBoolean(p2))` all nine pass, and different enums stay separate. This is a decision about your strict rule. |
| R08 | `array of const` with an unset element: AV, standard configuration only | **Tree code without nil check** | `InvokeCall.inc:360` reads `elemIFC.aType.BaseType` without a check. The line comes from the tree's own `elemTypes` code, which #333 does not have. With a nil check, the check reports "Could not call proc" like #333, so it stays red as it does there. |
| R23, R25 | `b div i` and `c div i` | bug of the series, adopted with it | see "Bugs in the series", item 2 |
| R07, K20 | "Could not call proc", standard configuration only | limit of the series, adopted with it | see "Bugs in the series", item 3 |

With these three changes (carrier type, Boolean exception, nil check) the scratch copy gives 322/5/1 in the standard configuration and 325/2/1 in the NexusDB configuration, on Win32 and Win64. The second value is exactly that of #333. The copy is not in the repo, and `PascalScriptTestSuite` has not run on it.

The combined tree is better than #333 in one place: C11, K09, K10 and K16 also pass in the RTTI path, so item 1 under "Bugs in the series" is fixed there.

Because of the wide script Char, these checks already pass on the Workdir before the merge. There they prove nothing about the adopted fixes, because the ANSI conversion they check does not happen in native mode: C02, C34, C36, C46, C47, C49, H10–H12, R19, V13, V21–V23.

## Bugs that exist in the Workdir today

As of `6401752`, i.e. before the merge. What of this is still open in the combined tree is in the previous section. Sorted by severity. Measured on Win32 and Win64 in both configurations; deviations are stated. The ids lead to the exact observation in [matrix.md](matrix.md).

### 1. Crash, overwritten memory, hang with valid scripts

| Bug | Checks |
|---|---|
| **Only in the Workdir, upstream not affected:** Reading an event property via its helper (`e := sl.OnChange`) raises an AV. `uPSRuntime.pas:13424` fetches `FindType2(btPChar)`. Under `PS_NATIVESTRINGS` a script does not have this type, the return value is nil, and `CreateHeapVariant(nil)` reads the size of nil (measured: nil in the Workdir, set on upstream and #333). The fix of the series to `CreateHeapVariant` only turns this into a refusal; reading needs a carrier type that exists in native mode. | R49, B11, V11 |
| `SetLength` beyond the Longint size: the process dies from a heap overflow | R09 |
| `TStringStream.Create`, `TParser.Create`: AV from a jump to a stack address | H06, H07, H09 |
| Native routine calls back into the script and the stack grows: result and var parameters end up in freed memory and are lost | R32, K17, K18, K19 |
| `Include`/`Exclude` beyond the set size overwrites the next field; `ShortCutToKey` writes one byte past the variable | R16, R17, V04 |
| Index of type Int64 is truncated to 32 bits: writes `a[0]` instead of checking the bound | C48, C51, C52, R31 |
| `TParams.Create`, `TCollection.Create`, `TParam.AsBlob`: AV on first access | B01, H05, B10 |
| `case F.N of` (field of a record result): AV in `Compile` | C71 |
| `while F.N < 3` (field of a record result) reads the value once: endless loop | C69 |
| Call via a nil procedure variable restarts the main block: endless loop (upstream only in the classic configuration, in the Workdir in both) | R45 |
| Script procedure as a method: the native caller gets its record overwritten because the value parameter is not a copy of its own | R68 |
| `array of const` with an unset element: AV during cleanup (standard configuration) | R08 |
| Classic call path only: cdecl method gets Self in the wrong place, open array under cdecl/stdcall/safecall, Int64 result under cdecl without parameters, result without result pointer | K02, K05, K06, K07, K11, K21, K22 |

### 2. Host API: AV or hang with legal use

| Bug | Checks |
|---|---|
| `GetProcAsMethodN` of a host routine, script method called after the end of the script | R58, R59 |
| Class importer with `CreateAndRegister`/AutoFree: a second `LoadData` raises an AV | R63 |
| Stored native method that raises: AV instead of an exception in the script | R70, R71 |
| `CreateHeapVariant(nil)` | R65 |
| A resumed run ends paused, the next run goes past the end of the script; `Pause` in `RunProc` loses the rest of the routine; `RunProcP` with a record result returns garbage instead of zero | R60, R61, R66 |
| AV in `Compile` with a faulty script: `[nil]`, `a[nil]`, `s[nil]`, `s[1] := nil`, `Pos(nil, ...)`, `Length(nil)`, `Low(nil)`, `High(nil)`, `Include(s, nil)`, array element as a call without a result; `AddDelphiFunction` outside a compilation | C15–C23, C115, C132 |
| `1e5000` with unmasked FP exceptions: exception from `Compile` | C91 |

### 3. Wrong result without an error message

| Bug | Checks |
|---|---|
| Casts: `i := Byte(x)` gives 300, `g := Integer(c)` gives 4294967295, an empty Variant stays empty | C24–C28 |
| `Round`/`Trunc` beyond 32 bits: 705032704 instead of 5000000000 | C55 |
| Integer comparisons read the right side in the width of the left side: `Byte(0) < Integer(-1)` is True | C31, R12 |
| `div`/`mod` with mixed width or sign | C37–C39, R21–R26 |
| Negation and `not` in the wrong width: `-Byte(1)` is 255, `(-b) < 0` is False, `Ord(a) - Ord(b)` never negative | C32, C40, C41, C44, C45, C50, C53, C56, C57 |
| `for`: end value is recomputed on each iteration, start/end order wrong, `F.N` as a bound stops with Out Of Stack Range | C58, C59, C66–C68 |
| `Break` in try/finally or except keeps running; `Break` out of `with`/`case` leaves values on the stack, a local variable reads wrong afterwards | C60, C62–C64, R29, R30 |
| `High` of an enum with two values is 255; an enum cast keeps 32 bits; a constant expression reads the last instead of the first registration of a name | C03, C30, C43 |
| Unit text without a unit header: the main block of the program does not run | C119 |
| `with a[i].S, b[i].U` in a loop: the second pass stops with Null Pointer Exception | C118 |
| `Copy(c, 2, 1)` of a Char returns a character instead of empty; `UnixToDateTime` before 1899 is one day off | C33, H17 |
| Exceptions: `ExceptionParam` and `RaiseLastException` empty or without effect in the nested try of the handler; `Exit`/`Break` out of finally makes the exception reappear; a second finally is caught by its own except; the host handles the exception of a script routine, and the script continues in a broken state | R33–R41 |
| Dynamic arrays: self-assignment via a var parameter empties, `SetLength` to the same length keeps sharing, negative `SetLength` empties | R02, R03, R10 |
| Comparison Currency/Real and AnsiString/Wide wrong; text against a numeric Variant compares as text | R14, R15, R48 |
| `[wb]` for `array of Boolean`, `wb or WordBool(0)`, a failed `as` overwrites the target, a host set constant is modified, `#$1F600` is truncated | C76, C83, C99, C117, C93 |
| Win64 only: Currency constants lose decimal places, `Single` cast | C29, C35, C54, C96 |
| Published fallback stores an enum value outside the Delphi type, pushes a too-wide set through four bytes, empties an event that is written back | R55, R56, R69 |
| `TStream.Position`/`Size` truncated above 2 GB, `fmCreate` wrong ($FFFF instead of $FF00, according to the fix line exclusive creation in 13 Florence), virtual methods bypass the override | H01, H04, H13, H14 |
| VCL: `mrAll` constants wrong, `AutoHotkeys` accepts a value out of range, HelpContext at 16 bits, `TCanvas.Create` without a font | V01, V10, V16, V17 |
| `ptInput`..`ptResult` are bit masks instead of ordinals, `ptInput` reaches Delphi as `ptOutput` | B02 |
| Preprocessor activates the wrong code: `UNDEF` after two `DEFINE`, `(*)`, `(*$IFDEF*)` | P01–P03 |
| Preprocessor, other: tab as a separator, `{$DEFINE}` without a symbol, state after a rejection, `Defines` shares the list, line/column/position after an include, the scanner runs past the end of the text, `// ` at the end of an include, include with the same name | P05, P07–P10, P12–P15, P17–P20 |
| DLL: `DllGetLastError` after a load error, a refused call silently continues, `UnloadDll` does not reload, `@` in the library path | L01, L04–L06 |
| Debugger: `Pause` and `StepInto` without an idle call keep running and leave the debugger paused, position lookup per instruction (quadratic run time), `GetCallStack` does not list the main block | D01, D02, D06, D09 |
| TPSScript: bug in `SuppressLoadData`, old output after a preprocessor rejection, `Script := Script` empties, `Plugins` takes over the foreign collection, `TranslatePositionPos` ignores the position, compiling while a script is running, `SetCompiled` state | M01–M06, M08–M12 |

### 4. Valid script rejected, declaration missing

| Bug | Checks |
|---|---|
| **Only in the Workdir, upstream accepts it:** `if wb` and `b := wb` with `WordBool` report Type mismatch. Upstream allows any enum to any enum (measured: in Delphi, `if wb` takes the then branch) | C78, plus C42, C72–C75, C77 |
| `IUnknown`/`IInterface`, var parameters and procedural types with aliases; `Assigned` of a procedure variable and a dynamic array; var open array of native routines | C04–C12 |
| Run time stops with Type Mismatch or refuses the call: `Take([[e1]])`, `s := -v`, nested array constructor, comparison Integer/Real and Integer/Currency, `Include` of a Char, failed Variant array assignment, nil interface casts, array of records to open array | C88, C89, C107, R07, R13, R27, R46, R47, R50–R53 |
| `StrGet2` does not load, `nil.Free` stops, a script may not declare `Succ`/`Assigned`, `repeat ... until F.Done` with `Continue` fails without a message | R01, R06, C112, C113, C70 |
| Missing or wrong declarations: DB (`FilterOptions`, `ftSingle`, `TFieldChars`, `TFieldAttributes`, `TGuidField`, `AssignValues`, `TLookupList`), Classes (`TBits` default, `TParser.Error`, `CopyFrom`), VCL (`alCustom`, `ssTouch`, `PopupMenu`, `TScrollBar.Kind`, `TForm.Menu`, `lbVirtualOwnerDraw`, `BorderStyle`, `PixelsPerInch`, menus before StdCtrls) | B03–B09, H03, H08, H15, V02, V03, V05–V09, V12, V15, V20 |

### 5. Faulty script accepted, messages, leaks

| Bug | Checks |
|---|---|
| Compiles although wrong: `F("x").N`, `with F("x")`, `Exit(F())` discards the call, operand with an error, `[256]` and `[e1]` in open arrays, `[TObject.Create]` and `[v]` for class arrays, Char in an enum or byte set, literals and constants out of range, `for f(7) :=`, array bound beyond 32 bits, constructor for a static array, duplicate parameter and enum names, forward with different names, `TSizeConstraints.Create` | C79–C82, C84–C86, C90, C92, C94, C95, C97, C100, C101, C104, C106, C108, C110, C111, C114, R28, V18, H16 |
| Messages: `external` without a handler and reported twice, unknown name without the name, lexical error and forward in units, `uses System` imports twice, module name `System` sticks | C102, C105, C120–C122, C124, C125 |
| Leaks per rejected compilation: `AddTypeS`, computed index, `with` on two computed targets | C127–C129 |
| `AddClass`/`AddClassN` with a previously declared class and with a duplicate registration | C130, C131 |

## Bugs in the series itself

These items persist on #333. The checks have been re-verified; the Delphi behavior is measured where it is stated.

1. **Var open array in the RTTI path: AV (C11, K09, K10, K16).** The compiler fix allows `var a: array of T` for native routines; upstream rejected this at compile time. The call was updated only in `x86.inc`/`x64.inc`. `InvokeCall.inc:423` passes `btArray` as a single pointer, without data and High. In the standard configuration on D12 the rejection at compile time thus becomes an AV at run time, Win32 and Win64. Correct with `PS_USECLASSICINVOKE`. Fixed in the combined tree.
2. **`b div i` and `c div i` keep the type of the left operand (R23, R25).** `b: Byte = 10`, `i: Integer = -3`, `g := b div i` gives 253 instead of -3, `c: Cardinal = 10` gives 4294967293 instead of -3. Delphi 12.3 returns -3 in each case on Win32 and Win64 (measured). The fix lines only address reading the divisor; `mod` is correct (R22, R24). All configurations.
3. **Fixes that do not reach the RTTI path (R07, R08, K20).** Array of records to open array, `array of const` with an unset element and an event value as an argument of a native routine work only in the classic path. In the RTTI path the script stops cleanly with "Could not call proc". That is not a crash, but the fix lines do not mention the restriction.

Side findings on all trees, not caused by the series:

- `TPSScript.Compile` honors `SuppressLoadData` only in the preprocessor branch.
- The RTTI path looks up class and record results by name in the extended RTTI. If it does not find the type, it silently does not call the routine, and the result stays nil or empty.

## No evidence on upstream

These checks pass on upstream in all four configurations, so there they are no evidence of the bug. They stay as regression protection.

- **Control checks without a fix reference:** K01, K03, K04, K08, K12, K13, K14, K15, R54, R57.
- **Fix repairs a regression within the development of the series** ("the previous release", "since"): C65, C78, C87, R20, L02, L03.
- **Upstream already behaves correctly here, or the bug needs a situation that the check does not set up:** C61, C98, C103, C109, R42, R43, R44, R62, R64, D03, D04, D07, D08, P04, P06, P16, H02, V14, V19. B11 and R49 pass on upstream, but they prove the Workdir bug.
- **Evidence only on one platform or in one configuration:** C29, C35, C54, C96, R05 (Win64); C119–C121, C123, R45, K02, K05–K07, K11, K22 (classic or `PS_USESSUPPORT`, respectively); K21 (Win64 classic).

## What is left out

| Area | Fix lines | Checks | Left out, and why |
|---|---|---|---|
| Compiler + uPSUtils (f0c425e, d984b75) | 202 + 13 | 132 + 4 | Free Pascal lines and older Delphis. Lines that only name helper variables for the next entry. Attributes, name resolution across several modules, AnyString property getters, NaN folding. List growth under memory shortage, because there is no failing allocator. |
| Runtime (42ab35c) | 203 | 71 | Free Pascal lines, older Delphis, allocation failure paths, variables near 2 GB. Freeing orders that would need host events during freeing. Manipulated bytecode, debugger text. |
| Call layer (4866578) | 45 | 22 | About half concern only Free Pascal; `arm.inc`, `arm64.inc`, `powerpc.inc` cannot be built here. Records of 5–7 bytes and sets before 10.3/10.4 are not observable on D12 (K12, K13 as controls). |
| Debugger/Disassembly (a094458) | 12 | 9 | `uPSDisassembly` has only one line, for XE3–XE5. StepOver across a native routine is not checked. |
| DLL (dae50a7) | 13 | 7 | Free Pascal lines, `<utf8>` prefix before 2009, manipulated declaration bytes. |
| DB (41c1150) | 49 | 11 | Only what works without a data source. `MoveBy` overrides, `TBlobField` and lookups need a dataset. Plus about 30 Free Pascal lines. |
| Preprocessor (b5e78a8) | 20 | 20 | Module assignment in the line information for units; covered only indirectly via message positions. |
| Classes/DateUtils/std/ComObj (86293ed) | 46 | 17 | `uPSC_std` and `uPSR_comobj` have only Free Pascal lines. Positions beyond 2 GB in `TParser`, negative `ReadBuffer` length on Win64. `TResourceStream`, because it cannot be told apart without a resource. |
| VCL (6a5f527) | 44 | 23 | Everything with a window, handle or drawing. `BeginDrag`, `GetTextBuf`, clipboard, focus, shared adapters between controls. Only declarations and windowless objects, plus keystrokes and `ClientWidth`. |
| Components (8b5a0b2) | 40 | 12 | `GetCodeProps` and filling bound events in `uPSComponentExt`. Message positions of units via TPSScript. |

## What is not verified

- Only D12.3 Win32 and Win64. Not D7, FPC or other Delphis.
- The combined tree is measured as `8a101b6`. The three proposals are checked only with this suite, not with `PascalScriptTestSuite` and not on D7 or FPC. `btPWideChar` as the carrier ran on Win32 and Win64 without a crash; there is no leak check for it.
- V21 and V22 need code page 1252, otherwise they report SKIP. This machine has 1252.
- Expectations come from the fix descriptions. Only R22–R25 and the `if wb` behavior are measured against Delphi itself.
- The leak checks measure the growth over repeated runs, with a limit of 8 bytes per run. Smaller leaks stay invisible.
- D09 compares run times (factor 8 at flat cost, limit 24, fastest of three runs).
- The order in the severity list is my assessment, not measured.

## Addendum: state after the corrections

The tables above are the measured state `8a101b6`. After that, the following came into this repo:

- the Boolean rule (every Boolean type accepts every other one by its truth value, also mixed in `and`, `or`, `xor`, `=`, `<>`, checked against Delphi in `TestCases/Probe/ProbeBooleans.dpr`);
- the integer rule: operators compute in the type that Delphi uses instead of the left type (R23, R25, checked in `TestCases/Probe/ProbeIntOps.dpr`, generated by `TestCases/tools/gen_intops.py`, 2886 combinations against the compiler);
- in the Rtti path: the carrier `btPWideChar` when reading event properties (R49, B11, V11), an empty element in `array of const` as a nil pointer (R08), open arrays of records (R07), event values as arguments (K20, by reference on Win64);
- a leak check for reading events (329 checks).

| `-strict` | PASS | FAIL | SKIP |
|---|---:|---:|---:|
| D12.3 and D13.2, Win32 and Win64, standard | 328 | 0 | 1 |
| D12.3, Win32 and Win64, classic | 328 | 0 | 1 |

`TestCases/tools/matrix.py` repeats this acceptance run including the suite and the probes, also on D7.

Not a bug, but worth knowing: every script routine that was once assigned to a native event leaves a record of 12 bytes (Win32) or 24 bytes (Win64) per run and routine. The series intentionally never frees it (`PFree`), so that an event that outlives the script is cleanly rejected instead of jumping into nowhere. Measured on this tree and on `refs/pr/333`.
