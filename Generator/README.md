# Generator: the import units from the compilers' own sources

The import units (`uPSC_*` compile side, `uPSR_*` run time side) are to be generated from one model of what each
supported compiler declares. This folder holds that model and the tools around it. Python 3, no packages.

## Spaces

A space is one compiler on one platform (`spaces.py`): Delphi 7 and 2009 on Win32, Delphi 10 to 13.2 on Win32
and Win64, FPC 3.2.2 on Win32, Win64 and Linux x86_64. Sources: `C:\Delphi\<version>\source`, FPC's under
`C:\FPC\3.2.2\src\fpc-3.2.2` (the source archive, not part of an FPC install).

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
| `emit.py [Lib ...]` | writes `../uPSC_<x>.pas` and `../uPSR_<x>.pas` of a library (`LIBS`: Math, StrUtils, SysUtils, DateUtils) from its merged model; `emitted/<Lib>.txt` lists what it imported (for the tests), `loss/<Lib>.txt` what it left out and why |
| `pshost/psaccept.dpr` | a host that runs registrations on one PascalScript compiler and says which it refuses: the emitter runs it once per space with what that space has, and a space that refuses a declaration goes without it (built with 13.2 dcc32, `-DPS_NATIVESTRINGS`, when it or the compiler changed) |
| `build.py <Lib> [space ...]` | builds the generated units in each space, registers both sides, compiles a script that calls every overload the space has, and loads it: each ImportName must be one the run time side registered |
| `legacy.py` | the run time names and constants the hand-written units used (`legacy/*.txt`, read from commit 3a34da5): an overload keeps its old name (`MinF`, `Hypot_`, `FormatS`), so bytecode compiled with those units still loads |

A library is a unit or parts of units: the date and time library (`uPSC_dateutils`) is DateUtils and the date
and time of SysUtils, as the hand-written units split them (`date_part`), SysUtils is the rest.

A routine is bound through a typed procedural constant per overload, `const B1: function(const X: Double): Double
= Math.ArcCos;`: only the exact overload compiles there, and `@B1` is its address in Delphi 7 to 13.2 and FPC
(measured). The routine is qualified by its unit (Free Pascal takes another unit's routine of the name
otherwise), a type name where two used units declare it in a space (Linux' UnixType has its own `TTime`).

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

The tests (`TestCases/Mega/tables/libs_*.py`) read a generated library's routines from `emitted/`, not from the
unit's text, each under the guard of the spaces it is in.

## Class libraries

`Std` (TObject, TPersistent, TComponent, as `uPSC_std` had them) and `Classes` (the rest of the unit) are class
libraries: a `TPSRuntimeClassImporter` registers their run time side, the old entry points stay
(`SIRegister_Classes(Cl, Streams)`, `SIRegisterTStrings(Cl, Streams)`, `RIRegisterTComponent(Cl)` ...).

- A class is imported in each space whose declaration has a parent imported there (Exception's descendants are
  not: SysUtils' Exception is no script class); generic and sealed ones are not.
- Its members are the public and published methods and properties it declares itself; an override of a public
  ancestor's method, or a property an ancestor has alike, is bound where it is declared first; a redeclared
  property (`property Foo;`) takes its type from the ancestor.
- Every member goes through a wrapper of a subclass, `TStrings_PS = class(TStrings)`, which calls it as Delphi code
  does: `function PS_Add_1(const PSA1: string): Integer; begin Result := Add(PSA1); end;` binds the exact overload,
  calls through the VMT where the method is virtual or abstract, and a wrapper constructor called with a
  descendant's class builds that class and runs its override of a virtual constructor once (measured: Delphi 7,
  2009, 13.2 Win32/Win64, FPC Win32/Win64). A class method becomes an instance method of the script (ClassName);
  TObject.Free keeps its address (the run time knows Free on nil by it); TObject.Destroy is a procedure.
- Property helpers (`PS_Count_R(var T: Integer)`, `PS_Strings_W(const T: string; const PSA1: Integer)`) for every
  property, RegisterEventPropertyHelper for one of a method type (`TNotifyEvent`, registered without `of object`).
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
- What they need and Classes does not declare, a class library registers itself under FindType (TRect, TPoint of
  Std). Routines of Classes are not imported yet: the run time entry has no TPSExec to register them with.

## A new compiler

Add its space to `spaces.py`, then `predef.py <space>`, `snapshot.py <space>`, `roundtrip.py <space>`,
`probe.py <space>`, and diff its snapshots against the previous version's.

## What the probe cannot check

An intrinsic (FPC's `internproc`, `compilerproc`), a routine with a `[ref]` parameter (a procedural type does
not carry it), an overloaded class method in Delphi 7 and 2009 (they resolve none in an assignment), a field of
an inline or procedural type, System's `_` names (no other unit sees them). One finding is real: on FPC Linux
WideString is UnicodeString, so `Trim(widestring)` and `Trim(unicodestring)` are one overload twice, and
neither binds to a typed constant; a bridge needs a wrapper there.
