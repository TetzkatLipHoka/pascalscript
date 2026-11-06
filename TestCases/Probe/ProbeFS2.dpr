program ProbeFS2;
{$APPTYPE CONSOLE}
uses
  SysUtils, uPSUtils, uPSCompiler, uPSRuntime;

procedure Log(const msg: TbtString);
begin
  WriteLn(msg);
end;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
  begin
    Sender.AddDelphiFunction('procedure Log(const msg: string)');
    Sender.AddTypeS('TR1', 'record C: Char; end');
    Sender.AddTypeS('TR2', 'record S: string; C: Char; end');
    Sender.AddTypeS('TR3', 'record A: array[1..3] of string; C: Char; end');
    Sender.AddTypeS('TR4', 'record D: array of Integer; C: Char; end');
    Sender.AddTypeS('TR5', 'record A: array[0..2] of string; C: Char; end');
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'var r1: TR1; r2: TR2; r3: TR3; r4: TR4; r5: TR5;'#13#10 +
    'begin'#13#10 +
    '  r1.C := '','';  Log(''r1='' + r1.C);'#13#10 +
    '  r2.C := '','';  Log(''r2='' + r2.C);'#13#10 +
    '  r3.C := '','';  Log(''r3='' + r3.C);'#13#10 +
    '  r4.C := '','';  Log(''r4='' + r4.C);'#13#10 +
    '  r5.C := '','';  Log(''r5='' + r5.C);'#13#10 +
    '  r3.A[1] := ''x'';  Log(''r3A='' + r3.A[1]);'#13#10 +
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
      for i := 0 to Compiler.MsgCount - 1 do
        WriteLn('CE: ', Compiler.Msg[i].MessageToString);
      Exit;
    end;
    Compiler.GetOutput(Data);
  finally
    Compiler.Free;
  end;
  Exec := TPSExec.Create;
  try
    Exec.RegisterDelphiFunction(@Log, 'LOG', cdRegister);
    if not Exec.LoadData(Data) then begin WriteLn('LE'); Exit; end;
    Exec.RunScript;
    if Exec.ExceptionCode <> erNoError then
      WriteLn('RE: ', TIFErrorToString(Exec.ExceptionCode, Exec.ExceptionString));
  finally
    Exec.Free;
  end;
end.
