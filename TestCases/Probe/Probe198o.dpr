program Probe198o;
{ Issue #198: dynamic array RESULT types of imported host functions (FPC AV);
  exercised here on the shared classic x86/x64 call path via Delphi }
{$APPTYPE CONSOLE}
uses
  SysUtils, uPSUtils, uPSCompiler, uPSRuntime;

type
  TTestArrayType = array of UnicodeString;

function TestReturn: TTestArrayType;
begin
  SetLength(Result, 2);
  Result[0] := 'TestReturn';
  Result[1] := 'Second';
end;

procedure Check(b: Boolean; const msg: UnicodeString);
begin
  if b then WriteLn('PASS: ', msg)
  else begin WriteLn('FAIL: ', msg); ExitCode := 1; end;
end;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Sender.AddTypeS('TTestArrayType', 'array of string');
  Sender.AddDelphiFunction('function TestReturn: TTestArrayType');
  Sender.AddDelphiFunction('procedure Check(b: Boolean; const msg: string)');
  Result := True;
end;

const
  Script =
    'var a: TTestArrayType;'#13#10 +
    'begin'#13#10 +
    '  a := TestReturn;'#13#10 +
    '  Check(Length(a) = 2, ''length'');'#13#10 +
    '  Check(a[0] = ''TestReturn'', ''element 0: '' + a[0]);'#13#10 +
    '  Check(a[1] = ''Second'', ''element 1: '' + a[1]);'#13#10 +
    'end.';

var
  Compiler: TPSPascalCompiler;
  Exec: TPSExec;
  Data: TbtAnsiString;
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
    Exec.RegisterDelphiFunction(@TestReturn, 'TESTRETURN', cdRegister);
    Exec.RegisterDelphiFunction(@Check, 'CHECK', cdRegister);
    if not Exec.LoadData(Data) then begin WriteLn('LE'); ExitCode := 3; Exit; end;
    Exec.RunScript;
    if Exec.ExceptionCode <> erNoError then
    begin
      WriteLn('RE: ', TIFErrorToString(Exec.ExceptionCode, Exec.ExceptionString));
      ExitCode := 4;
    end
    else
      WriteLn('done.');
  finally
    Exec.Free;
  end;
end.
