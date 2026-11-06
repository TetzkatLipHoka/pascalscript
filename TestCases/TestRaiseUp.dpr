program TestRaiseUp;

{$APPTYPE CONSOLE}

uses
  SysUtils,
  uPSUtils,
  uPSCompiler,
  uPSRuntime;

procedure Check(b: Boolean; const msg: UnicodeString);
begin
  if b then
    WriteLn('PASS: ', msg)
  else
  begin
    WriteLn('FAIL: ', msg);
    ExitCode := 1;
  end;
end;

procedure CheckStr(const a, b, msg: UnicodeString);
begin
  if a = b then
    WriteLn('PASS: ', msg)
  else
  begin
    WriteLn('FAIL: ', msg, ' -> "', a, '" <> "', b, '"');
    ExitCode := 1;
  end;
end;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
  begin
    Sender.AddDelphiFunction('procedure Check(b: Boolean; const msg: string)');
    Sender.AddDelphiFunction('procedure CheckStr(const a, b, msg: string)');
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'var'#13#10 +
    '  Hits: string;'#13#10 +
    'procedure Inner;'#13#10 +
    'begin'#13#10 +
    '  raise Exception.Create(''from inner '' + IntToStr(42));'#13#10 +
    'end;'#13#10 +
    'begin'#13#10 +
    '  // ParamCount/ParamStr'#13#10 +
    '  Check(ParamCount >= 0, ''ParamCount >= 0'');'#13#10 +
    '  Check(Length(ParamStr(0)) > 0, ''ParamStr(0) non-empty'');'#13#10 +
    '  CheckStr(ParamStr(1), ''alpha'', ''ParamStr(1)'');'#13#10 +
    '  CheckStr(ParamStr(2), ''beta 2'', ''ParamStr(2)'');'#13#10 +
    '  CheckStr(ParamStr(99), '''', ''ParamStr out of range empty'');'#13#10 +
    '  // raise <class>.Create(expr)'#13#10 +
    '  Hits := '''';'#13#10 +
    '  try'#13#10 +
    '    raise Exception.Create(''boom'');'#13#10 +
    '    Hits := Hits + ''X'';'#13#10 +
    '  except'#13#10 +
    '    Hits := Hits + ''1'';'#13#10 +
    '    Check(ExceptionType = erCustomError, ''ExceptionType = erCustomError'');'#13#10 +
    '    CheckStr(ExceptionParam, ''boom'', ''ExceptionParam = boom'');'#13#10 +
    '  end;'#13#10 +
    '  // message may be any string expression, class name is free'#13#10 +
    '  try'#13#10 +
    '    Inner;'#13#10 +
    '  except'#13#10 +
    '    Hits := Hits + ''2'';'#13#10 +
    '    CheckStr(ExceptionParam, ''from inner 42'', ''expression message'');'#13#10 +
    '  end;'#13#10 +
    '  // bare raise inside except re-raises to the outer handler'#13#10 +
    '  try'#13#10 +
    '    try'#13#10 +
    '      raise EMyError.Create(''re'');'#13#10 +
    '    except'#13#10 +
    '      Hits := Hits + ''3'';'#13#10 +
    '      raise;'#13#10 +
    '    end;'#13#10 +
    '    Hits := Hits + ''Y'';'#13#10 +
    '  except'#13#10 +
    '    Hits := Hits + ''4'';'#13#10 +
    '    CheckStr(ExceptionParam, ''re'', ''re-raised message survives'');'#13#10 +
    '  end;'#13#10 +
    '  // raise as one-liner in if/then'#13#10 +
    '  try'#13#10 +
    '    if Hits <> '''' then raise Exception.Create(''oneliner'');'#13#10 +
    '  except'#13#10 +
    '    Hits := Hits + ''5'';'#13#10 +
    '  end;'#13#10 +
    '  CheckStr(Hits, ''12345'', ''control flow order'');'#13#10 +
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
    Exec.RegisterDelphiFunction(@CheckStr, 'CHECKSTR', cdRegister);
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
    // host-side cross-check of ParamStr(0)
    CheckStr(UnicodeString(ParamStr(1)), 'alpha', 'host sees same params');
    WriteLn('done.');
  finally
    Exec.Free;
  end;
end.
