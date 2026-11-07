{ The ops tables' host: constants made by every setter of TPSConstant, and the PSGet and PSSet families called with
  each type, what no script can reach: a nil pointer, a type they refuse. }

type
  TOpsEnum = (oa, ob, oc);
  TOpsSet = set of TOpsEnum;

procedure CompOpsConsts(Sender: TPSPascalCompiler);

  function C(const Name, TypeName: TbtString): TPSConstant;
  begin
    Result := Sender.AddConstantN(Name, TypeName);
  end;

var
  S: TOpsSet;
begin
  Sender.AddTypeS('TOpsEnum', '(oa, ob, oc)');
  Sender.AddTypeS('TOpsSet', 'set of TOpsEnum');

  C('HInt8', 'ShortInt').SetInt(-5);
  C('HIntU8', 'Byte').SetUInt(200);
  C('HInt16', 'SmallInt').SetInt(-30000);
  C('HIntU16', 'Word').SetUInt(60000);
  C('HInt32', 'Integer').SetInt(-100000);
  C('HIntU32', 'Cardinal').SetUInt(4000000000);
  C('HInt64v', 'Int64').SetInt(-5);
  C('HInt64w', 'Int64').SetInt64(-5000000000);
  C('HIntU64', 'UInt64').SetInt(5);
  C('HIntU64w', 'UInt64').SetUInt64(5000000000);
  C('HIntS', 'Single').SetInt(2);
  C('HIntD', 'Double').SetInt(-2);
  C('HIntX', 'Extended').SetInt(2);
  C('HIntC', 'Currency').SetInt(2);
  C('HIntE', 'TOpsEnum').SetInt(1);

  C('HI64Enum', 'TOpsEnum').SetInt64(2);
  C('HI64S32', 'Integer').SetInt64(-7);
  C('HI64S16', 'SmallInt').SetInt64(-7);
  C('HI64S8', 'ShortInt').SetInt64(-7);
  C('HI64Single', 'Single').SetInt64(-7);
  C('HI64Double', 'Double').SetInt64(-7);
  C('HI64Ext', 'Extended').SetInt64(-7);
  C('HI64Cur', 'Currency').SetInt64(-7);
  C('HI64S64', 'Int64').SetInt64(-7);
  C('HI64U64', 'UInt64').SetInt64(7);

  C('HU64Enum', 'TOpsEnum').SetUInt64(2);
  C('HU64S32', 'Integer').SetUInt64(9);
  C('HU64S16', 'SmallInt').SetUInt64(9);
  C('HU64S8', 'ShortInt').SetUInt64(9);
  C('HU64Single', 'Single').SetUInt64(9);
  C('HU64Double', 'Double').SetUInt64(9);
  C('HU64Ext', 'Extended').SetUInt64(9);
  C('HU64Cur', 'Currency').SetUInt64(9);
  C('HU64S64', 'Int64').SetUInt64(9);
  C('HU64U64', 'UInt64').SetUInt64(9);

  C('HUEnum', 'TOpsEnum').SetUInt(2);
  C('HUS32', 'Integer').SetUInt(11);
  C('HUS16', 'SmallInt').SetUInt(11);
  C('HUS8', 'ShortInt').SetUInt(11);
  C('HUSingle', 'Single').SetUInt(11);
  C('HUDouble', 'Double').SetUInt(11);
  C('HUExt', 'Extended').SetUInt(11);
  C('HUCur', 'Currency').SetUInt(11);
  C('HUS64', 'Int64').SetUInt(11);
  C('HUU64', 'UInt64').SetUInt(11);

  C('HXSingle', 'Single').SetExtended(1.5);
  C('HXDouble', 'Double').SetExtended(1.5);
  C('HXExt', 'Extended').SetExtended(1.5);
  C('HXCur', 'Currency').SetExtended(1.5);

  C('HChChar', 'Char').SetChar('x');
  C('HChAnsi', 'AnsiChar').SetChar('x');
  C('HChStr', 'string').SetChar('x');
  C('HChAStr', 'AnsiString').SetChar('x');
  C('HChWide', 'WideChar').SetChar('x');
  C('HChWStr', 'WideString').SetChar('x');
  C('HChUStr', 'UnicodeString').SetChar('x');

  C('HStChar', 'Char').SetString('x');
  C('HStAnsi', 'AnsiChar').SetString('x');
  C('HStStr', 'string').SetString('xy');
  C('HStAStr', 'AnsiString').SetString('xy');
  C('HStWide', 'WideChar').SetString('x');
  C('HStWideE', 'WideChar').SetString('');
  C('HStWStr', 'WideString').SetString('xy');
  C('HStUStr', 'UnicodeString').SetString('xy');

  C('HWcStr', 'string').SetWideChar('x');
  C('HWcAStr', 'AnsiString').SetWideChar('x');
  C('HWcWide', 'WideChar').SetWideChar('x');
  C('HWcWStr', 'WideString').SetWideChar('x');
  C('HWcUStr', 'UnicodeString').SetWideChar('x');

  C('HWsStr', 'string').SetWideString('xy');
  C('HWsAStr', 'AnsiString').SetWideString('xy');
  C('HWsWStr', 'WideString').SetWideString('xy');
  C('HWsUStr', 'UnicodeString').SetWideString('xy');

  C('HUsStr', 'string').SetUnicodeString('xy');
  C('HUsAStr', 'AnsiString').SetUnicodeString('xy');
  C('HUsWStr', 'WideString').SetUnicodeString('xy');
  C('HUsUStr', 'UnicodeString').SetUnicodeString('xy');

  S := [oa, oc];
  C('HSet', 'TOpsSet').SetSet(S);
  S := [ob];
  C('HSetB', 'TOpsSet').SetSet(S);
  Sender.AddTypeS('TOpsOther', '(oo0, oo1)');
  Sender.AddTypeS('TOpsOtherSet', 'set of TOpsOther');
  S := [];
  C('HOtherSet', 'TOpsOtherSet').SetSet(S);
  C('HMismatch', 'string').SetString('fine');
  C('HOneChar', 'string').SetString('q');
  C('HOneTbt', 'tbtString').SetString('q');
  C('HTbtChar', 'tbtString').SetChar('x');
  C('HTbtStr', 'tbtString').SetString('xy');
  C('HTbtWide', 'tbtString').SetWideChar('x');
  C('HTbtWs', 'tbtString').SetWideString('xy');
  C('HTbtUs', 'tbtString').SetUnicodeString('xy');
  C('HVarC', 'Variant');
  C('HPc', 'PChar');
  PInt64(@C('HCurMin', 'Currency').Value^.tcurrency)^ := Low(Int64);
end;

{ SetExceptionMask, the same statement as in the oracle program: the default differs between the compilers }
{$IF Declared(TArithmeticExceptionMask)}
type
  TOpsMask = TArithmeticExceptionMask;
{$ELSE}
type
  TOpsMask = TFPUExceptionMask;
{$IFEND}

function OpsSetMask(Mask: Byte): Byte;
var
  lNew, lOld: TOpsMask;
begin
  FillChar(lNew, SizeOf(lNew), 0);
  Move(Mask, lNew, 1);
  lOld := SetExceptionMask(lNew);
  Move(lOld, Result, 1);
end;

procedure CompOpsFloat(Sender: TPSPascalCompiler);
begin
  Sender.AddTypeS('TArithmeticException', '(exInvalidOp, exDenormalized, exZeroDivide, exOverflow, exUnderflow, exPrecision)');
  Sender.AddTypeS('TArithmeticExceptionMask', 'set of TArithmeticException');
  Sender.AddDelphiFunction('function SetExceptionMask(Mask: TArithmeticExceptionMask): TArithmeticExceptionMask');
  CompLibs(Sender);
end;

procedure ExecOpsFloat(Exec: TPSExec);
begin
  Exec.RegisterDelphiFunction(@OpsSetMask, 'SetExceptionMask', cdRegister);
  ExecLibs(Exec);
end;

{ What a setter does with a type it does not take, and without a value: raises. }
procedure CompOpsSetters(Sender: TPSPascalCompiler);

  procedure Try1(K: TPSConstant; Setter: Integer);
  var
    S: TOpsSet;
  begin
    S := [];
    try
      case Setter of
        0: K.SetChar('x');
        1: K.SetExtended(1);
        2: K.SetInt(1);
        3: K.SetInt64(1);
        4: K.SetUInt64(1);
        5: K.SetSet(S);
        6: K.SetString('x');
        7: K.SetUInt(1);
        8: K.SetWideChar('x');
        9: K.SetWideString('x');
        10: K.SetUnicodeString('x');
      end;
      RN('took');
    except
      on E: EPSCompilerException do
        RN('refused');
    end;
  end;

const
  { for each setter a type it does not take }
  Types: array[0..10] of TbtString = ('Integer', 'string', 'string', 'string', 'string', 'Integer', 'Integer', 'string', 'Integer', 'Integer', 'Integer');
var
  i: Integer;
  K: TPSConstant;
begin
  for i := 0 to 10 do
  begin
    Try1(Sender.AddConstantN('K' + TbtString(IntToStr(i)), Types[i]), i);
    K := TPSConstant.Create;
    try
      Try1(K, i);
    finally
      K.Free;
    end;
  end;
end;

procedure OpsTSetters;
begin
  GCompHook := CompOpsSetters;
  try
    Observe('begin end.');
  finally
    GCompHook := nil;
  end;
end;

procedure OpsSetUtf8(Sender: TPSPascalCompiler);
begin
  Sender.UTF8Decode := True;
end;

procedure OpsTUtf8;
begin
  GPreCompile := OpsSetUtf8;
  try
    Observe('var s: string; begin s := ''abc''; RI(Length(s)); s := ''x'' + ''y''; RS(s); end.');
  finally
    GPreCompile := nil;
  end;
end;

procedure OpsSetExec64(Sender: TPSPascalCompiler);
begin
  Sender.ExecIs64Bit := True;
end;

{ a class meets an integer of the size of the machine the bytecode is for: compiled only, for the other machine it is not to be run }
procedure OpsTExec64;

  procedure One(const Src: TbtString);
  var
    Data: TbtAnsiString;
    Obs: string;
  begin
    if CompileOnly(Src, Data, Obs) then
      RN('fine')
    else
      RN('refused');
  end;

begin
  GCompHook := CompLibs;
  GPreCompile := OpsSetExec64;
  try
    One('var o: TObject; i: Int64; begin o := nil; i := Int64(o); o := TObject(i); end.');
    One('var o: TObject; i: UInt64; begin o := nil; i := UInt64(o); o := TObject(i); end.');
    One('var o: TObject; i: Integer; begin o := nil; i := Integer(o); end.');
  finally
    GPreCompile := nil;
    GCompHook := nil;
  end;
end;

procedure OpsTMakeString;
begin
  RN(string(MakeString('')));
  RN(string(MakeString('abc')));
  RN(string(MakeString('a''b')));
  RN(string(MakeString('''')));
  RN(string(MakeString(#13)));
  RN(string(MakeString('a'#13'b')));
  RN(string(MakeString(#13#10)));
  RN(string(MakeString('''a'#10)));
  RN(string(MakeString(#10'''')));
end;

{ the PSGet and PSSet families, each called with each type }

function OpsType(Exec: TPSExec; B: TPSBaseType): TPSTypeRec;
begin
  Result := TPSTypeRec.Create(Exec);
  Result.BaseType := B;
  Result.CalcSize;
end;

type
  TOpsBox = record
    u8: Byte;
    s8: ShortInt;
    u16: Word;
    s16: SmallInt;
    u32: Cardinal;
    s32: Integer;
    s64: Int64;
    u64: UInt64;
    sg: Single;
    db: Double;
    ex: Extended;
    cu: Currency;
    ch: TbtChar;
    ac: TbtAnsiChar;
    wc: WideChar;
    st: TbtString;
    astr: TbtAnsiString;
    ws: WideString;
    us: TbtUnicodeString;
    pc: TbtPChar;
    pa: PAnsiChar;
    pw: PWideChar;
    vr: Variant;
    ob: TObject;
  end;

var
  GOpsBox: TOpsBox;
  GOpsSet: Byte;
  GOpsProc: array[0..2] of NativeUInt;

procedure OpsFill;
begin
  with GOpsBox do
  begin
    u8 := 65; s8 := 65; u16 := 65; s16 := 65; u32 := 65; s32 := 65; s64 := 65; u64 := 65;
    sg := 65; db := 65; ex := 65; cu := 65;
    ch := 'A'; ac := 'A'; wc := 'A';
    st := 'A'; astr := 'A'; ws := 'A'; us := 'A';
    pc := 'A'; pa := 'A'; pw := 'A';
    vr := 65;
    ob := nil;
  end;
  GOpsSet := 65;
end;

function OpsAddr(B: TPSBaseType): Pointer;
begin
  case B of
    btU8: Result := @GOpsBox.u8;
    btS8: Result := @GOpsBox.s8;
    btU16: Result := @GOpsBox.u16;
    btS16: Result := @GOpsBox.s16;
    btU32: Result := @GOpsBox.u32;
    btS32: Result := @GOpsBox.s32;
    btS64: Result := @GOpsBox.s64;
    btU64: Result := @GOpsBox.u64;
    btSingle: Result := @GOpsBox.sg;
    btDouble: Result := @GOpsBox.db;
    btExtended: Result := @GOpsBox.ex;
    btCurrency: Result := @GOpsBox.cu;
    btChar: Result := @GOpsBox.ch;
    btAnsiChar: Result := @GOpsBox.ac;
    btWideChar: Result := @GOpsBox.wc;
    btString: Result := @GOpsBox.st;
    btAnsiString: Result := @GOpsBox.astr;
    btWideString: Result := @GOpsBox.ws;
    btUnicodeString: Result := @GOpsBox.us;
    btPChar: Result := @GOpsBox.pc;
    btPAnsiChar: Result := @GOpsBox.pa;
    btPWideChar: Result := @GOpsBox.pw;
    btVariant: Result := @GOpsBox.vr;
    btClass: Result := @GOpsBox.ob;
    btSet: Result := @GOpsSet;
    btProcPtr: Result := @GOpsProc;
  else
    Result := @GOpsBox.u8;
  end;
end;

const
  OpsTypes: array[0..28] of TPSBaseType = (btProcPtr, btU8, btS8, btU16, btS16, btU32, btS32, btS64, btU64, btSingle, btDouble, btExtended, btCurrency, btChar, btAnsiChar, btWideChar,
    btString, btAnsiString, btWideString, btUnicodeString, btPChar, btPAnsiChar, btPWideChar, btVariant, btClass, btSet, btRecord, btArray, btStaticArray);

{ F = 0..11: the getter; its value as text, or x where it refuses the type; 12..: a setter on a fresh value, then
  a getter's view of it, or x }
function OpsCall(F: Integer; Exec: TPSExec; B: TPSBaseType; UsePointer: Integer): string;
type
  TPtr = record
    Data: Pointer;
    Typ: TPSTypeRec;
    FreeIt: LongBool;
  end;
var
  T, Tp: TPSTypeRec;
  P: Pointer;
  Box: TPtr;
  Ok: Boolean;
begin
  OpsFill;
  T := OpsType(Exec, B);
  P := OpsAddr(B);
  if UsePointer <> 0 then
  begin
    Box.Data := P;
    Box.Typ := T;
    if UsePointer = 2 then
      Box.Data := nil;
    if UsePointer = 3 then
      Box.Typ := nil;
    Box.FreeIt := False;
    P := @Box;
    Tp := OpsType(Exec, btPointer);
  end
  else
    Tp := T;
  Ok := True;
  try
    case F of
      0: Result := IntToStr(PSGetUInt(P, Tp));
      1: begin
           Result := IntToStr(PSGetInt64(P, Tp));
           { Win64 reads pointers: their value is an address }
           if B in [btPChar, btPAnsiChar, btPWideChar, btClass] then
             Result := 'ptr';
         end;
      2: Result := IntToStr(Int64(PSGetUInt64(P, Tp)));
      3: Result := FloatToStr(PSGetReal(P, Tp));
      4: Result := CurrToStr(PSGetCurrency(P, Tp));
      5: Result := IntToStr(PSGetInt(P, Tp));
      6: Result := string(PSGetAnsiString(P, Tp));
      7: Result := IntToStr(Ord(PSGetAnsiChar(P, Tp)));
      8: Result := string(PSGetWideString(P, Tp));
      9: Result := IntToStr(Ord(PSGetWideChar(P, Tp)));
      10: Result := string(PSGetUnicodeString(P, Tp));
      11: Result := PSGetString(P, Tp);
      12: begin PSSetUInt(P, Tp, Ok, 66); end;
      13: begin PSSetInt64(P, Tp, Ok, 66); end;
      14: begin PSSetUInt64(P, Tp, Ok, 66); end;
      15: begin PSSetReal(P, Tp, Ok, 66); end;
      16: begin PSSetCurrency(P, Tp, Ok, 66); end;
      17: begin PSSetInt(P, Tp, Ok, 66); end;
      18: begin PSSetAnsiString(P, Tp, Ok, 'B'); end;
      19: begin PSSetWideString(P, Tp, Ok, 'B'); end;
      20: begin PSSetUnicodeString(P, Tp, Ok, 'B'); end;
      21: begin PSSetString(P, Tp, Ok, 'B'); end;
      22: begin PSSetObject(P, Tp, Ok, nil); end;
      23: begin if PSGetObject(P, Tp) = nil then Result := 'nil'; end;
    end;
    if (F >= 12) and (F < 23) then
    begin
      if Ok then
      begin
        { strings and P-chars by their text, the rest by what the most tolerant getter makes of them }
        if B in [btString, btAnsiString, btWideString, btUnicodeString, btPChar, btPAnsiChar, btPWideChar, btChar, btAnsiChar, btWideChar] then
          Result := string(PSGetUnicodeString(OpsAddr(B), T))
        else if B in [btSingle, btDouble, btExtended, btCurrency] then
          Result := FloatToStr(PSGetReal(OpsAddr(B), T))
        else if B = btVariant then
          Result := GOpsBox.vr
        else if B in [btU8, btS8, btU16, btS16, btU32, btS32, btS64, btU64] then
          Result := IntToStr(PSGetInt64(OpsAddr(B), T))
        else if B = btProcPtr then
          Result := IntToStr(GOpsProc[0] and $FF)
        else
          Result := 'ok';
      end
      else
        Result := 'no';
    end;
  except
    on E: Exception do
      Result := 'x';
  end;
  T.Free;
  if UsePointer <> 0 then
    Tp.Free;
end;

var
  GOpsFn: Integer;

procedure OpsRunFamily;
var
  Exec: TPSExec;
  i, m: Integer;
begin
  Exec := TPSExec.Create;
  try
    for m := 0 to 1 do
      for i := Low(OpsTypes) to High(OpsTypes) do
        RN(OpsCall(GOpsFn, Exec, OpsTypes[i], m));
    { the pointer with nothing behind it }
    RN(OpsCall(GOpsFn, Exec, btS32, 2));
    RN(OpsCall(GOpsFn, Exec, btS32, 3));
  finally
    Exec.Free;
  end;
end;

procedure OpsFam0; begin GOpsFn := 0; OpsRunFamily; end;
procedure OpsFam1; begin GOpsFn := 1; OpsRunFamily; end;
procedure OpsFam2; begin GOpsFn := 2; OpsRunFamily; end;
procedure OpsFam3; begin GOpsFn := 3; OpsRunFamily; end;
procedure OpsFam4; begin GOpsFn := 4; OpsRunFamily; end;
procedure OpsFam5; begin GOpsFn := 5; OpsRunFamily; end;
procedure OpsFam6; begin GOpsFn := 6; OpsRunFamily; end;
procedure OpsFam7; begin GOpsFn := 7; OpsRunFamily; end;
procedure OpsFam8; begin GOpsFn := 8; OpsRunFamily; end;
procedure OpsFam9; begin GOpsFn := 9; OpsRunFamily; end;
procedure OpsFam10; begin GOpsFn := 10; OpsRunFamily; end;
procedure OpsFam11; begin GOpsFn := 11; OpsRunFamily; end;
procedure OpsFam12; begin GOpsFn := 12; OpsRunFamily; end;
procedure OpsFam13; begin GOpsFn := 13; OpsRunFamily; end;
procedure OpsFam14; begin GOpsFn := 14; OpsRunFamily; end;
procedure OpsFam15; begin GOpsFn := 15; OpsRunFamily; end;
procedure OpsFam16; begin GOpsFn := 16; OpsRunFamily; end;
procedure OpsFam17; begin GOpsFn := 17; OpsRunFamily; end;
procedure OpsFam18; begin GOpsFn := 18; OpsRunFamily; end;
procedure OpsFam19; begin GOpsFn := 19; OpsRunFamily; end;
procedure OpsFam20; begin GOpsFn := 20; OpsRunFamily; end;
procedure OpsFam21; begin GOpsFn := 21; OpsRunFamily; end;
procedure OpsFam22; begin GOpsFn := 22; OpsRunFamily; end;
procedure OpsFam23; begin GOpsFn := 23; OpsRunFamily; end;

procedure Sec_ops;
begin
  Section('ops_host');
  P('MakeString', OpsTMakeString, {$IFDEF UNICODE}''''',''abc'',''a''''b'','''''''',#13,''a''#13''b'',#13#10,''''''a''#10,#10'''''''''{$ELSE}'?'{$ENDIF});
  P('setters refuse', OpsTSetters, 'refused,refused,refused,refused,refused,refused,refused,refused,refused,refused,refused,refused,refused,refused,refused,refused,refused,refused,refused,refused,refused,refused');
  P('UTF8Decode', OpsTUtf8, '3,xy');
  P('ExecIs64Bit', OpsTExec64, 'fine,fine,refused');
  P('PSGetUInt', OpsFam0, {$IFDEF UNICODE}'x,65,65,65,65,65,65,65,65,x,x,x,x,65,65,65,x,x,x,x,x,x,x,65,x,65,x,x,x,x,65,65,65,65,65,65,65,65,x,x,x,x,65,65,65,x,x,x,x,x,x,x,65,x,65,x,x,x,x,x'{$ELSE}'?'{$ENDIF});
  P('PSGetInt64', OpsFam1, {$IFDEF UNICODE}{$IFDEF CPUX64}'x,65,65,65,65,65,65,65,65,x,x,x,x,65,65,65,x,x,x,x,ptr,x,ptr,65,ptr,x,x,x,x,x,65,65,65,65,65,65,65,65,x,x,x,x,65,65,65,x,x,x,x,ptr,x,ptr,65,ptr,x,x,x,x,x,x'{$ELSE}'x,65,65,65,65,65,65,65,65,x,x,x,x,65,65,65,x,x,x,x,x,x,x,65,x,x,x,x,x,x,65,65,65,65,65,65,65,65,x,x,x,x,65,65,65,x,x,x,x,x,x,x,65,x,x,x,x,x,x,x'{$ENDIF}{$ELSE}'?'{$ENDIF});
  P('PSGetUInt64', OpsFam2, {$IFDEF UNICODE}'x,65,65,65,65,65,65,65,65,x,x,x,x,65,65,65,x,x,x,x,x,x,x,65,x,x,x,x,x,x,65,65,65,65,65,65,65,65,x,x,x,x,65,65,65,x,x,x,x,x,x,x,65,x,x,x,x,x,x,x'{$ELSE}'?'{$ENDIF});
  P('PSGetReal', OpsFam3, {$IFDEF UNICODE}'x,65,65,65,65,65,65,65,65,65,65,65,65,x,x,x,x,x,x,x,x,x,x,65,x,x,x,x,x,x,65,65,65,65,65,65,65,65,65,65,65,65,x,x,x,x,x,x,x,x,x,x,65,x,x,x,x,x,x,x'{$ELSE}'?'{$ENDIF});
  P('PSGetCurrency', OpsFam4, {$IFDEF UNICODE}'x,65,65,65,65,65,65,65,65,65,65,65,65,x,x,x,x,x,x,x,x,x,x,65,x,x,x,x,x,x,65,65,65,65,65,65,65,65,65,65,65,65,x,x,x,x,x,x,x,x,x,x,65,x,x,x,x,x,x,x'{$ELSE}'?'{$ENDIF});
  P('PSGetInt', OpsFam5, {$IFDEF UNICODE}'x,65,65,65,65,65,65,65,65,x,x,x,x,65,65,65,x,x,x,x,x,x,x,65,x,x,x,x,x,x,65,65,65,65,65,65,65,65,x,x,x,x,65,65,65,x,x,x,x,x,x,x,65,x,x,x,x,x,x,x'{$ELSE}'?'{$ENDIF});
  P('PSGetAnsiString', OpsFam6, {$IFDEF UNICODE}'x,A,A,A,A,A,A,A,A,x,x,x,x,A,A,A,A,A,A,A,A,A,A,65,x,x,x,x,x,x,A,A,A,A,A,A,A,A,x,x,x,x,A,A,A,A,A,A,A,A,A,A,65,x,x,x,x,x,x,x'{$ELSE}'?'{$ENDIF});
  P('PSGetAnsiChar', OpsFam7, {$IFDEF UNICODE}'x,65,65,65,65,65,65,65,65,x,x,x,x,65,65,65,65,65,65,65,65,65,65,54,x,x,x,x,x,x,65,65,65,65,65,65,65,65,x,x,x,x,65,65,65,65,65,65,65,65,65,65,54,x,x,x,x,x,x,x'{$ELSE}'?'{$ENDIF});
  P('PSGetWideString', OpsFam8, {$IFDEF UNICODE}'x,A,A,A,A,A,A,A,A,x,x,x,x,A,A,A,A,A,A,A,A,A,A,65,x,x,x,x,x,x,A,A,A,A,A,A,A,A,x,x,x,x,A,A,A,A,A,A,A,A,A,A,65,x,x,x,x,x,x,x'{$ELSE}'?'{$ENDIF});
  P('PSGetWideChar', OpsFam9, {$IFDEF UNICODE}'x,65,65,65,65,65,65,65,65,x,x,x,x,65,65,65,65,65,65,65,65,65,65,54,x,x,x,x,x,x,65,65,65,65,65,65,65,65,x,x,x,x,65,65,65,65,65,65,65,65,65,65,54,x,x,x,x,x,x,x'{$ELSE}'?'{$ENDIF});
  P('PSGetUnicodeString', OpsFam10, {$IFDEF UNICODE}'x,A,A,A,A,A,A,A,A,x,x,x,x,A,A,A,A,A,A,A,A,A,A,65,x,x,x,x,x,x,A,A,A,A,A,A,A,A,x,x,x,x,A,A,A,A,A,A,A,A,A,A,65,x,x,x,x,x,x,x'{$ELSE}'?'{$ENDIF});
  P('PSGetString', OpsFam11, {$IFDEF UNICODE}'x,A,A,A,A,A,A,A,A,x,x,x,x,A,A,A,A,A,A,A,A,A,A,65,x,x,x,x,x,x,A,A,A,A,A,A,A,A,x,x,x,x,A,A,A,A,A,A,A,A,A,A,65,x,x,x,x,x,x,x'{$ELSE}'?'{$ENDIF});
  P('PSSetUInt', OpsFam12, {$IFDEF UNICODE}'66,66,66,66,66,66,66,66,66,66,66,66,66,B,B,B,no,no,no,no,no,no,no,66,no,no,no,no,no,66,66,66,66,66,66,66,66,66,66,66,66,66,B,B,B,no,no,no,no,no,no,no,66,no,no,no,no,no,no,no'{$ELSE}'?'{$ENDIF});
  P('PSSetInt64', OpsFam13, {$IFDEF UNICODE}'no,66,66,66,66,66,66,66,66,66,66,66,66,B,B,B,no,no,no,no,no,no,no,66,no,no,no,no,no,no,66,66,66,66,66,66,66,66,66,66,66,66,B,B,B,no,no,no,no,no,no,no,66,no,no,no,no,no,no,no'{$ELSE}'?'{$ENDIF});
  P('PSSetUInt64', OpsFam14, {$IFDEF UNICODE}'no,66,66,66,66,66,66,66,66,66,66,66,66,B,B,B,no,no,no,no,no,no,no,66,no,no,no,no,no,no,66,66,66,66,66,66,66,66,66,66,66,66,B,B,B,no,no,no,no,no,no,no,66,no,no,no,no,no,no,no'{$ELSE}'?'{$ENDIF});
  P('PSSetReal', OpsFam15, {$IFDEF UNICODE}'no,no,no,no,no,no,no,no,no,66,66,66,66,no,no,no,no,no,no,no,no,no,no,66,no,no,no,no,no,no,no,no,no,no,no,no,no,no,66,66,66,66,no,no,no,no,no,no,no,no,no,no,66,no,no,no,no,no,no,no'{$ELSE}'?'{$ENDIF});
  P('PSSetCurrency', OpsFam16, {$IFDEF UNICODE}'no,no,no,no,no,no,no,no,no,66,66,66,66,no,no,no,no,no,no,no,no,no,no,66,no,no,no,no,no,no,no,no,no,no,no,no,no,no,66,66,66,66,no,no,no,no,no,no,no,no,no,no,66,no,no,no,no,no,no,no'{$ELSE}'?'{$ENDIF});
  P('PSSetInt', OpsFam17, {$IFDEF UNICODE}'66,66,66,66,66,66,66,66,66,66,66,66,66,B,B,B,no,no,no,no,no,no,no,66,no,no,no,no,no,66,66,66,66,66,66,66,66,66,66,66,66,66,B,B,B,no,no,no,no,no,no,no,66,no,no,no,no,no,no,no'{$ELSE}'?'{$ENDIF});
  P('PSSetAnsiString', OpsFam18, {$IFDEF UNICODE}'no,no,no,no,no,no,no,no,no,no,no,no,no,B,B,B,B,B,B,B,no,no,no,B,no,no,no,no,no,no,no,no,no,no,no,no,no,no,no,no,no,no,B,B,B,B,B,B,B,no,no,no,B,no,no,no,no,no,no,no'{$ELSE}'?'{$ENDIF});
  P('PSSetWideString', OpsFam19, {$IFDEF UNICODE}'no,no,no,no,no,no,no,no,no,no,no,no,no,B,B,B,B,B,B,B,no,no,no,B,no,no,no,no,no,no,no,no,no,no,no,no,no,no,no,no,no,no,B,B,B,B,B,B,B,no,no,no,B,no,no,no,no,no,no,no'{$ELSE}'?'{$ENDIF});
  P('PSSetUnicodeString', OpsFam20, {$IFDEF UNICODE}'no,no,no,no,no,no,no,no,no,no,no,no,no,B,B,B,B,B,B,B,no,no,no,B,no,no,no,no,no,no,no,no,no,no,no,no,no,no,no,no,no,no,B,B,B,B,B,B,B,no,no,no,B,no,no,no,no,no,no,no'{$ELSE}'?'{$ENDIF});
  P('PSSetString', OpsFam21, {$IFDEF UNICODE}'no,no,no,no,no,no,no,no,no,no,no,no,no,B,B,B,B,B,B,B,no,no,no,B,no,no,no,no,no,no,no,no,no,no,no,no,no,no,no,no,no,no,B,B,B,B,B,B,B,no,no,no,B,no,no,no,no,no,no,no'{$ELSE}'?'{$ENDIF});
  P('PSSetObject', OpsFam22, {$IFDEF UNICODE}'x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,ok,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,ok,x,x,x,x,x,x'{$ELSE}'?'{$ENDIF});
  P('PSGetObject', OpsFam23, {$IFDEF UNICODE}'x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,nil,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,x,nil,x,x,x,x,x,x'{$ELSE}'?'{$ENDIF});
end;
