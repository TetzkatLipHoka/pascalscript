program TestMerge;

{$APPTYPE CONSOLE}

uses
  SysUtils,
  uPSUtils,
  uPSCompiler,
  uPSRuntime;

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
  else
    Result := False;
end;

const
  Script =
    'var'#13#10 +
    '  s: string;'#13#10 +
    '  b: Byte;'#13#10 +
    '  n, hits: Integer;'#13#10 +
    '  u: UInt64;'#13#10 +
    'begin'#13#10 +
    '  // StringOfChar (upstream DefProc 28)'#13#10 +
    '  s := StringOfChar(''x'', 5);'#13#10 +
    '  Check((Length(s) = 5) and (s[1] = ''x'') and (s[5] = ''x''), ''StringOfChar'');'#13#10 +
    // D7-D2009 have no true UInt64 (alias of Int64) - full-range check only on D2010+
    {$IF CompilerVersion >= 21}
    '  // UIntToStr (upstream DefProc 48)'#13#10 +
    '  u := 18446744073709551615;'#13#10 +
    '  Check(UIntToStr(u) = ''18446744073709551615'', ''UIntToStr(High(UInt64))'');'#13#10 +
    {$ELSE}
    '  u := 12345;'#13#10 +
    '  Check(UIntToStr(u) = ''12345'', ''UIntToStr (limited UInt64)'');'#13#10 +
    {$IFEND}
    '  // for-loop up to the counter type boundary must terminate (overflow guard)'#13#10 +
    '  hits := 0;'#13#10 +
    '  for b := 250 to 255 do hits := hits + 1;'#13#10 +
    '  Check(hits = 6, ''for-loop to High(Byte) terminates'');'#13#10 +
    '  Check(b = 255, ''counter stops at boundary'');'#13#10 +
    '  // empty range must skip the body entirely'#13#10 +
    '  hits := 0;'#13#10 +
    '  for n := 5 to 1 do hits := hits + 1;'#13#10 +
    '  Check(hits = 0, ''empty for-range skips body'');'#13#10 +
    '  // downto to Low(type)'#13#10 +
    '  hits := 0;'#13#10 +
    '  for b := 5 downto 0 do hits := hits + 1;'#13#10 +
    '  Check(hits = 6, ''downto to Low(Byte) terminates'');'#13#10 +
    '  // string index out of range -> catchable custom error (CMD_Err2 path)'#13#10 +
    '  s := ''ab'';'#13#10 +
    '  hits := 0;'#13#10 +
    '  try'#13#10 +
    '    n := Ord(s[5]);'#13#10 +
    '  except'#13#10 +
    '    hits := 1;'#13#10 +
    '  end;'#13#10 +
    '  Check(hits = 1, ''StrGet bounds error is catchable'');'#13#10 +
    '  // script StrToFloat is locale-independent (dot decimal, upstream PR299 helper)'#13#10 +
    '  Check(StrToFloat(''2.5'') = 2.5, ''StrToFloat dot-decimal'');'#13#10 +
    '  Check(StrToFloat(''-0.125'') = -0.125, ''StrToFloat negative'');'#13#10 +
    '  // ParamStr/raise still fine after merge'#13#10 +
    '  Check(Length(ParamStr(0)) > 0, ''ParamStr survives merge'');'#13#10 +
    '  try'#13#10 +
    '    raise Exception.Create(''m'');'#13#10 +
    '  except'#13#10 +
    '    Check(ExceptionParam = ''m'', ''raise survives merge'');'#13#10 +
    '  end;'#13#10 +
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
