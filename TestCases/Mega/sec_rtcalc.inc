{ The calculation, the comparison and the assignment of the interpreter on every pair of types, by bytecode made by hand
  (the builder is in sec_rt.inc). The compiler widens and refuses, so compiled code reaches a part of their arms; the
  rest is what an image of an older or another compiler may ask for. Each result is the plain arithmetic or a type
  mismatch, never another number. Pairs marked strict have to give the number. }

const
  RcOpName: array[0..9] of string = ('add', 'sub', 'mul', 'div', 'mod', 'shl', 'shr', 'and', 'or', 'xor');
  RcCmpName: array[0..5] of string = ('ge', 'le', 'gt', 'lt', 'ne', 'eq');
  RcTypeCount = 21;
  RcTypes: array[0..RcTypeCount - 1] of Integer = (RtTU8, RtTS8, RtTU16, RtTS16, RtTU32, RtTInt, RtTS64, RtTU64,
    RtTSgl, RtTDbl, RtTExt, RtTCur, RtTChar, RtTACh, RtTWCh, RtTStr, RtTAStr, RtTWStr, RtTUStr, RtTPCh, RtTVar);
  RcFirstReal = 8;
  RcFirstChar = 12;
  RcFirstText = 15;
  RcVariantAt = 20;

var
  GRcOp: Integer = 0;
  GRcAt: Integer = 0;

function RcIsInt(Idx: Integer): Boolean;
begin
  Result := Idx < RcFirstReal;
end;

function RcIsReal(Idx: Integer): Boolean;
begin
  Result := (Idx >= RcFirstReal) and (Idx < RcFirstChar);
end;

function RcIsText(Idx: Integer): Boolean;
begin
  Result := (Idx >= RcFirstChar) and (Idx < RcVariantAt);
end;

function RcCell(E: TPSExec; T: Integer): Pointer;
begin
  Result := @PPSVariantData(E.GetVarNo(T)).Data;
end;

{ the global of type T holds the number as that type can: a character of that code, a text of that one character }
procedure RcPoke(E: TPSExec; T: Integer; N: Int64; AsText: Boolean);
var
  p: Pointer;
  lText: string;
begin
  p := RcCell(E, T);
  lText := string(Char(Byte(N)));
  case T of
    RtTU8: tbtu8(p^) := N;
    RtTS8: tbts8(p^) := N;
    RtTU16: tbtu16(p^) := N;
    RtTS16: tbts16(p^) := N;
    RtTU32: tbtu32(p^) := N;
    RtTInt: tbts32(p^) := N;
    RtTS64: tbts64(p^) := N;
    RtTU64: tbtu64(p^) := N;
    RtTSgl: tbtsingle(p^) := N;
    RtTDbl: tbtdouble(p^) := N;
    RtTExt: tbtextended(p^) := N;
    RtTCur: tbtcurrency(p^) := N;
    RtTChar: tbtchar(p^) := tbtchar(Byte(N));
    RtTACh: TbtAnsiChar(p^) := TbtAnsiChar(Byte(N));
    RtTWCh: tbtwidechar(p^) := tbtwidechar(Word(N));
    RtTStr, RtTPCh: tbtstring(p^) := tbtstring(lText);
    RtTAStr: TbtAnsiString(p^) := TbtAnsiString(lText);
    RtTWStr: tbtwidestring(p^) := tbtwidestring(lText);
    RtTUStr: tbtunicodestring(p^) := tbtunicodestring(lText);
    RtTVar:
      if AsText then
        Variant(p^) := lText
      else
        Variant(p^) := Integer(N);
  end;
end;

{ numbers in thousandths, a character and a text as text, a Variant as it prints }
function RcPeek(E: TPSExec; T: Integer): string;
var
  p: Pointer;
begin
  p := RcCell(E, T);
  case T of
    RtTU8: Result := IntToStr(Int64(tbtu8(p^)) * 1000);
    RtTS8: Result := IntToStr(Int64(tbts8(p^)) * 1000);
    RtTU16: Result := IntToStr(Int64(tbtu16(p^)) * 1000);
    RtTS16: Result := IntToStr(Int64(tbts16(p^)) * 1000);
    RtTU32: Result := IntToStr(Int64(tbtu32(p^)) * 1000);
    RtTInt, RtTInt2: Result := IntToStr(Int64(tbts32(p^)) * 1000);
    RtTS64: Result := IntToStr(tbts64(p^) * 1000);
    RtTU64: Result := IntToStr(Int64(tbtu64(p^)) * 1000);
    RtTSgl: Result := IntToStr(Round(tbtsingle(p^) * 1000));
    RtTDbl: Result := IntToStr(Round(tbtdouble(p^) * 1000));
    RtTExt: Result := IntToStr(Round(tbtextended(p^) * 1000));
    RtTCur: Result := IntToStr(Round(tbtcurrency(p^) * 1000));
    RtTChar: Result := string(tbtstring(tbtchar(p^)));
    RtTACh: Result := string(TbtAnsiString(TbtAnsiChar(p^)));
    RtTWCh: Result := string(tbtwidestring(tbtwidechar(p^)));
    RtTStr, RtTPCh: Result := string(tbtstring(p^));
    RtTAStr: Result := string(TbtAnsiString(p^));
    RtTWStr: Result := string(tbtwidestring(p^));
    RtTUStr: Result := string(tbtunicodestring(p^));
    RtTVar: Result := VarToStr(Variant(p^));
  else
    Result := '?';
  end;
end;

{ the source is reached through a pointer to a pointer: the arm each of these routines has for it }
procedure RcPointTo(E: TPSExec; T: Integer);
var
  lCell: Pointer;
begin
  lCell := RcCell(E, RtTStatP);
  Pointer(lCell^) := RcCell(E, T);
  Pointer(Pointer(IPointer(lCell) + PointerSize)^) := E.GetTypeNo(T);
  PPSVariantPointer(E.GetVarNo(RtTPtr))^.DataDest := lCell;
  PPSVariantPointer(E.GetVarNo(RtTPtr))^.DestType := E.GetTypeNo(RtTPtr);
end;

function RcMismatch: string;
begin
  Result := '#' + ErrName(ErTypeMismatch);
end;

function RcVerdict(E: TPSExec): string;
begin
  if (E.ExceptionCode = ErException) and (string(E.ExceptionString) = 'Type Mismatch') then
    Result := RcMismatch { how the arms refuse }
  else
    Result := '#' + ErrName(E.ExceptionCode);
end;

{ one instruction on two globals; the shown global after it, or the error it ended with }
function RcRun(const Code: TbtAnsiString; T1, T2: Integer; N1, N2: Int64; AsText, Via: Boolean; Show: Integer): string;
var
  E: TPSExec;
begin
  E := TPSExec.Create;
  try
    E.RegisterFunctionName(RtHostFalseName, RtHostFalse, nil, nil);
    if not E.LoadData(RtImg(Code + RtB(Cm_R), RtB(Cm_R))) then
    begin
      Result := '#L:' + ErrName(E.ExceptionCode);
      Exit;
    end;
    RcPoke(E, T1, N1, AsText);
    if T2 <> T1 then
      RcPoke(E, T2, N2, AsText);
    if Via then
      RcPointTo(E, T2);
    E.RunScript;
    if E.ExceptionCode = ErNoError then
      Result := RcPeek(E, Show)
    else
      Result := RcVerdict(E);
  finally
    E.Free;
  end;
end;

function RcOperand(T: Integer; Via: Boolean): TbtAnsiString;
begin
  if Via then
    Result := RtG(RtTPtr)
  else
    Result := RtG(T);
end;

{ --- calculation: 100 op 8, and -100 op 8 for what has a sign }

function RcTruth(Op, DestIdx, SrcIdx: Integer; A, B: Int64): string;
var
  r: Int64;
begin
  if RcIsReal(DestIdx) then
  begin
    case Op of
      0: Result := IntToStr((A + B) * 1000);
      1: Result := IntToStr((A - B) * 1000);
      2: Result := IntToStr(A * B * 1000);
      3: Result := IntToStr(A * 1000 div B);
    else
      Result := RcMismatch;
    end;
    Exit;
  end;
  case Op of
    0: r := A + B;
    1: r := A - B;
    2: r := A * B;
    3:
      if RcTypes[SrcIdx] = RtTU64 then
        r := Int64(tbtu64(A) div tbtu64(B)) { as in Delphi: a UInt64 takes the other side for one }
      else
        r := A div B;
    4:
      if RcTypes[SrcIdx] = RtTU64 then
        r := Int64(tbtu64(A) mod tbtu64(B))
      else
        r := A mod B;
    5: r := A shl B;
    6: r := A shr B;
    7: r := A and B;
    8: r := A or B;
  else
    r := A xor B;
  end;
  case RcTypes[DestIdx] of
    RtTU8: r := Byte(r);
    RtTS8: r := ShortInt(r);
    RtTU16: r := Word(r);
    RtTS16: r := SmallInt(r);
    RtTU32: r := Cardinal(r);
    RtTInt: r := Integer(r);
  end;
  Result := IntToStr(r * 1000);
end;

procedure RcCalcOne(var Bad: string; Op, DestIdx, SrcIdx: Integer; A: Int64; Via: Boolean);
var
  lDest, lSrc: Integer;
  lA, lB: Int64;
  lGot, lWant: string;
  lStrict: Boolean;
begin
  lDest := RcTypes[DestIdx];
  lSrc := RcTypes[SrcIdx];
  lA := A;
  lB := 8;
  if DestIdx = SrcIdx then
    lA := lB; { one global }
  lGot := RcRun(RtB(CM_CA) + RtB(Op) + RtG(lDest) + RcOperand(lSrc, Via), lDest, lSrc, lA, lB, False, Via, lDest);
  lWant := RcTruth(Op, DestIdx, SrcIdx, lA, lB);
  { what no type of the compiler asks for: a real source for an integer, a character for a real }
  lStrict := (RcIsInt(DestIdx) and RcIsInt(SrcIdx)) or (RcIsReal(DestIdx) and (RcIsInt(SrcIdx) or RcIsReal(SrcIdx)));
  if (lGot <> lWant) and (lStrict or (lGot <> RcMismatch)) then
    Bad := Bad + Format(' %d%s%d%s=%s/%s', [lDest, RcOpName[Op], lSrc, Copy('^', 1, Ord(Via)), lGot, lWant]);
end;

procedure RcCalcTest;
var
  lSrc: Integer;
  lVia: Boolean;
  lBad: string;
begin
  lBad := '';
  for lSrc := 0 to RcFirstText - 1 do
    if lSrc <> RcVariantAt then
      for lVia := False to True do
      begin
        RcCalcOne(lBad, GRcOp, GRcAt, lSrc, 100, lVia);
        if (GRcOp <> 5) and (GRcOp <> 6) and (RcTypes[GRcAt] in [RtTS8, RtTS16, RtTInt, RtTS64, RtTSgl, RtTDbl, RtTExt, RtTCur]) then
          RcCalcOne(lBad, GRcOp, GRcAt, lSrc, -100, lVia);
      end;
  { and a Variant, as a source }
  for lVia := False to True do
    RcCalcOne(lBad, GRcOp, GRcAt, RcVariantAt, 100, lVia);
  RN('ok' + lBad);
end;

{ a character plus or minus a number, a text plus a text; the rest is no calculation }
procedure RcCalcTextTest;
var
  lSrc, lDest: Integer;
  lVia: Boolean;
  lGot, lWant: string;
  lBad: string;
begin
  lBad := '';
  lDest := RcTypes[GRcAt];
  for lSrc := 0 to RcTypeCount - 1 do
    for lVia := False to True do
    begin
      if lSrc = GRcAt then
        Continue;
      lGot := RcRun(RtB(CM_CA) + RtB(GRcOp) + RtG(lDest) + RcOperand(RcTypes[lSrc], lVia), lDest, RcTypes[lSrc], 65, 1,
        GRcAt >= RcFirstText, lVia, lDest);
      if GRcAt < RcFirstText then
      begin
        { only + and -, and a character moves by the number }
        if GRcOp = 0 then
          lWant := 'B'
        else if GRcOp = 1 then
          lWant := '@'
        else
          lWant := RcMismatch;
      end
      else if GRcOp = 0 then
        lWant := 'A' + string(Char(1))
      else
        lWant := RcMismatch;
      if (lGot <> lWant) and (lGot <> RcMismatch) then
        lBad := lBad + Format(' %d%s%d=%s/%s', [lDest, RcOpName[GRcOp], RcTypes[lSrc], lGot, lWant]);
    end;
  RN('ok' + lBad);
end;

{ what is no number at all, on each kind of calculation }
function RcNoCalc(Dest: Integer; const Src: TbtAnsiString): string;
var
  lOp: Integer;
  lGot: string;
  E: TPSExec;
begin
  Result := 'ok';
  for lOp := 0 to 9 do
  begin
    E := TPSExec.Create;
    try
      E.RegisterFunctionName(RtHostFalseName, RtHostFalse, nil, nil);
      if not E.LoadData(RtImg(RtB(CM_CA) + RtB(lOp) + RtG(Dest) + Src + RtB(Cm_R), RtB(Cm_R))) then
        lGot := '#L'
      else
      begin
        E.RunScript;
        lGot := RcVerdict(E);
      end;
    finally
      E.Free;
    end;
    if lGot <> RcMismatch then
      Result := Result + ' ' + RcOpName[lOp] + '=' + lGot;
  end;
end;

procedure RcNoCalcRecord;
begin
  RN(RcNoCalc(RtTRec, RtC32(1)));
end;

procedure RcNoCalcSet;
begin
  RN(RcNoCalc(RtTSet, RtC32(1)));
end;

procedure RcNoCalcVariantOfRecord;
begin
  RN(RcNoCalc(RtTVar, RtG(RtTRec)));
end;

procedure RcNoCalcCharOfReal;
begin
  RN(RcNoCalc(RtTChar, RtG(RtTDbl)));
end;

{ --- comparison: 65 and 66 as each type holds them }

function RcCmpTruth(Cmd: Integer; N1, N2: Int64): string;
var
  b: Boolean;
begin
  case Cmd of
    0: b := N1 >= N2;
    1: b := N1 <= N2;
    2: b := N1 > N2;
    3: b := N1 < N2;
    4: b := N1 <> N2;
  else
    b := N1 = N2;
  end;
  Result := IntToStr(Ord(b) * 1000);
end;

procedure RcCmpOne(var Bad: string; Cmd, I1, I2: Integer; N1, N2: Int64; Via: Boolean);
var
  lT1, lT2: Integer;
  lGot, lWant: string;
  lStrict: Boolean;
begin
  lT1 := RcTypes[I1];
  lT2 := RcTypes[I2];
  if RcIsInt(I1) and (lT2 = RtTPCh) then
    Exit; { the arms compare a number of the pointer's size with the address, by design }
  if I1 = I2 then
    N1 := N2; { one global }
  lGot := RcRun(RtB(CM_CO) + RtB(Cmd) + RtG(RtTInt2) + RtG(lT1) + RcOperand(lT2, Via), lT1, lT2, N1, N2,
    RcIsText(I1) or RcIsText(I2), Via, RtTInt2);
  lWant := RcCmpTruth(Cmd, N1, N2);
  lStrict := RcIsInt(I1) and RcIsInt(I2);
  if (lGot <> lWant) and (lStrict or (lGot <> RcMismatch)) then
    Bad := Bad + Format(' %d%s%d%s(%d,%d)=%s', [lT1, RcCmpName[Cmd], lT2, Copy('^', 1, Ord(Via)), N1, N2, lGot]);
end;

procedure RcCmpTest;
var
  lI2: Integer;
  lVia: Boolean;
  lBad: string;
begin
  lBad := '';
  for lI2 := 0 to RcTypeCount - 1 do
    for lVia := False to True do
    begin
      RcCmpOne(lBad, GRcOp, GRcAt, lI2, 65, 65, lVia);
      RcCmpOne(lBad, GRcOp, GRcAt, lI2, 65, 66, lVia);
      RcCmpOne(lBad, GRcOp, GRcAt, lI2, 66, 65, lVia);
    end;
  RN('ok' + lBad);
end;

{ --- assignment: 65 as each type holds it }

procedure RcSetTest;
var
  lI2, lT1, lT2: Integer;
  lVia, lStrict: Boolean;
  lGot, lBad: string;
begin
  lBad := '';
  lT1 := RcTypes[GRcAt];
  for lI2 := 0 to RcTypeCount - 1 do
    for lVia := False to True do
    begin
      if lI2 = GRcAt then
        Continue;
      lT2 := RcTypes[lI2];
      if (RcIsReal(GRcAt) or RcIsInt(GRcAt)) and (lT2 = RtTPCh) then
        Continue; { the arms make an address a number, by design }
      lGot := RcRun(RtB(CM_A) + RtG(lT1) + RcOperand(lT2, lVia), lT2, lT2, 65, 65, RcIsText(GRcAt), lVia, lT1);
      if (lGot = '65000') or (lGot = 'A') or (lGot = '65') or (lGot = RcMismatch) then
        lStrict := (lGot = RcMismatch) and (RcIsInt(lI2) or RcIsReal(lI2)) and RcIsReal(GRcAt) or
          (lGot = RcMismatch) and RcIsInt(lI2) and RcIsInt(GRcAt)
      else
        lStrict := True;
      if lStrict then
        lBad := lBad + Format(' %d:=%d%s=%s', [lT1, lT2, Copy('^', 1, Ord(lVia)), lGot]);
    end;
  RN('ok' + lBad);
end;

procedure Sec_rtcalc;
var
  lOp, lAt: Integer;
begin
  Section('rtcalc');
  for lOp := 0 to 9 do
    for lAt := 0 to RcFirstChar - 1 do
    begin
      GRcOp := lOp;
      GRcAt := lAt;
      P(Format('calc.%s.%d', [RcOpName[lOp], RcTypes[lAt]]), RcCalcTest, 'ok');
    end;
  for lOp := 0 to 9 do
    for lAt := RcFirstChar to RcVariantAt - 1 do
    begin
      GRcOp := lOp;
      GRcAt := lAt;
      P(Format('calc.%s.%d', [RcOpName[lOp], RcTypes[lAt]]), RcCalcTextTest, 'ok');
    end;
  P('calc: a record', RcNoCalcRecord, 'ok');
  P('calc: a set and a number', RcNoCalcSet, 'ok');
  P('calc: a Variant and a record', RcNoCalcVariantOfRecord, 'ok');
  P('calc: a character and a real', RcNoCalcCharOfReal, 'ok');
  for lOp := 0 to 5 do
    for lAt := 0 to RcTypeCount - 1 do
    begin
      GRcOp := lOp;
      GRcAt := lAt;
      P(Format('cmp.%s.%d', [RcCmpName[lOp], RcTypes[lAt]]), RcCmpTest, 'ok');
    end;
  for lAt := 0 to RcTypeCount - 1 do
  begin
    GRcAt := lAt;
    P(Format('set.%d', [RcTypes[lAt]]), RcSetTest, 'ok');
  end;
end;
