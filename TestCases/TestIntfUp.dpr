program TestIntfUp;

{$APPTYPE CONSOLE}

uses
  SysUtils,
  uPSUtils,
  uPSCompiler,
  uPSRuntime;

const
  IMyFoo_GUID: TGUID = '{8D5B3E61-4B2A-4F0E-9C77-0A54D2B1C9AA}';

type
  IMyFoo = interface
    ['{8D5B3E61-4B2A-4F0E-9C77-0A54D2B1C9AA}']
  end;

  TPlainImpl = class(TInterfacedObject)
  end;

  TFooImpl = class(TInterfacedObject, IMyFoo)
  end;

procedure Check(b: Boolean; const msg: UnicodeString);
begin
  if b then
    WriteLn('PASS: ', msg)
  else
  begin
    WriteLn('FAIL: ', msg);
    ExitCode := 1;
  end;
end;

function GetPlainIntf: Variant;
begin
  Result := IUnknown(TPlainImpl.Create);
end;

function GetFooIntf: Variant;
begin
  Result := IUnknown(TFooImpl.Create);
end;

function IntfAssigned(const I: IUnknown): Boolean;
begin
  Result := I <> nil;
end;

function FooAssigned(const F: IMyFoo): Boolean;
begin
  Result := F <> nil;
end;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
  begin
    Sender.AddInterface(Sender.FindInterface('IUnknown'), IMyFoo_GUID, 'IMyFoo');
    TPSInterfaceType(Sender.FindType('IMyFoo')).ExportName := True;
    Sender.AddDelphiFunction('procedure Check(b: Boolean; const msg: string)');
    Sender.AddDelphiFunction('function GetPlainIntf: Variant');
    Sender.AddDelphiFunction('function GetFooIntf: Variant');
    Sender.AddDelphiFunction('function IntfAssigned(const I: IUnknown): Boolean');
    Sender.AddDelphiFunction('function FooAssigned(const F: IMyFoo): Boolean');
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'var'#13#10 +
    '  v: Variant;'#13#10 +
    '  u: IUnknown;'#13#10 +
    '  f: IMyFoo;'#13#10 +
    '  hits: Integer;'#13#10 +
    'begin'#13#10 +
    '  v := GetPlainIntf;'#13#10 +
    '  u := v;'#13#10 +
    '  Check(IntfAssigned(u), ''Variant -> IUnknown'');'#13#10 +
    '  v := Unassigned;'#13#10 +
    '  u := v;'#13#10 +
    '  Check(not IntfAssigned(u), ''empty Variant -> nil interface'');'#13#10 +
    '  v := GetFooIntf;'#13#10 +
    '  f := v;'#13#10 +
    '  Check(FooAssigned(f), ''Variant -> IMyFoo via QueryInterface'');'#13#10 +
    '  u := f;'#13#10 +
    '  Check(IntfAssigned(u), ''IMyFoo -> IUnknown (direct)'');'#13#10 +
    '  f := IMyFoo(u);'#13#10 +
    '  Check(FooAssigned(f), ''IMyFoo(u) cast via QueryInterface'');'#13#10 +
    '  // plain object does not implement IMyFoo -> speaking, catchable error'#13#10 +
    '  v := GetPlainIntf;'#13#10 +
    '  hits := 0;'#13#10 +
    '  try'#13#10 +
    '    f := v;'#13#10 +
    '  except'#13#10 +
    '    hits := 1;'#13#10 +
    '  end;'#13#10 +
    '  Check(hits = 1, ''failing Variant cast is catchable'');'#13#10 +
    '  u := v;'#13#10 +
    '  hits := 0;'#13#10 +
    '  try'#13#10 +
    '    f := IMyFoo(u);'#13#10 +
    '  except'#13#10 +
    '    hits := 1;'#13#10 +
    '  end;'#13#10 +
    '  Check(hits = 1, ''failing interface cast is catchable'');'#13#10 +
    'end.';

var
  Compiler: TPSPascalCompiler;
  Exec: TPSExec;
  Data: TbtString;
  i: Integer;
begin
  Compiler := TPSPascalCompiler.Create;
  try
    Compiler.OnUses := ScriptOnUses;
    if not Compiler.Compile(Script) then
    begin
      for i := 0 to Compiler.MsgCount - 1 do
        WriteLn('COMPILE ERROR: ', Compiler.Msg[i].MessageToString);
      ExitCode := 2;
      Exit;
    end;
    Compiler.GetOutput(Data);
  finally
    Compiler.Free;
  end;

  Exec := TPSExec.Create;
  try
    TPSRuntimeClassImporter.CreateAndRegister(Exec, True); // needed for the cast import
    Exec.RegisterDelphiFunction(@Check, 'CHECK', cdRegister);
    Exec.RegisterDelphiFunction(@GetPlainIntf, 'GETPLAINTF', cdRegister);
    Exec.RegisterDelphiFunction(@GetPlainIntf, 'GETPLAININTF', cdRegister);
    Exec.RegisterDelphiFunction(@GetFooIntf, 'GETFOOINTF', cdRegister);
    Exec.RegisterDelphiFunction(@IntfAssigned, 'INTFASSIGNED', cdRegister);
    Exec.RegisterDelphiFunction(@FooAssigned, 'FOOASSIGNED', cdRegister);
    if not Exec.LoadData(Data) then
    begin
      WriteLn('LOAD ERROR: ', TIFErrorToString(Exec.ExceptionCode, Exec.ExceptionString));
      ExitCode := 3;
      Exit;
    end;
    Exec.RunScript;
    if Exec.ExceptionCode <> erNoError then
    begin
      WriteLn('RUNTIME ERROR: ', TIFErrorToString(Exec.ExceptionCode, Exec.ExceptionString));
      ExitCode := 4;
      Exit;
    end;
    WriteLn('done.');
  finally
    Exec.Free;
  end;
end.
