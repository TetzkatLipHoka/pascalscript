# Release notes

## Changes against upstream master 20c4c18

This tree is an altered version of RemObjects Pascal Script ([upstream](https://github.com/remobjects/pascalscript)).
Its history starts on upstream's master 20c4c18. The first commit after it brings in an earlier extended tree;
the commits after that are the work since. The notes below summarize what all of them change against upstream.
"Measured" means compared with the same code compiled by the named compiler.

## 1. Compatibility

Everything here can change how an existing script compiles or runs, or how an existing host behaves. Each item
says what changed, why, and how to get the old behavior where a switch exists.

### Defaults in `Source/PascalScript.inc`

- **Native strings (`PS_NATIVESTRINGS`, defined).** Upstream has no such define: on Unicode Delphi a script's
  `string`, `Char` and `PChar` are Ansi types there. Here they are the host compiler's `string`, `Char` and
  `PChar`, and so are `TbtString`, `TbtChar` and `TbtPChar` in the host API. Host code that declares engine
  callbacks with `AnsiString` where the engine passes `tbtString` has to use `tbtString`. `AnsiString`,
  `AnsiChar` and `PAnsiChar` stay script types of their own. The bytecode does not record how wide its
  characters are, so compiler and run time must be built with the same setting. On Delphi 7 and on Free Pascal
  without `FPC_UNICODE`, `string` is Ansi and nothing changes. Old behavior: remove the define.
- **`/` of two integers is a real (`PS_DELPHIDIV`, defined).** `7 / 2` is 3.5, in a constant too, as in Delphi.
  Upstream leaves the define off, so there `/` of two integers divides as `div` does. With the define, `div` of
  a real is a compile error (Delphi's E2015) and `1 / 0` as a constant compiles (INF). Bytecode compiled before
  keeps its meaning: the change is the compiler's. Old behavior: remove the define.
- **Script units (`PS_USESSUPPORT`, defined).** Upstream leaves it off. It enables script units in a `uses`
  clause and the lookup of a name by the unit that declares it. Old behavior: remove the define.

### Bytecode build 24

- **A newer build.** The compiler writes build 24. Upstream's run time (build 23) refuses such a file as an
  invalid header. This run time still loads builds 12 to 24.
- **Records are aligned as Delphi lays them out.** A script's record had its fields side by side. Now each field
  sits on its type's alignment and the size is rounded up to the largest one, as the compiler that built the run
  time does it (Delphi and Free Pascal differ for sets and for Extended on Win32; measured on 21 mixed records).
  `packed` keeps the fields side by side. `SizeOf` of `record a: Byte; b: Integer; end` is 8, not 5. A host
  record that Delphi declares `packed` must be declared `packed` to the script too (`AddTypeS`). Records in
  bytecode of earlier builds load as packed, as their compiler laid them out. `AddRecordWithRTTI` registers a
  record with gaps as a record and one without as a packed record. Old layout for new code: declare the record
  `packed`.
- **`const` parameters are known at calls into native code.** The compiler kept nothing of `const` and passed
  such a parameter as a value. Under cdecl, stdcall and safecall, Delphi Win32 pushes a record above 4 bytes and
  a Variant whole when they are values and passes them by reference when they are `const`. Each call layer served
  one of the two, and under stdcall the wrong one left the stack wrong. Now both layers pass them as Delphi does,
  and Free Pascal's calls follow what Free Pascal's own code passes (measured on Win32, Win64 and Linux). A host's
  declaration (`AddDelphiFunction`, `RegisterMethod`, a DLL import) must say `const` exactly where the native
  routine does.
- **`div` and `/` of a Variant.** `div` with a Variant result has an operation of its own, which divides with
  Variant `div`. `/` of a Variant always divides as a real, as Delphi does: `7 / 2` of two Variants is 3.5, it
  was 3, and a custom Variant (BCD) is asked for the division (upstream issue #2). Bytecode of earlier builds
  keeps the old rule.

### Operators and types

- **Integer operators compute in the type Delphi computes them in.** The result took the left operand's type: a
  Byte `100 * 7` was 188 where Delphi gives 700, a Byte `10 div -3` was 253. Now an operation is an Integer up to
  32 bits; a Cardinal stays one with an unsigned operand and becomes an Int64 with a signed one; a 64-bit operand
  wins; a literal >= 0 counts as unsigned; the product of two narrow unsigned operands is a Cardinal; a shift
  keeps its left operand's type. Constants fold in the same types (`Byte(255) + Byte(7)` was 6), a hex literal
  past `High(Int64)` is a UInt64, `Succ` and `Pred` of a small integer are Integers. `div` and `mod` of an Int64,
  Integer, SmallInt or ShortInt by a UInt64 are unsigned, as on Delphi 13.2. A narrow destination still
  truncates on assignment. Measured: 2886 combinations against Delphi (`ProbeIntOps`). Free Pascal and dcc64
  before 10.2 compute some of these natively otherwise; the script keeps to Delphi 13.2. No switch.
- **Boolean types take each other by their truth.** `Boolean`, `ByteBool`, `WordBool` and `LongBool` are
  assignment compatible, and `and`, `or`, `xor`, `=` and `<>` with a Boolean on one side take the truth of both
  sides and give a Boolean, as in Delphi. A constant cast to a Boolean type is its truth. A Variant goes into a
  Boolean by its truth; a `ByteBool`, `WordBool` or `LongBool` goes into a Variant as a Boolean. No switch.
- **Enumerations of different types do not mix.** Upstream lets any enumeration take a value of any other. Here
  only the same type does, as in Delphi; the Boolean types are the exception above. No switch.
- **An object and an integer pass for each other only in a cast** (upstream issue #71). Upstream accepted an
  object as an integer argument, `5` as a `TObject` argument, `i := o` and `o := i`. Now that is a type mismatch,
  as in Delphi; `Integer(o)` and `TObject(i)` work. No switch.
- **`Pointer` follows Delphi.** Scripts have a `Pointer` type of its own (upstream declares none for scripts). It
  takes `nil`, a P-char, an object and a dynamic array; `=` and `<>` compare it with any pointer; `Pointer(i)`,
  `Integer(p)`, `Pointer(o)`, `TObject(p)`, `Pointer(s)` of a string and `Pointer(a)` of a dynamic array are
  casts as in Delphi. A number needs a cast: `p := 5`, `i := p` and `p + 1` are type mismatches. A `var`
  parameter of type `Pointer` takes a `Pointer` only. A host's `array of Pointer` parameter is an open array of
  `Pointer` and takes an array of pointers or a constructor of them (`[p, Pointer(o)]`); it was an array of
  Cardinal, or of a 64-bit integer on 64-bit targets, which took neither. No switch.
- **Variant and character conversions.** A Variant assigned to a narrow integer raises when the value does not
  fit, as in Delphi. Integers go into a character as Delphi casts them.
- **Character literals up to `#255`.** `#n` from `$80` to `$FF` is the byte n for an `AnsiChar` and an
  `AnsiString` whatever the code page, and for a wide target the character the source's code page has for that
  byte: `#$80` is U+20AC under code page 1252. It was the code point, narrowed through the ANSI code page. A wide
  character constant assigned to an `AnsiChar` narrows best fit, as Delphi does (W1061). A Byte converted to a
  `WideChar` is its ordinal; it was widened through the code page on Free Pascal and Delphi 7. Measured with
  Delphi 13.2 under code pages 1252, 65001 and 1251, and Free Pascal on Linux.
- **`PChar(s)` in an Ansi build is `s`'s own buffer.** Where the script's `PChar` is the Ansi one (Delphi 7, or
  any build without native strings), an argument `PChar(s)` was copied up to its first #0, so what the callee
  wrote (`GetWindowText(h, PChar(s), n)`, `StrCopy`) never reached `s`. Now the callee gets `s`'s buffer, as from
  Delphi 2009 on.

### Calls into native code

- **A call the layer cannot make is an error.** On the `System.Rtti` path a routine returning a class, record or
  static array whose type was not found by name was not called at all, and the call still answered True. A class
  result now always works and an unmanaged record or static array goes by its size. A managed one whose type is
  not found fails with "Could not call proc", which a script can catch. An interface method the call layer
  refuses is an error too; it passed in silence.
- **`RegisterVirtualMethod`** of a routine that is not in the VMT makes the import refuse the class; it called
  the first virtual method. A dynamic method is found in the dynamic method table and called through the object's
  class (upstream issue #275).
- **Script methods as native events on Free Pascal.** On Free Pascal Win64 and Linux x86_64 a script method
  assigned to a native event now runs. Before, the event got a method that did nothing, or none.

### Run time and host API

- **`TPSExec.GetVar`** returns the variable's number, which `GetVarNo` takes. It returned the variable's place
  among the exported ones.
- **After an uncaught exception** the run stays paused for the host to look at, as before, and the new
  `TPSExec.EndedOnError` tells this from a pause. The next `RunScript` starts anew instead of resuming behind the
  fault with the stack gone.
- **After a handler took an exception**, `ExceptionParam`, `ExceptionProc` and `ExceptionPos` are cleared, as
  `ExceptionType` was.
- **`TPSScript.Compile` reports a load that fails** (upstream issue #100). It returned False and left the error
  in the executor. Now the error is among `CompilerMessages`, at no place in the script, and names the routine
  and its library (`Cannot Import FindWindowA from user32.dll2`, a class method as `Class.Method`) instead of
  the raw declaration. `Compile` without the preprocessor no longer loads when `SuppressLoadData` is set, and
  `Execute` no longer loads a second time.
- **Preprocessor.** On Win64 the predefined symbol is `WIN64`, not `WIN32`. Comparisons with `CompilerVersion`
  had their operands swapped. `$IF` reads an expression with Delphi's precedence (`NOT`, `AND`, `OR`/`XOR`,
  then one comparison) of `DEFINED(name)`, `True`, `False`, `CompilerVersion`, `RTLVersion` (not on Free Pascal),
  numbers and parentheses. A name it does not know goes to `OnProcessUnknowDirective` and is refused unless the
  host takes it; `CompilerVersion` against an unknown name was false. The host's `Defines` no longer replace
  the predefined symbols.

### Import units

- **The import units are generated** (see section 4). The old entry points stay (`SIRegister_Classes`,
  `SIRegisterTStrings`, `RIRegisterTComponent`, `RIRegister_Menus_Routines` ...). An overload keeps the run time
  name the hand-written unit bound it by, so bytecode compiled with those units still loads.
- **Registration order no longer matters.** Each library registers the libraries its members name, once each
  (Forms registers Menus, Classes registers Std), and a library registered twice registers once.
- **Routines of the class libraries** (Classes' `Point`, `Rect`, `Bounds`, Menus' `NewItem` ...) are registered
  on the run time side by `RIRegister_<Unit>_Routines(Exec)`. The `TPSScript` plugins and `uPSStdLib` call
  them; a host that registers the libraries by hand has to call them too.
- **Overloads as in Delphi.** The generated units register Delphi's overloads, and a call takes the one Delphi
  takes. A call Delphi finds ambiguous is ambiguous here too.
- **A value outside an enumeration or a subrange** is refused with `ERangeError` where native code gets it, by
  a property setter or a method parameter, as Delphi's range check does: the VCL indexes arrays by such values
  (`TEdit.BorderStyle := bsSizeable`).
- **Two constants of one name:** when two libraries register one, the later registration wins, as a later
  unit's does in Delphi (StdCtrls' `ssHorizontal` after Classes').
- **A class whose constructors a script can call none of** (`TCollection`) gets a `Create` that raises
  `EInvalidOperation`.
- **DB follows Delphi's declarations:** `TIndexOptions`, `TProviderFlags` and the like are sets, `TBlobData` is
  bytes from Delphi 2009 on, `TLookupList` is abstract from Delphi 2009 on (a script that creates one gets
  Delphi's warning and `EAbstractError`; the list is `TDefaultLookupList`).
- **ComObj** leaves `TGUID`, `HResult`, `StringToGUID` and `GUIDToString` to SysUtils where SysUtils is
  registered.
- **Dialogs' button sets** (`mbYesNoCancel`, `mbOKCancel`, `mbAbortRetryIgnore` ...) are constants of
  `TMsgDlgButtons` with Delphi's values. The hand-written `uPSI_Dialogs` registered them as LongInts, which no
  `MessageDlg` call took; a script that used them as integers no longer compiles. `CreateMessageDialog` calls the
  overload it names; on Delphi 2009 and from 10.4 on it called another and crashed.
- **Mask's `mMskAlphaOpt`** is Delphi's `'l'`; `uPSI_Mask` had `'L'`.
- **Removed:** `uPSI_IBX` (InterBase Express), which compiled on none of the listed compilers: it was written for
  an IBX that is no more. `unit-importing/Import`, the importer's output from the IFPS3 days, which used units
  that are long gone; the plugins in `Source` and `Source/ThirdParty` replace it.
- **`StrictPropertyRegistration`** (new, off by default): the compiler refuses a property of a type it does not
  know and a method declaration it cannot parse, instead of dropping them. `RegisterPublishedProperty` answers
  False for a type scripts do not know.

## 2. Language and compiler

- **Overloads.** A host routine, method or constructor registered with the directive `overload` joins the
  others of its name (in a class up to the first ancestor that declares the name without `overload`). A script's
  routines declared `overload` form a group too; Delphi's refusals hold. A call takes the overload Delphi takes,
  measured on Delphi 13.2: an exact type first; an integer constant the smallest type that holds it, signed
  before unsigned; an integer before a real; a character before a string; a Variant last; open arrays by their
  element type; strings by the width of their characters; a class argument the parameter of its nearest
  ancestor; a set constructor only a set its elements fit; a host class's own method before an ancestor's that
  fits as well (measured on Delphi 7, 13.2 and Free Pascal). A tie is ambiguous. An overload after the first is
  bound by `TPSRegProc.ImportName` (`Name$2` unless the host gives one) and a script's is exported as `NAME$n`,
  so `GetProc` and `ExecuteFunction` find the first by its name. `@P` of an overloaded script routine into a
  procedural type is the overload that fits the type (Delphi takes the first one).
- **Default parameter values** in a host's declarations and a script's: a constant, `nil` or a set constant
  after `=`; a call that leaves it out gets it. The value is filled in at the call; the bytecode is unchanged.
- **Enumerations with values:** `type TE = (a = 1, b = 5, c, d = -2)`, sized as Delphi sizes them (1, 2 or 4
  bytes, at least what `$Z1`/`$Z2`/`$Z4` or `$MINENUMSIZE` asks), `TE.a` through the type, `$SCOPEDENUMS ON`,
  `Low` and `High` folded as members. A host sets `ScopedEnums` and `MinEnumSize` on the compiler.
- **Static members of a host's types:** `class function ... static`, `class property` and `class var`
  (`AddClassProperty`), named through the type, a descendant, a value or a `with`.
- **Members of a value of a host's type:** record methods and properties (`AddTypeProperty`) and helpers of any
  type (`function string.Trim: string`), bound by the name `TYPE.NAME`; on a variable, an element, a field, and
  through a temporary on a function's result, an expression, a constant or a literal.
- **Variant records**, in a script and in `AddTypeS`: `case [Tag:] Type of ...`, nested, packed, with or
  without a tag, laid out by the rule of the compiler that built the run time (measured on Delphi 7, 2009, 10 to
  10.3, 12.3 and 13.2 and Free Pascal 3.2.2).
- **`with TFoo do`**: a class type as a `with` subject; its class functions, class properties and class vars are
  read and written by their bare names.
- **`goto` out of `for`, `while`, `repeat`, `case` and `with`**, as Delphi 13.2 takes it; the jump pops what
  those statements keep on the stack (upstream issue #16). Out of `try` and into such a statement stay refused.
- **A field or element of a call's result or of a host's constant** reads as in Delphi: `F.i.a`, `F[1].a`,
  `CHostRec.a`, `CHostArr[2].a`. Writing one stays an error, as in Delphi. A host's constant of a P-char is
  `nil`; one of a record, array, class, pointer or Variant is a zero value.
- **`Result`** names a function's result only; a procedure's parameter or local, and a global, may be named so,
  as in Delphi.
- **`packed`** in type declarations.
- **Also:** `Inc` and `Dec` of characters; `Include` and `Exclude` with any integer (a value past the set is not
  in it); an interface method without a calling convention; `Succ`/`Pred` and `Low`/`High` of enumerations as
  members.
- **Preprocessor:** `$IF` expressions and `$ELSEIF` as in Delphi (see section 1); a skipped block is not read,
  so `{$IFDEF FPC}{$MODE DELPHI}{$ENDIF}` preprocesses; the NexusDB series' fixes (tokens placed where they
  start, `(*$` opens a directive, line information per module); positions in characters, not bytes, with wide
  strings.

## 3. Run time, call layers and platforms

- **Loader.** No exception leaves `LoadData` on damaged data: lengths and counts past the image are refused
  before use, a value larger than the stack is `erOutOfMemory`, another build number `erVersionError`. Build 22
  files with a static array now load (upstream refuses them too), and the DLL import of build 22 reads one flag
  byte, not two. `TPSExec.BuildNo` says which build was loaded.
- **The `System.Rtti` call layer** (`InvokeCall.inc`): dynamic arrays by value and as results, records and static
  arrays by value, open arrays of records and of AnsiString, a var open array, `array of const` through the
  classic layers' buffer, sets above 4 bytes on Delphi 10 to 10.3, event values as arguments, results by size.
- **Both call layers:** a `var` parameter of a method type; P-chars in record and static array results and in
  var open arrays own their text afterwards; `const` records and Variants (section 1). Under `register`,
  `x86.inc` takes a small static array result from EAX, a 3-byte or managed 4-byte record through the hidden
  pointer, and a method result. Published properties take Currency, AnsiString and PAnsiChar.
- **Free Pascal Win32 and Win64:** records, managed records and methods passed as Free Pascal passes them
  (measured in its own code); a script method as a native event on Win64, through a stub with unwind data.
- **Free Pascal on Linux x86_64** (first built here): calls from script to native code under System V, from
  upstream PR #324 (Extended, Currency, records of up to 16 bytes in registers by their eightbyte classes) and
  corrected by the call matrix (methods, packed and managed records, sets, `const` records of class MEMORY under
  cdecl); a script method as a native event (`x64sysvhandler.inc`); `Extended` constants in their 10 bytes; the
  x87 control word masked with MXCSR; interface methods compile there (upstream issue #121); the DLL import
  (`uPSR_dll`) builds there, which upstream's had and this tree's had lost. What the platform
  has: `THandle` is a Longint, `DriveDelim` is empty, `GetFileSize` asks `FindFirst`, the Windows-only SysUtils
  routines are left out.
- **`FPC_UNICODE`:** the core units build (from upstream PR #324). `uPSR_SysUtils` and `uPSR_dateutils` do not
  yet; nothing runs scripts in that mode.
- **ARM:** `arm.inc` returns a class (upstream issue #120). Changed by reading only; no ARM target is built.
- **Compilers:** the units build on every compiler the README lists; routines and constants a compiler's RTL
  lacks are guarded with `{$IF Declared(X)}` and left out there.
- **The NexusDB series** (upstream PRs #325 to #333, about 690 fixes) is merged into every part: among others a
  stack in chunks, the exception state, parser positions at the token start, the preprocessor, debugger,
  components, DLL import and import libraries. Where it assumed a one-byte script `Char` it was adapted. Not
  taken: a P-char assigned from a P-char sharing the pointer; here a P-char slot owns its text.

## 4. Import libraries

- **Generated.** `Generator/emit.py` writes the `uPSC_*`/`uPSR_*` units from one model of what Delphi 7, 2009,
  10 to 13.2 (Win32 and Win64) and Free Pascal 3.2.2 (Win32, Win64, Linux x86_64) declare, 21 spaces, each
  declaration under the `{$IF}` guard of the spaces it is in. Libraries: Math, SysUtils, the date and time library
  (DateUtils and the date and time of SysUtils), StrUtils, ComObj, Std, Classes, Graphics, Menus, Controls,
  Forms, StdCtrls, ExtCtrls, Buttons, Grids (new: `uPSC_grids`, `uPSR_grids`), DB, SynEdit (new:
  `uPSC_SynEdit`, `uPSR_SynEdit`, plugin `uPSI_SynEdit`), and IniFiles, Registry, Mask and Dialogs (new
  `uPSC_*`/`uPSR_*` units; on Free Pascal fcl-base's IniFiles, fcl-registry and the LCL's MaskEdit and Dialogs). On Free Pascal the VCL libraries are the LCL of
  Lazarus 4.8. SynEdit comes from the line each compiler has: the classic one for Delphi 7 and 2009, VSoft's
  fork from Delphi 10, Lazarus' for Free Pascal. `build.py` builds each library in each of its spaces,
  registers both sides and loads a script that uses each member.
- **Binding.** A routine is bound per overload through a typed procedural constant, so no `@Name` can pick the
  wrong overload. A class member goes through a wrapper of a subclass that calls it as Delphi code does: the
  exact overload, through the VMT where it is virtual. An RTL routine whose code is wrong is bound through a
  bridge (LnXP1 on Delphi Win32, DateTimeToUnix on Delphi 7 and 2009).
- **What is left out** is listed per library in `Generator/loss/`, each with its reason.
- **SysUtils and DateUtils:** the routines with `TFormatSettings` are overloads of their names, as in Delphi.
  The `...S` names an earlier version of this tree gave them (`DateToStrS`, `FloatToStrS` ...) are no longer
  script names; the run time still registers them, as the import names of the overloads, so bytecode compiled
  with them still loads. `TFormatSettings` and `TEraInfo` are
  registered once, with Delphi's gaps. `StrAlloc`, `AnsiStrAlloc`, `WideStrAlloc`, `StrBufSize`, `StrNew` and
  `StrDispose` run on the script's side: a script's P-char is a text it owns, so a buffer of n characters is a
  text of n - 1 characters #0 (`StrBufSize(StrAlloc(16))` is 16, as in Delphi), and `StrDispose` leaves the
  text to the script.
- **Plugins:** `uPSI_IniFiles`, `uPSI_Registry`, `uPSI_Mask` and `uPSI_Dialogs` are thin units around the
  generated libraries now. Each keeps every entry point it had (`SIRegister_*`, `RIRegister_*`, `TPSImport_*`,
  `Register`), and the run time names their old compile sides gave members and overloads stay registered, so
  bytecode compiled with them still loads (`sec_hostplugo` loads it). They build on Free Pascal now; there the
  LCL has no `TPrintDialog`, `TPrinterSetupDialog` and `TPageSetupDialog`, so their entry points are left out.
  What they import against the hand-written units: IniFiles 80 members (was 39), Registry 153 (63), Mask 67
  members and 14 routines (5 and 4), Dialogs 247 members of 36 classes and 73 routines (75 of 10 and 10).
  `TPSImport_Registry` registers Registry's routines too (Delphi 12.3 on).
- **`uPSI_JvMail`** builds again on Delphi 7, 2009 and 10 to 13.2 with the JCL and JVCL; it registered a helper
  method its class helper does not declare.
- **DLL import** (from the NexusDB series): a quoted library name may hold an `@`; a failed call or load reports
  through `DLLGetLastError`; `UnloadAll`; `UnloadDLL` forgets a failed load.
- **`uPSStdLib`** resolves a script's `uses` to these libraries; the VCL, DB, ComObj, Registry and IniFiles are
  opt-in by `PS_STDLIB_*` defines (see README). With `PS_STDLIB_VCL` it also registers Grids, Dialogs and Mask,
  and on the run time side StdCtrls' routines. It takes the generated units directly, so it needs no
  `Source/ThirdParty` on the path.

## 5. Host, debugger and tooling APIs

- `TPSExec.EndedOnError`: True from an uncaught error until the next run or `Clear`; a `Stop` leaves it.
- `TPSExec.BuildNo`: the build `LoadData` took.
- `TPSCustomDebugExec.HasCodeAtRow(Row, Fn)`: whether a source row has code, for placing breakpoints.
  `LoadDebugData` answers 0 for damaged data; variables are found by name whatever the case; stepping leaves the
  line it paused at; the call stack and the current position as in the NexusDB series.
- `TPSPascalCompiler`: `StrictPropertyRegistration`, `ScopedEnums`, `MinEnumSize`, `AddClassProperty`,
  `AddTypeProperty`, `AddType(Name, TypeInfo)`, `AddRecordWithRTTI`. `TPSRegProc.ImportName` and `SelfType`,
  `TPSParameterDecl.IsConst`, the import name of `RegisterMethod`.
- `TPSScript`: load errors among `CompilerMessages`; `AddFunction` registers by the import name; nothing
  compiles or loads during a run.
- `Tools/IFPS`: an object model of compiled bytecode (builds 12 to 24, Ansi and Unicode, x86 and non-x86
  Extended), `psdasm` and `psasm`, whose text assembles back to the same bytes. Ported from IFPSTools.NET (MIT).
  `MegaSuite -bcdump <dir>` writes every bytecode the suite compiles.
- `uPSDisassembly` names the new Variant `div` operation (`DIV`) and shows `IN`, `IS`, `NOP` and constants of
  Currency, the Ansi types, UnicodeString and sets.

## 6. Upstream issues and pull requests

Issues fixed, as `Docs/UpstreamTriage.md` lists them, each with a test `upstream.i<n>`, another named test or a
build:

- #2 BCD Variant: `/` of a Variant divides as Delphi does (bytecode build 24).
- #6 PChar bug, also on Delphi 7 in Ansi mode.
- #8 an event assigned to `TDataSet.OnNewRecord`.
- #9 `SIRegisterTPARSER` declarations (`Error(Ident: string)`, `TokenInt: Int64`).
- #12 the calculation of the TestApp sample.
- #13 labels and `goto`, also after `uses`.
- #14 `TBits` methods.
- #15 the position of "period expected" behind the preprocessor.
- #16 `goto` out of loops, `case` and `with`.
- #19 builds with Free Pascal for Win64.
- #20 `TDataSet` navigation (`First`, `Last`, `Next`, `Prior`, `MoveBy`, `EOF`, `BOF`).
- #21 Int64 variables up to `$7FFFFFFFFFFFFFFF`.
- #27 Unicode string concatenation.
- #33 `array of const` parameters on Free Pascal.
- #35 a field of a record property of a class.
- #71 an object and an integer only in a cast.
- #85 `TDrawItemEvent` registered.
- #88 `TFileStream` on Free Pascal.
- #100 a message when a DLL or routine cannot be imported.
- #110 the `PWideChar` type.
- #112 `TDateTime` on Linux (it gave NAN).
- #120 a class result on ARM (by reading only).
- #121 an interface method as a statement ("assignment expected"), also on Linux.
- #132 `RaiseException` without a resource leak.
- #136 Free Pascal builds and runs the reported script (parts 1 and 2 of the issue).
- #143 invalid pointer operation in `TPSScript.OnFindUnknownFile`.
- #145 PWideChar, PChar and string into a W routine (`MessageBoxW`).
- #150 open arrays on Free Pascal x64.
- #154 constructors on Free Pascal 3.
- #198 dynamic array results on Free Pascal.
- #246 `packed` records (`bitpacked` stays a feature request).
- #255 a property of an unregistered type is reported instead of dropped in silence (opt-in).
- #275 a dynamic method registered with `RegisterVirtualMethod`.
- #279 the unit importer (`unit-importing`) builds on Delphi 7, 2009 and 10 to 13.2; on Unicode Delphi it failed
  in `bigini.pas`, on 12.3 and 13.2 also in `ParserU`. Its parser is unchanged.
- #286 Delphi 7 builds and runs the suite; `TPSDebugExec` translates a bytecode position to a line.
- #296 `array of const` with items of registered `TStrings`, Win32 and Win64.

Pull requests taken in:

- #321 (Vizit0r): a procedural result is stored in the layout of a script's procedural value, so the script can
  call it.
- #322 (Vizit0r): sets whose script and Delphi sizes differ no longer read or write past the variable.
- #324 (dkounal), Free Pascal on Linux x64: the System V calls and method handler, the `FPC_UNICODE` defines.
  Not taken: its `const` flag (bytecode build 24 has its own), its guard for a dynamic array by value (it fails
  312 call tests on Free Pascal Win64), its dunit runner.
- #325 to #333, the NexusDB series, merged three-way (see section 3).
- Already present in this tree: #299 (`StrToFloat` for Delphi on Linux), #281 (`.gitignore`), #210
  (`RegisterMethodName`, `RegisterPropertyNameHelper`).
- The fork's own pull requests to upstream named in the history: #300 (`ProcessUses` restores the module and
  parser on an error), #301 (dynamic arrays on the `System.Rtti` path), #307 (`StrictPropertyRegistration`),
  #311 (`AddType` from type information, `AddRecordWithRTTI`), #313 (no `Inc`/`Dec` of a Variant on Free
  Pascal), #314 (`packed` in type declarations), #315 (dynamic arrays by value on Free Pascal 3 for x64).

## 7. Tests

- **MegaSuite** (`TestCases/Mega`): one observed string per test. Expected values come from the same statements
  compiled by Delphi 13.2 (Win32 and Win64), or are pinned from the engine where Delphi cannot judge. Whether
  Delphi and the script agree on accepting a statement is measured too; where they differ the case is listed in
  `conformance.md`. Areas: the language, every operator on every pair of base types, the interpreter and loader
  (with bytecode made by hand), every way of calling between script and native code, the import libraries
  against the native routines, the host side (components, VCL, LCL, SynEdit, DB, debugger, preprocessor), and
  each open upstream issue a script can show. `-dirty` fills new and freed memory with garbage, `-leaks` reports
  what a test leaves on the heap, `-strict` fails a known test that passes. As of "MegaSuite on Linux x86_64:
  what the platform answers otherwise is written as such", a run counted 63922 tests on Delphi 13.2 Win32,
  64085 on Win64, 61845 on Delphi 7 and 60948 on Free Pascal Win32. Line coverage of the library over all test
  programs was 95 % on Delphi 12.3, both call layers (measured 2026-11-07, per the suite's README).
- **Linux x86_64:** the whole suite with Free Pascal 3.2.2 and the LCL on gtk2, 62721 tests, 0 failed, on a
  dirty heap too (as of "Linux measured again: an open array of Pointer takes pointers; uPSR_dll builds on Unix").
- **NexusChecks** (`TestCases/NexusDB`): 328 checks derived from the fix descriptions of the NexusDB series, not
  from a merge result. On Delphi 12.3 Win32 with `-strict` upstream 20c4c18 passed 53 of them. They pass on all
  17 Delphi configurations of the matrix (as of "Tests: no tool leaves the VCL's global atoms behind").
- **Probe programs and older test programs** (`TestCases/Probe`, `TestCases/*.dpr`), among them
  `PascalScriptTestSuite`.
- **The matrix:** `matrix.py` builds and runs all of these on Delphi 7, 2009, 10 to 13.2 (Win32 and Win64),
  Delphi 12.3 with the classic call layer and Free Pascal 3.2.2 Win32 and Win64, with rounds on a dirty heap.
  The full matrix and the Linux suite are green as of "The LCL's routines at Free Pascal's run time; overloads
  by class and by set as in Delphi".
- **Bytecode:** `IFPSCheck` round-trips compiled bytecode through the object model and its text, and gives
  `LoadData` some 35000 malformed files. 157245 MegaSuite bytecode files of six configurations round-tripped
  byte and text identical; `LoadData` raised no exception and did not crash on any configuration.
- **Generator:** `probe.py` checks what the model says of each unit against the compiler it came from (139871
  checks over 332 units); `build.py` builds every generated library in each of its spaces.

## 8. Known limitations

- **Differences from Delphi.** `TestCases/Mega/conformance.md` lists every measured difference with its
  statement. Among what scripts still refuse: inline variables, generics, `for ... in` (upstream issue #52),
  nested routines, local types, local constants (#74), `on E: Exception do` in `except`, `raise ... at`,
  `Exit(value)`, `for` over characters, a set of `Char` where `Char` is wide, a variable in a set constructor
  (`[i]`), comma-separated array indexes, untyped `var` and `const` parameters, `array of const` parameters of
  script routines, record pointer types (`^T`), `bitpacked` (#246), a P-char from a `Pointer` without a cast,
  `Ord` in an enumeration value's expression, a set of an enumeration whose `Low` is 8 or more, a PChar or
  procedural field in a variant part. Among what scripts accept and Delphi refuses: an Integer assigned to a
  Boolean, missing semicolons between some statements. `@P` of an overloaded script routine takes the overload
  that fits, where Delphi takes the first one.
- **Calls.** A record with managed fields passed by value (not `const`) under cdecl, stdcall or safecall on
  Delphi Win32 is not passed as Delphi passes it; the call matrix keeps those calls out. The compiler refuses
  `nil` as an element of an array constructor (for an `array of const` or of `Pointer`) and a static array for a
  `var` open array, and passes a Boolean
  in an `array of const` as an integer. On Win64 at most 64 parameters go to a native routine. `System.Rtti` of
  Delphi 10 to 10.4 Win32 loses a real result under safecall. `TestCases/tools/gen_mega_calls_known.txt` lists
  every known call failure per compiler.
- **Delphi 7** lays out `x, y: Extended` in one field list without the gap the run time gives every record.
- **A script routine once assigned to a native event** keeps a record of 12 bytes (Win32) or 24 bytes (Win64)
  per run and routine, by design: an event that outlives the script is refused instead of jumping into freed
  code.
- **`TPSPascalCompiler.Compile`** returns False without a message when `OnUses` refuses the name `SYSTEM`.
- **Platforms not built or not tested:** Delphi for Linux, macOS, iOS and Android (#208, #242, #268); ARM
  (`arm.inc`, `arm64.inc`); Free Pascal with `FPC_UNICODE` at run time; Delphi 2010 to XE8. The MegaSuite runs
  with native strings; on Unicode Delphi the Ansi mode is covered by the older test programs only.
- **Upstream's packages, samples and dunit tests** are carried unchanged. The Delphi packages build with this
  tree's units (see the README); the Lazarus packages, the samples and the dunit tests are not built or run
  (issues #1, #4, #10, #54, #57, #59 concern them).
- **Open feature requests** from upstream: #52, #74, #109 (COM enumerators), #131 (class property helpers),
  #148 (class import through RTTI), #276 (any processor for Lazarus). #17 asks more of upstream's unit
  importer; for the libraries it covers, the generator replaces it.
