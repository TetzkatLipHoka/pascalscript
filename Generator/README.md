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

## A new compiler

Add its space to `spaces.py`, then `predef.py <space>`, `snapshot.py <space>`, `roundtrip.py <space>`,
`probe.py <space>`, and diff its snapshots against the previous version's.

## What the probe cannot check

An intrinsic (FPC's `internproc`, `compilerproc`), a routine with a `[ref]` parameter (a procedural type does
not carry it), an overloaded class method in Delphi 7 and 2009 (they resolve none in an assignment), a field of
an inline or procedural type, System's `_` names (no other unit sees them). One finding is real: on FPC Linux
WideString is UnicodeString, so `Trim(widestring)` and `Trim(unicodestring)` are one overload twice, and
neither binds to a typed constant; a bridge needs a wrapper there.
