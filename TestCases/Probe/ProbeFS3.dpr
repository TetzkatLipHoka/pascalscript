program ProbeFS3;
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
    Sender.AddTypeS('TR1', 'record B1: Byte; B2: Byte; C: Char; end');
    Sender.AddTypeS('TR2', 'record S: string; B1: Byte; B2: Byte; C1: Char; C2: Char; C3: Char; end');
    Sender.AddTypeS('TR3', 'record C: Char; W: Word; B: Byte; S: string; end');
    Sender.AddTypeS('TERA', 'record N: string; O: Integer; end');
    Sender.AddTypeS('TR4', 'record E: array of TERA; T: Char; D: Char; W: Word; NB: Byte; NS: string; end');
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'var r1: TR1; r2: TR2; r3: TR3; r4: TR4;'#13#10 +
    'begin'#13#10 +
    '  r1.C := '','';  Log(''r1='' + r1.C);'#13#10 +
    '  r2.C1 := ''a''; r2.C2 := ''b''; r2.C3 := '','';'#13#10 +
    '  Log(''r2='' + r2.C1 + r2.C2 + r2.C3);'#13#10 +
    '  r3.C := '','';  r3.W := 7; Log(''r3='' + r3.C);'#13#10 +
    '  r4.T := ''.''; r4.D := '','';  r4.W := 50; r4.NB := 3; r4.NS := ''nn'';'#13#10 +
    '  Log(''r4='' + r4.T + r4.D + IntToStr(r4.W) + IntToStr(r4.NB) + r4.NS);'#13#10 +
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
