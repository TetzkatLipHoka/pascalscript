program TestPChar;

{$APPTYPE CONSOLE}

uses
  SysUtils,
  uPSUtils,
  uPSCompiler,
  uPSRuntime;

type
  TPRec = packed record
    A: PAnsiChar;
    W: PWideChar;
  end;

var
  GBufW: array[0..15] of WideChar;
  GBufA: array[0..15] of AnsiChar;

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

procedure PrimeBufs;
begin
  FillChar(GBufW, SizeOf(GBufW), 0);
  FillChar(GBufA, SizeOf(GBufA), 0);
  GBufW[0] := 'h'; GBufW[1] := 'o'; GBufW[2] := 's'; GBufW[3] := 't';
  GBufA[0] := 'h'; GBufA[1] := 'o'; GBufA[2] := 's'; GBufA[3] := 't';
end;

procedure TrashBufs;
var
  i: Integer;
begin
  for i := 0 to 14 do
  begin
    GBufW[i] := 'X';
    GBufA[i] := 'X';
  end;
  GBufW[15] := #0;
  GBufA[15] := #0;
end;

function GetPW: PWideChar;
begin
  Result := @GBufW;
end;

function GetPA: PAnsiChar;
begin
  Result := @GBufA;
end;

procedure SetPW(var p: PWideChar);
begin
  p := @GBufW;
end;

procedure SetPA(var p: PAnsiChar);
begin
  p := @GBufA;
end;

procedure FillPRec(var r: TPRec);
begin
  r.A := @GBufA;
  r.W := @GBufW;
end;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
  begin
    Sender.AddTypeS('TPRec', 'record A: PAnsiChar; W: PWideChar; end;');
    Sender.AddDelphiFunction('procedure Check(b: Boolean; const msg: string)');
    Sender.AddDelphiFunction('procedure PrimeBufs');
    Sender.AddDelphiFunction('procedure TrashBufs');
    Sender.AddDelphiFunction('function GetPW: PWideChar');
    Sender.AddDelphiFunction('function GetPA: PAnsiChar');
    Sender.AddDelphiFunction('procedure SetPW(var p: PWideChar)');
    Sender.AddDelphiFunction('procedure SetPA(var p: PAnsiChar)');
    Sender.AddDelphiFunction('procedure FillPRec(var r: TPRec)');
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'var'#13#10 +
    '  p1, p2: PWideChar;'#13#10 +
    '  a1, a2: PAnsiChar;'#13#10 +
    '  s: string;'#13#10 +
    '  ans: AnsiString;'#13#10 +
    '  ws2: WideString;'#13#10 +
    '  r, r2: TPRec;'#13#10 +
    '  i: Integer;'#13#10 +
    'begin'#13#10 +
    // 1) aliasing: two variables of the same P-Char type
    '  p1 := ''aaa'';'#13#10 +
    '  p2 := ''bbb'';'#13#10 +
    '  Check((p1 = ''aaa'') and (p2 = ''bbb''), ''PWideChar aliasing survives'');'#13#10 +
    '  a1 := ''xxx'';'#13#10 +
    '  a2 := ''yyy'';'#13#10 +
    '  Check((a1 = ''xxx'') and (a2 = ''yyy''), ''PAnsiChar aliasing survives'');'#13#10 +
    // 2) self-assignment and cross-assignment
    '  p1 := p1;'#13#10 +
    '  Check(p1 = ''aaa'', ''self assignment'');'#13#10 +
    '  p1 := p2;'#13#10 +
    '  p2 := ''ccc'';'#13#10 +
    '  Check((p1 = ''bbb'') and (p2 = ''ccc''), ''cross assignment independent'');'#13#10 +
    // 3) external results are copied (the host buffer is destroyed afterwards)
    '  PrimeBufs;'#13#10 +
    '  p1 := GetPW;'#13#10 +
    '  a1 := GetPA;'#13#10 +
    '  TrashBufs;'#13#10 +
    '  Check(p1 = ''host'', ''extern PWideChar result owned copy'');'#13#10 +
    '  Check(a1 = ''host'', ''extern PAnsiChar result owned copy'');'#13#10 +
    // 4) var parameter: the host writes a foreign pointer -> re-owning copies it
    '  PrimeBufs;'#13#10 +
    '  SetPW(p2);'#13#10 +
    '  SetPA(a2);'#13#10 +
    '  TrashBufs;'#13#10 +
    '  Check(p2 = ''host'', ''var-param PWideChar re-owned'');'#13#10 +
    '  Check(a2 = ''host'', ''var-param PAnsiChar re-owned'');'#13#10 +
    // 5) record fields via a var parameter
    '  PrimeBufs;'#13#10 +
    '  FillPRec(r);'#13#10 +
    '  TrashBufs;'#13#10 +
    '  ans := r.A;'#13#10 +
    '  ws2 := r.W;'#13#10 +
    '  Check((ans = ''host'') and (ws2 = ''host''), ''record P-Char fields re-owned'');'#13#10 +
    // 6) a record copy shares safely (managed copy)
    '  r2 := r;'#13#10 +
    '  r.A := ''neu'';'#13#10 +
    '  ans := r2.A;'#13#10 +
    '  Check(ans = ''host'', ''record copy keeps own P-Char'');'#13#10 +
    // 7) concatenation and comparison on P-Char slots
    '  s := p2 + ''!'';'#13#10 +
    '  Check(s = ''host!'', ''PWideChar concat'');'#13#10 +
    // 8) stress: many assignments (leaks, AVs)
    '  for i := 1 to 20000 do'#13#10 +
    '  begin'#13#10 +
    '    p1 := ''stress'';'#13#10 +
    '    a1 := ''stress'';'#13#10 +
    '  end;'#13#10 +
    '  Check((p1 = ''stress'') and (a1 = ''stress''), ''assignment stress'');'#13#10 +
    'end.';

function AllocatedBytes: NativeUInt;
{$IF CompilerVersion >= 18}
var
  st: TMemoryManagerState;
  i: Integer;
begin
  GetMemoryManagerState(st);
  Result := st.TotalAllocatedMediumBlockSize + st.TotalAllocatedLargeBlockSize;
  for i := 0 to High(st.SmallBlockTypeStates) do
    Result := Result + NativeUInt(st.SmallBlockTypeStates[i].UseableBlockSize) *
      st.SmallBlockTypeStates[i].AllocatedBlockCount;
end;
{$ELSE}
begin // Delphi 7: no TMemoryManagerState
  Result := GetHeapStatus.TotalAllocated;
end;
{$IFEND}

function RunOnce(Quiet: Boolean): Boolean;
var
  Compiler: TPSPascalCompiler;
  Exec: TPSExec;
  Data: TbtAnsiString;
  i: Integer;
  OldExit: Integer;
begin
  Result := False;
  OldExit := ExitCode;
  Compiler := TPSPascalCompiler.Create;
  try
    Compiler.OnUses := ScriptOnUses;
    if not Compiler.Compile(Script) then
    begin
      for i := 0 to Compiler.MsgCount - 1 do
        WriteLn('COMPILE ERROR: ', Compiler.Msg[i].MessageToString);
      Exit;
    end;
    Compiler.GetOutput(Data);
  finally
    Compiler.Free;
  end;

  Exec := TPSExec.Create;
  try
    Exec.RegisterDelphiFunction(@Check, 'CHECK', cdRegister);
    Exec.RegisterDelphiFunction(@PrimeBufs, 'PRIMEBUFS', cdRegister);
    Exec.RegisterDelphiFunction(@TrashBufs, 'TRASHBUFS', cdRegister);
    Exec.RegisterDelphiFunction(@GetPW, 'GETPW', cdRegister);
    Exec.RegisterDelphiFunction(@GetPA, 'GETPA', cdRegister);
    Exec.RegisterDelphiFunction(@SetPW, 'SETPW', cdRegister);
    Exec.RegisterDelphiFunction(@SetPA, 'SETPA', cdRegister);
    Exec.RegisterDelphiFunction(@FillPRec, 'FILLPREC', cdRegister);
    if not Exec.LoadData(Data) then
    begin
      WriteLn('LOAD ERROR: ', TIFErrorToString(Exec.ExceptionCode, Exec.ExceptionString));
      Exit;
    end;
    Exec.RunScript;
    if Exec.ExceptionCode <> erNoError then
    begin
      WriteLn('RUNTIME ERROR: ', TIFErrorToString(Exec.ExceptionCode, Exec.ExceptionString));
      Exit;
    end;
  finally
    Exec.Free;
  end;
  if Quiet then
    ExitCode := OldExit; // checks of the warm-up do not count twice
  Result := True;
end;

var
  Before, After: NativeUInt;
begin
  // warm-up (fills the caches of the RTL and PS), then the leak measurement over a full cycle
  if not RunOnce(False) then
  begin
    if ExitCode = 0 then ExitCode := 2;
    Exit;
  end;
  Before := AllocatedBytes;
  if not RunOnce(True) then
  begin
    if ExitCode = 0 then ExitCode := 2;
    Exit;
  end;
  After := AllocatedBytes;
  if After > Before + 16384 then
  begin
    WriteLn('FAIL: memory leak, delta = ', After - Before, ' bytes');
    ExitCode := 1;
  end
  else
    WriteLn('PASS: no leak (delta = ', Int64(After) - Int64(Before), ' bytes)');
  WriteLn('done.');
end.
