unit IFPSLib;

{ Compiled Pascal Script bytecode as an object model, with a reader and a writer that give back the bytes they
  read: builds 12 to 24, Ansi and Unicode, x86 and non-x86 Extended. A port of IFPSLib of IFPSTools.NET,
  (c) 2022 zc, MIT license, see README.md. Not one of the engine's units: it reads the file itself.

  The model keeps what the file holds: references are numbers (of a type, a function, a global), names,
  declarations and constant values are the stored bytes, so a script saved unchanged is the file it was. Only the
  jumps are instruction numbers, so that code can be edited; their offsets are worked out when saving. }

{$IFDEF FPC}{$MODE DELPHI}{$ENDIF}
{$R-}{$Q-}

interface

uses
  SysUtils;

const
  IFPSLowBuild = 12;
  IFPSHighBuild = 24;
  IFPSNone = $FFFFFFFF;          { no main proc; a starteh target that is not there }
  IFPSStackStart = $60000000;    { variable numbers: below $40000000 a global, from here up Var0.., below it the arguments }
  IFPSStackNeg = $40000000;

  { an instruction's operands }
  ofBad = 0;
  ofNone = 1;
  ofV = 2;          { a value }
  ofVV = 3;
  ofSubVV = 4;      { a second byte, two values: calculate }
  ofSubVVV = 5;     { compare }
  ofFunc = 6;       { a function's number }
  ofType = 7;       { a type's number }
  ofJump = 8;       { an offset }
  ofJumpV = 9;      { an offset, a value }
  ofEH = 10;        { four offsets }
  ofTypeVar = 11;   { a type's number and a variable's: setstacktype, before build 22 }
  ofVSub = 12;      { a value, a second byte: set flag }
  ofSub = 13;       { a second byte: pop exception handler }

type
  TIFPSBytes = array of Byte;
  TIFPSCards = array of Cardinal;
  EIFPSError = class(Exception);

  { a constant: the type's number and the bytes after it, a string's length too }
  TIFPSValue = record
    TypeNo: Cardinal;
    Data: TIFPSBytes;
  end;
  TIFPSValues = array of TIFPSValue;

  TIFPSAttribute = record
    Name: TIFPSBytes;
    Values: TIFPSValues;
  end;
  TIFPSAttributes = array of TIFPSAttribute;

  TIFPSType = class
  public
    BaseType: Byte;
    Exported: Boolean;
    ExportName: TIFPSBytes;
    Attributes: TIFPSAttributes;
    Name: TIFPSBytes;               { a class: its name; a procedure pointer: its parameter bits }
    Guid: array[0..15] of Byte;     { an interface }
    ElemType: Cardinal;             { an array }
    Size: Cardinal;                 { a static array: its length; a set: its bits }
    Start: Cardinal;                { a static array, since build 23 }
    Fields: TIFPSCards;             { a record: its fields' types }
    Layout: Cardinal;               { a record since build 24: 0 aligned, 1 packed, 2 and 3 a variant record so }
    Variants: TIFPSCards;           { layout 2 and 3: the structure of the variant parts }
  end;

  TIFPSOperand = record
    Kind: Byte;                     { 0 variable, 1 constant, 2 variable[number], 3 variable[variable] }
    Variable: Cardinal;
    Index: Cardinal;
    Value: TIFPSValue;
  end;

  TIFPSInstr = record
    Code: Byte;                     { cm_* }
    Sub: Byte;                      { the second byte of calculate, compare, set flag and pop handler }
    Num: Cardinal;                  { call: the function; pushtype and setstacktype: the type }
    Ops: array of TIFPSOperand;     { setstacktype: its variable, kind 0 }
    Targets: array[0..3] of Integer;{ a jump's instruction, starteh's four; the count of instructions is the end, -1 none }
  end;
  TIFPSCode = array of TIFPSInstr;

  TIFPSFunction = class
  public
    Flags: Byte;                    { 1 external, 2 a declaration (internal: exported), 4 attributes }
    Name: TIFPSBytes;               { external: the import name; internal: the export name }
    Decl: TIFPSBytes;               { external: the import declaration; internal: the export declaration }
    Attributes: TIFPSAttributes;
    Code: TIFPSCode;
    RawCode: TIFPSBytes;            { a body that does not decode, as it is; Code is empty then }
    RawError: string;               { why it does not; not written }
    Offset: Cardinal;               { where the body was read from, for a name; not written }
    function External: Boolean;
  end;

  TIFPSGlobal = record
    TypeNo: Cardinal;
    Flags: Byte;                    { 1 exported }
    Name: TIFPSBytes;
  end;

  TIFPSScript = class
  public
    Version: Cardinal;
    MainProc: Cardinal;
    ImportSize: Cardinal;           { the header's import table size, 0 }
    CharSize: Integer;              { the file's Char: 1 Ansi, 2 Unicode (a host with PS_NATIVESTRINGS on Delphi 2009 on) }
    ExtSize: Integer;               { the file's Extended: 10 x86, 8 non-x86 (Win64) }
    Types: array of TIFPSType;
    Functions: array of TIFPSFunction;
    Globals: array of TIFPSGlobal;
    constructor Create;
    destructor Destroy; override;
    procedure Clear;
    { reads with the given Char and Extended, raises EIFPSError on what does not fit; aRawBodies keeps a body
      that does not decode as RawCode }
    procedure Load(const B: TIFPSBytes; aCharSize, aExtSize: Integer; aRawBodies: Boolean = False);
    function Save: TIFPSBytes;
    function AddType(aBaseType: Byte): TIFPSType;
    function AddFunction(aFlags: Byte): TIFPSFunction;
    { the bytes of a constant of the type, from B[P]; raises EIFPSError for a type no constant has }
    function ValueLen(TypeNo: Cardinal; const B: TIFPSBytes; P, Limit: Integer): Integer;
    function BaseOf(TypeNo: Cardinal): Byte;
  end;

{ reads B; a Char size or Extended size of 0 is found out: the first of Ansi/x86, Ansi/non-x86, Unicode/x86 and
  Unicode/non-x86 that reads the whole file, then, when none does, the first that reads it with the bodies that
  do not decode as raw code }
function IFPSLoad(const B: TIFPSBytes; aCharSize: Integer = 0; aExtSize: Integer = 0): TIFPSScript;
function IFPSOpForm(Code: Byte; Version: Cardinal): Integer;
{ the bytes of an instruction }
function IFPSInstrLen(const I: TIFPSInstr; Version: Cardinal): Integer;
function IFPSReadFile(const FileName: string): TIFPSBytes;
procedure IFPSWriteFile(const FileName: string; const B: TIFPSBytes);
function IFPSSameBytes(const A, B: TIFPSBytes): Boolean;

implementation

uses
  Classes, uPSUtils;

{$IF PSCurrentBuildNo > IFPSHighBuild}
  {$MESSAGE ERROR 'IFPSLib knows the bytecode up to build 24: teach it the new build'}
{$IFEND}

function IFPSOpForm(Code: Byte; Version: Cardinal): Integer;
begin
  case Code of
    CM_A, cm_sp, cm_spc: Result := ofVV;
    CM_CA: Result := ofSubVV;
    CM_P, CM_PV, Cm_cv, cm_bn, cm_vm, cm_in, cm_inc, cm_dec: Result := ofV;
    CM_PO, Cm_R, cm_nop: Result := ofNone;
    Cm_C: Result := ofFunc;
    Cm_G, cm_fg, Cm_PG, Cm_P2G: Result := ofJump;
    Cm_CG, Cm_CNG: Result := ofJumpV;
    Cm_ST: if Version < 22 then Result := ofTypeVar else Result := ofBad;
    Cm_Pt: Result := ofType;
    CM_CO: Result := ofSubVVV;
    cm_sf: Result := ofVSub;
    cm_puexh: Result := ofEH;
    cm_poexh: Result := ofSub;
  else
    Result := ofBad;
  end;
end;

{ the highest second byte each form with one knows: calculate to 11 (11 a Variant's div, build 24), compare to 7,
  set flag to 1, pop handler to 4 (4 a jump leaving the frame) }
function SubMax(Code: Byte): Byte;
begin
  case Code of
    CM_CA: Result := 11;
    CM_CO: Result := 7;
    cm_sf: Result := 1;
  else
    Result := 4;
  end;
end;

function IFPSSameBytes(const A, B: TIFPSBytes): Boolean;
begin
  Result := (Length(A) = Length(B)) and ((Length(A) = 0) or CompareMem(@A[0], @B[0], Length(A)));
end;

function IFPSReadFile(const FileName: string): TIFPSBytes;
var
  F: TFileStream;
begin
  Result := nil;
  F := TFileStream.Create(FileName, fmOpenRead or fmShareDenyWrite);
  try
    SetLength(Result, F.Size);
    if Length(Result) > 0 then
      F.ReadBuffer(Result[0], Length(Result));
  finally
    F.Free;
  end;
end;

procedure IFPSWriteFile(const FileName: string; const B: TIFPSBytes);
var
  F: TFileStream;
begin
  F := TFileStream.Create(FileName, fmCreate);
  try
    if Length(B) > 0 then
      F.WriteBuffer(B[0], Length(B));
  finally
    F.Free;
  end;
end;

{ TIFPSFunction }

function TIFPSFunction.External: Boolean;
begin
  Result := Flags and 1 <> 0;
end;

{ TIFPSScript }

constructor TIFPSScript.Create;
begin
  inherited Create;
  Version := IFPSHighBuild;
  MainProc := IFPSNone;
  CharSize := 1;
  ExtSize := 10;
end;

destructor TIFPSScript.Destroy;
begin
  Clear;
  inherited Destroy;
end;

procedure TIFPSScript.Clear;
var
  i: Integer;
begin
  for i := 0 to High(Types) do
    Types[i].Free;
  for i := 0 to High(Functions) do
    Functions[i].Free;
  Types := nil;
  Functions := nil;
  Globals := nil;
end;

function TIFPSScript.AddType(aBaseType: Byte): TIFPSType;
begin
  Result := TIFPSType.Create;
  Result.BaseType := aBaseType;
  SetLength(Types, Length(Types) + 1);
  Types[High(Types)] := Result;
end;

function TIFPSScript.AddFunction(aFlags: Byte): TIFPSFunction;
begin
  Result := TIFPSFunction.Create;
  Result.Flags := aFlags;
  SetLength(Functions, Length(Functions) + 1);
  Functions[High(Functions)] := Result;
end;

function TIFPSScript.BaseOf(TypeNo: Cardinal): Byte;
begin
  if TypeNo >= Cardinal(Length(Types)) then
    raise EIFPSError.CreateFmt('type %d out of range', [TypeNo]);
  Result := Types[TypeNo].BaseType;
end;

function TIFPSScript.ValueLen(TypeNo: Cardinal; const B: TIFPSBytes; P, Limit: Integer): Integer;
var
  lUnit: Integer;
  n: Cardinal;
begin
  lUnit := 0;
  case BaseOf(TypeNo) of
    btU8, btS8, btAnsiChar: Result := 1;
    btChar: Result := CharSize;
    btU16, btS16, btWideChar: Result := 2;
    btU32, btS32, btProcPtr, btSingle: Result := 4;
    btS64, btU64, btDouble, btCurrency: Result := 8;
    btExtended: Result := ExtSize;
    btSet: Result := (Types[TypeNo].Size + 7) div 8;
    btString, btPChar: begin Result := 4; lUnit := CharSize; end;
    btAnsiString, btPAnsiChar: begin Result := 4; lUnit := 1; end;
    btWideString, btUnicodeString, btPWideChar: begin Result := 4; lUnit := 2; end;
  else
    raise EIFPSError.CreateFmt('type %d (base type %d) has no constants', [TypeNo, Types[TypeNo].BaseType]);
  end;
  if lUnit = 0 then
    Exit;
  if P + 4 > Limit then
    raise EIFPSError.CreateFmt('string length past the end at %d', [P]);
  Move(B[P], n, 4);
  if Int64(n) * lUnit > Limit - P - 4 then
    raise EIFPSError.CreateFmt('string of %d characters past the end at %d', [n, P]);
  Result := 4 + Integer(n) * lUnit;
end;

{ reading }

type
  TLoader = class
    B: TIFPSBytes;
    P, Lim: Integer;
    S: TIFPSScript;
    procedure Fail(const Msg: string);
    procedure Need(N: Int64);
    function U8: Byte;
    function U32: Cardinal;
    function Bytes(N: Int64): TIFPSBytes;
    function Chars(N: Int64): TIFPSBytes;
    function Variable: Cardinal;
    procedure Value(var V: TIFPSValue);
    procedure Attributes(var A: TIFPSAttributes);
    procedure LoadType(T: TIFPSType);
    procedure LoadFunction(F: TIFPSFunction; var aOfs, aLen: Cardinal);
    procedure Operand(var O: TIFPSOperand);
    procedure Body(F: TIFPSFunction; aLen: Integer);
  end;

procedure TLoader.Fail(const Msg: string);
begin
  raise EIFPSError.CreateFmt('%s at offset %d', [Msg, P]);
end;

procedure TLoader.Need(N: Int64);
begin
  if (N < 0) or (N > Lim - P) then
    Fail('unexpected end');
end;

function TLoader.U8: Byte;
begin
  Need(1);
  Result := B[P];
  Inc(P);
end;

function TLoader.U32: Cardinal;
begin
  Need(4);
  Move(B[P], Result, 4);
  Inc(P, 4);
end;

function TLoader.Bytes(N: Int64): TIFPSBytes;
var
  n32: Integer;
begin
  Result := nil;
  Need(N);
  n32 := Integer(N);
  SetLength(Result, n32);
  if n32 > 0 then
    Move(B[P], Result[0], n32);
  Inc(P, n32);
end;

function TLoader.Chars(N: Int64): TIFPSBytes;
begin
  Result := Bytes(N * S.CharSize);
end;

function TLoader.Variable: Cardinal;
begin
  Result := U32;
  if (Result < IFPSStackNeg) and (Result >= Cardinal(Length(S.Globals))) then
    Fail(Format('global %d out of range', [Result]));
end;

procedure TLoader.Value(var V: TIFPSValue);
begin
  V.TypeNo := U32;
  if V.TypeNo >= Cardinal(Length(S.Types)) then
    Fail(Format('type %d out of range', [V.TypeNo]));
  V.Data := Bytes(S.ValueLen(V.TypeNo, B, P, Lim));
end;

procedure TLoader.Attributes(var A: TIFPSAttributes);
var
  n, m, i, j: Cardinal;
begin
  n := U32;
  Need(Int64(n) * 8);
  SetLength(A, n);
  for i := 1 to n do
  begin
    A[i - 1].Name := Chars(U32);
    m := U32;
    Need(Int64(m) * 4);
    SetLength(A[i - 1].Values, m);
    for j := 1 to m do
      Value(A[i - 1].Values[j - 1]);
  end;
end;

procedure TLoader.LoadType(T: TIFPSType);
var
  b0: Byte;
  i, n: Cardinal;
begin
  b0 := U8;
  T.Exported := b0 and $80 <> 0;
  T.BaseType := b0 and $7F;
  case T.BaseType of
    btU8, btS8, btU16, btS16, btU32, btS32, btS64, btU64, btSingle, btDouble, btExtended, btCurrency,
    btString, btPointer, btPChar, btVariant, btChar, btWideString, btWideChar, btUnicodeString, btPWideChar,
    btAnsiChar, btAnsiString, btPAnsiChar: ;
    btClass, btProcPtr: T.Name := Chars(U32);
    btInterface:
      begin
        Need(16);
        Move(B[P], T.Guid, 16);
        Inc(P, 16);
      end;
    btSet: T.Size := U32;
    btArray, btStaticArray:
      begin
        T.ElemType := U32;
        if T.ElemType >= Cardinal(High(S.Types)) then
          Fail(Format('element type %d out of range', [T.ElemType]));
        if T.BaseType = btStaticArray then
        begin
          T.Size := U32;
          if S.Version >= 23 then
            T.Start := U32;
        end;
      end;
    btRecord:
      begin
        n := U32;
        Need(Int64(n) * 4);
        SetLength(T.Fields, n);
        for i := 1 to n do
        begin
          T.Fields[i - 1] := U32;
          if T.Fields[i - 1] >= Cardinal(High(S.Types)) then
            Fail(Format('field type %d out of range', [T.Fields[i - 1]]));
        end;
        if S.Version >= 24 then
        begin
          T.Layout := U32;
          if (T.Layout = 2) or (T.Layout = 3) then
          begin
            n := U32;
            Need(Int64(n) * 4);
            SetLength(T.Variants, n);
            for i := 1 to n do
              T.Variants[i - 1] := U32;
          end;
        end;
      end;
  else
    Fail(Format('unknown base type %d', [T.BaseType]));
  end;
  if T.Exported then
    T.ExportName := Chars(U32);
  if S.Version >= 21 then
    Attributes(T.Attributes);
end;

procedure TLoader.LoadFunction(F: TIFPSFunction; var aOfs, aLen: Cardinal);
begin
  F.Flags := U8;
  if F.Flags and not 7 <> 0 then
    Fail(Format('unknown function flags %d', [F.Flags]));
  if F.External then
  begin
    F.Name := Chars(U8);
    if F.Flags and 2 <> 0 then
      F.Decl := Chars(U32);
  end
  else
  begin
    aOfs := U32;
    aLen := U32;
    if F.Flags and 2 <> 0 then
    begin
      F.Name := Chars(U32);
      F.Decl := Chars(U32);
    end;
  end;
  if F.Flags and 4 <> 0 then
    Attributes(F.Attributes);
end;

procedure TLoader.Operand(var O: TIFPSOperand);
begin
  O.Kind := U8;
  case O.Kind of
    0: O.Variable := Variable;
    1: Value(O.Value);
    2: begin O.Variable := Variable; O.Index := U32; end;
    3: begin O.Variable := Variable; O.Index := Variable; end;
  else
    Fail(Format('unknown operand kind %d', [O.Kind]));
  end;
end;

procedure TLoader.Body(F: TIFPSFunction; aLen: Integer);
var
  lStart, lCount, i, j, k: Integer;
  lAt: array of Integer;    { the instruction starting at each offset of the body, -1 inside one }
  lRel: array of Int64;     { the targets as offsets, while reading }
  lForm: Integer;
  r: Cardinal;

  procedure Target(aSlot: Integer; aRel: Cardinal; aNoneOk: Boolean);
  begin
    if aNoneOk and (aRel = IFPSNone) then
      lRel[lCount * 4 + aSlot] := -1
    else
      lRel[lCount * 4 + aSlot] := Int64(P - lStart) + Int64(Integer(aRel));
  end;

begin
  lStart := P;
  Lim := P + aLen;
  SetLength(lAt, aLen + 1);
  for i := 0 to aLen do
    lAt[i] := -1;
  SetLength(lRel, 64);
  lCount := 0;
  while P < Lim do
  begin
    if lCount = Length(F.Code) then
    begin
      SetLength(F.Code, lCount * 2 + 16);
      SetLength(lRel, Length(F.Code) * 4);
    end;
    lAt[P - lStart] := lCount;
    for j := 0 to 3 do
      lRel[lCount * 4 + j] := -2;
    with F.Code[lCount] do
    begin
      Code := U8;
      lForm := IFPSOpForm(Code, S.Version);
      if lForm = ofBad then
        Fail(Format('unknown opcode %d', [Code]));
      if lForm in [ofSubVV, ofSubVVV, ofSub] then
      begin
        Sub := U8;
        if Sub > SubMax(Code) then
          Fail(Format('unknown second byte %d of opcode %d', [Sub, Code]));
      end;
      case lForm of
        ofV, ofVSub: SetLength(Ops, 1);
        ofVV, ofSubVV: SetLength(Ops, 2);
        ofSubVVV: SetLength(Ops, 3);
      end;
      for j := 0 to High(Ops) do
        Operand(Ops[j]);
      case lForm of
        ofVSub:
          begin
            Sub := U8;
            if Sub > SubMax(Code) then
              Fail(Format('unknown second byte %d of opcode %d', [Sub, Code]));
          end;
        ofFunc:
          begin
            Num := U32;
            if Num >= Cardinal(Length(S.Functions)) then
              Fail(Format('function %d out of range', [Num]));
          end;
        ofType, ofTypeVar:
          begin
            Num := U32;
            if Num >= Cardinal(Length(S.Types)) then
              Fail(Format('type %d out of range', [Num]));
            if lForm = ofTypeVar then
            begin
              SetLength(Ops, 1);
              Ops[0].Variable := Variable;
            end;
          end;
        ofJump: Target(0, U32, False);
        ofJumpV:
          begin
            r := U32;
            SetLength(Ops, 1);
            Operand(Ops[0]);
            Target(0, r, False);
          end;
        ofEH:
          begin
            Need(16);
            for j := 0 to 3 do
            begin
              Move(B[P + j * 4], r, 4);
              lRel[lCount * 4 + j] := r;
            end;
            Inc(P, 16);
            for j := 0 to 3 do
              Target(j, Cardinal(lRel[lCount * 4 + j]), True);
          end;
      end;
    end;
    Inc(lCount);
  end;
  SetLength(F.Code, lCount);
  lAt[aLen] := lCount;
  for i := 0 to lCount - 1 do
    for j := 0 to 3 do
    begin
      F.Code[i].Targets[j] := -1;
      if lRel[i * 4 + j] < 0 then
        Continue;   { -2 no target, -1 none }
      k := -1;
      if lRel[i * 4 + j] <= aLen then
        k := lAt[Integer(lRel[i * 4 + j])];
      if k < 0 then
        raise EIFPSError.CreateFmt('a jump of instruction %d of the body at %d goes to %d, not to an instruction',
          [i, lStart, lRel[i * 4 + j]]);
      F.Code[i].Targets[j] := k;
    end;
  Lim := Length(B);
end;

procedure TIFPSScript.Load(const B: TIFPSBytes; aCharSize, aExtSize: Integer; aRawBodies: Boolean);
var
  L: TLoader;
  lCounts: array[0..2] of Cardinal;
  lOfs, lLen: TIFPSCards;
  i: Integer;
begin
  Clear;
  CharSize := aCharSize;
  ExtSize := aExtSize;
  L := TLoader.Create;
  try
    L.B := B;
    L.S := Self;
    L.Lim := Length(B);
    if L.U32 <> PSValidHeader then
      L.Fail('not IFPS');
    Version := L.U32;
    if (Version < IFPSLowBuild) or (Version > IFPSHighBuild) then
      L.Fail(Format('build %d is not one of %d to %d', [Version, IFPSLowBuild, IFPSHighBuild]));
    for i := 0 to 2 do
    begin
      lCounts[i] := L.U32;
      if lCounts[i] > Cardinal(Length(B)) then
        L.Fail('count past the file');
    end;
    MainProc := L.U32;
    if (MainProc <> IFPSNone) and (MainProc >= lCounts[1]) then
      L.Fail(Format('main proc %d out of range', [MainProc]));
    ImportSize := L.U32;
    { a type's elements are types before it, its attributes may be of itself, as the runtime reads them }
    for i := 0 to Integer(lCounts[0]) - 1 do
      L.LoadType(AddType(0));
    SetLength(Functions, lCounts[1]);
    SetLength(lOfs, lCounts[1]);
    SetLength(lLen, lCounts[1]);
    for i := 0 to High(Functions) do
      Functions[i] := nil;
    for i := 0 to High(Functions) do
    begin
      Functions[i] := TIFPSFunction.Create;
      L.LoadFunction(Functions[i], lOfs[i], lLen[i]);
    end;
    SetLength(Globals, lCounts[2]);
    for i := 0 to High(Globals) do
    begin
      Globals[i].TypeNo := L.U32;
      if Globals[i].TypeNo >= Cardinal(Length(Types)) then
        L.Fail(Format('type %d out of range', [Globals[i].TypeNo]));
      Globals[i].Flags := L.U8;
      if Globals[i].Flags and not 1 <> 0 then
        L.Fail(Format('unknown global flags %d', [Globals[i].Flags]));
      if Globals[i].Flags and 1 <> 0 then
        Globals[i].Name := L.Chars(L.U32);
    end;
    { the bodies, one after the other in the order of the functions, as the compiler writes them }
    for i := 0 to High(Functions) do
      if not Functions[i].External then
      begin
        if lOfs[i] <> Cardinal(L.P) then
          L.Fail(Format('the body of function %d is at %d, not after the one before it', [i, lOfs[i]]));
        L.Need(lLen[i]);
        Functions[i].Offset := lOfs[i];
        if not aRawBodies then
          L.Body(Functions[i], lLen[i])
        else
          try
            L.Body(Functions[i], lLen[i]);
          except
            on E: EIFPSError do
            begin
              Functions[i].Code := nil;
              Functions[i].RawCode := Copy(B, lOfs[i], lLen[i]);
              Functions[i].RawError := E.Message;
              L.P := Integer(lOfs[i]) + Integer(lLen[i]);
              L.Lim := Length(B);
            end;
          end;
      end;
    if L.P <> Length(B) then
      L.Fail('bytes after the last body');
  finally
    L.Free;
  end;
end;

function IFPSLoad(const B: TIFPSBytes; aCharSize, aExtSize: Integer): TIFPSScript;
const
  cExt: array[0..1] of Integer = (10, 8);
var
  c, e, lRaw: Integer;
  lFirst: string;
begin
  lFirst := '';
  for lRaw := 0 to 1 do
    for c := 1 to 2 do
      if (aCharSize = 0) or (aCharSize = c) then
        for e := 0 to 1 do
          if (aExtSize = 0) or (aExtSize = cExt[e]) then
          begin
            Result := TIFPSScript.Create;
            try
              Result.Load(B, c, cExt[e], lRaw = 1);
              Exit;
            except
              on E: Exception do
              begin
                if lFirst = '' then
                  lFirst := E.Message;
                FreeAndNil(Result);
              end;
            end;
          end;
  raise EIFPSError.Create(lFirst);
end;

{ writing }

type
  TWriter = class
    B: TIFPSBytes;
    N: Integer;
    S: TIFPSScript;
    procedure Grow(aMore: Integer);
    procedure W8(V: Byte);
    procedure W32(V: Cardinal);
    procedure WB(const V: TIFPSBytes);
    procedure WChars(const V: TIFPSBytes);
    procedure Attributes(const A: TIFPSAttributes);
    procedure Operand(const O: TIFPSOperand);
    procedure Body(F: TIFPSFunction);
  end;

procedure TWriter.Grow(aMore: Integer);
begin
  if N + aMore > Length(B) then
    SetLength(B, (N + aMore) * 2 + 256);
end;

procedure TWriter.W8(V: Byte);
begin
  Grow(1);
  B[N] := V;
  Inc(N);
end;

procedure TWriter.W32(V: Cardinal);
begin
  Grow(4);
  Move(V, B[N], 4);
  Inc(N, 4);
end;

procedure TWriter.WB(const V: TIFPSBytes);
begin
  Grow(Length(V));
  if Length(V) > 0 then
    Move(V[0], B[N], Length(V));
  Inc(N, Length(V));
end;

{ a length in characters, then the characters }
procedure TWriter.WChars(const V: TIFPSBytes);
begin
  W32(Length(V) div S.CharSize);
  WB(V);
end;

procedure TWriter.Attributes(const A: TIFPSAttributes);
var
  i, j: Integer;
begin
  W32(Length(A));
  for i := 0 to High(A) do
  begin
    WChars(A[i].Name);
    W32(Length(A[i].Values));
    for j := 0 to High(A[i].Values) do
    begin
      W32(A[i].Values[j].TypeNo);
      WB(A[i].Values[j].Data);
    end;
  end;
end;

procedure TWriter.Operand(const O: TIFPSOperand);
begin
  W8(O.Kind);
  case O.Kind of
    1:
      begin
        W32(O.Value.TypeNo);
        WB(O.Value.Data);
      end;
    2, 3:
      begin
        W32(O.Variable);
        W32(O.Index);
      end;
  else
    W32(O.Variable);
  end;
end;

function OperandLen(const O: TIFPSOperand): Integer;
begin
  case O.Kind of
    1: Result := 5 + Length(O.Value.Data);
    2, 3: Result := 9;
  else
    Result := 5;
  end;
end;

function IFPSInstrLen(const I: TIFPSInstr; Version: Cardinal): Integer;
var
  j: Integer;
begin
  Result := 1;
  case IFPSOpForm(I.Code, Version) of
    ofSubVV, ofSubVVV, ofSub, ofVSub: Inc(Result);
    ofFunc, ofType, ofJump, ofJumpV: Inc(Result, 4);
    ofEH: Inc(Result, 16);
    ofTypeVar:
      begin
        Inc(Result, 8);
        Exit;
      end;
    ofBad: raise EIFPSError.CreateFmt('unknown opcode %d', [I.Code]);
  end;
  for j := 0 to High(I.Ops) do
    Inc(Result, OperandLen(I.Ops[j]));
end;

procedure TWriter.Body(F: TIFPSFunction);
var
  lAt: array of Integer;
  i, j, lForm: Integer;

  function Rel(aInstr, aSlot: Integer; aNoneOk: Boolean): Cardinal;
  var
    t: Integer;
  begin
    t := F.Code[aInstr].Targets[aSlot];
    if (t = -1) and aNoneOk then
      Result := IFPSNone
    else if (t < 0) or (t > Length(F.Code)) then
      raise EIFPSError.CreateFmt('a jump of instruction %d goes to instruction %d', [aInstr, t])
    else
      Result := Cardinal(lAt[t] - lAt[aInstr + 1]);
  end;

begin
  SetLength(lAt, Length(F.Code) + 1);
  lAt[0] := 0;
  for i := 0 to High(F.Code) do
    lAt[i + 1] := lAt[i] + IFPSInstrLen(F.Code[i], S.Version);
  for i := 0 to High(F.Code) do
    with F.Code[i] do
    begin
      lForm := IFPSOpForm(Code, S.Version);
      W8(Code);
      if lForm in [ofSubVV, ofSubVVV, ofSub] then
        W8(Sub);
      case lForm of
        ofTypeVar:
          begin
            W32(Num);
            W32(Ops[0].Variable);
          end;
        ofJumpV:
          begin
            W32(Rel(i, 0, False));
            Operand(Ops[0]);
          end;
      else
        for j := 0 to High(Ops) do
          Operand(Ops[j]);
      end;
      case lForm of
        ofVSub: W8(Sub);
        ofFunc, ofType: W32(Num);
        ofJump: W32(Rel(i, 0, False));
        ofEH:
          for j := 0 to 3 do
            W32(Rel(i, j, True));
      end;
    end;
end;

function TIFPSScript.Save: TIFPSBytes;
var
  W: TWriter;
  lAt: array of Integer;
  i, j, lStart: Integer;
  T: TIFPSType;
  F: TIFPSFunction;
begin
  W := TWriter.Create;
  try
    W.S := Self;
    W.W32(PSValidHeader);
    W.W32(Version);
    W.W32(Length(Types));
    W.W32(Length(Functions));
    W.W32(Length(Globals));
    W.W32(MainProc);
    W.W32(ImportSize);
    for i := 0 to High(Types) do
    begin
      T := Types[i];
      W.W8(T.BaseType or Ord(T.Exported) * $80);
      case T.BaseType of
        btClass, btProcPtr: W.WChars(T.Name);
        btInterface:
          begin
            W.Grow(16);
            Move(T.Guid, W.B[W.N], 16);
            Inc(W.N, 16);
          end;
        btSet: W.W32(T.Size);
        btArray: W.W32(T.ElemType);
        btStaticArray:
          begin
            W.W32(T.ElemType);
            W.W32(T.Size);
            if Version >= 23 then
              W.W32(T.Start);
          end;
        btRecord:
          begin
            W.W32(Length(T.Fields));
            for j := 0 to High(T.Fields) do
              W.W32(T.Fields[j]);
            if Version >= 24 then
            begin
              W.W32(T.Layout);
              if (T.Layout = 2) or (T.Layout = 3) then
              begin
                W.W32(Length(T.Variants));
                for j := 0 to High(T.Variants) do
                  W.W32(T.Variants[j]);
              end;
            end;
          end;
      end;
      if T.Exported then
        W.WChars(T.ExportName);
      if Version >= 21 then
        W.Attributes(T.Attributes);
    end;
    SetLength(lAt, Length(Functions));
    for i := 0 to High(Functions) do
    begin
      F := Functions[i];
      W.W8(F.Flags);
      if F.External then
      begin
        if Length(F.Name) div CharSize > 255 then
          raise EIFPSError.CreateFmt('the import name of function %d is longer than 255', [i]);
        W.W8(Length(F.Name) div CharSize);
        W.WB(F.Name);
        if F.Flags and 2 <> 0 then
          W.WChars(F.Decl);
      end
      else
      begin
        lAt[i] := W.N;
        W.W32(0);   { the body's offset and length, filled in below }
        W.W32(0);
        if F.Flags and 2 <> 0 then
        begin
          W.WChars(F.Name);
          W.WChars(F.Decl);
        end;
      end;
      if F.Flags and 4 <> 0 then
        W.Attributes(F.Attributes);
    end;
    for i := 0 to High(Globals) do
    begin
      W.W32(Globals[i].TypeNo);
      W.W8(Globals[i].Flags);
      if Globals[i].Flags and 1 <> 0 then
        W.WChars(Globals[i].Name);
    end;
    for i := 0 to High(Functions) do
      if not Functions[i].External then
      begin
        lStart := W.N;
        if Length(Functions[i].RawCode) > 0 then
          W.WB(Functions[i].RawCode)
        else
          W.Body(Functions[i]);
        Move(lStart, W.B[lAt[i]], 4);
        lStart := W.N - lStart;
        Move(lStart, W.B[lAt[i] + 4], 4);
      end;
    Result := Copy(W.B, 0, W.N);
  finally
    W.Free;
  end;
end;

end.
