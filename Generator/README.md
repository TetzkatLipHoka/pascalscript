# Generator: the import units from the compilers' own sources

The import units (`uPSC_*` compile side, `uPSR_*` run time side) are to be generated from one model of what each
supported compiler declares. This folder holds that model and the tools around it. Python 3, no packages.

## Spaces

A space is one compiler on one platform (`spaces.py`): Delphi 7 and 2009 on Win32, Delphi 10 to 13.2 on Win32
and Win64, FPC 3.2.2 on Win32, Win64 and Linux x86_64. Sources: `<PS_DELPHI>\<version>\source`, FPC's under
`<PS_FPC>\src\fpc-3.2.2` (the source archive, not part of an FPC install).

Where the compilers are is set in `spaces.py`, each by an environment variable: `PS_DELPHI` (default
`C:/Delphi`, one folder per version: `7`, `2009`, `10` ... `13.2`), `PS_FPC` (default `C:/FPC/3.2.2`),
`PS_LAZARUS`, `PS_SYNEDIT_CLASSIC`, `PS_SYNEDIT_VSOFT`; in WSL Free Pascal and Lazarus are expected in
`$HOME/fpc` and `$HOME/lazarus`. The tools in `TestCases/tools` take the same variables.

The snapshots (`api/`) are not part of the repository: they are the interfaces of the compilers' own units,
and Embarcadero's license does not allow passing those on. `predef.py` and `snapshot.py` write them from the
compilers installed; with them `merge.py` and `emit.py` make `api/merged`, `emitted/` and the import units
again. `emitted/`, the model as text, is published; the tests read it, not the snapshots.

## Steps

| Tool | Does |
|---|---|
| `predef.py [space ...]` | asks each compiler which conditional symbols it defines, which System names it declares, the size of the types `{$IF SizeOf()}` tests, and its `{$IFOPT}` states; writes `predef/<space>.txt` |
| `snapshot.py [space ...]` | reads the target units and the units their interfaces use (`pasread.py`), keeps of the latter only what the targets refer to, writes `api/<space>/<Unit>.api` |
| `roundtrip.py [space ...]` | every snapshot reads back without an error and renders to the same text |
| `probe.py [space ...] [-u Unit,...]` | compiles, per unit, a program that binds every routine to a typed procedural constant, every method to a method pointer of its type, asserts every enum value and simple constant, and reads (and writes) every property: what the snapshot says must be exactly what the compiler sees |

| `merge.py [Unit ...]` | joins a unit's snapshots: each declaration (kind, name, signature) with its variants and the spaces each is in; derives the `{$IF}` guard of each variant and checks that it holds, with each space's measured symbols, in exactly its spaces; writes `api/merged/<Unit>.api`, the union with a `{ }` note of where a declaration is not everywhere |

A guard is one condition for both compilers, e.g. `{$IF defined(FPC) or (CompilerVersion >= 32)}`: FPC
does not trip over `CompilerVersion` behind a decided `defined(FPC)`, Delphi 7 neither (measured). Where a
declaration first appears in Delphi 10, its guard is `>= 30`, though it may be older: 2010 to XE8 are not
installed here, so the guard errs on the narrow side. Variants differ only in what a generated unit depends
on: modes and types of parameters, defaults, result, calling convention, `static`; not parameter names, hints,
`overload` or `virtual`, nor a constant's literal (a generated unit takes the value from the host's constant).

A snapshot is the unit's interface as normalized Pascal: one declaration per line, parameters one by one,
conditional compilation resolved, switches that shape a type (`{$SCOPEDENUMS}`, `{$MINENUMSIZE}`, `{$ALIGN}`)
written where they change. Diffing two spaces' snapshots shows how an API changed between versions.

## The import units

| Tool | Does |
|---|---|
| `emit.py [Lib ...]` | writes `../Source/uPSC_<x>.pas` and `../Source/uPSR_<x>.pas` of a library (`LIBS`: Math, StrUtils, SysUtils, DateUtils, ComObj and the class libraries) from its merged model; `emitted/<Lib>.txt` lists what it imported (for the tests), `loss/<Lib>.txt` what it left out and why |
| `pshost/psaccept.dpr` | a host that runs registrations on one PascalScript compiler and says which it refuses: the emitter runs it once per space with what that space has, and a space that refuses a declaration goes without it (built with 13.2 dcc32, `-DPS_NATIVESTRINGS`, when it or the compiler changed) |
| `build.py <Lib> [space ...]` | builds the generated units in each space, registers both sides, compiles a script that calls every overload the space has, and loads it: each ImportName must be one the run time side registered |
| `legacy.py` | the run time names and constants the hand-written units used (`legacy/*.txt`, read from commit 515514a): an overload keeps its old name (`MinF`, `Hypot_`, `FormatS`), so bytecode compiled with those units still loads |

A library is a unit or parts of units: the date and time library (`uPSC_dateutils`) is DateUtils and the date
and time of SysUtils, as the hand-written units split them (`date_part`), SysUtils is the rest. ComObj is its
routines (CreateOleObject, ProgIDToClassID, OleCheck ...; its classes are COM servers', none a script makes);
one SysUtils has with the same parameters (StringToGUID) is registered only where SysUtils is not (`!LIB_SYSUTILS`),
as the hand-written unit had it. A library some spaces have not (ComObj: not Free Pascal's Linux) is empty there:
its uses and registrations are under the guard of its spaces, its entries stay.

A routine is bound through a typed procedural constant per overload, `const B1: function(const X: Double): Double
= Math.ArcCos;`: only the exact overload compiles there, and `@B1` is its address in Delphi 7 to 13.2 and FPC
(measured). The routine is qualified by its unit (Free Pascal takes another unit's routine of the name
otherwise), a type name where two used units declare it in a space (Linux' UnixType has its own `TTime`):
by the unit the library's unit sees it in, its own or the last of its uses that declares it (the LCL's Forms takes
LMessages' TWindowPos, not LCLType's).

Run time names: the hand-written unit's where it had the overload; one two hand-written units used (`IfThen` of
Math and of StrUtils) becomes `Unit.Name`, with the old name registered beside it; any other is `Unit.Name`,
`Unit.NAME$2` ... A name another library declares too is registered as an overload, so the two are overloads of
each other as in Delphi.

Types are registered where they are declared, under `FindType` where the unit is another library's too. A
subrange becomes the ordinal type Delphi lays it out as; a record every field in its order, private ones too,
with its variant part and its nested types under their own names (a script lays a record out as its compiler
does since Build 24); array bounds that name constants are evaluated (`MAX_PATH - 1`); `TDateTime`, `TDate`,
`TTime` and `Comp` keep the base type and exported name the engine treats them by. A routine with a `Comp` goes
through a bridge with an Int64 (a Comp travels on the FPU stack). `FIXES` in `emit.py` binds an overload whose
RTL code is wrong through a bridge that does it right, where it is wrong (LnXP1 of Delphi Win32, DateTimeToUnix
of Delphi 7 and 2009). Defaults are kept as declared, a set too (`Options: TStringSearchOptions = [soDown]`).
`SCRIPT_SIDE` runs a routine on the script's side instead: StrAlloc, AnsiStrAlloc, WideStrAlloc, StrBufSize,
StrNew and StrDispose. A script's P-char is a text it owns, of which a native call sees a copy: a native buffer
would leave it, StrDispose free what the script still holds. A buffer of n characters is a text of n - 1
characters #0 (Delphi's holds n - 1 and the #0), StrBufSize counts them and the #0, StrNew copies up to the #0,
StrDispose leaves the text to the script.

The tests (`TestCases/Mega/tables/libs_*.py`) read a generated library's routines from `emitted/`, not from the
unit's text, each under the guard of the spaces it is in. What a generated unit leaves out is in `loss/`, with
the reason; nothing else is dropped: `libs_register` registers each library alone and all of them under
`StrictPropertyRegistration`, which makes the compiler refuse a property of an unknown type and a method it
cannot parse instead of dropping them. `sec_hostvcl` reads and writes every property of the VCL's classes in
`emitted/` against Delphi.

## Class libraries

`Std` (TObject, TPersistent, TComponent, as `uPSC_std` had them), `Classes` (the rest of the unit), the VCL,
`Graphics`, `Menus`, `Controls`, `Forms`, `StdCtrls`, `ExtCtrls`, `Buttons`, `Grids` (new: no hand-written unit
had it), `DB`, `SynEdit` and the late libraries (below) are class libraries: a
`TPSRuntimeClassImporter` registers their run time side, the old entry points stay (`SIRegister_Classes(Cl,
Streams)`, `SIRegisterTStrings(Cl, Streams)`, `RIRegisterTComponent(Cl)`, `RIRegister_Menus_Routines(S)` ...);
those the classes do not give are kept as `LEGACY_ENTRIES` (`RIRegister_TDragObject`, the no-op
`RIRegisterKeyPressHelper`; `SIRegisterTMenuItemStack` where the class is not imported, the LCL).

- Each library's compile side registers first the libraries whose classes its members and routines name, each
  once by its mark (Forms names Menus' TMainMenu, as Delphi's Forms uses Menus), so a host's order does not matter
  (the hand-written units had Menus last). A class whose parent is the only thing it needs of a library waits for
  the parent instead (Buttons' TBaseNavigator, of ExtCtrls' TCustomPanel; its members too): a host leaves out what
  it does not want (`TPSImport_StdCtrls.EnableExtCtrls`). The run time side needs no order. The libraries'
  `Streams` (Classes, Graphics) holds for all their classes; a class's own entry has them.
- `<Unit>_TypesAndConsts` alone registers what names no class (TCMCancelMode's Sender: TControl waits for TControl).
- Free Pascal's VCL is the LCL of Lazarus 4.8 (`spaces.LAZARUS`): the units are generated and checked by
  `build.py` for it too (compiled and loaded), and `sec_hostlcl` reads and writes every property of its classes in
  `emitted/` against Free Pascal on Win32, Win64 and Linux (gtk2), `sec_hostlclr` calls each of its routines so (one
  that takes a method by a script alone, a few left out with the reason: `LCL_ROUTINE_SKIP`); a library of the RTL
  takes no type of the LCL.

- A class is imported in each space whose declaration has a parent imported there (Exception's descendants are
  not: SysUtils' Exception is no script class); generic and sealed ones are not. A parent of a unit no library
  imports is registered bare, its name and its parent only, so that its descendants are classes of their own: the
  LCL's TLCLComponent (LCLClasses, TControl's parent) and TFPCustomCanvas (FPCanvas, TCanvas'), Delphi's
  TCustomMaskEdit (Mask, TInplaceEdit's and TCustomLabeledEdit's), TCustomImageList (ImgList, TImageList's), TStack
  (Contnrs, TMenuItemStack's), TStyleHook (Themes). A bare class binds nothing: a descendant binds what overrides
  its methods; its unit and that unit's uses are in the import unit's uses (TCustomLabeledEdit.EditMask is
  MaskUtils' TEditMask). A library that needs an earlier one's bare class only as a parent registers it too (Grids'
  TCustomMaskEdit, which ExtCtrls has); System's and SysUtils' classes are no bare ones (TInterfacedObject,
  Exception), nor generic ones (fgl's TFPGObjectList). A class of such a unit that a member names is registered
  bare too, where the member is (TMenu.Images: ImgList's TCustomImageList, Menus comes before Controls;
  TApplication's TThemeServices), not a name some unit declares generic (`TArray<Byte>`: Generics.Collections'
  class TArray beside System's TArray<T>).
- Its members are the public and published methods and properties it declares itself; an override of a public
  ancestor's method, or a property an ancestor has alike, is bound where it is declared first; a redeclared
  property (`property Foo;`) takes its type from the ancestor. A script's compiler takes an ancestor's method into
  an overload set up to the first ancestor that declares the name without `overload`, as Delphi does
  (TFieldDef.Create(Owner, Name, ...); overload leaves TCollectionItem.Create(Collection) callable; measured).
- Every member goes through a wrapper of a subclass, `TStrings_PS = class(TStrings)`, which calls it as Delphi code
  does: `function PS_Add_1(const PSA1: string): Integer; begin Result := Add(PSA1); end;` binds the exact overload,
  calls through the VMT where the method is virtual or abstract, and a wrapper constructor called with a
  descendant's class builds that class and runs its override of a virtual constructor once (measured: Delphi 7,
  2009, 13.2 Win32/Win64, FPC Win32/Win64). A class method becomes an instance method of the script (ClassName);
  TObject.Free keeps its address (the run time knows Free on nil by it); TObject.Destroy is a procedure.
- Property helpers (`PS_Count_R(var T: Integer)`, `PS_Strings_W(const T: string; const PSA1: Integer)`) for every
  property, RegisterEventPropertyHelper for one of a method type (`TNotifyEvent`, registered without `of object`).
  An event type's parameter of an exception class is a TObject to a script (TDataSetErrorEvent's `E:
  EDatabaseError`, as the hand-written uPSC_DB declared it): Exception is no script class, the handler gets the
  object.
- An untyped buffer with a count (`TStream.Read(var Buffer; Count)`) is a script's `AnyString`, the wrapper passes
  the string's characters, as the hand-written unit had it. A ShortString is a string to a script.
- Trailing parameters a script cannot pass, or whose default it cannot read (a cast, another unit's variable), all
  with defaults, are left out: the wrapper leaves them to Delphi's defaults (`TParser.Create(Stream)`).
- Overloads a script cannot tell apart keep one (a script's Pointer is an unsigned integer of its size:
  `ReadData(Buffer: Pointer; ...)` beside `ReadData(var Buffer: UInt32; ...)`).
- A class that declares constructors of which a script can call none gets a `Create` that refuses (Delphi would not
  take TObject.Create there): TCollection, whose item class a script cannot pass.
- A class is abstract (`IsAbstract`, a warning where a script creates it) where an abstract method of its chain is
  not overridden. A stream class, or one made only from a stream (TParser), is registered with `Streams` only.
- Unicode Delphi: a script declaration names WideChar and PWideChar where Delphi has Char and PChar, so that a
  script compiled without native strings converts (strings convert in the call already).
- Every type is registered under FindType: an earlier library may have registered it (Classes registers Forms'
  THelpEvent), and two procedural types of one name are two types to a script (a property of one and a variable
  of the other mismatch). A type nested in the class that declares a member (TCustomButton.TButtonStyle; not an
  ancestor's: a descendant's declaration does not see it, measured) is registered as `Owner_Name`, its values are
  the script's names as a nested enum's are Delphi's, the member's script declaration names it so and its wrapper
  `TCustomButton.TButtonStyle`; so is a type of the member's unit whose name an earlier unit's type has otherwise
  (ExtCtrls' TCanResizeEvent of TSplitter: `ExtCtrls_TCanResizeEvent`; an alias takes its target's name), in the
  spaces where it is so: a member alike in two spaces is two where its type's name clashes in one only
  (TApplication.OnHelp: the LCL's Forms has a THelpEvent of its own beside Classes', Delphi's has Forms' only). A nested
  alias of the unit's type of the same name (TList.TDirection) is that type. Two members alike in text are alike
  only where their types are named in the same scope (TBitBtn.Style is Buttons' TButtonStyle, TCustomButton's its
  own).
- A value outside an enum, or a subrange of one, is refused where native code gets it, a property's setter or a
  method's parameter (ERangeError, as Delphi's range check): the VCL indexes arrays by it (TEdit.BorderStyle :=
  bsSizeable, TCustomLinkLabel.Alignment := TAlignment(7)).
- A scoped enum's value the VCL gives under its own name (`fpDefault = System.UITypes.TFontPitch.fpDefault`) is a
  constant of that enum. A default a script cannot read whose value is a number (MessageBox's `Flags = MB_OK`) is
  that number. A parameter of a method type (NewItem's `AOnClick: TNotifyEvent`) is imported: the run time lends
  native code a method for the script's procedure.
- Routines of a class library are imported as a routine library's, the compile side registers them after the
  classes, the run time side on `RIRegister_<Unit>_Routines(S: TPSExec)` (the name uPSR_menus had). One an earlier
  library registers with the same parameters is that one (Forms' FreeObjectInstance of Delphi 7).
- A constant that is a record's (`clBlack = TColors.Black`) is imported, its value is Delphi's as any; one that is
  an object (`NullDockSite = TWinControl(-1)`) is not. An enum value that names constants (`sgLeft = sgiLeft`) is
  written as its number: the type is registered before the constants. A subrange of Low/High of an integer type
  (TShortCut, TModalResult) is that type; one of an enum's values (TMenuAutoFlag) is the enum. A record field of no
  size (Messages' TDWordFiller on Win32) is left out of a script's record: it moves no offset.

## The LCL

Lazarus 4.8 (`lazarus-4.8-0.tar.gz`, SourceForge) is unpacked to `C:/Lazarus/4.8/src` and copied to `~/lazarus`
in WSL. Its parts are built without lazbuild, with FPC 3.2.2, in the Lazarus folder:

    make registration CPU_TARGET=i386 OS_TARGET=win32        (then x86_64 / win64)
    make -C components/lazutils CPU_TARGET=i386 OS_TARGET=win32
    make -C components/freetype CPU_TARGET=i386 OS_TARGET=win32
    make lcl CPU_TARGET=i386 OS_TARGET=win32 LCL_PLATFORM=win32

In WSL the same with `FPC=~/fpc/bin/fpc "OPT=-Fu$HOME/fpc/lib/fpc/3.2.2/units/x86_64-linux/*"` (there is no
fpc.cfg; WSL would otherwise find Windows' fpc.exe) and `LCL_PLATFORM=nogui` (compiling and loading), `gtk2` to run
controls (`libgtk2.0-dev`, WSLg's display; `TestCases/tools/linux_subset.sh` takes it); linking a program with the LCL
needs FPC's `fpcres` beside the compiler (utils-fpcres of the FPC Linux packages). `build.py` searches the LCL's
units before FPC's packages: Free Vision has a Dialogs of its own.

## SynEdit

SynEdit is a library of its own (`uPSC_SynEdit`, `uPSR_SynEdit`, `SIRegister_SynEdit`, `RIRegister_SynEdit`), from the
line each compiler has (`spaces.synedit_dirs`): the classic one for Delphi 7 and 2009, the maintained fork (VSoft) from
10 on, both as `git archive` of a commit (`C:/SynEdit/classic-7794c59`, `C:/SynEdit/vsoft-3f64367` by default),
and Lazarus' `components/synedit` for Free Pascal, built with LazEdit like the LCL (`make -C components/lazedit`,
`make -C components/synedit LCL_PLATFORM=win32`, in WSL with `nogui` and `gtk2`; `spaces.synedit_units`). Its units are
the core the three lines share (SynEdit, SynEditTypes, SynEditKeyCmds, SynEditMiscClasses, SynEditHighlighter,
SynEditTextBuffer), Lazarus' SynGutterBase, SynGutter and SynEditMarks, and the types of the classic line's SynUnicode
(TUnicodeStrings, TSynEdit.Lines in Delphi 7), not its routines.

- A class of one name in two units of a library, each in other spaces, is one class (TSynGutter: SynEditMiscClasses'
  in the Delphi lines, SynGutter's in Lazarus'), its ancestors looked up in each space's unit.
- A library other than SynEdit takes no type of a unit only SynEdit sees (its TDropFilesEvent is no type of Forms).
- A library with a stream class takes `Streams` (TWideFileStream of the classic SynUnicode); a constant that is a set
  by reference to another (`SYNEDIT_DEFAULT_OPTIONS = SynEditTypes.SYNEDIT_DEFAULT_OPTIONS`) or a cast to a pointer type
  (`NullRange = TSynEditRange(-1)`) is left out, a string with brackets (`DefaultBrackets = '()[]{}'`) is a string.
- `uPSI_SynEdit` is the TPSScript plugin around it (TPSImport_SynEdit), with the entry points the UnitParser unit had.
- The tests: `sec_hostsyn` (the Delphi lines) and `sec_hostsynl` (Lazarus') read and write every property of its
  classes in `emitted/` against the same statements compiled natively, built with `MEGA_SYNEDIT` and the line on the
  path (`TestCases/tools/matrix.py`, `linux_subset.sh`); an event whose type the lines declare otherwise is tested once
  per declaration, under its guard.

## Late libraries

`IniFiles`, `Registry`, `Mask` and `Dialogs` had hand-written plugins (`uPSI_*`, UnitParser's output) and are
generated after the others (`Lib.late`), so that the libraries before them stay byte-identical:

- Their units come last in the model's index, and a library before them takes no type of theirs. A folder the
  search gains for one (`spaces.LATE_ROOTS`: fcl-registry) is none to the libraries before it. A class an earlier
  library names stays bare there (SynEdit's TCustomIniFile and TIniFile, ExtCtrls' and Grids' TCustomMaskEdit);
  the late library registers its members on that class.
- `snapshot.py` writes `api/<space>/first.txt`: the first target that needs a declaration of a unit that is no
  target. A library takes none that only a late library after it needs (Dialogs needs Windows' LONG_PTR on
  Win32, which Classes and the others do not).
- `legacy.py` reads the hand-written plugins as they were at 1ecc8dc (`legacy/uPSI_*.txt`, `*.members.txt`,
  `*.const.txt`). Bytecode names a member by its class and name; where the member a call resolves to is bound
  elsewhere now, the run time side registers it under the old name on that class too (`A` rows in `emitted/`). A
  name no compiler declares (UnitParser's `Create1` of an overload) is declared for scripts too.
- A library with no unit in every space ends its uses with them under a guard (`{$IFNDEF FPC}MaskUtils,
  Mask{$ELSE}MaskEdit{$ENDIF}`); `Lib.part_family` takes a part in one compiler's spaces only.
- The `uPSI_*` unit stays as the plugin around the generated units, with every entry point it had. The tests:
  `sec_hostplug` (Delphi) and `sec_hostplugl` (Free Pascal) against the same statements compiled natively,
  `sec_hostplugo` compiles scripts with the old compile sides and loads the bytecode with the generated run time
  sides, `libs_mask` and `libs_dialogs` against Delphi 13.2. No test opens a window: a dialog routine is compiled
  and loaded under `if False`. Registry tests write only under `HKEY_CURRENT_USER\Software\PascalScriptTests`
  and delete what they wrote.
- The LCL's TColorButton (Dialogs) is a Buttons' TCustomSpeedButton: like any class whose parent is all it needs of
  a library, it waits for a host that registers Buttons.

## A new compiler

Add its space to `spaces.py`, then `predef.py <space>`, `snapshot.py <space>`, `roundtrip.py <space>`,
`probe.py <space>`, and diff its snapshots against the previous version's.

## What the probe cannot check

An intrinsic (FPC's `internproc`, `compilerproc`), a routine with a `[ref]` parameter (a procedural type does
not carry it), an overloaded class method in Delphi 7 and 2009 (they resolve none in an assignment), a field of
an inline or procedural type, System's `_` names (no other unit sees them). One finding is real: on FPC Linux
WideString is UnicodeString, so `Trim(widestring)` and `Trim(unicodestring)` are one overload twice, and
neither binds to a typed constant; a bridge needs a wrapper there.
