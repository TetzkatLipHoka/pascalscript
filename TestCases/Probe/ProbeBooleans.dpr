program ProbeBooleans;
{ Boolean, ByteBool, WordBool and LongBool in a script behave as in Delphi: every
  Boolean type takes any other by its truth. Each expected value comes from running
  the same expression in Delphi right here, so this checks against the real thing.
  What Delphi refuses stays refused. }
{$APPTYPE CONSOLE}
uses
  SysUtils, uPSCompiler, uPSRuntime, uPSUtils;

var
  Fails: Integer = 0;
  Got: string;
  HostParam: Boolean;

procedure RI(v: Integer);
begin
  if Got <> '' then Got := Got + ',';
  Got := Got + IntToStr(v);
end;

function HostLong: LongBool;
begin
  Result := LongBool(-1);
end;

function HostWord: WordBool;
begin
  Result := WordBool(256);
end;

procedure HostTakes(b: Boolean);
begin
  HostParam := b;
end;

function HostParamOrd: Integer;
begin
  Result := Ord(HostParam);
end;

function OnUsesH(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := Name = 'SYSTEM';
  if not Result then Exit;
  Sender.AddDelphiFunction('procedure RI(v: Integer)');
  Sender.AddDelphiFunction('function HostLong: LongBool');
  Sender.AddDelphiFunction('function HostWord: WordBool');
  Sender.AddDelphiFunction('procedure HostTakes(b: Boolean)');
  Sender.AddDelphiFunction('function HostParamOrd: Integer');
end;

function Compile(const Src: TbtString; out Data: TbtAnsiString; out Msg: string): Boolean;
var
  C: TPSPascalCompiler;
  i: Integer;
begin
  Msg := '';
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUsesH;
    Result := C.Compile(Src);
    if Result then
      C.GetOutput(Data);
    for i := 0 to C.MsgCount - 1 do
      if C.Msg[i] is TPSPascalCompilerError then
        Msg := Msg + string(C.Msg[i].MessageToString) + ' ';
  finally
    C.Free;
  end;
end;

procedure Same(const Name: string; const Src: TbtString; const Want: string);
var
  E: TPSExec;
  Data: TbtAnsiString;
  m: string;
begin
  Got := '';
  if not Compile(Src, Data, m) then
  begin
    WriteLn('FAIL ', Name, ' -> compile: ', m);
    Inc(Fails);
    Exit;
  end;
  E := TPSExec.Create;
  try
    E.RegisterDelphiFunction(@RI, 'RI', cdRegister);
    E.RegisterDelphiFunction(@HostLong, 'HOSTLONG', cdRegister);
    E.RegisterDelphiFunction(@HostWord, 'HOSTWORD', cdRegister);
    E.RegisterDelphiFunction(@HostTakes, 'HOSTTAKES', cdRegister);
    E.RegisterDelphiFunction(@HostParamOrd, 'HOSTPARAMORD', cdRegister);
    if not (E.LoadData(Data) and E.RunScript) then
      Got := Got + ' run: ' + string(TIFErrorToString(E.ExceptionCode, E.ExceptionString));
  finally
    E.Free;
  end;
  if Got = Want then
    WriteLn('PASS ', Name, ' = ', Got)
  else
  begin
    WriteLn('FAIL ', Name, ' -> "', Got, '" want "', Want, '"');
    Inc(Fails);
  end;
end;

procedure Refused(const Name: string; const Src: TbtString);
var
  Data: TbtAnsiString;
  m: string;
begin
  if Compile(Src, Data, m) then
  begin
    WriteLn('FAIL ', Name, ' -> compiled, Delphi refuses it');
    Inc(Fails);
  end
  else
    WriteLn('PASS ', Name, ' refused');
end;

function B2S(b: Boolean): string;
begin
  Result := IntToStr(Ord(b));
end;

{ the Delphi side: same statements as the scripts below }
function D_IfWord: string;
var wb: WordBool;
begin
  wb := WordBool(256);
  if wb then Result := '1' else Result := '0';
end;

function D_IfLongFalse: string;
var lb: LongBool;
begin
  lb := LongBool(0);
  if lb then Result := '1' else Result := '0';
end;

function D_WhileByte: string;
var bb: ByteBool; n: Integer;
begin
  bb := ByteBool(2);
  n := 0;
  while bb do
  begin
    n := n + 1;
    bb := False;
  end;
  Result := IntToStr(n);
end;

function D_AssignTruth: string;
var x: Boolean; lb: LongBool; wb: WordBool; bb: ByteBool;
begin
  lb := LongBool(-1);
  x := lb;
  Result := B2S(x);
  wb := WordBool(256);
  x := wb;
  Result := Result + ',' + B2S(x);
  bb := ByteBool(2);
  x := bb;
  Result := Result + ',' + B2S(x);
end;

function D_AssignBack: string;
var x, y: Boolean; lb: LongBool; wb: WordBool; bb: ByteBool;
begin
  x := True;
  lb := x;
  wb := x;
  bb := x;
  y := lb;
  Result := B2S(y);
  y := wb;
  Result := Result + ',' + B2S(y);
  y := bb;
  Result := Result + ',' + B2S(y);
  x := False;
  lb := x;
  y := lb;
  Result := Result + ',' + B2S(y);
end;

function D_CrossAssign: string;
var y: Boolean; lb: LongBool; wb: WordBool; bb: ByteBool;
begin
  wb := WordBool(256);
  lb := wb;
  bb := lb;
  y := lb;
  Result := B2S(y);
  y := bb;
  Result := Result + ',' + B2S(y);
end;

function D_Same: string;
var a, b: WordBool; y: Boolean;
begin
  a := WordBool(256);
  b := WordBool(1);
  y := a and b; Result := B2S(y);
  y := a or b; Result := Result + ',' + B2S(y);
  // FPC takes xor of these bitwise, 256 xor 1 being true; the script follows Delphi, where <> is the same
  y := {$IFDEF FPC}a <> b{$ELSE}a xor b{$ENDIF}; Result := Result + ',' + B2S(y);
  y := a = b; Result := Result + ',' + B2S(y);
  y := a <> b; Result := Result + ',' + B2S(y);
  y := not a; Result := Result + ',' + B2S(y);
end;

function D_Mixed: string;
var a: WordBool; l: LongBool; x, f, y: Boolean;
begin
  a := WordBool(256);
  l := LongBool(-1);
  x := True;
  f := False;
  y := a and x; Result := B2S(y);
  y := x and a; Result := Result + ',' + B2S(y);
  y := a or f; Result := Result + ',' + B2S(y);
  y := f or a; Result := Result + ',' + B2S(y);
  y := {$IFDEF FPC}a <> x{$ELSE}a xor x{$ENDIF}; Result := Result + ',' + B2S(y);
  y := {$IFDEF FPC}x <> a{$ELSE}x xor a{$ENDIF}; Result := Result + ',' + B2S(y);
  y := a = x; Result := Result + ',' + B2S(y);
  y := x = a; Result := Result + ',' + B2S(y);
  y := a <> x; Result := Result + ',' + B2S(y);
  y := a and l; Result := Result + ',' + B2S(y);
  y := a = l; Result := Result + ',' + B2S(y);
  y := a = f; Result := Result + ',' + B2S(y);
end;

function D_MixedCond: string;
var a: WordBool; x: Boolean;
begin
  a := WordBool(256);
  x := True;
  if a and x then Result := '1' else Result := '0';
  if x and not a then Result := Result + ',1' else Result := Result + ',0';
end;

function D_Cast: string;
var wb: WordBool; n: Integer;
begin
  wb := WordBool(256);
  n := Integer(Boolean(wb));
  Result := IntToStr(n);
end;

function D_Param: string;
begin
  HostTakes(HostLong);
  Result := IntToStr(HostParamOrd);
  HostTakes(HostWord);
  Result := Result + ',' + IntToStr(HostParamOrd);
end;

function D_HostCond: string;
begin
  if HostLong then Result := '1' else Result := '0';
  if HostWord then Result := Result + ',1' else Result := Result + ',0';
  if not HostLong then Result := Result + ',1' else Result := Result + ',0';
end;

function D_Func: string;
  function F(b: Boolean): Integer;
  begin
    Result := Ord(b);
  end;
var lb: LongBool;
begin
  lb := LongBool(4);
  Result := IntToStr(F(lb));
end;

begin
  Same('if WordBool(256)',
    'var wb: WordBool; begin wb := WordBool(256); if wb then RI(1) else RI(0); end.', D_IfWord);
  Same('if LongBool(0)',
    'var lb: LongBool; begin lb := LongBool(0); if lb then RI(1) else RI(0); end.', D_IfLongFalse);
  Same('while ByteBool(2)',
    'var bb: ByteBool; n: Integer; begin bb := ByteBool(2); n := 0; while bb do begin n := n + 1; bb := False; end; RI(n); end.', D_WhileByte);
  Same('Boolean := each other type by truth',
    'var x: Boolean; lb: LongBool; wb: WordBool; bb: ByteBool; begin ' +
    'lb := LongBool(-1); x := lb; RI(Ord(x)); wb := WordBool(256); x := wb; RI(Ord(x)); bb := ByteBool(2); x := bb; RI(Ord(x)); end.',
    D_AssignTruth);
  Same('each other type := Boolean',
    'var x, y: Boolean; lb: LongBool; wb: WordBool; bb: ByteBool; begin x := True; lb := x; wb := x; bb := x; ' +
    'y := lb; RI(Ord(y)); y := wb; RI(Ord(y)); y := bb; RI(Ord(y)); x := False; lb := x; y := lb; RI(Ord(y)); end.',
    D_AssignBack);
  Same('WordBool := to LongBool := to ByteBool',
    'var y: Boolean; lb: LongBool; wb: WordBool; bb: ByteBool; begin wb := WordBool(256); lb := wb; bb := lb; y := lb; RI(Ord(y)); y := bb; RI(Ord(y)); end.',
    D_CrossAssign);
  Same('and, or, xor, =, <>, not of one type',
    'var a, b: WordBool; y: Boolean; begin a := WordBool(256); b := WordBool(1); ' +
    'y := a and b; RI(Ord(y)); y := a or b; RI(Ord(y)); y := a xor b; RI(Ord(y)); y := a = b; RI(Ord(y)); y := a <> b; RI(Ord(y)); y := not a; RI(Ord(y)); end.',
    D_Same);
  Same('and, or, xor, =, <> of different Boolean types',
    'var a: WordBool; l: LongBool; x, f, y: Boolean; begin a := WordBool(256); l := LongBool(-1); x := True; f := False; ' +
    'y := a and x; RI(Ord(y)); y := x and a; RI(Ord(y)); y := a or f; RI(Ord(y)); y := f or a; RI(Ord(y)); ' +
    'y := a xor x; RI(Ord(y)); y := x xor a; RI(Ord(y)); y := a = x; RI(Ord(y)); y := x = a; RI(Ord(y)); y := a <> x; RI(Ord(y)); ' +
    'y := a and l; RI(Ord(y)); y := a = l; RI(Ord(y)); y := a = f; RI(Ord(y)); end.',
    D_Mixed);
  Same('different Boolean types in a condition',
    'var a: WordBool; x: Boolean; begin a := WordBool(256); x := True; if a and x then RI(1) else RI(0); if x and not a then RI(1) else RI(0); end.',
    D_MixedCond);
  Same('Integer(Boolean(wb))',
    'var wb: WordBool; n: Integer; begin wb := WordBool(256); n := Integer(Boolean(wb)); RI(n); end.', D_Cast);
  Same('host Boolean parameter from LongBool and WordBool',
    'begin HostTakes(HostLong); RI(HostParamOrd); HostTakes(HostWord); RI(HostParamOrd); end.', D_Param);
  Same('host LongBool and WordBool result as a condition',
    'begin if HostLong then RI(1) else RI(0); if HostWord then RI(1) else RI(0); if not HostLong then RI(1) else RI(0); end.',
    D_HostCond);
  Same('script Boolean parameter from LongBool(4)',
    'function F(b: Boolean): Integer; begin Result := Ord(b); end; var lb: LongBool; begin lb := LongBool(4); RI(F(lb)); end.',
    D_Func);

  { what Delphi refuses stays refused }
  Refused('var Boolean from a LongBool (E2033 in Delphi)',
    'procedure P(var b: Boolean); begin end; var lb: LongBool; begin P(lb); end.');
  Refused('Boolean := an enum',
    'type TE = (a, b); var x: Boolean; e: TE; begin e := a; x := e; end.');
  Refused('an enum := LongBool',
    'type TE = (a, b); var e: TE; lb: LongBool; begin e := lb; end.');
  Refused('two different enums',
    'type TE = (a, b); TF = (c, d); var e: TE; f: TF; begin e := a; f := e; end.');

  { ponytail: Boolean := Integer and Integer := Boolean compile here (an assignment takes an enum as an
    integer, aEnumAsInt), Delphi refuses both; left as is, tightening it could break existing scripts }

  WriteLn('Fails: ', Fails);
  Halt(Ord(Fails > 0));
end.
