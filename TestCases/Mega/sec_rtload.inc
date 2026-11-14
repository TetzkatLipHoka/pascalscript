{ TPSExec.LoadData and RunScript from bytecode made by hand (the builder is in sec_rt.inc): each refusal of the loader,
  each guard of the interpreter that compiled code does not reach. The damage is deliberate and single, what the
  engine says about it is the test. RunScript promises nothing on damaged code in general, only the guards it has
  are asked. }

var
  GRtCode: TbtAnsiString = '';
  GRtSecond: TbtAnsiString = '';
  GRtShow: Integer = RtTInt;
  GRtPointerToPointer: Boolean = False;

{ what the image does: the shown global and the error it ends with }
function RtRunImage(const Image: TbtAnsiString; Show: Integer): string;
var
  E: TPSExec;
  lTypePtr: PIFTypeRec;
begin
  E := TPSExec.Create;
  try
    E.RegisterFunctionName(RtHostFalseName, RtHostFalse, nil, nil);
    if not E.LoadData(Image) then
      Result := '#L:' + ErrName(E.ExceptionCode)
    else
    begin
      GRtSteps := 0;
      E.OnRunLine := RtStepGuard;
      SetPSArrayLength(E.GetVarNo(RtTArr), 2);
      SetPSArrayLength(E.GetVarNo(RtTArrS), 2);
      if GRtPointerToPointer then
      begin
        { the pointer global points to the second pointer of a static array: a pointer to a pointer }
        lTypePtr := E.GetTypeNo(RtTPtr);
        PPSVariantPointer(E.GetVarNo(RtTPtr))^.DataDest := @PPSVariantData(E.GetVarNo(RtTStatP)).Data;
        PPSVariantPointer(E.GetVarNo(RtTPtr))^.DestType := lTypePtr;
      end;
      E.RunScript;
      Result := PSVariantToString(NewTPSVariantIFC(E.GetVarNo(Show), False), False, True) + ':' + ErrName(E.ExceptionCode);
      if GRtSteps > 100000 then
        Result := Result + ':#HANG';
    end;
  finally
    E.Free;
  end;
end;

procedure RtAsmRun;
begin
  RN(RtTxt(RtRunImage(RtImg(GRtCode, GRtSecond), GRtShow)));
end;

{ one test: the main routine's code (a Ret is added) and what it leaves in the Integer global and the error it ends with }
procedure RtAsm(const Name: string; const Code: TbtAnsiString; const Want: string);
begin
  GRtCode := Code + TbtAnsiChar(Cm_R);
  GRtSecond := TbtAnsiChar(Cm_R);
  GRtShow := RtTInt;
  P(Name, RtAsmRun, Want);
end;

{ the code as it is, with nothing after it }
procedure RtAsmRaw(const Name: string; const Code: TbtAnsiString; const Want: string);
begin
  GRtCode := Code;
  GRtSecond := TbtAnsiChar(Cm_R);
  GRtShow := RtTInt;
  P(Name, RtAsmRun, Want);
end;

{ and a second routine, number 1 }
procedure RtAsm2(const Name: string; const Code, Second: TbtAnsiString; const Want: string);
begin
  GRtCode := Code + TbtAnsiChar(Cm_R);
  GRtSecond := Second;
  GRtShow := RtTInt;
  P(Name, RtAsmRun, Want);
end;

{ the global of type Show is what is reported }
procedure RtAsmS(const Name: string; Show: Integer; const Code: TbtAnsiString; const Want: string);
begin
  GRtCode := Code + TbtAnsiChar(Cm_R);
  GRtSecond := TbtAnsiChar(Cm_R);
  GRtShow := Show;
  P(Name, RtAsmRun, Want);
end;

{ the image's verdict: 'ok', or the error LoadData gives }
function RtLoadVerdict(E: TPSExec; const Image: TbtAnsiString): string;
begin
  try
    if E.LoadData(Image) then
      Result := 'ok'
    else
      Result := ErrName(E.ExceptionCode);
  except
    on X: Exception do
      Result := '#X:' + X.ClassName;
  end;
end;

var
  GRtImage: TbtAnsiString = '';

procedure RtLoadRun;
var
  E: TPSExec;
  lVerdict: string;
begin
  E := TPSExec.Create;
  try
    E.RegisterFunctionName(RtHostFalseName, RtHostFalse, nil, nil);
    lVerdict := RtLoadVerdict(E, GRtImage);
    RN(lVerdict);
    { a refused image leaves nothing behind }
    if lVerdict <> 'ok' then
    begin
      if E.Status <> isNotLoaded then
        RN('still loaded');
      if E.GetProcCount <> 0 then
        RN('procs stay');
      if E.GetTypeCount <> 0 then
        RN('types stay');
      if E.GetVarCount <> 0 then
        RN('vars stay');
      if E.RunScript then
        RN('runs');
    end;
  finally
    E.Free;
  end;
end;

procedure RtLoad(const Name: string; const Image: TbtAnsiString; const Want: string);
begin
  GRtImage := Image;
  P(Name, RtLoadRun, Want);
end;

{ the layout the loader gives the last type of the image, a record: the offset of each field, then its size }
procedure RtLayoutRun;
var
  E: TPSExec;
  R: TPSTypeRec_Record;
  i: Integer;
  s: string;
begin
  E := TPSExec.Create;
  try
    if not E.LoadData(GRtImage) then
      RN('refused')
    else
    begin
      R := TPSTypeRec_Record(E.GetTypeNo(E.GetTypeCount - 1));
      s := '';
      for i := 0 to R.RealFieldOffsets.Count - 1 do
        s := s + IntToStr(IPointer(R.RealFieldOffsets[i])) + ' ';
      RN(s + '/ ' + IntToStr(R.RealSize));
    end;
  finally
    E.Free;
  end;
end;

procedure RtLayout(const Name: string; const Image: TbtAnsiString; const Want: string);
begin
  GRtImage := Image;
  P(Name, RtLayoutRun, Want);
end;

{ the bounds the loader gives type 1 of the image, a static array, and how many types it read }
procedure RtStaticRun;
var
  E: TPSExec;
  A: TPSTypeRec_StaticArray;
begin
  E := TPSExec.Create;
  try
    if not E.LoadData(GRtImage) then
      RN(ErrName(E.ExceptionCode))
    else
    begin
      A := TPSTypeRec_StaticArray(E.GetTypeNo(1));
      RN(IntToStr(A.StartOffset) + '..' + IntToStr(A.StartOffset + A.Size - 1) + ' of ' + IntToStr(E.GetTypeCount));
    end;
  finally
    E.Free;
  end;
end;

procedure RtStatic(const Name: string; const Image: TbtAnsiString; const Want: string);
begin
  GRtImage := Image;
  P(Name, RtStaticRun, Want);
end;

{ a header with this type table and nothing else }
function RtOneType(const T: TbtAnsiString): TbtAnsiString;
begin
  Result := RtHdr(1, 0, 0, InvalidVal, PSCurrentBuildNo) + T;
end;

function RtTwoTypes(const T1, T2: TbtAnsiString): TbtAnsiString;
begin
  Result := RtHdr(2, 0, 0, InvalidVal, PSCurrentBuildNo) + T1 + T2;
end;

{ a type carrying one attribute named AT with these fields (type number, value), as the loader reads them }
function RtAttrType(const Fields: TbtAnsiString; FieldCount: Cardinal): TbtAnsiString;
begin
  Result := RtB(btS32) + RtL(1) + RtName('AT') + RtL(FieldCount) + Fields;
end;

{ attribute values: an image of types 0..k, the last carrying the attribute with one value of type k-1 }
function RtAttrVal(BaseType: Byte; const TypeBody, Value: TbtAnsiString): TbtAnsiString;
begin
  Result := RtHdr(2, 0, 0, InvalidVal, PSCurrentBuildNo) + RtB(BaseType) + TypeBody + RtL(0) +
    RtAttrType(RtL(0) + Value, 1);
end;

{ the attribute's first value reads back from a type's attribute list }
function RtAttrUseFalse(Sender: TPSExec; const AttribType: TbtString; Attr: TPSRuntimeAttribute): Boolean;
begin
  Result := False;
end;

var
  GRtAttrSeen: string = '';

function RtAttrUseTrue(Sender: TPSExec; const AttribType: TbtString; Attr: TPSRuntimeAttribute): Boolean;
var
  i: Integer;
begin
  GRtAttrSeen := string(AttribType) + ':' + IntToStr(Attr.ValueCount);
  for i := 0 to Attr.ValueCount - 1 do
    GRtAttrSeen := GRtAttrSeen + ':' + PSVariantToString(NewTPSVariantIFC(Attr.Value[i], False), False, True);
  Result := True;
end;

procedure RtAttrFalseRun;
var
  E: TPSExec;
begin
  E := TPSExec.Create;
  try
    E.RegisterAttributeType(RtAttrUseFalse, 'AT');
    RN(RtLoadVerdict(E, GRtImage));
    if E.ExceptionCode <> erNoError then
      RS(string(E.ExceptionString));
  finally
    E.Free;
  end;
end;

procedure RtAttrTrueRun;
var
  E: TPSExec;
begin
  GRtAttrSeen := '';
  E := TPSExec.Create;
  try
    E.RegisterAttributeType(RtAttrUseTrue, 'AT');
    RN(RtLoadVerdict(E, GRtImage));
    RN(GRtAttrSeen);
  finally
    E.Free;
  end;
end;

{ a length up to PSAddrNegativeStackStart is believed before it is read: the string is made, and the Longint in Read
  wraps at 2 GB and goes on to copy past the image. What comes of it depends on the width of a character and the memory }
procedure RtLenKnown(const What, Line: string);
begin
end;

{ ---- the header }
procedure RtLoadHeader;
var
  lOk: TbtAnsiString;
begin
  lOk := RtHdr(0, 0, 0, InvalidVal, PSCurrentBuildNo);
  RtLoad('smallest image', lOk, 'ok');
  RtLoad('empty', '', 'erInvalidHeader');
  RtLoad('one byte', 'I', 'erInvalidHeader');
  RtLoad('header cut', Copy(lOk, 1, Length(lOk) - 1), 'erInvalidHeader');
  RtLoad('wrong magic', RtL(PSValidHeader + 1) + Copy(lOk, 5, MaxInt), 'erInvalidHeader');
  RtLoad('magic of zeros', RtL(0) + Copy(lOk, 5, MaxInt), 'erInvalidHeader');
  RtLoad('build too new', RtHdr(0, 0, 0, InvalidVal, PSCurrentBuildNo + 1), 'erVersionError');
  RtLoad('build too old', RtHdr(0, 0, 0, InvalidVal, PSLowBuildSupport - 1), 'erVersionError');
  RtLoad('oldest build', RtHdr(0, 0, 0, InvalidVal, PSLowBuildSupport), 'ok');
  RtLoad('build 20 has no attributes', RtHdr(1, 0, 0, InvalidVal, 20) + RtB(btS32), 'ok');
  RtLoad('build 21 has attributes', RtHdr(1, 0, 0, InvalidVal, 21) + RtB(btS32) + RtL(0), 'ok');
  RtLoad('build 21 attribute count cut', RtHdr(1, 0, 0, InvalidVal, 21) + RtB(btS32), 'ErOutOfRange');
  RtLoad('bytes after the image', lOk + 'xyz', 'ok');
  RtLoad('main routine missing', RtHdr(0, 0, 0, 0, PSCurrentBuildNo), 'erNoMainProc');
  RtLoad('main routine past the table', RtHdr(0, 1, 0, 1, PSCurrentBuildNo) + RtProc(37, 1) + TbtAnsiChar(Cm_R), 'erNoMainProc');
  RtLoad('type count past the data', RtHdr(5, 0, 0, InvalidVal, PSCurrentBuildNo), 'erUnexpectedEof');
  RtLoad('routine count past the data', RtHdr(0, 5, 0, InvalidVal, PSCurrentBuildNo), 'erUnexpectedEof');
  RtLoad('variable count past the data', RtHdr(0, 0, 5, InvalidVal, PSCurrentBuildNo), 'erUnexpectedEof');
  RtLoad('type count all bits', RtHdr($FFFFFFFF, 0, 0, InvalidVal, PSCurrentBuildNo), '?');
  RtLoad('routine count all bits', RtHdr(0, $FFFFFFFF, 0, InvalidVal, PSCurrentBuildNo), '?');
  RtLoad('variable count all bits', RtHdr(0, 0, $FFFFFFFF, InvalidVal, PSCurrentBuildNo), '?');
end;

{ ---- each base type }
procedure RtLoadTypes;
const
  SIMPLE: array[0..23] of Byte = (btU8, btS8, btU16, btS16, btU32, btS32, btSingle, btDouble, btExtended, btString, btPointer, btPChar,
    btVariant, btS64, btChar, btWideString, btWideChar, btCurrency, btUnicodeString, btu64, btPWideChar, btAnsiChar, btAnsiString,
    btPAnsiChar);
  REFUSED: array[0..8] of Byte = (btReturnAddress, btResourcePointer, btNotificationVariant, 34, 60, 127, 128 + btReturnAddress, 128 + 34, 255);
var
  i: Integer;
  lBig: TbtAnsiString;
  lGuid: TGUID;
begin
  for i := 0 to High(SIMPLE) do
  begin
    RtLoad('type ' + IntToStr(SIMPLE[i]), RtOneType(RtTy(SIMPLE[i])), 'ok');
    RtLoad('type ' + IntToStr(SIMPLE[i]) + ' cut', RtOneType(RtB(SIMPLE[i])), 'ErOutOfRange');
    RtLoad('type ' + IntToStr(SIMPLE[i]) + ' named', RtOneType(RtB(128 + SIMPLE[i]) + RtName('N') + RtL(0)), 'ok');
  end;
  for i := 0 to High(REFUSED) do
    RtLoad('type refused ' + IntToStr(REFUSED[i]), RtOneType(RtTy(REFUSED[i])), 'erInvalidType');
  { a name }
  RtLoad('type name length cut', RtOneType(RtB(128 + btS32) + #1), 'erUnexpectedEof');
  RtLoad('type name length too long', RtOneType(RtB(128 + btS32) + RtL(PSAddrNegativeStackStart + 1)), 'erInvalidType');
  RtLoad('type name cut', RtOneType(RtB(128 + btS32) + RtL(3) + 'x'), 'erUnexpectedEof');
  RtLoad('type name past the image', RtOneType(RtB(128 + btS32) + RtL(1000)), 'erUnexpectedEof');
  RtLoad('type name of no length', RtOneType(RtB(128 + btS32) + RtL(0) + RtL(0)), 'ok');
  { where a character is one byte, 1 GB may or may not be had: not a test there }
  {$IF SizeOf(TbtChar) = 2}
  RtLenKnown('type name', '4001');
  RtLoad('type name length at the limit', RtOneType(RtB(128 + btS32) + RtL(PSAddrNegativeStackStart)), 'erUnexpectedEof');
  {$IFEND}
  { a class }
  RtLoad('class', RtOneType(RtB(btClass) + RtName('TX') + RtL(0)), 'ok');
  RtLoad('class of no name', RtOneType(RtB(btClass) + RtL(0) + RtL(0)), 'ok');
  RtLoad('class length cut', RtOneType(RtB(btClass) + 'x'), 'erUnexpectedEof');
  RtLoad('class length too long', RtOneType(RtB(btClass) + RtL(256)), 'erUnexpectedEof');
  RtLoad('class name cut', RtOneType(RtB(btClass) + RtL(3) + 'x'), 'erUnexpectedEof');
  { a procedural type }
  RtLoad('proc type', RtOneType(RtB(btProcPtr) + RtName('xy') + RtL(0)), 'ok');
  RtLoad('proc type of no parameters', RtOneType(RtB(btProcPtr) + RtL(0) + RtL(0)), 'ok');
  RtLoad('proc type length cut', RtOneType(RtB(btProcPtr) + 'x'), 'erUnexpectedEof');
  RtLoad('proc type length too long', RtOneType(RtB(btProcPtr) + RtL(256)), 'erUnexpectedEof');
  RtLoad('proc type cut', RtOneType(RtB(btProcPtr) + RtL(3) + 'x'), 'erUnexpectedEof');
  { an interface }
  FillChar(lGuid, SizeOf(lGuid), 1);
  RtLoad('interface', RtOneType(RtB(btInterface) + RtBytes(lGuid, SizeOf(lGuid)) + RtL(0)), 'ok');
  RtLoad('interface cut', RtOneType(RtB(btInterface) + RtBytes(lGuid, SizeOf(lGuid) - 1)), 'erUnexpectedEof');
  { a set }
  RtLoad('set', RtOneType(RtB(btSet) + RtL(8) + RtL(0)), 'ok');
  RtLoad('set of no members', RtOneType(RtB(btSet) + RtL(0) + RtL(0)), 'ok');
  RtLoad('set of 7 members', RtOneType(RtB(btSet) + RtL(7) + RtL(0)), 'ok');
  RtLoad('set of 256 members', RtOneType(RtB(btSet) + RtL(256) + RtL(0)), 'ok');
  RtLoad('set of 257 members', RtOneType(RtB(btSet) + RtL(257)), 'ErTypeMismatch');
  RtLoad('set cut', RtOneType(RtB(btSet) + 'x'), 'erUnexpectedEof');
  { a static array }
  RtLoad('static array', RtTwoTypes(RtTy(btS32), RtB(btStaticArray) + RtL(0) + RtL(3) + RtL(5) + RtL(0)), 'ok');
  RtLoad('static array of nothing', RtTwoTypes(RtTy(btS32), RtB(btStaticArray) + RtL(0) + RtL(0) + RtL(0) + RtL(0)), 'ok');
  RtLoad('static array element cut', RtTwoTypes(RtTy(btS32), RtB(btStaticArray) + 'x'), 'erUnexpectedEof');
  RtLoad('static array element past', RtTwoTypes(RtTy(btS32), RtB(btStaticArray) + RtL(1)), 'ErTypeMismatch');
  RtLoad('static array of itself', RtOneType(RtB(btStaticArray) + RtL(0)), 'ErTypeMismatch');
  RtLoad('static array size cut', RtTwoTypes(RtTy(btS32), RtB(btStaticArray) + RtL(0) + 'x'), 'erUnexpectedEof');
  RtLoad('static array size too large', RtTwoTypes(RtTy(btS32), RtB(btStaticArray) + RtL(0) + RtL(Cardinal(MaxInt) div 4 + 1)), 'erUnexpectedEof');
  RtLoad('static array start cut', RtTwoTypes(RtTy(btS32), RtB(btStaticArray) + RtL(0) + RtL(1) + 'x'), 'erUnexpectedEof');
  { the start index came with build 23: before it a static array starts at 0, and its attributes follow its length }
  RtStatic('static array of build 22', RtHdr(3, 0, 0, InvalidVal, 22) + RtTy(btS32) + RtB(btStaticArray) + RtL(0) + RtL(3) +
    RtL(0) + RtTy(btU8), '0..2 of 3');
  RtStatic('static array of build 23', RtHdr(3, 0, 0, InvalidVal, 23) + RtTy(btS32) + RtB(btStaticArray) + RtL(0) + RtL(3) +
    RtL(5) + RtL(0) + RtTy(btU8), '5..7 of 3');
  RtStatic('static array of build 22, a start index', RtHdr(2, 0, 0, InvalidVal, 22) + RtTy(btS32) + RtB(btStaticArray) +
    RtL(0) + RtL(3) + RtL(5) + RtL(0), 'ErOutOfRange');
  RtLoad('static array too large for a Longint',
    RtTwoTypes(RtTy(btS64), RtB(btStaticArray) + RtL(0) + RtL(Cardinal(MaxInt) div 4) + RtL(0) + RtL(0)), 'erInvalidType');
  { a dynamic array }
  RtLoad('array', RtTwoTypes(RtTy(btS32), RtB(btArray) + RtL(0) + RtL(0)), 'ok');
  RtLoad('array element cut', RtTwoTypes(RtTy(btS32), RtB(btArray) + 'x'), 'erUnexpectedEof');
  RtLoad('array element past', RtTwoTypes(RtTy(btS32), RtB(btArray) + RtL(1)), 'ErTypeMismatch');
  RtLoad('array of itself', RtOneType(RtB(btArray) + RtL(0)), 'ErTypeMismatch');
  { a record }
  RtLoad('record', RtTwoTypes(RtTy(btS32), RtB(btRecord) + RtL(2) + RtL(0) + RtL(0) + RtL(1) + RtL(0)), 'ok');
  RtLoad('record of no fields', RtTwoTypes(RtTy(btS32), RtB(btRecord) + RtL(0)), 'erUnexpectedEof');
  RtLoad('record count cut', RtTwoTypes(RtTy(btS32), RtB(btRecord) + 'x'), 'erUnexpectedEof');
  RtLoad('record field cut', RtTwoTypes(RtTy(btS32), RtB(btRecord) + RtL(1) + 'x'), 'erUnexpectedEof');
  RtLoad('record second field missing', RtTwoTypes(RtTy(btS32), RtB(btRecord) + RtL(2) + RtL(0)), 'erUnexpectedEof');
  RtLoad('record field past', RtTwoTypes(RtTy(btS32), RtB(btRecord) + RtL(1) + RtL(1)), 'ErOutOfRange');
  RtLoad('record field all bits', RtTwoTypes(RtTy(btS32), RtB(btRecord) + RtL(1) + RtL($FFFFFFFF)), 'ErOutOfRange');
  RtLoad('record of itself', RtOneType(RtB(btRecord) + RtL(1) + RtL(0)), 'ErOutOfRange');
  { the layout since build 24: 0 aligned, 1 packed, nothing else }
  RtLoad('record layout 2', RtTwoTypes(RtTy(btS32), RtB(btRecord) + RtL(1) + RtL(0) + RtL(2) + RtL(0)), 'erInvalidType');
  RtLoad('record layout all bits', RtTwoTypes(RtTy(btS32), RtB(btRecord) + RtL(1) + RtL(0) + RtL($FFFFFFFF) + RtL(0)), 'erInvalidType');
  RtLoad('record layout cut', RtTwoTypes(RtTy(btS32), RtB(btRecord) + RtL(1) + RtL(0) + 'x'), 'erUnexpectedEof');
  { types 0 and 1: a Byte and a Longint }
  RtLayout('layout aligned', RtHdr(3, 0, 0, InvalidVal, PSCurrentBuildNo) + RtTy(btU8) + RtTy(btS32) +
    RtB(btRecord) + RtL(2) + RtL(0) + RtL(1) + RtL(0) + RtL(0), '0 4 / 8');
  RtLayout('layout packed', RtHdr(3, 0, 0, InvalidVal, PSCurrentBuildNo) + RtTy(btU8) + RtTy(btS32) +
    RtB(btRecord) + RtL(2) + RtL(0) + RtL(1) + RtL(1) + RtL(0), '0 1 / 5');
  RtLayout('layout with a gap at the end', RtHdr(3, 0, 0, InvalidVal, PSCurrentBuildNo) + RtTy(btU8) + RtTy(btS32) +
    RtB(btRecord) + RtL(2) + RtL(1) + RtL(0) + RtL(0) + RtL(0), '0 4 / 8');
  RtLayout('layout of an aligned record in one', RtHdr(4, 0, 0, InvalidVal, PSCurrentBuildNo) + RtTy(btU8) + RtTy(btS32) +
    RtB(btRecord) + RtL(2) + RtL(0) + RtL(1) + RtL(0) + RtL(0) + RtB(btRecord) + RtL(2) + RtL(0) + RtL(2) + RtL(0) + RtL(0), '0 4 / 12');
  RtLayout('layout of a packed record in one', RtHdr(4, 0, 0, InvalidVal, PSCurrentBuildNo) + RtTy(btU8) + RtTy(btS32) +
    RtB(btRecord) + RtL(2) + RtL(0) + RtL(1) + RtL(1) + RtL(0) + RtB(btRecord) + RtL(2) + RtL(0) + RtL(2) + RtL(0) + RtL(0), '0 1 / 6');
  { bytecode before build 24 has no layout: its records are packed, as that compiler laid them out }
  RtLayout('layout of build 23', RtHdr(3, 0, 0, InvalidVal, 23) + RtTy(btU8) + RtTy(btS32) +
    RtB(btRecord) + RtL(2) + RtL(0) + RtL(1) + RtL(0), '0 1 / 5');
  lBig := RtHdr(3, 0, 0, InvalidVal, PSCurrentBuildNo) + RtTy(btS64) +
    RtB(btStaticArray) + RtL(0) + RtL($0FFFFFFF) + RtL(0) + RtL(0) +
    RtB(btRecord) + RtL(2) + RtL(1) + RtL(1) + RtL(1) + RtL(0);
  RtLoad('record too large for a Longint', lBig, 'erInvalidType');
  { what it says of its own record }
  RtLoad('a record of a record', RtHdr(3, 0, 0, InvalidVal, PSCurrentBuildNo) + RtTy(btS32) + RtB(btRecord) + RtL(1) + RtL(0) + RtL(1) + RtL(0) +
    RtB(btRecord) + RtL(1) + RtL(1) + RtL(1) + RtL(0), 'ok');
end;

{ ---- attributes on a type }
procedure RtLoadAttributes;
var
  lS: TbtAnsiString;
  lD: Double;
  lF: Single;
  lE: Extended;
  lC: Currency;
  lI: Int64;
begin
  lD := 1.5;
  lF := 1.5;
  lE := 1.5;
  lC := 1.5;
  lI := 5;
  RtLoad('attribute count cut', RtOneType(RtB(btS32) + 'x'), 'ErOutOfRange');
  RtLoad('attribute name length cut', RtOneType(RtB(btS32) + RtL(1) + 'x'), 'ErOutOfRange');
  RtLoad('attribute name length negative', RtOneType(RtB(btS32) + RtL(1) + RtL($FFFFFFFF)), 'ErOutOfRange');
  RtLoad('attribute name length past', RtOneType(RtB(btS32) + RtL(1) + RtL(100)), 'ErOutOfRange');
  RtLoad('attribute field count cut', RtOneType(RtB(btS32) + RtL(1) + RtName('AT') + 'x'), 'ErOutOfRange');
  RtLoad('attribute of no fields', RtOneType(RtB(btS32) + RtL(1) + RtName('AT') + RtL(0)), 'ok');
  RtLoad('attribute of no name', RtOneType(RtB(btS32) + RtL(1) + RtL(0) + RtL(0)), 'ok');
  RtLoad('attribute field negative count', RtOneType(RtB(btS32) + RtL(1) + RtName('AT') + RtL($FFFFFFFF)), 'ok');
  RtLoad('attribute second missing', RtOneType(RtB(btS32) + RtL(2) + RtName('AT') + RtL(0)), 'ErOutOfRange');
  RtLoad('attribute value type cut', RtOneType(RtB(btS32) + RtL(1) + RtName('AT') + RtL(1) + 'x'), 'ErOutOfRange');
  RtLoad('attribute value type past', RtOneType(RtB(btS32) + RtL(1) + RtName('AT') + RtL(1) + RtL(5)), 'ErOutOfRange');
  { one by type, whole and cut }
  RtLoad('attribute Char', RtAttrVal(btChar, '', RtChars('c')), 'ok');
  RtLoad('attribute Char cut', RtAttrVal(btChar, '', ''), 'ErOutOfRange');
  RtLoad('attribute U8', RtAttrVal(btU8, '', 'x'), 'ok');
  RtLoad('attribute U8 cut', RtAttrVal(btU8, '', ''), 'ErOutOfRange');
  RtLoad('attribute S8', RtAttrVal(btS8, '', 'x'), 'ok');
  RtLoad('attribute AnsiChar', RtAttrVal(btAnsiChar, '', 'x'), 'ok');
  RtLoad('attribute AnsiChar cut', RtAttrVal(btAnsiChar, '', ''), 'ErOutOfRange');
  RtLoad('attribute U16', RtAttrVal(btU16, '', 'xy'), 'ok');
  RtLoad('attribute U16 cut', RtAttrVal(btU16, '', 'x'), 'ErOutOfRange');
  RtLoad('attribute S16', RtAttrVal(btS16, '', 'xy'), 'ok');
  RtLoad('attribute WideChar', RtAttrVal(btWideChar, '', 'xy'), 'ok');
  RtLoad('attribute WideChar cut', RtAttrVal(btWideChar, '', 'x'), 'ErOutOfRange');
  RtLoad('attribute U32', RtAttrVal(btU32, '', RtL(5)), 'ok');
  RtLoad('attribute U32 cut', RtAttrVal(btU32, '', 'xyz'), 'ErOutOfRange');
  RtLoad('attribute S32', RtAttrVal(btS32, '', RtL(5)), 'ok');
  RtLoad('attribute proc', RtAttrVal(btProcPtr, RtL(0), RtL(5)), 'ok');
  RtLoad('attribute proc cut', RtAttrVal(btProcPtr, RtL(0), 'xyz'), 'ErOutOfRange');
  RtLoad('attribute S64', RtAttrVal(btS64, '', RtBytes(lI, 8)), 'ok');
  RtLoad('attribute S64 cut', RtAttrVal(btS64, '', 'x'), 'ErOutOfRange');
  RtLoad('attribute U64', RtAttrVal(btU64, '', RtBytes(lI, 8)), 'ok');
  RtLoad('attribute U64 cut', RtAttrVal(btU64, '', 'x'), 'ErOutOfRange');
  RtLoad('attribute Single', RtAttrVal(btSingle, '', RtBytes(lF, SizeOf(lF))), 'ok');
  RtLoad('attribute Single cut', RtAttrVal(btSingle, '', 'x'), 'ErOutOfRange');
  RtLoad('attribute Double', RtAttrVal(btDouble, '', RtBytes(lD, SizeOf(lD))), 'ok');
  RtLoad('attribute Double cut', RtAttrVal(btDouble, '', 'x'), 'ErOutOfRange');
  RtLoad('attribute Extended', RtAttrVal(btExtended, '', RtBytes(lE, SizeOf(lE))), 'ok');
  RtLoad('attribute Extended cut', RtAttrVal(btExtended, '', 'x'), 'ErOutOfRange');
  RtLoad('attribute Currency', RtAttrVal(btCurrency, '', RtBytes(lC, SizeOf(lC))), 'ok');
  RtLoad('attribute Currency cut', RtAttrVal(btCurrency, '', 'x'), 'ErOutOfRange');
  RtLoad('attribute set', RtAttrVal(btSet, RtL(16), 'xy'), 'ok');
  RtLoad('attribute set cut', RtAttrVal(btSet, RtL(16), 'x'), 'ErOutOfRange');
  RtLoad('attribute AnsiString', RtAttrVal(btAnsiString, '', RtANameL('ab')), 'ok');
  RtLoad('attribute AnsiString empty', RtAttrVal(btAnsiString, '', RtL(0)), 'ok');
  RtLoad('attribute AnsiString length cut', RtAttrVal(btAnsiString, '', 'x'), 'ErOutOfRange');
  RtLoad('attribute AnsiString negative', RtAttrVal(btAnsiString, '', RtL($FFFFFFFF)), 'ErOutOfRange');
  RtLoad('attribute AnsiString past', RtAttrVal(btAnsiString, '', RtL(100)), 'ErOutOfRange');
  RtLoad('attribute string', RtAttrVal(btString, '', RtName('ab')), 'ok');
  RtLoad('attribute string empty', RtAttrVal(btString, '', RtL(0)), 'ok');
  RtLoad('attribute string length cut', RtAttrVal(btString, '', 'x'), 'ErOutOfRange');
  RtLoad('attribute string negative', RtAttrVal(btString, '', RtL($FFFFFFFF)), 'ErOutOfRange');
  RtLoad('attribute string past', RtAttrVal(btString, '', RtL(100)), 'ErOutOfRange');
  RtLoad('attribute PChar', RtAttrVal(btPChar, '', RtName('ab')), 'ok');
  RtLoad('attribute WideString', RtAttrVal(btWideString, '', RtWName('ab')), 'ok');
  RtLoad('attribute WideString empty', RtAttrVal(btWideString, '', RtL(0)), 'ok');
  RtLoad('attribute WideString length cut', RtAttrVal(btWideString, '', 'x'), 'ErOutOfRange');
  RtLoad('attribute WideString negative', RtAttrVal(btWideString, '', RtL($FFFFFFFF)), 'ErOutOfRange');
  RtLoad('attribute WideString past', RtAttrVal(btWideString, '', RtL(100)), 'ErOutOfRange');
  RtLoad('attribute PWideChar', RtAttrVal(btPWideChar, '', RtWName('ab')), 'ok');
  RtLoad('attribute UnicodeString', RtAttrVal(btUnicodeString, '', RtWName('ab')), 'ok');
  RtLoad('attribute UnicodeString empty', RtAttrVal(btUnicodeString, '', RtL(0)), 'ok');
  RtLoad('attribute UnicodeString length cut', RtAttrVal(btUnicodeString, '', 'x'), 'ErOutOfRange');
  RtLoad('attribute UnicodeString negative', RtAttrVal(btUnicodeString, '', RtL($FFFFFFFF)), 'ErOutOfRange');
  RtLoad('attribute UnicodeString past', RtAttrVal(btUnicodeString, '', RtL(100)), 'ErOutOfRange');
  RtLoad('attribute value larger than a stack', RtHdr(3, 0, 0, InvalidVal, PSCurrentBuildNo) + RtTy(btS32) +
    RtB(btStaticArray) + RtL(0) + RtL($1FFFFFFF) + RtL(0) + RtL(0) + RtAttrType(RtL(1), 1), 'erOutOfMemory');
  { the type being read has its number already. A record's lists are freed before its attributes, whose value needs them }
  {$IFDEF CPUX64}
  if DirtyHeapOn then
  {$ENDIF}
  RtLoad('attribute of a record of that record', RtHdr(2, 0, 0, InvalidVal, PSCurrentBuildNo) + RtTy(btS32) +
    RtB(btRecord) + RtL(1) + RtL(0) + RtL(1) + RtL(1) + RtName('AT') + RtL(1) + RtL(1), 'erInvalidType');
  RtLoad('attribute of a type no attribute has', RtAttrVal(btVariant, '', ''), 'erInvalidType');
  RtLoad('attribute of a record', RtHdr(3, 0, 0, InvalidVal, PSCurrentBuildNo) + RtTy(btS32) + RtB(btRecord) + RtL(1) + RtL(0) + RtL(1) + RtL(0) +
    RtAttrType(RtL(1), 1), 'erInvalidType');
  RtLoad('attribute of an array', RtHdr(3, 0, 0, InvalidVal, PSCurrentBuildNo) + RtTy(btS32) + RtB(btArray) + RtL(0) + RtL(0) +
    RtAttrType(RtL(1), 1), 'erInvalidType');

  { the host's say }
  GRtImage := RtAttrVal(btS32, '', RtL(7));
  P('attribute host accepts', RtAttrTrueRun, 'ok,AT:1:7');
  GRtImage := RtAttrVal(btAnsiString, '', RtANameL('ab'));
  P('attribute host reads AnsiString', RtAttrTrueRun, 'ok,AT:1:ab');
  GRtImage := RtAttrVal(btString, '', RtName('cd'));
  P('attribute host reads string', RtAttrTrueRun, 'ok,AT:1:cd');
  GRtImage := RtAttrVal(btWideString, '', RtWName('ef'));
  P('attribute host reads WideString', RtAttrTrueRun, 'ok,AT:1:ef');
  GRtImage := RtAttrVal(btUnicodeString, '', RtWName('gh'));
  P('attribute host reads UnicodeString', RtAttrTrueRun, 'ok,AT:1:gh');
  GRtImage := RtAttrVal(btS32, '', RtL(7));
  P('attribute host refuses', RtAttrFalseRun, 'erCustomError,Failed LoadTypes');

  { on a routine }
  lS := RtHdr(0, 1, 0, 0, PSCurrentBuildNo);
  lS := lS + RtB(4) + RtL(Length(lS) + 9 + 4) + RtL(1) + RtL(0) + TbtAnsiChar(Cm_R);
  RtLoad('routine with no attributes in its list', lS, 'ok');
  lS := RtHdr(0, 1, 0, 0, PSCurrentBuildNo);
  lS := lS + RtB(4) + RtL(Length(lS)) + RtL(1) + 'x';
  RtLoad('routine attribute count cut', lS, 'ErOutOfRange');
  lS := RtHdr(0, 1, 0, 0, PSCurrentBuildNo);
  lS := lS + RtB(4) + RtL(Length(lS)) + RtL(1) + RtL(1) + RtName('AT') + RtL(0);
  GRtImage := lS;
  P('routine attribute refused', RtAttrFalseRun, 'erCustomError,Failed LoadProcs\2C ReadAttributes');
end;

{ ---- routines }
procedure RtLoadProcs;
var
  lH, lS: TbtAnsiString;
begin
  lH := RtHdr(0, 1, 0, InvalidVal, PSCurrentBuildNo);
  RtLoad('routine flags cut', lH, 'erUnexpectedEof');
  { external }
  RtLoad('external name length cut', lH + RtB(1), 'erUnexpectedEof');
  RtLoad('external name cut', lH + RtB(1) + RtB(3) + 'x', 'erUnexpectedEof');
  RtLoad('external of no name, no one imports it', lH + RtB(1) + RtB(0), 'erCannotImport');
  RtLoad('external unknown', lH + RtB(1) + RtB(9) + RtChars('NOTTHEREX'), 'erCannotImport');
  RtLoad('external known', lH + RtB(1) + RtB(9) + RtChars('HOSTFALSE'), 'ok');
  RtLoad('external is case sensitive', lH + RtB(1) + RtB(9) + RtChars('hostfalse'), 'erCannotImport');
  RtLoad('external decl length cut', lH + RtB(3) + RtB(0), 'erUnexpectedEof');
  RtLoad('external decl negative', lH + RtB(3) + RtB(0) + RtL($FFFFFFFF), 'erUnexpectedEof');
  RtLoad('external decl past', lH + RtB(3) + RtB(0) + RtL(100), 'erUnexpectedEof');
  RtLoad('external decl of no prefix', lH + RtB(3) + RtB(0) + RtName('x'), 'erCannotImport');
  RtLoad('external decl unknown prefix', lH + RtB(3) + RtB(0) + RtName('nope:x'), 'erCannotImport');
  { internal }
  RtLoad('internal offset cut', lH + RtB(0) + 'x', 'erUnexpectedEof');
  RtLoad('internal length cut', lH + RtB(0) + RtL(0) + 'x', 'erUnexpectedEof');
  RtLoad('internal offset negative', lH + RtB(0) + RtL($FFFFFFFF) + RtL(1), 'erUnexpectedEof');
  RtLoad('internal length 0', lH + RtB(0) + RtL(0) + RtL(0), 'erUnexpectedEof');
  RtLoad('internal length negative', lH + RtB(0) + RtL(0) + RtL($FFFFFFFF), 'erUnexpectedEof');
  RtLoad('internal offset at the end', lH + RtB(0) + RtL(37) + RtL(1), 'erUnexpectedEof');
  RtLoad('internal offset past', lH + RtB(0) + RtL(1000) + RtL(1), 'erUnexpectedEof');
  RtLoad('internal past the end', lH + RtB(0) + RtL(30) + RtL(8), 'erUnexpectedEof');
  RtLoad('internal offset and length wrap', lH + RtB(0) + RtL(30) + RtL($7FFFFFFF), 'erUnexpectedEof');
  RtLoad('internal reaches the end', lH + RtB(0) + RtL(30) + RtL(7), 'ok');
  RtLoad('internal may read the header', lH + RtB(0) + RtL(0) + RtL(4), 'ok');
  { exported }
  lS := lH + RtB(2) + RtL(0) + RtL(4);
  RtLoad('export name length cut', lS, 'erUnexpectedEof');
  RtLoad('export name negative', lS + RtL($FFFFFFFF), 'erUnexpectedEof');
  RtLoad('export name too long', lS + RtL(PSAddrNegativeStackStart + 1), 'erUnexpectedEof');
  RtLoad('export name cut', lS + RtL(3) + 'x', 'erUnexpectedEof');
  RtLoad('export decl length cut', lS + RtName('F'), 'erUnexpectedEof');
  RtLoad('export decl negative', lS + RtName('F') + RtL($FFFFFFFF), 'erUnexpectedEof');
  RtLoad('export decl too long', lS + RtName('F') + RtL(PSAddrNegativeStackStart + 1), 'erUnexpectedEof');
  RtLoad('export decl cut', lS + RtName('F') + RtL(3) + 'x', 'erUnexpectedEof');
  RtLoad('exported', lS + RtName('F') + RtName('-1'), 'ok');
  {$IF SizeOf(TbtChar) = 2}
  RtLenKnown('export name', '4123');
  RtLoad('export name at the limit', lS + RtL(PSAddrNegativeStackStart), 'erUnexpectedEof');
  RtLenKnown('export decl', '4142');
  RtLoad('export decl at the limit', lS + RtName('F') + RtL(PSAddrNegativeStackStart), 'erUnexpectedEof');
  {$IFEND}
  { attributes, flag 4 }
  RtLoad('internal attribute cut', lH + RtB(4) + RtL(0) + RtL(4), 'ErOutOfRange');
  RtLoad('internal attribute value past', lH + RtB(4) + RtL(0) + RtL(4) + RtL(1) + RtName('AT') + RtL(1) + RtL(0), 'ErOutOfRange');
  RtLoad('external attribute', lH + RtB(5) + RtB(9) + RtChars('HOSTFALSE') + RtL(0), 'ok');
  RtLoad('external attribute cut', lH + RtB(5) + RtB(9) + RtChars('HOSTFALSE'), 'ErOutOfRange');
end;

{ ---- variables }
procedure RtLoadVars;
var
  lH: TbtAnsiString;
begin
  lH := RtHdr(1, 0, 1, InvalidVal, PSCurrentBuildNo) + RtTy(btS32);
  RtLoad('variable cut', lH, 'erUnexpectedEof');
  RtLoad('variable flags cut', lH + RtL(0), 'erUnexpectedEof');
  RtLoad('variable type past', lH + RtL(1) + RtB(0), 'erInvalidType');
  RtLoad('variable type all bits', lH + RtL($FFFFFFFF) + RtB(0), 'erInvalidType');
  RtLoad('variable', lH + RtL(0) + RtB(0), 'ok');
  RtLoad('variable exported', lH + RtL(0) + RtB(1) + RtName('V'), 'ok');
  RtLoad('variable name length cut', lH + RtL(0) + RtB(1) + 'x', 'erUnexpectedEof');
  RtLoad('variable name negative', lH + RtL(0) + RtB(1) + RtL($FFFFFFFF), 'erUnexpectedEof');
  RtLoad('variable name past', lH + RtL(0) + RtB(1) + RtL(100), 'erUnexpectedEof');
  RtLoad('variable name cut', lH + RtL(0) + RtB(1) + RtL(3) + 'x', 'erUnexpectedEof');
  RtLoad('variable of no name', lH + RtL(0) + RtB(1) + RtL(0), 'ok');
  RtLoad('variable other flags', lH + RtL(0) + RtB(2), 'ok');
  RtLoad('variable larger than a stack', RtHdr(2, 0, 1, InvalidVal, PSCurrentBuildNo) + RtTy(btS32) +
    RtB(btStaticArray) + RtL(0) + RtL($1FFFFFFF) + RtL(0) + RtL(0) + RtL(1) + RtB(0), 'erOutOfMemory');
  RtLoad('variable of a type count that wrapped', RtHdr($FFFFFFFF, 0, 1, InvalidVal, PSCurrentBuildNo) + RtL(5) + RtB(0), 'erUnexpectedEof');
  { a set of no members, static arrays of 2^29-1 of them, nested: 2^58 elements of size 0 are no walk }
  RtLoad('nested static arrays of nothing', RtHdr(3, 0, 1, InvalidVal, PSCurrentBuildNo) + RtB(btSet) + RtL(0) + RtL(0) +
    RtB(btStaticArray) + RtL(0) + RtL($1FFFFFFF) + RtL(0) + RtL(0) +
    RtB(btStaticArray) + RtL(1) + RtL($1FFFFFFF) + RtL(0) + RtL(0) + RtL(2) + RtB(0), 'ok');
end;

{ ---- the image as a whole }
procedure RtGoodImageRun;
var
  E: TPSExec;
begin
  E := TPSExec.Create;
  try
    { refused, then loaded and run, then refused again }
    RN(RtLoadVerdict(E, ''));
    RN(RtLoadVerdict(E, RtHdr(1, 1, 1, 0, PSCurrentBuildNo) + RtTy(btS32) + RtProc(47, 1) + RtL(0) + RtB(0) + TbtAnsiChar(Cm_R)));
    if E.RunScript then
      RN('ran');
    RN(RtLoadVerdict(E, 'x'));
    if not E.RunScript then
      RN('not run');
    RN(IntToStr(E.GetVarCount));
  finally
    E.Free;
  end;
end;

{ a variable no one named comes before a named one: GetVar tells places among the named ones }
procedure RtExportOrderRun;
var
  E: TPSExec;
  lImg: TbtAnsiString;
begin
  lImg := RtHdr(1, 1, 3, 0, PSCurrentBuildNo) + RtTy(btS32);
  lImg := lImg + RtProc(Length(lImg) + 9 + 5 + 5 + 5 + 2 * (4 + 1 * SizeOf(TbtChar)), 1);
  lImg := lImg + RtL(0) + RtB(0) + RtL(0) + RtB(1) + RtName('A') + RtL(0) + RtB(1) + RtName('B') + TbtAnsiChar(Cm_R);
  E := TPSExec.Create;
  try
    RN(RtLoadVerdict(E, lImg));
    VSetInt(E.GetVarNo(0), 10);
    VSetInt(E.GetVarNo(1), 11);
    VSetInt(E.GetVarNo(2), 12);
    RI(E.GetVar('A'));
    RI(E.GetVar('B'));
    RI(VGetInt(E.GetVar2('A')));
    RI(VGetInt(E.GetVar2('B')));
    RB(E.GetVar2('C') = nil);
  finally
    E.Free;
  end;
end;

procedure RtMainExternalRun;
var
  E: TPSExec;
begin
  E := TPSExec.Create;
  try
    E.RegisterFunctionName(RtHostFalseName, RtHostFalse, nil, nil);
    RN(RtLoadVerdict(E, RtHdr(0, 1, 0, 0, PSCurrentBuildNo) + RtB(1) + RtB(9) + RtChars('HOSTFALSE')));
    RB(E.RunScript);
    RN(ErrName(E.ExceptionCode));
    RB(E.Status = isLoaded);
  finally
    E.Free;
  end;
end;

procedure RtMainNoneRun;
var
  E: TPSExec;
begin
  E := TPSExec.Create;
  try
    RN(RtLoadVerdict(E, RtHdr(0, 0, 0, InvalidVal, PSCurrentBuildNo)));
    RB(E.RunScript);
    RN(ErrName(E.ExceptionCode));
    RB(E.Status = isLoaded);
  finally
    E.Free;
  end;
end;


{ the same image cut at every length: each is refused, none raises, and so is its text }
procedure RtCutRun;
var
  E: TPSExec;
  lData, lPart: TbtAnsiString;
  i, lAccepted, lRaised, lTextOk, lEof, lHdr, lOther: Integer;
  lV, lOut: string;
begin
  lData := RtCompile(GRtSrc);
  lAccepted := 0;
  lRaised := 0;
  lTextOk := 0;
  lEof := 0;
  lHdr := 0;
  lOther := 0;
  E := TPSExec.Create;
  try
    RtRegSinks(E);
    if not E.LoadData(lData) then
      RN('whole refused');
    for i := 0 to Length(lData) - 1 do
    begin
      lPart := Copy(lData, 1, i);
      lV := RtLoadVerdict(E, lPart);
      if lV = 'ok' then
        Inc(lAccepted)
      else if Pos('#X', lV) = 1 then
        Inc(lRaised)
      else if lV = 'erInvalidHeader' then
        Inc(lHdr)
      else if (lV = 'erUnexpectedEof') or (lV = 'ErOutOfRange') then
        Inc(lEof)
      else
        Inc(lOther);
      if IFPS3DataToText(lPart, lOut) then
        Inc(lTextOk);
    end;
    RI(lAccepted);
    RI(lRaised);
    RI(lTextOk);
    RB(lHdr = 28);
    RB(lEof + lHdr = Length(lData));
    RI(lOther);
  finally
    E.Free;
  end;
end;

{ a call of the imported routine named: what the code pushes, then a place for the answer, which goes to the global of
  the type given; a nil pointer is what Cm_Pt of the pointer type pushes }
function RtPushNil: TbtAnsiString;
begin
  Result := RtB(Cm_Pt) + RtL(RtTPtr);
end;

function RtPush(const Operand: TbtAnsiString): TbtAnsiString;
begin
  Result := RtB(CM_P) + Operand;
end;

function RtPushVar(N: Cardinal): TbtAnsiString;
begin
  Result := RtB(CM_PV) + RtG(N);
end;

{ the routine is called with Count values and an Integer answer on top }
procedure RtAsmCall(const Name: string; const Ext: TbtString; const Push: TbtAnsiString; Count: Integer; const Want: string);
var
  i: Integer;
  lPop: TbtAnsiString;
begin
  lPop := RtB(CM_PO);
  for i := 1 to Count do
    lPop := lPop + RtB(CM_PO);
  GRtExtName := Ext;
  try
    RtAsm(Name, Push + RtB(Cm_Pt) + RtL(RtTInt) + RtB(Cm_C) + RtL(2) + RtB(CM_A) + RtG(RtTInt) + RtSk(Count + 1) + lPop, Want);
  finally
    GRtExtName := RtHostFalseName;
  end;
end;

{ no answer }
procedure RtAsmProc(const Name: string; Show: Integer; const Ext: TbtString; const Push: TbtAnsiString; Count: Integer; const Want: string);
var
  i: Integer;
  lPop: TbtAnsiString;
begin
  lPop := '';
  for i := 1 to Count do
    lPop := lPop + RtB(CM_PO);
  GRtExtName := Ext;
  try
    RtAsmS(Name, Show, Push + RtB(Cm_C) + RtL(2) + lPop, Want);
  finally
    GRtExtName := RtHostFalseName;
  end;
end;

{ ---- what a compiled script never hands the standard routines }
procedure RtOpsBuiltins;
const
  NUMBERS: array[0..5] of Integer = (RtTU8, RtTS8, RtTU16, RtTS16, RtTU32, RtTInt2);
var
  i: Integer;
  lSet: TbtAnsiString;
begin
  { Assigned: of what the compiler refuses }
  for i := 0 to High(NUMBERS) do
  begin
    RtAsmCall('Assigned of type ' + IntToStr(NUMBERS[i]) + ', zero', '!ASSIGNED', RtPush(RtG(NUMBERS[i])), 1, '0:ErNoError');
    lSet := RtB(CM_A) + RtG(NUMBERS[i]) + RtC32(1);
    RtAsmCall('Assigned of type ' + IntToStr(NUMBERS[i]), '!ASSIGNED', lSet + RtPush(RtG(NUMBERS[i])), 1, '1:ErNoError');
  end;
  RtAsmCall('Assigned of a string', '!ASSIGNED', RtPush(RtCT(RtTStr, RtName('a'))), 1, '1:ErNoError');
  RtAsmCall('Assigned of an empty string', '!ASSIGNED', RtPush(RtG(RtTStr)), 1, '0:ErNoError');
  RtAsmCall('Assigned of a PChar', '!ASSIGNED', RtPush(RtCT(RtTPCh, RtName('a'))), 1, '1:ErNoError');
  RtAsmCall('Assigned of an AnsiString', '!ASSIGNED', RtPush(RtCT(RtTAStr, RtANameL('a'))), 1, '1:ErNoError');
  RtAsmCall('Assigned of a PAnsiChar', '!ASSIGNED', RtPush(RtCT(RtTPACh, RtANameL('a'))), 1, '1:ErNoError');
  RtAsmCall('Assigned of an AnsiChar', '!ASSIGNED', RtPush(RtCT(RtTACh, 'a')), 1, '1:ErNoError');
  RtAsmCall('Assigned of a WideString', '!ASSIGNED', RtPush(RtCT(RtTWStr, RtWName('a'))), 1, '1:ErNoError');
  RtAsmCall('Assigned of a UnicodeString', '!ASSIGNED', RtPush(RtCT(RtTUStr, RtWName('a'))), 1, '1:ErNoError');
  RtAsmCall('Assigned of a PWideChar', '!ASSIGNED', RtPush(RtCT(RtTPWCh, RtWName('a'))), 1, '1:ErNoError');
  RtAsmCall('Assigned of an array', '!ASSIGNED', RtPush(RtG(RtTArr)), 1, '1:ErNoError');
  RtAsmCall('Assigned of a class', '!ASSIGNED', RtPush(RtG(RtTClass)), 1, '0:ErNoError');
  RtAsmCall('Assigned of an interface', '!ASSIGNED', RtPush(RtG(RtTIntf)), 1, '0:ErNoError');
  RtAsmCall('Assigned of a Variant', '!ASSIGNED', RtPush(RtC32(1)) + '', 1, '1:ErNoError');
  RtAsmCall('Assigned of a Double', '!ASSIGNED', RtPush(RtG(RtTDbl)), 1, '0:erCouldNotCallProc');
  RtAsmCall('Assigned of a Char', '!ASSIGNED', RtPush(RtG(RtTChar)), 1, '0:erCouldNotCallProc');
  RtAsmCall('Assigned of a nil pointer', '!ASSIGNED', RtPushNil, 1, '0:erCouldNotCallProc');
  { strings by the wrong way or of the wrong type }
  RtAsmCall('StrGet of a nil pointer', 'STRGET', RtPush(RtC32(1)) + RtPushNil, 2, '0:erCouldNotCallProc');
  RtAsmCall('StrGet of an Integer', 'STRGET', RtPush(RtC32(1)) + RtPushVar(RtTInt2), 2, '0:erCouldNotCallProc');
  RtAsmCall('StrGet of a string', 'STRGET', RtPush(RtC32(1)) + RtPush(RtCT(RtTStr, RtName('a'))), 2, '97:ErNoError');
  RtAsmCall('StrGet of a string, past', 'STRGET', RtPush(RtC32(2)) + RtPush(RtCT(RtTStr, RtName('a'))), 2, '0:erCustomError');
  RtAsmCall('StrGet of a UnicodeString', 'STRGET', RtPush(RtC32(1)) + RtPush(RtCT(RtTUStr, RtWName('a'))), 2, '97:ErNoError');
  RtAsmCall('StrGet of an AnsiString', 'STRGET', RtPush(RtC32(1)) + RtPush(RtCT(RtTAStr, RtANameL('a'))), 2, '97:ErNoError');
  RtAsmCall('StrGet of an AnsiString, 0', 'STRGET', RtPush(RtC32(0)) + RtPush(RtCT(RtTAStr, RtANameL('a'))), 2, '0:erCustomError');
  RtAsmProc('StrSet of a nil pointer', RtTStr, 'STRSET', RtPushNil + RtPush(RtC32(1)) + RtPush(RtC32(65)), 3, ':erCouldNotCallProc');
  RtAsmProc('StrSet of an Integer', RtTStr, 'STRSET', RtPushVar(RtTInt2) + RtPush(RtC32(1)) + RtPush(RtC32(65)), 3, ':erCouldNotCallProc');
  RtAsmProc('StrSet of a string', RtTStr, 'STRSET', RtB(CM_A) + RtG(RtTStr) + RtCT(RtTStr, RtName('xy')) + RtPushVar(RtTStr) + RtPush(RtC32(2)) + RtPush(RtC32(65)), 3, 'xA:ErNoError');
  RtAsmProc('StrSet of a string, past', RtTStr, 'STRSET', RtB(CM_A) + RtG(RtTStr) + RtCT(RtTStr, RtName('xy')) + RtPushVar(RtTStr) + RtPush(RtC32(3)) + RtPush(RtC32(65)), 3, 'xy:erCustomError');
  RtAsmProc('StrSet of an AnsiString', RtTAStr, 'STRSET', RtB(CM_A) + RtG(RtTAStr) + RtCT(RtTAStr, RtANameL('xy')) + RtPushVar(RtTAStr) + RtPush(RtC32(2)) + RtPush(RtC32(65)), 3, 'xA:ErNoError');
  RtAsmProc('StrSet of an AnsiString, past', RtTAStr, 'STRSET', RtB(CM_A) + RtG(RtTAStr) + RtCT(RtTAStr, RtANameL('xy')) + RtPushVar(RtTAStr) + RtPush(RtC32(3)) + RtPush(RtC32(65)), 3, 'xy:erCustomError');
  RtAsmCall('WStrGet of a nil pointer', 'WSTRGET', RtPush(RtC32(1)) + RtPushNil, 2, '0:erCouldNotCallProc');
  RtAsmProc('WStrSet of a nil pointer', RtTStr, 'WSTRSET', RtPushNil + RtPush(RtC32(1)) + RtPush(RtC32(65)), 3, ':erCouldNotCallProc');
  RtAsmProc('WStrSet of a character number', RtTWStr, 'WSTRSET', RtB(CM_A) + RtG(RtTWStr) + RtCT(RtTWStr, RtWName('xy')) + RtPushVar(RtTWStr) + RtPush(RtC32(2)) + RtPush(RtC32(65)), 3, 'xA:ErNoError');
  RtAsmProc('Delete of a nil pointer', RtTStr, 'DELETE', RtPush(RtC32(1)) + RtPush(RtC32(1)) + RtPushNil, 3, ':erCouldNotCallProc');
  RtAsmProc('Delete of an Integer', RtTStr, 'DELETE', RtPush(RtC32(1)) + RtPush(RtC32(1)) + RtPushVar(RtTInt2), 3, ':erCouldNotCallProc');
  RtAsmProc('Delete of a string', RtTStr, 'DELETE', RtB(CM_A) + RtG(RtTStr) + RtCT(RtTStr, RtName('xy')) + RtPush(RtC32(1)) + RtPush(RtC32(1)) + RtPushVar(RtTStr), 3, 'y:ErNoError');
  RtAsmProc('Insert into a nil pointer', RtTStr, 'INSERT', RtPush(RtC32(1)) + RtPushNil + RtPush(RtCT(RtTStr, RtName('a'))), 3, ':erCouldNotCallProc');
  RtAsmProc('Insert into an Integer', RtTStr, 'INSERT', RtPush(RtC32(1)) + RtPushVar(RtTInt2) + RtPush(RtCT(RtTStr, RtName('a'))), 3, ':erCouldNotCallProc');
  RtAsmProc('Insert into a string', RtTStr, 'INSERT', RtB(CM_A) + RtG(RtTStr) + RtCT(RtTStr, RtName('xy')) + RtPush(RtC32(1)) + RtPushVar(RtTStr) + RtPush(RtCT(RtTStr, RtName('a'))), 3, 'axy:ErNoError');
  RtAsmProc('OutputDebugString of a nil pointer', RtTStr, 'OUTPUTDEBUGSTRING', RtPushNil, 1, ':erCouldNotCallProc');
  RtAsmProc('OutputDebugString of a Char', RtTStr, 'OUTPUTDEBUGSTRING', RtPush(RtCT(RtTStr, RtName('x'))), 1, ':ErNoError');
  RtAsmProc('OutputDebugString of a PChar', RtTStr, 'OUTPUTDEBUGSTRING', RtPush(RtCT(RtTPCh, RtName('x'))), 1, ':ErNoError');
  RtAsmProc('OutputDebugString of a WideString', RtTStr, 'OUTPUTDEBUGSTRING', RtPush(RtCT(RtTWStr, RtWName('x'))), 1, ':ErNoError');
  RtAsmProc('OutputDebugString of a UnicodeString', RtTStr, 'OUTPUTDEBUGSTRING', RtPush(RtCT(RtTUStr, RtWName('x'))), 1, ':ErNoError');
  RtAsmProc('OutputDebugString of an AnsiString', RtTStr, 'OUTPUTDEBUGSTRING', RtPush(RtCT(RtTAStr, RtANameL('x'))), 1, ':ErNoError');
  RtAsmCall('SizeOf of a nil pointer', 'SIZEOF', RtPushNil, 1, '0:ErNoError');
  RtAsmCall('SizeOf', 'SIZEOF', RtPush(RtC32(1)), 1, '4:ErNoError');
  { Replicate of no character: a string of #0 }
  GRtExtName := 'REPLICATE';
  RtAsmS('Replicate of nothing', RtTInt, RtPush(RtC32(2)) + RtPush(RtG(RtTStr)) + RtB(Cm_Pt) + RtL(RtTStr) + RtB(Cm_C) + RtL(2) + RtB(CM_A) + RtG(RtTStr) + RtSk(3) + RtB(CM_PO) + RtB(CM_PO) + RtB(CM_PO), '0:ErNoError');
  GRtExtName := RtHostFalseName;
  { SetLength of what it has no way for }
  RtAsmProc('SetLength of a Double', RtTStr, 'SETLENGTH', RtPush(RtC32(1)) + RtPushVar(RtTDbl), 2, ':erCouldNotCallProc');
  RtAsmProc('SetLength of a string', RtTStr, 'SETLENGTH', RtB(CM_A) + RtG(RtTStr) + RtCT(RtTStr, RtName('xy')) + RtPush(RtC32(1)) + RtPushVar(RtTStr), 2, 'x:ErNoError');
  RtAsmProc('SetLength of a UnicodeString', RtTUStr, 'SETLENGTH', RtB(CM_A) + RtG(RtTUStr) + RtCT(RtTUStr, RtWName('xy')) + RtPush(RtC32(1)) + RtPushVar(RtTUStr), 2, 'x:ErNoError');
  RtAsmProc('SetArrayLength of a nil pointer', RtTStr, 'SETARRAYLENGTH', RtPush(RtC32(1)) + RtPushNil, 2, ':erCouldNotCallProc');
  RtAsmCall('GetArrayLength of a nil pointer', 'GETARRAYLENGTH', RtPushNil, 1, '0:erException');
  RtAsmCall('Length of a Double', 'LENGTH', RtPush(RtG(RtTDbl)), 1, '0:ErTypeMismatch');
  RtAsmCall('Length of a Char', 'LENGTH', RtPush(RtG(RtTChar)), 1, '1:ErNoError');
  RtAsmCall('Length of a string', 'LENGTH', RtPush(RtCT(RtTStr, RtName('xy'))), 1, '2:ErNoError');
  RtAsmCall('Length of a UnicodeString', 'LENGTH', RtPush(RtCT(RtTUStr, RtWName('xy'))), 1, '2:ErNoError');
  RtAsmCall('High of a string', 'HIGH', RtPush(RtCT(RtTStr, RtName('xy'))), 1, '2:ErNoError');
  RtAsmCall('High of a Char', 'HIGH', RtPush(RtG(RtTChar)), 1, '?');
  RtAsmCall('High of a UnicodeString', 'HIGH', RtPush(RtCT(RtTUStr, RtWName('xyz'))), 1, '3:ErNoError');
  RtAsmCall('Low of a string', 'LOW', RtPush(RtCT(RtTStr, RtName('xy'))), 1, '1:ErNoError');
  RtAsmCall('Low of a UnicodeString', 'LOW', RtPush(RtCT(RtTUStr, RtWName('xy'))), 1, '1:ErNoError');
  RtAsmCall('Low of a Char', 'LOW', RtPush(RtG(RtTChar)), 1, '0:ErNoError');
end;

{ ---- frames made by hand: the ways out the compiler does not write }
function RtTryHead(F, E, F2, Last: Cardinal): TbtAnsiString;
begin
  Result := RtB(cm_puexh) + RtL(F) + RtL(E) + RtL(F2) + RtL(Last);
end;

procedure RtOpsHandFrames;
const
  NONE = InvalidVal;
var
  lBody, lF1, lF2, lE1, lAdd1, lAdd10, lAdd100: TbtAnsiString;
begin
  lAdd1 := RtB(CM_CA) + RtB(0) + RtG(RtTInt) + RtC32(1);
  lAdd10 := RtB(CM_CA) + RtB(0) + RtG(RtTInt) + RtC32(10);
  lAdd100 := RtB(CM_CA) + RtB(0) + RtG(RtTInt) + RtC32(100);
  { two finally parts with nothing raised: the first ends, the second runs }
  lBody := RtB(cm_poexh) + RtB(0);
  lF1 := lAdd1 + RtB(cm_poexh) + RtB(1);
  lF2 := lAdd10 + RtB(cm_poexh) + RtB(3);
  RtAsm('two finally parts', RtTryHead(Length(lBody), NONE, Length(lBody) + Length(lF1), Length(lBody) + Length(lF1) + Length(lF2)) + lBody + lF1 + lF2 + lAdd100, '111:ErNoError');
  { and with an error: both run for it, and it goes on }
  lBody := RtB(Cm_C) + RtL(2);
  RtAsm('two finally parts, an error', RtTryHead(Length(lBody), NONE, Length(lBody) + Length(lF1), Length(lBody) + Length(lF1) + Length(lF2)) + lBody + lF1 + lF2 + lAdd100, '11:erCouldNotCallProc');
  { an Exit out of the frame, whose finally ends in each way: it comes back to the Exit, and then ends }
  lBody := RtB(Cm_R);
  lF1 := lAdd1 + RtB(cm_poexh) + RtB(1);
  RtAsm('exit, the finally ending as a finally', RtTryHead(Length(lBody), NONE, NONE, Length(lBody) + Length(lF1)) + lBody + lF1, '1:ErNoError');
  lF1 := lAdd1 + RtB(cm_poexh) + RtB(0);
  RtAsm('exit, the finally ending as the block', RtTryHead(Length(lBody), NONE, NONE, Length(lBody) + Length(lF1)) + lBody + lF1, '1:ErNoError');
  lF1 := lAdd1 + RtB(cm_poexh) + RtB(2);
  RtAsm('exit, the finally ending as a handler', RtTryHead(Length(lBody), NONE, NONE, Length(lBody) + Length(lF1)) + lBody + lF1, '1:ErNoError');
  lF1 := lAdd1 + RtB(cm_poexh) + RtB(3);
  RtAsm('exit, the finally ending as the second', RtTryHead(Length(lBody), NONE, NONE, Length(lBody) + Length(lF1)) + lBody + lF1, '1:ErNoError');
  { a handler, and one with a second finally behind it }
  lBody := RtB(Cm_C) + RtL(2) + RtB(cm_poexh) + RtB(0);
  lE1 := lAdd1 + RtB(cm_poexh) + RtB(2);
  lF2 := lAdd10 + RtB(cm_poexh) + RtB(3);
  RtAsm('except', RtTryHead(NONE, Length(lBody), NONE, Length(lBody) + Length(lE1)) + lBody + lE1 + lAdd100, '101:ErNoError');
  RtAsm('except and finally', RtTryHead(NONE, Length(lBody), Length(lBody) + Length(lE1), Length(lBody) + Length(lE1) + Length(lF2)) + lBody + lE1 + lF2 + lAdd100, '111:ErNoError');
  { an exit with no frame part to run }
  lBody := RtB(Cm_R);
  RtAsm('exit of a frame with nothing to run', RtTryHead(NONE, NONE, NONE, 1) + lBody + lAdd1, '0:ErNoError');
  { a jump out of a frame with a value pushed in it, by poexh 4 }
  lBody := RtB(Cm_Pt) + RtL(RtTStr) + RtB(cm_poexh) + RtB(4);
  RtAsm('a jump out with a value on the stack', RtTryHead(NONE, NONE, NONE, Length(lBody)) + lBody + lAdd1, '1:ErNoError');
  lF1 := lAdd10 + RtB(cm_poexh) + RtB(1);
  lBody := RtB(Cm_Pt) + RtL(RtTStr) + RtB(cm_poexh) + RtB(4) + RtB(Cm_G) + RtL(Length(lF1));
  RtAsm('a jump out through a finally with a value on the stack', RtTryHead(Length(lBody), NONE, NONE, Length(lBody) + Length(lF1)) + lBody + lF1 + lAdd1, '11:ErNoError');
  lF2 := lAdd10 + RtB(cm_poexh) + RtB(3);
  lBody := RtB(cm_poexh) + RtB(4) + RtB(Cm_G) + RtL(Length(lF2));
  RtAsm('a jump out through a second finally', RtTryHead(NONE, NONE, Length(lBody), Length(lBody) + Length(lF2)) + lBody + lF2 + lAdd1, '11:ErNoError');
  lF2 := lAdd10 + RtB(cm_poexh) + RtB(4) + RtB(Cm_R);
end;

{ the errors only damaged code can bring, in a frame: the handler sees them as any other, ExceptionType says which }
procedure RtCaught(const Name: string; const Body: TbtAnsiString; Err: TPSError);
var
  lHandler, lBody: TbtAnsiString;
begin
  lBody := Body + RtB(cm_poexh) + RtB(0);
  lHandler := RtB(Cm_Pt) + RtL(RtTInt) + RtB(Cm_C) + RtL(2) + RtB(CM_A) + RtG(RtTInt) + RtSk(1) + RtB(CM_PO) + RtB(cm_poexh) + RtB(2);
  GRtExtName := 'EXCEPTIONTYPE';
  try
    RtAsm(Name, RtTryHead(InvalidVal, Length(lBody), InvalidVal, Length(lBody) + Length(lHandler)) + lBody + lHandler, IntToStr(Ord(Err)) + ':ErNoError');
  finally
    GRtExtName := RtHostFalseName;
  end;
end;

procedure RtOpsCaught;
begin
  RtCaught('caught, no opcode', RtB(254), erInvalidOpcode);
  RtCaught('caught, no global', RtB(CM_A) + RtG(RtTInt) + RtG(RtNoVar), erOutOfGlobalVarsRange);
  RtCaught('caught, no stack place', RtB(CM_A) + RtG(RtTInt) + RtSk(100), erOutOfStackRange);
  RtCaught('caught, nothing to pop', RtB(CM_PO), erOutOfStackRange);
  RtCaught('caught, no routine', RtB(Cm_C) + RtL(100), erOutOfProcRange);
  RtCaught('caught, into a constant', RtB(CM_A) + RtC32(1) + RtC32(2), erInvalidOpcodeParameter);
  RtCaught('caught, no operand kind', RtB(CM_A) + RtB(9) + RtL(0) + RtC32(2), erInvalidOpcodeParameter);
  RtCaught('caught, no type', RtB(Cm_Pt) + RtL(RtNoVar), erInvalidType);
  RtCaught('caught, no field', RtB(CM_A) + RtG(RtTInt) + RtF(RtTRec, 5), ErOutOfRange);
  RtCaught('caught, refused', RtB(CM_A) + RtG(RtTSet) + RtG(RtTInt), ErTypeMismatch);
  RtCaught('caught, nil pointer', RtB(CM_A) + RtG(RtTInt) + RtG(RtTPtr), erNullPointerException);
  RtCaught('caught, nil routine', RtB(Cm_cv) + RtG(RtTProc), erNullPointerException);
end;

{ ---- pointers in records and arrays, which CopyArrayContents takes one way when borrowed and another when owned }
procedure RtOpsPointerCopies;
begin
  RtAsm('a borrowed pointer field copied', RtB(cm_sp) + RtF(RtTRecP, 0) + RtG(RtTInt2) + RtB(CM_A) + RtG(RtVRecP2) + RtG(RtTRecP) + RtB(CM_A) + RtF(RtVRecP2, 0) + RtC32(5) + RtB(CM_A) + RtG(RtTInt) + RtG(RtTInt2), '5:ErNoError');
  RtAsm('an owned pointer field copied', RtB(cm_spc) + RtF(RtTRecP, 0) + RtC32(7) + RtB(CM_A) + RtG(RtVRecP2) + RtG(RtTRecP) + RtB(CM_A) + RtG(RtTInt) + RtF(RtVRecP2, 0), '7:ErNoError');
  RtAsm('an owned copy is its own', RtB(cm_spc) + RtF(RtTRecP, 0) + RtC32(7) + RtB(CM_A) + RtG(RtVRecP2) + RtG(RtTRecP) + RtB(CM_A) + RtF(RtVRecP2, 0) + RtC32(8) + RtB(CM_A) + RtG(RtTInt) + RtF(RtTRecP, 0), '7:ErNoError');
  RtAsm('an owned pointer field replaced by nil', RtB(cm_spc) + RtF(RtVRecP2, 0) + RtC32(7) + RtB(CM_A) + RtG(RtVRecP2) + RtG(RtTRecP) + RtB(CM_A) + RtG(RtTInt) + RtF(RtVRecP2, 0), '0:erNullPointerException');
  RtAsm('an owned pointer field replaced by a borrowed', RtB(cm_spc) + RtF(RtVRecP2, 0) + RtC32(7) + RtB(cm_sp) + RtF(RtTRecP, 0) + RtG(RtTInt2) + RtB(CM_A) + RtG(RtVRecP2) + RtG(RtTRecP) + RtB(CM_A) + RtF(RtVRecP2, 0) + RtC32(9) + RtB(CM_A) + RtG(RtTInt) + RtG(RtTInt2), '9:ErNoError');
  RtAsm('an array of pointers, one of them nil, copied', RtB(cm_spc) + RtF(RtTStatP, 0) + RtC32(7) + RtB(CM_A) + RtG(RtVStatP2) + RtG(RtTStatP) + RtB(CM_A) + RtG(RtTInt) + RtF(RtVStatP2, 0), '7:ErNoError');
  RtAsm('an array of pointers, one of them nil, copied', RtB(cm_spc) + RtF(RtTStatP, 0) + RtC32(7) + RtB(CM_A) + RtG(RtVStatP2) + RtG(RtTStatP) + RtB(CM_A) + RtG(RtTInt) + RtF(RtVStatP2, 0), '7:ErNoError');
  RtAsm('an array of pointers copied', RtB(cm_spc) + RtF(RtTStatP, 0) + RtC32(7) + RtB(cm_sp) + RtF(RtTStatP, 1) + RtG(RtTInt2) + RtB(CM_A) + RtG(RtVStatP2) + RtG(RtTStatP) + RtB(CM_A) + RtG(RtTInt) + RtF(RtVStatP2, 0), '7:ErNoError');
  { a pointer to a pointer, which only a host makes: nothing takes it as a value }
  GRtPointerToPointer := True;
  try
    RtAsm('P of a pointer to a pointer', RtB(CM_P) + RtG(RtTPtr), '0:ErTypeMismatch');
    RtAsm('PV of a pointer to a pointer', RtB(CM_PV) + RtG(RtTPtr) + RtB(CM_PO), '0:ErNoError');
  finally
    GRtPointerToPointer := False;
  end;
end;

function RtStdImageForCut: TbtAnsiString;
begin
  Result := RtImg(RtB(Cm_R), RtB(Cm_R));
end;

{ a table of each kind of entry with all attributes, cut anywhere: nothing raises, and only a cut in what is not read
  is taken }
procedure RtCutImageRun;
var
  E: TPSExec;
  lData: TbtAnsiString;
  i, lRaised: Integer;
  lV: string;
begin
  lData := RtStdImageForCut;
  lRaised := 0;
  E := TPSExec.Create;
  try
    E.RegisterFunctionName(RtHostFalseName, RtHostFalse, nil, nil);
    RB(RtLoadVerdict(E, lData) = 'ok');
    for i := 0 to Length(lData) - 1 do
    begin
      lV := RtLoadVerdict(E, Copy(lData, 1, i));
      if Pos('#X', lV) = 1 then
        Inc(lRaised);
    end;
    RI(lRaised);
  finally
    E.Free;
  end;
end;

{ ---- the interpreter's guards }
procedure RtOpsAssign;
begin
  RtAsm('A constant', RtB(CM_A) + RtG(RtTInt) + RtC32(5), '5:ErNoError');
  RtAsm('A onto itself', RtB(CM_A) + RtG(RtTInt2) + RtG(RtTInt2), '0:ErNoError');
  RtAsm('A static array onto itself', RtB(CM_A) + RtF(RtTStat, 1) + RtC32(5) + RtB(CM_A) + RtG(RtTStat) + RtG(RtTStat) + RtB(CM_A) + RtG(RtTInt) + RtF(RtTStat, 1), '5:ErNoError');
  RtAsm('A record onto itself', RtB(CM_A) + RtF(RtTRec, 0) + RtC32(5) + RtB(CM_A) + RtG(RtTRec) + RtG(RtTRec) + RtB(CM_A) + RtG(RtTInt) + RtF(RtTRec, 0), '5:ErNoError');
  RtAsm('A onto itself', RtB(CM_A) + RtG(RtTInt2) + RtG(RtTInt2), '0:ErNoError');
  RtAsm('A static array onto itself', RtB(CM_A) + RtF(RtTStat, 1) + RtC32(5) + RtB(CM_A) + RtG(RtTStat) + RtG(RtTStat) + RtB(CM_A) + RtG(RtTInt) + RtF(RtTStat, 1), '5:ErNoError');
  RtAsm('A record onto itself', RtB(CM_A) + RtF(RtTRec, 0) + RtC32(5) + RtB(CM_A) + RtG(RtTRec) + RtG(RtTRec) + RtB(CM_A) + RtG(RtTInt) + RtF(RtTRec, 0), '5:ErNoError');
  RtAsm('A global', RtB(CM_A) + RtG(RtTInt2) + RtC32(6) + RtB(CM_A) + RtG(RtTInt) + RtG(RtTInt2), '6:ErNoError');
  RtAsmRaw('A cut', RtB(CM_A), '0:ErOutOfRange');
  RtAsmRaw('A cut in the destination', RtB(CM_A) + RtB(0) + RtB(0), '0:ErOutOfRange');
  RtAsmRaw('A cut before the source', RtB(CM_A) + RtG(RtTInt), '0:ErOutOfRange');
  RtAsmRaw('off the end', RtB(CM_A) + RtG(RtTInt) + RtC32(5), '5:ErOutOfRange');
  RtAsm('A into a constant', RtB(CM_A) + RtC32(1) + RtC32(2), '0:erInvalidOpcodeParameter');
  RtAsm('A into a string constant', RtB(CM_A) + RtCT(RtTStr, RtName('ab')) + RtC32(2), '0:erInvalidOpcodeParameter');
  RtAsm('A from no global', RtB(CM_A) + RtG(RtTInt) + RtG(RtNoVar), '0:erOutOfGlobalVarsRange');
  RtAsm('A to no global', RtB(CM_A) + RtG(RtNoVar) + RtC32(1), '0:erOutOfGlobalVarsRange');
  RtAsm('A refused', RtB(CM_A) + RtG(RtTSet) + RtG(RtTInt), '0:ErTypeMismatch');
  RtAsm('A refused, constant', RtB(CM_A) + RtG(RtTSet) + RtC32(1), '0:ErTypeMismatch');
  RtAsm('A refused, string constant', RtB(CM_A) + RtG(RtTRec) + RtCT(RtTStr, RtName('ab')), '0:ErTypeMismatch');
  RtAsm('operand of no kind', RtB(CM_A) + RtB(4) + RtL(0) + RtC32(1), '0:erInvalidOpcodeParameter');
  RtAsm('unknown opcode 10', RtB(Cm_ST), '0:erInvalidOpcode');
  RtAsm('unknown opcode 27', RtB(27), '0:erInvalidOpcode');
  RtAsm('unknown opcode 254', RtB(254), '0:erInvalidOpcode');
  RtAsm('nop', RtB(cm_nop) + RtB(CM_A) + RtG(RtTInt) + RtC32(5), '5:ErNoError');
end;

procedure RtOpsConstants;
var
  lD: Double;
  lF: Single;
  lE: Extended;
  lC: Currency;
  lI: Int64;
  lU: Word;
begin
  lD := 2.5;
  lF := 1.5;
  lE := 3.5;
  lC := 4.5;
  lI := 5000000000;
  lU := 60000;
  RtAsmS('const U8', RtTU8, RtB(CM_A) + RtG(RtTU8) + RtCT(RtTU8, RtB(200)), '200:ErNoError');
  RtAsmS('const S8', RtTS8, RtB(CM_A) + RtG(RtTS8) + RtCT(RtTS8, RtB(251)), '-5:ErNoError');
  RtAsmS('const U16', RtTU16, RtB(CM_A) + RtG(RtTU16) + RtCT(RtTU16, RtBytes(lU, 2)), '60000:ErNoError');
  RtAsmS('const S16', RtTS16, RtB(CM_A) + RtG(RtTS16) + RtCT(RtTS16, RtBytes(lU, 2)), '-5536:ErNoError');
  RtAsmS('const U32', RtTU32, RtB(CM_A) + RtG(RtTU32) + RtCT(RtTU32, RtL(4000000000)), '4000000000:ErNoError');
  RtAsmS('const S64', RtTS64, RtB(CM_A) + RtG(RtTS64) + RtCT(RtTS64, RtBytes(lI, 8)), '5000000000:ErNoError');
  RtAsmS('const U64', RtTU64, RtB(CM_A) + RtG(RtTU64) + RtCT(RtTU64, RtBytes(lI, 8)), '5000000000:ErNoError');
  RtAsmS('const Single', RtTSgl, RtB(CM_A) + RtG(RtTSgl) + RtCT(RtTSgl, RtBytes(lF, SizeOf(lF))), '1.5:ErNoError');
  RtAsmS('const Double', RtTDbl, RtB(CM_A) + RtG(RtTDbl) + RtCT(RtTDbl, RtBytes(lD, SizeOf(lD))), '2.5:ErNoError');
  RtAsmS('const Extended', RtTExt, RtB(CM_A) + RtG(RtTExt) + RtCT(RtTExt, RtBytes(lE, SizeOf(lE))), '3.5:ErNoError');
  RtAsmS('const Currency', RtTCur, RtB(CM_A) + RtG(RtTCur) + RtCT(RtTCur, RtBytes(lC, SizeOf(lC))), '4.5:ErNoError');
  RtAsmS('const string', RtTStr, RtB(CM_A) + RtG(RtTStr) + RtCT(RtTStr, RtName('ab')), 'ab:ErNoError');
  RtAsmS('const empty string', RtTStr, RtB(CM_A) + RtG(RtTStr) + RtCT(RtTStr, RtL(0)), ':ErNoError');
  RtAsmS('const PChar', RtTPCh, RtB(CM_A) + RtG(RtTPCh) + RtCT(RtTPCh, RtName('pc')), 'pc:ErNoError');
  RtAsmS('const AnsiString', RtTAStr, RtB(CM_A) + RtG(RtTAStr) + RtCT(RtTAStr, RtANameL('an')), 'an:ErNoError');
  RtAsmS('const empty AnsiString', RtTAStr, RtB(CM_A) + RtG(RtTAStr) + RtCT(RtTAStr, RtL(0)), ':ErNoError');
  RtAsmS('const PAnsiChar', RtTPACh, RtB(CM_A) + RtG(RtTPACh) + RtCT(RtTPACh, RtANameL('pa')), 'pa:ErNoError');
  RtAsmS('const WideString', RtTWStr, RtB(CM_A) + RtG(RtTWStr) + RtCT(RtTWStr, RtWName('wi')), 'wi:ErNoError');
  RtAsmS('const empty WideString', RtTWStr, RtB(CM_A) + RtG(RtTWStr) + RtCT(RtTWStr, RtL(0)), ':ErNoError');
  RtAsmS('const PWideChar', RtTPWCh, RtB(CM_A) + RtG(RtTPWCh) + RtCT(RtTPWCh, RtWName('pw')), 'pw:ErNoError');
  RtAsmS('const UnicodeString', RtTUStr, RtB(CM_A) + RtG(RtTUStr) + RtCT(RtTUStr, RtWName('un')), 'un:ErNoError');
  RtAsmS('const empty UnicodeString', RtTUStr, RtB(CM_A) + RtG(RtTUStr) + RtCT(RtTUStr, RtL(0)), ':ErNoError');
  RtAsmS('const Char', RtTChar, RtB(CM_A) + RtG(RtTChar) + RtCT(RtTChar, RtChars('c')), 'c:ErNoError');
  RtAsmS('const AnsiChar', RtTACh, RtB(CM_A) + RtG(RtTACh) + RtCT(RtTACh, 'a'), 'a:ErNoError');
  RtAsmS('const WideChar', RtTWCh, RtB(CM_A) + RtG(RtTWCh) + RtCT(RtTWCh, RtB(Ord('w')) + RtB(0)), 'w:ErNoError');
  RtAsmS('const set', RtTSet, RtB(CM_A) + RtG(RtTSet) + RtCT(RtTSet, RtB(5) + RtB(0)), '[0\44 2]:ErNoError');
  RtAsmS('const routine', RtTProc, RtB(CM_A) + RtG(RtTProc) + RtCT(RtTProc, RtL(1)), 'ProcPtr(1):ErNoError');
  { each with nothing behind its type number but too little }
  RtAsmRaw('const U8 cut', RtB(CM_A) + RtG(RtTU8) + RtCT(RtTU8, ''), '0:ErOutOfRange');
  RtAsmRaw('const U16 cut', RtB(CM_A) + RtG(RtTU16) + RtCT(RtTU16, 'x'), '0:ErOutOfRange');
  RtAsmRaw('const U32 cut', RtB(CM_A) + RtG(RtTU32) + RtCT(RtTU32, 'xyz'), '0:ErOutOfRange');
  RtAsmRaw('const routine cut', RtB(CM_A) + RtG(RtTProc) + RtCT(RtTProc, 'xyz'), '0:ErOutOfRange');
  RtAsmRaw('const S64 cut', RtB(CM_A) + RtG(RtTS64) + RtCT(RtTS64, 'xyz'), '0:ErOutOfRange');
  RtAsmRaw('const U64 cut', RtB(CM_A) + RtG(RtTU64) + RtCT(RtTU64, 'xyz'), '0:ErOutOfRange');
  RtAsmRaw('const Single cut', RtB(CM_A) + RtG(RtTSgl) + RtCT(RtTSgl, 'xyz'), '0:ErOutOfRange');
  RtAsmRaw('const Double cut', RtB(CM_A) + RtG(RtTDbl) + RtCT(RtTDbl, 'xyz'), '0:ErOutOfRange');
  RtAsmRaw('const Extended cut', RtB(CM_A) + RtG(RtTExt) + RtCT(RtTExt, 'xyz'), '0:ErOutOfRange');
  RtAsmRaw('const Currency cut', RtB(CM_A) + RtG(RtTCur) + RtCT(RtTCur, 'xyz'), '0:ErOutOfRange');
  RtAsmRaw('const set cut', RtB(CM_A) + RtG(RtTSet) + RtCT(RtTSet, 'x'), '0:ErOutOfRange');
  RtAsmRaw('const string length cut', RtB(CM_A) + RtG(RtTStr) + RtCT(RtTStr, 'xyz'), '0:ErOutOfRange');
  RtAsmRaw('const string cut', RtB(CM_A) + RtG(RtTStr) + RtCT(RtTStr, RtL(3) + 'x'), '0:ErOutOfRange');
  RtAsmRaw('const AnsiString length cut', RtB(CM_A) + RtG(RtTAStr) + RtCT(RtTAStr, 'xyz'), '0:ErOutOfRange');
  RtAsmRaw('const AnsiString cut', RtB(CM_A) + RtG(RtTAStr) + RtCT(RtTAStr, RtL(3) + 'x'), '0:ErOutOfRange');
  RtAsmRaw('const WideString length cut', RtB(CM_A) + RtG(RtTWStr) + RtCT(RtTWStr, 'xyz'), '0:ErOutOfRange');
  RtAsmRaw('const WideString cut', RtB(CM_A) + RtG(RtTWStr) + RtCT(RtTWStr, RtL(3) + 'x'), '0:ErOutOfRange');
  RtAsmRaw('const UnicodeString length cut', RtB(CM_A) + RtG(RtTUStr) + RtCT(RtTUStr, 'xyz'), '0:ErOutOfRange');
  RtAsmRaw('const UnicodeString cut', RtB(CM_A) + RtG(RtTUStr) + RtCT(RtTUStr, RtL(3) + 'x'), '0:ErOutOfRange');
  { what no constant can be }
  RtAsm('const of no type', RtB(CM_A) + RtG(RtTInt) + RtCT(RtNoVar, ''), '0:erInvalidType');
  RtAsm('const of a record', RtB(CM_A) + RtG(RtTInt) + RtCT(RtTRec, ''), '0:erInvalidType');
  RtAsm('const of a Variant', RtB(CM_A) + RtG(RtTInt) + RtCT(RtTVar, ''), '0:erInvalidType');
  RtAsm('const of a class', RtB(CM_A) + RtG(RtTInt) + RtCT(RtTClass, ''), '0:erInvalidType');
  RtAsm('const of a pointer', RtB(CM_A) + RtG(RtTInt) + RtCT(RtTPtr, ''), '0:erInvalidType');
end;

procedure RtOpsOperands;
const
  IDX: array[0..7] of Integer = (RtTU8, RtTS8, RtTU16, RtTS16, RtTU32, RtTInt2, RtTS64, RtTU64);
var
  i: Integer;
  lSet: TbtAnsiString;
begin
  { the stack }
  RtAsm('stack place', RtB(Cm_Pt) + RtL(RtTInt) + RtB(CM_A) + RtSk(1) + RtC32(5) + RtB(CM_A) + RtG(RtTInt) + RtSk(1) + RtB(CM_PO), '5:ErNoError');
  RtAsm('stack place missing', RtB(CM_A) + RtG(RtTInt) + RtSk(1), '0:erOutOfStackRange');
  RtAsm('stack place far', RtB(CM_A) + RtG(RtTInt) + RtSk(1000), '0:erOutOfStackRange');
  RtAsm('stack below', RtB(CM_A) + RtG(RtTInt) + RtSk(-5), '0:erOutOfStackRange');
  { a pointer: to nothing, to a value }
  RtAsm('A through nil pointer', RtB(CM_A) + RtG(RtTInt) + RtG(RtTPtr), '0:erNullPointerException');
  RtAsm('A into nil pointer', RtB(CM_A) + RtG(RtTPtr) + RtC32(1), '0:erNullPointerException');
  RtAsm('A through pointer', RtB(cm_sp) + RtG(RtTPtr) + RtG(RtTInt2) + RtB(CM_A) + RtG(RtTPtr) + RtC32(7) + RtB(CM_A) + RtG(RtTInt) + RtG(RtTInt2), '7:ErNoError');
  { by number: a record, an array, a static array, none of them }
  RtAsm('field', RtB(CM_A) + RtF(RtTRec, 0) + RtC32(8) + RtB(CM_A) + RtG(RtTInt) + RtF(RtTRec, 0), '8:ErNoError');
  RtAsm('field 2', RtB(CM_A) + RtF(RtTRec, 1) + RtC32(9) + RtB(CM_A) + RtG(RtTInt) + RtF(RtTRec, 1), '9:ErNoError');
  RtAsm('field past', RtB(CM_A) + RtG(RtTInt) + RtF(RtTRec, 2), '0:ErOutOfRange');
  RtAsm('element', RtB(CM_A) + RtF(RtTArr, 1) + RtC32(8) + RtB(CM_A) + RtG(RtTInt) + RtF(RtTArr, 1), '8:ErNoError');
  RtAsm('element past', RtB(CM_A) + RtG(RtTInt) + RtF(RtTArr, 2), '0:erCustomError');
  RtAsm('static element', RtB(CM_A) + RtF(RtTStat, 1) + RtC32(8) + RtB(CM_A) + RtG(RtTInt) + RtF(RtTStat, 1), '8:ErNoError');
  RtAsm('static element past', RtB(CM_A) + RtG(RtTInt) + RtF(RtTStat, 2), '0:erCustomError');
  RtAsm('part of no container', RtB(CM_A) + RtG(RtTInt) + RtF(RtTInt2, 0), '0:erInvalidType');
  RtAsm('part of no global', RtB(CM_A) + RtG(RtTInt) + RtF(RtNoVar, 0), '0:erOutOfGlobalVarsRange');
  RtAsm('part of no stack place', RtB(CM_A) + RtG(RtTInt) + RtB(2) + RtL(PSAddrStackStart + 1) + RtL(0), '0:erOutOfStackRange');
  RtAsm('part through nil pointer', RtB(CM_A) + RtG(RtTInt) + RtF(RtTPtr, 0), '0:erNullPointerException');
  RtAsm('part through pointer', RtB(cm_sp) + RtG(RtTPtr) + RtG(RtTRec) + RtB(CM_A) + RtF(RtTPtr, 0) + RtC32(6) + RtB(CM_A) + RtG(RtTInt) + RtF(RtTRec, 0), '6:ErNoError');
  RtAsm('part on the stack', RtB(Cm_Pt) + RtL(RtTRec) + RtB(CM_A) + RtB(2) + RtL(PSAddrStackStart + 1) + RtL(0) + RtC32(4) + RtB(CM_A) + RtG(RtTInt) + RtB(2) + RtL(PSAddrStackStart + 1) + RtL(0) + RtB(CM_PO), '4:ErNoError');
  RtAsmRaw('part number cut', RtB(CM_A) + RtG(RtTInt) + RtB(2) + RtL(RtTRec) + 'xyz', '0:ErOutOfRange');
  RtAsm('a nil pointer field', RtB(CM_A) + RtG(RtTInt) + RtF(RtTRecP, 0), '0:erNullPointerException');
  RtAsm('a pointer field', RtB(cm_sp) + RtF(RtTRecP, 0) + RtG(RtTInt2) + RtB(CM_A) + RtF(RtTRecP, 0) + RtC32(3) + RtB(CM_A) + RtG(RtTInt) + RtG(RtTInt2), '3:ErNoError');
  { by a variable, of each kind }
  for i := 0 to High(IDX) do
  begin
    lSet := RtB(CM_A) + RtG(IDX[i]) + RtC32(1);
    RtAsm('index by type ' + IntToStr(IDX[i]), lSet + RtB(CM_A) + RtX(RtTArr, IDX[i]) + RtC32(8) + RtB(CM_A) + RtG(RtTInt) + RtF(RtTArr, 1), '8:ErNoError');
    RtAsm('static index by type ' + IntToStr(IDX[i]), lSet + RtB(CM_A) + RtX(RtTStat, IDX[i]) + RtC32(8) + RtB(CM_A) + RtG(RtTInt) + RtF(RtTStat, 1), '8:ErNoError');
    RtAsm('field index by type ' + IntToStr(IDX[i]), lSet + RtB(CM_A) + RtX(RtTRec, IDX[i]) + RtC32(8) + RtB(CM_A) + RtG(RtTInt) + RtF(RtTRec, 1), '8:ErNoError');
    RtAsm('pointer index to type ' + IntToStr(IDX[i]), lSet + RtB(cm_sp) + RtG(RtTPtr) + RtG(IDX[i]) + RtB(CM_A) + RtX(RtTArr, RtTPtr) + RtC32(8) + RtB(CM_A) + RtG(RtTInt) + RtF(RtTArr, 1), '8:ErNoError');
  end;
  RtAsm('pointer index to a routine', RtB(CM_A) + RtG(RtTProc) + RtCT(RtTProc, RtL(1)) + RtB(cm_sp) + RtG(RtTPtr) + RtG(RtTProc) + RtB(CM_A) + RtX(RtTArr, RtTPtr) + RtC32(8) + RtB(CM_A) + RtG(RtTInt) + RtF(RtTArr, 1), '8:ErNoError');
  RtAsm('index by a Double', RtB(CM_A) + RtG(RtTInt) + RtX(RtTArr, RtTDbl), '0:ErTypeMismatch');
  RtAsm('index by a string', RtB(CM_A) + RtG(RtTInt) + RtX(RtTArr, RtTStr), '0:ErTypeMismatch');
  RtAsm('index by a nil pointer', RtB(CM_A) + RtG(RtTInt) + RtX(RtTArr, RtTPtr), '0:ErTypeMismatch');
  RtAsm('index by a pointer to a Double', RtB(cm_sp) + RtG(RtTPtr) + RtG(RtTDbl) + RtB(CM_A) + RtG(RtTInt) + RtX(RtTArr, RtTPtr), '0:ErTypeMismatch');
  RtAsm('index of no global', RtB(CM_A) + RtG(RtTInt) + RtX(RtTArr, RtNoVar), '0:erOutOfGlobalVarsRange');
  RtAsm('index of no stack place', RtB(CM_A) + RtG(RtTInt) + RtB(3) + RtL(RtTArr) + RtL(PSAddrStackStart + 1), '0:erOutOfStackRange');
  RtAsm('index on the stack', RtB(Cm_Pt) + RtL(RtTInt) + RtB(CM_A) + RtSk(1) + RtC32(1) + RtB(CM_A) + RtB(3) + RtL(RtTArr) + RtL(PSAddrStackStart + 1) + RtC32(8) + RtB(CM_A) + RtG(RtTInt) + RtF(RtTArr, 1) + RtB(CM_PO), '8:ErNoError');
  RtAsm('base of no global', RtB(CM_A) + RtG(RtTInt) + RtX(RtNoVar, RtTInt2), '0:erOutOfGlobalVarsRange');
  RtAsm('base of no stack place', RtB(CM_A) + RtG(RtTInt) + RtB(3) + RtL(PSAddrStackStart + 1) + RtL(RtTInt2), '0:erOutOfStackRange');
  RtAsm('base on the stack', RtB(Cm_Pt) + RtL(RtTStat) + RtB(CM_A) + RtB(3) + RtL(PSAddrStackStart + 1) + RtL(RtTInt2) + RtC32(5) + RtB(CM_A) + RtG(RtTInt) + RtB(3) + RtL(PSAddrStackStart + 1) + RtL(RtTInt2) + RtB(CM_PO), '5:ErNoError');
  RtAsm('base through nil pointer', RtB(CM_A) + RtG(RtTInt) + RtX(RtTPtr, RtTInt2), '0:erNullPointerException');
  RtAsm('base through pointer', RtB(cm_sp) + RtG(RtTPtr) + RtG(RtTStat) + RtB(CM_A) + RtX(RtTPtr, RtTInt2) + RtC32(6) + RtB(CM_A) + RtG(RtTInt) + RtF(RtTStat, 0), '6:ErNoError');
  RtAsm('index, no container', RtB(CM_A) + RtG(RtTInt) + RtX(RtTU8, RtTInt2), '0:erInvalidType');
  RtAsm('field index past', RtB(CM_A) + RtG(RtTInt2) + RtC32(5) + RtB(CM_A) + RtG(RtTInt) + RtX(RtTRec, RtTInt2), '0:ErOutOfRange');
  RtAsm('element index past', RtB(CM_A) + RtG(RtTInt2) + RtC32(5) + RtB(CM_A) + RtG(RtTInt) + RtX(RtTArr, RtTInt2), '0:erCustomError');
  RtAsm('static index past', RtB(CM_A) + RtG(RtTInt2) + RtC32(5) + RtB(CM_A) + RtG(RtTInt) + RtX(RtTStat, RtTInt2), '0:erCustomError');
  RtAsmRaw('index cut', RtB(CM_A) + RtG(RtTInt) + RtB(3) + RtL(RtTArr) + 'xyz', '0:ErOutOfRange');
  RtAsm('a nil pointer field by index', RtB(CM_A) + RtG(RtTInt) + RtX(RtTRecP, RtTInt2), '0:erNullPointerException');
  RtAsm('a pointer field by index', RtB(cm_sp) + RtX(RtTRecP, RtTInt2) + RtG(RtTInt2) + RtB(CM_A) + RtX(RtTRecP, RtTInt2) + RtC32(3) + RtB(CM_A) + RtG(RtTInt) + RtG(RtTInt2), '3:ErNoError');
end;

procedure RtOpsCalc;
begin
  RtAsm('end of a try block with no frame', RtB(cm_poexh) + RtB(0), '0:ErOutOfRange');
  RtAsm('end of a first finally with no frame', RtB(cm_poexh) + RtB(1), '0:ErOutOfRange');
  RtAsm('end of an except with no frame', RtB(cm_poexh) + RtB(2), '0:ErOutOfRange');
  RtAsm('end of a second finally with no frame', RtB(cm_poexh) + RtB(3), '0:ErOutOfRange');
  RtAsm('CA add', RtB(CM_A) + RtG(RtTInt) + RtC32(5) + RtB(CM_CA) + RtB(0) + RtG(RtTInt) + RtC32(2), '7:ErNoError');
  RtAsmRaw('CA cut', RtB(CM_CA), '0:ErOutOfRange');
  RtAsmRaw('CA cut after the kind', RtB(CM_CA) + RtB(0), '0:ErOutOfRange');
  RtAsmRaw('CA cut before the source', RtB(CM_CA) + RtB(0) + RtG(RtTInt), '0:ErOutOfRange');
  RtAsm('CA into a constant', RtB(CM_CA) + RtB(0) + RtC32(1) + RtC32(2), '0:erInvalidOpcodeParameter');
  RtAsm('CA into a string constant', RtB(CM_CA) + RtB(0) + RtCT(RtTStr, RtName('ab')) + RtC32(2), '0:erInvalidOpcodeParameter');
  RtAsm('CA from no global', RtB(CM_CA) + RtB(0) + RtG(RtTInt) + RtG(RtNoVar), '0:erOutOfGlobalVarsRange');
  RtAsm('CA of no kind', RtB(CM_CA) + RtB(99) + RtG(RtTInt) + RtC32(1), '0:erInvalidOpcodeParameter');
  RtAsm('CA of no kind on floats', RtB(CM_CA) + RtB(99) + RtG(RtTDbl) + RtG(RtTDbl), '0:erInvalidOpcodeParameter');
  RtAsm('CA refused, constant', RtB(CM_CA) + RtB(0) + RtG(RtTInt) + RtCT(RtTStr, RtName('ab')), '0:erException');
  RtAsm('CA refused, global', RtB(CM_CA) + RtB(0) + RtG(RtTInt) + RtG(RtTStr), '0:erException');
  RtAsm('CA string constant', RtB(CM_CA) + RtB(0) + RtG(RtTStr) + RtCT(RtTStr, RtName('ab')) + RtB(CM_A) + RtG(RtTInt) + RtC32(1), '1:ErNoError');
  RtAsm('CO', RtB(CM_CO) + RtB(5) + RtG(RtTU8) + RtC32(1) + RtC32(1) + RtB(CM_A) + RtG(RtTInt) + RtG(RtTU8), '1:ErNoError');
  RtAsmRaw('CO cut', RtB(CM_CO), '0:ErOutOfRange');
  RtAsmRaw('CO cut after the kind', RtB(CM_CO) + RtB(5), '0:ErOutOfRange');
  RtAsm('CO into a constant', RtB(CM_CO) + RtB(5) + RtC32(1) + RtC32(1) + RtC32(1), '0:erInvalidOpcodeParameter');
  RtAsm('CO into a string constant', RtB(CM_CO) + RtB(5) + RtCT(RtTStr, RtName('ab')) + RtC32(1) + RtC32(1), '0:erInvalidOpcodeParameter');
  RtAsm('CO first of no global', RtB(CM_CO) + RtB(5) + RtG(RtTU8) + RtG(RtNoVar) + RtC32(1), '0:erOutOfGlobalVarsRange');
  RtAsm('CO second of no global', RtB(CM_CO) + RtB(5) + RtG(RtTU8) + RtC32(1) + RtG(RtNoVar), '0:erOutOfGlobalVarsRange');
  RtAsm('CO second of no global, string constant first', RtB(CM_CO) + RtB(5) + RtG(RtTU8) + RtCT(RtTStr, RtName('ab')) + RtG(RtNoVar), '0:erOutOfGlobalVarsRange');
  RtAsm('CO of no kind', RtB(CM_CO) + RtB(99) + RtG(RtTU8) + RtC32(1) + RtC32(1), '0:erInvalidOpcodeParameter');
  RtAsm('CO strings', RtB(CM_CO) + RtB(5) + RtG(RtTU8) + RtCT(RtTStr, RtName('ab')) + RtCT(RtTStr, RtName('ab')) + RtB(CM_A) + RtG(RtTInt) + RtG(RtTU8), '1:ErNoError');
  RtAsm('CO refused', RtB(CM_CO) + RtB(5) + RtG(RtTU8) + RtG(RtTRec) + RtG(RtTInt2), '0:ErTypeMismatch');
  RtAsm('CO in, past the set', RtB(CM_CO) + RtB(6) + RtG(RtTU8) + RtC32(100) + RtG(RtTSet), '0:ErNoError');
  RtAsm('CO in, no set', RtB(CM_CO) + RtB(6) + RtG(RtTU8) + RtC32(1) + RtG(RtTInt2), '0:ErTypeMismatch');
  RtAsm('CO is, no class', RtB(CM_CO) + RtB(7) + RtG(RtTU8) + RtC32(1) + RtC32(1), '0:ErTypeMismatch');
  RtAsm('CO is, type not a number', RtB(CM_CO) + RtB(7) + RtG(RtTU8) + RtG(RtTClass) + RtC32(1), '0:ErTypeMismatch');
  RtAsm('CO is, no such type', RtB(CM_CO) + RtB(7) + RtG(RtTU8) + RtG(RtTClass) + RtCT(RtTU32, RtL(RtNoVar)), '0:ErTypeMismatch');
  RtAsm('CO is, type of no class', RtB(CM_CO) + RtB(7) + RtG(RtTU8) + RtG(RtTClass) + RtCT(RtTU32, RtL(RtTInt)), '0:ErTypeMismatch');
end;

procedure RtOpsStack;
begin
  RtAsmRaw('P cut', RtB(CM_P), '0:ErOutOfRange');
  RtAsm('P of no global', RtB(CM_P) + RtG(RtNoVar), '0:erOutOfGlobalVarsRange');
  RtAsm('P constant', RtB(CM_P) + RtC32(3) + RtB(CM_A) + RtG(RtTInt) + RtSk(1) + RtB(CM_PO), '3:ErNoError');
  RtAsm('P string constant', RtB(CM_P) + RtCT(RtTStr, RtName('ab')) + RtB(CM_PO) + RtB(CM_A) + RtG(RtTInt) + RtC32(1), '1:ErNoError');
  RtAsm('P global', RtB(CM_A) + RtG(RtTInt2) + RtC32(3) + RtB(CM_P) + RtG(RtTInt2) + RtB(CM_A) + RtG(RtTInt) + RtSk(1) + RtB(CM_PO), '3:ErNoError');
  RtAsm('PV of a constant', RtB(CM_PV) + RtC32(3), '0:erInvalidOpcodeParameter');
  RtAsm('PV of no global', RtB(CM_PV) + RtG(RtNoVar), '0:erOutOfGlobalVarsRange');
  RtAsm('PV', RtB(CM_PV) + RtG(RtTInt) + RtB(CM_A) + RtSk(1) + RtC32(3) + RtB(CM_PO), '3:ErNoError');
  RtAsm('PV of a pointer', RtB(cm_sp) + RtG(RtTPtr) + RtG(RtTInt) + RtB(CM_PV) + RtG(RtTPtr) + RtB(CM_A) + RtSk(1) + RtC32(3) + RtB(CM_PO), '3:ErNoError');
  RtAsm('PO of nothing', RtB(CM_PO), '0:erOutOfStackRange');
  RtAsm2('PO of a return address', RtB(Cm_C) + RtL(1), RtB(CM_PO) + RtB(Cm_R), '0:erOutOfStackRange');
  RtAsm('Pt', RtB(Cm_Pt) + RtL(RtTStr) + RtB(CM_PO), '0:ErNoError');
  RtAsm('Pt of no type', RtB(Cm_Pt) + RtL(RtNoVar), '0:erInvalidType');
  RtAsmRaw('Pt cut', RtB(Cm_Pt) + 'xyz', '0:ErOutOfRange');
  RtAsmRaw('C cut', RtB(Cm_C) + 'xyz', '0:ErOutOfRange');
  RtAsm('C of no routine', RtB(Cm_C) + RtL(100), '0:erOutOfProcRange');
  RtAsm('C of a routine that answers False', RtB(Cm_C) + RtL(2), '0:erCouldNotCallProc');
  RtAsm2('C', RtB(Cm_C) + RtL(1) + RtB(CM_CA) + RtB(0) + RtG(RtTInt) + RtC32(1), RtB(CM_A) + RtG(RtTInt) + RtC32(5) + RtB(Cm_R), '6:ErNoError');
  RtAsm2('off the end of a routine', RtB(Cm_C) + RtL(1), RtB(CM_A) + RtG(RtTInt) + RtC32(5), '5:ErOutOfRange');
end;

procedure RtOpsJumps;
const
  COND: array[0..5] of Integer = (RtTU8, RtTS8, RtTU16, RtTS16, RtTU32, RtTInt2);
var
  i: Integer;
  lSet1, lSkip: TbtAnsiString;
begin
  { the code skipped sets the Integer: 9 means no jump }
  lSkip := RtB(CM_A) + RtG(RtTInt) + RtC32(9);
  RtAsm('G forward', RtB(Cm_G) + RtL(Length(lSkip)) + lSkip, '0:ErNoError');
  RtAsm('G nowhere', RtB(Cm_G) + RtL(100000), '0:ErOutOfRange');
  RtAsm('G wrapping back', RtB(Cm_G) + RtL(Cardinal(-5)), '0:ErNoError:#HANG');
  RtAsmRaw('G cut', RtB(Cm_G) + 'xyz', '0:ErOutOfRange');
  RtAsmRaw('CG cut', RtB(Cm_CG) + 'xyz', '0:ErOutOfRange');
  RtAsmRaw('CNG cut', RtB(Cm_CNG) + 'xyz', '0:ErOutOfRange');
  RtAsmRaw('fg cut', RtB(cm_fg) + 'xyz', '0:ErOutOfRange');
  RtAsmRaw('PG cut', RtB(Cm_PG) + 'xyz', '0:ErOutOfRange');
  RtAsmRaw('P2G cut', RtB(Cm_P2G) + 'xyz', '0:ErOutOfRange');
  RtAsmRaw('CG cut before the operand', RtB(Cm_CG) + RtL(0), '0:ErOutOfRange');
  RtAsmRaw('CNG cut before the operand', RtB(Cm_CNG) + RtL(0), '0:ErOutOfRange');
  RtAsm('CG of no global', RtB(Cm_CG) + RtL(0) + RtG(RtNoVar), '0:erOutOfGlobalVarsRange');
  RtAsm('CNG of no global', RtB(Cm_CNG) + RtL(0) + RtG(RtNoVar), '0:erOutOfGlobalVarsRange');
  RtAsm('CG of a string', RtB(Cm_CG) + RtL(0) + RtG(RtTStr), '0:erInvalidType');
  RtAsm('CNG of a string', RtB(Cm_CNG) + RtL(0) + RtG(RtTStr), '0:erInvalidType');
  RtAsm('CG of a string constant', RtB(Cm_CG) + RtL(0) + RtCT(RtTStr, RtName('ab')), '0:erInvalidType');
  RtAsm('CNG of a string constant', RtB(Cm_CNG) + RtL(0) + RtCT(RtTStr, RtName('ab')), '0:erInvalidType');
  RtAsm('CG of a true constant', RtB(Cm_CG) + RtL(Length(lSkip)) + RtC32(1) + lSkip, '0:ErNoError');
  RtAsm('CG of a false constant', RtB(Cm_CG) + RtL(Length(lSkip)) + RtC32(0) + lSkip, '9:ErNoError');
  RtAsm('CNG of a true constant', RtB(Cm_CNG) + RtL(Length(lSkip)) + RtC32(1) + lSkip, '9:ErNoError');
  RtAsm('CNG of a false constant', RtB(Cm_CNG) + RtL(Length(lSkip)) + RtC32(0) + lSkip, '0:ErNoError');
  RtAsm('sf of no global', RtB(cm_sf) + RtG(RtNoVar) + RtB(0), '0:erOutOfGlobalVarsRange');
  RtAsmRaw('sf cut', RtB(cm_sf) + RtG(RtTU8), '0:ErOutOfRange');
  RtAsmRaw('sf cut, constant', RtB(cm_sf) + RtC32(1), '0:ErOutOfRange');
  RtAsm('sf of a string', RtB(cm_sf) + RtG(RtTStr) + RtB(0), '0:erInvalidType');
  RtAsm('sf of a string constant', RtB(cm_sf) + RtCT(RtTStr, RtName('ab')) + RtB(0), '0:erInvalidType');
  RtAsm('sf of a constant', RtB(cm_sf) + RtC32(1) + RtB(0) + RtB(cm_fg) + RtL(Length(lSkip)) + lSkip, '0:ErNoError');
  for i := 0 to High(COND) do
  begin
    lSet1 := RtB(CM_A) + RtG(COND[i]) + RtC32(1);
    RtAsm('CG jumps on type ' + IntToStr(COND[i]), lSet1 + RtB(Cm_CG) + RtL(Length(lSkip)) + RtG(COND[i]) + lSkip, '0:ErNoError');
    RtAsm('CG goes on on type ' + IntToStr(COND[i]), RtB(Cm_CG) + RtL(Length(lSkip)) + RtG(COND[i]) + lSkip, '9:ErNoError');
    RtAsm('CNG jumps on type ' + IntToStr(COND[i]), RtB(Cm_CNG) + RtL(Length(lSkip)) + RtG(COND[i]) + lSkip, '0:ErNoError');
    RtAsm('CNG goes on on type ' + IntToStr(COND[i]), lSet1 + RtB(Cm_CNG) + RtL(Length(lSkip)) + RtG(COND[i]) + lSkip, '9:ErNoError');
    RtAsm('fg jumps on type ' + IntToStr(COND[i]), lSet1 + RtB(cm_sf) + RtG(COND[i]) + RtB(0) + RtB(cm_fg) + RtL(Length(lSkip)) + lSkip, '0:ErNoError');
    RtAsm('fg goes on on type ' + IntToStr(COND[i]), RtB(cm_sf) + RtG(COND[i]) + RtB(0) + RtB(cm_fg) + RtL(Length(lSkip)) + lSkip, '9:ErNoError');
    RtAsm('fg not jumps on type ' + IntToStr(COND[i]), RtB(cm_sf) + RtG(COND[i]) + RtB(1) + RtB(cm_fg) + RtL(Length(lSkip)) + lSkip, '0:ErNoError');
    RtAsm('fg not goes on on type ' + IntToStr(COND[i]), lSet1 + RtB(cm_sf) + RtG(COND[i]) + RtB(1) + RtB(cm_fg) + RtL(Length(lSkip)) + lSkip, '9:ErNoError');
  end;
  { PG, P2G }
  RtAsm('PG of nothing', RtB(Cm_PG) + RtL(0), '0:erOutOfStackRange');
  RtAsm2('PG of a return address', RtB(Cm_C) + RtL(1), RtB(Cm_PG) + RtL(0) + RtB(Cm_R), '0:erOutOfStackRange');
  RtAsm('PG', RtB(Cm_Pt) + RtL(RtTInt) + RtB(Cm_PG) + RtL(Length(lSkip)) + lSkip, '0:ErNoError');
  RtAsm('P2G of nothing', RtB(Cm_P2G) + RtL(0), '0:erOutOfStackRange');
  RtAsm('P2G of one', RtB(Cm_Pt) + RtL(RtTInt) + RtB(Cm_P2G) + RtL(0), '0:erOutOfStackRange');
  RtAsm2('P2G of a return address', RtB(Cm_Pt) + RtL(RtTInt) + RtB(Cm_C) + RtL(1), RtB(Cm_Pt) + RtL(RtTInt) + RtB(Cm_P2G) + RtL(0), '0:erOutOfStackRange');
  RtAsm2('P2G of a return address on top', RtB(Cm_Pt) + RtL(RtTInt) + RtB(Cm_Pt) + RtL(RtTInt) + RtB(Cm_C) + RtL(1), RtB(Cm_P2G) + RtL(0), '0:erOutOfStackRange');
  RtAsm('P2G', RtB(Cm_Pt) + RtL(RtTInt) + RtB(Cm_Pt) + RtL(RtTStr) + RtB(Cm_P2G) + RtL(Length(lSkip)) + lSkip, '0:ErNoError');
end;

procedure RtOpsUnary;
const
  INTS: array[0..7] of Integer = (RtTU8, RtTS8, RtTU16, RtTS16, RtTU32, RtTInt2, RtTS64, RtTU64);
  NAMES: array[0..7] of string = ('U8', 'S8', 'U16', 'S16', 'U32', 'S32', 'S64', 'U64');
  NOTS: array[0..7] of string = ('250', '-6', '65530', '-6', '4294967290', '-6', '-6', '18446744073709551610');
  MINUS: array[0..7] of string = ('251', '-5', '65531', '-5', '4294967291', '-5', '-5', '18446744073709551611');
var
  i: Integer;
  lSet: TbtAnsiString;
begin
  for i := 0 to High(INTS) do
  begin
    lSet := RtB(CM_A) + RtG(INTS[i]) + RtC32(5);
    RtAsmS('in of ' + NAMES[i], INTS[i], lSet + RtB(cm_in) + RtG(INTS[i]), NOTS[i] + ':ErNoError');
    RtAsmS('vm of ' + NAMES[i], INTS[i], lSet + RtB(cm_vm) + RtG(INTS[i]), MINUS[i] + ':ErNoError');
    RtAsmS('bn of ' + NAMES[i] + ' 5', INTS[i], lSet + RtB(cm_bn) + RtG(INTS[i]), '0:ErNoError');
    RtAsmS('bn of ' + NAMES[i] + ' 0', INTS[i], RtB(cm_bn) + RtG(INTS[i]), '1:ErNoError');
    RtAsmS('inc of ' + NAMES[i], INTS[i], lSet + RtB(cm_inc) + RtG(INTS[i]), '6:ErNoError');
    RtAsmS('dec of ' + NAMES[i], INTS[i], lSet + RtB(cm_dec) + RtG(INTS[i]), '4:ErNoError');
  end;
  RtAsmS('in of a Variant', RtTVar, RtB(CM_A) + RtG(RtTVar) + RtC32(5) + RtB(cm_in) + RtG(RtTVar), '-6:ErNoError');
  RtAsmS('vm of a Variant', RtTVar, RtB(CM_A) + RtG(RtTVar) + RtC32(5) + RtB(cm_vm) + RtG(RtTVar), '-5:ErNoError');
  RtAsmS('bn of a Variant', RtTVar, RtB(CM_A) + RtG(RtTVar) + RtC32(5) + RtB(cm_bn) + RtG(RtTVar), 'False:ErNoError');
  RtAsmS('inc of a Variant', RtTVar, RtB(CM_A) + RtG(RtTVar) + RtC32(5) + RtB(cm_inc) + RtG(RtTVar), '6:ErNoError');
  RtAsmS('dec of a Variant', RtTVar, RtB(CM_A) + RtG(RtTVar) + RtC32(5) + RtB(cm_dec) + RtG(RtTVar), '4:ErNoError');
  RtAsmS('in of a Variant string', RtTVar, RtB(CM_A) + RtG(RtTVar) + RtCT(RtTStr, RtName('x')) + RtB(cm_in) + RtG(RtTVar), 'x:ErTypeMismatch');
  RtAsmS('vm of a Variant string', RtTVar, RtB(CM_A) + RtG(RtTVar) + RtCT(RtTStr, RtName('x')) + RtB(cm_vm) + RtG(RtTVar), 'x:ErTypeMismatch');
  RtAsmS('bn of a Variant string', RtTVar, RtB(CM_A) + RtG(RtTVar) + RtCT(RtTStr, RtName('x')) + RtB(cm_bn) + RtG(RtTVar), 'x:ErTypeMismatch');
  RtAsmS('vm of a Double', RtTDbl, RtB(CM_A) + RtG(RtTDbl) + RtC32(5) + RtB(cm_vm) + RtG(RtTDbl), '-5:ErNoError');
  RtAsmS('vm of a Single', RtTSgl, RtB(CM_A) + RtG(RtTSgl) + RtC32(5) + RtB(cm_vm) + RtG(RtTSgl), '-5:ErNoError');
  RtAsmS('vm of an Extended', RtTExt, RtB(CM_A) + RtG(RtTExt) + RtC32(5) + RtB(cm_vm) + RtG(RtTExt), '-5:ErNoError');
  RtAsmS('vm of a Currency', RtTCur, RtB(CM_A) + RtG(RtTCur) + RtC32(5) + RtB(cm_vm) + RtG(RtTCur), '-5:ErNoError');
  RtAsm('in of a string', RtB(cm_in) + RtG(RtTStr), '0:ErTypeMismatch');
  RtAsm('vm of a string', RtB(cm_vm) + RtG(RtTStr), '0:ErTypeMismatch');
  RtAsm('bn of a string', RtB(cm_bn) + RtG(RtTStr), '0:ErTypeMismatch');
  RtAsm('in of a Double', RtB(cm_in) + RtG(RtTDbl), '0:ErTypeMismatch');
  RtAsm('bn of a Double', RtB(cm_bn) + RtG(RtTDbl), '0:ErTypeMismatch');
  RtAsm('inc of a string', RtB(cm_inc) + RtG(RtTStr), '0:ErTypeMismatch');
  RtAsm('dec of a string', RtB(cm_dec) + RtG(RtTStr), '0:ErTypeMismatch');
  RtAsm('in of a constant', RtB(cm_in) + RtC32(5), '0:ErNoError');
  RtAsm('vm of a constant', RtB(cm_vm) + RtC32(5), '0:ErNoError');
  RtAsm('bn of a constant', RtB(cm_bn) + RtC32(5), '0:ErNoError');
  RtAsm('inc of a constant', RtB(cm_inc) + RtC32(5), '0:erInvalidOpcodeParameter');
  RtAsm('dec of a constant', RtB(cm_dec) + RtC32(5), '0:erInvalidOpcodeParameter');
  RtAsm('in of no global', RtB(cm_in) + RtG(RtNoVar), '0:erOutOfGlobalVarsRange');
  RtAsm('vm of no global', RtB(cm_vm) + RtG(RtNoVar), '0:erOutOfGlobalVarsRange');
  RtAsm('bn of no global', RtB(cm_bn) + RtG(RtNoVar), '0:erOutOfGlobalVarsRange');
  RtAsm('inc of no global', RtB(cm_inc) + RtG(RtNoVar), '0:erOutOfGlobalVarsRange');
  RtAsm('dec of no global', RtB(cm_dec) + RtG(RtNoVar), '0:erOutOfGlobalVarsRange');
end;

procedure RtOpsPointers;
begin
  { cm_sp }
  RtAsm('sp of no global', RtB(cm_sp) + RtG(RtNoVar) + RtG(RtTInt), '0:erOutOfGlobalVarsRange');
  RtAsm('sp into a constant', RtB(cm_sp) + RtC32(1) + RtG(RtTInt), '0:erInvalidOpcodeParameter');
  RtAsm('sp into no pointer', RtB(cm_sp) + RtG(RtTInt) + RtG(RtTInt2), '0:erInvalidOpcodeParameter');
  RtAsm('sp from no global', RtB(cm_sp) + RtG(RtTPtr) + RtG(RtNoVar), '0:erOutOfGlobalVarsRange');
  RtAsm('sp from a constant', RtB(cm_sp) + RtG(RtTPtr) + RtC32(1), '0:erInvalidOpcodeParameter');
  RtAsm('sp from a pointer', RtB(cm_sp) + RtG(RtTPtr) + RtG(RtTInt) + RtB(Cm_Pt) + RtL(RtTPtr) + RtB(cm_sp) + RtSk(1) + RtG(RtTPtr) + RtB(CM_A) + RtSk(1) + RtC32(5) + RtB(CM_PO), '5:ErNoError');
  { cm_spc }
  RtAsm('spc of no global', RtB(cm_spc) + RtG(RtNoVar) + RtG(RtTInt), '0:erOutOfGlobalVarsRange');
  RtAsm('spc into a constant', RtB(cm_spc) + RtC32(1) + RtG(RtTInt), '0:erInvalidOpcodeParameter');
  RtAsm('spc into no pointer', RtB(cm_spc) + RtG(RtTInt) + RtG(RtTInt2), '0:erInvalidOpcodeParameter');
  RtAsm('spc from no global', RtB(cm_spc) + RtG(RtTPtr) + RtG(RtNoVar), '0:erOutOfGlobalVarsRange');
  RtAsm('spc copies', RtB(CM_A) + RtG(RtTInt2) + RtC32(5) + RtB(cm_spc) + RtG(RtTPtr) + RtG(RtTInt2) + RtB(CM_A) + RtG(RtTInt2) + RtC32(6) + RtB(CM_A) + RtG(RtTInt) + RtG(RtTPtr), '5:ErNoError');
  RtAsm('spc a constant', RtB(cm_spc) + RtG(RtTPtr) + RtC32(7) + RtB(CM_A) + RtG(RtTInt) + RtG(RtTPtr), '7:ErNoError');
  RtAsm('spc a string constant', RtB(cm_spc) + RtG(RtTPtr) + RtCT(RtTStr, RtName('a')) + RtB(CM_A) + RtG(RtTInt) + RtC32(7), '7:ErNoError');
  RtAsm('spc twice', RtB(cm_spc) + RtG(RtTPtr) + RtC32(7) + RtB(cm_spc) + RtG(RtTPtr) + RtC32(8) + RtB(CM_A) + RtG(RtTInt) + RtG(RtTPtr), '8:ErNoError');
  RtAsm('spc of a nil pointer', RtB(Cm_Pt) + RtL(RtTPtr) + RtB(cm_spc) + RtG(RtTPtr) + RtSk(1) + RtB(CM_PO) + RtB(CM_A) + RtG(RtTInt) + RtG(RtTPtr), '0:erNullPointerException');
  RtAsm('spc of a pointer', RtB(CM_A) + RtG(RtTInt2) + RtC32(5) + RtB(Cm_Pt) + RtL(RtTPtr) + RtB(cm_sp) + RtSk(1) + RtG(RtTInt2) + RtB(cm_spc) + RtG(RtTPtr) + RtSk(1) + RtB(CM_PO) + RtB(CM_A) + RtG(RtTInt) + RtG(RtTPtr), '5:ErNoError');
  RtAsm('spc of an owned pointer', RtB(Cm_Pt) + RtL(RtTPtr) + RtB(cm_spc) + RtSk(1) + RtC32(5) + RtB(cm_spc) + RtG(RtTPtr) + RtSk(1) + RtB(CM_PO) + RtB(CM_A) + RtG(RtTInt) + RtG(RtTPtr), '5:ErNoError');
  { Cm_cv }
  RtAsm('cv of no global', RtB(Cm_cv) + RtG(RtNoVar), '0:erOutOfGlobalVarsRange');
  RtAsm('cv of an Integer', RtB(Cm_cv) + RtG(RtTInt2), '0:ErTypeMismatch');
  RtAsm('cv of a constant Integer', RtB(Cm_cv) + RtC32(1), '0:ErTypeMismatch');
  RtAsm('cv of nil', RtB(Cm_cv) + RtG(RtTProc), '0:erNullPointerException');
  RtAsm('cv of a constant nil', RtB(Cm_cv) + RtCT(RtTProc, RtL(0)), '0:erNullPointerException');
  RtAsm('cv of no routine', RtB(Cm_cv) + RtCT(RtTProc, RtL(100)), '0:erOutOfProcRange');
  RtAsm2('cv', RtB(Cm_cv) + RtCT(RtTProc, RtL(1)), RtB(CM_A) + RtG(RtTInt) + RtC32(5) + RtB(Cm_R), '5:ErNoError');
  RtAsm2('cv of a variable', RtB(CM_A) + RtG(RtTProc) + RtCT(RtTProc, RtL(1)) + RtB(Cm_cv) + RtG(RtTProc), RtB(CM_A) + RtG(RtTInt) + RtC32(5) + RtB(Cm_R), '5:ErNoError');
  RtAsm('cv of a routine that answers False', RtB(Cm_cv) + RtCT(RtTProc, RtL(2)), '0:erCouldNotCallProc');
end;

procedure RtOpsFrames;
var
  lBody: TbtAnsiString;
begin
  RtAsmRaw('puexh cut', RtB(cm_puexh) + 'xyz', '0:ErOutOfRange');
  RtAsmRaw('puexh cut second', RtB(cm_puexh) + RtL(InvalidVal) + 'xyz', '0:ErOutOfRange');
  RtAsmRaw('puexh cut third', RtB(cm_puexh) + RtL(InvalidVal) + RtL(InvalidVal) + 'xyz', '0:ErOutOfRange');
  RtAsmRaw('puexh cut fourth', RtB(cm_puexh) + RtL(InvalidVal) + RtL(InvalidVal) + RtL(InvalidVal) + 'xyz', '0:ErOutOfRange');
  RtAsm('puexh finally past the end', RtB(cm_puexh) + RtL(100) + RtL(InvalidVal) + RtL(InvalidVal) + RtL(InvalidVal), '0:ErOutOfRange');
  RtAsm('puexh except past the end', RtB(cm_puexh) + RtL(InvalidVal) + RtL(100) + RtL(InvalidVal) + RtL(InvalidVal), '0:ErOutOfRange');
  RtAsm('puexh finally 2 past the end', RtB(cm_puexh) + RtL(InvalidVal) + RtL(InvalidVal) + RtL(100) + RtL(InvalidVal), '0:ErOutOfRange');
  RtAsm('puexh end past the end', RtB(cm_puexh) + RtL(InvalidVal) + RtL(InvalidVal) + RtL(InvalidVal) + RtL(100), '0:ErOutOfRange');
  RtAsmRaw('poexh cut', RtB(cm_poexh), '0:ErOutOfRange');
  RtAsm('poexh 0 no frame', RtB(cm_poexh) + RtB(0), '0:ErOutOfRange');
  RtAsm('poexh 1 no frame', RtB(cm_poexh) + RtB(1), '0:ErOutOfRange');
  RtAsm('poexh 2 no frame', RtB(cm_poexh) + RtB(2), '0:ErOutOfRange');
  RtAsm('poexh 3 no frame', RtB(cm_poexh) + RtB(3), '0:ErOutOfRange');
  RtAsm('poexh 4 no frame', RtB(cm_poexh) + RtB(4), '0:ErOutOfRange');
  RtAsm('poexh of no kind', RtB(cm_poexh) + RtB(9) + RtB(CM_A) + RtG(RtTInt) + RtC32(5), '5:ErNoError');
  { a frame that has nothing to run: each way out takes it }
  lBody := RtB(cm_puexh) + RtL(InvalidVal) + RtL(InvalidVal) + RtL(InvalidVal) + RtL(2);
  RtAsm('poexh 0 of an empty frame', lBody + RtB(cm_poexh) + RtB(0) + RtB(CM_A) + RtG(RtTInt) + RtC32(5), '5:ErNoError');
  RtAsm('poexh 1 of an empty frame', lBody + RtB(cm_poexh) + RtB(1) + RtB(CM_A) + RtG(RtTInt) + RtC32(5), '5:ErNoError');
  RtAsm('poexh 2 of an empty frame', lBody + RtB(cm_poexh) + RtB(2) + RtB(CM_A) + RtG(RtTInt) + RtC32(5), '5:ErNoError');
  RtAsm('poexh 3 of an empty frame', lBody + RtB(cm_poexh) + RtB(3) + RtB(CM_A) + RtG(RtTInt) + RtC32(5), '5:ErNoError');
  RtAsm('poexh 4 of an empty frame', lBody + RtB(cm_poexh) + RtB(4) + RtB(CM_A) + RtG(RtTInt) + RtC32(5), '5:ErNoError');
end;

procedure Sec_rtload;
begin
  Section('rtload');
  RtLoadHeader;
  RtLoadTypes;
  RtLoadAttributes;
  RtLoadProcs;
  RtLoadVars;
  P('refused, loaded, refused', RtGoodImageRun, 'erInvalidHeader,ok,ran,erInvalidHeader,not run,0');
  P('a named variable behind an unnamed', RtExportOrderRun, 'ok,1,2,11,12,T');
  P('main routine imported', RtMainExternalRun, 'ok,F,erNoMainProc,T');
  P('no main routine', RtMainNoneRun, 'ok,F,ErNoError,T');
  GRtSrc := RtRichScript1;
  P('each length of a script 1', RtCutRun, '0,0,0,T,T,0');
  GRtSrc := RtRichScript2;
  P('each length of a script 2', RtCutRun, '0,0,0,T,T,0');
  GRtSrc := RtRichScript3;
  P('each length of a script 3', RtCutRun, '0,0,0,T,T,0');
  P('each length of a table of every kind', RtCutImageRun, 'T,0');

  Section('rtasm');
  RtOpsAssign;
  RtOpsConstants;
  RtOpsOperands;
  RtOpsCalc;
  RtOpsStack;
  RtOpsJumps;
  RtOpsUnary;
  RtOpsPointers;
  RtOpsFrames;
  RtOpsHandFrames;
  RtOpsCaught;
  RtOpsPointerCopies;
  RtOpsBuiltins;
end;
