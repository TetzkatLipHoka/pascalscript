program ProbeFS5;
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
    // bisect TFS: drop the dynarray
    Sender.AddTypeS('TA', 'record S: string; B1: Byte; B2: Byte; C1: Char; M: array[1..3] of string; C2: Char; end');
    // dynarray of record + char
    Sender.AddTypeS('TERA', 'record N: string; O: Integer; end');
    Sender.AddTypeS('TB', 'record C1: Char; E: array of TERA; C2: Char; end');
    // two static arrays
    Sender.AddTypeS('TC', 'record C1: Char; M1: array[1..3] of string; M2: array[1..3] of string; C2: Char; end');
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'var a: TA; b: TB; c: TC; o: Integer;'#13#10 +
    'begin'#13#10 +
    '  a.C1 := '','';  a.C2 := ''.'';'#13#10 +
    '  o := Ord(a.C1);'#13#10 +
    '  Log(''a: C1='' + a.C1 + '' C2='' + a.C2 + '' ordC1='' + IntToStr(o) + '' ordC2='' + IntToStr(Ord(a.C2)));'#13#10 +
    '  b.C1 := '','';  b.C2 := ''.'';'#13#10 +
    '  Log(''b: C1='' + b.C1 + '' C2='' + b.C2 + '' ordC1='' + IntToStr(Ord(b.C1)) + '' ordC2='' + IntToStr(Ord(b.C2)));'#13#10 +
    '  c.C1 := '','';  c.C2 := ''.'';'#13#10 +
    '  Log(''c: C1='' + c.C1 + '' C2='' + c.C2 + '' ordC1='' + IntToStr(Ord(c.C1)) + '' ordC2='' + IntToStr(Ord(c.C2)));'#13#10 +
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
