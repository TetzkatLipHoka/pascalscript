program TestSysUtils;

{$APPTYPE CONSOLE}

uses
  SysUtils,
  uPSUtils,
  uPSCompiler,
  uPSRuntime,
  uPSC_SysUtils,
  uPSR_SysUtils,
  uPSC_dateutils,
  uPSR_dateutils;

procedure Check(b: Boolean; const msg: TbtString);
begin
  if b then
    WriteLn('PASS: ', msg)
  else
  begin
    WriteLn('FAIL: ', msg);
    ExitCode := 1;
  end;
end;

const
  DigitSet: TSysCharSet = ['0'..'9'];

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
  begin
    Sender.AddDelphiFunction('procedure Check(b: Boolean; const msg: string)');
    Result := True;
  end
  else if Name = 'SYSUTILS' then
  begin
    RegisterDateTimeLibrary_C(Sender);
    RegisterSysUtilsLibrary_C(Sender);
    Sender.AddConstantN('DIGITS', 'TSysCharSet').SetSet(DigitSet);
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'uses SysUtils;'#13#10 +
    'type'#13#10 +
    '  TDay = (Mo, Di, Mi, Don, Fr, Sa, So);'#13#10 +
    '  TDays = set of TDay;'#13#10 +
    '  TByteSet = set of Byte;'#13#10 +
    'var'#13#10 +
    '  cs: TSysCharSet;'#13#10 +
    '  ac: AnsiChar;'#13#10 +
    '  days: TDays;'#13#10 +
    '  bs: TByteSet;'#13#10 +
    'begin'#13#10 +
    '  cs := [''0''..''9''];'#13#10 +
    '  ac := ''7'';'#13#10 +
    '  Check(ac in cs, ''SysUtils TSysCharSet membership'');'#13#10 +
    '  Check(not (''x'' in cs), ''SysUtils TSysCharSet non-membership'');'#13#10 +
    '  Check((''0'' in cs) and (''9'' in cs) and not (''/'' in cs) and not ('':'' in cs), ''range bounds inclusive'');'#13#10 +
    '  cs := [''a''..''c'', ''x'', ''z''];'#13#10 +
    '  Check((''b'' in cs) and (''x'' in cs) and (''z'' in cs) and not (''d'' in cs) and not (''y'' in cs), ''range mixed with single elements'');'#13#10 +
    '  cs := [''9''..''0''];'#13#10 +
    '  Check(not (''5'' in cs), ''inverted range is empty'');'#13#10 +
    '  days := [Di..Fr];'#13#10 +
    '  Check((Mi in days) and (Fr in days) and not (Mo in days) and not (Sa in days), ''enum range'');'#13#10 +
    '  bs := [10..12, 200];'#13#10 +
    '  Check((11 in bs) and (200 in bs) and not (13 in bs), ''byte range'');'#13#10 +
    '  Check(''5'' in DIGITS, ''const-fold: char in host set const'');'#13#10 +
    '  Check(not (''x'' in DIGITS), ''const-fold: negative membership'');'#13#10 +
    '  Check(AnsiChar(65) + AnsiChar(66) = ''AB'', ''const-fold: AnsiChar concat'');'#13#10 +
    '  Check(AnsiChar(75) = ''K'', ''const-fold: AnsiChar equal'');'#13#10 +
    '  Check(AnsiChar(75) + ''X!'' = ''KX!'', ''const-fold: AnsiChar + string'');'#13#10 +
    '  Check(AnsiChar(66) > AnsiChar(65), ''const-fold: AnsiChar compare'');'#13#10 +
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
        WriteLn('COMPILE ERROR: ', Compiler.Msg[i].MessageToString);
      ExitCode := 2;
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
    Exec.RegisterDelphiFunction(@Check, 'CHECK', cdRegister);
    if not Exec.LoadData(Data) then
    begin
      WriteLn('LOAD ERROR: ', TIFErrorToString(Exec.ExceptionCode, Exec.ExceptionString));
      ExitCode := 3;
      Exit;
    end;
    Exec.RunScript;
    if Exec.ExceptionCode <> erNoError then
    begin
      WriteLn('RUNTIME ERROR: ', TIFErrorToString(Exec.ExceptionCode, Exec.ExceptionString));
      ExitCode := 4;
      Exit;
    end;
    WriteLn('done.');
  finally
    Exec.Free;
  end;
end.
