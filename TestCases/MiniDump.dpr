program MiniDump;

{$APPTYPE CONSOLE}

uses
  SysUtils,
  uPSUtils,
  uPSCompiler,
  uPSDisassembly;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := Name = 'SYSTEM';
end;

var
  Compiler: TPSPascalCompiler;
  Data: TbtAnsiString;
  Dis: string;
  i: Integer;
begin
  Compiler := TPSPascalCompiler.Create;
  try
    Compiler.OnUses := ScriptOnUses;
    if not Compiler.Compile('var i: Integer; begin i := 1; end.') then
    begin
      for i := 0 to Compiler.MsgCount - 1 do
        WriteLn('ERR: ', Compiler.Msg[i].MessageToString);
      ExitCode := 2;
      Exit;
    end;
    Compiler.GetOutput(Data);
  finally
    Compiler.Free;
  end;
  WriteLn('len=', Length(Data));
  for i := 1 to Length(Data) do
  begin
    Write(IntToHex(Ord(Data[i]), 2), ' ');
    if (i mod 16) = 0 then WriteLn;
  end;
  WriteLn;
  if IFPS3DataToText(Data, Dis) then
    WriteLn(Dis)
  else
    WriteLn('DISASSEMBLY FAILED');
end.
