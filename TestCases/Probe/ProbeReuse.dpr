program ProbeReuse;
{$APPTYPE CONSOLE}
uses
  SysUtils, uPSUtils, uPSCompiler, uPSRuntime;

var
  Broken: Boolean;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
    Result := True
  else if Name = 'SYSUTILS' then
  begin
    if Broken then
      Sender.AddTypeS('TFormatSettings', 'CurrencyFormat: Byte; end;') // old bug: no ''record''
    else
      Sender.AddTypeS('TFormatSettings', 'record CurrencyFormat: Byte; end;');
    Result := True;
  end
  else
    Result := False;
end;

procedure TryCompile(Compiler: TPSPascalCompiler; const Title, Script: string);
var
  i: Integer;
begin
  Write(Title, ': ');
  try
    if Compiler.Compile(TbtString(Script)) then
      WriteLn('OK')
    else
    begin
      for i := 0 to Compiler.MsgCount - 1 do
        Write('[', string(Compiler.Msg[i].MessageToString), '] ');
      WriteLn;
    end;
  except
    on E: Exception do
      WriteLn('EXCEPTION ', E.ClassName, ': ', E.Message);
  end;
end;

var
  Compiler: TPSPascalCompiler;
begin
  Compiler := TPSPascalCompiler.Create;
  try
    Compiler.OnUses := ScriptOnUses;
    Broken := True;
    TryCompile(Compiler, 'C1 broken-uses ', 'uses SysUtils; begin end.');
    TryCompile(Compiler, 'C2 plain       ', 'begin end.');
    Broken := False;
    TryCompile(Compiler, 'C3 good-uses   ', 'uses SysUtils; var f: TFormatSettings; begin f.CurrencyFormat := 1; end.');
    Broken := True;
    TryCompile(Compiler, 'C4 broken again', 'uses SysUtils; begin end.');
    TryCompile(Compiler, 'C5 plain       ', 'begin end.');
  finally
    Compiler.Free;
  end;
end.
