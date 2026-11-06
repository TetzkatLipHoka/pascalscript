program ProbeFS4;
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
    Sender.AddTypeS('TERA', 'record EraName: string; EraOffset: Integer; end');
    // exact dateutils TFormatSettings shape
    Sender.AddTypeS('TFS', 'record CurrencyString: string; CurrencyFormat: Byte; CurrencyDecimals: Byte; DateSeparator: Char; TimeSeparator: Char; ListSeparator: Char; ShortDateFormat: string; LongDateFormat: string; TimeAMString: string; TimePMString: string; ' +
      'ShortTimeFormat: string; LongTimeFormat: string; ShortMonthNames: array[1..12] of string; LongMonthNames: array[1..12] of string; ShortDayNames: array[1..7] of string; LongDayNames: array[1..7] of string; EraInfo: array of TERA; ' +
      'ThousandSeparator: Char; DecimalSeparator: Char; TwoDigitYearCenturyWindow: Word; NegCurrFormat: Byte; NormalizedLocaleName: string; end');
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'var fs: TFS;'#13#10 +
    'begin'#13#10 +
    '  fs.DateSeparator := ''/'';'#13#10 +
    '  fs.TimeSeparator := '':'';'#13#10 +
    '  fs.ListSeparator := '';'';'#13#10 +
    '  fs.ThousandSeparator := ''.'';'#13#10 +
    '  fs.DecimalSeparator := '','';'#13#10 +
    '  fs.TwoDigitYearCenturyWindow := 50;'#13#10 +
    '  fs.NegCurrFormat := 3;'#13#10 +
    '  fs.CurrencyString := ''EUR'';'#13#10 +
    '  fs.ShortMonthNames[1] := ''Jan'';'#13#10 +
    '  fs.LongDayNames[7] := ''Sonntag'';'#13#10 +
    '  Log(''date='' + fs.DateSeparator + '' time='' + fs.TimeSeparator + '' list='' + fs.ListSeparator);'#13#10 +
    '  Log(''thou='' + fs.ThousandSeparator + '' dec='' + fs.DecimalSeparator);'#13#10 +
    '  Log(''win='' + IntToStr(fs.TwoDigitYearCenturyWindow) + '' neg='' + IntToStr(fs.NegCurrFormat));'#13#10 +
    '  Log(''cur='' + fs.CurrencyString + '' jan='' + fs.ShortMonthNames[1] + '' so='' + fs.LongDayNames[7]);'#13#10 +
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
