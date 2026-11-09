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

A snapshot is the unit's interface as normalized Pascal: one declaration per line, parameters one by one,
conditional compilation resolved, switches that shape a type (`{$SCOPEDENUMS}`, `{$MINENUMSIZE}`, `{$ALIGN}`)
written where they change. Diffing two spaces' snapshots shows how an API changed between versions.

## A new compiler

Add its space to `spaces.py`, then `predef.py <space>`, `snapshot.py <space>`, `roundtrip.py <space>`,
`probe.py <space>`, and diff its snapshots against the previous version's.

## What the probe cannot check

An intrinsic (FPC's `internproc`, `compilerproc`), a routine with a `[ref]` parameter (a procedural type does
not carry it), an overloaded class method in Delphi 7 and 2009 (they resolve none in an assignment), a field of
an inline or procedural type, System's `_` names (no other unit sees them). One finding is real: on FPC Linux
WideString is UnicodeString, so `Trim(widestring)` and `Trim(unicodestring)` are one overload twice, and
neither binds to a typed constant; a bridge needs a wrapper there.
