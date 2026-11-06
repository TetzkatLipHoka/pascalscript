program TestDll;

{$APPTYPE CONSOLE}

uses
  SysUtils,
  uPSUtils,
  uPSCompiler,
  uPSRuntime,
  uPSC_dll,
  uPSR_dll;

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
    RegisterDll_Compiletime(Sender);
    Sender.AddDelphiFunction('procedure Check(b: Boolean; const msg: string)');
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'function GetTickCount: Cardinal; external ''GetTickCount@kernel32.dll stdcall'';'#13#10 +
    'function MulDiv(a, b, c: Integer): Integer; external ''MulDiv@kernel32.dll stdcall'';'#13#10 +
    'function lstrlenA(p: PAnsiChar): Integer; external ''lstrlenA@kernel32.dll stdcall'';'#13#10 +
    'function lstrlenW(p: PWideChar): Integer; external ''lstrlenW@kernel32.dll stdcall'';'#13#10 +
    'function lstrcmpW(a, b: PWideChar): Integer; external ''lstrcmpW@kernel32.dll stdcall'';'#13#10 +
    'function GetCurrentProcessId: Cardinal; external ''GetCurrentProcessId@kernel32.dll stdcall delayload'';'#13#10 +
    'var'#13#10 +
    '  t1: Cardinal;'#13#10 +
    '  pa: PAnsiChar;'#13#10 +
    '  pw: PWideChar;'#13#10 +
    'begin'#13#10 +
    '  t1 := GetTickCount;'#13#10 +
    '  Check(t1 <> 0, ''dll: GetTickCount returns'');'#13#10 +
    '  Check(MulDiv(10, 20, 4) = 50, ''dll: MulDiv int params'');'#13#10 +
    '  pa := ''hallo'';'#13#10 +
    '  Check(lstrlenA(pa) = 5, ''dll: lstrlenA(PAnsiChar)'');'#13#10 +
    '  pw := ''hallo welt'';'#13#10 +
    '  Check(lstrlenW(pw) = 10, ''dll: lstrlenW(PWideChar)'');'#13#10 +
    '  Check(lstrcmpW(''abc'', ''abc'') = 0, ''dll: lstrcmpW equal'');'#13#10 +
    '  Check(lstrcmpW(''abc'', ''abd'') < 0, ''dll: lstrcmpW ordering'');'#13#10 +
    '  Check(GetCurrentProcessId <> 0, ''dll: delayload proc'');'#13#10 +
    '  UnloadDll(''kernel32.dll'');'#13#10 +
    '  Check(GetTickCount >= t1, ''dll: reload after UnloadDll'');'#13#10 +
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
    RegisterDLLRuntime(Exec);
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
