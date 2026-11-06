program ProbeFS6;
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
    Sender.AddTypeS('TA', 'record S: string; B1: Byte; B2: Byte; C1: Char; M: array[1..3] of string; C2: Char; end');
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'var a: TA; c: Char;'#13#10 +
    'begin'#13#10 +
    '  a.S := ''str'';'#13#10 +
    '  a.B1 := 17;'#13#10 +
    '  a.B2 := 34;'#13#10 +
    '  a.C1 := '','';'#13#10 +
    '  a.M[1] := ''m1''; a.M[2] := ''m2''; a.M[3] := ''m3'';'#13#10 +
    '  a.C2 := ''.'';'#13#10 +
    '  Log(''S='' + a.S + '' B1='' + IntToStr(a.B1) + '' B2='' + IntToStr(a.B2));'#13#10 +
    '  Log(''C1ord='' + IntToStr(Ord(a.C1)) + '' C2ord='' + IntToStr(Ord(a.C2)));'#13#10 +
    '  Log(''M='' + a.M[1] + a.M[2] + a.M[3]);'#13#10 +
    '  c := a.C1;'#13#10 +
    '  Log(''viaCharVar='' + IntToStr(Ord(c)));'#13#10 +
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
