program ProbeFS;
{$APPTYPE CONSOLE}
uses
  SysUtils, uPSUtils, uPSCompiler, uPSRuntime,
  uPSC_dateutils, uPSR_dateutils, uPSC_SysUtils, uPSR_SysUtils;

procedure Log(const msg: TbtString);
begin
  WriteLn(msg);
end;

var
  Mode: Integer;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
  begin
    Sender.AddDelphiFunction('procedure Log(const msg: string)');
    Result := True;
  end
  else if Name = 'SYSUTILS' then
  begin
    if Mode >= 1 then RegisterDateTimeLibrary_C(Sender);
    if Mode >= 2 then RegisterSysUtilsLibrary_C(Sender);
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'uses SysUtils;'#13#10 +
    'var fs: TFormatSettings;'#13#10 +
    'begin'#13#10 +
    '  fs.DecimalSeparator := '','';'#13#10 +
    '  fs.CurrencyDecimals := 2;'#13#10 +
    '  Log(''sep='' + fs.DecimalSeparator + '' dec='' + IntToStr(fs.CurrencyDecimals));'#13#10 +
    'end.';

procedure Run(aMode: Integer);
var
  Compiler: TPSPascalCompiler;
  Exec: TPSExec;
  Data: TbtAnsiString;
  i: Integer;
begin
  Mode := aMode;
  Write('Mode ', aMode, ': ');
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
    RegisterDateTimeLibrary_R(Exec);
    RegisterSysUtilsLibrary_R(Exec);
    Exec.RegisterDelphiFunction(@Log, 'LOG', cdRegister);
    if not Exec.LoadData(Data) then begin WriteLn('LE'); Exit; end;
    Exec.RunScript;
    if Exec.ExceptionCode <> erNoError then
      WriteLn('RE: ', TIFErrorToString(Exec.ExceptionCode, Exec.ExceptionString));
  finally
    Exec.Free;
  end;
end;

begin
  Run(1); // only dateutils' TFormatSettings
  Run(2); // dateutils + sysutils (duplicate registration)
end.
