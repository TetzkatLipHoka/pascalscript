{ The runtime as a host uses it: RunProc and its relatives, variables from outside, methods, Stop, Pause, Status,
  loading again, scripts calling scripts, exceptions in both directions, TPSStack, the conversion helpers, the lists of
  uPSUtils. Also what the other rt sections share: the host hooks of their tables and the bytecode builder. }

{ ---- hooks of the tables: names for the base types no standard name reaches on a Unicode compiler }
procedure RtCompBt(Sender: TPSPascalCompiler);
begin
  Sender.AddType('RtbChar', btChar);
  Sender.AddType('RtbPChar', btPChar);
end;

{ ---- running scripts from a test }
var
  GRtSteps: Integer = 0;

procedure RtStepGuard(Sender: TPSExec);
begin
  Inc(GRtSteps);
  if GRtSteps > 100000 then
    Sender.Stop;
end;

procedure RtRegSinks(E: TPSExec);
begin
  E.RegisterDelphiFunction(@RI, 'RI', cdRegister);
  E.RegisterDelphiFunction(@RU, 'RU', cdRegister);
  E.RegisterDelphiFunction(@RF, 'RF', cdRegister);
  E.RegisterDelphiFunction(@RS, 'RS', cdRegister);
  E.RegisterDelphiFunction(@RA, 'RA', cdRegister);
  E.RegisterDelphiFunction(@RW, 'RW', cdRegister);
  E.RegisterDelphiFunction(@RB, 'RB', cdRegister);
  E.RegisterDelphiFunction(@RC, 'RC', cdRegister);
  E.RegisterDelphiFunction(@RN, 'RN', cdRegister);
end;

function RtCompile(const Src: TbtString): TbtAnsiString;
var
  lObs: string;
begin
  Result := '';
  if not CompileOnly(Src, Result, lObs) then
    raise Exception.Create('does not compile: ' + lObs);
end;

{ a new executor with this section's hook, the script loaded }
function RtLoaded(const Src: TbtString): TPSExec;
var
  lData: TbtAnsiString;
begin
  lData := RtCompile(Src);
  Result := TPSExec.Create;
  RtRegSinks(Result);
  if Assigned(GExecHook) then
    GExecHook(Result);
  if not Result.LoadData(lData) then
  begin
    lData := TbtAnsiString(ErrName(Result.ExceptionCode));
    Result.Free;
    raise Exception.Create('does not load: ' + string(lData));
  end;
end;

{ ---- the builder of bytecode by hand }
const
  { the type table of RtImg, one global variable of each type: RtG(RtTInt) is the global of that type }
  RtTInt = 0; RtTU8 = 1; RtTStr = 2; RtTPtr = 3; RtTRec = 4; RtTArr = 5; RtTStat = 6; RtTSet = 7; RtTVar = 8; RtTProc = 9;
  RtTDbl = 10; RtTAStr = 11; RtTWStr = 12; RtTUStr = 13; RtTChar = 14; RtTS8 = 15; RtTU16 = 16; RtTS16 = 17; RtTU32 = 18;
  RtTS64 = 19; RtTU64 = 20; RtTSgl = 21; RtTExt = 22; RtTCur = 23; RtTPCh = 24; RtTPACh = 25; RtTPWCh = 26; RtTWCh = 27;
  RtTACh = 28; RtTRecS = 29; RtTArrS = 30; RtTInt2 = 31; RtTRecP = 32; RtTClass = 33; RtTStatP = 34; RtTIntf = 35; RtTypeCount = 36;
  { more globals behind those: a second one of a type }
  RtVRecP2 = RtTypeCount; RtVStatP2 = RtTypeCount + 1; RtVarCount = RtTypeCount + 2;
  RtNoVar = 1000;

function RtL(V: Cardinal): TbtAnsiString;
begin
  SetLength(Result, 4);
  Move(V, Result[1], 4);
end;

function RtB(V: Byte): TbtAnsiString;
begin
  SetLength(Result, 1);
  Result[1] := TbtAnsiChar(V);
end;

function RtBytes(const P; Len: Integer): TbtAnsiString;
begin
  SetLength(Result, Len);
  if Len > 0 then
    Move(P, Result[1], Len);
end;

{ the characters, each as wide as the engine's own, without and with their length }
function RtChars(const S: TbtString): TbtAnsiString;
begin
  SetLength(Result, Length(S) * SizeOf(TbtChar));
  if S <> '' then
    Move(S[1], Result[1], Length(Result));
end;

function RtName(const S: TbtString): TbtAnsiString;
begin
  Result := RtL(Length(S)) + RtChars(S);
end;

function RtWName(const S: WideString): TbtAnsiString;
var
  lRaw: TbtAnsiString;
begin
  SetLength(lRaw, Length(S) * 2);
  if S <> '' then
    Move(S[1], lRaw[1], Length(lRaw));
  Result := RtL(Length(S)) + lRaw;
end;

function RtANameL(const S: TbtAnsiString): TbtAnsiString;
begin
  Result := RtL(Length(S)) + S;
end;

function RtHdr(Types, Procs, Vars, Main: Cardinal; Build: Cardinal): TbtAnsiString;
begin
  Result := RtL(PSValidHeader) + RtL(Build) + RtL(Types) + RtL(Procs) + RtL(Vars) + RtL(Main) + RtL(0);
end;

{ an internal routine's table entry }
function RtProc(Offset, Len: Cardinal): TbtAnsiString;
begin
  Result := RtB(0) + RtL(Offset) + RtL(Len);
end;

{ a type of no parts, no attributes }
function RtTy(BaseType: Byte): TbtAnsiString;
begin
  Result := RtB(BaseType) + RtL(0);
end;

function RtStdType(Idx: Integer): TbtAnsiString;
begin
  case Idx of
    RtTInt: Result := RtTy(btS32);
    RtTU8: Result := RtTy(btU8);
    RtTStr: Result := RtTy(btString);
    RtTPtr: Result := RtTy(btPointer);
    RtTRec: Result := RtB(btRecord) + RtL(2) + RtL(RtTInt) + RtL(RtTU8) + RtL(1) + RtL(0);
    RtTArr: Result := RtB(btArray) + RtL(RtTInt) + RtL(0);
    RtTStat: Result := RtB(btStaticArray) + RtL(RtTInt) + RtL(2) + RtL(0) + RtL(0);
    RtTSet: Result := RtB(btSet) + RtL(16) + RtL(0);
    RtTVar: Result := RtTy(btVariant);
    RtTProc: Result := RtB(btProcPtr) + RtName(#0) + RtL(0);
    RtTDbl: Result := RtTy(btDouble);
    RtTAStr: Result := RtTy(btAnsiString);
    RtTWStr: Result := RtTy(btWideString);
    RtTUStr: Result := RtTy(btUnicodeString);
    RtTChar: Result := RtTy(btChar);
    RtTS8: Result := RtTy(btS8);
    RtTU16: Result := RtTy(btU16);
    RtTS16: Result := RtTy(btS16);
    RtTU32: Result := RtTy(btU32);
    RtTS64: Result := RtTy(btS64);
    RtTU64: Result := RtTy(btU64);
    RtTSgl: Result := RtTy(btSingle);
    RtTExt: Result := RtTy(btExtended);
    RtTCur: Result := RtTy(btCurrency);
    RtTPCh: Result := RtTy(btPChar);
    RtTPACh: Result := RtTy(btPAnsiChar);
    RtTPWCh: Result := RtTy(btPWideChar);
    RtTWCh: Result := RtTy(btWideChar);
    RtTACh: Result := RtTy(btAnsiChar);
    RtTRecS: Result := RtB(btRecord) + RtL(1) + RtL(RtTStr) + RtL(1) + RtL(0);
    RtTArrS: Result := RtB(btArray) + RtL(RtTStr) + RtL(0);
    RtTRecP: Result := RtB(btRecord) + RtL(1) + RtL(RtTPtr) + RtL(1) + RtL(0);
    RtTClass: Result := RtB(btClass) + RtName('TX') + RtL(0);
    RtTStatP: Result := RtB(btStaticArray) + RtL(RtTPtr) + RtL(2) + RtL(0) + RtL(0);
    RtTIntf: Result := RtB(btInterface) + RtL(1) + RtL(1) + RtL(1) + RtL(1) + RtL(0);
  else
    Result := RtTy(btS32);
  end;
end;

const
  RtHostFalseName = 'HOSTFALSE';

var
  { the imported routine of RtImg }
  GRtExtName: TbtString = RtHostFalseName;

{ an image of the standard types, one global of each. Routine 0 is the main routine, 1 the second code, 2 external HOSTFALSE }
function RtImg(const Main, Second: TbtAnsiString): TbtAnsiString;
var
  i: Integer;
  lTypes, lVars, lExt: TbtAnsiString;
  lOffset: Cardinal;
begin
  lTypes := '';
  for i := 0 to RtTypeCount - 1 do
    lTypes := lTypes + RtStdType(i);
  lVars := '';
  for i := 0 to RtTypeCount - 1 do
    lVars := lVars + RtL(i) + RtB(0);
  lVars := lVars + RtL(RtTRecP) + RtB(0) + RtL(RtTStatP) + RtB(0);
  lExt := RtB(1) + RtB(Length(GRtExtName)) + RtChars(GRtExtName);
  Result := RtHdr(RtTypeCount, 3, RtVarCount, 0, PSCurrentBuildNo) + lTypes;
  lOffset := Length(Result) + 2 * 9 + Cardinal(Length(lExt)) + Cardinal(Length(lVars));
  Result := Result + RtProc(lOffset, Length(Main)) + RtProc(lOffset + Cardinal(Length(Main)), Length(Second)) + lExt + lVars + Main + Second;
end;

{ operands: a global, a place on the stack from the base, a constant, a field or element by number and by variable }
function RtG(N: Cardinal): TbtAnsiString;
begin
  Result := RtB(0) + RtL(N);
end;

function RtSk(N: Longint): TbtAnsiString;
begin
  Result := RtB(0) + RtL(Cardinal(Longint(PSAddrStackStart) + N));
end;

function RtC32(V: Longint): TbtAnsiString;
begin
  Result := RtB(1) + RtL(RtTInt) + RtL(Cardinal(V));
end;

function RtCT(TypeNo: Cardinal; const Data: TbtAnsiString): TbtAnsiString;
begin
  Result := RtB(1) + RtL(TypeNo) + Data;
end;

function RtF(N, Field: Cardinal): TbtAnsiString;
begin
  Result := RtB(2) + RtL(N) + RtL(Field);
end;

function RtX(N, IdxVar: Cardinal): TbtAnsiString;
begin
  Result := RtB(3) + RtL(N) + RtL(IdxVar);
end;

function RtHostFalse(Caller: TPSExec; p: TPSExternalProcRec; Global, Stack: TPSStack): Boolean;
begin
  Result := False;
end;

{ ---- what the other rt sections' scripts are made of }
function RtRichScript1: TbtString;
begin
  Result :=
    'type TE = (e0, e1, e2); TR = record a: Integer; s: string; v: Variant; end;' + #10 +
    'TP = function(x: Integer): Integer; TA = array[1..3] of TR;' + #10 +
    'var gi: Integer; gs: string; ga: AnsiString; gw: WideString; gd: Double; ge: TE; gr: TR; gq: TA; gv: Variant;' + #10 +
    'gd2: array of array of Int64; gp: TP; gc: Char; gb: Byte; gset: set of TE; gcu: Currency; gx: Extended;' + #10 +
    'function F(x: Integer; const s: string; var v: Variant): Integer;' + #10 +
    'begin' + #10 +
    '  try' + #10 +
    '    Result := x + Length(s);' + #10 +
    '  except' + #10 +
    '    Result := -1;' + #10 +
    '  finally' + #10 +
    '    v := Result;' + #10 +
    '  end;' + #10 +
    'end;' + #10 +
    'function G(x: Integer): Integer;' + #10 +
    'begin' + #10 +
    '  Result := x * 2;' + #10 +
    'end;' + #10 +
    'begin' + #10 +
    '  gi := 1; gs := ''text''; ga := ''ansi''; gw := ''wide''; gd := 1.5; ge := e1; gr.s := ''f''; gq[1].a := 2;' + #10 +
    '  SetLength(gd2, 2); SetLength(gd2[1], 3); gd2[1][2] := 5000000000; gc := ''c''; gb := 200; gset := [e0, e2];' + #10 +
    '  gcu := 2.5; gx := 3.5; gp := @G;' + #10 +
    '  if ge in gset then gi := F(gi, gs, gv);' + #10 +
    '  for gi := 0 to 2 do gb := gb + 1;' + #10 +
    '  while gi > 0 do Dec(gi);' + #10 +
    '  gs := gs + ''x'' + IntToStr(gi);' + #10 +
    '  RI(gp(gi));' + #10 +
    'end.';
end;

{ each base type with a constant of it, as a parameter default and in an expression }
function RtRichScript2: TbtString;
begin
  Result :=
    'const CI = 5; CS = ''abc''; CD = 1.5; CC = ''x''; CB = True;' + #10 +
    'var a1: Byte; a2: ShortInt; a3: Word; a4: SmallInt; a5: Cardinal; a6: Integer; a7: Int64; a8: UInt64;' + #10 +
    'a9: Single; a10: Double; a11: Extended; a12: Currency; a13: string; a14: AnsiString; a15: WideString; a16: UnicodeString;' + #10 +
    'a17: Char; a18: AnsiChar; a19: WideChar; a20: PChar; a21: PAnsiChar; a22: PWideChar; a23: Variant; a24: Boolean;' + #10 +
    'a25: set of Byte; a26: array of Integer; a27: array[0..1] of string; a28: tbtString;' + #10 +
    'begin' + #10 +
    '  a1 := 200; a2 := -5; a3 := 60000; a4 := -300; a5 := 4000000000; a6 := -7; a7 := 5000000000; a8 := 6000000000;' + #10 +
    '  a9 := 1.5; a10 := 2.5; a11 := 3.5; a12 := 4.5; a13 := ''s''; a14 := ''a''; a15 := ''w''; a16 := ''u'';' + #10 +
    '  a17 := ''c''; a18 := ''d''; a19 := ''e''; a20 := ''p''; a21 := ''q''; a22 := ''r''; a23 := 1; a24 := True;' + #10 +
    '  a25 := [1, 200]; SetLength(a26, 2); a26[1] := CI; a27[0] := CS; a28 := ''t''; a10 := CD; a13 := CC; a24 := CB;' + #10 +
    'end.';
end;

{ control flow of each kind, what the disassembler reads }
function RtRichScript3: TbtString;
begin
  Result :=
    'type TE = (e0, e1); TF = procedure(x: Integer);' + #10 +
    'var i, j: Integer; b: Boolean; s: set of TE; e: TE; p: TF; d: Double; v: Variant;' + #10 +
    'procedure Q(x: Integer); begin i := x; end;' + #10 +
    'procedure R(var x: Integer; y: string);' + #10 +
    'begin' + #10 +
    '  x := x + Length(y);' + #10 +
    '  try' + #10 +
    '    x := x div (x - x);' + #10 +
    '  except' + #10 +
    '    Inc(x);' + #10 +
    '  end;' + #10 +
    'end;' + #10 +
    'begin' + #10 +
    '  i := 1 + 2 - 3 * 4 div 5 mod 6; j := i shl 1 shr 1 and 7 or 8 xor 9;' + #10 +
    '  b := i >= j; b := i <= j; b := i > j; b := i < j; b := i <> j; b := i = j;' + #10 +
    '  b := e in s; b := not b; i := not i; i := -i; d := -d;' + #10 +
    '  for i := 1 to 3 do j := j + i;' + #10 +
    '  for i := 3 downto 1 do Dec(j);' + #10 +
    '  while b do b := False;' + #10 +
    '  repeat b := True; until b;' + #10 +
    '  if b then j := 1 else j := 2;' + #10 +
    '  case j of 1: j := 3; 2: j := 4; else j := 5; end;' + #10 +
    '  p := @Q; p(1); R(i, ''a'');' + #10 +
    '  try i := 1; finally i := 2; end;' + #10 +
    '  try try i := 1; finally i := 2; end; except i := 3; end;' + #10 +
    '  v := 1; v := v + 1;' + #10 +
    'end.';
end;

{ ---- exceptions a host raises }
type
  ERtOwn = class(Exception);

procedure RtRaise(Kind: Integer);
begin
  case Kind of
    0: raise Exception.Create('plain');
    1: raise EDivByZero.Create('div');
    2: raise EZeroDivide.Create('zero');
    3: raise EOverflow.Create('over');
    4: raise EPSException.Create('ps', nil, 7, 8);
    5: raise TObject.Create;
    6: raise ERtOwn.Create('own');
    7: raise EInvalidOp.Create('invalid');
  end;
end;

function RtFailing(Caller: TPSExec; p: TPSExternalProcRec; Global, Stack: TPSStack): Boolean;
begin
  case NativeUInt(p.Ext1) of
    0: Result := False;
    1: begin Caller.CMD_Err(erCustomError, 'reported'); Result := False; end;
    2: begin Caller.CMD_Err(erCustomError, 'reported and true'); Result := True; end;
  else
    begin Result := True; raise Exception.Create('from the routine'); end;
  end;
end;

var
  GRtExec: TPSExec = nil;

{ into the running script, by name }
function RtCallBack(const Name: string; X: Integer): Integer;
begin
  Result := GRtExec.RunProcPN([X], TbtString(Name));
end;

procedure RtPauseAndStopNow;
begin
  GRtExec.Pause;
  GRtExec.Stop;
end;

procedure RtKeepObject;
begin
  GRtExec.ExceptionObject := TObject.Create;
end;

function RtLastClass: string;
begin
  if GRtExec.LastExObject = nil then
    Result := 'nil'
  else
    Result := GRtExec.LastExObject.ClassName;
end;

function RtCStd(A, B: Integer): Integer; stdcall;
begin
  Result := A - B;
end;

function RtCCdecl(A, B: Integer): Integer; cdecl;
begin
  Result := A - B;
end;

function RtCPascal(A, B: Integer): Integer; pascal;
begin
  Result := A - B;
end;

function RtCSafe(A, B: Integer): Integer; safecall;
begin
  Result := A - B;
end;

function RtStatus: Integer;
begin
  Result := Ord(GRtExec.Status);
end;

procedure RtStopNow;
begin
  GRtExec.Stop;
end;

procedure RtPauseNow;
begin
  GRtExec.Pause;
end;

{ another executor runs another script }
function RtInner(const Src: string): Integer;
var
  E: TPSExec;
begin
  E := RtLoaded(TbtString(Src));
  try
    E.RunScript;
    Result := Ord(E.ExceptionCode);
  finally
    E.Free;
  end;
end;

type
  TRtM = function(X: Integer): Integer of object;
  TRtMS = function(const S: string; X: Double): string of object;
  TRtN = procedure(Sender: Cardinal) of object;
  TRtV = procedure(var X: Integer) of object;
  TRtHost = class
    Add: Integer;
    function Plus(X: Integer): Integer;
    function Bad(X: Integer): Integer;
    procedure Note;
  end;

function TRtHost.Plus(X: Integer): Integer;
begin
  Result := X + Add;
end;

procedure TRtHost.Note;
begin
  Add := Add + 100;
end;

function TRtHost.Bad(X: Integer): Integer;
begin
  raise Exception.Create('from the method');
end;

procedure RtHostComp(Sender: TPSPascalCompiler);
begin
  RtCompBt(Sender);
  Sender.AddDelphiFunction('procedure RtRaise(Kind: Integer)');
  Sender.AddDelphiFunction('function RtCallBack(const Name: string; X: Integer): Integer');
  Sender.AddDelphiFunction('function RtStatus: Integer');
  Sender.AddDelphiFunction('procedure RtStopNow');
  Sender.AddDelphiFunction('procedure RtPauseNow');
  Sender.AddDelphiFunction('procedure RtPauseAndStopNow');
  Sender.AddDelphiFunction('function RtLastClass: string');
  Sender.AddDelphiFunction('procedure RtKeepObject');
  Sender.AddDelphiFunction('function RtCStd(A, B: Integer): Integer');
  Sender.AddDelphiFunction('function RtCCdecl(A, B: Integer): Integer');
  Sender.AddDelphiFunction('function RtCPascal(A, B: Integer): Integer');
  Sender.AddDelphiFunction('function RtCSafe(A, B: Integer): Integer');
  Sender.AddDelphiFunction('function RtInner(const Src: string): Integer');
  Sender.AddDelphiFunction('function RtPlus(X: Integer): Integer');
  Sender.AddDelphiFunction('function GetFileSize(const FileName: string): Int64');
  Sender.AddFunction('procedure RtFalse');
  Sender.AddFunction('procedure RtReported');
  Sender.AddFunction('procedure RtReportedTrue');
  Sender.AddFunction('procedure RtRaising');
  Sender.AddTypeS('TRtProc', 'procedure(Kind: Integer)');
  Sender.AddTypeS('TRtF0', 'procedure');
end;

var
  GRtHostObj: TRtHost = nil;

procedure RtHostExec(E: TPSExec);
begin
  GRtExec := E;
  GRtExec := E;
  E.RegisterDelphiFunction(@RtRaise, 'RtRaise', cdRegister);
  E.RegisterDelphiFunction(@RtCallBack, 'RtCallBack', cdRegister);
  E.RegisterDelphiFunction(@RtStatus, 'RtStatus', cdRegister);
  E.RegisterDelphiFunction(@RtStopNow, 'RtStopNow', cdRegister);
  E.RegisterDelphiFunction(@RtPauseNow, 'RtPauseNow', cdRegister);
  E.RegisterDelphiFunction(@RtPauseAndStopNow, 'RtPauseAndStopNow', cdRegister);
  E.RegisterDelphiFunction(@RtLastClass, 'RtLastClass', cdRegister);
  E.RegisterDelphiFunction(@RtKeepObject, 'RtKeepObject', cdRegister);
  E.RegisterDelphiFunction(@RtCStd, 'RtCStd', cdStdCall);
  E.RegisterDelphiFunction(@RtCCdecl, 'RtCCdecl', cdCdecl);
  E.RegisterDelphiFunction(@RtCPascal, 'RtCPascal', cdPascal);
  E.RegisterDelphiFunction(@RtCSafe, 'RtCSafe', cdSafeCall);
  E.RegisterDelphiFunction(@RtInner, 'RtInner', cdRegister);
  E.RegisterDelphiMethod(GRtHostObj, @TRtHost.Plus, 'RtPlus', cdRegister);
  E.RegisterFunctionName('RtFalse', RtFailing, Pointer(0), nil);
  E.RegisterFunctionName('RtReported', RtFailing, Pointer(1), nil);
  E.RegisterFunctionName('RtReportedTrue', RtFailing, Pointer(2), nil);
  E.RegisterFunctionName('RtRaising', RtFailing, Pointer(3), nil);
end;

procedure RtShortCircuit(Sender: TPSPascalCompiler);
begin
  Sender.BooleanShortCircuit := True;
end;

{ ---- float mask: both answers of an operation that depends on it }
procedure RtWithRaisingFloats(const Src: TbtString);
var
  lOld: TFPUExceptionMask;
  lObs: string;
begin
  lOld := GetExceptionMask;
  { Free Pascal names an SSE exception by the status flags of MXCSR: a flag an earlier masked
    operation of another test left (ops_float.round past masked) would name the next one, so
    they go first; ClearExceptions of 3.2.2 clears the x87's only (measured on Win64) }
  {$IFDEF FPC}ClearExceptions(False);{$IFDEF CPUX64} SetMXCSR(GetMXCSR and not $3F);{$ENDIF}{$ENDIF}
  { as Delphi 7's default }
  SetExceptionMask([exDenormalized, exUnderflow, exPrecision]);
  try
    lObs := Observe(Src);
  finally
    SetExceptionMask(lOld);
  end;
  GOut := lObs;
end;

var
  GRtSrc: TbtString = '';

procedure RtRaisingFloatsRun;
begin
  RtWithRaisingFloats(GRtSrc);
end;

procedure RtFloatTest(const Name: string; const Src: TbtString; const Want: string);
begin
  GRtSrc := Src;
  P(Name, RtRaisingFloatsRun, Want);
end;

{ ---- RunProc and its relatives }
const
  RtSrcProcs: TbtString =
    'function FI(x: Integer): Integer; begin Result := x + 1; end;' + #10 +
    'function FU8(x: Byte): Byte; begin Result := x + 1; end;' + #10 +
    'function FS8(x: ShortInt): ShortInt; begin Result := x - 1; end;' + #10 +
    'function FU16(x: Word): Word; begin Result := x + 1; end;' + #10 +
    'function FS16(x: SmallInt): SmallInt; begin Result := x - 1; end;' + #10 +
    'function FU32(x: Cardinal): Cardinal; begin Result := x + 1; end;' + #10 +
    'function FS64(x: Int64): Int64; begin Result := x + 1; end;' + #10 +
    'function FU64(x: UInt64): UInt64; begin Result := x + 1; end;' + #10 +
    'function FSg(x: Single): Single; begin Result := x * 2; end;' + #10 +
    'function FDb(x: Double): Double; begin Result := x * 2; end;' + #10 +
    'function FEx(x: Extended): Extended; begin Result := x * 2; end;' + #10 +
    'function FCu(x: Currency): Currency; begin Result := x * 2; end;' + #10 +
    'function FSt(x: string): string; begin Result := x + ''!''; end;' + #10 +
    'function FAn(x: AnsiString): AnsiString; begin Result := x + ''!''; end;' + #10 +
    'function FWi(x: WideString): WideString; begin Result := x + ''!''; end;' + #10 +
    'function FUn(x: UnicodeString): UnicodeString; begin Result := x + ''!''; end;' + #10 +
    'function FBt(x: tbtString): tbtString; begin Result := x + ''!''; end;' + #10 +
    'function FCh(x: Char): Char; begin Result := x; end;' + #10 +
    'function FAc(x: AnsiChar): AnsiChar; begin Result := x; end;' + #10 +
    'function FWc(x: WideChar): WideChar; begin Result := x; end;' + #10 +
    'function FBo(x: Boolean): Boolean; begin Result := not x; end;' + #10 +
    'function FVa(x: Variant): Variant; begin Result := x; end;' + #10 +
    'function FEn(x: TRtE): TRtE; begin Result := x; end;' + #10;
  RtSrcProcs2: TbtString =
    'function FPc(x: PChar): PChar; begin Result := x; end;' + #10 +
    'function FPa(x: PAnsiChar): PAnsiChar; begin Result := x; end;' + #10 +
    'function FPw(x: PWideChar): PWideChar; begin Result := x; end;' + #10 +
    'function FAr(n: Integer): array of Integer; var i: Integer; begin SetLength(Result, n); for i := 0 to n - 1 do Result[i] := i * 2; end;' + #10 +
    'function FAs(n: Integer): array of string; var i: Integer; begin SetLength(Result, n); for i := 0 to n - 1 do Result[i] := IntToStr(i); end;' + #10 +
    'function FSa(n: Integer): TRtS; begin Result[0] := n; Result[1] := n + 1; end;' + #10 +
    'function FAa(a: array of Integer): Integer; var i: Integer; begin Result := 0; for i := 0 to Length(a) - 1 do Result := Result + a[i]; end;' + #10 +
    'function FRc(n: Integer): TRtR; begin Result.a := n; end;' + #10 +
    'function FAr2(n: Integer): array of TRtR; begin SetLength(Result, n); end;' + #10 +
    'function FDt(x: TDateTime): TDateTime; begin Result := x; end;' + #10 +
    'function FPr(n: Integer): TRtP; begin Result := nil; end;' + #10 +
    'procedure PNo; begin RI(1); end;' + #10 +
    'procedure PTwo(a: Integer; b: string); begin RI(a); RS(b); end;' + #10 +
    'procedure PVr(var a: Integer; var b: string); begin a := a + 1; b := b + ''!''; end;' + #10 +
    'procedure PBoom; begin RaiseException(erCustomError, ''boom''); end;' + #10 +
    'procedure PNative(k: Integer); begin RtRaise(k); end;' + #10 +
    'function PDiv(x: Integer): Integer; begin Result := 1 div x; end;' + #10;
  RtSrcProcsHead: TbtString =
    'type TRtE = (re0, re1); TRtS = array[0..1] of Integer; TRtR = record a: Integer; end; TRtP = procedure; TDateTime = Double;' + #10 +
    'var gi: Integer; gs: string; gd: Double; ga: AnsiString; gw: WideString; gv: Variant; gb: Boolean; gc: Char; gr: TRtR; gl: array of Integer; gu: UInt64; gl64: Int64; gcur: Currency;' + #10;

function RtProcsScript: TbtString;
begin
  Result := RtSrcProcsHead + RtSrcProcs + RtSrcProcs2 + 'begin' + #10 + 'gi := 42;' + #10 + 'end.';
end;

function RtVarText(const V: Variant): string;
begin
  case TVarData(V).VType of
    varEmpty: Result := '<empty>';
    varNull: Result := '<null>';
    varSingle, varDouble, varCurrency, varDate: Result := IntToStr(Round(Extended(V) * 100)) + '/100';
    varBoolean: if V then Result := 'T' else Result := 'F';
  else
    if VarIsArray(V) then
    begin
      Result := '[' + IntToStr(VarArrayLowBound(V, 1)) + '..' + IntToStr(VarArrayHighBound(V, 1)) + ']';
      if VarArrayHighBound(V, 1) >= 0 then
        Result := Result + VarToStr(V[VarArrayHighBound(V, 1)]);
    end
    else
      Result := VarToStr(V);
  end;
end;

procedure RtCallOk(E: TPSExec; const Name: TbtString; const Args: array of Variant);
begin
  try
    RN(RtVarText(E.RunProcPN(Args, Name)));
  except
    on X: Exception do
      RN('!' + X.ClassName + ':' + X.Message);
  end;
end;

procedure RtRunProcPAll;
var
  E: TPSExec;
begin
  E := RtLoaded(RtProcsScript);
  try
    E.RunScript;
    RtCallOk(E, 'FI', [5]);
    RtCallOk(E, 'fi', [6]);
    RtCallOk(E, 'FU8', [255]);
    RtCallOk(E, 'FS8', [-128]);
    RtCallOk(E, 'FU16', [65535]);
    RtCallOk(E, 'FS16', [-32768]);
    RtCallOk(E, 'FU32', [2000000000]);
    RtCallOk(E, 'FS64', [2000000000]);
    RtCallOk(E, 'FSG', [1.5]);
    RtCallOk(E, 'FDB', [1.5]);
    RtCallOk(E, 'FEX', [1.5]);
    RtCallOk(E, 'FCU', [1.5]);
    RtCallOk(E, 'FST', ['a']);
    RtCallOk(E, 'FAN', ['a']);
    RtCallOk(E, 'FWI', ['a']);
    RtCallOk(E, 'FUN', ['a']);
    RtCallOk(E, 'FBT', ['a']);
    RtCallOk(E, 'FCH', ['q']);
    RtCallOk(E, 'FAC', ['q']);
    RtCallOk(E, 'FWC', ['q']);
    RtCallOk(E, 'FBO', [True]);
    RtCallOk(E, 'FVA', ['v']);
    RtCallOk(E, 'FVA', [Null]);
    RtCallOk(E, 'FEN', [1]);
    RtCallOk(E, 'FPC', ['p']);
    RtCallOk(E, 'FPA', ['p']);
    RtCallOk(E, 'FPW', ['p']);
    RtCallOk(E, 'FDT', [1.5]);
    RtCallOk(E, 'PNO', []);
    RtCallOk(E, 'PTWO', [7, 'x']);
  finally
    E.Free;
  end;
end;

procedure RtRunProcPArrays;
var
  E: TPSExec;
  lArr: Variant;
begin
  E := RtLoaded(RtProcsScript);
  try
    E.RunScript;
    RtCallOk(E, 'FAR', [3]);
    RtCallOk(E, 'FAR', [0]);
    RtCallOk(E, 'FAS', [2]);
    RtCallOk(E, 'FSA', [4]);
    { what no Variant can hold answers Null }
    RtCallOk(E, 'FRC', [1]);
    RtCallOk(E, 'FPR', [1]);
    lArr := VarArrayCreate([0, 2], varVariant);
    lArr[0] := 1;
    lArr[1] := 2;
    lArr[2] := 3;
    RtCallOk(E, 'FAA', [lArr]);
    RtCallOk(E, 'FAA', [5]);
    { an array of what no Variant holds }
    RtCallOk(E, 'FAR2', [1]);
  finally
    E.Free;
  end;
end;

procedure RtRunProcPBad;
var
  E: TPSExec;
  lArgs: array[0..0] of Variant;
begin
  E := RtLoaded(RtProcsScript);
  try
    E.RunScript;
    { too many, too few, not convertible, unknown, past the table, an imported routine, no such number }
    RtCallOk(E, 'FI', [1, 2]);
    RtCallOk(E, 'FI', []);
    RtCallOk(E, 'PTWO', [1]);
    RtCallOk(E, 'FI', ['x']);
    RtCallOk(E, 'NOSUCH', [1]);
    try
      E.RunProcP([1], E.GetProcCount);
    except
      on X: Exception do
        RN('!' + X.ClassName + ':' + X.Message);
    end;
    try
      lArgs[0] := 1;
      E.RunProcPVar(lArgs, E.GetProcCount);
    except
      on X: Exception do
        RN('!' + X.ClassName + ':' + X.Message);
    end;
    { and the executor goes on }
    RtCallOk(E, 'FI', [1]);
    { an error of the routine reaches the caller, the routine is callable again }
    RtCallOk(E, 'PBOOM', []);
    RtCallOk(E, 'PDIV', [0]);
    RtCallOk(E, 'PDIV', [1]);
    RtCallOk(E, 'PNATIVE', [0]);
    RtCallOk(E, 'PNATIVE', [1]);
    RtCallOk(E, 'PNATIVE', [4]);
    RtCallOk(E, 'PNATIVE', [6]);
    RtCallOk(E, 'FI', [1]);
  finally
    E.Free;
  end;
end;

procedure RtRunProcPVarRun;
var
  E: TPSExec;
  lArgs: array[0..1] of Variant;
  lOne: array[0..0] of Variant;
  lArgs2: array of Variant;
begin
  E := RtLoaded(RtProcsScript);
  try
    E.RunScript;
    lArgs[0] := 1;
    lArgs[1] := 'a';
    E.RunProcPVar(lArgs, E.GetProc('PVR'));
    RN(RtVarText(lArgs[0]));
    RN(RtVarText(lArgs[1]));
    lArgs[0] := 5;
    RN(RtVarText(E.RunProcPVar(lArgs, E.GetProc('PTWO'))));
    try
      E.RunProcPVar(lArgs, E.GetProc('PNO'));
    except
      on X: Exception do
        RN(X.Message);
    end;
    try
      E.RunProcPVar(lArgs, E.GetProc('FI'));
    except
      on X: Exception do
        RN(X.Message);
    end;
    lArgs[0] := 'x';
    lArgs[1] := 1;
    try
      E.RunProcPVar(lArgs, E.GetProc('PVR'));
    except
      on X: Exception do
        RN(X.Message);
    end;
    { a function: its value is what it answers, its argument comes back }
    lOne[0] := 20;
    RN(RtVarText(E.RunProcPVar(lOne, E.GetProc('FI'))));
    RN(RtVarText(lOne[0]));
    { what no Variant holds answers Null }
    lOne[0] := 1;
    RN(RtVarText(E.RunProcPVar(lOne, E.GetProc('FRC'))));
    { an error of the routine reaches the caller }
    try
      E.RunProcPVar(lArgs2, E.GetProc('PBOOM'));
    except
      on X: Exception do
        RN(X.Message);
    end;
  finally
    E.Free;
  end;
end;

{ RunProc itself, with a list the host made }
procedure RtRunProcList;
var
  E: TPSExec;
  L: TPSList;
  lRes, lArg: PPSVariant;
begin
  E := TPSExec.Create;
  L := TPSList.Create;
  try
    RB(E.RunProc(nil, 0));
    RB(E.RunProc(L, 0));
  finally
    L.Free;
    E.Free;
  end;
  E := RtLoaded(RtProcsScript);
  L := TPSList.Create;
  try
    E.RunScript;
    { past the table }
    RB(E.RunProc(L, E.GetProcCount));
    RN(ErrName(E.ExceptionCode));
    { a nil in the list: nothing is run, nothing stays }
    L.Add(nil);
    RB(E.RunProc(L, E.GetProc('PNO')));
    L.Clear;
    lArg := CreateHeapVariant(E.FindType2(btS32));
    L.Add(lArg);
    L.Add(nil);
    RB(E.RunProc(L, E.GetProc('FI')));
    RI(E.GetVarCount);
    L.Clear;
    DestroyHeapVariant(lArg);
    { no parameters }
    RB(E.RunProc(nil, E.GetProc('PNO')));
    { a parameter and a result: the result last }
    lArg := CreateHeapVariant(E.FindType2(btS32));
    lRes := CreateHeapVariant(E.FindType2(btS32));
    L.Add(lArg);
    L.Add(lRes);
    VSetInt(lArg, 20);
    RB(E.RunProc(L, E.GetProc('FI')));
    RI(VGetInt(lRes));
    { the same by a pointer in the list }
    L.Clear;
    DestroyHeapVariant(lArg);
    DestroyHeapVariant(lRes);
    { a routine that raises answers False, and says so }
    RB(E.RunProc(nil, E.GetProc('PBOOM')));
    RN(ErrName(E.ExceptionCode));
    RS(string(E.ExceptionString));
    { and then runs again }
    RB(E.RunProc(nil, E.GetProc('PNO')));
    RN(ErrName(E.ExceptionCode));
  finally
    L.Free;
    E.Free;
  end;
end;

{ an imported routine by number, each of its ways to end }
procedure RtRunProcExternal;
var
  E: TPSExec;

  procedure One(const Name: TbtString);
  var
    lNo: Cardinal;
  begin
    lNo := E.GetProc(Name);
    if lNo = InvalidVal then
    begin
      RN('no ' + string(Name));
      Exit;
    end;
    RB(E.RunProc(nil, lNo));
    RN(ErrName(E.ExceptionCode));
    if E.ExceptionCode <> erNoError then
      RS(string(E.ExceptionString));
    E.Clear;
  end;

  function Fresh: TPSExec;
  begin
    Result := RtLoaded(
      'procedure Any; begin RtFalse; RtReported; RtReportedTrue; RtRaising; end;' + #10 +
      'begin end.');
  end;

begin
  E := Fresh;
  try
    One('RTFALSE');
  finally
    E.Free;
  end;
  E := Fresh;
  try
    One('RTREPORTED');
  finally
    E.Free;
  end;
  E := Fresh;
  try
    One('RTREPORTEDTRUE');
  finally
    E.Free;
  end;
  E := Fresh;
  try
    One('RTRAISING');
  finally
    E.Free;
  end;
end;

{ an imported routine raising each exception, by RunProc: the executor's error and object }
procedure RtRunProcExternalKinds;
var
  E: TPSExec;
  lK: PPSVariant;
  L: TPSList;
  i: Integer;
begin
  for i := 0 to 7 do
  begin
    E := RtLoaded('procedure Any; begin RtRaise(0); end;' + #10 + 'begin end.');
    L := TPSList.Create;
    try
      lK := CreateHeapVariant(E.FindType2(btS32));
      VSetInt(lK, i);
      L.Add(lK);
      RB(E.RunProc(L, E.GetProc('RTRAISE')));
      RN(ErrName(E.ExceptionCode));
      RS(string(E.ExceptionString));
      if E.ExceptionObject <> nil then
        RN(E.ExceptionObject.ClassName);
      DestroyHeapVariant(lK);
    finally
      L.Free;
      E.Free;
    end;
  end;
end;

{ ---- variables from outside }
procedure RtVarsRun;
var
  E: TPSExec;
  i: Integer;
  v: PIFVariant;
  lVal: Variant;
  lUs: UInt64;
begin
  E := RtLoaded(RtProcsScript);
  try
    E.RunScript;
    RN(IntToStr(E.GetVarCount));
    RB(E.GetVar('NOSUCH') = InvalidVal);
    RB(E.GetVar2('NOSUCH') = nil);
    RB(E.GetVarNo(100000) = nil);
    RB(E.GetVarNo(Cardinal(-1)) = nil);
    { by number: in the order of the script }
    i := 0;
    v := E.GetVarNo(i);
    RI(VGetInt(v));
    VSetInt(v, 43);
    RI(VGetInt(v));
    RI(VGetUInt(v));
    RI(VGetInt64(v));
    RF(VGetReal(v));
    VSetUInt(v, 44);
    RI(VGetInt(v));
    VSetInt64(v, 45);
    RI(VGetInt(v));
    VSetUInt64(v, 46);
    RU(VGetUInt64(v));
    { string }
    v := E.GetVarNo(1);
    VSetString(v, 'str');
    RS(VGetString(v));
    VSetAnsiString(v, 'an');
    RS(string(VGetAnsiString(v)));
    VSetWideString(v, 'wi');
    RW(VGetWideString(v));
    VSetUnicodeString(v, 'un');
    RS(string(VGetUnicodeString(v)));
    { Double }
    v := E.GetVarNo(2);
    VSetReal(v, 2.5);
    RF(VGetReal(v));
    VSetCurrency(v, 1.5);
    RF(VGetCurrency(v));
    VSetInt(v, 3);
    RF(VGetReal(v));
    { AnsiString, WideString, Variant }
    v := E.GetVarNo(3);
    VSetAnsiString(v, 'an');
    RA(TbtAnsiString(VGetAnsiString(v)));
    v := E.GetVarNo(4);
    VSetWideString(v, 'wi');
    RW(VGetWideString(v));
    v := E.GetVarNo(5);
    RB(PIFVariantToVariant(v, lVal));
    RB(VarIsEmpty(lVal));
    lVal := 12;
    RB(VariantToPIFVariant(E, lVal, v));
    RI(VGetInt(v));
    { Boolean, Char, record, array }
    v := E.GetVarNo(6);
    VSetInt(v, 1);
    RB(PIFVariantToVariant(v, lVal));
    RB(lVal);
    v := E.GetVarNo(7);
    VSetString(v, 'z');
    RS(VGetString(v));
    v := E.GetVarNo(8);
    RB(PIFVariantToVariant(v, lVal));
    v := E.GetVarNo(9);
    SetPSArrayLength(v, 3);
    RI(GetPSArrayLength(v));
    RB(PIFVariantToVariant(v, lVal));
    RI(VarArrayHighBound(lVal, 1));
    v := E.GetVarNo(10);
    lUs := 7;
    VSetUInt64(v, lUs);
    RU(VGetUInt64(v));
    v := E.GetVarNo(11);
    VSetInt64(v, 5000000000);
    RI(VGetInt64(v));
    v := E.GetVarNo(12);
    VSetCurrency(v, 2.5);
    RF(VGetCurrency(v));
    { into a pointer: where it points. VariantToPIFVariant needs the script to have the type Variant, this one has }
    v := CreateHeapVariant(E.FindType2(btPointer));
    i := 0;
    PPSVariantPointer(v)^.DataDest := @i;
    PPSVariantPointer(v)^.DestType := E.FindType2(btS32);
    lVal := 14;
    RB(VariantToPIFVariant(E, lVal, v));
    RI(i);
    PPSVariantPointer(v)^.DataDest := nil;
    PPSVariantPointer(v)^.DestType := nil;
    DestroyHeapVariant(v);
    { VSetPointerTo refuses nothing it can be given, and asks for all three }
    try
      VSetPointerTo(nil, nil, nil);
    except
      on X: Exception do
        RN(X.Message);
    end;
  finally
    E.Free;
  end;
end;

{ named: a variable the host adds to the compiler is exported, and read back by name }
procedure RtCompExported(Sender: TPSPascalCompiler);
begin
  AddImportedClassVariable(Sender, 'HV1', 'Integer');
  AddImportedClassVariable(Sender, 'HV2', 'string');
end;

procedure RtExportedRun;
var
  E: TPSExec;
  lOld: TCompHook;
begin
  lOld := GCompHook;
  GCompHook := RtCompExported;
  try
    E := RtLoaded('var other: Integer;' + #10 + 'begin HV1 := HV1 + 1; HV2 := HV2 + ''b''; other := 9; end.');
  finally
    GCompHook := lOld;
  end;
  try
    RB(E.GetVar('HV1') <> InvalidVal);
    RB(E.GetVar('hv2') <> InvalidVal);
    RB(E.GetVar('OTHER') = InvalidVal);
    VSetInt(E.GetVar2('HV1'), 41);
    VSetString(E.GetVar2('hv2'), 'a');
    E.RunScript;
    RI(VGetInt(E.GetVar2('HV1')));
    RS(VGetString(E.GetVar2('HV2')));
  finally
    E.Free;
  end;
end;

{ ---- GetProc, GetProcAsMethod }
procedure RtGetProcRun;
var
  E: TPSExec;
begin
  E := RtLoaded('procedure One; begin end; function Two: Integer; begin Result := 2; end;' + #10 + 'begin RtFalse; end.');
  try
    RB(E.GetProc('ONE') <> InvalidVal);
    RB(E.GetProc('one') = E.GetProc('ONE'));
    RB(E.GetProc('TWO') <> E.GetProc('ONE'));
    RB(E.GetProc('NOSUCH') = InvalidVal);
    RB(E.GetProc('') = InvalidVal);
    RB(E.GetProc('RTFALSE') <> InvalidVal);
    RB(E.GetProcNo(E.GetProc('ONE')) <> nil);
    RB(E.GetProcNo(100000) = nil);
    RB(E.GetProcCount >= 3);
    RB(E.GetTypeCount > 0);
    RB(E.GetTypeNo(100000) = nil);
    RB(E.FindType2(btReturnAddress) = nil);
    RB(E.GetType('NOSUCHTYPE') = InvalidVal);
  finally
    E.Free;
  end;
  E := RtLoaded('var b: Boolean;' + #10 + 'begin b := True; end.');
  try
    RB(E.GetType('boolean') <> InvalidVal);
    RB(E.GetTypeNo(E.GetType('BOOLEAN')).BaseType = btU8);
  finally
    E.Free;
  end;
end;

procedure RtMethodRun;
var
  E: TPSExec;
  lM: TMethod;
begin
  E := RtLoaded(
    'var g: Integer;' + #10 +
    'function Twice(x: Integer): Integer; begin Result := 2 * x; g := Result; end;' + #10 +
    'function Mix(const s: string; x: Double): string; begin Result := s + IntToStr(Round(x * 2)); end;' + #10 +
    'procedure Note(Sender: Cardinal); begin g := g + 1; RI(g); end;' + #10 +
    'procedure Vr(var x: Integer); begin x := x + 1; end;' + #10 +
    'function Boom(x: Integer): Integer; begin RaiseException(erCustomError, ''boom''); end;' + #10 +
    'begin g := 100; end.');
  try
    E.RunScript;
    lM := E.GetProcAsMethodN('TWICE');
    RB(lM.Code <> nil);
    RI(TRtM(lM)(21));
    RI(TRtM(lM)(-3));
    lM := E.GetProcAsMethod(E.GetProc('TWICE'));
    RI(TRtM(lM)(5));
    { the second asking finds the same record }
    RB(E.GetProcAsMethod(E.GetProc('TWICE')).Data = lM.Data);
    lM := E.GetProcAsMethodN('MIX');
    RS(TRtMS(lM)('a', 1.5));
    lM := E.GetProcAsMethodN('NOTE');
    TRtN(lM)(0);
    lM := E.GetProcAsMethodN('NOSUCH');
    RB((lM.Code = nil) and (lM.Data = nil));
    lM := E.GetProcAsMethod(0);
    RB((lM.Code = nil) and (lM.Data = nil));
    lM := E.GetProcAsMethod(InvalidVal);
    RB((lM.Code = nil) and (lM.Data = nil));
    { an error of the routine is an exception of the call }
    lM := E.GetProcAsMethodN('BOOM');
    try
      TRtM(lM)(1);
      RN('no');
    except
      on X: Exception do
        RN(X.Message);
    end;
    lM := E.GetProcAsMethodN('TWICE');
    RI(TRtM(lM)(4));
  finally
    E.Free;
  end;
end;

{ a Delphi method in a script's procedural variable: routine 0 with the method beside it }
procedure RtNativeMethodRun;
type
  TThree = array[0..2] of Pointer;
var
  E: TPSExec;
  lP: ^TThree;
  lO: TRtHost;
begin
  lO := TRtHost.Create;
  try
    lO.Add := 5;
    E := RtLoaded(
      'type TF = function(x: Integer): Integer;' + #10 +
      'var f: TF; r: Integer;' + #10 +
      'begin r := 1; try r := f(10); except r := Ord(ExceptionType); RS(ExceptionParam); end; RB(Assigned(f)); end.');
    try
      { the value's three parts, a pointer wide each, as the engine reads them }
      lP := Pointer(IPointer(E.GetVarNo(0)) + PointerSize);
      lP^[0] := nil;
      lP^[1] := lO;
      lP^[2] := @TRtHost.Plus;
      E.RunScript;
      RI(VGetInt(E.GetVarNo(1)));
      RN(ErrName(E.ExceptionCode));
      lP^[2] := @TRtHost.Bad;
      E.RunScript;
      RI(VGetInt(E.GetVarNo(1)));
      RN(ErrName(E.ExceptionCode));
      lP^[2] := nil;
      lP^[1] := nil;
      E.RunScript;
      RI(VGetInt(E.GetVarNo(1)));
      RN(ErrName(E.ExceptionCode));
    finally
      E.Free;
    end;
    { and one of no result }
    E := RtLoaded(
      'type TF = procedure;' + #10 +
      'var f: TF;' + #10 +
      'begin f(); RI(2); end.');
    try
      lP := Pointer(IPointer(E.GetVarNo(0)) + PointerSize);
      lP^[0] := nil;
      lP^[1] := lO;
      lP^[2] := @TRtHost.Note;
      E.RunScript;
      RI(lO.Add);
      RN(ErrName(E.ExceptionCode));
    finally
      E.Free;
    end;
  finally
    lO.Free;
  end;
end;

{ an imported routine in a procedural variable, which only a host can put there }
procedure RtByVariableRun;
var
  E: TPSExec;
  lQ, lK: PIFVariant;
  i: Integer;

  function Load: TPSExec;
  begin
    Result := RtLoaded(
      'var q: TRtProc; k: Integer; f: TRtF0;' + #10 +
      'procedure Any; begin RtRaise(0); RtFalse; RtReported; end;' + #10 +
      'begin try q(k); RI(100); except RI(Ord(ExceptionType)); RS(ExceptionParam); end; end.');
  end;

begin
  E := Load;
  try
    lQ := E.GetVarNo(0);
    lK := E.GetVarNo(1);
    PPSVariantProcPtr(lQ)^.ProcNo := E.GetProc('RTRAISE');
    for i := 0 to 8 do
    begin
      VSetInt(lK, i);
      E.RunScript;
    end;
  finally
    E.Free;
  end;
  E := RtLoaded(
    'var q: TRtProc; k: Integer; f: TRtF0;' + #10 +
    'procedure Any; begin RtRaise(0); RtFalse; RtReported; end;' + #10 +
    'begin RI(1); q(k); RI(2); end.');
  try
    PPSVariantProcPtr(E.GetVarNo(0))^.ProcNo := E.GetProc('RTRAISE');
    E.RunScript;
    RN(ErrName(E.ExceptionCode));
  finally
    E.Free;
  end;
  E := RtLoaded(
    'var f: TRtF0;' + #10 +
    'procedure Any; begin RtFalse; RtReported; end;' + #10 +
    'begin RI(1); f(); RI(2); end.');
  try
    PPSVariantProcPtr(E.GetVarNo(0))^.ProcNo := E.GetProc('RTFALSE');
    E.RunScript;
    RN(ErrName(E.ExceptionCode));
    { an uncaught error leaves the run paused behind the failed instruction: Stop ends it }
    E.Stop;
    PPSVariantProcPtr(E.GetVarNo(0))^.ProcNo := E.GetProc('RTREPORTED');
    E.RunScript;
    RN(ErrName(E.ExceptionCode));
  finally
    E.Free;
  end;
end;

{ the record that describes a procedural value says what the engine reads }
procedure RtProcPtrLayoutRun;
var
  V: PPSVariantProcPtr;
begin
  V := nil;
  RB(IPointer(@V^.ProcNo) = PointerSize);
  RB(IPointer(@V^.Self) = 2 * PointerSize);
  RB(IPointer(@V^.Ptr) = 3 * PointerSize);
end;

{ ---- Stop, Pause, Status }
var
  GRtStopAt: Integer = 0;
  GRtPauseAt: Integer = 0;
  GRtLines: Integer = 0;

procedure RtLineHook(Sender: TPSExec);
begin
  Inc(GRtLines);
  if GRtLines = GRtStopAt then
    Sender.Stop;
  if GRtLines = GRtPauseAt then
    Sender.Pause;
end;

const
  RtLoopSrc: TbtString = 'var i: Integer;' + #10 + 'begin' + #10 + '  for i := 1 to 3 do RI(i);' + #10 + '  RN(''end'');' + #10 + 'end.';

procedure RtStatusRun;
var
  E: TPSExec;
begin
  E := TPSExec.Create;
  try
    RI(Ord(E.Status));
    RB(E.RunScript);
    E.Stop;
    E.Pause;
    RI(Ord(E.Status));
  finally
    E.Free;
  end;
  E := RtLoaded('begin RI(RtStatus); end.');
  try
    GRtExec := E;
    RI(Ord(E.Status));
    RB(E.RunScript);
    RI(Ord(E.Status));
    RB(E.RunScript);
    RI(Ord(E.Status));
    E.Clear;
    RI(Ord(E.Status));
    RB(E.RunScript);
  finally
    GRtExec := nil;
    E.Free;
  end;
end;

procedure RtStopRun;
var
  E: TPSExec;
begin
  E := RtLoaded(RtLoopSrc);
  try
    GRtLines := 0;
    GRtPauseAt := 0;
    GRtStopAt := 12;
    E.OnRunLine := RtLineHook;
    RB(E.RunScript);
    RI(Ord(E.Status));
    RN(ErrName(E.ExceptionCode));
    { from the start again, the hook no longer stopping it }
    GRtStopAt := 0;
    RB(E.RunScript);
    RI(Ord(E.Status));
  finally
    E.Free;
  end;
end;

procedure RtPauseRun;
var
  E: TPSExec;
begin
  E := RtLoaded(RtLoopSrc);
  try
    GRtLines := 0;
    GRtStopAt := 0;
    GRtPauseAt := 12;
    E.OnRunLine := RtLineHook;
    RB(E.RunScript);
    RI(Ord(E.Status));
    RN('paused');
    GRtPauseAt := 0;
    RB(E.RunScript);
    RI(Ord(E.Status));
  finally
    E.Free;
  end;
end;

procedure RtPauseStopRun;
var
  E: TPSExec;
begin
  E := RtLoaded(RtLoopSrc);
  try
    GRtLines := 0;
    GRtStopAt := 0;
    GRtPauseAt := 12;
    E.OnRunLine := RtLineHook;
    E.RunScript;
    RI(Ord(E.Status));
    E.Stop;
    RI(Ord(E.Status));
    GRtPauseAt := 0;
    GRtLines := 0;
    RB(E.RunScript);
    RI(Ord(E.Status));
  finally
    E.Free;
  end;
end;

procedure RtHostStopRun;
var
  E: TPSExec;
begin
  E := RtLoaded('begin RI(1); RtStopNow; RI(2); end.');
  try
    GRtExec := E;
    RB(E.RunScript);
    RI(Ord(E.Status));
  finally
    GRtExec := nil;
    E.Free;
  end;
  E := RtLoaded('begin RI(1); RtPauseNow; RI(2); end.');
  try
    GRtExec := E;
    RB(E.RunScript);
    RI(Ord(E.Status));
    RB(E.RunScript);
    RI(Ord(E.Status));
  finally
    GRtExec := nil;
    E.Free;
  end;
end;

{ a Stop in a routine the host calls back stops the whole script; a Pause there does not stop anything }
procedure RtNestedStopRun;
var
  E: TPSExec;
begin
  E := RtLoaded(
    'function S(x: Integer): Integer; begin RtStopNow; Result := x; end;' + #10 +
    'function W(x: Integer): Integer; begin RtPauseNow; RI(x); Result := x + 1; end;' + #10 +
    'begin RI(RtCallBack(''W'', 5)); RI(RtCallBack(''S'', 7)); RI(9); end.');
  try
    GRtExec := E;
    RB(E.RunScript);
    RI(Ord(E.Status));
  finally
    GRtExec := nil;
    E.Free;
  end;
end;

{ a stop with a try open, and the frames gone at the next run }
procedure RtStopInTryRun;
var
  E: TPSExec;
begin
  E := RtLoaded(
    'var n: Integer;' + #10 +
    'begin n := n + 1; RI(n); try RI(10); if n = 1 then RtStopNow; RI(11); finally RI(12); end; RI(13); end.');
  try
    GRtExec := E;
    RB(E.RunScript);
    RI(Ord(E.Status));
    RB(E.RunScript);
    RI(Ord(E.Status));
  finally
    GRtExec := nil;
    E.Free;
  end;
end;

{ a Pause and a Stop in a native call clear the stack under it, the stack keeps its memory until the call has ended }
procedure RtStopInCallRun;
var
  E: TPSExec;
begin
  E := RtLoaded('var s: string; begin s := ''a''; RI(1); RtPauseAndStopNow; RI(2); end.');
  try
    GRtExec := E;
    RB(E.RunScript);
    RI(Ord(E.Status));
    GRtExec := nil;
  finally
    E.Free;
  end;
end;

{ a Stop in a finally that an exception runs: the run ends with the exception }
procedure RtStopInFinallyRun;
var
  E: TPSExec;
begin
  E := RtLoaded('begin RI(1); try RtRaise(6); finally RI(2); RtStopNow; RI(3); end; RI(4); end.');
  try
    GRtExec := E;
    RB(E.RunScript);
    RI(Ord(E.Status));
    RN(ErrName(E.ExceptionCode));
    RS(string(E.ExceptionString));
    RN(E.ExceptionObject.ClassName);
  finally
    GRtExec := nil;
    E.Free;
  end;
  { an object the executor holds from elsewhere goes when the run ends with one of its own }
  E := RtLoaded('begin try RtRaise(6); finally RtKeepObject; RtStopNow; end; end.');
  try
    GRtExec := E;
    RB(E.RunScript);
    RN(E.ExceptionObject.ClassName);
  finally
    GRtExec := nil;
    E.Free;
  end;
end;

{ a Clear with a try open, a run paused in it }
procedure RtClearInTryRun;
var
  E: TPSExec;
  lData: TbtAnsiString;
begin
  lData := RtCompile('begin try RI(1); RtPauseNow; RI(2); except RI(3); end; end.');
  E := TPSExec.Create;
  try
    RtRegSinks(E);
    GExecHook(E);
    GRtExec := E;
    RB(E.LoadData(lData));
    RB(E.RunScript);
    RI(Ord(E.Status));
    E.Clear;
    RI(Ord(E.Status));
    RB(E.LoadData(lData));
    RB(E.RunScript);
    RB(E.RunScript);
    RI(Ord(E.Status));
  finally
    GRtExec := nil;
    E.Free;
  end;
end;

{ an uncaught error leaves the run paused, the next RunScript starts anew }
procedure RtRunAfterErrorRun;
var
  E: TPSExec;
begin
  E := RtLoaded('begin RI(1); RaiseException(erCustomError, ''x''); RI(2); end.');
  try
    RB(E.RunScript);
    RI(Ord(E.Status));
    RB(E.RunScript);
    RI(Ord(E.Status));
    RN(ErrName(E.ExceptionCode));
    RB(E.RunScript);
    RI(Ord(E.Status));
  finally
    E.Free;
  end;
end;

{ EndedOnError tells an uncaught error from a pause: both leave the run paused }
procedure RtEndedOnErrorRun;
var
  E: TPSExec;
begin
  E := RtLoaded('begin RI(1); RaiseException(erCustomError, ''x''); end.');
  try
    RB(E.EndedOnError);
    RB(E.RunScript);
    RI(Ord(E.Status));
    RB(E.EndedOnError);
    { the last run still ended on it after a Stop, as ExceptionCode tells }
    E.Stop;
    RI(Ord(E.Status));
    RB(E.EndedOnError);
    E.Clear;
    RB(E.EndedOnError);
  finally
    E.Free;
  end;
  E := RtLoaded('begin RI(1); RtPauseNow; RI(2); end.');
  try
    GRtExec := E;
    RB(E.RunScript);
    RI(Ord(E.Status));
    RB(E.EndedOnError);
    RB(E.RunScript);
    RB(E.EndedOnError);
  finally
    GRtExec := nil;
    E.Free;
  end;
end;

{ RunLine of a class that overrides it }
type
  TRtCountExec = class(TPSExec)
  public
    Lines: Integer;
    procedure RunLine; override;
  end;

procedure TRtCountExec.RunLine;
begin
  Inc(Lines);
end;

procedure RtRunLineRun;
var
  E: TRtCountExec;
begin
  E := TRtCountExec.Create;
  try
    RtRegSinks(E);
    RB(E.LoadData(RtCompile('begin RI(1); end.')));
    E.RunScript;
    RB(E.Lines > 0);
  finally
    E.Free;
  end;
end;

{ ---- loading again and again }
procedure RtReloadRun;
var
  E: TPSExec;
  lOne, lTwo: TbtAnsiString;
  i: Integer;
begin
  lOne := RtCompile('var a: Integer; s: string;' + #10 + 'begin a := a + 1; s := s + ''x''; RI(a); RS(s); end.');
  lTwo := RtCompile('var f: array of string;' + #10 + 'begin SetLength(f, 2); f[1] := ''y''; RS(f[1]); end.');
  E := TPSExec.Create;
  try
    RtRegSinks(E);
    for i := 1 to 3 do
    begin
      RB(E.LoadData(lOne));
      E.RunScript;
      E.RunScript;
      RB(E.LoadData(lTwo));
      E.RunScript;
      E.Clear;
      RI(Ord(E.Status));
      RB(E.GetProcCount = 0);
      RB(E.GetVarCount = 0);
    end;
    E.Clear;
    E.Clear;
    RB(E.RunScript);
    RB(E.RunProc(nil, 0));
  finally
    E.Free;
  end;
end;

{ globals: Cleanup puts them back, CallCleanup does so at the end of each run }
procedure RtCleanupRun;
var
  E: TPSExec;
begin
  E := RtLoaded('var a: Integer; s: string; v: Variant; d: array of Integer;' + #10 +
    'begin a := a + 1; s := s + ''x''; v := a; SetLength(d, a); RI(a); RS(s); RI(v); RI(Length(d)); end.');
  try
    E.RunScript;
    E.RunScript;
    RN('cleanup');
    E.Cleanup;
    E.RunScript;
    RN('call');
    E.CallCleanup := True;
    RB(E.CallCleanup);
    E.RunScript;
    E.RunScript;
    E.Clear;
    E.Cleanup;
  finally
    E.Free;
  end;
end;

{ ---- scripts calling scripts }
procedure RtCallBackRun;
var
  E: TPSExec;
begin
  E := RtLoaded(
    'var g: Integer;' + #10 +
    'function Inner(x: Integer): Integer; begin g := g + 1; Result := x * 2; end;' + #10 +
    'function Deep(x: Integer): Integer; begin if x = 0 then Result := 0 else Result := RtCallBack(''Deep'', x - 1) + 1; end;' + #10 +
    'function Bad(x: Integer): Integer; begin RaiseException(erCustomError, ''inner''); Result := x; end;' + #10 +
    'function Guard(x: Integer): Integer; begin try Result := Bad(x); except Result := -1; end; end;' + #10 +
    'function Div0(x: Integer): Integer; begin Result := 1 div x; end;' + #10 +
    'begin' + #10 +
    '  RI(RtCallBack(''Inner'', 21)); RI(g);' + #10 +
    '  RI(RtCallBack(''Deep'', 20));' + #10 +
    '  try RI(RtCallBack(''Bad'', 1)); except RS(ExceptionParam); RI(Ord(ExceptionType)); end;' + #10 +
    '  RI(RtCallBack(''Guard'', 1));' + #10 +
    '  try RI(RtCallBack(''Div0'', 0)); except RI(Ord(ExceptionType)); end;' + #10 +
    '  try RI(RtCallBack(''Nowhere'', 0)); except RS(ExceptionParam); end;' + #10 +
    '  RI(RtCallBack(''Inner'', 1));' + #10 +
    '  RtCallBack(''Bad'', 1);' + #10 +
    '  RI(99);' + #10 +
    'end.');
  try
    GRtExec := E;
    RB(E.RunScript);
    RN(ErrName(E.ExceptionCode));
    RS(string(E.ExceptionString));
  finally
    GRtExec := nil;
    E.Free;
  end;
end;

procedure RtInnerRun;
var
  E: TPSExec;
begin
  E := RtLoaded(
    'begin' + #10 +
    '  RI(RtInner(''begin RI(1); end.''));' + #10 +
    '  RI(RtInner(''begin RaiseException(ErMathError, ''''x''''); end.''));' + #10 +
    '  try RI(RtInner(''begin nonsense'')); except RI(Ord(ExceptionType)); end;' + #10 +
    '  RI(2);' + #10 +
    'end.');
  try
    GRtExec := E;
    RB(E.RunScript);
  finally
    GRtExec := nil;
    E.Free;
  end;
end;

procedure RtRichCompileRun;
var
  i: Integer;
  lObs: string;
  lData: TbtAnsiString;
begin
  for i := 1 to 3 do
  begin
    lObs := 'ok';
    case i of
      1: CompileOnly(RtRichScript1, lData, lObs);
      2: CompileOnly(RtRichScript2, lData, lObs);
      3: CompileOnly(RtRichScript3, lData, lObs);
    end;
    RN(lObs);
  end;
end;

{ ---- OnException }
var
  GRtExLog: string = '';

procedure RtExEvent(Sender: TPSExec; ExError: TPSError; const ExParam: TbtString; ExObject: TObject; ProcNo, Position: Cardinal);
begin
  GRtExLog := GRtExLog + ErrName(ExError) + '=' + string(ExParam) + '=';
  if ExObject <> nil then
    GRtExLog := GRtExLog + ExObject.ClassName;
  if ProcNo = InvalidVal then
    GRtExLog := GRtExLog + '=noproc'
  else
    GRtExLog := GRtExLog + '=proc';
  GRtExLog := GRtExLog + ';';
end;

procedure RtOnExceptionRun;
var
  E: TPSExec;
begin
  GRtExLog := '';
  E := RtLoaded(
    'begin' + #10 +
    '  try RaiseException(ErMathError, ''a''); except end;' + #10 +
    '  try RtRaise(6); except end;' + #10 +
    '  try RtFalse; except end;' + #10 +
    '  RaiseException(erCustomError, ''last'');' + #10 +
    'end.');
  try
    E.OnException := RtExEvent;
    RB(@E.OnException <> nil);
    RB(E.RunScript);
    RN(GRtExLog);
    { the loader reports through it too }
    GRtExLog := '';
    RB(E.LoadData('nonsense'));
    RN(GRtExLog);
  finally
    E.Free;
  end;
end;

{ what the executor keeps of an uncaught error, and RaiseCurrentException }
procedure RtLastExRun;
var
  E: TPSExec;
begin
  E := RtLoaded('begin RaiseException(erCustomError, ''kept''); end.');
  try
    E.RaiseCurrentException;
    RN('nothing before the run');
    RB(E.RunScript);
    RN(ErrName(E.ExceptionCode));
    RS(string(E.ExceptionString));
    RB(E.ExceptionProcNo <> InvalidVal);
    RB(E.ExceptionPos <> InvalidVal);
    RN(ErrName(E.LastEx));
    RS(string(E.LastExParam));
    RB(E.LastExProc >= 0);
    RB(E.LastExPos > 0);
    RB(E.LastExObject = nil);
    try
      E.RaiseCurrentException;
    except
      on X: EPSException do
      begin
        RN(X.ClassName);
        RN(X.Message);
        RB(X.Exec = E);
        RB(X.ProcNo = E.ExceptionProcNo);
        RB(X.ProcPos = E.ExceptionPos);
      end;
    end;
  finally
    E.Free;
  end;
  E := RtLoaded('begin RtRaise(6); end.');
  try
    RB(E.RunScript);
    RN(ErrName(E.ExceptionCode));
    RS(string(E.ExceptionString));
    RN(E.ExceptionObject.ClassName);
    RN(E.LastExObject.ClassName);
    try
      E.RaiseCurrentException;
    except
      on X: Exception do
        RN(X.ClassName);
    end;
    { the object went with the raise, the error stays }
    RB(E.ExceptionObject = nil);
    try
      E.RaiseCurrentException;
    except
      on X: Exception do
        RN(X.ClassName);
    end;
  finally
    E.Free;
  end;
end;

{ ---- resources, imports, the routine list }
var
  GRtFreed: string = '';

procedure RtResFree(Sender: TPSExec; P: Pointer);
begin
  GRtFreed := GRtFreed + IntToStr(NativeUInt(P)) + ';';
end;

procedure RtResFree2(Sender: TPSExec; P: Pointer);
begin
  GRtFreed := GRtFreed + 'b' + IntToStr(NativeUInt(P)) + ';';
end;

procedure RtResourcesRun;
var
  E: TPSExec;
  lAt: Longint;
begin
  GRtFreed := '';
  E := TPSExec.Create;
  try
    E.AddResource(@RtResFree, Pointer(1));
    E.AddResource(@RtResFree2, Pointer(2));
    E.AddResource(@RtResFree, Pointer(3));
    RB(E.IsValidResource(@RtResFree, Pointer(1)));
    RB(E.IsValidResource(@RtResFree, Pointer(2)));
    RB(E.IsValidResource(@RtResFree2, Pointer(2)));
    RI(NativeUInt(E.FindProcResource(@RtResFree)));
    RI(NativeUInt(E.FindProcResource(@RtResFree2)));
    RB(E.FindProcResource(@RI) = nil);
    lAt := 100;
    RI(NativeUInt(E.FindProcResource2(@RtResFree, lAt)));
    RI(lAt);
    RI(NativeUInt(E.FindProcResource2(@RtResFree, lAt)));
    RI(lAt);
    RB(E.FindProcResource2(@RtResFree, lAt) = nil);
    RI(lAt);
    E.DeleteResource(Pointer(3));
    E.DeleteResource(Pointer(99));
    RB(E.IsValidResource(@RtResFree, Pointer(3)));
    E.Clear;
    RN(GRtFreed);
    RB(E.IsValidResource(@RtResFree, Pointer(1)));
    GRtFreed := '';
    E.AddResource(@RtResFree, Pointer(5));
  finally
    E.Free;
  end;
  RN(GRtFreed);
end;

function RtSpecial(Sender: TPSExec; p: TPSExternalProcRec; Tag: Pointer): Boolean;
begin
  p.ProcPtr := RtHostFalse;
  Result := Tag <> nil;
end;

type
  TRtImpExec = class(TPSExec)
  public
    function Found(P: TPSOnSpecialProcImport): Pointer;
    procedure RaisedAtEnd;
  end;

function TRtImpExec.Found(P: TPSOnSpecialProcImport): Pointer;
begin
  Result := FindSpecialProcImport(P);
end;

procedure TRtImpExec.RaisedAtEnd;
begin
  FRaisedCount := High(Cardinal);
end;

function RtDeclImage(const Decl: TbtString): TbtAnsiString;
begin
  Result := RtHdr(0, 1, 0, InvalidVal, PSCurrentBuildNo) + RtB(3) + RtB(0) + RtName(Decl);
end;

var
  GRtProcFreed: Integer = 0;

procedure RtProcFree(Caller: TPSExec; p: PProcRec);
begin
  Inc(GRtProcFreed);
end;

function RtAttrDummyUse(Sender: TPSExec; const AttribType: TbtString; Attr: TPSRuntimeAttribute): Boolean;
begin
  Result := True;
end;

{ an executor can own its importer; the count of raised errors wraps }
procedure RtOwnedRun;
var
  E: TRtImpExec;
begin
  E := TRtImpExec.Create;
  try
    RegisterClassLibraryRuntime(E, TPSRuntimeClassImporter.CreateAndRegister(E, True));
    E.RaisedAtEnd;
    RB(E.LoadData('x'));
    RN(ErrName(E.ExceptionCode));
  finally
    E.Free;
  end;
end;

procedure RtImportsRun;
var
  E: TRtImpExec;
begin
  E := TRtImpExec.Create;
  try
    RB(E.Found(RtSpecial) = nil);
    E.AddSpecialProcImport('mine', RtSpecial, Pointer(1));
    RB(E.Found(RtSpecial) <> nil);
    RB(E.LoadData(RtDeclImage('mine:x')));
    RB(E.LoadData(RtDeclImage('yours:x')));
    RN(ErrName(E.ExceptionCode));
    RS(string(E.ExceptionString));
    E.ClearSpecialProcImports;
    RB(E.Found(RtSpecial) = nil);
    RB(E.LoadData(RtDeclImage('mine:x')));
    { one that declines }
    E.AddSpecialProcImport('mine', RtSpecial, nil);
    RB(E.LoadData(RtDeclImage('mine:x')));
    { one for all names }
    E.AddSpecialProcImport('', RtSpecial, Pointer(1));
    RB(E.LoadData(RtDeclImage('yours:x')));
    E.ClearSpecialProcImports;
    { the routine list }
    E.RegisterAttributeType(RtAttrDummyUse, 'X1');
    GRtProcFreed := 0;
    E.RegisterFunctionName('Mine', RtHostFalse, nil, nil)^.FreeProc := RtProcFree;
    E.RegisterFunctionName('Mine2', RtHostFalse, nil, nil)^.FreeProc := RtProcFree;
    E.ClearFunctionList;
    RI(GRtProcFreed);
    RB(E.LoadData(RtHdr(0, 1, 0, InvalidVal, PSCurrentBuildNo) + RtB(1) + RtB(4) + RtChars('MINE')));
    { standard routines come back }
    RB(E.LoadData(RtHdr(0, 1, 0, InvalidVal, PSCurrentBuildNo) + RtB(1) + RtB(6) + RtChars('LENGTH')));
    GRtProcFreed := 0;
    E.RegisterFunctionName('Mine', RtHostFalse, nil, nil)^.FreeProc := RtProcFree;
  finally
    E.Free;
  end;
  RI(GRtProcFreed);
  RN(string(TPSExec.About));
end;

{ ---- notification variants: the host keeps the value }
var
  GRtNV: Variant;
  GRtNVLog: string = '';

function RtNVGet(Sender: TPSExec; const Name: TbtString): Variant;
begin
  GRtNVLog := GRtNVLog + 'get ' + string(Name) + ';';
  Result := GRtNV;
end;

procedure RtNVSet(Sender: TPSExec; const Name: TbtString; V: Variant);
begin
  GRtNVLog := GRtNVLog + 'set ' + string(Name) + ';';
  GRtNV := V;
end;

procedure RtCompNV(Sender: TPSPascalCompiler);
var
  T: TPSType;
begin
  T := Sender.AddType('RtNVType', btNotificationVariant);
  Sender.AddUsedVariable('NV', T);
end;

procedure RtNVRun;
var
  E: TPSExec;
  lOld: TCompHook;
begin
  GRtNVLog := '';
  lOld := GCompHook;
  GCompHook := RtCompNV;
  try
    E := RtLoaded('var i: Integer;' + #10 + 'begin NV := 5; i := NV; RI(i); NV := i + 1; RI(NV); end.');
  finally
    GCompHook := lOld;
  end;
  try
    E.OnGetNVariant := RtNVGet;
    E.OnSetNVariant := RtNVSet;
    RB(@E.OnGetNVariant <> nil);
    RB(@E.OnSetNVariant <> nil);
    E.RunScript;
    RN(GRtNVLog);
    RN(ErrName(E.ExceptionCode));
    { no one to ask }
    E.OnSetNVariant := nil;
    E.RunScript;
    RN(ErrName(E.ExceptionCode));
    E.OnSetNVariant := RtNVSet;
    E.OnGetNVariant := nil;
    E.RunScript;
    RN(ErrName(E.ExceptionCode));
  finally
    E.Free;
    GRtNV := Unassigned;
  end;
end;

{ ---- TPSStack: every Get and Set on every base type }
var
  GRtTypes: array of TPSTypeRec;

function RtNewType(E: TPSExec; bt: TPSBaseType): TPSTypeRec;
begin
  Result := TPSTypeRec.Create(E);
  Result.BaseType := bt;
  Result.CalcSize;
  SetLength(GRtTypes, Length(GRtTypes) + 1);
  GRtTypes[High(GRtTypes)] := Result;
end;

function RtKeep(T: TPSTypeRec): TPSTypeRec;
begin
  Result := T;
  T.CalcSize;
  SetLength(GRtTypes, Length(GRtTypes) + 1);
  GRtTypes[High(GRtTypes)] := T;
end;

procedure RtFreeTypes;
var
  i: Integer;
begin
  for i := High(GRtTypes) downto 0 do
    GRtTypes[i].Free;
  GRtTypes := nil;
end;

function RtIfc(P: Pointer; T: TPSTypeRec): TPSVariantIFC;
begin
  Result.Dta := P;
  Result.aType := T;
  Result.VarParam := False;
end;

function RtTxt(const S: string): string;
var
  i, j: Integer;
begin
  Result := '';
  i := 1;
  while i <= Length(S) do
  begin
    if (S[i] = '.') and (i > 1) and (S[i - 1] >= '0') and (S[i - 1] <= '9') then
    begin
      { a number as the older compilers' FloatToStr of uPSUtils writes it: 1.500000000000. The trailing zeros go }
      j := i + 1;
      while (j <= Length(S)) and (S[j] >= '0') and (S[j] <= '9') do
        Inc(j);
      while (j > i + 1) and (S[j - 1] = '0') do
        Dec(j);
      if j > i + 1 then
        Result := Result + Copy(S, i, j - i);
      Inc(i);
      while (i <= Length(S)) and (S[i] >= '0') and (S[i] <= '9') do
        Inc(i);
      Continue;
    end;
    if (Ord(S[i]) < 32) or (Ord(S[i]) > 126) or (S[i] = ',') or (S[i] = '\') then
      Result := Result + '\' + IntToStr(Ord(S[i]))
    else
      Result := Result + S[i];
    Inc(i);
  end;
end;

{ a want that names the base types whose width follows the host's: as a one-byte engine names them }
function RtNative(const S: string): string;
begin
  Result := S;
  {$IF SizeOf(TbtChar) = 1}
  Result := StringReplace(Result, 'PWideChar', 'PAnsiChar', [rfReplaceAll]);
  Result := StringReplace(Result, 'WideChar', 'AnsiChar', [rfReplaceAll]);
  Result := StringReplace(Result, 'UnicodeString', 'AnsiString', [rfReplaceAll]);
  {$IFEND}
end;

{ everything the stack can tell of its top value, in the order of TPSStack's declaration }
function RtStackGets(S: TPSStack): string;
var
  i: Integer;
  lR: string;
begin
  Result := '';
  for i := 0 to 11 do
  begin
    try
      case i of
        0: lR := IntToStr(S.GetInt(-1));
        1: lR := IntToStr(Int64(S.GetUInt(-1)));
        2:
          begin
            lR := IntToStr(S.GetInt64(-1));
            { on 64 bits a pointer reads as its address }
            {$IFDEF CPUX64}
            if PIFVariant(S[Longint(S.Count) - 1]).FType.BaseType in [btPChar, btPWideChar, btClass, btInterface] then
              lR := '!';
            {$ENDIF}
          end;
        3: lR := IntToStr(Int64(S.GetUInt64(-1)));
        4: lR := IntToStr(Round(S.GetReal(-1) * 10));
        5: lR := IntToStr(Round(S.GetCurrency(-1) * 10));
        6: if S.GetBool(-1) then lR := 'T' else lR := 'F';
        7: if S.GetClass(-1) = nil then lR := 'nil' else lR := 'obj';
        8: lR := RtTxt(string(S.GetAnsiString(-1)));
        9: lR := '';
        10: lR := RtTxt(string(S.GetWideString(-1)));
        11: lR := RtTxt(string(S.GetUnicodeString(-1)));
      end;
    except
      on X: Exception do
        lR := '!';
    end;
    Result := Result + ' ' + lR;
  end;
end;

{ every setter on the top value: what it leaves, or ! for a refusal }
function RtStackSets(S: TPSStack; Obj: TObject): string;
var
  i: Integer;
  lR: string;
  lTop: PIFVariant;
begin
  Result := '';
  lTop := S[Longint(S.Count) - 1];
  for i := 0 to 11 do
  begin
    try
      case i of
        0: S.SetInt(-1, 65);
        1: S.SetUInt(-1, 66);
        2: S.SetInt64(-1, 67);
        3: S.SetUInt64(-1, 68);
        4: S.SetReal(-1, 69);
        5: S.SetCurrency(-1, 70);
        6: S.SetBool(-1, True);
        7: S.SetClass(-1, Obj);
        8: S.SetAnsiString(-1, 'I');
        9: S.SetWideString(-1, 'J');
        10: S.SetWideString(-1, 'K');
        11: S.SetUnicodeString(-1, 'L');
      end;
      lR := RtTxt(PSVariantToString(NewTPSVariantIFC(lTop, False), False, True));
      if i = 7 then
        lR := 'class';
    except
      on X: Exception do
        lR := '!';
    end;
    Result := Result + ' ' + lR;
  end;
end;

var
  GRtBT: Byte = 0;

procedure RtStackGetRun;
var
  E: TPSExec;
  S: TPSStack;
  T: TPSTypeRec;
  P1: Pointer;
begin
  E := TPSExec.Create;
  S := TPSStack.Create;
  try
    T := RtNewType(E, GRtBT);
    P1 := @PPSVariantData(S.PushType(T)).Data;
    case GRtBT of
      btU8: tbtu8(P1^) := 65;
      btS8: tbts8(P1^) := 65;
      btU16: tbtu16(P1^) := 65;
      btS16: tbts16(P1^) := 65;
      btU32: tbtu32(P1^) := 65;
      btS32: tbts32(P1^) := 65;
      btS64: tbts64(P1^) := 65;
      btU64: tbtu64(P1^) := 65;
      btSingle: tbtsingle(P1^) := 1.5;
      btDouble: tbtdouble(P1^) := 1.5;
      btExtended: tbtextended(P1^) := 1.5;
      btCurrency: tbtcurrency(P1^) := 1.5;
      btString: tbtstring(P1^) := 'A';
      btAnsiString: TbtAnsiString(P1^) := 'A';
      btWideString: tbtwidestring(P1^) := 'A';
      btUnicodeString: tbtunicodestring(P1^) := 'A';
      btChar: tbtchar(P1^) := 'A';
      btAnsiChar: TbtAnsiChar(P1^) := 'A';
      btWideChar: tbtwidechar(P1^) := 'A';
      btPChar: tbtstring(P1^) := 'A';
      btPAnsiChar: TbtAnsiString(P1^) := 'A';
      btPWideChar: tbtunicodestring(P1^) := 'A';
      btVariant: Variant(P1^) := 65;
    end;
    RN(RtStackGets(S));
    { as the host's own string: the one of the two above that its width says }
    try
      {$IFDEF UNICODE}
      if S.GetString(-1) <> string(S.GetUnicodeString(-1)) then
      {$ELSE}
      if S.GetString(-1) <> string(S.GetAnsiString(-1)) then
      {$ENDIF}
        RN('GetString differs');
    except
      on X: Exception do
        ;
    end;
    S.Pop;
  finally
    S.Free;
    RtFreeTypes;
    E.Free;
  end;
end;

procedure RtStackSetRun;
var
  E: TPSExec;
  S: TPSStack;
  T: TPSTypeRec;
  lObj: TObject;
begin
  E := TPSExec.Create;
  S := TPSStack.Create;
  lObj := TObject.Create;
  try
    T := RtNewType(E, GRtBT);
    S.PushType(T);
    RN(RtStackSets(S, lObj));
    S.Pop;
  finally
    lObj.Free;
    S.Free;
    RtFreeTypes;
    E.Free;
  end;
end;

{ a set reads as its first byte }
procedure RtStackSetRead;
var
  E: TPSExec;
  S: TPSStack;
  T: TPSTypeRec;
begin
  E := TPSExec.Create;
  S := TPSStack.Create;
  try
    T := TPSTypeRec_Set.Create(E);
    T.BaseType := btSet;
    TPSTypeRec_Set(T).aBitSize := 16;
    TPSTypeRec_Set(T).aByteSize := 2;
    RtKeep(T);
    PByte(@PPSVariantData(S.PushType(T)).Data)^ := 5;
    RI(S.GetUInt(-1));
    RB(S.GetBool(-1));
    S.Pop;
  finally
    S.Free;
    RtFreeTypes;
    E.Free;
  end;
end;

{ VSetPointerTo: what a pointer variable points to, its old owned value gone }
procedure RtSetPointerRun;
var
  E: TPSExec;
  TI, TP, TS: TPSTypeRec;
  V: PPSVariant;
  lI: Longint;
  lS: TbtString;
begin
  E := TPSExec.Create;
  try
    TI := RtNewType(E, btS32);
    TS := RtNewType(E, btString);
    TP := RtNewType(E, btPointer);
    V := CreateHeapVariant(TP);
    lI := 8;
    VSetPointerTo(V, @lI, TI);
    RI(VGetInt(V));
    VSetInt(V, 9);
    RI(lI);
    lS := 'x';
    VSetPointerTo(V, @lS, TS);
    RS(VGetString(V));
    PPSVariantPointer(V)^.DataDest := nil;
    PPSVariantPointer(V)^.DestType := nil;
    DestroyHeapVariant(V);
    { of what is no pointer: nothing }
    V := CreateHeapVariant(TI);
    VSetInt(V, 3);
    VSetPointerTo(V, @lI, TI);
    RI(VGetInt(V));
    DestroyHeapVariant(V);
    try
      VSetPointerTo(V, nil, TI);
    except
      on X: Exception do
        RN(X.Message);
    end;
    try
      VSetPointerTo(V, @lI, nil);
    except
      on X: Exception do
        RN(X.Message);
    end;
  finally
    RtFreeTypes;
    E.Free;
  end;
end;

{ through a pointer, as a var parameter arrives: to a value, to nothing }
procedure RtStackPointerRun;
var
  E: TPSExec;
  S: TPSStack;
  TI, TP: TPSTypeRec;
  V: PPSVariantPointer;
  lInt: Longint;
  lObj: TObject;
begin
  E := TPSExec.Create;
  S := TPSStack.Create;
  lObj := TObject.Create;
  try
    TI := RtNewType(E, btS32);
    TP := RtNewType(E, btPointer);
    lInt := 65;
    V := PPSVariantPointer(S.PushType(TP));
    V^.DataDest := @lInt;
    V^.DestType := TI;
    V^.FreeIt := False;
    RN(RtStackGets(S));
    RN(RtStackSets(S, lObj));
    V^.DataDest := nil;
    RN(RtStackGets(S));
    RN(RtStackSets(S, lObj));
    V^.DataDest := @lInt;
    V^.DestType := nil;
    RN(RtStackGets(S));
    RN(RtStackSets(S, lObj));
    V^.DestType := TI;
    S.Pop;
  finally
    lObj.Free;
    S.Free;
    RtFreeTypes;
    E.Free;
  end;
end;

{ from the base, a positive number }
procedure RtStackForwardRun;
var
  E: TPSExec;
  S: TPSStack;
  T: TPSTypeRec;
  lF: PIFVariant;
begin
  E := TPSExec.Create;
  S := TPSStack.Create;
  try
    T := RtNewType(E, btS32);
    S.PushType(T);
    S.PushType(T);
    S.SetInt(0, 1);
    S.SetUInt(1, 2);
    RI(S.GetInt(0));
    RI(S.GetInt(1));
    RI(S.GetUInt(0));
    RI(S.GetInt64(1));
    RI(Int64(S.GetUInt64(0)));
    RI(Round(S.GetReal(1)));
    RI(Round(S.GetCurrency(0)));
    RB(S.GetBool(0));
    S.SetBool(0, False);
    RB(S.GetBool(0));
    S.SetInt64(0, 3);
    RI(S.GetInt(0));
    S.SetUInt64(0, 4);
    RI(S.GetInt(0));
    S.SetCurrency(0, 5);
    RN('no');
  except
    on X: Exception do
      RN(X.Message);
  end;
  try
    S.SetReal(0, 5);
    RN('no');
  except
    on X: Exception do
      RN(X.Message);
  end;
  try
    S.SetClass(0, nil);
    RN('no');
  except
    on X: Exception do
      RN(X.Message);
  end;
  try
    S.SetAnsiString(0, 'x');
    RN('no');
  except
    on X: Exception do
      RN(X.Message);
  end;
  try
    S.SetUnicodeString(0, 'x');
    RN('no');
  except
    on X: Exception do
      RN(X.Message);
  end;
  try
    S.SetWideString(0, 'x');
    RN('no');
  except
    on X: Exception do
      RN(X.Message);
  end;
  try
    S.SetUInt(0, 5);
    RB(S.GetClass(0) = nil);
  except
    on X: Exception do
      RN(X.Message);
  end;
  try
    RS(string(S.GetAnsiString(0)));
  except
    on X: Exception do
      RN(X.Message);
  end;
  S.PushType(RtNewType(E, btDouble));
  try
    RS(string(S.GetUnicodeString(2)));
  except
    on X: Exception do
      RN(X.Message);
  end;
  try
    RS(string(S.GetWideString(2)));
  except
    on X: Exception do
      RN(X.Message);
  end;
  try
    { numbers past either end find nothing }
    lF := S[100];
    RB(lF = nil);
    lF := S[-1];
    RB(lF = nil);
  finally
    S.Free;
    RtFreeTypes;
    E.Free;
  end;
end;

{ an array of integers reads as a wide string, an element a character or a half }
procedure RtStackArrayRun;
var
  E: TPSExec;
  S: TPSStack;
  TA, TEl: TPSTypeRec;
  P1: Pointer;

  procedure One(El: TPSBaseType; Len: Integer);
  var
    i: Integer;
  begin
    TEl := RtNewType(E, El);
    TA := TPSTypeRec_Array.Create(E);
    TA.BaseType := btArray;
    TPSTypeRec_Array(TA).ArrayType := TEl;
    RtKeep(TA);
    P1 := @PPSVariantData(S.PushType(TA)).Data;
    PSDynArraySetLength(Pointer(P1^), TA, Len);
    if El = btU16 then
      for i := 0 to Len - 1 do
        PWordArray(Pointer(P1^))^[i] := 65 + i;
    if El = btU8 then
      for i := 0 to Len - 1 do
        if Odd(i) then
          tbtu8(Pointer(IPointer(P1^) + IPointer(i))^) := 0
        else
          tbtu8(Pointer(IPointer(P1^) + IPointer(i))^) := 65 + i;
    try
      RN(RtTxt(string(S.GetWideString(-1))));
    except
      on X: Exception do
        RN(X.Message);
    end;
    try
      RN(RtTxt(string(S.GetUnicodeString(-1))));
    except
      on X: Exception do
        RN(X.Message);
    end;
    S.Pop;
  end;

begin
  E := TPSExec.Create;
  S := TPSStack.Create;
  try
    One(btU16, 2);
    One(btU16, 0);
    One(btU8, 4);
    One(btU8, 3);
    One(btString, 1);
    { a static array is refused }
    TA := TPSTypeRec_StaticArray.Create(E);
    TA.BaseType := btStaticArray;
    TPSTypeRec_Array(TA).ArrayType := RtNewType(E, btU16);
    TPSTypeRec_StaticArray(TA).Size := 2;
    RtKeep(TA);
    S.PushType(TA);
    try
      RN(RtTxt(string(S.GetWideString(-1))));
    except
      on X: Exception do
        RN(X.Message);
    end;
    try
      RN(RtTxt(string(S.GetUnicodeString(-1))));
    except
      on X: Exception do
        RN(X.Message);
    end;
    S.Pop;
  finally
    S.Free;
    RtFreeTypes;
    E.Free;
  end;
end;

{ the elements of a Get for a character of an empty text, and PSGetRecField and PSGetArrayField on what they are for
  and what they are not }
procedure RtFieldsRun;
var
  E: TPSExec;
  TI, TS, TArr, TStat, TRec, TPtr, TStatP, TArrP: TPSTypeRec;
  V: PPSVariant;
  P1: Pointer;
  lI: TPSVariantIFC;
  lS: TbtString;
  lInner: TPSVariantIFC;
  lA: array[0..1] of TPSVariantIFC;
  lVal: Longint;
begin
  E := TPSExec.Create;
  try
    TI := RtNewType(E, btS32);
    TS := RtNewType(E, btString);
    TPtr := RtNewType(E, btPointer);
    lS := '';
    RI(Ord(PSGetAnsiChar(@lS, TS)));
    RI(Ord(PSGetWideChar(@lS, TS)));
    lS := 'x';
    RI(Ord(PSGetAnsiChar(@lS, TS)));
    RI(Ord(PSGetWideChar(@lS, TS)));
    { of no container }
    lVal := 5;
    lI := PSGetRecField(RtIfc(@lVal, TI), 0);
    RB(lI.Dta = nil);
    RB(lI.aType = nil);
    lI := PSGetArrayField(RtIfc(@lVal, TI), 0);
    RB(lI.Dta = nil);
    RB(lI.aType = nil);
    { past either end }
    TArr := TPSTypeRec_Array.Create(E);
    TArr.BaseType := btArray;
    TPSTypeRec_Array(TArr).ArrayType := TI;
    RtKeep(TArr);
    V := CreateHeapVariant(TArr);
    P1 := @PPSVariantData(V).Data;
    PSDynArraySetLength(Pointer(P1^), TArr, 2);
    Longint(Pointer(IPointer(P1^) + 4)^) := 8;
    lI := PSGetArrayField(RtIfc(P1, TArr), 1);
    RI(Longint(lI.Dta^));
    lI := PSGetArrayField(RtIfc(P1, TArr), 2);
    RB(lI.Dta = nil);
    lI := PSGetArrayField(RtIfc(P1, TArr), -1);
    RB(lI.aType = nil);
    DestroyHeapVariant(V);
    TStat := TPSTypeRec_StaticArray.Create(E);
    TStat.BaseType := btStaticArray;
    TPSTypeRec_StaticArray(TStat).ArrayType := TI;
    TPSTypeRec_StaticArray(TStat).Size := 2;
    RtKeep(TStat);
    V := CreateHeapVariant(TStat);
    P1 := @PPSVariantData(V).Data;
    Longint(Pointer(IPointer(P1) + 4)^) := 9;
    lI := PSGetArrayField(RtIfc(P1, TStat), 1);
    RI(Longint(lI.Dta^));
    lI := PSGetArrayField(RtIfc(P1, TStat), 2);
    RB(lI.Dta = nil);
    DestroyHeapVariant(V);
    TRec := TPSTypeRec_Record.Create(E);
    TRec.BaseType := btRecord;
    TPSTypeRec_Record(TRec).FieldTypes.Add(TI);
    TPSTypeRec_Record(TRec).RealFieldOffsets.Add(Pointer(0));
    RtKeep(TRec);
    V := CreateHeapVariant(TRec);
    P1 := @PPSVariantData(V).Data;
    Longint(P1^) := 3;
    lI := PSGetRecField(RtIfc(P1, TRec), 0);
    RI(Longint(lI.Dta^));
    lI := NewTPSVariantRecordIFC(V, 0);
    RI(Longint(lI.Dta^));
    DestroyHeapVariant(V);
    V := CreateHeapVariant(TI);
    lI := NewTPSVariantRecordIFC(V, 0);
    RB(lI.Dta = nil);
    DestroyHeapVariant(V);
    lI := NewTPSVariantIFC(nil, True);
    RB(lI.aType = nil);
    { an array of pointers holds the values of an open array, static and dynamic: see CreateOpenArray }
    TStatP := TPSTypeRec_StaticArray.Create(E);
    TStatP.BaseType := btStaticArray;
    TPSTypeRec_StaticArray(TStatP).ArrayType := TPtr;
    TPSTypeRec_StaticArray(TStatP).Size := 2;
    RtKeep(TStatP);
    lInner := RtIfc(@lVal, TI);
    lA[0] := lInner;
    lA[1] := lInner;
    lVal := 77;
    if SizeOf(TPSVariantIFC) <= 3 * SizeOf(Pointer) then
    begin
      GetMem(P1, 6 * SizeOf(Pointer));
      try
        FillChar(P1^, 6 * SizeOf(Pointer), 0);
        Move(lInner, Pointer(IPointer(P1) + 3 * SizeOf(Pointer))^, SizeOf(lInner));
        lI := PSGetArrayField(RtIfc(P1, TStatP), 1);
        RI(Longint(lI.Dta^));
        lI := PSGetArrayField(RtIfc(@lA, TStatP), 2);
        RB(lI.Dta = nil);
      finally
        FreeMem(P1);
      end;
    end;
    TArrP := TPSTypeRec_Array.Create(E);
    TArrP.BaseType := btArray;
    TPSTypeRec_Array(TArrP).ArrayType := TPtr;
    RtKeep(TArrP);
    P1 := nil;
    PSDynArraySetLength(P1, TArrP, 2);
    Move(lInner, P1^, SizeOf(lInner));
    lI := PSGetArrayField(RtIfc(@P1, TArrP), 0);
    RI(Longint(lI.Dta^));
    FillChar(P1^, 2 * 3 * SizeOf(Pointer), 0);
    PSDynArraySetLength(P1, TArrP, 0);
  finally
    RtFreeTypes;
    E.Free;
  end;
end;

{ capacity, chunks, sizes }
procedure RtStackGrowRun;
var
  E: TPSExec;
  S: TPSStack;
  T, TBig, TStr, TPtr: TPSTypeRec;
  i: Integer;
  lFirst: PPSVariant;
  lPtr: PPSVariantPointer;
  lOther: Longint;
  lMany: Integer;
begin
  E := TPSExec.Create;
  S := TPSStack.Create;
  try
    T := RtNewType(E, btS32);
    TStr := RtNewType(E, btString);
    { one block, moved when it grows; the capacity holds at least the length }
    RI(S.Capacity);
    RI(S.Length);
    RB(S.DataPtr <> nil);
    for i := 1 to 10000 do
      S.PushType(T);
    RB(S.Capacity >= S.Length);
    S.SetInt(0, 7);
    RI(S.GetInt(0));
    try
      S.Capacity := 1;
    except
      on X: Exception do
        RN(X.Message);
    end;
    S.Capacity := S.Length;
    S.Capacity := S.Length + 16;
    for i := 1 to 10000 do
      S.Pop;
    { a pointer into the stack moves with the data }
    TPtr := RtNewType(E, btPointer);
    lFirst := S.PushType(T);
    PPSVariantS32(lFirst)^.Data := 31;
    lPtr := PPSVariantPointer(S.PushType(TPtr));
    lPtr^.DataDest := @PPSVariantS32(lFirst)^.Data;
    lPtr^.DestType := T;
    lPtr^.FreeIt := False;
    for i := 1 to 20000 do
      S.PushType(T);
    lPtr := PPSVariantPointer(S[1]);
    RI(Longint(lPtr^.DataDest^));
    RB(lPtr^.DataDest = @PPSVariantS32(S[0])^.Data);
    for i := 1 to 20000 do
      S.Pop;
    { and one pointing elsewhere stays }
    lPtr^.DataDest := @lOther;
    S.Capacity := S.Length + 16;
    for i := 1 to 20000 do
      S.PushType(T);
    lPtr := PPSVariantPointer(S[1]);
    RB(lPtr^.DataDest = @lOther);
    for i := 1 to 20000 do
      S.Pop;
    lPtr^.DataDest := nil;
    S.Pop;
    S.Pop;
    RI(S.Count);
    RI(S.Length);
    { a string on it: Clear lets it go, and no capacity is left }
    tbtstring(Pointer(IPointer(S.PushType(TStr)) + PointerSize)^) := 'x';
    S.Clear;
    RI(S.Capacity);
    RI(S.Count);
    { and it grows again from nothing }
    S.PushType(T);
    S.SetInt(-1, 9);
    RI(S.GetInt(-1));
    S.Pop;
  finally
    S.Free;
  end;
  S := TPSStack.Create;
  try
    S.UseChunks;
    S.UseChunks;
    T := RtNewType(E, btS32);
    lFirst := S.PushType(T);
    PPSVariantS32(lFirst)^.Data := 11;
    { the dirty heap keeps back every block the growing list moves from }
    lMany := 200000;
    if DirtyHeapOn then
      lMany := 20000;
    for i := 1 to lMany do
      S.PushType(T);
    { values do not move }
    RB(S[0] = lFirst);
    RI(PPSVariantS32(lFirst)^.Data);
    { a value larger than a chunk }
    TBig := TPSTypeRec_StaticArray.Create(E);
    TBig.BaseType := btStaticArray;
    TPSTypeRec_StaticArray(TBig).ArrayType := T;
    TPSTypeRec_StaticArray(TBig).Size := 100000;
    RtKeep(TBig);
    S.PushType(TBig);
    RB(S[0] = lFirst);
    S.Pop;
    for i := 1 to lMany do
      S.Pop;
    RI(S.Count);
    { a value larger than the chunk kept for it: the chunk goes for a larger one }
    TBig := TPSTypeRec_StaticArray.Create(E);
    TBig.BaseType := btStaticArray;
    TPSTypeRec_StaticArray(TBig).ArrayType := T;
    TPSTypeRec_StaticArray(TBig).Size := 200000;
    RtKeep(TBig);
    S.PushType(TBig);
    RB(S[0] = lFirst);
    { one more of them: past a size, the chunks stop doubling }
    S.PushType(TBig);
    S.Pop;
    S.Pop;
    { what no memory holds leaves the stack as it was. On 64 bits it fits }
    try
      S.Push(2000000000)^.FType := T;
      S.Pop;
    except
      on X: EOutOfMemory do
        ;
    end;
    RI(S.Count);
    { the next chunks are kept, and used again }
    for i := 1 to lMany do
      S.PushType(T);
    for i := 1 to lMany do
      S.Pop;
    S.Pop;
    S.Capacity := 0;
    S.Clear;
    RI(S.Capacity);
    S.PushType(T);
    S.SetInt(-1, 12);
    RI(S.GetInt(-1));
    { past what its lengths can hold }
    try
      S.Push(-1);
    except
      on X: Exception do
        RN(X.Message);
    end;
    try
      S.Push(High(Longint));
    except
      on X: Exception do
        RN(X.Message);
    end;
    RI(S.Count);
  finally
    S.Free;
    RtFreeTypes;
    E.Free;
  end;
end;

{ ---- a value of each kind as text, and back }
function RtToStrAll(const V: TPSVariantIFC): string;
begin
  Result := RtTxt(PSVariantToString(V, False)) + ' | ' + RtTxt(PSVariantToString(V, True)) + ' | ' +
    RtTxt(PSVariantToString(V, False, True)) + ' | ' + RtTxt(PSVariantToString(V, True, True));
  { the older routine, where it knows the type: see the known tests for the others }
  if (V.aType.BaseType <> btAnsiString) and (V.aType.BaseType <> btAnsiChar) and (V.aType.BaseType <> btPAnsiChar) and
    (V.aType.BaseType <> btPointer) then
    Result := Result + ' | ' + RtTxt(string(PSVariantToString(V, TbtString(''))));
end;

{ the older text routine on what came later }
procedure RtOldTextRun;
var
  E: TPSExec;
  T: TPSTypeRec;
  V: PPSVariant;
  P1: Pointer;
begin
  E := TPSExec.Create;
  try
    T := RtNewType(E, GRtBT);
    V := CreateHeapVariant(T);
    try
      P1 := @PPSVariantData(V).Data;
      case GRtBT of
        btAnsiString, btPAnsiChar: TbtAnsiString(P1^) := 'an';
        btAnsiChar: TbtAnsiChar(P1^) := 'a';
      end;
      RN(string(PSVariantToString(RtIfc(P1, T), TbtString(''))));
    finally
      DestroyHeapVariant(V);
    end;
  finally
    RtFreeTypes;
    E.Free;
  end;
end;

{ the older text routine on a pointer that points to a value }
procedure RtOldPointerRun;
var
  E: TPSExec;
  TI, TP: TPSTypeRec;
  V: PPSVariant;
  lI: Longint;
begin
  E := TPSExec.Create;
  try
    TI := RtNewType(E, btS32);
    TP := RtNewType(E, btPointer);
    V := CreateHeapVariant(TP);
    try
      lI := 9;
      PPSVariantPointer(V)^.DataDest := @lI;
      PPSVariantPointer(V)^.DestType := TI;
      RN(string(PSVariantToString(RtIfc(@PPSVariantData(V).Data, TP), TbtString(''))));
      PPSVariantPointer(V)^.DataDest := nil;
      PPSVariantPointer(V)^.DestType := nil;
    finally
      DestroyHeapVariant(V);
    end;
  finally
    RtFreeTypes;
    E.Free;
  end;
end;

procedure RtVariantToStringRun;
var
  E: TPSExec;
  T: TPSTypeRec;
  V: PPSVariant;
  P1: Pointer;
begin
  E := TPSExec.Create;
  try
    T := RtNewType(E, GRtBT);
    V := CreateHeapVariant(T);
    try
      P1 := @PPSVariantData(V).Data;
      case GRtBT of
        btU8: tbtu8(P1^) := 200;
        btS8: tbts8(P1^) := -5;
        btU16: tbtu16(P1^) := 60000;
        btS16: tbts16(P1^) := -300;
        btU32: tbtu32(P1^) := 4000000000;
        btS32: tbts32(P1^) := -7;
        btS64: tbts64(P1^) := 5000000000;
        btU64: tbtu64(P1^) := 6000000000;
        btSingle: tbtsingle(P1^) := 1.5;
        btDouble: tbtdouble(P1^) := 2.5;
        btExtended: tbtextended(P1^) := 3.5;
        btCurrency: tbtcurrency(P1^) := 4.5;
        btString: tbtstring(P1^) := 'it''s';
        btAnsiString: TbtAnsiString(P1^) := 'an';
        btWideString: tbtwidestring(P1^) := 'wi';
        btUnicodeString: tbtunicodestring(P1^) := 'un';
        btChar: tbtchar(P1^) := 'c';
        btAnsiChar: TbtAnsiChar(P1^) := 'd';
        btWideChar: tbtwidechar(P1^) := 'e';
        btPChar: tbtstring(P1^) := 'pc';
        btPAnsiChar: TbtAnsiString(P1^) := 'pa';
        btPWideChar: tbtunicodestring(P1^) := 'pw';
        btProcPtr: tbtu32(P1^) := 3;
      end;
      RN(RtToStrAll(RtIfc(P1, T)));
    finally
      DestroyHeapVariant(V);
    end;
  finally
    RtFreeTypes;
    E.Free;
  end;
end;

procedure RtVariantToStringMore;
var
  E: TPSExec;
  TI, TS, TSet, TRec, TArr, TStat, TPtr, TVar: TPSTypeRec;
  V: PPSVariant;
  P1: Pointer;
  lInt: Longint;
  lV: Variant;
  i: Integer;
  TOther: TPSTypeRec;
  lBlank: array[0..3] of Pointer;
  lDisp: IDispatch;
  lUnk: IUnknown;
begin
  E := TPSExec.Create;
  try
    TI := RtNewType(E, btS32);
    TS := RtNewType(E, btString);
    TVar := RtNewType(E, btVariant);
    { a type no text is written of, an interface, a routine, an empty P-char }
    TOther := RtNewType(E, btReturnAddress);
    FillChar(lBlank, SizeOf(lBlank), 0);
    RN(PSVariantToString(RtIfc(@lBlank, TOther), False));
    RN(string(PSVariantToString(RtIfc(@lBlank, TOther), TbtString(''))));
    TOther := RtNewType(E, btInterface);
    RN(PSVariantToString(RtIfc(@lBlank, TOther), False));
    RN(PSVariantToString(RtIfc(@lBlank, TOther), True));
    RN(string(PSVariantToString(RtIfc(@lBlank, TOther), TbtString(''))));
    TOther := RtNewType(E, btProcPtr);
    RN(string(PSVariantToString(RtIfc(@lBlank, TOther), TbtString(''))));
    TOther := RtNewType(E, btPChar);
    RN(PSVariantToString(RtIfc(@lBlank, TOther), False));
    RN(string(PSVariantToString(RtIfc(@lBlank, TOther), TbtString(''))));
    TOther := RtNewType(E, btPWideChar);
    RN(PSVariantToString(RtIfc(@lBlank, TOther), False));
    RN(string(PSVariantToString(RtIfc(@lBlank, TOther), TbtString(''))));
    TOther := RtNewType(E, btPAnsiChar);
    RN(PSVariantToString(RtIfc(@lBlank, TOther), False));
    TPtr := RtNewType(E, btPointer);
    { empty things }
    RN(PSVariantToString(RtIfc(nil, TI), False));
    RN(PSVariantToString(RtIfc(@lInt, nil), False));
    RN(string(PSVariantToString(RtIfc(nil, TI), TbtString(''))));
    { nil P-chars }
    { a set }
    TSet := TPSTypeRec_Set.Create(E);
    TSet.BaseType := btSet;
    TPSTypeRec_Set(TSet).aBitSize := 16;
    TPSTypeRec_Set(TSet).aByteSize := 2;
    RtKeep(TSet);
    V := CreateHeapVariant(TSet);
    P1 := @PPSVariantData(V).Data;
    RN(RtToStrAll(RtIfc(P1, TSet)));
    PByte(P1)^ := 5;
    RN(RtToStrAll(RtIfc(P1, TSet)));
    DestroyHeapVariant(V);
    { a set too long for one text }
    TSet := TPSTypeRec_Set.Create(E);
    TSet.BaseType := btSet;
    TPSTypeRec_Set(TSet).aBitSize := 256;
    TPSTypeRec_Set(TSet).aByteSize := 32;
    RtKeep(TSet);
    V := CreateHeapVariant(TSet);
    P1 := @PPSVariantData(V).Data;
    FillChar(P1^, 32, 255);
    RN(RtTxt(PSVariantToString(RtIfc(P1, TSet), False)));
    DestroyHeapVariant(V);
    { a record }
    TRec := TPSTypeRec_Record.Create(E);
    TRec.BaseType := btRecord;
    TPSTypeRec_Record(TRec).FieldTypes.Add(TI);
    TPSTypeRec_Record(TRec).RealFieldOffsets.Add(Pointer(0));
    TPSTypeRec_Record(TRec).FieldTypes.Add(TS);
    TPSTypeRec_Record(TRec).RealFieldOffsets.Add(Pointer(4));
    RtKeep(TRec);
    V := CreateHeapVariant(TRec);
    P1 := @PPSVariantData(V).Data;
    Longint(P1^) := 7;
    tbtstring(Pointer(IPointer(P1) + 4)^) := 'f';
    RN(RtToStrAll(RtIfc(P1, TRec)));
    tbtstring(Pointer(IPointer(P1) + 4)^) := 'ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff';
    RN(RtTxt(PSVariantToString(RtIfc(P1, TRec), False)));
    DestroyHeapVariant(V);
    { too long for one text: what follows goes }
    TPSTypeRec_Record(TRec).FieldTypes.Add(TI);
    TPSTypeRec_Record(TRec).RealFieldOffsets.Add(Pointer(4 + PointerSize));
    TRec.CalcSize;
    V := CreateHeapVariant(TRec);
    P1 := @PPSVariantData(V).Data;
    tbtstring(Pointer(IPointer(P1) + 4)^) := 'ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff';
    RN(RtTxt(PSVariantToString(RtIfc(P1, TRec), False)));
    DestroyHeapVariant(V);
    { a dynamic array }
    TArr := TPSTypeRec_Array.Create(E);
    TArr.BaseType := btArray;
    TPSTypeRec_Array(TArr).ArrayType := TI;
    RtKeep(TArr);
    V := CreateHeapVariant(TArr);
    P1 := @PPSVariantData(V).Data;
    RN(RtToStrAll(RtIfc(P1, TArr)));
    PSDynArraySetLength(Pointer(P1^), TArr, 2);
    Longint(Pointer(P1^)^) := 8;
    RN(RtToStrAll(RtIfc(P1, TArr)));
    PSDynArraySetLength(Pointer(P1^), TArr, 40);
    RN(RtTxt(PSVariantToString(RtIfc(P1, TArr), False)));
    DestroyHeapVariant(V);
    { a static array }
    TStat := TPSTypeRec_StaticArray.Create(E);
    TStat.BaseType := btStaticArray;
    TPSTypeRec_StaticArray(TStat).ArrayType := TS;
    TPSTypeRec_StaticArray(TStat).Size := 2;
    RtKeep(TStat);
    V := CreateHeapVariant(TStat);
    P1 := @PPSVariantData(V).Data;
    tbtstring(P1^) := 'q';
    RN(RtToStrAll(RtIfc(P1, TStat)));
    DestroyHeapVariant(V);
    { a pointer: to nothing, to something }
    V := CreateHeapVariant(TPtr);
    P1 := @PPSVariantData(V).Data;
    RN(RtToStrAll(RtIfc(P1, TPtr)));
    lInt := 9;
    PPSVariantPointer(V)^.DataDest := @lInt;
    PPSVariantPointer(V)^.DestType := TI;
    RN(RtToStrAll(RtIfc(P1, TPtr)));
    PPSVariantPointer(V)^.DataDest := nil;
    PPSVariantPointer(V)^.DestType := nil;
    DestroyHeapVariant(V);
    { a Variant of each kind }
    V := CreateHeapVariant(TVar);
    P1 := @PPSVariantData(V).Data;
    RN(RtToStrAll(RtIfc(P1, TVar)));
    Variant(P1^) := Null;
    RN(RtToStrAll(RtIfc(P1, TVar)));
    lInt := 5;
    Variant(P1^) := lInt;
    RN(RtToStrAll(RtIfc(P1, TVar)));
    Variant(P1^) := WideString('w''s');
    RN(RtToStrAll(RtIfc(P1, TVar)));
    Variant(P1^) := AnsiString('a''s');
    RN(RtToStrAll(RtIfc(P1, TVar)));
    Variant(P1^) := True;
    RN(RtToStrAll(RtIfc(P1, TVar)));
    lV := VarArrayCreate([1, 2], varVariant);
    lV[1] := 'x';
    lV[2] := 2;
    Variant(P1^) := lV;
    RN(RtTxt(PSVariantToString(RtIfc(P1, TVar), False)));
    RN(RtTxt(PSVariantToString(RtIfc(P1, TVar), True)));
    lV := VarArrayCreate([0, 40], varVariant);
    Variant(P1^) := lV;
    RN(RtTxt(PSVariantToString(RtIfc(P1, TVar), False)));
    for i := 0 to 40 do
      lV[i] := 'x';
    Variant(P1^) := lV;
    RN(RtTxt(PSVariantToString(RtIfc(P1, TVar), False)));
    { what no string can be }
    lDisp := nil;
    Variant(P1^) := lDisp;
    RN(RtToStrAll(RtIfc(P1, TVar)));
    lUnk := nil;
    Variant(P1^) := lUnk;
    RN(RtTxt(PSVariantToString(RtIfc(P1, TVar), False)));
    RB(Pos('Exception: ', string(PSVariantToString(RtIfc(P1, TVar), TbtString('')))) = 1);
    Variant(P1^) := VarArrayCreate([0, 0], varVariant);
    RB(Pos('Exception: ', string(PSVariantToString(RtIfc(P1, TVar), TbtString('')))) = 1);
    Variant(P1^) := Unassigned;
    DestroyHeapVariant(V);
    lV := Unassigned;
  finally
    RtFreeTypes;
    E.Free;
  end;
end;

{ a class's published properties, by name and through a path }
{$M+}
type
  TRtKind = (rkOne, rkTwo);
  TRtSmall = set of TRtKind;
  TRtProps = class(TPersistent)
  private
    FI: Integer; FC: Cardinal; FCh: Char; FWC: WideChar; FK: TRtKind; FB: Boolean; FI64: Int64; FU64: UInt64; FD: Double;
    FS: string; FAS: AnsiString; FWS: WideString; FSm: TRtSmall; FN: TRtProps; FM: TNotifyEvent; FV: Variant;
    {$IFDEF UNICODE}FU: UnicodeString;{$ENDIF}
    FSS: ShortString;
    FIF: IUnknown;
  published
    property PI: Integer read FI write FI;
    property PC: Cardinal read FC write FC;
    property PCh: Char read FCh write FCh;
    property PWC: WideChar read FWC write FWC;
    property PK: TRtKind read FK write FK;
    property PB: Boolean read FB write FB;
    property PI64: Int64 read FI64 write FI64;
    property PU64: UInt64 read FU64 write FU64;
    property PD: Double read FD write FD;
    property PS: string read FS write FS;
    property PAS: AnsiString read FAS write FAS;
    property PWS: WideString read FWS write FWS;
    property PSm: TRtSmall read FSm write FSm;
    property PN: TRtProps read FN write FN;
    property PM: TNotifyEvent read FM write FM;
    property PV: Variant read FV write FV;
    {$IFDEF UNICODE}property PU: UnicodeString read FU write FU;{$ENDIF}
    property PSS: ShortString read FSS write FSS;
    property PIF: IUnknown read FIF write FIF;
  end;
{$M-}

procedure RtPropsRun;
var
  E: TPSExec;
  T: TPSTypeRec;
  O: TRtProps;
  lIfc: TPSVariantIFC;

  procedure One(const Name: TbtString);
  begin
    RN(RtTxt(string(PSVariantToString(lIfc, Name))));
  end;

begin
  E := TPSExec.Create;
  O := TRtProps.Create;
  O.FN := TRtProps.Create;
  try
    T := RtNewType(E, btClass);
    O.PI := -5;
    O.PC := 4000000000;
    O.PCh := 'c';
    O.PWC := 'w';
    O.PK := rkTwo;
    O.PB := True;
    O.PI64 := 5000000000;
    O.PU64 := 6000000000;
    O.PD := 1.5;
    O.PS := 's''t';
    O.PAS := 'an';
    O.PWS := 'wi';
    O.PSm := [rkOne];
    O.PV := 1;
    O.FN.PI := 77;
    {$IFDEF UNICODE}O.PU := 'un';{$ENDIF}
    O.PSS := 'sh';
    lIfc := RtIfc(@O, T);
    One('');
    One('PI');
    One('pi');
    One(' PI ');
    One('PC');
    One('PCH');
    One('PWC');
    One('PK');
    One('PB');
    One('PI64');
    One('PU64');
    One('PD');
    One('PS');
    One('PAS');
    One('PWS');
    One('PSM');
    One('PM');
    One('PV');
    One('PSS');
    One('PIF');
    One('PN');
    One('PN.PI');
    One('PN.PN');
    One('PN.PN.PI');
    One('NOSUCH');
    One('PI.PI');
    One('PS.PI');
    One('PN.NOSUCH');
    { nil }
    lIfc := RtIfc(nil, T);
    One('PI');
    O.FN.Free;
    O.FN := nil;
    lIfc := RtIfc(@O, T);
    One('PN');
    One('PN.PI');
  finally
    O.FN.Free;
    O.Free;
    RtFreeTypes;
    E.Free;
  end;
end;

{$IFDEF UNICODE}
procedure RtNativeVarTextRun;
var
  E: TPSExec;
  T: TPSTypeRec;
  V: Variant;
begin
  E := TPSExec.Create;
  try
    T := RtNewType(E, btVariant);
    V := string('s''s');
    RN(RtToStrAll(RtIfc(@V, T)));
    V := Unassigned;
  finally
    RtFreeTypes;
    E.Free;
  end;
end;

procedure RtPropUnicodeRun;
var
  E: TPSExec;
  O: TRtProps;
begin
  E := TPSExec.Create;
  O := TRtProps.Create;
  try
    O.PU := 'un';
    RN(RtTxt(string(PSVariantToString(RtIfc(@O, RtNewType(E, btClass)), 'PU'))));
  finally
    O.Free;
    RtFreeTypes;
    E.Free;
  end;
end;
{$ENDIF}

{ the text routine for objects: a TStrings, a caption, a title, text, lines, strings, and nothing of these }
{$M+}
type
  TRtCap = class(TPersistent)
  private
    FV: string;
  published
    property Caption: string read FV write FV;
  end;
  TRtTitle = class(TPersistent)
  private
    FV: string;
  published
    property Title: string read FV write FV;
  end;
  TRtTxt = class(TPersistent)
  private
    FV: string;
  published
    property Text: string read FV write FV;
  end;
  TRtLines = class(TPersistent)
  private
    FV: TStrings;
  published
    property Lines: TStrings read FV write FV;
  end;
  TRtStrs = class(TPersistent)
  private
    FV: TStrings;
  published
    property Strings: TStrings read FV write FV;
  end;
  TRtBadCap = class(TPersistent)
  private
    function GetV: string;
    procedure SetV(const S: string);
  published
    property Caption: string read GetV write SetV;
  end;
{$M-}

function TRtBadCap.GetV: string;
begin
  raise Exception.Create('no caption');
end;

procedure TRtBadCap.SetV(const S: string);
begin
  raise Exception.Create('no caption');
end;

procedure RtObjTextOne(T: TPSTypeRec; O: TObject);
begin
  RN(RtTxt(PSVariantToString(RtIfc(@O, T), False)));
  StringToPSVariant(RtIfc(@O, T), 'new');
  RN(RtTxt(PSVariantToString(RtIfc(@O, T), True)));
end;

procedure RtObjTextRun;
var
  E: TPSExec;
  T: TPSTypeRec;
  lCap: TRtCap;
  lTit: TRtTitle;
  lTxt: TRtTxt;
  lLin: TRtLines;
  lStr: TRtStrs;
  lSL: TStringList;
  lPlain: TObject;
  lNil: TObject;
  lBad: TRtBadCap;
begin
  E := TPSExec.Create;
  lCap := TRtCap.Create;
  lTit := TRtTitle.Create;
  lTxt := TRtTxt.Create;
  lLin := TRtLines.Create;
  lStr := TRtStrs.Create;
  lSL := TStringList.Create;
  lPlain := TObject.Create;
  try
    T := RtNewType(E, btClass);
    lCap.Caption := 'cap';
    lTit.Title := 'tit';
    lTxt.Text := 'txt';
    RtObjTextOne(T, lCap);
    RtObjTextOne(T, lTit);
    RtObjTextOne(T, lTxt);
    RtObjTextOne(T, lLin);
    lLin.Lines := lSL;
    RtObjTextOne(T, lLin);
    RtObjTextOne(T, lStr);
    lStr.Strings := lSL;
    RtObjTextOne(T, lStr);
    RtObjTextOne(T, lSL);
    RtObjTextOne(T, lPlain);
    lBad := TRtBadCap.Create;
    RtObjTextOne(T, lBad);
    lBad.Free;
    lNil := nil;
    RtObjTextOne(T, lNil);
  finally
    lPlain.Free;
    lSL.Free;
    lStr.Free;
    lLin.Free;
    lTxt.Free;
    lTit.Free;
    lCap.Free;
    RtFreeTypes;
    E.Free;
  end;
end;

{ text into a value of each kind, and read back }
procedure RtStringToVariantRun;
var
  E: TPSExec;
  T: TPSTypeRec;
  V: PPSVariant;
  P1: Pointer;

  procedure One(const S: string);
  begin
    StringToPSVariant(RtIfc(P1, T), S);
    RN(RtTxt(PSVariantToString(RtIfc(P1, T), False, True)));
  end;

begin
  E := TPSExec.Create;
  try
    T := RtNewType(E, GRtBT);
    V := CreateHeapVariant(T);
    try
      P1 := @PPSVariantData(V).Data;
      One('65');
      One('');
      One('x');
      One('1.5');
    finally
      DestroyHeapVariant(V);
    end;
    StringToPSVariant(RtIfc(nil, T), '5');
    StringToPSVariant(RtIfc(@V, nil), '5');
  finally
    RtFreeTypes;
    E.Free;
  end;
end;

{ a value of each kind as a Variant }
procedure RtToVariantRun;
var
  E: TPSExec;
  T: TPSTypeRec;
  V: PPSVariant;
  P1: Pointer;
  lV: Variant;
begin
  E := TPSExec.Create;
  try
    T := RtNewType(E, GRtBT);
    V := CreateHeapVariant(T);
    try
      P1 := @PPSVariantData(V).Data;
      case GRtBT of
        btU8: tbtu8(P1^) := 200;
        btS8: tbts8(P1^) := -5;
        btU16: tbtu16(P1^) := 60000;
        btS16: tbts16(P1^) := -300;
        btU32: tbtu32(P1^) := 4000000000;
        btS32: tbts32(P1^) := -7;
        btS64: tbts64(P1^) := 5000000000;
        btU64: tbtu64(P1^) := 6000000000;
        btSingle: tbtsingle(P1^) := 1.5;
        btDouble: tbtdouble(P1^) := 2.5;
        btExtended: tbtextended(P1^) := 3.5;
        btCurrency: tbtcurrency(P1^) := 4.5;
        btString: tbtstring(P1^) := 's';
        btAnsiString: TbtAnsiString(P1^) := 'an';
        btWideString: tbtwidestring(P1^) := 'wi';
        btUnicodeString: tbtunicodestring(P1^) := 'un';
        btChar: tbtchar(P1^) := 'c';
        btAnsiChar: TbtAnsiChar(P1^) := 'd';
        btWideChar: tbtwidechar(P1^) := 'e';
        btPChar: tbtstring(P1^) := 'pc';
        btPAnsiChar: TbtAnsiString(P1^) := 'pa';
        btPWideChar: tbtunicodestring(P1^) := 'pw';
        btVariant: Variant(P1^) := 7;
      end;
      lV := Unassigned;
      if PIFVariantToVariant(V, lV) then
        RN(RtVarText(lV))
      else
        RN('refused');
    finally
      DestroyHeapVariant(V);
    end;
  finally
    RtFreeTypes;
    E.Free;
  end;
end;

{ Boolean and a date go by their exported name; a pointer through to what it points to, or to Null; no type is Null }
procedure RtToVariantNamedRun;
var
  E: TPSExec;
  T, TI, TP: TPSTypeRec;
  V: PPSVariant;
  lV: Variant;
  lI: Longint;
  lRec: packed record
    F: TPSTypeRec;
    Dta: array[0..3] of Pointer;
  end;
begin
  E := TPSExec.Create;
  try
    T := RtNewType(E, btU8);
    T.ExportName := 'BOOLEAN';
    V := CreateHeapVariant(T);
    tbtu8(Pointer(@PPSVariantData(V).Data)^) := 2;
    RB(PIFVariantToVariant(V, lV));
    RI(VarType(lV));
    DestroyHeapVariant(V);
    T := RtNewType(E, btDouble);
    T.ExportName := 'TDATETIME';
    V := CreateHeapVariant(T);
    RB(PIFVariantToVariant(V, lV));
    RI(VarType(lV));
    DestroyHeapVariant(V);
    TI := RtNewType(E, btS32);
    TP := RtNewType(E, btPointer);
    V := CreateHeapVariant(TP);
    RB(PIFVariantToVariant(V, lV));
    RB(VarIsNull(lV));
    lI := 66;
    PPSVariantPointer(V)^.DataDest := @lI;
    RB(PIFVariantToVariant(V, lV));
    RB(VarIsNull(lV));
    PPSVariantPointer(V)^.DestType := TI;
    RB(PIFVariantToVariant(V, lV));
    RI(lV);
    { into a pointer: where it points }
    lV := 67;
    RB(VariantToPIFVariant(E, lV, V));
    PPSVariantPointer(V)^.DataDest := nil;
    PPSVariantPointer(V)^.DestType := nil;
    DestroyHeapVariant(V);
    RI(lI);
    { an interface }
    T := RtNewType(E, btInterface);
    V := CreateHeapVariant(T);
    RB(PIFVariantToVariant(V, lV));
    RI(VarType(lV));
    DestroyHeapVariant(V);
    lV := Unassigned;
    { no type at all }
    FillChar(lRec, SizeOf(lRec), 0);
    RB(PIFVariantToVariant(PIFVariant(@lRec), lV));
    RB(VarIsNull(lV));
    { into nothing, and with no Variant type to go by }
    RB(VariantToPIFVariant(E, lV, nil));
    RB(E.FindType2(btVariant) = nil);
    V := CreateHeapVariant(TI);
    RB(VariantToPIFVariant(E, lV, V));
    DestroyHeapVariant(V);
  finally
    RtFreeTypes;
    E.Free;
  end;
end;

{ the names }
procedure RtVarTypeNamesRun;
const
  LIST: array[0..22] of Word = (varEmpty, varNull, varSmallint, varInteger, varSingle, varDouble, varCurrency, varDate, varOleStr,
    varDispatch, varError, varBoolean, varVariant, varUnknown, varShortInt, varByte, varWord, varLongWord, varInt64, varStrArg,
    varString, varAny, $70);
var
  i: Integer;
begin
  for i := 0 to High(LIST) do
    RN(VarTypeToString(LIST[i]));
  RN(VarTypeToString(varArray or varInteger));
  RN(VarTypeToString(varArray or varVariant));
  RN(VarTypeToString(varByRef or varInteger));
end;

{ the three that follow the host's width }
procedure RtNativeTypeNamesRun;
begin
  RN(PSBaseTypeToStr(btString));
  RN(PSBaseTypeToStr(btPChar));
  RN(PSBaseTypeToStr(btChar));
end;

procedure RtBaseTypeNamesRun;
var
  i: Integer;
begin
  for i := 0 to 33 do
    if not (i in [btString, btPChar, btChar]) then
      RN(PSBaseTypeToStr(TPSBaseType(i)));
  RN(PSBaseTypeToStr(btEnum));
  RN(PSBaseTypeToStr(btType));
  RN(PSBaseTypeToStr(btExtClass));
  RN(PSBaseTypeToStr(TPSBaseType(100)));
  for i := 0 to 8 do
    RN(PSBaseTypeToStr(TPSBaseType(i), True));
  RN(PSBaseTypeToStr(btS64, True));
  RN(PSBaseTypeToStr(btU64, True));
  RN(PSBaseTypeToStr(btS64));
  RN(PSBaseTypeToStr(btU64));
end;

{ what only later compilers name: a number on the earlier }
procedure RtLaterVarTypesRun;
begin
  RN(VarTypeToString($15));
  RN(VarTypeToString($24));
  RN(VarTypeToString($49));
  RN(VarTypeToString($4A));
  RN(VarTypeToString($102));
end;

procedure RtBaseTypeRecRun;
var
  lIfc: PPSVariantIFC;
  E: TPSExec;
  TI, TArr, TStat, TRec, TCl, TS: TPSTypeRec;
begin
  E := TPSExec.Create;
  try
    TI := RtNewType(E, btS32);
    TS := RtNewType(E, btString);
    RN(PSBaseTypeToStr(TI));
    RN(PSBaseTypeToStr(TI, True));
    TArr := TPSTypeRec_Array.Create(E);
    TArr.BaseType := btArray;
    TPSTypeRec_Array(TArr).ArrayType := TI;
    RtKeep(TArr);
    RN(PSBaseTypeToStr(TArr));
    RN(PSBaseTypeToStr(TArr, True));
    TStat := TPSTypeRec_StaticArray.Create(E);
    TStat.BaseType := btStaticArray;
    TPSTypeRec_StaticArray(TStat).ArrayType := TS;
    TPSTypeRec_StaticArray(TStat).Size := 3;
    TPSTypeRec_StaticArray(TStat).StartOffset := 5;
    RtKeep(TStat);
    RN(PSBaseTypeToStr(TStat));
    TRec := TPSTypeRec_Record.Create(E);
    TRec.BaseType := btRecord;
    TPSTypeRec_Record(TRec).FieldTypes.Add(TI);
    TPSTypeRec_Record(TRec).RealFieldOffsets.Add(Pointer(0));
    TPSTypeRec_Record(TRec).FieldTypes.Add(TArr);
    TPSTypeRec_Record(TRec).RealFieldOffsets.Add(Pointer(4));
    RtKeep(TRec);
    RN(PSBaseTypeToStr(TRec));
    RN(PSBaseTypeToStr(TRec, True));
    TCl := TPSTypeRec_Class.Create(E);
    TCl.BaseType := btClass;
    TPSTypeRec_Class(TCl).CN := 'TX';
    RtKeep(TCl);
    RN(PSBaseTypeToStr(TCl));
    RN(PSParamTypeToStr(nil));
    lIfc := NewPPSVariantIFC(nil, True);
    lIfc^.aType := TI;
    lIfc^.VarParam := True;
    RN(PSParamTypeToStr(lIfc));
    TI.ExportName := 'NAME';
    lIfc^.VarParam := False;
    RN(PSParamTypeToStr(lIfc));
    DisposePPSVariantIFC(lIfc);
    DisposePPSVariantIFC(nil);
  finally
    RtFreeTypes;
    E.Free;
  end;
end;

procedure RtErrorNamesRun;
var
  e: TPSError;
begin
  for e := Low(TPSError) to High(TPSError) do
    RN(string(PSErrorToString(e, 'p')));
  RN(string(PSErrorToString(erCannotImport, 'a' + #1 + 'b')));
  RN(string(PSErrorToString(erCouldNotCallProc, '')));
  RN(string(PSErrorToString(erCouldNotCallProc, 'x Could not call proc y')));
  RN(string(PSErrorToString(TPSError(200), 'p')));
  RN(string(TIFErrorToString(erMathError, '')));
end;

procedure RtMakeStringRun;
begin
  RN(RtTxt(string(MakeString(''))));
  RN(RtTxt(string(MakeString('a'))));
  RN(RtTxt(string(MakeString('it''s'))));
  RN(RtTxt(string(MakeString(''''))));
  RN(RtTxt(string(MakeString(#1))));
  RN(RtTxt(string(MakeString('a' + #1 + 'b'))));
  RN(RtTxt(string(MakeString(#1 + 'a' + #2))));
  RN(RtTxt(string(MakeString(#1 + ''''))));
  RN(RtTxt(string(MakeString('''' + #1))));
  RN(RtTxt(string(MakeWString(''))));
  RN(RtTxt(string(MakeWString('a'))));
  RN(RtTxt(string(MakeWString('it''s'))));
  RN(RtTxt(string(MakeWString(''''))));
  RN(RtTxt(string(MakeWString(#1))));
  RN(RtTxt(string(MakeWString('a' + #1 + 'b'))));
  RN(RtTxt(string(MakeWString(#1 + 'a' + #2))));
  RN(RtTxt(string(MakeWString(#1 + ''''))));
  RN(RtTxt(string(MakeWString('''' + #1))));
end;

{ ---- dynamic arrays from the host }
procedure RtDynArrayRun;
var
  E: TPSExec;
  TI, TS, TA, TA2: TPSTypeRec;
  A, B: Pointer;
begin
  E := TPSExec.Create;
  A := nil;
  B := nil;
  try
    TI := RtNewType(E, btS32);
    TS := RtNewType(E, btString);
    TA := TPSTypeRec_Array.Create(E);
    TA.BaseType := btArray;
    TPSTypeRec_Array(TA).ArrayType := TI;
    RtKeep(TA);
    TA2 := TPSTypeRec_Array.Create(E);
    TA2.BaseType := btArray;
    TPSTypeRec_Array(TA2).ArrayType := TS;
    RtKeep(TA2);
    RI(PSDynArrayGetLength(nil, TA));
    try
      RI(PSDynArrayGetLength(nil, TI));
    except
      on X: Exception do
        RN(X.Message);
    end;
    try
      PSDynArraySetLength(A, TI, 1);
    except
      on X: Exception do
        RN(X.Message);
    end;
    { nothing to nothing, negative as nothing }
    PSDynArraySetLength(A, TA, 0);
    RB(A = nil);
    PSDynArraySetLength(A, TA, -1);
    RB(A = nil);
    { grow, same, shrink, to nothing }
    PSDynArraySetLength(A, TA, 2);
    RI(PSDynArrayGetLength(A, TA));
    Longint(A^) := 5;
    B := A;
    PSDynArraySetLength(A, TA, 2);
    RB(A = B);
    PSDynArraySetLength(A, TA, 1000);
    RI(Longint(A^));
    PSDynArraySetLength(A, TA, 1);
    RI(PSDynArrayGetLength(A, TA));
    RI(Longint(A^));
    PSDynArraySetLength(A, TA, 0);
    RB(A = nil);
    { past what a Longint holds }
    try
      PSDynArraySetLength(A, TA, High(Longint));
    except
      on X: Exception do
        RN(X.Message);
    end;
    RB(A = nil);
    { of strings: elements go }
    PSDynArraySetLength(A, TA2, 3);
    tbtstring(A^) := 'x';
    tbtstring(Pointer(IPointer(A) + 2 * PointerSize)^) := 'y';
    PSDynArraySetLength(A, TA2, 1);
    RN(string(tbtstring(A^)));
    PSDynArraySetLength(A, TA2, 2);
    RB(tbtstring(Pointer(IPointer(A) + PointerSize)^) = '');
    PSDynArraySetLength(A, TA2, 0);
    RB(A = nil);
  finally
    RtFreeTypes;
    E.Free;
  end;
end;

{ ---- attributes as objects }
procedure RtAttributesRun;
var
  E: TPSExec;
  T: TPSTypeRec;
  A: TPSRuntimeAttributes;
  X: TPSRuntimeAttribute;
begin
  E := TPSExec.Create;
  A := TPSRuntimeAttributes.Create(E);
  try
    T := RtNewType(E, btS32);
    RB(A.Owner = E);
    RI(A.Count);
    X := A.Add;
    RB(X.Owner = A);
    X.AttribType := 'AB';
    X.AttribTypeHash := MakeHash(TbtString('AB'));
    RB(A.FindAttribute('ab') = X);
    RB(A.FindAttribute('AB') = X);
    RB(A.FindAttribute('CD') = nil);
    RB(A[0] = X);
    RI(A.Count);
    RI(X.ValueCount);
    VSetInt(X.AddValue(T), 3);
    VSetInt(X.AddValue(T), 4);
    RI(X.ValueCount);
    RI(VGetInt(X.Value[0]));
    RI(VGetInt(X.Value[1]));
    RB(X.Value[2] = nil);
    try
      X.DeleteValue(0);
    except
      on Y: Exception do
        RN(Y.Message);
    end;
    X.DeleteValue(1);
    RI(X.ValueCount);
    X.AdjustSize;
    RI(VGetInt(X.Value[0]));
    A.Delete(0);
    RI(A.Count);
  finally
    A.Free;
    RtFreeTypes;
    E.Free;
  end;
end;

{ ---- uPSUtils }
procedure RtListRun;
var
  L, M: TPSList;
  i: Integer;
  A: array[0..99] of Pointer;
begin
  L := TPSList.Create;
  M := TPSList.Create;
  try
    RI(L.Count);
    RB(L[0] = nil);
    L[0] := Pointer(1);
    RI(L.Count);
    RI(L.Add(Pointer(10)));
    RI(L.Add(Pointer(20)));
    RI(L.Add(Pointer(30)));
    RI(NativeUInt(L[1]));
    L[1] := Pointer(21);
    RI(NativeUInt(L[1]));
    L[3] := Pointer(99);
    L[-1] := Pointer(99);
    RB(L[3] = nil);
    RB(L[-1] = nil);
    RI(L.IndexOf(Pointer(21)));
    RI(L.IndexOf(Pointer(5)));
    L.Remove(Pointer(21));
    RI(L.Count);
    RI(NativeUInt(L[1]));
    L.Remove(Pointer(5));
    RI(L.Count);
    L.Delete(100);
    RI(L.Count);
    L.Delete(1);
    RI(L.Count);
    L.Delete(0);
    RI(L.Count);
    L.Delete(0);
    L.DeleteLast;
    L.Remove(Pointer(1));
    RI(L.Count);
    { growing, shrinking, the block moved along the way }
    for i := 0 to 999 do
      L.Add(Pointer(i + 1));
    RI(L.Count);
    RI(NativeUInt(L[999]));
    L.Recreate;
    RI(NativeUInt(L[999]));
    for i := 0 to 899 do
      L.DeleteLast;
    RI(L.Count);
    RI(NativeUInt(L[99]));
    for i := 0 to 49 do
      L.Delete(0);
    RI(L.Count);
    RI(NativeUInt(L[0]));
    L.Clear;
    RI(L.Count);
    { many removals: the list trims itself on the way, its contents stay }
    for i := 0 to 3000 do
      L.Add(Pointer(i + 1));
    for i := 0 to 2999 do
      L.DeleteLast;
    RI(NativeUInt(L[0]));
    L.Clear;
    { a block of pointers: from elsewhere, from itself, of nothing }
    for i := 0 to 99 do
      A[i] := Pointer(i + 1);
    L.AddBlock(@A, 100);
    RI(L.Count);
    RI(NativeUInt(L[99]));
    L.AddBlock(@A, 0);
    RI(L.Count);
    L.AddBlock(L.Data, L.Count);
    RI(L.Count);
    RI(NativeUInt(L[199]));
    M.AddBlock(@A, 3);
    RI(M.Count);
    RI(NativeUInt(M[2]));
    { many blocks: the trim }
    M.Clear;
    for i := 0 to 600 do
      M.AddBlock(@A, 1);
    RI(M.Count);
  finally
    M.Free;
    L.Free;
  end;
end;

procedure RtStringListRun;
var
  S: TPSStringList;
  lNil: TPSStringList;
begin
  S := TPSStringList.Create;
  try
    RI(S.Count);
    RS(string(S[0]));
    S.Clear;
    S.Add('a');
    S.Add('b');
    S.Add('c');
    RI(S.Count);
    RS(string(S[1]));
    S[1] := 'B';
    RS(string(S[1]));
    S[5] := 'x';
    RS(string(S[5]));
    RS(string(S[-1]));
    S.Delete(0);
    RI(S.Count);
    RS(string(S[0]));
    S.Delete(100);
    RI(S.Count);
    S.Clear;
    RI(S.Count);
    S.Add('z');
  finally
    S.Free;
  end;
  lNil := nil;
  RI(lNil.Count);
  RS(string(lNil[0]));
end;

procedure RtUnitsRun;
var
  L: TPSUnitList;
  U, V: TPSUnit;
begin
  L := TPSUnitList.Create;
  try
    U := L.GetUnit('ONE');
    RS(string(U.UnitName));
    RB(L.GetUnit('one') = U);
    V := L.GetUnit('TWO');
    RB(U.HasUses('TWO'));
    U.AddUses('TWO');
    U.AddUses('TWO');
    U.AddUses('THREE');
    RB(U.HasUses('TWO'));
    RB(U.HasUses('two'));
    RB(U.HasUses('THREE'));
    RB(U.HasUses('NONE'));
    RB(V.HasUses('ONE'));
    RI(U.UsesIndex('TWO'));
    RI(U.UsesIndex('THREE'));
    RI(U.UsesIndex('NONE'));
    RI(V.UsesIndex('ONE'));
    V.AddUses('THREE');
    V.AddUses('ONE');
    RB(V.HasUses('ONE'));
    RB(U.HasUses('ONE'));
    U.UnitName := 'RENAMED';
    RS(string(U.UnitName));
    RB(L.GetUnit('RENAMED') = U);
  finally
    L.Free;
  end;
end;

procedure RtHelpersRun;
var
  S: TbtString;
  lBuf: array[0..7] of AnsiChar;
  i: Integer;
begin
  RS(string(FastUpperCase('aBc1')));
  RS(string(FastLowerCase('aBc1')));
  RS(string(FastUpperCase('')));
  RS(string(FastLowerCase('')));
  S := 'xyz';
  RS(string(FastUpperCase(S)));
  RS(string(S));
  RS(string(Fw('one two')));
  RS(string(Fw('one')));
  RS(string(Fw('')));
  S := 'one two three';
  RS(string(GRFW(S)));
  RS(string(S));
  RS(string(GRLW(S)));
  RS(string(S));
  RS(string(GRFW(S)));
  RS(string(S));
  S := 'solo';
  RS(string(GRLW(S)));
  RS(string(S));
  RS(string(GRLW(S)));
  RS(string(GRFW(S)));
  RI(MakeHash(ShortString('')));
  RI(MakeHash(ShortString('A')));
  RI(MakeHash(AnsiString('AB')));
  RI(MakeHash(WideString('AB')));
  RB(MakeHash(ShortString('ABC')) = MakeHash(AnsiString('ABC')));
  RB(MakeHash(ShortString('ABCDEFGHIJ')) = MakeHash(WideString('ABCDEFGHIJ')));
  { into a buffer: whole, cut, nowhere }
  RI(PSTextToAnsiBuffer('abc', lBuf, 8));
  RS(string(AnsiString(PAnsiChar(@lBuf))));
  RI(PSTextToAnsiBuffer('abcdefghijkl', lBuf, 4));
  RS(string(AnsiString(PAnsiChar(@lBuf))));
  RI(PSTextToAnsiBuffer('abc', lBuf, 1));
  RS(string(AnsiString(PAnsiChar(@lBuf))));
  RI(PSTextToAnsiBuffer('abc', lBuf, 0));
  RI(PSTextToAnsiBuffer('abc', nil, 8));
  RI(PSTextToAnsiBuffer('', lBuf, 8));
  {$IFDEF UNICODE}
  { half a character at the end: left out }
  RI(PSTextToAnsiBuffer('a' + #$D83D, lBuf, 8));
  {$ELSE}
  RI(1);
  {$ENDIF}
  RI(Ord(PSAnsiCharToWideChar('a')));
  RI(Ord(PSWideCharToAnsiChar('a')));
  RB(PSWideCharToAnsiChar(WideChar($4E2D)) = '?');
  for i := btU8 to btS32 do
    RB(IsIntType(TPSBaseType(i)));
  RB(IsIntType(btS64));
  RB(IsIntType(btU64));
  RB(IsIntType(btSingle));
  RB(IsCharType(btChar));
  RB(IsCharType(btAnsiChar));
  RB(IsCharType(btWideChar));
  RB(IsCharType(btU8));
  RB(IsStringType(btString));
  RB(IsStringType(btPChar));
  RB(IsStringType(btAnsiString));
  RB(IsStringType(btPAnsiChar));
  RB(IsStringType(btWideString));
  RB(IsStringType(btUnicodeString));
  RB(IsStringType(btPWideChar));
  RB(IsStringType(btChar));
  RB(IsStringOrCharType(btChar));
  RB(IsStringOrCharType(btString));
  RB(IsStringOrCharType(btS32));
  RB(IsRealType(btSingle));
  RB(IsRealType(btDouble));
  RB(IsRealType(btExtended));
  RB(IsRealType(btCurrency));
  RB(IsRealType(btS32));
  RB(IsIntRealType(btS32));
  RB(IsIntRealType(btDouble));
  RB(IsIntRealType(btString));
  RN(BoolToTxt(True));
  RN(BoolToTxt(False));
  RF(uPSUtils.StrToFloat('1.5'));
  try
    uPSUtils.StrToFloat('x');
  except
    on X: Exception do
      RN(X.Message);
  end;
end;

procedure RtParserStateRun;
var
  L: TPSPascalParser;
  S1, S2: TPSPascalParserStateData;
begin
  L := TPSPascalParser.Create;
  try
    L.SetText('alpha beta gamma');
    RS(string(L.GetToken));
    L.StateSave(S1, pslMini);
    L.Next;
    RS(string(L.GetToken));
    L.StateSave(S2, pslFull);
    L.Next;
    RS(string(L.GetToken));
    L.StateRestore(S2);
    RS(string(L.GetToken));
    RS(string(L.OriginalToken));
    L.StateRestore(S1);
    L.Next;
    RS(string(L.GetToken));
  finally
    L.Free;
  end;
end;

{ ---- the section }
const
  RtWantGet: array[0..24] of string = (
    ' 65 65 65 65 650 650 T ! A  A A',
    ' 65 65 65 65 650 650 T ! A  A A',
    ' 65 65 65 65 650 650 T ! A  A A',
    ' 65 65 65 65 650 650 T ! A  A A',
    ' 65 65 65 65 650 650 T ! A  A A',
    ' 65 65 65 65 650 650 T ! A  A A',
    ' 65 65 65 65 650 650 T ! A  A A',
    ' 65 65 65 65 650 650 T ! A  A A',
    ' ! ! ! ! 15 15 ! ! !  ! !',
    ' ! ! ! ! 15 15 ! ! !  ! !',
    ' ! ! ! ! 15 15 ! ! !  ! !',
    ' ! ! ! ! 15 15 ! ! !  ! !',
    ' ! ! ! ! ! ! ! ! A  A A',
    ' ! ! ! ! ! ! ! ! A  A A',
    ' ! ! ! ! ! ! ! ! A  A A',
    ' ! ! ! ! ! ! ! ! A  A A',
    ' 65 65 65 65 ! ! T ! A  A A',
    ' 65 65 65 65 ! ! T ! A  A A',
    ' 65 65 65 65 ! ! T ! A  A A',
    ' ! ! ! ! ! ! ! ! A  A A',
    ' ! ! ! ! ! ! ! ! A  A A',
    ' ! ! ! ! ! ! ! ! A  A A',
    ' 65 65 65 65 650 650 T ! 65  65 65',
    ' ! ! ! ! ! ! ! nil !  ! !',
    ' ! ! ! ! ! ! ! ! !  ! !');
  RtWantSet: array[0..24] of string = (
    ' 65 66 67 68 ! ! 1 ! ! ! ! !',
    ' 65 66 67 68 ! ! 1 ! ! ! ! !',
    ' 65 66 67 68 ! ! 1 ! ! ! ! !',
    ' 65 66 67 68 ! ! 1 ! ! ! ! !',
    ' 65 66 67 68 ! ! 1 ! ! ! ! !',
    ' 65 66 67 68 ! ! 1 ! ! ! ! !',
    ' 65 66 67 68 ! ! 1 ! ! ! ! !',
    ' 65 66 67 68 ! ! 1 ! ! ! ! !',
    ' 65 66 67 68 69 70 1 ! ! ! ! !',
    ' 65 66 67 68 69 70 1 ! ! ! ! !',
    ' 65 66 67 68 69 70 1 ! ! ! ! !',
    ' 65 66 67 68 69 70 1 ! ! ! ! !',
    ' ! ! ! ! ! ! ! ! I J K L',
    ' ! ! ! ! ! ! ! ! I J K L',
    ' ! ! ! ! ! ! ! ! I J K L',
    ' ! ! ! ! ! ! ! ! I J K L',
    ' A B C D ! ! \1 ! I J K L',
    ' A B C D ! ! \1 ! I J K L',
    ' A B C D ! ! \1 ! I J K L',
    ' ! ! ! ! ! ! ! ! ! ! ! !',
    ' ! ! ! ! ! ! ! ! ! ! ! !',
    ' ! ! ! ! ! ! ! ! ! ! ! !',
    ' 65 66 67 68 69 70 1 ! I J K L',
    ' ! ! ! ! ! ! ! class ! ! ! !',
    ' ProcPtr(65) ProcPtr(66) ! ! ! ! ProcPtr(1) ! ! ! ! !');
  RtWantText: array[0..24] of string = (
    '200 | Byte = 200 | 200 | Byte = 200 | 200',
    '-5 | ShortInt = -5 | -5 | ShortInt = -5 | -5',
    '60000 | Word = 60000 | 60000 | Word = 60000 | 60000',
    '-300 | SmallInt = -300 | -300 | SmallInt = -300 | -300',
    '4000000000 | Cardinal = 4000000000 | 4000000000 | Cardinal = 4000000000 | 4000000000',
    '-7 | Integer = -7 | -7 | Integer = -7 | -7',
    '5000000000 | Int64 = 5000000000 | 5000000000 | Int64 = 5000000000 | 5000000000',
    '6000000000 | UInt64 = 6000000000 | 6000000000 | UInt64 = 6000000000 | 6000000000',
    '1.5 | Single = 1.5 | 1.5 | Single = 1.5 | 1.5',
    '2.5 | Double = 2.5 | 2.5 | Double = 2.5 | 2.5',
    '3.5 | Extended = 3.5 | 3.5 | Extended = 3.5 | 3.5',
    '4.5 | Currency = 4.5 | 4.5 | Currency = 4.5 | 4.5',
    '''it''''s'' | UnicodeString = ''it''''s'' | it''s | UnicodeString = it''s | ''it''''s''',
    '''an'' | AnsiString = ''an'' | an | AnsiString = an',
    '''wi'' | WideString = ''wi'' | wi | WideString = wi | ''wi''',
    '''un'' | UnicodeString = ''un'' | un | UnicodeString = un | ''un''',
    '''c'' | WideChar = ''c'' | c | WideChar = c | ''c''',
    '''d'' | AnsiChar = ''d'' | d | AnsiChar = d',
    '''e'' | WideChar = ''e'' | e | WideChar = e | ''e''',
    '''pc'' | PWideChar = ''pc'' | pc | PWideChar = pc | ''pc''',
    '''pa'' | PAnsiChar = ''pa'' | pa | PAnsiChar = pa',
    '''pw'' | PWideChar = ''pw'' | pw | PWideChar = pw | ''pw''',
    ' |  |  |  | ',
    'nil | Class = nil | nil | Class = nil | nil',
    'ProcPtr(3) | ProcPtr = ProcPtr(3) | ProcPtr(3) | ProcPtr = ProcPtr(3) | Proc: 3');
  RtWantVariant: array[0..24] of string = (
    '200',
    '-5',
    '60000',
    '-300',
    '4000000000',
    '-7',
    '5000000000',
    '6000000000',
    '150/100',
    '250/100',
    '350/100',
    '450/100',
    's',
    'an',
    'wi',
    'un',
    'c',
    'd',
    'e',
    'pc',
    'pa',
    'pw',
    '7',
    '0',
    'refused');
  RtWantFromText: array[0..24] of string = (
    '65,0,0,0',
    '65,0,0,0',
    '65,0,0,0',
    '65,0,0,0',
    '65,0,0,0',
    '65,0,0,0',
    '65,0,0,0',
    '65,0,0,0',
    '65,0,0,1.5',
    '65,0,0,1.5',
    '65,0,0,1.5',
    '65,0,0,1.5',
    '65,,x,1.5',
    '65,,x,1.5',
    '65,,x,1.5',
    '65,,x,1.5',
    '6,6,x,1',
    '6,6,x,1',
    '6,6,x,1',
    '65,,x,1.5',
    '65,,x,1.5',
    '65,,x,1.5',
    '65,,x,1.5',
    'nil,nil,nil,nil',
    'ProcPtr(0),ProcPtr(0),ProcPtr(0),ProcPtr(0)');

{ the wants of a type whose name follows the host's width }
procedure RtAllBase(const Prefix: string; Run: TTestProc; const Wants: array of string);
const
  LIST: array[0..24] of Byte = (btU8, btS8, btU16, btS16, btU32, btS32, btS64, btU64, btSingle, btDouble, btExtended, btCurrency,
    btString, btAnsiString, btWideString, btUnicodeString, btChar, btAnsiChar, btWideChar, btPChar, btPAnsiChar, btPWideChar, btVariant, btClass, btProcPtr);
var
  i: Integer;
begin
  for i := 0 to High(LIST) do
  begin
    GRtBT := LIST[i];
    if LIST[i] in [btString, btChar, btPChar] then
      P(Prefix + ' ' + IntToStr(LIST[i]), Run, RtNative(Wants[i]))
    else
      P(Prefix + ' ' + IntToStr(LIST[i]), Run, Wants[i]);
  end;
end;

procedure Sec_rt;
begin
  GRtHostObj := TRtHost.Create;
  GRtHostObj.Add := 1;
  Section('rt', RtHostComp, RtHostExec);

  { a native exception by kind, through a script call, caught and not }
  T('raise plain', 'begin try RtRaise(0); except RI(Ord(ExceptionType)); RS(ExceptionParam); end; end.', '20,plain');
  T('raise EDivByZero', 'begin try RtRaise(1); except RI(Ord(ExceptionType)); RS(ExceptionParam); end; end.', '15,div');
  T('raise EZeroDivide', 'begin try RtRaise(2); except RI(Ord(ExceptionType)); RS(ExceptionParam); end; end.', '15,zero');
  T('raise EMathError', 'begin try RtRaise(3); except RI(Ord(ExceptionType)); RS(ExceptionParam); end; end.', '16,over');
  T('raise EPSException', 'begin try RtRaise(4); except RI(Ord(ExceptionType)); RS(ExceptionParam); end; end.', '24,ps');
  T('raise an object', 'begin try RtRaise(5); except RI(Ord(ExceptionType)); RI(Length(ExceptionParam)); end; end.', '20,11');
  T('raise own class', 'begin try RtRaise(6); except RI(Ord(ExceptionType)); RS(ExceptionParam); end; end.', '20,own');
  T('raise EInvalidOp', 'begin try RtRaise(7); except RI(Ord(ExceptionType)); RS(ExceptionParam); end; end.', '16,invalid');
  T('uncaught plain', 'begin RI(1); RtRaise(0); RI(2); end.', '1#R:erException');
  T('uncaught EDivByZero', 'begin RI(1); RtRaise(1); RI(2); end.', '1#R:ErDivideByZero');
  T('uncaught EZeroDivide', 'begin RI(1); RtRaise(2); RI(2); end.', '1#R:ErDivideByZero');
  T('uncaught EMathError', 'begin RI(1); RtRaise(3); RI(2); end.', '1#R:ErMathError');
  T('uncaught EPSException', 'begin RI(1); RtRaise(4); RI(2); end.', '1#R:erCustomError:ps');
  T('uncaught object', 'begin RI(1); RtRaise(5); RI(2); end.', '1#R:erException');
  P('an imported routine by variable', RtByVariableRun, '20,plain,15,div,15,zero,16,over,24,ps,20,Exception: ,20,own,16,invalid,100,1,erException,1,erCouldNotCallProc,1,erCustomError');
  { a routine's answer }
  T('routine answers False', 'begin RI(1); RtFalse; RI(2); end.', '1#R:erCouldNotCallProc');
  T('routine answers False, caught', 'begin try RtFalse; except RI(Ord(ExceptionType)); RS(ExceptionParam); end; end.', '17,Could not call proc');
  T('routine reports and answers False', 'begin RI(1); RtReported; RI(2); end.', '1#R:erCustomError:reported');
  T('routine reports and answers True', 'begin RI(1); RtReportedTrue; RI(2); end.', '1#R:erCustomError:reported and true');
  T('routine raises', 'begin RI(1); RtRaising; RI(2); end.', '1#R:erException');
  { not imported }
  T('unknown import', 'begin RtNotThere; end.', '#C:ecUnknownIdentifier@1:7');
  P('RunProcP each type', RtRunProcPAll, '6,7,0,127,0,32767,2000000001,2000000001,300/100,300/100,300/100,300/100,a!,a!,a!,a!,a!,q,q,q,F,v,<null>,1,p,p,p,150/100,1,<null>,7,x,<null>');
  P('RunProcP arrays', RtRunProcPArrays, '[0..2]4,[0..-1],[0..1]1,[0..1]5,<null>,<null>,6,!Exception:Invalid parameter,<null>');
  P('RunProcP refusals', RtRunProcPBad, '!Exception:Too many parameters,!Exception:Not enough parameters,!Exception:Not enough parameters,!Exception:Invalid parameter,!Exception:Unknown proce' +
    'dure,!Exception:Unknown procedure,!Exception:Unknown procedure,2,!EPSException:boom,!EDivByZero:Division by zero,1,!Exception:plain,!EDivByZero:div,!E' +
    'PSException:ps,!ERtOwn:own,2');
  P('RunProcPVar', RtRunProcPVarRun, '2,a!,5,a!,<null>,Too many parameters,Invalid parameter,Invalid parameter,21,20,<null>,boom');
  P('RunProc', RtRunProcList, 'F,F,F,erOutOfProcRange,F,F,13,1,T,T,21,F,erCustomError,boom,1,T,ErNoError');
  P('RunProc of an imported routine', RtRunProcExternal, 'F,erCouldNotCallProc,Could not call proc,F,erCustomError,reported,F,erCustomError,reported and true,F,erException,from the routine');
  P('RunProc of an imported routine raising', RtRunProcExternalKinds, 'F,erException,plain,Exception,F,ErDivideByZero,div,EDivByZero,F,ErDivideByZero,zero,EZeroDivide,F,ErMathError,over,EOverflow,F,erCustomError,ps,F,erEx' +
    'ception,Exception: ,TObject,F,erException,own,ERtOwn,F,ErMathError,invalid,EInvalidOp');
  P('variables by number', RtVarsRun, '13,T,T,T,T,42,43,43,43,43,44,45,46,str,an,w:wi,un,2.5,1.5,3,a:an,w:wi,T,T,T,12,T,T,z,F,3,T,2,7,5000000000,2.5,T,14,Invalid variable');
  P('variables by name', RtExportedRun, 'T,T,T,42,ab');
  P('GetProc', RtGetProcRun, 'T,T,T,T,T,T,T,T,T,T,T,T,T,T,T');
  {$IF not (Defined(FPC) and Defined(CPUX64))}
  P('GetProcAsMethod', RtMethodRun, 'T,42,-6,10,T,a3,11,T,T,T,boom,8');
  {$IFEND}
  P('a native method in a variable', RtNativeMethodRun, 'T,15,ErNoError,from the method,T,20,ErNoError,Null Pointer Exception,F,21,ErNoError,2,105,ErNoError');
  {$IFDEF CPUX64}
  {$ENDIF}
  P('layout of a procedural value', RtProcPtrLayoutRun, 'T,T,T');
  P('status', RtStatusRun, '0,F,0,1,2,T,1,2,T,1,0,F');
  P('stop', RtStopRun, '1,T,1,ErNoError,1,2,3,end,T,1');
  P('pause', RtPauseRun, '1,T,3,paused,2,3,end,T,1');
  P('pause and stop', RtPauseStopRun, '1,3,1,1,2,3,end,T,1');
  P('stop and pause from a routine', RtHostStopRun, '1,T,1,1,T,3,2,T,1');
  P('stop and pause in a nested run', RtNestedStopRun, '5,6,T,1');
  P('stop in a try', RtStopInTryRun, '1,10,T,1,2,10,11,12,13,T,1');
  P('a run after an uncaught error', RtRunAfterErrorRun, '1,F,3,1,F,3,erCustomError,1,F,3');
  P('EndedOnError', RtEndedOnErrorRun, 'F,1,F,3,T,1,T,F,1,T,3,F,2,T,F');
  P('stop in a native call', RtStopInCallRun, '1,T,1');
  P('stop in a finally', RtStopInFinallyRun, '1,2,F,1,erException,own,ERtOwn,F,ERtOwn');
  P('clear in a try', RtClearInTryRun, 'T,1,T,3,0,T,1,T,2,T,1');
  T('the exception object in a handler', 'begin try RtRaise(6); except RS(RtLastClass); end; try RaiseException(erCustomError, ''x''); except RS(RtLastClass); end; try RS(RtLastClass); except end; end.', 'ERtOwn,nil,nil');
  T('calling conventions', 'begin RI(RtCStd(5, 3)); RI(RtCCdecl(5, 3)); RI(RtCPascal(5, 3)); RI(RtCSafe(5, 3)); end.', '2,2,2,2');
  P('RunLine overridden', RtRunLineRun, 'T,1,T');
  P('load again', RtReloadRun, 'T,1,x,2,xx,T,y,0,T,T,T,1,x,2,xx,T,y,0,T,T,T,1,x,2,xx,T,y,0,T,T,F,F');
  P('cleanup', RtCleanupRun, '1,x,1,1,2,xx,2,2,cleanup,1,x,1,1,call,T,2,xx,2,2,1,x,1,1');
  P('callback', RtCallBackRun, '42,1,20,inner,24,-1,15,Unknown procedure,2,F,erCustomError,inner');
  P('another executor', RtInnerRun, '1,0,16,20,2,T');
  P('OnException', RtOnExceptionRun, 'T,F,ErMathError=a==proc;erException=own=ERtOwn=proc;erCouldNotCallProc=Could not call proc==proc;erCustomError=last==proc;,F,erInvalidHeader=Invalid H' +
    'eader==noproc;');
  P('the scripts of the other sections compile', RtRichCompileRun, 'ok,ok,ok');
  P('kept exception', RtLastExRun, 'nothing before the run,F,erCustomError,kept,T,T,erCustomError,kept,T,T,T,EPSException,kept,T,T,T,F,erException,own,ERtOwn,ERtOwn,ERtOwn,T,EPSException');
  P('resources', RtResourcesRun, 'T,F,T,3,2,T,3,1,1,-1,T,-1,F,b2;1;,F,5;');
  P('imports', RtImportsRun, 'T,T,T,F,erCannotImport,yours:x,T,F,F,T,2,F,T,1,RemObjects Pascal Script. Copyright (c) 2004-2010 by RemObjects Software');
  P('an importer owned', RtOwnedRun, 'F,erInvalidHeader');
  P('notification variants', RtNVRun, 'T,T,5,6,set NV;get NV;set NV;get NV;,ErNoError,erCouldNotCallProc,erCouldNotCallProc');

  { what the float mask decides }
  RtFloatTest('Sqrt -1 raising', 'var d: Double; begin d := -1; RF(Sqrt(d)); end.', '#R:ErMathError');
  RtFloatTest('Round past Int64 raising', 'var d: Double; begin d := 1e30; RI(Round(d)); end.', '#R:ErMathError');
  RtFloatTest('Trunc past Int64 raising', 'var d: Double; begin d := 1e30; RI(Trunc(d)); end.', '#R:ErMathError');
  RtFloatTest('divide by zero raising', 'var a, b: Double; begin a := 1; b := 0; a := a / b; RF(a); end.', '#R:ErDivideByZero');
  RtFloatTest('divide by zero raising, caught', 'var a, b: Double; begin a := 1; b := 0; try a := a / b; except RI(Ord(ExceptionType)); end; end.', '15');
  RtFloatTest('Sqrt -1 raising, caught', 'var d: Double; begin d := -1; try RF(Sqrt(d)); except RI(Ord(ExceptionType)); end; end.', '16');
  RtFloatTest('Sqrt -1 raising, caught, after', 'var d: Double; begin d := -1; try d := Sqrt(d); RN(''no''); except RN(''caught''); end; RN(''after''); end.', 'caught,after');

  { short circuit is the host's choice }
  GPreCompile := RtShortCircuit;
  T('and short circuit', 'var b: Boolean; c: Integer; function F: Boolean; begin c := 1; Result := True; end; begin c := 0; b := False; b := b and F; RB(b); RI(c); end.', 'F,0');
  T('or short circuit', 'var b: Boolean; c: Integer; function F: Boolean; begin c := 1; Result := True; end; begin c := 0; b := True; b := b or F; RB(b); RI(c); end.', 'T,0');
  T('and short circuit, right side', 'var b: Boolean; c: Integer; function F: Boolean; begin c := 1; Result := True; end; begin c := 0; b := True; b := b and F; RB(b); RI(c); end.', 'T,1');
  T('or short circuit, right side', 'var b: Boolean; c: Integer; function F: Boolean; begin c := 1; Result := True; end; begin c := 0; b := False; b := b or F; RB(b); RI(c); end.', 'T,1');
  T('and short circuit of ByteBool', 'var b: ByteBool; c: Integer; function F: ByteBool; begin c := 1; Result := True; end; begin c := 0; b := False; if b and F then RI(9); RI(c); end.', '0');
  T('or short circuit of WordBool', 'var b: WordBool; c: Integer; function F: WordBool; begin c := 1; Result := True; end; begin c := 0; b := True; if b or F then RI(9); RI(c); end.', '9,0');
  T('or short circuit of LongBool', 'var b: LongBool; c: Integer; function F: LongBool; begin c := 1; Result := True; end; begin c := 0; b := True; if b or F then RI(9); RI(c); end.', '9,0');
  GPreCompile := nil;

  { GetFileSize, which only the executor registers }
  T('GetFileSize missing', 'begin RI(GetFileSize(''Z:\no\such\file'')); end.', '-1');
  T('GetFileSize of a folder', 'begin RI(GetFileSize(''.'')); end.', '-1');
  T('GetFileSize', 'begin RB(GetFileSize(ParamStr(0)) > 0); end.', 'T');

  Section('rtstack');
  RtAllBase('get', RtStackGetRun, RtWantGet);
  RtAllBase('set', RtStackSetRun, RtWantSet);
  P('a set as a number', RtStackSetRead, '5,T');
  P('pointer variables', RtSetPointerRun, '8,9,x,3,Invalid variable,Invalid variable');
  P('through a pointer', RtStackPointerRun, ' 65 65 65 65 650 650 T ! A  A A, 65 66 67 68 ! ! 1 ! ! ! ! !, ! ! ! ! ! ! ! ! !  ! !, ! ! ! ! ! ! ! ! ! ! ! !, ! ! ! ! ! ! ! ! !  ! !, ! ! ! ! ! ! ! !' +
    ' ! ! ! !');
  P('arrays as text', RtStackArrayRun, 'AB,AB,,,AC,AC,A,A,Type Mismatch,Type Mismatch,Type Mismatch,Type Mismatch');
  P('fields and elements', RtFieldsRun, '0,0,120,120,T,T,T,T,8,T,T,9,T,3,3,T,T,77,T,77');
  P('from the base', RtStackForwardRun, '1,2,1,2,1,2,1,T,F,3,4,Type Mismatch,Type Mismatch,Type Mismatch,Type Mismatch,Type Mismatch,Type Mismatch,Type Mismatch,\05,Type Mismatch,Ty' +
    'pe Mismatch,T,T');
  P('growing', RtStackGrowRun, '4096,0,T,T,7,Capacity < Length,31,T,T,0,0,0,0,9,T,11,T,1,T,1,0,12,Out Of Memory,Out Of Memory,1');

  Section('rtvalue');
  RtAllBase('text', RtVariantToStringRun, RtWantText);
  RtAllBase('from text', RtStringToVariantRun, RtWantFromText);
  RtAllBase('as Variant', RtToVariantRun, RtWantVariant);
  P('as Variant by name', RtToVariantNamedRun, 'T,11,T,7,T,T,T,T,T,66,F,66,T,13,T,T,F,T,F');
  P('text of the rest', RtVariantToStringMore, RtNative('[Invalid],Interface,Interface = Interface,Interface,Proc: 0,,nil,,nil,,,,nil,[] | Set = [] | [] | Set = [] | [],[0\44 2] | Set = [0\44 2] | [0\44 2] |' +
    ' Set = [0\44 2] | [0\44 2],[0\44 1\44 2\44 3\44 4\44 5\44 6\44 7\44 8\44 9\44 10\44 11\44 12\44 13\44 14\44 15\44 ..],Record = (7\44 ''f'') | Record = (' +
    'Integer = 7\44 UnicodeString = ''f'') | Record = (7\44 f) | Record = (Integer = 7\44 UnicodeString = f) | (7\44 ''f''),Record = (7\44 ''fffffffffffffffffff' +
    'fffffffffffffffffffffffffffffffffffffffffffffffffff''),Record = (0\44 ''ffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff''..),Array' +
    ' (empty) | Array (empty) | Array (empty) | Array (empty) | [],Array of Integer = [ 8\44 0 ] | Array of Integer = [ 8\44 0 ] | Array of Integer = [ 8\4' +
    '4 0 ] | Array of Integer = [ 8\44 0 ] | [8\44 0],Array of Integer = [ 8\44 0\44 0\44 0\44 0\44 0\44 0\44 0\44 0\44 0\44 .. ],Array of UnicodeString = ' +
    '[ ''q''\44 '''' ] | Array of UnicodeString = [ ''q''\44 '''' ] | Array of UnicodeString = [ q\44  ] | Array of UnicodeString = [ q\44  ] | [''q''\44 ''''],nil | P' +
    'ointer = nil | nil | Pointer = nil,9 | Pointer (Integer) = 9 | 9 | Pointer (Integer) = 9, |  |  |  | ,Null | Variant (Null) = Null | Null | Variant (N' +
    'ull) = Null | Null,5 | Variant (Integer) = 5 | 5 | Variant (Integer) = 5 | 5,''w''''s'' | Variant (OleStr) = ''w''''s'' | w''s | Variant (OleStr) = w''s | ''w''''s' +
    ''',''a''''s'' | Variant (String) = ''a''''s'' | a''s | Variant (String) = a''s | ''a''''s'',True | Variant (Boolean) = True | True | Variant (Boolean) = True | True,' +
    'Array of Variant = [ x\44 2 ],Variant (Array of Variant) = Array of Variant = [ x\44 2 ],Array of Variant = [  ],Array of Variant = [ x\44 x\44 x\44 x' +
    '\44 x\44 x\44 x\44 x\44 x\44 x\44 x\44 x\44 x\44 x\44 x\44 x\44 x\44 .. ],Variant(IDispatch) | Variant (Dispatch) = Variant(IDispatch) | Variant(IDisp' +
    'atch) | Variant (Dispatch) = Variant(IDispatch) | Variant(IDispatch),,T,T'));
  GRtBT := btAnsiString;
  P('older text of an AnsiString', RtOldTextRun, '''an''');
  GRtBT := btPAnsiChar;
  P('older text of a PAnsiChar', RtOldTextRun, '''an''');
  GRtBT := btAnsiChar;
  P('older text of an AnsiChar', RtOldTextRun, '''a''');
  P('older text of a pointer', RtOldPointerRun, '9');
  { a line break of the platform }
  P('text of objects', RtObjTextRun, {$IFDEF MSWINDOWS}'cap,Class = new,tit,Class = tit,txt,Class = new,,,,Class = new\13\10,,,new\13\10,Class = new\13\10,new\13\10,Class = new\13\10,TObject,Class = TObject'{$ELSE}
    'cap,Class = new,tit,Class = tit,txt,Class = new,,,,Class = new\10,,,new\10,Class = new\10,new\10,Class = new\10,TObject,Class = TObject'{$ENDIF} +
    ',TRtBadCap,Class = TRtBadCap,nil,Class = nil');
  {$IFDEF UNICODE}
  P('text of a Variant of the native string', RtNativeVarTextRun, '''s''''s'' | Variant (UnicodeString) = ''s''''s'' | s''s | Variant (UnicodeString) = s''s | ''s''''s''');
  P('a UnicodeString property', RtPropUnicodeRun, '''un''');
  {$ENDIF}
  P('properties', RtPropsRun, 'TRtProps,-5,-5,-5,4000000000,#99,#119,rkTwo,True,5000000000,6000000000,1.5,''s''''t'',''an'',''wi'',[Set],[Method],[Variant],''sh'',[Unknown],TRtProps,77,nil,ni' +
    'l,Unknown Identifier,Unknown Identifier,Unknown Identifier,Unknown Identifier,nil,nil,nil');
  {$IFNDEF VER150}{$IFNDEF VER200}{$IFNDEF FPC}
  P('later variant type names', RtLaterVarTypesRun, 'UInt64,Record,Object,UStrArg,UnicodeString');
  {$ENDIF}{$ENDIF}{$ENDIF}
  P('native type names', RtNativeTypeNamesRun, RtNative('UnicodeString,PWideChar,WideChar'));
  P('variant type names', RtVarTypeNamesRun, 'Empty,Null,Smallint,Integer,Single,Double,Currency,Date,OleStr,Dispatch,Error,Boolean,Variant,Unknown,ShortInt,Byte,Word,LongWord,Int64,StrArg,String,' +
    'Any,VarType(112),Array of Integer,Array of Variant,Integer');
  P('base type names', RtBaseTypeNamesRun, 'ReturnAddress,U8,S8,U16,S16,U32,S32,Single,Double,Extended,Record,Array,Pointer,ResourcePointer,Variant,S64,WideString,WideChar,ProcPtr,StaticArray,Se' +
    't,Currency,Class,Interface,NotificationVariant,UnicodeString,U64,PWideChar,AnsiChar,AnsiString,PAnsiChar,Enum,Type,ExtClass,Unknown 100,ReturnAddress,' +
    'Byte,ShortInt,Word,SmallInt,Cardinal,Integer,Single,Double,Int64,UInt64,S64,U64');
  P('type names', RtBaseTypeRecRun, RtNative('S32,Integer,Array of S32,Array of Integer,StaticArray[5..7] of UnicodeString,Record(S32,Array of S32),Record(Integer,Array of Integer),Class :TX,,type' +
    ' var: True "BT: 6, S32; SZ: 4",type var: False "BT: 6, S32; EN: NAME; SZ: 4"'));
  P('error texts', RtErrorNamesRun, 'No Error,Cannot Import p,Invalid Type,Internal error,Invalid Header,Invalid Opcode,Invalid Opcode Parameter,no Main Proc,Out of Global Vars range,Out ' +
    'of Proc Range,Out Of Range,Out Of Stack Range,Type Mismatch,Unexpected End Of File,Version error,divide by Zero,Math error,Could not call proc (p),Out' +
    ' of Record Fields Range,Out Of Memory,Exception: p,Null Pointer Exception,Null variant error,Interface not supported,p,Unknown error,Cannot Import a,C' +
    'ould not call proc,x Could not call proc y,Unknown error,Math error');
  P('quoted text', RtMakeStringRun, ''''',''a'',''it''''s'','''''''',#1,''a''#1''b'',#1''a''#2,#1'''''''',''''''''#1,'''',''a'',''it''''s'','''''''',#1,''a''#1''b'',#1''a''#2,#1'''''''',''''''''#1');
  P('dynamic arrays', RtDynArrayRun, '0,Invalid array,Invalid array,T,T,2,T,5,1,5,T,Out Of Range,T,x,T,T');
  P('attributes', RtAttributesRun, 'T,0,T,T,T,T,T,1,0,2,3,4,T,Can only remove last item from stack,1,3,0');

  Section('rtutils');
  P('TPSList', RtListRun, '0,T,0,0,1,2,20,21,T,T,1,-1,2,30,2,2,1,0,0,1000,1000,1000,100,100,50,51,0,1,100,100,100,200,100,3,3,601');
  P('TPSStringList', RtStringListRun, '0,,3,b,B,,,2,B,2,0,0,');
  P('TPSUnit', RtUnitsRun, 'ONE,T,F,T,T,T,F,F,1,2,-1,-1,T,T,RENAMED,T');
  P('helpers', RtHelpersRun, 'ABC1,abc1,,,XYZ,xyz,one,one,,one,two three,three,two,two,,solo,,,,0,65,8386,8386,T,T,3,abc,3,abc,0,,0,0,0,1,97,97,T,T,T,T,T,T,T,T,T,F,T,T,T,F,T,F,T,F,' +
    'T,T,F,F,T,T,F,T,T,T,T,F,T,T,F,True,False,1.5,Invalid float');
  P('parser state', RtParserStateRun, 'ALPHA,BETA,GAMMA,BETA,beta,BETA');

  GRtHostObj.Free;
  GRtHostObj := nil;
end;
