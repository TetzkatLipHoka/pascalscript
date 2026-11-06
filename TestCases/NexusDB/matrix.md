## Per area (PASS/FAIL/SKIP)

| Area | Checks | upstream-32-default | upstream-32-classic | upstream-64-default | upstream-64-classic | pr333-32-default | pr333-32-classic | pr333-64-default | pr333-64-classic | workdir-32-default | workdir-32-classic | workdir-64-default | workdir-64-classic | merged-32-default | merged-32-classic | merged-64-default | merged-64-classic |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Compiler | 132 | 13/115/4 | 11/120/1 | 10/119/3 | 8/124/0 | 127/1/4 | 131/0/1 | 128/1/3 | 132/0/0 | 21/110/1 | 21/110/1 | 18/114/0 | 18/114/0 | 122/9/1 | 122/9/1 | 123/9/0 | 123/9/0 |
| uPSUtils | 4 | 0/4/0 | 0/4/0 | 0/4/0 | 0/4/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 | 4/0/0 |
| Runtime | 71 | 12/59/0 | 11/60/0 | 10/60/1 | 9/61/1 | 67/4/0 | 69/2/0 | 66/4/1 | 68/2/1 | 14/57/0 | 15/56/0 | 14/56/1 | 15/55/1 | 66/5/0 | 68/3/0 | 65/5/1 | 67/3/1 |
| Call layer | 22 | 15/7/0 | 9/13/0 | 15/7/0 | 14/8/0 | 18/4/0 | 22/0/0 | 18/4/0 | 22/0/0 | 15/7/0 | 9/13/0 | 15/7/0 | 14/8/0 | 21/1/0 | 22/0/0 | 21/1/0 | 22/0/0 |
| Debugger | 9 | 4/5/0 | 4/5/0 | 4/5/0 | 4/5/0 | 9/0/0 | 9/0/0 | 9/0/0 | 9/0/0 | 5/4/0 | 5/4/0 | 5/4/0 | 5/4/0 | 9/0/0 | 9/0/0 | 9/0/0 | 9/0/0 |
| DLL | 7 | 2/4/1 | 2/4/1 | 2/4/1 | 2/4/1 | 7/0/0 | 7/0/0 | 7/0/0 | 7/0/0 | 2/4/1 | 2/4/1 | 2/4/1 | 2/4/1 | 7/0/0 | 7/0/0 | 7/0/0 | 7/0/0 |
| DB | 11 | 1/10/0 | 1/10/0 | 1/10/0 | 1/10/0 | 11/0/0 | 11/0/0 | 11/0/0 | 11/0/0 | 0/11/0 | 0/11/0 | 0/11/0 | 0/11/0 | 10/1/0 | 10/1/0 | 10/1/0 | 10/1/0 |
| Preprocessor | 20 | 3/17/0 | 3/17/0 | 3/17/0 | 3/17/0 | 20/0/0 | 20/0/0 | 20/0/0 | 20/0/0 | 4/16/0 | 4/16/0 | 4/16/0 | 4/16/0 | 20/0/0 | 20/0/0 | 20/0/0 | 20/0/0 |
| Classes/DateUtils | 17 | 1/16/0 | 1/16/0 | 1/16/0 | 1/16/0 | 17/0/0 | 17/0/0 | 17/0/0 | 17/0/0 | 4/13/0 | 4/13/0 | 4/13/0 | 4/13/0 | 17/0/0 | 17/0/0 | 17/0/0 | 17/0/0 |
| VCL | 23 | 2/21/0 | 2/21/0 | 2/21/0 | 2/21/0 | 23/0/0 | 23/0/0 | 23/0/0 | 23/0/0 | 6/17/0 | 6/17/0 | 6/17/0 | 6/17/0 | 22/1/0 | 22/1/0 | 22/1/0 | 22/1/0 |
| Components | 12 | 0/12/0 | 0/12/0 | 0/12/0 | 0/12/0 | 12/0/0 | 12/0/0 | 12/0/0 | 12/0/0 | 1/11/0 | 1/11/0 | 1/11/0 | 1/11/0 | 12/0/0 | 12/0/0 | 12/0/0 | 12/0/0 |

## Per check

| Id | Hash | Title | upstream-32-default | upstream-32-classic | upstream-64-default | upstream-64-classic | pr333-32-default | pr333-32-classic | pr333-64-default | pr333-64-classic | workdir-32-default | workdir-32-classic | workdir-64-default | workdir-64-classic | merged-32-default | merged-32-classic | merged-64-default | merged-64-classic |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C01 | f0c425e | twice-declared host routine resolves to the last declaration | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| C02 | f0c425e | Chr(Word) into an AnsiString | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| C03 | f0c425e | const expression and plain expression read one constant | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C04 | f0c425e | IUnknown takes an IInterface descendant | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C05 | f0c425e | IInterface takes an IUnknown descendant | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C06 | f0c425e | var IInterface takes an IUnknown variable | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C07 | f0c425e | var string takes a UnicodeString variable | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C08 | f0c425e | var dynamic array takes an alias of it | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C09 | f0c425e | routine taking IUnknown fits procedural type taking IInterface | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C10 | f0c425e | routine taking UnicodeString fits procedural type taking string | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C11 | f0c425e | var open array of a native routine | FAIL | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C12 | f0c425e | Assigned of a procedural variable and a dynamic array | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C13 | f0c425e | Integer := UnicodeString refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| C14 | f0c425e | array element := UnicodeString refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| C15 | f0c425e | [nil] as a set: no AV in Compile | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C16 | f0c425e | a[nil]: no AV in Compile | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C17 | f0c425e | s[nil]: no AV in Compile | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C18 | f0c425e | s[1] := nil: no AV in Compile | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C19 | f0c425e | Pos(nil, s): no AV in Compile | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C20 | f0c425e | Length(nil): no AV in Compile | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C21 | f0c425e | Low(nil): no AV in Compile | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C22 | f0c425e | High(nil): no AV in Compile | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C23 | f0c425e | Include(s, nil): no AV in Compile | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C24 | f0c425e | i := Byte(x) truncates | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C25 | f0c425e | RI(Byte(x)) truncates | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C26 | f0c425e | Result := Byte(a) truncates | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C27 | f0c425e | i6 := Integer(c) reads the sign | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C28 | f0c425e | v := Integer(w) of an empty Variant is 0 | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C29 | f0c425e | d := Single(x) goes through Single | PASS | PASS | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C30 | f0c425e | High of a two-member enumeration variable | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C31 | f0c425e | folded Byte(0) < Integer(-1) | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C32 | f0c425e | Ord(a) - Ord(b) can be negative | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C33 | f0c425e | Copy(c, 2, 1) of a Char is empty | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C34 | f0c425e | folded "A" = #$0100 | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| C35 | f0c425e | Currency constants keep their decimals | PASS | PASS | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C36 | f0c425e | folded "A" + #$0100 | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| C37 | f0c425e | folded Integer div/mod Int64 | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C38 | f0c425e | folded Byte div/mod Int64 | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C39 | f0c425e | folded mixed signedness div/mod | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C40 | f0c425e | folded -Byte(1), -Cardinal(1) | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C41 | f0c425e | const K2 = -K1 of an unsigned K1 | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C42 | f0c425e | folded not ByteBool(2), not WordBool(256) | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| C43 | f0c425e | Ord(TEn(256)) of a two-member enumeration | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C44 | f0c425e | i := not b of a Byte | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C45 | f0c425e | g := not c of a Cardinal | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C46 | f0c425e | Copy(wc, 1, 1) keeps U+0100 | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| C47 | f0c425e | Copy(us) as an operand stays wide | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| C48 | f0c425e | a[i6 + 0] out of range does not write a[0] | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C49 | f0c425e | StringOfChar(wc, 2) keeps U+0100 | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| C50 | f0c425e | (-b) < 0 and (-c) < 0 | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C51 | f0c425e | ar[Int64(4294967296)] does not write ar[0] | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C52 | f0c425e | sa[i6] does not write sa[0] | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C53 | f0c425e | folded -ShortInt(-128) | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C54 | f0c425e | Currency constant + integer constant | PASS | PASS | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C55 | f0c425e | Round and Trunc past 32 bits | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C56 | f0c425e | High(u) > 0 for a UInt64 | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C57 | f0c425e | Low(u) - u wraps for a UInt64 | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C58 | f0c425e | for end value computed once (variable) | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C59 | f0c425e | for end value computed once (function) | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C60 | f0c425e | Break inside try/finally leaves the loop | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C61 | f0c425e | Continue inside try/finally | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| C62 | f0c425e | Break inside an except handler leaves the loop | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C63 | f0c425e | Break out of with r1, r2 leaves the stack right | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C64 | f0c425e | Break out of a case within a case leaves the stack right | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C65 | f0c425e | for i := First.N to n | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| C66 | f0c425e | for i := 1 to F.N | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C67 | f0c425e | for computes start before end | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C68 | f0c425e | for i := StartAt to EndAt.N order | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C69 | f0c425e | while F.N < 3 re-reads the call | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C70 | f0c425e | repeat until F.Done with Continue | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C71 | f0c425e | case F.N of | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C72 | f0c425e | WordBool and/=/xor by truth | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| C73 | f0c425e | if wb, Boolean := LongBool(-1) | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| C74 | f0c425e | wb and/xor a constant | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| C75 | f0c425e | x := Boolean(wb) | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| C76 | f0c425e | wb or WordBool(0) is a Boolean | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| C77 | f0c425e | folded WordBool(256) and WordBool(1) | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| C78 | f0c425e | w2 := Boolean(n + 0) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| C79 | f0c425e | Include(set of Byte, Char) refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C80 | f0c425e | F("x").N with a wrong argument refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C81 | f0c425e | with F("x") with a wrong argument refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C82 | f0c425e | Exit(F()) refused, not dropped | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C83 | f0c425e | [wb] for an array of Boolean | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| C84 | f0c425e | operand that fails to compile refuses the whole statement | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C85 | f0c425e | [256] refused for an array of Boolean | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C86 | f0c425e | [e1] refused for an array of Integer | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C87 | f0c425e | StringOfChar refuses a string | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| C88 | f0c425e | Take([[e1]]) | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C89 | f0c425e | s := -v | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C90 | f0c425e | integer literal past 64 bits refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C91 | f0c425e | 1e5000 with FP exceptions unmasked: no exception out of Compile | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C92 | f0c425e | Currency past its range refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C93 | f0c425e | #$1F600 is a surrogate pair | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C94 | f0c425e | Integer(MaxInt) + Integer(1) refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C95 | f0c425e | -UInt64(1) refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C96 | f0c425e | Currency literal stored exactly | PASS | PASS | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C97 | f0c425e | for f(7) := refused (could run for ever) | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C98 | f0c425e | with on a host class constant has a message | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| C99 | f0c425e | failed "as" leaves the destination | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C100 | f0c425e | [TObject.Create] refused for an open array of a class | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C101 | f0c425e | [v] Variant refused for an open array of a class | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C102 | f0c425e | external without a handler says so | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C103 | f0c425e | host constant of an otherwise unused type loads | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| C104 | f0c425e | array bound past 32 bits refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C105 | f0c425e | unknown name in a const expression is named | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C106 | f0c425e | array constructor refused for a static array | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C107 | f0c425e | nested array constructor | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C108 | f0c425e | repeated parameter name refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C109 | f0c425e | repeated field name refused | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| C110 | f0c425e | repeated enumeration member refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C111 | f0c425e | repeated name in a procedural type refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C112 | f0c425e | script may declare Succ | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C113 | f0c425e | script may declare Assigned | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C114 | f0c425e | forward implementation with other parameter names refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C115 | f0c425e | array element that is a call without a result refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C116 | f0c425e | enumeration values compare by ordinal | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| C117 | f0c425e | host set constant survives an operation | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C118 | f0c425e | with two computed subjects in a loop | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C119 | f0c425e | unit text without a header does not swallow the program | SKIP | FAIL | SKIP | FAIL | SKIP | PASS | SKIP | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C120 | f0c425e | lexical error in a unit is reported | SKIP | FAIL | SKIP | FAIL | SKIP | PASS | SKIP | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C121 | f0c425e | unsatisfied forward in a unit names the unit | SKIP | FAIL | SKIP | FAIL | SKIP | PASS | SKIP | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C122 | f0c425e | explicit uses System imports once | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C123 | f0c425e | compiler reusable after an exception from OnUses | PASS | FAIL | PASS | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| C124 | f0c425e | failing System import leaves no module behind | PASS | FAIL | PASS | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C125 | f0c425e | refused external reported once | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C126 | f0c425e | real literal leaves DefaultMXCSR alone | SKIP | SKIP | PASS | PASS | SKIP | SKIP | PASS | PASS | SKIP | SKIP | PASS | PASS | SKIP | SKIP | PASS | PASS |
| C127 | f0c425e | AddTypeS refusal does not leak | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C128 | f0c425e | refused expression into computed index does not leak | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C129 | f0c425e | with on two computed subjects does not leak | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C130 | f0c425e | AddClass completes a class declared ahead | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C131 | f0c425e | AddClassN refuses a duplicate of AddClass | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| C132 | f0c425e | AddDelphiFunction outside a compilation refuses | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| U01 | d984b75 | (*) opens a comment | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| U02 | d984b75 | comment the text ends inside: no negative column | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| U03 | d984b75 | comment token spanning rows keeps its first row and column | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| U04 | d984b75 | uses search over shared units is not exponential | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| R01 | 42ab35c | StrGet2 loads and reads | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R02 | 42ab35c | dynamic array self-assignment through var parameters | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R03 | 42ab35c | SetLength to the same length unshares | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R04 | 42ab35c | PChar := PChar keeps the text | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| R05 | 42ab35c | object := Unassigned Variant is nil | PASS | PASS | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| R06 | 42ab35c | nil.Free does nothing | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R07 | 42ab35c | dynamic array of records to a native open array of records | FAIL | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | PASS |
| R08 | 42ab35c | array of const with an unset element | FAIL | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | PASS | FAIL | PASS | FAIL | PASS | FAIL | PASS | FAIL | PASS |
| R09 | 42ab35c | SetLength past the Longint size raises | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R10 | 42ab35c | SetLength negative raises and leaves the array | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R11 | 42ab35c | Byte/Word/Cardinal := Variant "7" | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| R12 | 42ab35c | integer comparison by value | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R13 | 42ab35c | integer compared with a real | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R14 | 42ab35c | Currency compared with a real | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R15 | 42ab35c | AnsiString compared with a wide string | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R16 | 42ab35c | Include past the set size leaves the next field | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R17 | 42ab35c | Exclude past the set size leaves the next field | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R18 | 42ab35c | a[i6] with an Int64 index | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| R19 | 42ab35c | Pos("A", wide text) | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| R20 | 42ab35c | WStrSet with a WideChar | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| R21 | 42ab35c | b div/mod i6 | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R22 | 42ab35c | b mod negative Integer | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R23 | 42ab35c | b div negative Integer (Delphi: -3) | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| R24 | 42ab35c | c mod negative Integer | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R25 | 42ab35c | c div negative Integer (Delphi: -3) | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| R26 | 42ab35c | i div/mod Cardinal | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R27 | 42ab35c | Include/Exclude of a character | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R28 | 42ab35c | Include(enumeration set, Char) refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R29 | 42ab35c | Break out of a case inside try/finally reads the finally right | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R30 | 42ab35c | Break out of a with inside try/finally | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R31 | 42ab35c | s[i] with an Int64 past 32 bits raises | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R32 | 42ab35c | li := sl.Add with a script OnChange that grows the stack | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R33 | 42ab35c | callback of six parameters raising reaches the except | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R34 | 42ab35c | host handles what a script routine raised (in try/except) | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R35 | 42ab35c | host handles what a script routine raised (in try/finally) | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R36 | 42ab35c | host handles what a script routine raised (no try) | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R37 | 42ab35c | ExceptionParam inside a nested try in the handler | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R38 | 42ab35c | RaiseLastException under a nested try in the handler | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R39 | 42ab35c | Exit out of a finally ends the exception | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R40 | 42ab35c | Break out of a finally ends the exception | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R41 | 42ab35c | second finally: exception not caught by its own except | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R42 | 42ab35c | native exception runs the finally once | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| R43 | 42ab35c | exception escaping a finally replaces the first | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| R44 | 42ab35c | exception in the finally a Break ran drops the Break | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| R45 | 42ab35c | call through a nil procedural variable raises | PASS | FAIL | PASS | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R46 | 42ab35c | integer against Currency exactly | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R47 | 42ab35c | Currency against an integer past its range | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R48 | 42ab35c | text compared with a numeric Variant compares as numbers | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R49 | 42ab35c | event property read through its helper (TStringList.OnChange) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| R50 | 42ab35c | failing Variant array assignment is caught once | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R51 | 42ab35c | cast of a nil interface | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R52 | 42ab35c | nil object cast to an interface | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R53 | 42ab35c | nil object assigned to an interface | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R54 | 42ab35c | published enumeration keeps a value inside its type | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| R55 | 42ab35c | published enumeration refuses a value outside its type | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R56 | 42ab35c | published set refuses a script set too wide for it | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R57 | 42ab35c | published WideChar round trip | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| R58 | 42ab35c | host routine as a method refuses instead of faulting | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS |
| R59 | 42ab35c | script method called after the script ended raises | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R60 | 42ab35c | resumed run ends loaded | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R61 | 42ab35c | Pause inside RunProc does not lose the rest | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R62 | 42ab35c | Stop inside a nested run stops the script | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| R63 | 42ab35c | AutoFree class importer survives LoadData | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R64 | 42ab35c | IsValidResource answers for routine and data | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| R65 | 42ab35c | CreateHeapVariant(nil) gives nil | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R66 | 42ab35c | RunProcP of a record result answers Null | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R67 | 42ab35c | x87 stack stays balanced when a real-result method raises | PASS | PASS | SKIP | SKIP | PASS | PASS | SKIP | SKIP | PASS | PASS | SKIP | SKIP | PASS | PASS | SKIP | SKIP |
| R68 | 42ab35c | value record from native code is the script's own copy | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R69 | 42ab35c | published event read and written back stays | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R70 | 42ab35c | stored native method that raises reaches the except | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| R71 | 42ab35c | stored native method that raises does not leak | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| K01 | 4866578 | register method (control) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| K02 | 4866578 | cdecl method gets Self first | PASS | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | FAIL | PASS | PASS | PASS | PASS | PASS | PASS |
| K03 | 4866578 | stdcall method (control) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| K04 | 4866578 | pascal method (control) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| K05 | 4866578 | open array, cdecl | PASS | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | FAIL | PASS | PASS | PASS | PASS | PASS | PASS |
| K06 | 4866578 | open array, stdcall | PASS | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | FAIL | PASS | PASS | PASS | PASS | PASS | PASS |
| K07 | 4866578 | open array, safecall | PASS | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | FAIL | PASS | PASS | PASS | PASS | PASS | PASS |
| K08 | 4866578 | open array, pascal (control) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| K09 | 4866578 | var open array, stdcall | FAIL | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| K10 | 4866578 | var open array, cdecl | FAIL | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| K11 | 4866578 | cdecl Int64 result without parameters | PASS | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | FAIL | PASS | PASS | PASS | PASS | PASS | PASS |
| K12 | 4866578 | set of 40 members by value, register (control: the fix is before 10.4) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| K13 | 4866578 | set of 40 members by value, stdcall (control: the fix is before 10.4) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| K14 | 4866578 | record result, safecall (control) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| K15 | 4866578 | record result, stdcall (control) | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| K16 | 4866578 | value and var open array naming one script array | FAIL | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| K17 | 4866578 | var parameter survives a callback growing the stack | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| K18 | 4866578 | result survives a callback growing the stack | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| K19 | 4866578 | var string survives a callback growing the stack | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| K20 | 4866578 | event value read from a property passed to a native routine | FAIL | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | PASS | FAIL | PASS |
| K21 | 4866578 | procedural result, register: no write without a result pointer | PASS | PASS | PASS | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | FAIL | PASS | PASS | PASS | PASS |
| K22 | 4866578 | procedural result, safecall: no write without a result pointer | PASS | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | FAIL | PASS | PASS | PASS | PASS | PASS | PASS |
| D01 | a094458 | Pause without an idle call pauses | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| D02 | a094458 | StepInto without an idle call pauses | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| D03 | a094458 | Stop in the line hook: no further line | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| D04 | a094458 | line hook sees the current routine's variables | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| D05 | a094458 | no debug record without debug information | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| D06 | a094458 | GetCallStack names the main block | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| D07 | a094458 | GetCallStack of a routine the host runs | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| D08 | a094458 | GetCallStack walks script callers | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| D09 | a094458 | debug lookup does not scan per instruction | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| L01 | dae50a7 | @ inside a quoted library path | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| L02 | dae50a7 | @" inside a routine name | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| L03 | dae50a7 | @" and a space inside a routine name | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| L04 | dae50a7 | failed load sets DllGetLastError | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| L05 | dae50a7 | call the layer refuses stops the script | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| L06 | dae50a7 | UnloadDll lets a failed routine load again | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| L07 | dae50a7 | UnloadAll: next call loads the library again | SKIP | SKIP | SKIP | SKIP | PASS | PASS | PASS | PASS | SKIP | SKIP | SKIP | SKIP | PASS | PASS | PASS | PASS |
| B01 | 41c1150 | TParams.Create initialises the list | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| B02 | 41c1150 | ptInput..ptResult are the ordinals | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| B03 | 41c1150 | TDataSet.FilterOptions is declared | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| B04 | 41c1150 | TFieldType reaches Delphi's last member | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| B05 | 41c1150 | TField.ValidChars is declared | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| B06 | 41c1150 | TFieldAttributes takes the set form | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| B07 | 41c1150 | TGuidField is a TStringField | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| B08 | 41c1150 | TParams.AssignValues loads | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| B09 | 41c1150 | TLookupList.Create gives a working list | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| B10 | 41c1150 | TParam.AsBlob round trip | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| B11 | 41c1150 | TField.OnChange can be read back | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| P01 | b5e78a8 | UNDEF after two DEFINEs | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| P02 | b5e78a8 | (*) opens a comment for directives too | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| P03 | b5e78a8 | (*$IFDEF*) is a directive | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| P04 | b5e78a8 | unclosed directive refused | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| P05 | b5e78a8 | {$DEFINE} without a symbol refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| P06 | b5e78a8 | {$I} without a file name refused | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| P07 | b5e78a8 | tab as the blank of a directive | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| P08 | b5e78a8 | refused PreProcess leaves no condition open | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| P09 | b5e78a8 | Defines takes a copy | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| P10 | b5e78a8 | directive after CR LF at column 1 | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| P11 | b5e78a8 | LF-only line break after a // comment | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| P12 | b5e78a8 | string at the end of the text keeps its length | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| P13 | b5e78a8 | comment at the end of the text keeps its length | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| P14 | b5e78a8 | message after an include on the main file's row | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| P15 | b5e78a8 | message after an include on the directive's row | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| P16 | b5e78a8 | AdjustMessages places once | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| P17 | b5e78a8 | unexpected end after an include on the main file's row | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| P18 | b5e78a8 | include ending inside a string refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| P19 | b5e78a8 | // comment ends with the include | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| P20 | b5e78a8 | include below the top level named like the main file | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| H01 | 86293ed | TStream.Position and Size past 32 bits | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| H02 | 86293ed | TMemoryStream.Seek with a negative offset | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| H03 | 86293ed | TBits default property | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| H04 | 86293ed | fmCreate has Delphi's value | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| H05 | 86293ed | TCollection.Create: no access violation | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| H06 | 86293ed | TStringStream.Create keeps the text | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| H07 | 86293ed | TParser.Create and TokenInt past 32 bits | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| H08 | 86293ed | TParser.Error raises the message | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| H09 | 86293ed | TParser.Token into a record field leaves the next field | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| H10 | 86293ed | TStrings.Delimiter into a record field leaves the next field | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| H11 | 86293ed | TStrings.SetText through a PChar | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| H12 | 86293ed | TStrings.GetText through a PChar | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| H13 | 86293ed | IndexOfName reaches a descendant's override | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| H14 | 86293ed | IndexOfObject reaches a descendant's override | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| H15 | 86293ed | CopyFrom(Source, Count) compiles and copies | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| H16 | 86293ed | TParser is not declared without streams | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| H17 | 86293ed | UnixToDateTime before the epoch of TDateTime | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| V01 | 6a5f527 | mrAll, mrNoToAll, mrYesToAll have Delphi's values | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| V02 | 6a5f527 | alCustom is declared | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| V03 | 6a5f527 | ssTouch and ssPen are declared | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| V04 | 6a5f527 | ShortCutToKey leaves the field after the shift state | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| V05 | 6a5f527 | TEdit.PopupMenu is declared | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| V06 | 6a5f527 | TLabel.PopupMenu is declared | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| V07 | 6a5f527 | TScrollBar.Kind and LargeChange are declared | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| V08 | 6a5f527 | TForm.Menu is declared | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| V09 | 6a5f527 | lbVirtualOwnerDraw and psUserStyle are declared | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| V10 | 6a5f527 | TCanvas.Create sets up Font and Pen | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| V11 | 6a5f527 | TFont.OnChange can be read back | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL | FAIL |
| V12 | 6a5f527 | TEdit.BorderStyle := bsSizeable refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| V13 | 6a5f527 | TLabel.SetTextBuf through a PChar | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| V14 | 6a5f527 | HasParent reaches TControl's override | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| V15 | 6a5f527 | TForm.PixelsPerInch is bound | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| V16 | 6a5f527 | TMenu.AutoHotkeys := maParent refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| V17 | 6a5f527 | NewItem keeps a help context past 16 bits | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| V18 | 6a5f527 | TSizeConstraints.Create without its control refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| V19 | 6a5f527 | TForm.ClientWidth and Left reach the setters | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| V20 | 6a5f527 | menus registered before the standard controls | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| V21 | 6a5f527 | TEdit.PasswordChar read through the code page | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| V22 | 6a5f527 | OnKeyPress: script reads the key, Delphi gets the script's key | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| V23 | 6a5f527 | OnKeyPress: Key := #0 clears the whole key | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| M01 | 8b5a0b2 | SuppressLoadData: Execute reports a failed load | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| M02 | 8b5a0b2 | SuppressLoadData: ExecuteFunction raises the load's error | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| M03 | 8b5a0b2 | SuppressLoadData: the script SetCompiled loaded runs | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| M04 | 8b5a0b2 | refused preprocessing drops the previous output | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| M05 | 8b5a0b2 | Script := Script keeps the text | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| M06 | 8b5a0b2 | Plugins := other copies the collection | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| M07 | 8b5a0b2 | GetVarContents with no current routine | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| M08 | 8b5a0b2 | GetVarValue of a dotted name | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| M09 | 8b5a0b2 | Stop at a breakpoint ends the run | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| M10 | 8b5a0b2 | TranslatePositionPos translates its position | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| M11 | 8b5a0b2 | compile under a running script is refused | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |
| M12 | 8b5a0b2 | TPSScriptExtension after a failed SetCompiled | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS | FAIL | FAIL | FAIL | FAIL | PASS | PASS | PASS | PASS |

## Observations

### upstream-32-default

- C01 FAIL: compile: [Error] (1:20): Invalid number of parameters (output "")
- C02 FAIL: run: Exception: Type Mismatch (output "")
- C03 FAIL: got "2,1", want "1,1"
- C04 FAIL: compile: [Error] (1:44): Type mismatch (output "")
- C05 FAIL: compile: [Error] (1:45): Type mismatch (output "")
- C06 FAIL: compile: [Error] (1:71): Type mismatch (output "")
- C07 FAIL: compile: [Error] (1:82): Type mismatch (output "")
- C08 FAIL: compile: [Error] (1:128): Type mismatch (output "")
- C09 FAIL: compile: [Error] (1:98): Type mismatch (output "")
- C10 FAIL: compile: [Error] (1:118): Type mismatch (output "")
- C11 FAIL: compile: [Error] (1:58): Type mismatch (output "")
- C12 FAIL: compile: [Error] (1:73): Type mismatch (output "")
- C13 FAIL: compiled
- C14 FAIL: compiled
- C15 FAIL: EAccessViolation: AV Read of address 0000000C
- C16 FAIL: EAccessViolation: AV Read of address 0000000C
- C17 FAIL: EAccessViolation: AV Read of address 0000000C
- C18 FAIL: EAccessViolation: AV Read of address 0000000C
- C19 FAIL: EAccessViolation: AV Read of address 0000000C
- C20 FAIL: EAccessViolation: AV Read of address 0000000C
- C21 FAIL: EAccessViolation: AV Read of address 0000000C
- C22 FAIL: EAccessViolation: AV Read of address 0000000C
- C23 FAIL: EAccessViolation: AV Read of address 0000000C
- C24 FAIL: got "300", want "44"
- C25 FAIL: got "300", want "44"
- C26 FAIL: got "300", want "44"
- C27 FAIL: got "4294967295", want "-1"
- C28 FAIL: got "Empty", want "0"
- C30 FAIL: got "255", want "1"
- C31 FAIL: got "True,True", want "False,False"
- C32 FAIL: got "False", want "True"
- C33 FAIL: got "1", want "0"
- C34 FAIL: got "True,False", want "False,True"
- C36 FAIL: got "AA", want "A<0100>"
- C37 FAIL: got "10,0", want "0,10"
- C38 FAIL: got "10,0", want "0,10"
- C39 FAIL: got "10,-10", want "1,0"
- C40 FAIL: got "255,4294967295", want "-1,-1"
- C41 FAIL: got "1", want "-4294967295"
- C42 FAIL: got "True,True", want "False,False"
- C43 FAIL: got "256", want "0"
- C44 FAIL: got "-1", want "255"
- C45 FAIL: got "-1", want "4294967295"
- C46 FAIL: got "A", want "<0100>"
- C47 FAIL: got "True,A", want "True,<0100>"
- C48 FAIL: got "7", want "0"
- C49 FAIL: got "AA", want "<0100><0100>"
- C50 FAIL: got "False,False", want "True,True"
- C51 FAIL: got "7", want "0"
- C52 FAIL: got "7", want "0"
- C53 FAIL: got "-128", want "128"
- C55 FAIL: got "705032704,705032704", want "5000000000,5000000000"
- C56 FAIL: got "False", want "True"
- C57 FAIL: got "False", want "True"
- C58 FAIL: got "5", want "3"
- C59 FAIL: got "3", want "1"
- C60 FAIL: got "2,3", want "1,2"
- C62 FAIL: got "3", want "1"
- C63 FAIL: got "0", want "7"
- C64 FAIL: got "0", want "7"
- C66 FAIL: run: Out Of Stack Range (output "")
- C67 FAIL: got "abb", want "ab"
- C68 FAIL: run: Out Of Stack Range (output "")
- C69 FAIL: hang: killed after 20 s
- C70 FAIL: run: Out Of Stack Range (output "")
- C71 FAIL: compile: EAccessViolation: AV Read of address 00000010 (output "")
- C72 FAIL: got "False,False,True", want "True,True,False"
- C73 FAIL: got "0,255", want "1,1"
- C74 FAIL: got "False,True", want "True,False"
- C75 FAIL: got "0", want "1"
- C76 FAIL: got "256", want "1"
- C77 FAIL: got "False", want "True"
- C79 FAIL: compiled
- C80 FAIL: compiled
- C81 FAIL: compiled
- C82 FAIL: compiled
- C83 FAIL: got "0", want "1"
- C84 FAIL: compiled
- C85 FAIL: compiled
- C86 FAIL: compiled
- C88 FAIL: run: Type Mismatch (output "")
- C89 FAIL: run: Type Mismatch (output "")
- C90 FAIL: compiled
- C91 FAIL: EInvalidOp: Invalid floating point operation
- C92 FAIL: compiled
- C93 FAIL: got "1", want "2"
- C94 FAIL: compiled
- C95 FAIL: compiled
- C97 FAIL: compiled
- C99 FAIL: got "False", want "True"
- C100 FAIL: compiled
- C101 FAIL: compiled
- C102 FAIL: message without "not supported": [Error] (1:42): Semicolon (';') expected
- C104 FAIL: compiled
- C105 FAIL: message without "nope": [Error] (1:11): Unknown identifier ''
- C106 FAIL: compiled
- C107 FAIL: run: Type Mismatch (output "")
- C108 FAIL: compiled
- C110 FAIL: compiled
- C111 FAIL: compiled
- C112 FAIL: got "2", want "99"
- C113 FAIL: compile: [Error] (1:87): Unknown identifier '1' (output "")
- C114 FAIL: compiled
- C115 FAIL: EAccessViolation: AV Read of address 00000028
- C116 FAIL: compile: [Error] (1:82): Type mismatch (output "")
- C117 FAIL: got "True,True", want "False,True"
- C118 FAIL: run: Null Pointer Exception (output "")
- C119 SKIP: needs PS_USESSUPPORT
- C120 SKIP: needs PS_USESSUPPORT
- C121 SKIP: needs PS_USESSUPPORT
- C122 FAIL: host imports ran 2 times
- C125 FAIL: 2 messages, last "[Error] (1:36): "
- C126 SKIP: Win64 only
- C127 FAIL: heap grew 27200 bytes over 200 runs
- C128 FAIL: heap grew 38400 bytes over 200 runs
- C129 FAIL: heap grew 38400 bytes over 200 runs
- C130 FAIL: published property V not declared
- C131 FAIL: second registration accepted
- C132 FAIL: raised EAccessViolation: AV Read of address 0000000C
- U01 FAIL: compile: [Error] (1:18): Identifier expected (output "")
- U02 FAIL: [Error] (3:-7): Comment error
- U03 FAIL: comment token at row 2 col -6
- U04 FAIL: hang: killed after 20 s
- R01 FAIL: load: Cannot Import STRGET2 (output "")
- R02 FAIL: run: Array index out of bounds (1). Length is 0. (output "0")
- R03 FAIL: got "5", want "1"
- R04 FAIL: got "ab", want "abc"
- R06 FAIL: run: Null Pointer Exception (output "")
- R07 FAIL: run: Type Mismatch (output "")
- R08 FAIL: run: Could not call proc (output "")
- R09 FAIL: crash: exit code -1073741819 ($C0000005)
- R10 FAIL: got "0", want "1,2"
- R11 FAIL: got "55,55,7", want "7,7,7"
- R12 FAIL: got "True,True,False,False", want "False,False,True,True"
- R13 FAIL: run: Exception: Type Mismatch (output "")
- R14 FAIL: got "True", want "False"
- R15 FAIL: got "True,False", want "False,False"
- R16 FAIL: got "1", want "0"
- R17 FAIL: got "254", want "255"
- R18 FAIL: run: Type Mismatch (output "")
- R19 FAIL: got "1", want "2"
- R21 FAIL: got "10,0", want "0,10"
- R22 FAIL: got "10", want "1"
- R23 FAIL: got "0", want "-3"
- R24 FAIL: got "10", want "1"
- R25 FAIL: got "0", want "-3"
- R26 FAIL: got "-10,0", want "0,10"
- R27 FAIL: run: Could not call proc (output "")
- R28 FAIL: compiled
- R29 FAIL: got "0", want "42"
- R30 FAIL: run: Type Mismatch (output "")
- R31 FAIL: got "0", want "1"
- R32 FAIL: got "-1", want "0"
- R33 FAIL: run: Out Of Range (output "1,2")
- R34 FAIL: run: Out Of Range (output "2,3,nothing raised")
- R35 FAIL: run: x (output "2,caught,3")
- R36 FAIL: run: x (output "caught,1,2")
- R37 FAIL: got ",1", want "boom,1"
- R38 FAIL: got "1", want "1,boom"
- R39 FAIL: run: x (output "1")
- R40 FAIL: run: x (output "")
- R41 FAIL: got "1,2", want "1,3"
- R46 FAIL: run: Exception: Type Mismatch (output "")
- R47 FAIL: run: Exception: Type Mismatch (output "False")
- R48 FAIL: got "False,True", want "True,True"
- R50 FAIL: run: Type Mismatch (output "")
- R51 FAIL: run: Cannot cast an interface (output "")
- R52 FAIL: run: Cannot cast an interface (output "")
- R53 FAIL: run: Interface not supported (output "")
- R55 FAIL: got "1", want "2"
- R56 FAIL: got "1,5", want "2,5"
- R58 FAIL: AV: AV Write of address 003D3CA4
- R59 FAIL: AV: AV Read of address 00000014
- R60 FAIL: resumed run ended paused
- R61 FAIL: output ""
- R63 FAIL: raised EAccessViolation: AV Read of address 00000030
- R65 FAIL: raised EAccessViolation: AV Read of address 00000014
- R66 FAIL: answered Empty
- R68 FAIL: the caller's record became A=99
- R69 FAIL: the event was cleared
- R70 FAIL: raised EAccessViolation: AV Read of address 0000000C
- R71 FAIL: raised EAccessViolation: AV Read of address 0000000C
- K09 FAIL: compile: [Error] (1:56): Type mismatch (output "")
- K10 FAIL: compile: [Error] (1:56): Type mismatch (output "")
- K16 FAIL: compile: [Error] (1:72): Type mismatch (output "")
- K17 FAIL: got "0", want "77"
- K18 FAIL: got "0", want "78"
- K19 FAIL: got "", want "after"
- K20 FAIL: run: Could not call proc (output "")
- D01 FAIL: ran on: status 1, output "1"
- D02 FAIL: debugger left paused, output "1,2"
- D05 FAIL: raised EAccessViolation: AV Read of address 00000004
- D06 FAIL: depth 1, stack ""
- D09 FAIL: 5000 statements 75389 ticks, 40000 statements 4915677 ticks
- L01 FAIL: load: Cannot Import dll:\..\kernel32.dll" (output "")
- L04 FAIL: got "0", want "126"
- L05 FAIL: got "1", want "2"
- L06 FAIL: got "1,3", want "1,2"
- L07 SKIP: UnloadAll is not declared on this tree
- B01 FAIL: run: Exception: AV Read of address 00000008 (output "")
- B02 FAIL: got "2,4,8,16", want "1,2,3,4"
- B03 FAIL: [Error] (1:26): Unknown identifier 'FILTEROPTIONS'
- B04 FAIL: compile: [Error] (1:14): Unknown identifier 'ftSingle' (output "")
- B05 FAIL: [Error] (1:19): Unknown type 'TFieldChars'
- B06 FAIL: [Error] (1:55): Type mismatch
- B07 FAIL: [Error] (1:49): Type mismatch
- B08 FAIL: load: Cannot Import ASSIGNVALUES (output "")
- B09 FAIL: run: Exception: Abstract Error (output "")
- B10 FAIL: run: Exception: AV Read of address 0000001C (output "")
- P01 FAIL: gave "                                          bad        ok"
- P02 FAIL: gave "(*)             *)          bad        ok"
- P03 FAIL: gave "(*$IFDEF NEVER*)bad(*$ENDIF*)ok"
- P05 FAIL: accepted, gave "         "
- P07 FAIL: gave "" Unknown compiler directives in 'main' at 1:1
- P08 FAIL: second call refused: Define not closed
- P09 FAIL: the preprocessor keeps the caller's list
- P10 FAIL: directive at row 2 col 3
- P11 FAIL: directive at row 1 col 6
- P12 FAIL: the scanner stands at 5 of 4
- P13 FAIL: the scanner stands at 5 of 4
- P14 FAIL: message at position 37 of the main text, want 21
- P15 FAIL: message at 2:26, file "main", want 2:12
- P17 FAIL: message at 7:1, file "", want 4:1
- P18 FAIL: accepted, gave "begin x := 'abc           ' end."
- P19 FAIL: compile: [Error] (1:39): Unexpected end of file (output "")
- P20 FAIL: refused: Too many nested include files while processing 'a.inc' from 'main'
- H01 FAIL: got "705032704,1705032704", want "5000000000,6000000000"
- H03 FAIL: compile: [Error] (1:54): period ('.') expected (output "")
- H04 FAIL: got "65535", want "65280"
- H05 FAIL: AV Read of address 00000008
- H06 FAIL: run: Exception: AV Execution of address 012FF488 (output "")
- H07 FAIL: run: Exception: AV Execution of address 00B7F3DC (output "")
- H08 FAIL: compile: [Error] (1:115): Type mismatch (output "")
- H09 FAIL: run: Exception: AV Execution of address 0093F448 (output "")
- H10 FAIL: got "0,x", want "7,x"
- H11 FAIL: run: Exception: List index out of bounds (1).  TStringList range is 0..0 (output "1")
- H12 FAIL: got "1", want "5"
- H13 FAIL: got "-1", want "77"
- H14 FAIL: got "-1", want "78"
- H15 FAIL: compile: [Error] (1:135): Invalid number of parameters (output "")
- H16 FAIL: TParser declared without streams
- H17 FAIL: got "-0.5", want "-1.5"
- V01 FAIL: got "8,9,10", want "12,13,14"
- V02 FAIL: compile: [Error] (1:14): Unknown identifier 'alCustom' (output "")
- V03 FAIL: compile: [Error] (1:33): Unknown identifier 'ssTouch' (output "")
- V04 FAIL: got "0,8,65", want "7,8,65"
- V05 FAIL: [Error] (1:38): Unknown identifier 'POPUPMENU'
- V06 FAIL: [Error] (1:39): Unknown identifier 'POPUPMENU'
- V07 FAIL: [Error] (1:28): Unknown identifier 'KIND'
- V08 FAIL: [Error] (1:37): Unknown identifier 'MENU'
- V09 FAIL: compile: [Error] (1:14): Unknown identifier 'lbVirtualOwnerDraw' (output "")
- V10 FAIL: got "False,False", want "True,True"
- V11 FAIL: got "2", want "1"
- V12 FAIL: compile: [Error] (1:51): Unknown identifier 'BORDERSTYLE' (output "")
- V13 FAIL: got "<6261>cs", want "abc"
- V15 FAIL: load: Cannot Import PIXELSPERINCH (output "")
- V16 FAIL: got "1", want "2"
- V17 FAIL: got "4464", want "70000"
- V18 FAIL: compiled
- V20 FAIL: (no message)
- V21 FAIL: got "<00AC>", want "<20AC>"
- V22 FAIL: script read "<00AC>", Delphi got U+2078
- V23 FAIL: Delphi got U+0400
- M01 FAIL: False with no error
- M02 FAIL: Unknown procedure
- M03 FAIL: output "", error No Error
- M04 FAIL: GetCompiled returned the previous script
- M05 FAIL: the script text is gone
- M06 FAIL: A holds B's collection
- M07 FAIL: raised EAccessViolation: AV Read of address 00000004
- M08 FAIL: answered for a dotted name
- M09 FAIL: raised Exception: Not running
- M10 FAIL: position 0 gives 0, position 1000 gives 0
- M11 FAIL: nested compile: compiled, output "1"
- M12 FAIL: output ""

### pr333-32-default

- C11 FAIL: raised EAccessViolation: AV Read of address 00000002
- C119 SKIP: needs PS_USESSUPPORT
- C120 SKIP: needs PS_USESSUPPORT
- C121 SKIP: needs PS_USESSUPPORT
- C126 SKIP: Win64 only
- R07 FAIL: run: Could not call proc (output "")
- R08 FAIL: run: Could not call proc (output "")
- R23 FAIL: got "253", want "-3"
- R25 FAIL: got "4294967293", want "-3"
- K09 FAIL: run: Exception: AV Execution of address 008FF820 (output "")
- K10 FAIL: raised EAccessViolation: AV Read of address 0000005D
- K16 FAIL: raised EAccessViolation: AV Read of address FFFFFFFE
- K20 FAIL: run: Could not call proc (output "")

### pr333-32-classic

- C126 SKIP: Win64 only
- R23 FAIL: got "253", want "-3"
- R25 FAIL: got "4294967293", want "-3"

### pr333-64-default

- C11 FAIL: raised EAccessViolation: AV Read of address 00000138FFFFFFFE
- C119 SKIP: needs PS_USESSUPPORT
- C120 SKIP: needs PS_USESSUPPORT
- C121 SKIP: needs PS_USESSUPPORT
- R07 FAIL: run: Could not call proc (output "")
- R08 FAIL: run: Could not call proc (output "")
- R23 FAIL: got "253", want "-3"
- R25 FAIL: got "4294967293", want "-3"
- R67 SKIP: x87 only
- K09 FAIL: raised EAccessViolation: AV Read of address 000001CB0000003A
- K10 FAIL: raised EAccessViolation: AV Read of address 0000022600000044
- K16 FAIL: raised EAccessViolation: AV Read of address 00000222FFFFFFFA
- K20 FAIL: run: Could not call proc (output "")

### pr333-64-classic

- R23 FAIL: got "253", want "-3"
- R25 FAIL: got "4294967293", want "-3"
- R67 SKIP: x87 only

### workdir-32-default

- C03 FAIL: got "2,1", want "1,1"
- C04 FAIL: compile: [Error] (1:44): Type mismatch (output "")
- C05 FAIL: compile: [Error] (1:45): Type mismatch (output "")
- C06 FAIL: compile: [Error] (1:71): Type mismatch (output "")
- C07 FAIL: compile: [Error] (1:82): Type mismatch (output "")
- C08 FAIL: compile: [Error] (1:128): Type mismatch (output "")
- C09 FAIL: compile: [Error] (1:98): Type mismatch (output "")
- C10 FAIL: compile: [Error] (1:118): Type mismatch (output "")
- C11 FAIL: compile: [Error] (1:58): Type mismatch (output "")
- C12 FAIL: compile: [Error] (1:73): Type mismatch (output "")
- C15 FAIL: EAccessViolation: AV Read of address 0000000C
- C16 FAIL: EAccessViolation: AV Read of address 0000000C
- C17 FAIL: EAccessViolation: AV Read of address 0000000C
- C18 FAIL: EAccessViolation: AV Read of address 0000000C
- C19 FAIL: EAccessViolation: AV Read of address 0000000C
- C20 FAIL: EAccessViolation: AV Read of address 0000000C
- C21 FAIL: EAccessViolation: AV Read of address 0000000C
- C22 FAIL: EAccessViolation: AV Read of address 0000000C
- C23 FAIL: EAccessViolation: AV Read of address 0000000C
- C24 FAIL: got "300", want "44"
- C25 FAIL: got "300", want "44"
- C26 FAIL: got "300", want "44"
- C27 FAIL: got "4294967295", want "-1"
- C28 FAIL: got "Empty", want "0"
- C30 FAIL: got "255", want "1"
- C31 FAIL: got "True,True", want "False,False"
- C32 FAIL: got "False", want "True"
- C33 FAIL: got "1", want "0"
- C37 FAIL: got "10,0", want "0,10"
- C38 FAIL: got "10,0", want "0,10"
- C39 FAIL: got "10,-10", want "1,0"
- C40 FAIL: got "255,4294967295", want "-1,-1"
- C41 FAIL: got "1", want "-4294967295"
- C42 FAIL: compile: [Error] (1:26): Type mismatch (output "")
- C43 FAIL: got "256", want "0"
- C44 FAIL: got "-1", want "255"
- C45 FAIL: got "-1", want "4294967295"
- C48 FAIL: got "7", want "0"
- C50 FAIL: got "False,False", want "True,True"
- C51 FAIL: got "7", want "0"
- C52 FAIL: got "7", want "0"
- C53 FAIL: got "-128", want "128"
- C55 FAIL: got "705032704,705032704", want "5000000000,5000000000"
- C56 FAIL: got "False", want "True"
- C57 FAIL: got "False", want "True"
- C58 FAIL: got "5", want "3"
- C59 FAIL: got "3", want "1"
- C60 FAIL: got "2,3", want "1,2"
- C62 FAIL: got "3", want "1"
- C63 FAIL: got "0", want "7"
- C64 FAIL: got "0", want "7"
- C66 FAIL: run: Out Of Stack Range (output "")
- C67 FAIL: got "abb", want "ab"
- C68 FAIL: run: Out Of Stack Range (output "")
- C69 FAIL: hang: killed after 20 s
- C70 FAIL: compile: (no message) (output "")
- C71 FAIL: compile: EAccessViolation: AV Read of address 00000010 (output "")
- C72 FAIL: compile: [Error] (1:76): Type mismatch (output "")
- C73 FAIL: compile: [Error] (1:78): Type mismatch (output "")
- C74 FAIL: compile: [Error] (1:68): Type mismatch (output "")
- C75 FAIL: compile: [Error] (1:73): Type mismatch (output "")
- C76 FAIL: got "256", want "1"
- C77 FAIL: compile: [Error] (1:40): Type mismatch (output "")
- C78 FAIL: compile: [Error] (1:67): Type mismatch (output "")
- C79 FAIL: compiled
- C80 FAIL: compiled
- C81 FAIL: compiled
- C82 FAIL: compiled
- C83 FAIL: got "0", want "1"
- C84 FAIL: compiled
- C85 FAIL: compiled
- C86 FAIL: compiled
- C88 FAIL: run: Type Mismatch (output "")
- C89 FAIL: run: Type Mismatch (output "")
- C90 FAIL: compiled
- C91 FAIL: EInvalidOp: Invalid floating point operation
- C92 FAIL: compiled
- C93 FAIL: got "1", want "2"
- C94 FAIL: compiled
- C95 FAIL: compiled
- C97 FAIL: compiled
- C99 FAIL: got "False", want "True"
- C100 FAIL: compiled
- C101 FAIL: compiled
- C102 FAIL: message without "not supported": [Error] (1:42): Semicolon (';') expected
- C104 FAIL: compiled
- C105 FAIL: message without "nope": [Error] (1:11): Unknown identifier ''
- C106 FAIL: compiled
- C107 FAIL: run: Type Mismatch (output "")
- C108 FAIL: compiled
- C110 FAIL: compiled
- C111 FAIL: compiled
- C112 FAIL: got "2", want "99"
- C113 FAIL: compile: [Error] (1:87): Unknown identifier '1' (output "")
- C114 FAIL: compiled
- C115 FAIL: EAccessViolation: AV Read of address 0000002C
- C117 FAIL: got "True,True", want "False,True"
- C118 FAIL: run: Null Pointer Exception (output "")
- C119 FAIL: the program's block did not run, output "2"
- C120 FAIL: [Error] U1(1:35): Unexpected end of file
- C121 FAIL: module "": [Error] (1:30): Unsatisfied Forward UF
- C122 FAIL: host imports ran 2 times
- C124 FAIL: module of the message is "System"
- C125 FAIL: 2 messages, last "[Error] (1:36): "
- C126 SKIP: Win64 only
- C127 FAIL: heap grew 33600 bytes over 200 runs
- C128 FAIL: heap grew 38400 bytes over 200 runs
- C129 FAIL: heap grew 38400 bytes over 200 runs
- C130 FAIL: published property V not declared
- C131 FAIL: second registration accepted
- C132 FAIL: raised EAccessViolation: AV Read of address 00000008
- R01 FAIL: load: Cannot Import STRGET2 (output "")
- R02 FAIL: run: Array index out of bounds (1). Length is 0. (output "0")
- R03 FAIL: got "5", want "1"
- R06 FAIL: run: Null Pointer Exception (output "")
- R07 FAIL: run: Type Mismatch (output "")
- R08 FAIL: run: Exception: AV Read of address 0000000C (output "")
- R09 FAIL: crash: exit code -1073741819 ($C0000005)
- R10 FAIL: got "0", want "1,2"
- R12 FAIL: got "True,True,False,False", want "False,False,True,True"
- R13 FAIL: run: Exception: Type Mismatch (output "")
- R14 FAIL: got "True", want "False"
- R15 FAIL: got "True,False", want "False,False"
- R16 FAIL: got "1", want "0"
- R17 FAIL: got "254", want "255"
- R21 FAIL: got "10,0", want "0,10"
- R22 FAIL: got "10", want "1"
- R23 FAIL: got "0", want "-3"
- R24 FAIL: got "10", want "1"
- R25 FAIL: got "0", want "-3"
- R26 FAIL: got "-10,0", want "0,10"
- R27 FAIL: run: Could not call proc (output "")
- R28 FAIL: compiled
- R29 FAIL: got "0", want "42"
- R30 FAIL: run: Type Mismatch (output "")
- R31 FAIL: got "0", want "1"
- R32 FAIL: got "-1", want "0"
- R33 FAIL: run: Out Of Stack Range (output "1,2")
- R34 FAIL: run: Out Of Stack Range (output "2,3,nothing raised")
- R35 FAIL: run: x (output "2,caught,3")
- R36 FAIL: run: x (output "caught,1,2")
- R37 FAIL: got ",1", want "boom,1"
- R38 FAIL: got "1", want "1,boom"
- R39 FAIL: run: x (output "1")
- R40 FAIL: run: x (output "")
- R41 FAIL: got "1,2", want "1,3"
- R45 FAIL: hang: killed after 20 s
- R46 FAIL: run: Exception: Type Mismatch (output "")
- R47 FAIL: run: Exception: Type Mismatch (output "False")
- R48 FAIL: got "False,True", want "True,True"
- R49 FAIL: run: Exception: AV Read of address 00000014 (output "")
- R50 FAIL: run: Type Mismatch (output "")
- R51 FAIL: run: Cannot cast an interface IFOO (output "")
- R52 FAIL: run: Cannot cast an interface IFOO (output "")
- R53 FAIL: run: Interface not supported (output "")
- R55 FAIL: got "1", want "2"
- R56 FAIL: got "1,5", want "2,5"
- R58 FAIL: AV: AV Write of address 0036355C
- R59 FAIL: AV: AV Read of address 00000014
- R60 FAIL: resumed run ended paused
- R61 FAIL: output ""
- R63 FAIL: raised EAccessViolation: AV Read of address 00000030
- R65 FAIL: raised EAccessViolation: AV Read of address 00000014
- R66 FAIL: answered Byte
- R68 FAIL: the caller's record became A=99
- R69 FAIL: the event was cleared
- R70 FAIL: raised EAccessViolation: AV Read of address 0000000C
- R71 FAIL: raised EAccessViolation: AV Read of address 0000000C
- K09 FAIL: compile: [Error] (1:56): Type mismatch (output "")
- K10 FAIL: compile: [Error] (1:56): Type mismatch (output "")
- K16 FAIL: compile: [Error] (1:72): Type mismatch (output "")
- K17 FAIL: got "0", want "77"
- K18 FAIL: got "0", want "78"
- K19 FAIL: got "", want "after"
- K20 FAIL: run: Could not call proc (output "")
- D01 FAIL: ran on: status 1, output "1"
- D02 FAIL: debugger left paused, output "1,2"
- D06 FAIL: depth 1, stack "()"
- D09 FAIL: 5000 statements 74242 ticks, 40000 statements 4783869 ticks
- L01 FAIL: load: Cannot Import dll:\..\kernel32.dll" (output "")
- L04 FAIL: got "0", want "126"
- L05 FAIL: got "1", want "2"
- L06 FAIL: got "1,3", want "1,2"
- L07 SKIP: UnloadAll is not declared on this tree
- B01 FAIL: run: Exception: AV Read of address 00000008 (output "")
- B02 FAIL: got "2,4,8,16", want "1,2,3,4"
- B03 FAIL: [Error] (1:26): Unknown identifier 'FILTEROPTIONS'
- B04 FAIL: compile: [Error] (1:14): Unknown identifier 'ftSingle' (output "")
- B05 FAIL: [Error] (1:19): Unknown type 'TFieldChars'
- B06 FAIL: [Error] (1:55): Type mismatch
- B07 FAIL: [Error] (1:49): Type mismatch
- B08 FAIL: load: Cannot Import ASSIGNVALUES (output "")
- B09 FAIL: run: Exception: Abstract Error (output "")
- B10 FAIL: run: Exception: AV Read of address 0000001C (output "")
- B11 FAIL: got "2", want "1"
- P01 FAIL: gave "                                          bad        ok"
- P02 FAIL: gave "(*)             *)          bad        ok"
- P03 FAIL: gave "(*$IFDEF NEVER*)bad(*$ENDIF*)ok"
- P05 FAIL: accepted, gave "         "
- P07 FAIL: gave "" Unknown compiler directives in 'main' at 1:1
- P08 FAIL: second call refused: Define not closed
- P09 FAIL: the preprocessor keeps the caller's list
- P10 FAIL: directive at row 2 col 3
- P12 FAIL: the scanner stands at 5 of 4
- P13 FAIL: the scanner stands at 5 of 4
- P14 FAIL: message at position 37 of the main text, want 21
- P15 FAIL: message at 2:26, file "main", want 2:12
- P17 FAIL: message at 7:1, file "", want 4:1
- P18 FAIL: accepted, gave "begin x := 'abc           ' end."
- P19 FAIL: compile: [Error] (1:39): Unexpected end of file (output "")
- P20 FAIL: refused: Too many nested include files while processing 'a.inc' from 'main'
- H01 FAIL: got "705032704,1705032704", want "5000000000,6000000000"
- H03 FAIL: compile: [Error] (1:54): period ('.') expected (output "")
- H04 FAIL: got "65535", want "65280"
- H05 FAIL: AV Read of address 00000008
- H06 FAIL: run: Exception: AV Execution of address 0113F4A0 (output "")
- H07 FAIL: run: Exception: AV Execution of address 009AF780 (output "")
- H08 FAIL: compile: [Error] (1:115): Type mismatch (output "")
- H09 FAIL: run: Exception: AV Execution of address 005BF520 (output "")
- H13 FAIL: got "-1", want "77"
- H14 FAIL: got "-1", want "78"
- H15 FAIL: compile: [Error] (1:135): Invalid number of parameters (output "")
- H16 FAIL: TParser declared without streams
- H17 FAIL: got "-0.5", want "-1.5"
- V01 FAIL: got "8,9,10", want "12,13,14"
- V02 FAIL: compile: [Error] (1:14): Unknown identifier 'alCustom' (output "")
- V03 FAIL: compile: [Error] (1:33): Unknown identifier 'ssTouch' (output "")
- V04 FAIL: got "0,8,65", want "7,8,65"
- V05 FAIL: [Error] (1:38): Unknown identifier 'POPUPMENU'
- V06 FAIL: [Error] (1:39): Unknown identifier 'POPUPMENU'
- V07 FAIL: [Error] (1:28): Unknown identifier 'KIND'
- V08 FAIL: [Error] (1:37): Unknown identifier 'MENU'
- V09 FAIL: compile: [Error] (1:14): Unknown identifier 'lbVirtualOwnerDraw' (output "")
- V10 FAIL: got "False,False", want "True,True"
- V11 FAIL: got "2", want "1"
- V12 FAIL: compile: [Error] (1:51): Unknown identifier 'BORDERSTYLE' (output "")
- V15 FAIL: load: Cannot Import PIXELSPERINCH (output "")
- V16 FAIL: got "1", want "2"
- V17 FAIL: got "4464", want "70000"
- V18 FAIL: compiled
- V20 FAIL: (no message)
- M01 FAIL: False with no error
- M02 FAIL: Unknown procedure
- M03 FAIL: output "", error No Error
- M04 FAIL: GetCompiled returned the previous script
- M05 FAIL: the script text is gone
- M06 FAIL: A holds B's collection
- M08 FAIL: answered for a dotted name
- M09 FAIL: raised Exception: Not running
- M10 FAIL: position 0 gives 0, position 1000 gives 0
- M11 FAIL: nested compile: compiled, output "1"
- M12 FAIL: output ""

### merged-32-default

- C42 FAIL: compile: [Error] (1:26): Type mismatch (output "")
- C72 FAIL: compile: [Error] (1:76): Type mismatch (output "")
- C73 FAIL: compile: [Error] (1:78): Type mismatch (output "")
- C74 FAIL: compile: [Error] (1:68): Type mismatch (output "")
- C75 FAIL: compile: [Error] (1:73): Type mismatch (output "")
- C76 FAIL: compile: [Error] (1:72): Type mismatch (output "")
- C77 FAIL: compile: [Error] (1:40): Type mismatch (output "")
- C78 FAIL: compile: [Error] (1:67): Type mismatch (output "")
- C83 FAIL: compile: [Error] (1:186): Type mismatch (output "")
- C126 SKIP: Win64 only
- R07 FAIL: run: Could not call proc (output "")
- R08 FAIL: run: Exception: AV Read of address 0000000C (output "")
- R23 FAIL: got "253", want "-3"
- R25 FAIL: got "4294967293", want "-3"
- R49 FAIL: run: Could not call proc (output "")
- K20 FAIL: run: Could not call proc (output "")
- B11 FAIL: got "2", want "1"
- V11 FAIL: got "2", want "1"

### merged-32-classic

- C42 FAIL: compile: [Error] (1:26): Type mismatch (output "")
- C72 FAIL: compile: [Error] (1:76): Type mismatch (output "")
- C73 FAIL: compile: [Error] (1:78): Type mismatch (output "")
- C74 FAIL: compile: [Error] (1:68): Type mismatch (output "")
- C75 FAIL: compile: [Error] (1:73): Type mismatch (output "")
- C76 FAIL: compile: [Error] (1:72): Type mismatch (output "")
- C77 FAIL: compile: [Error] (1:40): Type mismatch (output "")
- C78 FAIL: compile: [Error] (1:67): Type mismatch (output "")
- C83 FAIL: compile: [Error] (1:186): Type mismatch (output "")
- C126 SKIP: Win64 only
- R23 FAIL: got "253", want "-3"
- R25 FAIL: got "4294967293", want "-3"
- R49 FAIL: run: Could not call proc (output "")
- B11 FAIL: got "2", want "1"
- V11 FAIL: got "2", want "1"

### merged-64-default

- C42 FAIL: compile: [Error] (1:26): Type mismatch (output "")
- C72 FAIL: compile: [Error] (1:76): Type mismatch (output "")
- C73 FAIL: compile: [Error] (1:78): Type mismatch (output "")
- C74 FAIL: compile: [Error] (1:68): Type mismatch (output "")
- C75 FAIL: compile: [Error] (1:73): Type mismatch (output "")
- C76 FAIL: compile: [Error] (1:72): Type mismatch (output "")
- C77 FAIL: compile: [Error] (1:40): Type mismatch (output "")
- C78 FAIL: compile: [Error] (1:67): Type mismatch (output "")
- C83 FAIL: compile: [Error] (1:186): Type mismatch (output "")
- R07 FAIL: run: Could not call proc (output "")
- R08 FAIL: run: Exception: AV Read of address 0000000000000018 (output "")
- R23 FAIL: got "253", want "-3"
- R25 FAIL: got "4294967293", want "-3"
- R49 FAIL: run: Could not call proc (output "")
- R67 SKIP: x87 only
- K20 FAIL: run: Could not call proc (output "")
- B11 FAIL: got "2", want "1"
- V11 FAIL: got "2", want "1"

### merged-64-classic

- C42 FAIL: compile: [Error] (1:26): Type mismatch (output "")
- C72 FAIL: compile: [Error] (1:76): Type mismatch (output "")
- C73 FAIL: compile: [Error] (1:78): Type mismatch (output "")
- C74 FAIL: compile: [Error] (1:68): Type mismatch (output "")
- C75 FAIL: compile: [Error] (1:73): Type mismatch (output "")
- C76 FAIL: compile: [Error] (1:72): Type mismatch (output "")
- C77 FAIL: compile: [Error] (1:40): Type mismatch (output "")
- C78 FAIL: compile: [Error] (1:67): Type mismatch (output "")
- C83 FAIL: compile: [Error] (1:186): Type mismatch (output "")
- R23 FAIL: got "253", want "-3"
- R25 FAIL: got "4294967293", want "-3"
- R49 FAIL: run: Could not call proc (output "")
- R67 SKIP: x87 only
- B11 FAIL: got "2", want "1"
- V11 FAIL: got "2", want "1"
