program ProbeCast;
{ failing interface/object casts should raise a CATCHABLE script error }
{$APPTYPE CONSOLE}
uses
  SysUtils, uPSUtils, uPSCompiler, uPSRuntime;

const
  IMyFoo_GUID: TGUID = '{8D5B3E61-4B2A-4F0E-9C77-0A54D2B1C9AA}';

type
  IMyFoo = interface
    ['{8D5B3E61-4B2A-4F0E-9C77-0A54D2B1C9AA}']
  end;
  TPlainImpl = class(TInterfacedObject)
  end;

procedure Check(b: Boolean; const msg: UnicodeString);
begin
  if b then WriteLn('PASS: ', msg) else begin WriteLn('FAIL: ', msg); ExitCode := 1; end;
end;

function GetPlainIntf: IUnknown;
begin
  Result := TPlainImpl.Create;
end;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Sender.AddInterface(Sender.FindInterface('IUnknown'), IMyFoo_GUID, 'IMyFoo');
  TPSInterfaceType(Sender.FindType('IMyFoo')).ExportName := True;
  Sender.AddDelphiFunction('procedure Check(b: Boolean; const msg: string)');
  Sender.AddDelphiFunction('function GetPlainIntf: IUnknown');
  Result := True;
end;

const
  Script =
    'var u: IUnknown; f: IMyFoo; hits: Integer;'#13#10 +
    'begin'#13#10 +
    '  u := GetPlainIntf;'#13#10 +
    '  hits := 0;'#13#10 +
    '  try'#13#10 +
    '    f := IMyFoo(u);'#13#10 + // TPlainImpl does not implement IMyFoo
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
      for i := 0 to Compiler.MsgCount - 1 do WriteLn('CE: ', Compiler.Msg[i].MessageToString);
      ExitCode := 2; Exit;
    end;
    Compiler.GetOutput(Data);
  finally
    Compiler.Free;
  end;
  Exec := TPSExec.Create;
  try
    TPSRuntimeClassImporter.CreateAndRegister(Exec, True); // provides the cast import
    Exec.RegisterDelphiFunction(@Check, 'CHECK', cdRegister);
    Exec.RegisterDelphiFunction(@GetPlainIntf, 'GETPLAINTF', cdRegister);
    Exec.RegisterDelphiFunction(@GetPlainIntf, 'GETPLAININTF', cdRegister);
    if not Exec.LoadData(Data) then begin WriteLn('LE'); ExitCode := 3; Exit; end;
    Exec.RunScript;
    if Exec.ExceptionCode <> erNoError then
    begin
      WriteLn('RE: ', TIFErrorToString(Exec.ExceptionCode, Exec.ExceptionString));
      ExitCode := 4;
    end
    else WriteLn('done.');
  finally
    Exec.Free;
  end;
end.
