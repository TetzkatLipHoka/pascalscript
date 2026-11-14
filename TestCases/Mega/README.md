# MegaSuite

Every path of the engine, table by table. It complements the older programs in `TestCases`, which keep running: `TestCases/tools/matrix.py` runs all of them on every compiler, `TestCases/tools/coverage.py` measures what they reach together.

## Running it

Build `MegaSuite.dpr` like any console program, with the library and this folder in the unit path, and on Unicode Delphi with `-DPS_NATIVESTRINGS`. It needs no arguments, prints what fails and a last line `Total: ...`, and its exit code is 0 when nothing failed.

```bash
fpc -Mdelphi -Aas -Fu../.. -Fi../.. -dPS_NATIVESTRINGS MegaSuite.dpr && ./MegaSuite
```

```bash
python ../tools/megarun.py ./MegaSuite -strict
```

`megarun.py` restarts behind a crash or a hang, so that one costs a single test. On Linux or ARM this is all that is needed. `-Aas` has GNU as write the object: the suite's has some 129000 sections, more than the internal writer of Free Pascal 3.2.2 can count (internal error 2012101204). `TestCases/tools/linux_subset.sh` builds and runs it there, or some sections of it. A line there that differs from Windows is the point of running it.

| Switch | Effect |
|---|---|
| `-v` | also print passed tests |
| `-only <text>` | tests whose `section.name` contains the text |
| `-list` | list the tests |
| `-dirty` | new blocks hold garbage, freed blocks are overwritten and held back, reallocation always moves: finds reads of uninitialized and freed memory |
| `-leaks` | run each test three times, report what the last run left on the heap |
| `-strict` | a test marked as known that passes, and a leak, count as failures |
| `-bcdump <dir>` | write the bytecode of every script the runner compiles to the directory, a file per content: `Tools/IFPS/IFPSCheck -corpus <dir>` round-trips them |

Lines: `FAIL: section.name [got "...", want "..."]`, `XFAIL: id [reason]` for a test known to fail, `XPASS: id` when such a test now passes, `LEAK: id [n bytes]`.

## What it holds

About 63000 tests on Delphi 13.2 Win64, fewer where a compiler lacks a feature. By area, as `-list` names them:

| Area | Tests | What |
|---|---|---|
| `lang_*` | 4529 | the language: constants, types, statements, routines, parsing, compile errors, with Delphi as the judge |
| `ops_*` | 31711 | every operator on every pair of base types, casts, assignment, constant folding, Variants, against Delphi |
| `rt*` | 4146 | the interpreter: builtins, runtime errors, the stack, disassembly, and bytecode made by hand for the loader, each opcode's guards, and calculation, comparison and assignment on every pair of types (`rtcalc`) |
| `calls` | 20046 | calls between script and native code: each calling convention, each layer (Rtti and classic), parameters and results of every kind, events, interfaces |
| `libs_*` | 1014 | the import units: SysUtils, StrUtils, Math, DateUtils, Classes, ComObj, the DLL import, against the native routines |
| `host*` | 1816 | what a host does: components, the VCL and DB imports, ini files and registry, the debugger, the preprocessor |
| `upstream` | 33 | the open issues of github.com/remobjects/pascalscript, each as reported: `i<n>` is issue #n, the verdicts are in `Docs/UpstreamTriage.md` |

## What a test observes

A test compares one string. The values a script reports through `RI`, `RU`, `RF`, `RS`, `RA`, `RW`, `RB`, `RC`, `RN`, comma separated (`MegaSink.pas`), and then, if it came to that:

| Text | Meaning |
|---|---|
| `#C:<error>@<row>:<col>` | does not compile, its first error |
| `#R:<error>` | stopped on an uncaught runtime error, `erCustomError` with its text |
| `#L:<error>` | `LoadData` refuses the bytecode |
| `#X:<class>` | a Delphi exception left the engine: always a defect |
| `#HANG` | the step limit stopped it |

## Adding tests

Tables are Python files in `tables/`, one per area. `python TestCases/tools/gen_mega.py <table>` turns one into `gen_<table>.inc`, which is checked in, so building the suite needs neither Python nor Delphi 13.2.

```python
from megagen import N, A, S, E, H
SECTION = 'strings'
COMP = 'CompLibs'; EXEC = 'ExecLibs'             # optional, hooks from hosts.inc or a sec_*.inc
KNOWN = [(r'regex on the name', 'reason')]       # expected failures, optional
TESTS = [
    N('concat', "s := 'a' + 'b'; RS(s);", 'var s: string;'),
    A('Integer from string', "i := 'x'; RI(i);", 'var i: Integer;'),
    S('not Delphi syntax', 'RI(1);', want='1'),
    E('missing end', 'begin', want='?'),
    H('unused variable', 'var u: Integer; begin end.'),
]
```

| Kind | The expected value |
|---|---|
| `N(name, body, decl)` | what the same statements print when compiled by Delphi 13.2, Win32 and Win64 |
| `A(name, body, decl)` | as `N`, and whether Delphi accepts them at all is measured too. Where Delphi and script disagree on that, the script's behaviour is pinned and the case listed in `conformance.md` |
| `S(name, body, decl, want)` | script only: the given value, or with `'?'` the engine's own, pinned |
| `E(name, src, want)` | a whole script text, for compile errors and the like |
| `H(name, src, want)` | a whole script text, compiled only: all messages with kind and position |

All take `guard=` (a define the compiler must have, `'!X'` for lacking it, or a list) and `known='reason'`.

A test a table cannot express goes into a hand-written `sec_<name>.inc`: its `procedure Sec_<name>;` is found and called automatically. It calls `Section`, `T`, `M`, `K` and `P` from `MegaCore.pas`, and can hold host routines for its scripts. `gen_all.inc` lists all sections and is generated.

The matrix of calls between script and native code (`sec_calls_gen*.inc`, `MegaCallTypes.pas`, `MegaCallForms.pas`, `MegaCallHosts*.pas`, `calls_units.inc`, `calls_known.inc`) has its own generator, `TestCases/tools/gen_mega_calls.py`. It states each expected value itself, needs Delphi only for the host routines, and keeps in `gen_mega_calls_known.txt` what fails on which compiler; its head says how to measure again.

A pinned value only guards against change, so prefer `N` wherever Delphi can be the judge. Values must not depend on the platform beyond Win32 against Win64, which the generator keeps apart: no addresses, no dates, no paths, floats exactly representable where possible.

The suite has to build on Delphi 7, Delphi 2009 and FPC too: no generics, no `Exit(x)`, no inline variables in the hosts. What only some compilers can do goes behind a `guard`.

## Measuring again

The expected values are measured; these tools measure them again after a change of the engine. All take their paths from the command line and say more in their head.

| Tool | Writes | Time here |
|---|---|---|
| `tools/gen_mega.py <table>` | `gen_<table>.inc`, wants from Delphi 13.2; `conformance.md` | 2 min and up |
| `tools/remeasure_calls.py <workdir> <out> [jobs]` | what the call matrix knows on which compiler: `gen_mega_calls_known.txt`, `calls_known.inc`, `sec_calls_gen*.inc`; `lx64`, Free Pascal on Linux x86_64, is built and run in WSL from the matrix's sections alone. A failure with no rule in `WHY` is printed, and has to be looked at | 35 min |
| `tools/libs_survey.py <matrix out> [configs] [tables]` | what the library tables know per compiler: `libs_known.py`, `libs_groups.inc`; then `gen_mega.py` on `libs_*`. `configs` and `tables` are lists with commas (`D2009,fpc`, `libs_sysutils,libs_dateutils`): only those are measured again, the rest is kept | 36 min for all |
| `tools/gen_hostvcl.py` | `sec_hostvcl.inc`, `sec_hostdb.inc`, with the native oracle in the same process | 1 min |
| `tools/matrix.py <workdir> <out> [filter] [program]` | every program on every installed compiler; one filter (`D7`, `13.2/dcc64`, ...) per call, several calls can run at once | 12 min for all, 8 at once |
| `tools/pmatrix.py <workdir> <out> [program] [--quick] [--break]` | `matrix.py` on every configuration at once; `--quick` for a step between two full runs: D7, 13.2 Win32 and Win64, FPC Win32, no rounds on a dirty heap; `--break`: each suite stops at its first failure | 12 min, quick 5 min |
| `tools/coverage.py <workdir> <out> [--config classic] [--bits 64]` | `summary.txt`, `uncovered.txt`: line coverage over all programs, needs DelphiCodeCoverage | 1 h and more |
| `tools/regress.py <base> <current> <testcases> <out>` | the older programs, base tree against current, in the ANSI mode too | |

Each run of `matrix.py` leaves its whole output beside the program, `<program>.out.txt`, and names in its log every test that fails, passes against its known mark or leaks: a test that does so only now and then is named the time it does.

**The VCL's global atoms.** A Delphi program adds `Delphi<pid>`, `ControlOfs<instance><tid>` and `WndProcPtr<instance><tid>` at start and deletes them in its finalization; one that is killed or crashes leaves them until the user logs off, and some thousand fill the table (16384): then the clipboard, the elevation prompt and media players fail all over Windows. Every tool that runs a test program kills it through `tools/vclatoms.py`, which then deletes the atoms of processes that no longer run, and asks after each program that ended by itself whether it left its own: `matrix.py` names such a program with `ATOMS LEFT:` and counts it as a finding, `megarun.py` does so for the suite, `build.py` fails the host. `NexusChecks` deletes those of a check it killed. `tools/atoms.py [--clean]` counts both tables (the user table only counts: the VCL registers a window message per program run there, which nothing deletes).

`gen_mega.py` leaves an executable built while wants were still open: after regenerating a table, build again with `gen_mega.py smoke` before judging a run.

## What it leaves out, and why

- **FPC Win64 links about 8192 routines with unwind data in one object** and then loses a symbol; the limit is per object, not per program. The call matrix (some 19500 routines) is therefore spread over units: `MegaCalls.pas` holds the tests and what needs `sec_calls.inc` (some 2500 routines, written by `gen_mega.py` beside `gen_all.inc`), `MegaCallForms.pas` the class of the method forms (some 6500) and `MegaCallHosts*.pas` the free functions (at most 5000 each); `gen_mega_calls.py` writes those and names them in `calls_units.inc`. The program object has some 3000. Every target builds the whole matrix; the defines of the matrix are in `calls_defs.inc`.
- **Records with managed fields by value under cdecl, stdcall and safecall:** Delphi 7 and 2009 have the routine copy what lies on the stack, 13.2 has the caller copy it and the routine free it (measured, `Delphi_Eigenheiten.md`); the call layers pass a pointer, which only a `const` parameter takes. `HAZARD` in `gen_mega_calls.py` keeps those calls out on Win32; they would disturb the tests after them. A `const` record or Variant goes by reference since bytecode build 24, as Delphi passes it.
- **Delphi 7 and `x, y: Extended`:** in one list Delphi 7 lays out Extended fields without the gap it leaves between `x: Extended; y: Extended`, which the run time gives every record (bytecode build 24 aligns a record as the host's compiler does, a packed one not). No test declares such a list natively.
- **Non-Windows:** Linux x86_64 with Free Pascal 3.2.2 runs in WSL: the call matrix as its configuration `lx64`, the whole suite with `linux_subset.sh`, the libraries in `libs_survey.py` as `fpc-lx64`. What the platform answers otherwise is written as such: a line break of LF, `{$IF SizeOf(Extended) = 8}` where Win32 and Win64 differ in the floating point model (Linux has the 80-bit Extended of Win32), `unix=` for a value of the platform, a guard `MSWINDOWS` for IDispatch; the format settings are pinned there to those of the German Windows the oracle runs on (`MegaSink.pas`). ARM is not built.

## Coverage

Lines of the library over all programs, on Delphi 12.3:

| Layer | Win32 | Win64 | `uPSRuntime.pas` | `uPSCompiler.pas` |
|---|---|---|---|---|
| Rtti | 28295/29505, 95 % | 28340/29560, 95 % | 94 % | 93 % |
| classic | 28298/29505, 95 % | 28346/29560, 95 % | 94 % | 93 % |

The older programs alone reached 62 %. Measured 2026-11-07.

What stays uncovered is mostly cleanup behind a failure that an earlier check already catches, in `TPSPascalCompiler.ProcessSub` and `DoPreCalc`, and guards of the class call helpers in `uPSRuntime.pas` against a stack no compiled code leaves. Members of `uPSR_DB.pas` and `uPSR_menus.pas` that show as uncovered are the ones the compiler side does not register; see the known list.
