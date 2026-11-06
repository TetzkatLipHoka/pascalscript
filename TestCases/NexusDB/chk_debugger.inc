{ uPSDebugger, uPSDisassembly (a094458) }

{ a loaded debug executor: compiled, debug information loaded }
function LoadDebug(E: TPSDebugExec; const Src: string; WithDebug: Boolean = True): Boolean;
var
  C: TPSPascalCompiler;
  Data: TPSData;
  Dbg: TbtString;
begin
  Result := False;
  GExec := E;
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUsesHost;
    if not C.Compile(TbtString(Q(Src))) then
    begin
      SkipBug('compile: ' + Esc(FirstMsg(C)));
      Exit;
    end;
    C.GetOutput(Data);
    C.GetDebugOutput(Dbg);
  finally
    C.Free;
  end;
  GImp := TPSRuntimeClassImporter.Create;
  RegHostRT(E, GImp);
  RegisterClassLibraryRuntime(E, GImp);
  if not E.LoadData(Data) then
  begin
    SkipBug('load: ' + Esc(string(TIFErrorToString(E.ExceptionCode, E.ExceptionString))));
    Exit;
  end;
  if WithDebug then E.LoadDebugData(Dbg);
  E.DebugEnabled := True;
  Result := True;
end;

var
  GStopAtRow: Cardinal;
  GLineLog: string;

procedure LineStops(Sender: TPSDebugExec; const Name: TbtString; Position, Row, Col: Cardinal);
begin
  GLineLog := GLineLog + IntToStr(Row) + ' ';
  if Row = GStopAtRow then Sender.Stop;
end;

procedure ChkPauseNoIdle;
var
  E: TPSDebugExec;
begin
  { a094458 "The debug executor ... took Pause for the debugger's wait at the next line ... a host's Pause was ignored and the script ran on" }
  GCompHook := CH_Pause;
  GExecHook := EH_Pause;
  GPauseOnce := True;
  E := TPSDebugExec.Create;
  try
    if not LoadDebug(E, 'begin|PauseOnce;|RI(1);|end.') then Exit;
    E.RunScript;
    Want((E.Status = isPaused) and (GOut = ''), 'ran on: status ' + IntToStr(Ord(E.Status)) + ', output "' + GOut + '"');
  finally
    E.Free;
  end;
end;

procedure ChkStepNoIdle;
var
  E: TPSDebugExec;
begin
  { a094458 "The debug executor's wait at a line ... needs an idle call; with none it ran on and left the debugger paused for good" }
  E := TPSDebugExec.Create;
  try
    if not LoadDebug(E, 'begin|RI(1);|RI(2);|end.') then Exit;
    E.StepInto;
    E.RunScript;
    Want(E.DebugMode <> dmPaused, 'debugger left paused, output "' + GOut + '"');
    if GVerdict <> vBug then
      Want((E.Status = isPaused) and (GOut = ''), 'ran on: output "' + GOut + '"');
  finally
    E.Free;
  end;
end;

procedure ChkHookStop;
var
  E: TPSDebugExec;
begin
  { a094458 "No source line after a line hook stopped the script" + 42ab35c "No instruction runs after a line hook stopped the script" }
  E := TPSDebugExec.Create;
  try
    if not LoadDebug(E, 'begin|RI(1);|RI(2);|RI(3);|end.') then Exit;
    GStopAtRow := 3;
    E.OnSourceLine := LineStops;
    E.RunScript;
    if GOut <> '1' then
      SkipBug('output "' + GOut + '" after Stop at row 3')
    else
      Want(Pos(' 4 ', ' ' + GLineLog) = 0, 'lines reported: ' + GLineLog);
  finally
    E.Free;
  end;
end;

var
  GVarCount: Integer = -1;

procedure LineSeesVars(Sender: TPSDebugExec; const Name: TbtString; Position, Row, Col: Cardinal);
begin
  if Row = 2 then
    if Sender.CurrentProcVars <> nil then
      GVarCount := Sender.CurrentProcVars.Count
    else
      GVarCount := -2;
end;

procedure ChkHookSeesVars;
var
  E: TPSDebugExec;
begin
  { a094458 "The line hook sees the current routine's variables" }
  E := TPSDebugExec.Create;
  try
    if not LoadDebug(E, 'procedure P; var L: Integer; begin|L := 1;|end;|begin|P;|end.') then Exit;
    E.OnSourceLine := LineSeesVars;
    E.RunScript;
    Want(GVarCount >= 1, 'CurrentProcVars at the first line of P: ' + IntToStr(GVarCount));
  finally
    E.Free;
  end;
end;

procedure ChkNoDebugInfo;
var
  E: TPSDebugExec;
  Vars: TIfStringList;
  Cnt: Cardinal;
begin
  { a094458 "No routine's debug record is current without debug information" + "The debug record is the current routine's whenever it is read" }
  E := TPSDebugExec.Create;
  try
    if not LoadDebug(E, 'begin RI(1); end.', False) then Exit;
    E.RunScript;
    Vars := E.CurrentProcVars;
    Want(Vars = nil, 'variables without debug information');
    E.GetCallStack(Cnt);
  finally
    E.Free;
  end;
end;

var
  GCallStack: TbtString;
  GCallDepth: Cardinal;

procedure H_Stack;
begin
  GCallStack := TPSDebugExec(GExec).GetCallStack(GCallDepth);
end;

procedure CH_Stack(C: TPSPascalCompiler);
begin
  C.AddDelphiFunction('procedure HStack');
end;

procedure EH_Stack(E: TPSExec; I: TPSRuntimeClassImporter);
begin
  E.RegisterDelphiFunction(@H_Stack, 'HSTACK', cdRegister);
end;

procedure ChkCallStackMain;
var
  E: TPSDebugExec;
begin
  { a094458 "GetCallStack ends at a stack base without a return address and names the main block" }
  GCompHook := CH_Stack;
  GExecHook := EH_Stack;
  E := TPSDebugExec.Create;
  try
    if not LoadDebug(E, 'begin|HStack;|end.') then Exit;
    E.RunScript;
    Want(Pos(TbtString('MAIN'), UpperCase(string(GCallStack))) > 0,
      Format('depth %d, stack "%s"', [GCallDepth, Esc(string(GCallStack))]));
  finally
    E.Free;
  end;
end;

procedure ChkCallStackEntry;
var
  E: TPSDebugExec;
begin
  { same line: a routine the host runs has no script caller below it }
  GCompHook := CH_Stack;
  GExecHook := EH_Stack;
  E := TPSDebugExec.Create;
  try
    if not LoadDebug(E, 'procedure P(a: Integer);|begin|HStack;|end;|begin|end.') then Exit;
    E.RunProcPN([1], 'P');
    Want((GCallDepth >= 1) and (Pos(TbtString('P'), GCallStack) > 0),
      Format('depth %d, stack "%s"', [GCallDepth, Esc(string(GCallStack))]));
  finally
    E.Free;
  end;
end;

procedure ChkCallStackNested;
var
  E: TPSDebugExec;
begin
  { same line: the walk over script callers still works }
  GCompHook := CH_Stack;
  GExecHook := EH_Stack;
  E := TPSDebugExec.Create;
  try
    if not LoadDebug(E, 'procedure Q;|begin|HStack;|end;|procedure P;|var L: Integer;|begin|L := 1;|Q;|end;|begin|P;|end.') then Exit;
    E.RunScript;
    Want((GCallDepth >= 2) and (Pos(TbtString('Q'), GCallStack) > 0) and (Pos(TbtString('P'), GCallStack) > 0),
      Format('depth %d, stack "%s"', [GCallDepth, Esc(string(GCallStack))]));
  finally
    E.Free;
  end;
end;

{ the fastest of three runs, in counter ticks }
procedure RunCounted(Lines: Integer; var Ticks: Int64);
var
  E: TPSDebugExec;
  S: TStringBuilder;
  i, run: Integer;
  t0, t1: Int64;
begin
  Ticks := High(Int64);
  S := TStringBuilder.Create;
  try
    S.Append('var x: Integer; begin ');
    for i := 1 to Lines do S.Append('x := 1;'#13#10);
    S.Append('end.');
    E := TPSDebugExec.Create;
    try
      if not LoadDebug(E, S.ToString) then Exit;
      for run := 1 to 3 do
      begin
        QueryPerformanceCounter(t0);
        E.RunScript;
        QueryPerformanceCounter(t1);
        if t1 - t0 < Ticks then Ticks := t1 - t0;
      end;
    finally
      E.Free;
    end;
  finally
    S.Free;
  end;
end;

procedure ChkDebugLookupCost;
var
  m1, m2: Int64;
begin
  { a094458 "The debug executor looked up the current instruction's source position by scanning the routine's whole position table before every instruction" }
  RunCounted(5000, m1);
  RunCounted(40000, m2);
  { eight times the statements: about 8 when the cost per instruction is flat, 64 with the scan }
  Want(m2 <= m1 * 24, Format('5000 statements %d ticks, 40000 statements %d ticks', [m1, m2]));
end;

procedure TableDebugger;
begin
  Area('D', 'a094458');
  P('Pause without an idle call pauses', ChkPauseNoIdle);
  P('StepInto without an idle call pauses', ChkStepNoIdle);
  P('Stop in the line hook: no further line', ChkHookStop);
  P('line hook sees the current routine''s variables', ChkHookSeesVars);
  P('no debug record without debug information', ChkNoDebugInfo);
  P('GetCallStack names the main block', ChkCallStackMain);
  P('GetCallStack of a routine the host runs', ChkCallStackEntry);
  P('GetCallStack walks script callers', ChkCallStackNested);
  P('debug lookup does not scan per instruction', ChkDebugLookupCost);
end;
