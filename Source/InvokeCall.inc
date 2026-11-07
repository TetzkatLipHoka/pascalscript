type
  ptbtChar = ^tbtchar;
  ptbtAnsiChar = ^tbtAnsiChar;
  PtbtPChar = ^tbtPChar;
  ptbtWideChar = ^tbtwidechar;
  ptbtString = ^TbtString;
  ptbtWideString = ^tbtwidestring;
  ptbtUnicodeString = ^tbtunicodestring;
  PIInterface = ^IInterface;

type
  TOpenArrayData = record
    //Storage for typed open arrays - each can hold multiple contiguous arrays (one per open array parameter of that type)
    DataU8: TArray<TArray<Byte>>;
    DataU16: TArray<TArray<Word>>;
    DataU32: TArray<TArray<Cardinal>>;
    DataSingle: TArray<TArray<Single>>;
    DataDouble: TArray<TArray<Double>>;
    DataExtended: TArray<TArray<Extended>>;
    DataString: TArray<TArray<tbtString>>;
    DataAnsiString: TArray<TArray<tbtAnsiString>>;
    DataPointer: TArray<TArray<Pointer>>;
    DataPChar: TArray<TArray<tbtPChar>>;
    DataPAnsiChar: TArray<TArray<PAnsiChar>>;
    DataPWideChar: TArray<TArray<PWideChar>>;
    DataVariant: TArray<TArray<Variant>>;
    {$IFNDEF PS_NOINT64}
    DataS64: TArray<TArray<Int64>>;
    {$ENDIF}
    {$IFNDEF PS_NOUINT64}
    DataU64: TArray<TArray<UInt64>>;
    {$ENDIF}
    DataChar: TArray<TArray<tbtChar>>;
    DataAnsiChar: TArray<TArray<tbtAnsiChar>>;
    {$IFNDEF PS_NOWIDESTRING}
    DataWideString: TArray<TArray<tbtWideString>>;
    DataWideChar: TArray<TArray<tbtWideChar>>;
    DataUnicodeString: TArray<TArray<tbtUnicodeString>>;
    {$ENDIF}
    DataCurrency: TArray<TArray<Currency>>;
    DataClass: TArray<TArray<TObject>>;
    DataInterface: TArray<TArray<IInterface>>;
    //Zero-padded copies of sets Delphi keeps wider than PS does
    DataSet: TArray<TArray<Byte>>;
    //A method passed by reference, Win64
    DataMethod: TArray<TArray<TMethod>>;
    //The array of const buffers of this call, made by CreateOpenArray
    ConstArrays: TPSList;
  end;
  POpenArrayData = ^TOpenArrayData;

type
  TPSAnyMethod = procedure of object;
  { The result ABI of a set above 4 bytes on Windows: it comes back as a record of its size.
    The callee writes its own size through the pointer, and through 10 Seattle
    System.Rtti knows no set above 4 bytes ("big sets have no typeinfo") }
  TPSSetResultInReg = record Bytes: array[0..7] of Byte; end;
  TPSSetResultByPtr = record Bytes: array[0..31] of Byte; end;

//PS sizes a set as ceil(members / 8) bytes, the compiler rounds some of these up:
//3 to 4 bytes, and on Win64 5..7 to 8. Asking it needs no RTTI for the set type
function NativeSetSize(APSByteSize: Integer): Integer;
type
  TSet3 = set of 0..23;
  TSet5 = set of 0..39;
  TSet6 = set of 0..47;
  TSet7 = set of 0..55;
begin
  case APSByteSize of
    3: Result := SizeOf(TSet3);
    5: Result := SizeOf(TSet5);
    6: Result := SizeOf(TSet6);
    7: Result := SizeOf(TSet7);
  else
    Result := APSByteSize;
  end;
end;

{$IF not defined(FPC) and not defined(MSWINDOWS)}
//Outside Windows the ABI of a set result differs from a record's: System.Rtti
//needs the type itself, found by name
function FindNativeSetType(const AExportName: string): PTypeInfo;
var
  ctx: TRttiContext;
  RttiType: TRttiType;
begin
  Result := nil;
  for RttiType in ctx.GetTypes do
    if (RttiType.TypeKind = tkSet) and RttiType.Name.ToUpper.EndsWith(AExportName) then
      Exit(RttiType.Handle);
end;
{$IFEND}

{$IFDEF DELPHI_ATHENS_UP}{$DEFINE DELPHI_SMALL_MANAGED_BORROW}{$ENDIF} //as in x86.inc

{$IF defined(MSWINDOWS) and not defined(FPC)}
//A zeroed buffer that lives as long as the call
function NewCallBuffer(aOpenArrayData: POpenArrayData; aLen: Integer): Pointer;
begin
  aOpenArrayData^.DataU8 := aOpenArrayData^.DataU8 + [nil];
  SetLength(aOpenArrayData^.DataU8[High(aOpenArrayData^.DataU8)], aLen);
  FillChar(aOpenArrayData^.DataU8[High(aOpenArrayData^.DataU8)][0], aLen, 0);
  Result := @aOpenArrayData^.DataU8[High(aOpenArrayData^.DataU8)][0];
end;

{ System.Rtti goes by the kind and the size in a type's information to pass a record or static array or to take one
  as a result, and that is all that is known here: an information of those two will do. It names no managed field:
  the bytes are passed, not owned }
function AggregateInfo(aOpenArrayData: POpenArrayData; aSize: Integer; aIsArray: Boolean): PTypeInfo;
const
  cByte: PTypeInfo = nil;
var
  lData: PTypeData;
begin
  Result := NewCallBuffer(aOpenArrayData, SizeOf(TTypeInfo) + SizeOf(TTypeData));
  lData := GetTypeData(Result);
  if aIsArray then
  begin
    Result^.Kind := tkArray;
    if cByte = nil then
      PPointer(@cByte)^ := TypeInfo(Byte);
    lData^.ArrayData.Size := aSize;
    lData^.ArrayData.ElCount := aSize;
    lData^.ArrayData.ElType := @cByte;
  end else
  begin
    Result^.Kind := tkRecord;
    lData^.RecSize := aSize;
  end;
end;
{$IFEND}

{ A record or a static array by value }
procedure AddAggregate(aValue: PPSVariantIFC; var aValues: TArray<TValue>; aOpenArrayData: POpenArrayData; aCallingConv: TPSCallingConvention);
{$IF defined(MSWINDOWS) and not defined(FPC)}
var
  lSize: Integer;
  lByValue, lIsArray, lManaged: Boolean;
  lSrc: Pointer;
  lValue: TValue;
begin
  lSize := aValue^.aType.RealSize;
  lIsArray := aValue^.aType.BaseType = btStaticArray;
  lManaged := IsManagedType(aValue^.aType);
  //as x86.inc and x64.inc, which say why
  {$IFDEF CPUX86}
  lByValue := (lSize <= 4) or
    (not lIsArray and not lManaged and (aCallingConv in [cdCdecl, cdStdCall, cdSafeCall]));
  {$ELSE}
  lByValue := (lSize in [1, 2, 4]) or ((lSize = 8) and (aCallingConv in [cdCdecl, cdStdCall, cdSafeCall]))
    {$IFNDEF DELPHI_RIO_UP} or (lSize = 8) {$ENDIF};
  {$ENDIF}
  if not lByValue then
  begin
    aValues := aValues + [TValue.From<Pointer>(aValue^.dta)];
    Exit;
  end;
  lSrc := aValue^.dta;
  {$IF defined(CPUX86) and not defined(DELPHI_SMALL_MANAGED_BORROW)}
  //a reference counted copy, which the callee finalizes
  if lManaged and (aCallingConv in [cdCdecl, cdStdCall, cdSafeCall]) then
  begin
    lSrc := NewCallBuffer(aOpenArrayData, lSize);
    CopyArrayContents(lSrc, aValue^.dta, 1, aValue^.aType);
  end;
  {$IFEND}
  TValue.Make(lSrc, AggregateInfo(aOpenArrayData, lSize, lIsArray), lValue);
  aValues := aValues + [lValue];
end;
{$ELSE}
begin
  aValues := aValues + [TValue.From<Pointer>(aValue^.dta)];
end;
{$IFEND}

function PSVariantIFCToTValue(aValue: PPSVariantIFC; var aValues: TArray<TValue>; aOpenArrayData: POpenArrayData; aSelf: TPSExec; aCallingConv: TPSCallingConvention): Boolean;
//aOpenArrayData is just used to keep references alive when this function exits
var
  l_high: Integer;
  i: Integer;
  constArray: POpenArray;
  method: TMethod;
  ctx: TRttiContext;
  methodValue: TValue;
  rttiType: TRttiType;
  elemIFC: TPSVariantIFC;
  setSize, nativeSize: Integer;
  setU32: Cardinal;
  setU64: UInt64;
begin
  Result := Assigned(aValue^.aType) and (IPointer(aValue^.aType) > $FFFF);
  if Result then
    case aValue^.aType.BaseType of
      //1,2
      btU8, btS8:                        aValues := aValues + [TValue.From<Byte>(PByte(aValue^.dta)^)];
      //3,4
      btU16, BtS16:                      aValues := aValues + [TValue.From<Word>(PWord(aValue^.dta)^)];
      //5,6
      btU32, btS32:                      aValues := aValues + [TValue.From<Cardinal>(PCardinal(aValue^.dta)^)];
      //7
      btSingle:                          aValues := aValues + [TValue.From<Single>(PSingle(aValue^.dta)^)];
      //8
      btDouble:                          aValues := aValues + [TValue.From<Double>(PDouble(aValue^.dta)^)];
      //9
      btExtended:                        aValues := aValues + [TValue.From<Extended>(PExtended(aValue^.dta)^)];
      //10
      btString:                          aValues := aValues + [TValue.From<TbtString>(pTbtString(aValue^.dta)^)];
      //32
      btAnsiString:                     aValues := aValues + [TValue.From<AnsiString>(PAnsiString(aValue^.dta)^)];
      //31
      btAnsiChar:                       aValues := aValues + [TValue.From<AnsiChar>(PAnsiChar(aValue^.dta)^)];
      //33 - nil is passed as pointer to #0, matching the asm paths
      btPAnsiChar:                      if Pointer(aValue^.dta^) = nil
                                        then aValues := aValues + [TValue.From<PAnsiChar>(PAnsiChar(''))]
                                        else aValues := aValues + [TValue.From<PAnsiChar>(PPAnsiChar(aValue^.dta)^)];
      //11
      btRecord:                          AddAggregate(aValue, aValues, aOpenArrayData, aCallingConv);
      //12
      btArray:
        begin
           if Copy(aValue^.aType.ExportName, 1, 10) = '!OPENARRAY' then begin
             l_high := PSDynArrayGetLength(Pointer(aValue^.Dta^), aValue^.aType) - 1;
             //For array of const (BaseType = btPointer), we must build a TVarRec/TValueArrayToArrayOfConst array.
             //For other arrays, we must build a contiguous array of the actual element type, taking special care of 'array of variant'.
             //For all arrays we should provide TWO params: first is pointer to array, and second array length - 1 (high)
             if l_high < 0 then begin
               aValues := aValues + [TValue.From<Pointer>(nil)];
               aValues := aValues + [TValue.From<NativeInt>(l_high)];
             end else case TPSTypeRec_Array(aValue^.aType).ArrayType.BaseType of
               btU8, btS8: begin
                 aOpenArrayData^.DataU8 := aOpenArrayData^.DataU8 + [[]];
                 SetLength(aOpenArrayData^.DataU8[High(aOpenArrayData^.DataU8)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataU8[High(aOpenArrayData^.DataU8)][i] := PByte(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataU8[High(aOpenArrayData^.DataU8)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btU16, btS16: begin
                 aOpenArrayData^.DataU16 := aOpenArrayData^.DataU16 + [[]];
                 SetLength(aOpenArrayData^.DataU16[High(aOpenArrayData^.DataU16)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataU16[High(aOpenArrayData^.DataU16)][i] := PWord(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataU16[High(aOpenArrayData^.DataU16)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btU32, btS32: begin
                 aOpenArrayData^.DataU32 := aOpenArrayData^.DataU32 + [[]];
                 SetLength(aOpenArrayData^.DataU32[High(aOpenArrayData^.DataU32)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataU32[High(aOpenArrayData^.DataU32)][i] := PCardinal(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataU32[High(aOpenArrayData^.DataU32)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btSingle: begin
                 aOpenArrayData^.DataSingle := aOpenArrayData^.DataSingle + [[]];
                 SetLength(aOpenArrayData^.DataSingle[High(aOpenArrayData^.DataSingle)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataSingle[High(aOpenArrayData^.DataSingle)][i] := PSingle(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataSingle[High(aOpenArrayData^.DataSingle)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btDouble: begin
                 aOpenArrayData^.DataDouble := aOpenArrayData^.DataDouble + [[]];
                 SetLength(aOpenArrayData^.DataDouble[High(aOpenArrayData^.DataDouble)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataDouble[High(aOpenArrayData^.DataDouble)][i] := PDouble(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataDouble[High(aOpenArrayData^.DataDouble)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btExtended: begin
                 aOpenArrayData^.DataExtended := aOpenArrayData^.DataExtended + [[]];
                 SetLength(aOpenArrayData^.DataExtended[High(aOpenArrayData^.DataExtended)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataExtended[High(aOpenArrayData^.DataExtended)][i] := PExtended(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataExtended[High(aOpenArrayData^.DataExtended)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btString: begin
                 aOpenArrayData^.DataString := aOpenArrayData^.DataString + [[]];
                 SetLength(aOpenArrayData^.DataString[High(aOpenArrayData^.DataString)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataString[High(aOpenArrayData^.DataString)][i] := ptbtString(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataString[High(aOpenArrayData^.DataString)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btAnsiString: begin
                 aOpenArrayData^.DataAnsiString := aOpenArrayData^.DataAnsiString + [[]];
                 SetLength(aOpenArrayData^.DataAnsiString[High(aOpenArrayData^.DataAnsiString)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataAnsiString[High(aOpenArrayData^.DataAnsiString)][i] := tbtAnsiString(elemIFC.Dta^);
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataAnsiString[High(aOpenArrayData^.DataAnsiString)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btPChar: begin
                 aOpenArrayData^.DataPChar := aOpenArrayData^.DataPChar + [[]];
                 SetLength(aOpenArrayData^.DataPChar[High(aOpenArrayData^.DataPChar)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataPChar[High(aOpenArrayData^.DataPChar)][i] := PtbtPChar(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataPChar[High(aOpenArrayData^.DataPChar)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btPAnsiChar: begin
                 aOpenArrayData^.DataPAnsiChar := aOpenArrayData^.DataPAnsiChar + [[]];
                 SetLength(aOpenArrayData^.DataPAnsiChar[High(aOpenArrayData^.DataPAnsiChar)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataPAnsiChar[High(aOpenArrayData^.DataPAnsiChar)][i] := PPAnsiChar(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataPAnsiChar[High(aOpenArrayData^.DataPAnsiChar)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btPWideChar: begin
                 aOpenArrayData^.DataPWideChar := aOpenArrayData^.DataPWideChar + [[]];
                 SetLength(aOpenArrayData^.DataPWideChar[High(aOpenArrayData^.DataPWideChar)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataPWideChar[High(aOpenArrayData^.DataPWideChar)][i] := PPWideChar(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataPWideChar[High(aOpenArrayData^.DataPWideChar)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btVariant, btNotificationVariant: begin
                 //For array of variant we need IntPIFVariantToVariant to get actual Variant values
                 aOpenArrayData^.DataVariant := aOpenArrayData^.DataVariant + [[]];
                 SetLength(aOpenArrayData^.DataVariant[High(aOpenArrayData^.DataVariant)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   if not IntPIFVariantToVariant(elemIFC.Dta, elemIFC.aType, aOpenArrayData^.DataVariant[High(aOpenArrayData^.DataVariant)][i]) then begin
                     Result := False;
                     Exit;
                   end;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataVariant[High(aOpenArrayData^.DataVariant)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               {$IFNDEF PS_NOINT64}
               btS64: begin
                 aOpenArrayData^.DataS64 := aOpenArrayData^.DataS64 + [[]];
                 SetLength(aOpenArrayData^.DataS64[High(aOpenArrayData^.DataS64)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataS64[High(aOpenArrayData^.DataS64)][i] := PInt64(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataS64[High(aOpenArrayData^.DataS64)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               {$ENDIF}
               {$IFNDEF PS_NOUINT64}
               btU64: begin
                 aOpenArrayData^.DataU64 := aOpenArrayData^.DataU64 + [[]];
                 SetLength(aOpenArrayData^.DataU64[High(aOpenArrayData^.DataU64)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataU64[High(aOpenArrayData^.DataU64)][i] := PUInt64(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataU64[High(aOpenArrayData^.DataU64)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               {$ENDIF}
               btChar: begin
                 aOpenArrayData^.DataChar := aOpenArrayData^.DataChar + [[]];
                 SetLength(aOpenArrayData^.DataChar[High(aOpenArrayData^.DataChar)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataChar[High(aOpenArrayData^.DataChar)][i] := ptbtChar(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataChar[High(aOpenArrayData^.DataChar)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btAnsiChar: begin
                 aOpenArrayData^.DataAnsiChar := aOpenArrayData^.DataAnsiChar + [[]];
                 SetLength(aOpenArrayData^.DataAnsiChar[High(aOpenArrayData^.DataAnsiChar)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataAnsiChar[High(aOpenArrayData^.DataAnsiChar)][i] := ptbtAnsiChar(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataAnsiChar[High(aOpenArrayData^.DataAnsiChar)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               {$IFNDEF PS_NOWIDESTRING}
               btWideString: begin
                 aOpenArrayData^.DataWideString := aOpenArrayData^.DataWideString + [[]];
                 SetLength(aOpenArrayData^.DataWideString[High(aOpenArrayData^.DataWideString)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataWideString[High(aOpenArrayData^.DataWideString)][i] := ptbtWideString(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataWideString[High(aOpenArrayData^.DataWideString)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btWideChar: begin
                 aOpenArrayData^.DataWideChar := aOpenArrayData^.DataWideChar + [[]];
                 SetLength(aOpenArrayData^.DataWideChar[High(aOpenArrayData^.DataWideChar)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataWideChar[High(aOpenArrayData^.DataWideChar)][i] := ptbtWideChar(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataWideChar[High(aOpenArrayData^.DataWideChar)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btUnicodeString: begin
                 aOpenArrayData^.DataUnicodeString := aOpenArrayData^.DataUnicodeString + [[]];
                 SetLength(aOpenArrayData^.DataUnicodeString[High(aOpenArrayData^.DataUnicodeString)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataUnicodeString[High(aOpenArrayData^.DataUnicodeString)][i] := ptbtUnicodeString(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataUnicodeString[High(aOpenArrayData^.DataUnicodeString)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               {$ENDIF}
               btCurrency: begin
                 aOpenArrayData^.DataCurrency := aOpenArrayData^.DataCurrency + [[]];
                 SetLength(aOpenArrayData^.DataCurrency[High(aOpenArrayData^.DataCurrency)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataCurrency[High(aOpenArrayData^.DataCurrency)][i] := PCurrency(elemIFC.Dta)^;
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataCurrency[High(aOpenArrayData^.DataCurrency)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btClass: begin
                 aOpenArrayData^.DataClass := aOpenArrayData^.DataClass + [[]];
                 SetLength(aOpenArrayData^.DataClass[High(aOpenArrayData^.DataClass)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataClass[High(aOpenArrayData^.DataClass)][i] := TObject(elemIFC.Dta^);
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataClass[High(aOpenArrayData^.DataClass)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btInterface: begin
                 aOpenArrayData^.DataInterface := aOpenArrayData^.DataInterface + [[]];
                 SetLength(aOpenArrayData^.DataInterface[High(aOpenArrayData^.DataInterface)], l_high + 1);
                 for i := 0 to l_high do begin
                   elemIFC := PSGetArrayField(aValue^, i);
                   aOpenArrayData^.DataInterface[High(aOpenArrayData^.DataInterface)][i] := IInterface(elemIFC.Dta^);
                 end;
                 aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataInterface[High(aOpenArrayData^.DataInterface)][0])];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btPointer: begin
                 //The buffer of the classic layers. TValue.AsVarRec cannot do this: before 10.4
                 //it refuses chars and p-chars and hands out a temporary for an AnsiString
                 if aOpenArrayData^.ConstArrays = nil then
                   aOpenArrayData^.ConstArrays := TPSList.Create;
                 constArray := CreateOpenArray(aValue^.VarParam, aSelf, aValue, aOpenArrayData^.ConstArrays);
                 aOpenArrayData^.ConstArrays.Add(constArray);
                 aValues := aValues + [TValue.From<Pointer>(constArray^.Data)];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
               btRecord, btStaticArray: begin
                 //the elements lie in place, in the script's layout, as the classic layers pass them
                 if l_high >= 0 then
                   aValues := aValues + [TValue.From<Pointer>(PSGetArrayField(aValue^, 0).Dta)]
                 else
                   aValues := aValues + [TValue.From<Pointer>(nil)];
                 aValues := aValues + [TValue.From<NativeInt>(l_high)];
               end;
             else
              Result := False;
              exit;
             end;
           end
           else //dynamic array by value: pass the array pointer itself, not
                //the address of the slot holding it (that crashed the callee)
             aValues := aValues + [TValue.From<Pointer>(PPointer(aValue^.dta)^)];
        end;
      //13
      btPointer:                        aValues := aValues + [TValue.From<Pointer>(aValue^.dta)];
      //14
      // nil is passed as pointer to #0, matching the asm paths (EmptyPchar in x86.inc/x64.inc)
      btPChar:                          if Pointer(aValue^.dta^) = nil
                                        then aValues := aValues + [TValue.From<tbtPChar>(tbtPChar(''))]
                                        else aValues := aValues + [TValue.From<tbtPChar>(PtbtPChar(aValue^.dta)^)];
      //15
      //btResourcePointer
      //16
      btVariant:                        aValues := aValues + [TValue.From(Variant(aValue^.dta^))];
      {$IFNDEF PS_NOINT64}
      //17
      btS64:                            aValues := aValues + [TValue.From<Int64>(PInt64(aValue^.dta)^)];
      {$ENDIF}
      // 29
      {$IFNDEF PS_NOUINT64}
      btU64:                            aValues := aValues + [TValue.From<UInt64>(PUInt64(aValue^.dta)^)];
      {$ENDIF}
      //18
      btChar:                           aValues := aValues + [TValue.From<tbtchar>(ptbtchar(aValue^.dta)^)];
      {$IFNDEF PS_NOWIDESTRING}
      //19
      btWideString:                     aValues := aValues + [TValue.From<tbtWideString>(ptbtWideString(aValue^.dta)^)];
      //20
      btWideChar:                       aValues := aValues + [TValue.From<tbtWideChar>(ptbtWideChar(aValue^.dta)^)];
      //30
      // nil is passed as pointer to #0, matching the asm paths (EmptyPchar in x86.inc/x64.inc)
      btPWideChar:                      if Pointer(aValue^.dta^) = nil
                                        then aValues := aValues + [TValue.From<PWideChar>(PWideChar(''))]
                                        else aValues := aValues + [TValue.From<PWideChar>(pPWideChar(aValue^.dta)^)];
      {$ENDIF}
      //21
      btProcPtr:
        begin
          //not through TPSVariantProcPtr: it is packed, so on Win64 its Self is not where the
          //runtime keeps it (ProcNo is followed by pointer-aligned slots)
          method := ProcPtrToMethod(aSelf, aValue^.dta);

          {$IFDEF CPUX64}
          //Win64 passes a method by reference (PassByRef in System.Rtti), and Invoke
          //takes its arguments as they reach the call
          aOpenArrayData^.DataMethod := aOpenArrayData^.DataMethod + [[]];
          SetLength(aOpenArrayData^.DataMethod[High(aOpenArrayData^.DataMethod)], 1);
          aOpenArrayData^.DataMethod[High(aOpenArrayData^.DataMethod)][0] := method;
          aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataMethod[High(aOpenArrayData^.DataMethod)][0])];
          {$ELSE}
          //Only the method's two pointers travel, the same for every method type: any
          //type info does, so a type the linker dropped from the RTTI no longer stops the call
          TValue.Make(@method, TypeInfo(TPSAnyMethod), methodValue);
          aValues := aValues + [methodValue];
          {$ENDIF}
          Result := True;
        end;
      //22
      btStaticArray:                     AddAggregate(aValue, aValues, aOpenArrayData, aCallingConv);
      //23
      btSet:
        begin
          setSize := TPSTypeRec_Set(aValue^.aType).aByteSize;
          case setSize of
            1: aValues := aValues + [TValue.From<Byte>(pbyte(aValue^.dta)^)];
            2: aValues := aValues + [TValue.From<Word>(pWord(aValue^.dta)^)];
            3:
              begin
                //Delphi has no 3-byte sets: zero-extend the 3 script bytes
                //instead of reading a 4th one past the variable
                setU32 := 0;
                Move(aValue^.dta^, setU32, 3);
                aValues := aValues + [TValue.From<Cardinal>(setU32)];
              end;
            4: aValues := aValues + [TValue.From<Cardinal>(pCardinal(aValue^.dta)^)];
          else
            begin
              nativeSize := NativeSetSize(setSize);
              {$IF defined(CPUX64) and defined(MSWINDOWS) and not defined(FPC) and not defined(DELPHI_SYDNEY_UP)}
              //As in x64.inc: an 8-byte native set goes by value under every convention
              //before 10.3, under all but the register convention in 10.3, then by reference
              if (nativeSize = 8) {$IFDEF DELPHI_RIO_UP} and (aCallingConv in [cdCdecl, cdStdCall, cdSafeCall]) {$ENDIF} then
              begin
                setU64 := 0;
                Move(aValue^.dta^, setU64, setSize);
                aValues := aValues + [TValue.From<UInt64>(setU64)];
                Exit;
              end;
              {$IFEND}
              //Passed by reference, and the callee reads its own set size from
              //the buffer: when that is wider than the script variable, hand
              //over a zero-padded copy
              if nativeSize > setSize then
              begin
                aOpenArrayData^.DataSet := aOpenArrayData^.DataSet + [nil];
                SetLength(aOpenArrayData^.DataSet[High(aOpenArrayData^.DataSet)], nativeSize);
                FillChar(aOpenArrayData^.DataSet[High(aOpenArrayData^.DataSet)][0], nativeSize, 0);
                Move(aValue^.dta^, aOpenArrayData^.DataSet[High(aOpenArrayData^.DataSet)][0], setSize);
                aValues := aValues + [TValue.From<Pointer>(@aOpenArrayData^.DataSet[High(aOpenArrayData^.DataSet)][0])];
              end
              else
                aValues := aValues + [TValue.From<Pointer>(aValue^.dta)];
            end;
          end;
        end;
      //24
      btCurrency:                        aValues := aValues + [TValue.From<Currency>(PCurrency(aValue^.dta)^)];
      //25
      btClass:                           aValues := aValues + [TValue.From<TObject>(TObject(aValue^.dta^))];
      //26
      btInterface:                       aValues := aValues + [TValue.From<IInterface>(IInterface(aValue^.dta^))];
      //27, the same as btVariant
      btNotificationVariant:             aValues := aValues + [TValue.From(Variant(aValue^.dta^))];
      {$IFNDEF PS_NOWIDESTRING}
      //28
      btUnicodestring:                   aValues := aValues + [TValue.From<tbtUnicodeString>(ptbtUnicodeString(aValue^.dta)^)];
      {$ENDIF}
      //131
      //btExtClass
      //129
      //btEnum
      //130
      //btType
    else
      Result := False;
    end;  { case }
end;

type
  //A var set parameter whose Delphi type is wider than the script variable:
  //the callee writes into Buf, and the script's share is copied back
  TSetBounce = record
    PSData: Pointer;
    Buf: TArray<Byte>;
    CopyLen: Integer;
  end;

function TPSExec.PlatformInnerfuseCall(_Self, Address: Pointer; CallingConv: TPSCallingConvention; Params: TPSList; res: PPSVariantIFC): Boolean;
var SysCalConv : TCallConv;
    Args: TArray<TValue>;
    OpenArrayData: TOpenArrayData;
    SetBounces: TArray<TSetBounce>;
    SetSize, NativeSize: Integer;
    SetU32: Cardinal;
    Arg : TValue;
    i : Integer;
    fvar: PPSVariantIFC;
    IsConstr : Boolean;
    IsStatic : Boolean;
    ctx: TRTTIContext;
    RttiType : TRttiType;
    ResValue : TValue;
    ArrTypeInfo: PTypeInfo;
    BorrowList: TPSPCharBorrowList;
    ResMethod : TMethod;
begin
  Result := False;
  IsStatic := _Self = nil;
  case CallingConv of
    cdRegister : SysCalConv := ccReg;
    cdPascal : SysCalConv := ccPascal;
    cdCdecl : SysCalConv := ccCdecl;
    cdStdCall : SysCalConv := ccStdCall;
    cdSafeCall : SysCalConv := ccSafeCall;
  {$IFNDEF FPC}
  else
    SysCalConv := ccReg;//to prevent warning "W1036 Variable might not have been initialized"
  {$ENDIF}
  end;

  try
  FillChar(OpenArrayData, SizeOf(OpenArrayData), 0);

  if not IsStatic then begin
    {$IFDEF CPUX86}
    if CallingConv <> cdPascal then
    {$ENDIF CPUX86}
      Args := Args + [TValue.From<Pointer>( _Self )];
  end;

  for I := 0 to Params.Count - 1 do
  begin
    if Params[i] = nil
      then Exit;
    fvar := Params[i];

    if fvar.varparam then
    begin { var param }
      case fvar.aType.BaseType of
        btSet:
          begin
            Arg := TValue.From<Pointer>( Pointer(fvar.dta) );
            //The callee writes its own set size through this pointer: when that is
            //wider than the script variable, pass a buffer of that size and copy the
            //script's share back after the call
            SetSize := TPSTypeRec_Set(fvar.aType).aByteSize;
            NativeSize := NativeSetSize(SetSize);
            if NativeSize > SetSize then
            begin
              SetLength(SetBounces, Length(SetBounces) + 1);
              SetBounces[High(SetBounces)].PSData := fvar.dta;
              SetBounces[High(SetBounces)].CopyLen := SetSize;
              SetLength(SetBounces[High(SetBounces)].Buf, NativeSize);
              FillChar(SetBounces[High(SetBounces)].Buf[0], NativeSize, 0);
              Move(fvar.dta^, SetBounces[High(SetBounces)].Buf[0], SetSize);
              Arg := TValue.From<Pointer>( @SetBounces[High(SetBounces)].Buf[0] );
            end;
          end;
        btProcPtr: Arg := TValue.From<Pointer>(PSBorrowMethod(Self, fvar.dta, BorrowList));
        btArray, btVariant, btStaticArray, btRecord, btInterface, btClass, {$IFNDEF PS_NOWIDESTRING} btWideString, btWideChar, btPWideChar, {$ENDIF}
        btAnsiString, btAnsiChar, btPAnsiChar,
        btU8, btS8, btU16, btS16, btU32, btS32, btSingle, btDouble, btExtended, btString, btPChar, btChar, btCurrency,
        btUnicodeString
        {$IFNDEF PS_NOINT64}, bts64{$ENDIF}
        {$IFNDEF PS_NOUINT64}, btU64{$ENDIF}:
          begin
            { a var open array is two values, as x86.inc and x64.inc pass it: the elements
              in place and the high bound; an array of const is built apart, by value }
            if (fvar.aType.BaseType = btArray) and (Copy(fvar.aType.ExportName, 1, 10) = '!OPENARRAY') then
            begin
              if TPSTypeRec_Array(fvar.aType).ArrayType.BaseType = btPointer then
              begin
                if not PSVariantIFCToTValue(fvar, Args, @OpenArrayData, Self, CallingConv) then Exit;
              end else
              begin
                PSBorrowOpenArray(fvar, BorrowList);
                Args := Args + [TValue.From<Pointer>( Pointer(fvar.dta^) )];
                Args := Args + [TValue.From<NativeInt>( PSDynArrayGetLength(Pointer(fvar.dta^), fvar.aType) - 1 )];
              end;
              Continue;
            end;
            // the callee may overwrite P-Char slots (directly or inside
            // records/static arrays); borrow their ownership around the call
            PSBorrowPCharOwnership(fvar.aType, fvar.dta, BorrowList);
            Arg := TValue.From<Pointer>( Pointer(fvar.dta) );
          end;
        else
          begin
            Exit;
          end;
      end;
      Args := Args + [Arg];
    end
    else begin
      if not PSVariantIFCToTValue(fvar, Args, @OpenArrayData, Self, CallingConv) then Exit;
    end;
  end;

  {$IFDEF CPUX86}
  if not IsStatic then begin
    if CallingConv = cdPascal then
      Args := Args + [TValue.From<Pointer>( _Self )];
  end;
  {$ENDIF CPUX86}

  IsConstr := (Integer(CallingConv) and 64) <> 0;
  if not assigned(res) then
  begin
    Invoke(Address, Args, SysCalConv, nil);  { ignore return }
  end
  else begin
    case res.atype.basetype of
      //1,2
      btU8, btS8:              PByte(res.dta)^ := Byte(Invoke(Address,Args,SysCalConv,TypeInfo(Byte),IsStatic).AsInteger);
      //3,4
      btU16, btS16:            PWord(res.dta)^ := Word(Invoke(Address,Args,SysCalConv,TypeInfo(Word),IsStatic).AsInteger);
      //5,6
      btU32, btS32:            PCardinal(res.dta)^ := Cardinal(Invoke(Address,Args,SysCalConv,TypeInfo(Cardinal),IsStatic).AsInteger);
      //7
      btSingle:                PSingle(res.dta)^ := Invoke(Address,Args,SysCalConv,TypeInfo(Single),IsStatic).AsExtended;
      //8
      btDouble:                PDouble(res.dta)^ := Invoke(Address,Args,SysCalConv,TypeInfo(Double),IsStatic).AsExtended;
      //9
      btExtended:              PExtended(res.dta)^ := Extended(Invoke(Address,Args,SysCalConv,TypeInfo(Extended),IsStatic).AsExtended);
      //10
      btString:                tbtString(res.dta^) := tbtString(Invoke(Address,Args,SysCalConv,TypeInfo(tbtString),IsStatic).AsString);
      btAnsiString:            AnsiString(res.dta^) := AnsiString(Invoke(Address,Args,SysCalConv,TypeInfo(AnsiString),IsStatic).AsType<AnsiString>());
      btAnsiChar:              PAnsiChar(res.dta)^ := AnsiChar(Invoke(Address,Args,SysCalConv,TypeInfo(AnsiChar),IsStatic).AsType<AnsiChar>());
      btPAnsiChar:             TbtAnsiString(res.dta^) := TbtAnsiString(PAnsiChar(Invoke(Address,Args,SysCalConv,TypeInfo(PAnsiChar),IsStatic).AsType<PAnsiChar>()));
      {$IFNDEF FPC}
      //11
      btRecord:
      begin
        { the type gives the result ABI: without it the call fails instead of silently leaving the result empty.
          Kind and size are that of an unmanaged one }
        ArrTypeInfo := nil;
        {$IFDEF MSWINDOWS}
        if not IsManagedType(res.aType) then
          ArrTypeInfo := AggregateInfo(@OpenArrayData, res.aType.RealSize, False)
        else
        {$ENDIF}
        for RttiType in ctx.GetTypes do
          if (RttiType.Name.ToUpper.EndsWith(String(res.aType.FExportName))) and (RttiType.TypeKind = tkRecord) then
          begin
            ArrTypeInfo := RttiType.Handle;
            Break;
          end;
        if ArrTypeInfo = nil then
          Exit;
        PSCopyFromNative(res.dta, Invoke(Address,Args,SysCalConv,ArrTypeInfo,IsStatic).GetReferenceToRawData, res.aType);
      end;
      {$ENDIF}
      //12
      btArray: //need to check with open arrays
      begin
        // Invoke needs a dynamic array type info only for the result ABI
        // (identical for all dynamic arrays) and to release the TValue's
        // reference afterwards. The element-wise handling below uses the
        // script's own type record, so for the TValue any type info with the
        // right managed kind of element suffices.
        ArrTypeInfo := nil;
        case TPSTypeRec_Array(res.aType).ArrayType.BaseType of
          btString: ArrTypeInfo := TypeInfo(TArray<tbtString>);
          btAnsiString: ArrTypeInfo := TypeInfo(TArray<tbtAnsiString>);
          {$IFNDEF PS_NOWIDESTRING}
          btWideString: ArrTypeInfo := TypeInfo(TArray<tbtWideString>);
          btUnicodeString: ArrTypeInfo := TypeInfo(TArray<tbtUnicodeString>);
          {$ENDIF}
          btVariant: ArrTypeInfo := TypeInfo(TArray<Variant>);
          btInterface: ArrTypeInfo := TypeInfo(TArray<IInterface>);
          btArray, btRecord, btStaticArray:
            // nested containers: prefer the host's own array type (exact
            // element layout), located by the exported type name
            for RttiType in ctx.GetTypes do
              if (RttiType.TypeKind = tkDynArray) and (res.aType.FExportName <> '') and
                 (RttiType.Name.ToUpper.EndsWith(String(res.aType.FExportName))) then
              begin
                ArrTypeInfo := RttiType.Handle;
                Break;
              end;
        else
          // unmanaged elements: releasing the reference is a plain block
          // free, any element type will do
          ArrTypeInfo := TypeInfo(TArray<Byte>);
        end;
        if ArrTypeInfo = nil then
          Exit; // fail the call instead of silently returning an empty array
        ResValue := Invoke(Address, Args, SysCalConv, ArrTypeInfo, IsStatic);
        // reference-assign into the script slot using the script's own type
        // record; this also clears the slot correctly for empty results (the
        // old code corrupted the IFC record by setting res.dta to nil)
        CopyArrayContents(res.dta, ResValue.GetReferenceToRawData, 1, res.aType);
      end;
      //13
      btPointer:               res.dta := Pointer(Invoke(Address,Args,SysCalConv,TypeInfo(Pointer),IsStatic).AsType<Pointer>);
      //14
      btPChar:
        {$IFDEF FPC}
          tbtstring(res.dta^) := tbtstring(tbtPChar(Invoke(Address,Args,SysCalConv,TypeInfo(tbtPChar),IsStatic).AsOrdinal));
        {$ELSE}
          tbtstring(res.dta^) := tbtstring(tbtPChar(Invoke(Address,Args,SysCalConv,TypeInfo(tbtPChar),IsStatic).AsType<tbtPChar>()));
        {$ENDIF}
      //15
      //btResourcePointer
      //16
      btVariant:               PVariant(res.dta)^ := Invoke(Address, Args, SysCalConv, TypeInfo(Variant), IsStatic).AsVariant;
      {$IFNDEF PS_NOINT64}
      //17
      bts64:                   PInt64(res.dta)^ := Int64(Invoke(Address,Args,SysCalConv,TypeInfo(Int64),IsStatic).AsInt64);
      {$ENDIF}
      {$IFNDEF PS_NOUINT64}
      btU64:                   PUInt64(res.dta)^ := UInt64(Invoke(Address,Args,SysCalConv,TypeInfo(UInt64),IsStatic).AsUInt64);
      {$ENDIF}
      //18
      btChar:
        {$IFDEF FPC}
          ptbtchar(res.dta)^ := tbtchar(Invoke(Address,Args,SysCalConv,TypeInfo(tbtchar),IsStatic).AsChar);
        {$ELSE}
          ptbtchar(res.dta)^ := tbtchar(Invoke(Address,Args,SysCalConv,TypeInfo(tbtchar),IsStatic).AsType<tbtchar>());
        {$ENDIF}
     {$IFNDEF PS_NOWIDESTRING}
      //19
      btWideString:
        {$IFDEF FPC}
          tbtWideString(res.dta^) := Invoke(Address,Args,SysCalConv,TypeInfo(WideString),IsStatic).AsUnicodeString;
        {$ELSE}
          tbtWideString(res.dta^) := Invoke(Address,Args,SysCalConv,TypeInfo(WideString),IsStatic).AsString;
        {$ENDIF}
      //20
      btWideChar:
        {$IFDEF FPC}
          ptbtWideChar(res.dta)^ := tbtWideChar(Invoke(Address,Args,SysCalConv,TypeInfo(tbtWideChar),IsStatic).AsWideChar);
        {$ELSE}
          ptbtWideChar(res.dta)^ := tbtWideChar(Invoke(Address,Args,SysCalConv,TypeInfo(tbtWideChar),IsStatic).AsType<tbtWideChar>());
        {$ENDIF}
      //30
      btPWideChar:
        {$IFDEF FPC}
          tbtunicodestring(res.dta^) := tbtunicodestring(PWideChar(Invoke(Address,Args,SysCalConv,TypeInfo(PWideChar),IsStatic).AsOrdinal));
        {$ELSE}
          tbtunicodestring(res.dta^) := tbtunicodestring(PWideChar(Invoke(Address,Args,SysCalConv,TypeInfo(PWideChar),IsStatic).AsType<PWideChar>()));
        {$ENDIF}
      {$ENDIF}
      //21
      btProcPtr:
        begin
          {$IFDEF FPC}
          ResMethod := TMethod(Invoke(Address,Args,SysCalConv,TypeInfo(TMethod),IsStatic).AsOrdinal);
          {$ELSE}
          ResMethod := Invoke(Address,Args,SysCalConv,TypeInfo(TMethod),IsStatic).AsType<TMethod>;
          {$ENDIF}
          // A proc-ptr variable is three slots (ProcNo, Self, Ptr), and only
          // ProcNo = 0 makes the runtime treat Self/Ptr as a native method
          // (see CM_PV in TPSExec.RunLine).
          Pointer(res.dta^) := nil;
          Pointer(Pointer(IPointer(res.dta) + PointerSize)^) := ResMethod.Data;
          Pointer(Pointer(IPointer(res.dta) + PointerSize2)^) := ResMethod.Code;
        end;
      //22
      {$IFNDEF FPC}
      btStaticArray:
      begin
        { as for a record }
        ArrTypeInfo := nil;
        {$IFDEF MSWINDOWS}
        if not IsManagedType(res.aType) then
          ArrTypeInfo := AggregateInfo(@OpenArrayData, res.aType.RealSize, True)
        else
        {$ENDIF}
        for RttiType in ctx.GetTypes do
          if (RttiType.Name.ToUpper.EndsWith(String(res.aType.FExportName))) and (RttiType.TypeKind = tkArray) then
          begin
            ArrTypeInfo := RttiType.Handle;
            Break;
          end;
        if ArrTypeInfo = nil then
          Exit;
        PSCopyFromNative(res.dta, Invoke(Address,Args,SysCalConv,ArrTypeInfo,IsStatic).GetReferenceToRawData, res.aType);
      end;
      {$ENDIF}
      //23
      btSet:
        begin
          case TPSTypeRec_Set(res.aType).aByteSize  of
            1: byte(res.Dta^) := Byte(Invoke(Address,Args,SysCalConv,TypeInfo(Byte),IsStatic).AsInteger);
            2: word(res.Dta^) := word(Invoke(Address,Args,SysCalConv,TypeInfo(Word),IsStatic).AsInteger);
            3:
              begin
                //Delphi has no 3-byte sets: take the 4-byte result and keep
                //only the 3 bytes the script variable has
                SetU32 := Cardinal(Invoke(Address,Args,SysCalConv,TypeInfo(Cardinal),IsStatic).AsInteger);
                Move(SetU32, res.Dta^, 3);
              end;
            4: Longint(res.Dta^) := Cardinal(Invoke(Address,Args,SysCalConv,TypeInfo(Cardinal),IsStatic).AsInteger);
            {$IFNDEF FPC}
            else
            begin
              SetSize := TPSTypeRec_Set(res.aType).aByteSize;
              {$IFDEF MSWINDOWS}
              {$IFDEF CPUX64}
              if NativeSetSize(SetSize) = SizeOf(TPSSetResultInReg) then
                ResValue := Invoke(Address,Args,SysCalConv,TypeInfo(TPSSetResultInReg),IsStatic)
              else
              {$ENDIF}
                ResValue := Invoke(Address,Args,SysCalConv,TypeInfo(TPSSetResultByPtr),IsStatic);
              {$ELSE}
              { the type gives the result ABI: without it the call fails instead of silently leaving the result empty }
              ArrTypeInfo := FindNativeSetType(String(res.aType.FExportName));
              if ArrTypeInfo = nil then
                Exit;
              ResValue := Invoke(Address,Args,SysCalConv,ArrTypeInfo,IsStatic);
              {$ENDIF}
              Move(ResValue.GetReferenceToRawData^, res.dta^, SetSize);
            end;
            {$ENDIF}
          end;
        end;
      //24
      btCurrency: PCurrency(res.dta)^ := Currency(Invoke(Address,Args,SysCalConv,TypeInfo(Currency),IsStatic).AsCurrency);
      //25
      { any class type gives the result ABI: looked up by name, a class GetTypes does not list skipped the call }
      btClass: TObject(res.dta^) := Invoke(Address,Args,SysCalConv,TypeInfo(TObject),IsStatic, IsConstr).AsObject;
      //26
      btInterface: PIInterface(res.dta)^ := IInterface(Invoke(Address,Args,SysCalConv,TypeInfo(IInterface),IsStatic).AsInterface);
      //27, the same as btVariant
      btNotificationVariant:  PVariant(res.dta)^ := Invoke(Address, Args, SysCalConv, TypeInfo(Variant), IsStatic).AsVariant;
      {$IFNDEF PS_NOWIDESTRING}
      btUnicodeString:
        {$IFDEF FPC}
        tbtUnicodeString(res.dta^) := Invoke(Address,Args,SysCalConv,TypeInfo(UnicodeString),IsStatic).AsUnicodeString;
        {$ELSE}
        tbtUnicodeString(res.dta^) := Invoke(Address,Args,SysCalConv,TypeInfo(UnicodeString),IsStatic).AsString;
        {$ENDIF}
      {$ENDIF}
      //131
      //btExtClass
      //129
      //btEnum
      //130
      //btType
      else
//          writeln(stderr, 'Result type not implemented!');
        Exit;
    end;  { case }
  end; //assigned(res)
  //var sets that travelled through a wider buffer: give the callee's writes back
  for i := 0 to High(SetBounces) do
    Move(SetBounces[i].Buf[0], SetBounces[i].PSData^, SetBounces[i].CopyLen);

  //OpenArrayData's arrays are cleaned up automatically when the record goes out of scope
  Result := True;
  finally
    Args := nil; //before what their type information lives in
    PSReownPCharOwnership(BorrowList);
    if OpenArrayData.ConstArrays <> nil then
    begin
      for i := OpenArrayData.ConstArrays.Count - 1 downto 0 do
        DestroyOpenArray(Self, OpenArrayData.ConstArrays[i]);
      OpenArrayData.ConstArrays.Free;
    end;
  end;
end;
