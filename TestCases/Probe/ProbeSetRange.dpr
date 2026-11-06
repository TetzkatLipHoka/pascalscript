program ProbeSetRange;
{ set literals with constant ranges: ['0'..'9'], [1..5, 250..255], enums }
{$APPTYPE CONSOLE}
uses
  SysUtils, uPSUtils, uPSCompiler, uPSRuntime;

procedure Check(b: Boolean; const msg: UnicodeString);
begin
  if b then WriteLn('PASS: ', msg) else begin WriteLn('FAIL: ', msg); ExitCode := 1; end;
end;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Sender.AddDelphiFunction('procedure Check(b: Boolean; const msg: string)');
  Sender.AddTypeS('TFruit', '(frApple, frBanana, frCherry, frDate)');
  Result := True;
end;

const
  Script =
    'var c: Char; b: Byte; f: TFruit;'#13#10 +
    'begin'#13#10 +
    '  c := ''7'';'#13#10 +
    '  Check(c in [''0''..''9''], ''char in char range'');'#13#10 +
    '  c := ''x'';'#13#10 +
    '  Check(not (c in [''0''..''9'']), ''char outside range'');'#13#10 +
    '  Check(c in [''a''..''f'', ''x''..''z''], ''multiple ranges'');'#13#10 +
    '  Check(c in [''q'', ''u''..''z''], ''mixed single + range'');'#13#10 +
    '  b := 252;'#13#10 +
    '  Check(b in [1..5, 250..255], ''byte ranges up to 255'');'#13#10 +
    '  b := 100;'#13#10 +
    '  Check(not (b in [1..5, 250..255]), ''byte outside ranges'');'#13#10 +
    '  f := frCherry;'#13#10 +
    '  Check(f in [frBanana..frDate], ''enum range'');'#13#10 +
    '  Check(not (frApple in [frBanana..frDate]), ''enum outside range'');'#13#10 +
    '  Check(not (c in [''z''..''a'']), ''inverted range is empty'');'#13#10 +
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
