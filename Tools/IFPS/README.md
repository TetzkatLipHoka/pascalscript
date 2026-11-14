# IFPS toolkit: compiled Pascal Script as an object model and as text

A reader and writer of the bytecode the Pascal Script compiler writes, a disassembler, and an assembler that takes
the disassembler's text back to the same bytes. Builds 12 to 24 (`PSLowBuildSupport` to `PSCurrentBuildNo`), Ansi
and Unicode files, x86 and non-x86 `Extended`. Not one of the engine's units: it reads the file itself and uses only
the constants of `uPSUtils`.

It is a port of the bytecode tooling of [IFPSTools.NET](https://github.com/Wack0/IFPSTools.NET) (IFPSLib, IFPSAsmLib,
ifpsdasm, ifpsasm) to Pascal, extended to this fork's formats. Its C compiler (`ifpscc`), the Inno Setup uninstaller
generator (`uninno`) and the assembler's `.obfuscate` are not ported.

| File | What |
|---|---|
| `IFPSLib.pas` | the object model, `IFPSLoad` and `TIFPSScript.Save` |
| `IFPSText.pas` | `IFPSDisassemble` and `IFPSAssemble` |
| `IFPSFloat.pas` | floats as the shortest exact decimal and back, alike on every compiler, 80-bit `Extended` on Win64 too |
| `psdasm.dpr`, `psasm.dpr` | the two console programs |
| `IFPSCheck.dpr` | the checks, see below |
| `fixtures/` | IFPSTools.NET's test files (builds 22 and 23, Inno Setup's among them), each with its text |

## License

The toolkit is derived from IFPSTools.NET and is under its license:

```
MIT License

Copyright (c) 2022 zc

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

The files in `fixtures/` are IFPSTools.NET's, under the same notice.

## Building and running

Plain console programs: the repository's root in the unit and include path. They build with Delphi 7, 2009, 10 to
13.2 for Win32 and Win64 and Free Pascal 3.2.2 for Win32 and Win64, without warnings of their own.

```bash
dcc32 -B -Q -NSSystem -I../.. -U../.. psdasm.dpr
```

```bash
fpc -Mdelphi -Fu../.. -Fi../.. psasm.dpr
```

```bash
psdasm [-ansi|-unicode] [-x86|-nonx86] file.bin [file.txt]
```

```bash
psasm file.txt [file.bin]
```

The output goes beside the input with the other extension. Nothing in a file says how wide its `Char` is or how long
its `Extended`, so `psdasm` tries Ansi/x86, Ansi/non-x86, Unicode/x86 and Unicode/non-x86 and takes the first that
reads the whole file with every reference and jump in place; the switches fix one. The text says which it was
(`.unicode`, `.nonx86`), the assembler writes that.

## The object model

`IFPSLoad(Bytes)` gives a `TIFPSScript`: `Types`, `Functions` and `Globals` in the file's order, `Version`,
`MainProc`, `CharSize` (1, 2) and `ExtSize` (10, 8). It keeps what the file holds: references are numbers (of a
type, a function, a global, a variable), names, declarations and constants are the stored bytes (`TIFPSValue` is a
type's number and the bytes after it). Only jumps are instruction numbers (`TIFPSInstr.Targets`, the instruction
count for the end of the body, -1 for none), so that code can be edited; `Save` works out their offsets. A script
saved unchanged gives the bytes it was read from. The reader refuses what does not fit (`EIFPSError`), the writer
writes what it is given, malformed or not.

## The bytecode

Little endian. `L` is four bytes. *Chars* are the units of the file's `Char`: a byte, or two bytes in a file of a
host built with `PS_NATIVESTRINGS` on Delphi 2009 and later (this fork's default); Free Pascal's `Char` is a byte.
`Extended` constants take 10 bytes on x86 and 8 elsewhere (Win64 of Delphi and Free Pascal).

**Header**, seven `L`: `IFPS` ($53504649), the build, the counts of types, functions and globals, the main function
(-1: none), the import table size (0).

**Types**, each: a byte, its base type, bit 7 set when the type is exported; what the base type has; when exported,
`L` length and the name in chars; since build 21 the attributes.

| Base type | Followed by |
|---|---|
| 1 U8, 2 S8, 3 U16, 4 S16, 5 U32, 6 S32, 7 Single, 8 Double, 9 Extended, 10 String, 13 Pointer, 14 PChar, 16 Variant, 17 S64, 18 Char, 19 WideString, 20 WideChar, 24 Currency, 28 UnicodeString, 29 U64, 30 PWideChar, 31 AnsiChar, 32 AnsiString, 33 PAnsiChar | nothing |
| 11 record | `L` count, a type `L` per field; since build 24 `L` layout: 0 aligned, 1 packed, 2 and 3 a variant record so, then for 2 and 3 `L` count and the structure of the variant parts in `L`s |
| 12 array | `L` element type |
| 21 procedure pointer | `L` length, chars: 0 or 1 (a result), then per parameter 0 in, 1 var or out, 2 const |
| 22 static array | `L` element type, `L` length, since build 23 `L` start index |
| 23 set | `L` bits |
| 25 class | `L` length, the class name in chars |
| 26 interface | the GUID, 16 bytes |

A type refers only to types before it. The compiler writes enums as their ordinal type, type values as U32.

**Attributes**: `L` count; each `L` length and the name in chars, `L` count of values, the values.

**A value** (a constant): `L` type, then by its base type: 1 byte (U8, S8, AnsiChar), a char (Char), 2 (U16, S16,
WideChar), 4 (U32, S32, Single, procedure pointer: a function's number), 8 (S64, U64, Double, Currency), the
`Extended` (10 or 8), the set's bytes (bits + 7) div 8, or `L` length and the characters: chars (String, PChar),
bytes (AnsiString, PAnsiChar), two bytes (WideString, UnicodeString, PWideChar).

**Functions**, each: a flags byte, 1 external, 2 with a declaration (an internal one: exported), 4 attributes.
External: a byte length and the import name in chars, with flags 3 `L` length and the declaration in chars. Internal:
`L` offset and `L` length of the body, with flag 2 the export name and the export declaration, each `L` length and
chars. With flag 4 the attributes.

**Globals**, each: `L` type, a flags byte (1 exported), when exported `L` length and the name in chars.

**Bodies**: an internal function's instructions at its offset. The compiler writes them right after the globals, one
after the other in the order of the functions, and the file ends with the last; the reader requires that. A body
that does not decode is kept as its bytes (`RawCode`), so that such a file still reads and saves; only when no
Char and Extended size reads it otherwise. The compiler writes such bodies for a host's constant of type PChar or of
a record, of which it writes the type but no value (MegaSuite pins the runtime's errors on them: `host P-char`, `a
constant of a record as a value`).

**Declarations.** An external function's is one of

| Text | Kind |
|---|---|
| `dll:` dll #0 procedure #0 cc flags result modes | a DLL's routine. Flags: DelayLoad, and AlteredSearchPath since 2009, inside build 23: a file of build 23 has one or two flag bytes, nothing tells which; the toolkit reads one before build 23, two from it (bytes stay exact either way) |
| `class:` class `\|` function [`@`] `\|` cc result modes | a class's method; `@`: a property's setter. A property's getter and setter have a `L` (parameters + 1) in place of cc, result and the first mode |
| `class:+`, `class:-` | the cast to a class, setting to nil |
| `intf:.` vtable cc result modes | an interface's method, the vtable index in four chars |
| result modes | a host's routine |

cc 0 register, 1 pascal, 2 cdecl, 3 stdcall; result 0 or 1; modes 0 in, 1 var or out, 2 const (build 24). An
internal function's export declaration is text: the result's type number or -1, then per parameter a space and `@`
(in), `!` (var or out) or `#` (const, build 24) and the type number.

**Instructions**: an opcode byte, for some a second byte, the operands. A value operand is a kind byte and: 0 a
variable `L`; 1 a value as above; 2 a variable `L` and an index `L`; 3 a variable `L` and an index variable `L`.
Variable numbers: below $40000000 a global; $60000000 + n the n-th slot of the frame (`Var`n); $5FFFFFFF - k
below it (`RetVal`, `Arg1`, ... in IFPSTools' names: k 0 is a function's result, else `Arg`k; in a procedure k is
`Arg`k+1). Jumps are a signed `L` from the end of the instruction.

| Code | Text | Operands |
|---|---|---|
| 0 | `assign` | 2 values |
| 1 | `add sub mul div mod shl shr and or xor` (0-9), `as` (10), `idiv` (11, div of a Variant, build 24) | the second byte, 2 values |
| 2, 3 | `push`, `pushvar` | a value |
| 4 | `pop` | |
| 5 | `call` | `L` function |
| 6, 25, 26 | `jump`, `popjump`, `poppopjump` | `L` jump |
| 7, 8 | `jnz`, `jz` | `L` jump, a value |
| 9 | `ret` | |
| 10 | `setstacktype` (before build 22) | `L` type, `L` variable |
| 11 | `pushtype` | `L` type |
| 12 | `ge le gt lt ne eq in is` (0-7) | the second byte, 3 values; `is`'s third is a type's number as a U32 |
| 13 | `callvar` | a value |
| 14, 22 | `setptr`, `cpval` | 2 values |
| 15, 16, 21 | `setz`, `neg`, `not` | a value |
| 17 | `sfnz`, `sfz` | a value, then the second byte (0, 1) |
| 18 | `jf` | `L` jump |
| 19 | `starteh` | four `L` jumps: finally, except, second finally, end; $FFFFFFFF none |
| 20 | `endtry endfinally endcatch endcf` (0-3), `leavetry` (4: a jump leaving the frame, Break or Continue) | the second byte |
| 23, 24 | `inc`, `dec` | a value |
| 255 | `nop` | |

**By build**: 21 attributes of types and functions; 22 no more `setstacktype`; 23 a static array's start index; 24
a record's layout and variant records, const parameters, `idiv`. Without a build of their own: U64 (29, upstream at
the end of 2025), PWideChar, AnsiChar, AnsiString and PAnsiChar (30-33) and `leavetry` of this fork.

## The text

The syntax is IFPSTools.NET's ([its readme](https://github.com/Wack0/IFPSTools.NET#ifps-assembly-format) describes
it): `.version`, `.nonx86`, `.entry`, `.type`, `.global`, `.function`, `.alias`, `.define`, attributes as
`[name(type(value), ...)]` before a `.type` or `.function`, labels, instructions, `;` comments. Its texts assemble
here to its files, but for one difference below. What this fork's bytecode needs on top:

| Text | Meaning |
|---|---|
| `.unicode` | chars are two bytes |
| `.importsize n` | the header's import table size, when it is not 0 |
| `primitive(PWideChar)`, `AnsiChar`, `AnsiString`, `PAnsiChar`, `U64`; `primitive(n)` | the newer base types; a number for one the reader does not know (for malformed files) |
| `record(T1,T2) layout(n[,s1,...])` | build 24: the layout, when not 0, and the variant structure |
| `array(T,length)` | a static array before build 23, which has no start |
| `funcptr(void(__in,__out,__const))`, `__const` in parameters | a const parameter (mode 2, `#`) |
| `idiv`, `as`, `leavetry` | the instructions above |
| `.type(export, name="...")`, `.global(import, name="...")`, `.function(import, name="...")` | the stored name, when it is not the label in upper case (a duplicate, a name that is no label, a lower case one) |
| `.function(export, decl="...")` | an export declaration the parameters do not give |
| `.function(import) external decl("...") name` | an import declaration of no kind above, as it is |
| `class("...")`, `["..."(values)]` | a class or an attribute name that is no upper case label |
| `funcptr("...")` | procedure pointer bits of no form above |
| `Double(0x3FB999999999999A)` | a float as its bits, most significant first: for NaN and infinity |
| `.code 0B16000000...` | a body that does not decode, as its bytes; the lines join. `psdasm` says on stderr why it does not |

Labels: an exported entity is named by its name, others `Type`n, a primitive's name, `Global`n, `func_`offset; the
assembler stores a label in upper case where it stores a name. Labels of types and globals share one name space,
so that `is`'s type is never a variable. A function imported from a DLL, a class or an interface has no stored name:
its label is `dll!procedure`, `CLASS->FUNCTION`, `CoInterface->vtbl`n. Floats are the shortest decimal that reads
back to the same bits, Currency exact; numbers may be given as `0x` hex. String constants escape everything but
printable ASCII (`\xNN` up to 255, `\uNNNN` beyond); the assembler also reads UTF-8.

**Not as in IFPSTools.NET**:
- Its build 22 texts read the DelayLoad byte of a DLL import as the result and the result as the first parameter
  (`void CreateFileA(__out ...` for a function with seven parameters). Here that byte is `delayload`, so the text of
  `fixtures/CompiledCode_v22` differs in those lines and its own text does not assemble to its file.
- Names, class names and attribute names stay what they are, also lower case, duplicate or not ASCII; it upper-cases
  and drops what ASCII does not hold.
- Sets: it writes the highest bit first and reads the first digit as bit 0; here both ways the highest first.
- 80-bit floats are exact; it goes through `decimal`.
- `is` with a type keeps the U32 type that holds it when it is not the first U32 type.
- `(import)` and `(export)` are the same everywhere, `Var0` and `Arg`n of an exported function are allowed.

## Checks

`IFPSCheck [-fixtures <dir>] [-corpus <dir>] [-fuzz <n>]`:
- Round trips, bytes to model to bytes and bytes to text to model to bytes, the second text the same as the first:
  on scripts it compiles (types, attributes, floats, strings, control flow, classes, DLL imports, overloads), on the
  fixtures, and with `-corpus` on every `*.bin` of a directory. The Char and Extended sizes it reads are checked
  against the compiler's where the file shows them. IFPSTools.NET's texts must assemble to their files.
- Malformed bytecode for `TPSExec.LoadData`, made through the model and written by the toolkit's writer, so that the
  rest of the file stays sound: base types, element and field types, lengths, start indexes, set sizes, record
  layouts and variant structures, names and declarations of every length and form, attributes of any type,
  flags, globals of any type, the version, the main function, bodies of no code (some 35000 cases, two seconds). An
  exception out of `LoadData`, a case it accepts that breaks a rule it checks, or a sound file it refuses is a
  `FINDING` line; findings do not fail the program, failed round trips do. Known: the runtime reads a static
  array's start index in every build, so it refuses a file before build 23 with a static array
  (`CompiledCode_v22` on an Ansi runtime). `-fuzz 0` leaves the cases out, `-fuzz n` tries every n-th.

MegaSuite writes its bytecode as a corpus: `MegaSuite -bcdump <dir>`, then `IFPSCheck -corpus <dir> -fuzz 0`.

## uPSDisassembly

`uPSDisassembly.IFPS3DataToText` stays as it is and does not call this disassembler. It shows what `TPSExec.LoadData`
made of a file (the runtime's sizes, names and its view of each instruction); tests, HostApp and hosts depend on its
text; and an engine unit using this toolkit would turn the dependency around. The toolkit's text is the file's
exact form instead, to be edited and assembled again.
