# MegaSuite

Every path of the engine, table by table. It complements the older programs in `TestCases`, which keep running: `TestCases/tools/matrix.py` runs all of them on every compiler, `TestCases/tools/coverage.py` measures what they reach together.

## Running it

Build `MegaSuite.dpr` like any console program, with the library and this folder in the unit path, and on Unicode Delphi with `-DPS_NATIVESTRINGS`. It needs no arguments, prints what fails and a last line `Total: ...`, and its exit code is 0 when nothing failed.

```bash
fpc -Mdelphi -Fu../.. -Fi../.. -dPS_NATIVESTRINGS MegaSuite.dpr && ./MegaSuite
```

```bash
python ../tools/megarun.py ./MegaSuite -strict
```

`megarun.py` restarts behind a crash or a hang, so that one costs a single test. On Linux or ARM this is all that is needed. A line there that differs from Windows is the point of running it.

| Switch | Effect |
|---|---|
| `-v` | also print passed tests |
| `-only <text>` | tests whose `section.name` contains the text |
| `-list` | list the tests |
| `-dirty` | new blocks hold garbage, freed blocks are overwritten and held back, reallocation always moves: finds reads of uninitialized and freed memory |
| `-leaks` | run each test three times, report what the last run left on the heap |
| `-strict` | a test marked as known that passes, and a leak, count as failures |

Lines: `FAIL: section.name [got "...", want "..."]`, `XFAIL: id [reason]` for a test known to fail, `XPASS: id` when such a test now passes, `LEAK: id [n bytes]`.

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

The matrix of calls between script and native code (`sec_calls_gen*.inc`, `MegaCallTypes.pas`, `calls_known.inc`) has its own generator, `TestCases/tools/gen_mega_calls.py`. It states each expected value itself, needs Delphi only for the host routines, and keeps in `gen_mega_calls_known.txt` what fails on which compiler; its head says how to measure again.

A pinned value only guards against change, so prefer `N` wherever Delphi can be the judge. Values must not depend on the platform beyond Win32 against Win64, which the generator keeps apart: no addresses, no dates, no paths, floats exactly representable where possible.

The suite has to build on Delphi 7, Delphi 2009 and FPC too: no generics, no `Exit(x)`, no inline variables in the hosts. What only some compilers can do goes behind a `guard`.
