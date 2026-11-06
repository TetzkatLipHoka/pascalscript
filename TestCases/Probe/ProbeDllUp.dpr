program ProbeDllUp;
{ script-declared DLL imports on Unicode Delphi }
{$APPTYPE CONSOLE}
uses
  SysUtils, uPSUtils, uPSCompiler, uPSRuntime, uPSC_dll, uPSR_dll;

procedure Check(b: Boolean; const msg: UnicodeString);
begin
  if b then WriteLn('PASS: ', msg) else begin WriteLn('FAIL: ', msg); ExitCode := 1; end;
end;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
  begin
    RegisterDll_Compiletime(Sender);
    Sender.AddDelphiFunction('procedure Check(b: Boolean; const msg: string)');
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'function MulDiv(a, b, c: Integer): Integer; external ''MulDiv@kernel32.dll stdcall'';'#13#10 +
    'begin'#13#10 +
    '  Check(MulDiv(10, 6, 3) = 20, ''MulDiv via DLL import'');'#13#10 +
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
    RegisterDLLRuntime(Exec);
    Exec.RegisterDelphiFunction(@Check, 'CHECK', cdRegister);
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
