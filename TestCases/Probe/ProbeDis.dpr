program ProbeDis;
{$APPTYPE CONSOLE}
uses
  SysUtils, uPSUtils, uPSCompiler, uPSRuntime, uPSDisassembly;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
  begin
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
    '  a.C1 := '','';'#13#10 +
    '  c := '','';'#13#10 +
    'end.';

var
  Compiler: TPSPascalCompiler;
  Data: TbtAnsiString;
  Dis: string;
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
  if IFPS3DataToText(Data, Dis) then
    WriteLn(Dis)
  else
    WriteLn('disasm failed');
end.
