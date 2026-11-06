{ Native call layer (4866578).  Most of its fixes are in x86.inc / x64.inc, which D12
  only compiles with PS_USECLASSICINVOKE: run these in that configuration too. }

type
  TCallObj = class(TObject)
  public
    FV: Integer;
    function MCdecl(a: Integer): Integer; cdecl;
    function MStd(a: Integer): Integer; stdcall;
    function MReg(a: Integer): Integer;
    function MPas(a: Integer): Integer; pascal;
  end;

  TEn40 = (
    z00,z01,z02,z03,z04,z05,z06,z07,z08,z09,z10,z11,z12,z13,z14,z15,z16,z17,z18,z19,
    z20,z21,z22,z23,z24,z25,z26,z27,z28,z29,z30,z31,z32,z33,z34,z35,z36,z37,z38,z39);
  TSet40 = set of TEn40;

function TCallObj.MCdecl(a: Integer): Integer; begin Result := FV + a; end;
function TCallObj.MStd(a: Integer): Integer; begin Result := FV + a; end;
function TCallObj.MReg(a: Integer): Integer; begin Result := FV + a; end;
function TCallObj.MPas(a: Integer): Integer; begin Result := FV + a; end;

function SumCd(const a: array of Integer): Integer; cdecl;
var i: Integer;
begin
  Result := 0;
  for i := 0 to High(a) do Inc(Result, a[i]);
end;

function SumSt(const a: array of Integer): Integer; stdcall;
var i: Integer;
begin
  Result := 0;
  for i := 0 to High(a) do Inc(Result, a[i]);
end;

function SumSf(const a: array of Integer): Integer; safecall;
var i: Integer;
begin
  Result := 0;
  for i := 0 to High(a) do Inc(Result, a[i]);
end;

function SumPa(const a: array of Integer): Integer; pascal;
var i: Integer;
begin
  Result := 0;
  for i := 0 to High(a) do Inc(Result, a[i]);
end;

procedure VarSt(var a: array of Integer); stdcall;
begin
  a[High(a)] := 70 + High(a);
end;

procedure VarCd(var a: array of Integer); cdecl;
begin
  a[High(a)] := 80 + High(a);
end;

function I64Cd: Int64; cdecl;
begin
  Result := $100000002;
end;

function Set40Bits(s: TSet40): Integer;
begin
  Result := 0;
  if z00 in s then Inc(Result, 1);
  if z39 in s then Inc(Result, 2);
end;

function Set40St(s: TSet40): Integer; stdcall;
begin
  Result := Set40Bits(s);
end;

function BigRecSf(a: Integer): TBigRec; safecall;
begin
  Result.A := a;
  Result.D := a + 3;
end;

function BigRecSt(a: Integer): TBigRec; stdcall;
begin
  Result.A := a;
  Result.D := a + 3;
end;

procedure TwoOpen(const a: array of Integer; var b: array of Integer);
begin
  b[0] := a[0] + 1;
end;

procedure GrowVar(var x: Integer);
begin
  GExec.RunProcPN([], 'GROW');
  x := 77;
end;

function GrowRes: Integer;
begin
  GExec.RunProcPN([], 'GROW');
  Result := 78;
end;

procedure GrowStr(var s: TScrStr);
begin
  GExec.RunProcPN([], 'GROW');
  s := 'after';
end;

procedure TakeEv(ev: TGetFn);
begin
  if Assigned(ev) then Emit(IntToStr(ev())) else Emit('nil');
end;

var
  GCallObj: TCallObj;

procedure CH_Calls(C: TPSPascalCompiler);
var
  s: string;
  i: Integer;
begin
  C.AddDelphiFunction('function MCdecl(a: Integer): Integer');
  C.AddDelphiFunction('function MStd(a: Integer): Integer');
  C.AddDelphiFunction('function MReg(a: Integer): Integer');
  C.AddDelphiFunction('function MPas(a: Integer): Integer');
  C.AddDelphiFunction('function SumCd(const a: array of Integer): Integer');
  C.AddDelphiFunction('function SumSt(const a: array of Integer): Integer');
  C.AddDelphiFunction('function SumSf(const a: array of Integer): Integer');
  C.AddDelphiFunction('function SumPa(const a: array of Integer): Integer');
  C.AddDelphiFunction('procedure VarSt(var a: array of Integer)');
  C.AddDelphiFunction('procedure VarCd(var a: array of Integer)');
  C.AddDelphiFunction('function I64Cd: Int64');
  s := '';
  for i := 0 to 39 do
  begin
    if i > 0 then s := s + ',';
    s := s + 'z' + Format('%.2d', [i]);
  end;
  C.AddTypeS('TEn40', TbtString('(' + s + ')'));
  C.AddTypeS('TSet40', 'set of TEn40');
  C.AddDelphiFunction('function Set40Bits(s: TSet40): Integer');
  C.AddDelphiFunction('function Set40St(s: TSet40): Integer');
  C.AddTypeS('TBigRec', 'record A, B, C, D: Integer; end').ExportName := True;
  C.AddDelphiFunction('function BigRecSf(a: Integer): TBigRec');
  C.AddDelphiFunction('function BigRecSt(a: Integer): TBigRec');
  C.AddDelphiFunction('procedure TwoOpen(const a: array of Integer; var b: array of Integer)');
  C.AddDelphiFunction('procedure GrowVar(var x: Integer)');
  C.AddDelphiFunction('function GrowRes: Integer');
  C.AddDelphiFunction('procedure GrowStr(var s: string)');
end;

procedure EH_Calls(E: TPSExec; I: TPSRuntimeClassImporter);
begin
  if GCallObj = nil then
  begin
    GCallObj := TCallObj.Create;
    GCallObj.FV := 100;
  end;
  E.RegisterDelphiMethod(GCallObj, @TCallObj.MCdecl, 'MCDECL', cdCdecl);
  E.RegisterDelphiMethod(GCallObj, @TCallObj.MStd, 'MSTD', cdStdCall);
  E.RegisterDelphiMethod(GCallObj, @TCallObj.MReg, 'MREG', cdRegister);
  E.RegisterDelphiMethod(GCallObj, @TCallObj.MPas, 'MPAS', cdPascal);
  E.RegisterDelphiFunction(@SumCd, 'SUMCD', cdCdecl);
  E.RegisterDelphiFunction(@SumSt, 'SUMST', cdStdCall);
  E.RegisterDelphiFunction(@SumSf, 'SUMSF', cdSafeCall);
  E.RegisterDelphiFunction(@SumPa, 'SUMPA', cdPascal);
  E.RegisterDelphiFunction(@VarSt, 'VARST', cdStdCall);
  E.RegisterDelphiFunction(@VarCd, 'VARCD', cdCdecl);
  E.RegisterDelphiFunction(@I64Cd, 'I64CD', cdCdecl);
  E.RegisterDelphiFunction(@Set40Bits, 'SET40BITS', cdRegister);
  E.RegisterDelphiFunction(@Set40St, 'SET40ST', cdStdCall);
  E.RegisterDelphiFunction(@BigRecSf, 'BIGRECSF', cdSafeCall);
  E.RegisterDelphiFunction(@BigRecSt, 'BIGRECST', cdStdCall);
  E.RegisterDelphiFunction(@TwoOpen, 'TWOOPEN', cdRegister);
  E.RegisterDelphiFunction(@GrowVar, 'GROWVAR', cdRegister);
  E.RegisterDelphiFunction(@GrowRes, 'GROWRES', cdRegister);
  E.RegisterDelphiFunction(@GrowStr, 'GROWSTR', cdRegister);
end;

function RetEvReg: TGetFn;
begin
  Result := nil;
end;

function RetEvSf: TGetFn; safecall;
begin
  Result := nil;
end;

procedure CH_RetEv(C: TPSPascalCompiler);
begin
  C.AddTypeS('TGetFn', 'function: Integer');
  C.AddDelphiFunction('function RetEvReg: TGetFn');
  C.AddDelphiFunction('function RetEvSf: TGetFn');
end;

procedure EH_RetEv(E: TPSExec; I: TPSRuntimeClassImporter);
begin
  E.RegisterDelphiFunction(@RetEvReg, 'RETEVREG', cdRegister);
  E.RegisterDelphiFunction(@RetEvSf, 'RETEVSF', cdSafeCall);
end;

{ x86.inc / x64.inc "A native routine with a result the call layer does not return was called on
  Win64, and under safecall, without its result pointer": refused or served, not a wild write }
procedure ChkResultNoPointer(const Src: string);
var
  Err: string;
begin
  GCompHook := CH_RetEv;
  GExecHook := EH_RetEv;
  if RunSrc(Q(Src), Err) <> 0 then
    SkipBug(Esc(Err))
  else
    Want((GOut = '1') or (GOut = '2'), 'output "' + GOut + '"');
end;

procedure ChkRetEvReg;
begin
  ChkResultNoPointer('var f: TGetFn; begin try f := RetEvReg; RI(1); except if Pos("ccess", ExceptionParam) > 0 then RS(ExceptionParam) else RI(2); end; end.');
end;

procedure ChkRetEvSf;
begin
  ChkResultNoPointer('var f: TGetFn; begin try f := RetEvSf; RI(1); except if Pos("ccess", ExceptionParam) > 0 then RS(ExceptionParam) else RI(2); end; end.');
end;

procedure CH_TakeEv(C: TPSPascalCompiler);
begin
  CH_Holder(C);
  C.AddDelphiFunction('procedure TakeEv(ev: TGetFn)');
end;

procedure EH_TakeEv(E: TPSExec; I: TPSRuntimeClassImporter);
begin
  EH_Holder(E, I);
  E.RegisterDelphiFunction(@TakeEv, 'TAKEEV', cdRegister);
end;

const
  GROW_SRC = 'procedure Grow; var big: array[0..50000] of Integer; begin big[0] := 1; end; ';

procedure K(const Title, Src, Expect: string);
begin
  RH(Title, Src, Expect, CH_Calls, EH_Calls);
end;

procedure TableCalls;
begin
  Area('K', '4866578');
  // control for the entries below: no fix line
  K('register method (control)', 'begin RI(MReg(5)); end.', '105');
  // x86.inc "A cdecl method ... got Self after its parameters"
  K('cdecl method gets Self first', 'begin RI(MCdecl(5)); end.', '105');
  // control
  K('stdcall method (control)', 'begin RI(MStd(5)); end.', '105');
  // control
  K('pascal method (control)', 'begin RI(MPas(5)); end.', '105');
  // x86.inc "An open array parameter is two stack values ... reversed for cdecl, stdcall and safecall"
  K('open array, cdecl', 'begin RI(SumCd([1, 2, 3])); end.', '6');
  K('open array, stdcall', 'begin RI(SumSt([1, 2, 3])); end.', '6');
  K('open array, safecall', 'begin RI(SumSf([1, 2, 3])); end.', '6');
  K('open array, pascal (control)', 'begin RI(SumPa([1, 2, 3])); end.', '6');
  // same line, "Both the value and the var branch"
  K('var open array, stdcall', 'var a: array of Integer; begin SetLength(a, 2); VarSt(a); RI(a[1]); end.', '71');
  K('var open array, cdecl', 'var a: array of Integer; begin SetLength(a, 2); VarCd(a); RI(a[1]); end.', '81');
  // x86.inc "RealCall_Cdecl skipped storing EDX -- an Int64 result's high half"
  K('cdecl Int64 result without parameters', 'var g: Int64; begin g := I64Cd; R6(g); end.', '4294967298');
  // x64.inc "A Win64 set of 33 to 64 members passed by value reaches a native routine as Delphi passes it"
  K('set of 40 members by value, register (control: the fix is before 10.4)', 'var s: TSet40; begin s := [z00, z39]; RI(Set40Bits(s)); end.', '3');
  K('set of 40 members by value, stdcall (control: the fix is before 10.4)', 'var s: TSet40; begin s := [z00, z39]; RI(Set40St(s)); end.', '3');
  // x86.inc / x64.inc "A native routine with a result the call layer does not return was called on Win64, and under safecall, without its result pointer"
  K('record result, safecall (control)', 'var r: TBigRec; begin r := BigRecSf(4); RI(r.D); end.', '7');
  K('record result, stdcall (control)', 'var r: TBigRec; begin r := BigRecSt(4); RI(r.D); end.', '7');
  // x86.inc / x64.inc "Open array of const arguments of a native call naming one script array were separate copies"
  K('value and var open array naming one script array', 'var a: array of Integer; begin SetLength(a, 1); a[0] := 5; TwoOpen(a, a); RI(a[0]); end.', '6');
  // x86.inc / x64.inc / InvokeCall.inc "A native routine that called a script routine back could grow the script's stack"
  K('var parameter survives a callback growing the stack', GROW_SRC + 'procedure P; var v: Integer; begin GrowVar(v); RI(v); end; begin P; end.', '77');
  K('result survives a callback growing the stack', GROW_SRC + 'procedure P; var v: Integer; begin v := GrowRes; RI(v); end; begin P; end.', '78');
  K('var string survives a callback growing the stack', GROW_SRC + 'procedure P; var v: string; begin GrowStr(v); RS(v); end; begin P; end.', 'after');
  // x86.inc / x64.inc "As ProcPtrToMethod in uPSRuntime: a procedure-pointer argument"
  CurHosts := [hClasses];
  RH('event value read from a property passed to a native routine', 'var H: TEvHolder; begin TakeEv(H.OnGet); end.', '42', CH_TakeEv, EH_TakeEv);
  Checks[High(Checks)].PreRun := PR_Holder;
  CurHosts := [];
  P('procedural result, register: no write without a result pointer', ChkRetEvReg);
  P('procedural result, safecall: no write without a result pointer', ChkRetEvSf);
end;
