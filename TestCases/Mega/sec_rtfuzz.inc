{ Bytes of good bytecode flipped, cut and added to: LoadData and IFPS3DataToText have to survive any of it. A crash, a
  hang or an exception out of LoadData is a defect. The random numbers are this file's own, with a fixed seed, so that
  every compiler walks the same cases; a case is named by its number in the walk, and RTFUZZ=<case> in the environment
  prints one. RunScript promises nothing on damaged code, so nothing here runs a script.

  Known and left out of the verdict of the walk, each with a test of its own in sec_rtload.inc that names the fix:
  - a type count from 2^31 on makes LoadTypes read no type while LoadVars still believes the count, so it takes a type
    from FTypes past its end: such cases are not run at all. First in the walk: 21001 on Win32, 4319 on Win64.
  - a length of up to 1 GB characters is believed, and EOutOfMemory or EIntOverflow leaves LoadData; so does the
    exception of PushType for a value larger than a stack holds. Counted and not failed. First: 2830 on Win32.
  - nested static arrays of size 0 hang LoadData, see RT_HANG_CASES below: the walk has not met it.
  - an attribute of a record whose value has that record's type frees the record's lists before they are read, which
    the dirty heap shows: no record in the images has an attribute, so that the walk does not make one by a byte (first
    in the walk when one did: 19989 on Win64). The test is 'attribute of a record of that record' in sec_rtload.inc.
  When these are fixed the filters go, and any exception is a finding. }

type
  TRtFuzz = record
    State: Cardinal;
  end;

{ xorshift32 }
function RtFuzzNext(var R: TRtFuzz): Cardinal;
var
  x: Cardinal;
begin
  x := R.State;
  x := x xor Cardinal(x shl 13);
  x := x xor (x shr 17);
  x := x xor Cardinal(x shl 5);
  R.State := x;
  Result := x;
end;

function RtFuzzBelow(var R: TRtFuzz; N: Cardinal): Cardinal;
begin
  if N = 0 then
    Result := 0
  else
    Result := RtFuzzNext(R) mod N;
end;

const
  RtFuzzInteresting: array[0..14] of Cardinal = (0, 1, 2, 3, 4, 8, 127, 128, 255, 256, 65535, 65536, $7FFFFFFF, $80000000, $FFFFFFFF);

{ one mutation of Good by the walk's state: a byte set, a bit flipped, a number of four bytes set to a value that
  length checks are made of, the tail cut, bytes added, a part copied elsewhere }
function RtFuzzMutate(const Good: TbtAnsiString; var R: TRtFuzz): TbtAnsiString;
var
  lCount, i, j, lOff, lLen, lKind: Integer;
  v: Cardinal;
begin
  Result := Good;
  lCount := 1 + Integer(RtFuzzBelow(R, 3));
  for i := 1 to lCount do
  begin
    if Length(Result) = 0 then
      Exit;
    lKind := RtFuzzBelow(R, 8);
    { most of the interest lies before the code, in the tables }
    if RtFuzzBelow(R, 4) = 0 then
      lOff := RtFuzzBelow(R, Length(Result))
    else
      lOff := RtFuzzBelow(R, Length(Result) div 2 + 1);
    if lOff >= Length(Result) then
      lOff := Length(Result) - 1;
    case lKind of
      0: Result[lOff + 1] := TbtAnsiChar(RtFuzzBelow(R, 256));
      1: Result[lOff + 1] := TbtAnsiChar(Byte(Result[lOff + 1]) xor (1 shl RtFuzzBelow(R, 8)));
      2, 3, 4:
        if lOff + 4 <= Length(Result) then
        begin
          v := RtFuzzInteresting[RtFuzzBelow(R, High(RtFuzzInteresting) + 1)];
          Move(v, Result[lOff + 1], 4);
        end;
      5:
        SetLength(Result, lOff);
      6:
        begin
          lLen := 1 + Integer(RtFuzzBelow(R, 16));
          for j := 1 to lLen do
            Result := Result + TbtAnsiChar(RtFuzzBelow(R, 256));
        end;
      7:
        begin
          lLen := 1 + Integer(RtFuzzBelow(R, 8));
          if lOff + lLen <= Length(Result) then
          begin
            v := RtFuzzBelow(R, Length(Result) - lLen + 1);
            Move(Result[lOff + 1], Result[Integer(v) + 1], lLen);
          end;
        end;
    end;
  end;
end;

procedure RtFuzzComp(Sender: TPSPascalCompiler);
begin
  RtDisAttrComp(Sender);
end;

procedure RtFuzzRegister(E: TPSExec);
begin
  RtRegSinks(E);
  { a host that reads nothing: a value made of damaged bytes need not be a number its reader can write }
  E.RegisterAttributeType(RtAttrDummyUse, 'MARK');
  E.RegisterAttributeType(RtAttrDummyUse, 'TAG');
  E.RegisterFunctionName(RtHostFalseName, RtHostFalse, nil, nil);
end;

{ attributes, in the compiler's way }
function RtRichScript4: TbtString;
begin
  Result :=
    'type [Mark(5)] TT = Integer;' + #10 +
    '  TSet = set of Byte;' + #10 +
    '  TR = record a: TT; b: array[0..3] of TT; c: array of string; d: TSet; end;' + #10 +
    '  [Tag(''text'')] TA = array of TT;' + #10 +
    '[Mark(6)] procedure Pr(var x: TR); begin x.a := 1; x.b[2] := 2; SetLength(x.c, 2); x.c[1] := ''q''; x.d := [1, 2]; end;' + #10 +
    '[Tag(''xy'')] function Fn(const y: TR): string; begin Result := y.c[1]; end;' + #10 +
    'var a: TR; s: string; b: TA;' + #10 +
    'begin Pr(a); s := Fn(a); RS(s); end.';
end;

{ a table of what the compiler does not write: each kind of attribute value, a named type of each kind, a named
  variable, an imported routine with a declaration, an exported routine }
function RtFuzzHandImage: TbtAnsiString;
var
  lTypes, lAttr, lProcs, lVars, lCode: TbtAnsiString;
  lGuid: TGUID;
  lCount: Cardinal;
begin
  FillChar(lGuid, SizeOf(lGuid), 1);
  lAttr := RtL(8) + RtName('AT') + RtL(0) +
    RtName('AU') + RtL(1) + RtL(0) + RtB(5) +  { U8 }
    RtName('AV') + RtL(1) + RtL(1) + RtName('s') +  { string }
    RtName('AW') + RtL(1) + RtL(2) + RtL(5) +  { S32 }
    RtName('AX') + RtL(1) + RtL(3) + RtANameL('an') +  { AnsiString }
    RtName('AY') + RtL(1) + RtL(4) + RtWName('wi') +  { WideString }
    RtName('AZ') + RtL(1) + RtL(5) + RtB(1) + RtB(2) +  { set }
    RtName('BA') + RtL(1) + RtL(6) + RtL(1) + RtL(2);  { S64 }
  lTypes := RtTy(btU8) + RtTy(btString) + RtTy(btS32) + RtTy(btAnsiString) + RtTy(btWideString) + RtB(btSet) + RtL(16) + RtL(0) + RtTy(btS64);
  lCount := 7;
  lTypes := lTypes + RtB(128 + btRecord) + RtL(2) + RtL(0) + RtL(1) + RtName('NAMEDREC') + RtL(0);
  Inc(lCount);
  lTypes := lTypes + RtB(128 + btArray) + RtL(1) + RtName('NAMEDARR') + lAttr;
  Inc(lCount);
  lTypes := lTypes + RtB(btStaticArray) + RtL(1) + RtL(4) + RtL(2) + RtL(0);
  Inc(lCount);
  lTypes := lTypes + RtB(btClass) + RtName('TOBJECT') + RtL(0);
  Inc(lCount);
  lTypes := lTypes + RtB(btInterface) + RtBytes(lGuid, SizeOf(lGuid)) + RtL(0);
  Inc(lCount);
  lTypes := lTypes + RtB(btProcPtr) + RtName(#0#1) + RtL(0);
  Inc(lCount);
  lVars := RtL(0) + RtB(0) + RtL(1) + RtB(1) + RtName('V1') + RtL(7) + RtB(1) + RtName('V2');
  lCode := RtB(CM_A) + RtG(0) + RtC32(1) + RtB(Cm_R);
  lProcs := RtB(1) + RtB(Length(RtHostFalseName)) + RtChars(RtHostFalseName);
  Result := RtHdr(lCount, 3, 3, 1, PSCurrentBuildNo) + lTypes + lProcs;
  { the routine's code comes behind the variables: its place is worked out from the sizes }
  lProcs := RtName('F') + RtName('-1 @1') + RtL(1) + RtName('AT') + RtL(0);
  Result := Result + RtB(6) + RtL(Length(Result) + 9 + Cardinal(Length(lProcs)) + 10 + Cardinal(Length(lVars))) + RtL(Length(lCode)) + lProcs;
  Result := Result + RtB(3) + RtB(0) + RtName('dll:x') + RtB(0);
  Result := Result + lVars + lCode;
end;

var
  GRtFuzzGood: array of TbtAnsiString;
  GRtFuzzFirst, GRtFuzzCount: Integer;
  { what a walk found }
  GRtFuzzAccepted, GRtFuzzRefused, GRtFuzzText: Integer;
  GRtFuzzExc: array[0..7] of Integer;
  GRtFuzzExcFirst: array[0..7] of Integer;
  GRtFuzzExcName: array[0..7] of string;
  GRtFuzzTextFalse: Integer;
  GRtFuzzKnownExc, GRtFuzzSkipped: Integer;

procedure RtFuzzNoteExc(Kind: Integer; const Name: string; Nr: Integer);
begin
  if GRtFuzzExc[Kind] = 0 then
  begin
    GRtFuzzExcFirst[Kind] := Nr;
    GRtFuzzExcName[Kind] := Name;
  end;
  Inc(GRtFuzzExc[Kind]);
end;

procedure RtFuzzEnsureGood;
var
  lOld: TCompHook;
begin
  if GRtFuzzGood <> nil then
    Exit;
  lOld := GCompHook;
  GCompHook := RtFuzzComp;
  try
    SetLength(GRtFuzzGood, 5);
    GRtFuzzGood[0] := RtCompile(RtRichScript1);
    GRtFuzzGood[1] := RtCompile(RtRichScript2);
    GRtFuzzGood[2] := RtCompile(RtRichScript3);
    GRtFuzzGood[3] := RtCompile(RtRichScript4);
    { and one with each attribute value and table entry the compiler does not write }
    GRtFuzzGood[4] := RtFuzzHandImage;
  finally
    GCompHook := lOld;
  end;
end;

{ the case with this number in the walk that begins with this seed }
function RtFuzzCase(Nr: Integer): TbtAnsiString;
var
  R: TRtFuzz;
  lN: Integer;
begin
  R.State := Cardinal($9E3779B9) xor (Cardinal(Nr) * 2654435761);
  if R.State = 0 then
    R.State := 1;
  RtFuzzNext(R);
  lN := Nr mod Length(GRtFuzzGood);
  Result := RtFuzzMutate(GRtFuzzGood[lN], R);
end;

procedure RtFuzzWalk;
var
  E: TPSExec;
  i: Integer;
  lMut: TbtAnsiString;
  lOut: string;
  lCount: Cardinal;
begin
  RtFuzzEnsureGood;
  GRtFuzzKnownExc := 0;
  GRtFuzzSkipped := 0;
  GRtFuzzAccepted := 0;
  GRtFuzzRefused := 0;
  GRtFuzzText := 0;
  GRtFuzzTextFalse := 0;
  for i := 0 to High(GRtFuzzExc) do
    GRtFuzzExc[i] := 0;
  E := TPSExec.Create;
  try
    RtFuzzRegister(E);
    for i := GRtFuzzFirst to GRtFuzzFirst + GRtFuzzCount - 1 do
    begin
      lMut := RtFuzzCase(i);
      { the first known class: see the head of this file }
      if Length(lMut) >= 12 then
      begin
        Move(lMut[9], lCount, 4);
        if lCount >= $80000000 then
        begin
          Inc(GRtFuzzSkipped);
          Continue;
        end;
      end;
      try
        if E.LoadData(lMut) then
          Inc(GRtFuzzAccepted)
        else
          Inc(GRtFuzzRefused);
      except
        on X: Exception do
        begin
          if (X is EOutOfMemory) or (X is EIntOverflow) or (X.Message = 'Out Of Memory') then
            Inc(GRtFuzzKnownExc)
          else if X is EAccessViolation then
            RtFuzzNoteExc(1, X.ClassName, i)
          else if X is ERangeError then
            RtFuzzNoteExc(2, X.ClassName, i)
          else
            RtFuzzNoteExc(3, X.ClassName, i);
        end;
      end;
      try
        if IFPS3DataToText(lMut, lOut) then
          Inc(GRtFuzzText)
        else
          Inc(GRtFuzzTextFalse);
      except
        on X: Exception do
          RtFuzzNoteExc(4, X.ClassName, i);
      end;
    end;
  finally
    try
      E.Free;
    except
      on X: Exception do
        RN('Free raised ' + X.Message);
    end;
  end;
end;

procedure RtFuzzReport;
var
  i: Integer;
begin
  for i := 0 to 3 do
    if GRtFuzzExc[i] > 0 then
      RN('LoadData raised ' + GRtFuzzExcName[i] + ' in ' + IntToStr(GRtFuzzExc[i]) + ' cases, first ' + IntToStr(GRtFuzzExcFirst[i]));
  if GRtFuzzExc[4] > 0 then
    RN('text raised ' + GRtFuzzExcName[4] + ' in ' + IntToStr(GRtFuzzExc[4]) + ' cases, first ' + IntToStr(GRtFuzzExcFirst[4]));
  { a walk that only refuses tests nothing }
  RB(GRtFuzzAccepted > 0);
  RB(GRtFuzzRefused > 0);
  RB(GRtFuzzText > 0);
end;

procedure RtFuzzRun;
begin
  RtFuzzWalk;
  RtFuzzReport;
end;

{ one range of cases as one test }
procedure RtFuzzRange(First, Count: Integer; const Want: string);
begin
  GRtFuzzFirst := First;
  GRtFuzzCount := Count;
  P('cases ' + IntToStr(First) + ' to ' + IntToStr(First + Count - 1), RtFuzzRun, Want);
end;

{$IFDEF RT_HANG_CASES}
procedure RtFuzzHangRun;
var
  E: TPSExec;
begin
  E := TPSExec.Create;
  try
    RN(RtLoadVerdict(E, RtHdr(3, 0, 1, InvalidVal, PSCurrentBuildNo) + RtB(btSet) + RtL(0) + RtL(0) +
      RtB(btStaticArray) + RtL(0) + RtL($1FFFFFFF) + RtL(0) + RtL(0) +
      RtB(btStaticArray) + RtL(1) + RtL($1FFFFFFF) + RtL(0) + RtL(0) + RtL(2) + RtB(0)));
  finally
    E.Free;
  end;
end;

procedure RtFuzzHangCase;
begin
  P('nested static arrays of nothing', RtFuzzHangRun, 'erInvalidType');
end;
{$ENDIF}

{ RTFUZZ=<case> in the environment prints that case and what becomes of it, for whoever looks into a finding }
procedure RtFuzzShow(Nr: Integer);
var
  E: TPSExec;
  lMut, lGood: TbtAnsiString;
  i, lShown: Integer;
  lOut: string;
begin
  RtFuzzEnsureGood;
  lGood := GRtFuzzGood[Nr mod Length(GRtFuzzGood)];
  lMut := RtFuzzCase(Nr);
  WriteLn('case ', Nr, ': image ', Nr mod Length(GRtFuzzGood), ', ', Length(lGood), ' bytes become ', Length(lMut));
  lShown := 0;
  for i := 1 to Length(lMut) do
    if ((i > Length(lGood)) or (lMut[i] <> lGood[i])) and (lShown < 60) then
    begin
      if i <= Length(lGood) then
        WriteLn('  at ', i - 1, ': ', Ord(lGood[i]), ' -> ', Ord(lMut[i]))
      else
        WriteLn('  at ', i - 1, ': new ', Ord(lMut[i]));
      Inc(lShown);
    end;
  E := TPSExec.Create;
  try
    RtFuzzRegister(E);
    try
      if E.LoadData(lMut) then
        WriteLn('LoadData: accepted')
      else
        WriteLn('LoadData: ', ErrName(E.ExceptionCode));
    except
      on X: Exception do
        WriteLn('LoadData raised ', X.ClassName, ': ', X.Message);
    end;
  finally
    E.Free;
  end;
  try
    if IFPS3DataToText(lMut, lOut) then
      WriteLn('text: ', Length(lOut), ' characters')
    else
      WriteLn('text: refused');
  except
    on X: Exception do
      WriteLn('text raised ', X.ClassName, ': ', X.Message);
  end;
end;

procedure Sec_rtfuzz;
var
  i: Integer;
begin
  Section('rtfuzz', RtFuzzComp, RtFuzzRegister);
  {$IFDEF RT_HANG_CASES}
  { 63 bytes that LoadData does not come back from: a set of no members, a static array of 2^29-1 of them, a static
    array of 2^29-1 of those: InitializeVariant walks 2^58 elements of size 0. Measured with 30000 and 30000: 1.3 s;
    with 2^29-1 and 1: 0.8 s; with both: not back in 25 s. }
  K('BUG: LoadData hangs on nested static arrays of elements of size 0 (InitializeVariant, uPSRuntime.pas:2805)');
  RtFuzzHangCase;
  {$ENDIF}
  if SysUtils.GetEnvironmentVariable('RTFUZZ') <> '' then
    RtFuzzShow(StrToInt(SysUtils.GetEnvironmentVariable('RTFUZZ')));
  { 25000 cases, a range to each test: what a range finds tells where to look }
  for i := 0 to 4 do
    RtFuzzRange(i * 5000, 5000, 'T,T,T');
  GRtFuzzGood := nil;
end;
