program TestComUp;

{$APPTYPE CONSOLE}

uses
  SysUtils,
  ActiveX,
  ComObj,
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

function CreateOle(const ClassName: UnicodeString): Variant;
begin
  Result := CreateOleObject(string(ClassName));
end;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
  begin
    Sender.AddDelphiFunction('procedure Check(b: Boolean; const msg: string)');
    Sender.AddDelphiFunction('function CreateOle(const ClassName: string): Variant');
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'var'#13#10 +
    '  d, d2, w: Variant;'#13#10 +
    '  hits: Integer;'#13#10 +
    'begin'#13#10 +
    '  d := CreateOle(''Scripting.Dictionary'');'#13#10 +
    '  // property put (variant path) while dictionary is empty'#13#10 +
    '  d.CompareMode := 1;'#13#10 +
    '  Check(d.CompareMode = 1, ''property put/get (CompareMode)'');'#13#10 +
    '  // method call with BSTR + variant args'#13#10 +
    '  d.Add(''k'', 5);'#13#10 +
    '  Check(d.Count = 1, ''method call + Count property'');'#13#10 +
    '  Check(d.Item(''k'') = 5, ''indexed Item get'');'#13#10 +
    '  Check(d.Exists(''k''), ''method with BSTR arg'');'#13#10 +
    '  // IDispatch value as ARGUMENT (new VT_DISPATCH path)'#13#10 +
    '  d2 := CreateOle(''Scripting.Dictionary'');'#13#10 +
    '  d2.Add(''x'', 42);'#13#10 +
    '  d.Add(''obj'', d2);'#13#10 +
    '  Check(d.Count = 2, ''IDispatch argument accepted'');'#13#10 +
    '  w := d.Item(''obj'');'#13#10 +
    '  Check(w.Item(''x'') = 42, ''IDispatch roundtrip through dictionary'');'#13#10 +
    '  // COM errors surface as catchable script errors with source+description'#13#10 +
    '  hits := 0;'#13#10 +
    '  try'#13#10 +
    '    d.Add(''k'', 1);'#13#10 + // duplicate key -> DISP_E_EXCEPTION
    '  except'#13#10 +
    '    hits := 1;'#13#10 +
    '  end;'#13#10 +
    '  Check(hits = 1, ''COM exception is catchable'');'#13#10 +
    'end.';

var
  Compiler: TPSPascalCompiler;
  Exec: TPSExec;
  Data: TbtString;
  i: Integer;
begin
  CoInitialize(nil);
  try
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
      Exec.RegisterDelphiFunction(@CreateOle, 'CREATEOLE', cdRegister);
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
  finally
    CoUninitialize;
  end;
end.
