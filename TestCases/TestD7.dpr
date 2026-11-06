program TestD7;

{$APPTYPE CONSOLE}

uses
  SysUtils,
  uPSUtils,
  uPSCompiler,
  uPSRuntime,
  uPSC_dateutils,
  uPSR_dateutils,
  uPSC_SysUtils,
  uPSR_SysUtils;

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

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
  begin
    Sender.AddDelphiFunction('procedure Check(b: Boolean; const msg: string)');
    Result := True;
  end
  else if Name = 'SYSUTILS' then
  begin
    RegisterDateTimeLibrary_C(Sender); // TDate/TDateTime (needed by TEraInfo on XE7+)
    RegisterSysUtilsLibrary_C(Sender); // includes TFormatSettings
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'uses SysUtils;'#13#10 +
    'var'#13#10 +
    '  fs: TFormatSettings;'#13#10 +
    '  s: string;'#13#10 +
    '  a: AnsiString;'#13#10 +
    '  b: Byte;'#13#10 +
    '  n, hits: Integer;'#13#10 +
    'begin'#13#10 +
    '  // TFormatSettings usable as record'#13#10 +
    '  fs.DecimalSeparator := '','';'#13#10 +
    '  fs.CurrencyDecimals := 2;'#13#10 +
    '  Check((fs.DecimalSeparator = '','') and (fs.CurrencyDecimals = 2), ''TFormatSettings fields'');'#13#10 +
    '  // NativeInt sizing indirectly: IntToStr roundtrip'#13#10 +
    '  Check(IntToStr(12345) = ''12345'', ''SysUtils.IntToStr'');'#13#10 +
    '  Check(UpperCase(''abc'') = ''ABC'', ''SysUtils.UpperCase'');'#13#10 +
    '  // core builtins'#13#10 +
    '  s := StringOfChar(''x'', 5);'#13#10 +
    '  Check(Length(s) = 5, ''StringOfChar'');'#13#10 +
    '  Check(Length(ParamStr(0)) > 0, ''ParamStr(0)'');'#13#10 +
    '  Check(ParamCount >= 0, ''ParamCount'');'#13#10 +
    '  a := ''Hello'';'#13#10 +
    '  Check(Length(a) = 5, ''AnsiString'');'#13#10 +
    '  // for-loop boundary'#13#10 +
    '  hits := 0;'#13#10 +
    '  for b := 250 to 255 do hits := hits + 1;'#13#10 +
    '  Check(hits = 6, ''for to High(Byte) terminates'');'#13#10 +
    '  hits := 0;'#13#10 +
    '  for n := 5 to 1 do hits := hits + 1;'#13#10 +
    '  Check(hits = 0, ''empty range skips'');'#13#10 +
    '  // raise statement'#13#10 +
    '  hits := 0;'#13#10 +
    '  try'#13#10 +
    '    raise Exception.Create(''boom'');'#13#10 +
    '  except'#13#10 +
    '    hits := 1;'#13#10 +
    '    Check(ExceptionParam = ''boom'', ''raise Exception.Create'');'#13#10 +
    '  end;'#13#10 +
    '  Check(hits = 1, ''exception caught'');'#13#10 +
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
    WriteLn('done. SizeOf(NativeInt)=', SizeOf(NativeInt), ' SizeOf(NativeUInt)=', SizeOf(NativeUInt));
  finally
    Exec.Free;
  end;
end.
