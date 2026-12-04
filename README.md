# Pascal Script, extended fork

This is an altered version of RemObjects Pascal Script. It is not the original. The original is
[remobjects/pascalscript](https://github.com/remobjects/pascalscript). This tree starts on upstream's master
(20c4c18) and changes and extends it. [LICENSE.md](LICENSE.md) is upstream's license, unchanged, and applies
to this tree. `Tools/IFPS` is derived from IFPSTools.NET and is also under its MIT license (see
[Tools/IFPS/README.md](Tools/IFPS/README.md)).

Pascal Script compiles scripts in a Pascal dialect to bytecode and runs them inside a Delphi or Free Pascal
program. The host program makes its own routines, classes and types available to the scripts.

What this tree changes, in short (details in [RELEASE_NOTES.md](RELEASE_NOTES.md), changes that can affect
existing scripts and hosts first):

- The language follows Delphi where Delphi can be measured. The MegaSuite compares scripts with the same
  statements compiled by Delphi 13.2. The differences that remain are listed in
  [TestCases/Mega/conformance.md](TestCases/Mega/conformance.md).
- Bytecode build 24: records are laid out as the host's compiler lays them out, `const` parameters are known
  at calls into native code, `div` and `/` of a Variant divide as in Delphi.
- Language additions: overloads, default parameter values, enumerations with values, static members, record
  methods and helpers of host types, variant records, `goto` out of loops.
- The import units for the RTL, the VCL and the LCL (Dialogs and Mask among them), DB, IniFiles, Registry and
  SynEdit are generated from the compilers' own sources ([Generator](Generator/README.md)); the old plugins
  (`uPSI_Dialogs`, `uPSI_Registry`, `uPSI_IniFiles`, `uPSI_Mask`, `uPSI_SynEdit`) keep their entry points around
  them.
- Free Pascal 3.2.2 on Linux x86_64 (System V calls) and script methods as native events on Free Pascal Win64
  and Linux x86_64.
- A bytecode disassembler and assembler ([Tools/IFPS](Tools/IFPS/README.md)).

## Compilers and platforms

Built and tested with the tools in `TestCases/tools`:

| Compiler | Targets |
|---|---|
| Delphi 7, Delphi 2009 | Win32 |
| Delphi 10, 10.1, 10.2, 10.3, 10.4, 11.3, 12.3, 13.2 | Win32, Win64 |
| Free Pascal 3.2.2 | Win32, Win64, Linux x86_64 |

On Delphi 10 and later, calls into native code go through `System.Rtti` by default; the test matrix also runs
Delphi 12.3 with the classic call layer (`PS_USECLASSICINVOKE`). On Free Pascal the VCL import libraries are
generated for the LCL of Lazarus 4.8 and tested on Win32, Win64 and Linux x86_64 (gtk2).

Not built or not tested: Delphi 2010 to XE8; Delphi for Linux, macOS, iOS and Android; any ARM target;
Free Pascal with `FPC_UNICODE` at run time. Upstream's Delphi packages (`Source/*.dpk`, `*.dproj`) are
unchanged and build with this tree's units on Delphi 7, 2009 and 10 to 13.2 for Win32, and on 10, 12.3 and
13.2 for Win64 (built with the command-line compilers; the test tools do not build them). Upstream's Lazarus
packages (`Source/*.lpk`) are unchanged and not built.

## Folders

| Folder | Holds |
|---|---|
| `Source/` | the engine (`uPSCompiler`, `uPSRuntime`, `uPSUtils`, `uPSPreProcessor`, `uPSDebugger`, `uPSDisassembly`, `uPSComponent*`), the call layers (`*.inc`), the import units (`uPSC_*` compile side, `uPSR_*` run time side), the plugins `uPSI_IniFiles` and `uPSI_SynEdit`, `uPSStdLib`, upstream's packages |
| `Source/ThirdParty/` | the plugins `uPSI_Dialogs`, `uPSI_Registry`, `uPSI_Mask`, `uPSI_JvMail` (needs the JCL and JVCL), `uPS_ExtReg` and its package |
| `TestCases/Mega/` | the MegaSuite, see its [README](TestCases/Mega/README.md) |
| `TestCases/NexusDB/` | independent checks of the NexusDB series, see its [README](TestCases/NexusDB/README.md) |
| `TestCases/Probe/`, `TestCases/*.dpr` | probe programs and the older test programs |
| `TestCases/tools/` | build, test and measuring tools (Python 3) |
| `Generator/` | the generator of the import units, see its [README](Generator/README.md) |
| `Tools/IFPS/` | bytecode reader, writer, disassembler and assembler, see its [README](Tools/IFPS/README.md) |
| `Docs/` | [UpstreamTriage.md](Docs/UpstreamTriage.md): every open upstream issue and PR against this tree |
| `unit-importing/` | upstream's unit importer for one's own units (needs SynEdit); builds on Delphi 7, 2009 and 10 to 13.2 |
| `Samples/`, `help/`, `dunit/`, `Addon/`, `Articles/` | upstream's, unchanged |

## Using it

Put `Source` on the unit search path (Free Pascal: `-Fu` and `-Fi`), and `Source/ThirdParty` too where a plugin
of that folder is used. Every unit includes `Source/PascalScript.inc`, which sets the defines below. To change a
default, edit that file.

| Define | Default | Effect |
|---|---|---|
| `PS_NATIVESTRINGS` | defined | A script's `Char`, `PChar` and `string`, and the engine's `TbtChar`, `TbtPChar` and `TbtString`, are the host compiler's: Unicode from Delphi 2009 on. Without it they are the Ansi types. Compiler and run time must be built alike: the bytecode does not record how wide its characters are. |
| `PS_DELPHIDIV` | defined | `/` of two integers is a real and `div` of a real is an error, as in Delphi. Without it `/` divides two integers as `div` does. |
| `PS_USESSUPPORT` | defined | script units in a `uses` clause |
| `PS_USECLASSICINVOKE` | not defined | On Delphi 10 and later, calls into native code go through `System.Rtti` (`InvokeCall.inc`). With it they go through `x86.inc` and `x64.inc`, as on older Delphi and on Free Pascal outside ARM. |
| `PS_NOIDISPATCH` | defined outside Windows | no IDispatch calls through a Variant |
| `PS_NOINT64`, `PS_NOUINT64`, `PS_NOWIDESTRING` | set only for compilers before Delphi 4 | as upstream |
| `PS_NOSMARTLIST` | not defined | as upstream |

`FPC_UNICODE` (commented out in `Source/PascalScriptFPC.inc`) builds the core units in Free Pascal's
Unicode mode; it is not tested at run time.

`uPSStdLib` resolves a script's `uses` to the import libraries. The RTL libraries (System, SysUtils,
DateUtils, Math, StrUtils, Classes) are always in it. Everything else is opt-in by a define, so that a
console host does not link the VCL:

| Define | Libraries |
|---|---|
| `PS_STDLIB_VCL` | Graphics, Controls, Forms, StdCtrls, ExtCtrls, Buttons, Menus, Grids, Dialogs, Mask |
| `PS_STDLIB_DB` | DB |
| `PS_STDLIB_COMOBJ` | ComObj (Windows only) |
| `PS_STDLIB_REGISTRY` | Registry (Windows only) |
| `PS_STDLIB_INIFILES` | IniFiles |
| `PS_STDLIB_ALL` | all of the above |

```pascal
function TMyHost.OnCompUses(Sender: TObject; C: TPSPascalCompiler; const Name: tbtString): Boolean;
begin
  Result := True;
  if Name = 'MYUNIT' then RegisterMyUnit(C)
  else Result := StdLibRegisterUses(C, Name);   // SysUtils, Math, ...
end;

// once, on the run time side
StdLibRegisterRuntime(Exec, RuntimeClassImporter);
```

`StdLibRegisterCompiletime` registers every library at once instead; `StdLibHandlesUses` tells whether a
name is known. A host that registers the import units itself calls the `SIRegister_*` and `RIRegister_*`
entry points as before, and for the class libraries also `RIRegister_<Unit>_Routines(Exec)`; the
`TPSScript` plugins (`uPSComponent_*`) do so.

## Tests and tools

The MegaSuite (`TestCases/Mega`) tests the engine table by table. Expected values come from the same
statements compiled by Delphi 13.2, or are pinned where Delphi cannot judge, and are checked in, so building
the suite needs neither Python nor Delphi 13.2. Its [README](TestCases/Mega/README.md) says how to build and
run it, what it holds and how to measure again. `TestCases/tools/matrix.py` builds and runs every test
program on every installed compiler, `pmatrix.py` runs all configurations at once, `linux_subset.sh` builds
and runs the suite with Free Pascal on Linux, `regress.py` compares the older programs between two trees,
`coverage.py` measures line coverage, `stdlib_all.py` builds and runs `uPSStdLib` with all its libraries. Each tool says more in its head.

`TestCases/NexusDB` holds 328 checks derived from the fix descriptions of the NexusDB series, each run in a
child process ([README](TestCases/NexusDB/README.md)). `Generator` writes the import units from a model of
what each compiler declares and checks each library by building it on every compiler
([README](Generator/README.md)). `Tools/IFPS` reads, writes, disassembles and assembles compiled bytecode;
`IFPSCheck` round-trips bytecode and feeds `LoadData` malformed files ([README](Tools/IFPS/README.md)).

The tools find the compilers through environment variables (read in `Generator/spaces.py`, `PS_COVERAGE` in
`TestCases/tools/coverage.py`):

| Variable | Points to |
|---|---|
| `PS_DELPHI` | the Delphi installations, one folder per version (`7`, `2009`, `10` ... `13.2`), each with `bin`, `lib`, `source` |
| `PS_FPC` | Free Pascal 3.2.2 for Windows, with its source archive unpacked under `src` |
| `PS_LAZARUS` | the Lazarus 4.8 source tree, with the LCL built for each platform |
| `PS_SYNEDIT_CLASSIC` | the classic SynEdit, for Delphi 7 and 2009 |
| `PS_SYNEDIT_VSOFT` | VSoft's SynEdit, for Delphi 10 and later |
| `PS_COVERAGE` | the folder of DelphiCodeCoverage, for `coverage.py` |

The tools that measure on Linux run it through WSL and expect Free Pascal and Lazarus there in `$HOME/fpc`
and `$HOME/lazarus`.
