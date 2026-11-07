{ uPSDebugger: breakpoints' raw material, stepping, the tables, the names, debug data missing or damaged, host calls. }

var
  HD_E: TPSDebugExec = nil;
  HD_Log: string = '';
  HD_Queue: string = ''; { what the idle call does next, one letter each: S step into, O step over, R run, X stop, P stay paused once }
  HD_StepTo: Cardinal = 0;
  HD_Stack: TbtString = '';
  HD_Depth: Cardinal = 0;
  HD_PauseRow: Cardinal = 0;
  HD_StopRow: Cardinal = 0;
  HD_WatchRow: Cardinal = 0;
  HD_Lines: Integer = 0;
  HD_RunLines: Integer = 0;
  HD_Src: TbtString = '';
  HD_Data: TbtAnsiString = '';
  HD_Dbg: TbtString = '';

const
  { row numbers as below in comments }
  HD_Nested = 'var g: Integer;'#13#10 + { 1 }
    'procedure Q(a: Integer; const s: string);'#13#10 + { 2 }
    'var l: Integer;'#13#10 + { 3 }
    'begin'#13#10 + { 4 }
    '  l := a + 1;'#13#10 + { 5 }
    '  RI(l);'#13#10 + { 6 }
    'end;'#13#10 + { 7 }
    'procedure P;'#13#10 + { 8 }
    'begin'#13#10 + { 9 }
    '  Q(1, ''x'');'#13#10 + { 10 }
    '  Q(2, ''y'');'#13#10 + { 11 }
    'end;'#13#10 + { 12 }
    'begin'#13#10 + { 13 }
    '  g := 7;'#13#10 + { 14 }
    '  P;'#13#10 + { 15 }
    '  RI(g);'#13#10 + { 16 }
    'end.'; { 17 }

procedure HD_HStack;
begin
  HD_Stack := HD_E.GetCallStack(HD_Depth);
end;

procedure HD_HCall(const Name: string);
begin
  HD_E.RunProcPN([], TbtString(Name));
end;

procedure HD_HCallV(const Name: string);
var
  i: Integer;
  t: string;
begin
  { back from a routine it ran, a host sees its caller's names }
  HD_E.RunProcPN([], TbtString(Name));
  t := '';
  if HD_E.CurrentProcVars <> nil then
    for i := 0 to HD_E.CurrentProcVars.Count - 1 do
      t := t + string(HD_E.CurrentProcVars[i]) + ';';
  RN('vars=' + t);
end;

procedure HD_HPause;
begin
  HD_E.Pause;
end;

procedure HD_HStop;
begin
  HD_E.Stop;
end;

function HD_Uses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := Name = 'SYSTEM';
  if not Result then
    Exit;
  Sender.AddDelphiFunction('procedure RI(v: Int64)');
  Sender.AddDelphiFunction('procedure RS(const s: string)');
  Sender.AddDelphiFunction('procedure RN(const s: string)');
  Sender.AddDelphiFunction('procedure HStack');
  Sender.AddDelphiFunction('procedure HCall(const Name: string)');
  Sender.AddDelphiFunction('procedure HCallV(const Name: string)');
  Sender.AddDelphiFunction('procedure HPause');
  Sender.AddDelphiFunction('procedure HStop');
end;

procedure HD_Reg(E: TPSExec);
begin
  E.RegisterDelphiFunction(@RI, 'RI', cdRegister);
  E.RegisterDelphiFunction(@RS, 'RS', cdRegister);
  E.RegisterDelphiFunction(@RN, 'RN', cdRegister);
  E.RegisterDelphiFunction(@HD_HStack, 'HSTACK', cdRegister);
  E.RegisterDelphiFunction(@HD_HCall, 'HCALL', cdRegister);
  E.RegisterDelphiFunction(@HD_HCallV, 'HCALLV', cdRegister);
  E.RegisterDelphiFunction(@HD_HPause, 'HPAUSE', cdRegister);
  E.RegisterDelphiFunction(@HD_HStop, 'HSTOP', cdRegister);
end;

procedure HD_NameFile(Sender: TPSPascalCompiler; var Pos, Row, Col: Cardinal; var Name: TbtString);
begin
  Name := 'x.pas';
end;

function HD_Compile(const Src: TbtString; Named: Boolean): Boolean;
var
  C: TPSPascalCompiler;
begin
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := HD_Uses;
    if Named then
      C.OnTranslateLineInfo := HD_NameFile;
    Result := C.Compile(Src);
    if Result then
    begin
      C.GetOutput(HD_Data);
      C.GetDebugOutput(HD_Dbg);
    end
    else
      RN('#C:' + string(C.Msg[0].MessageToString));
  finally
    C.Free;
  end;
end;

{ a new executor for the source, with or without its debug data; the caller frees it }
function HD_New(const Src: TbtString; WithDebug: Boolean = True; Named: Boolean = False): TPSDebugExec;
begin
  Result := TPSDebugExec.Create;
  HD_E := Result;
  HD_Reg(Result);
  HD_Log := '';
  HD_Queue := '';
  HD_PauseRow := 0;
  HD_StopRow := 0;
  HD_WatchRow := 0;
  HD_Lines := 0;
  HD_RunLines := 0;
  if not HD_Compile(Src, Named) then
    raise Exception.Create('no compile');
  if not Result.LoadData(HD_Data) then
    raise Exception.Create('no load');
  if WithDebug then
    Result.LoadDebugData(HD_Dbg);
end;

function HD_Mode(E: TPSDebugExec): string;
begin
  case E.DebugMode of
    dmRun: Result := 'run';
    dmStepOver: Result := 'over';
    dmStepInto: Result := 'into';
    dmStepTo: Result := 'to';
  else
    Result := 'paused';
  end;
end;

function HD_Status(E: TPSExec): string;
begin
  case E.Status of
    isNotLoaded: Result := 'notloaded';
    isLoaded: Result := 'loaded';
    isRunning: Result := 'running';
  else
    Result := 'paused';
  end;
end;

procedure HD_Idle(Sender: TPSDebugExec);
var
  c: Char;
begin
  HD_Log := HD_Log + 'i';
  if HD_Queue = '' then
  begin
    Sender.Run;
    Exit;
  end;
  c := HD_Queue[1];
  Delete(HD_Queue, 1, 1);
  case c of
    'S': Sender.StepInto;
    'O': Sender.StepOver;
    'T': Sender.StepTo(HD_StepTo);
    'X': Sender.Stop;
    'P': ; { paused still: the idle call comes again }
  else
    Sender.Run;
  end;
end;

procedure HD_Line(Sender: TPSDebugExec; const Name: TbtString; Position, Row, Col: Cardinal);
begin
  Inc(HD_Lines);
  HD_Log := HD_Log + ' ' + IntToStr(Row);
  if (HD_PauseRow <> 0) and (Row = HD_PauseRow) then
    Sender.Pause;
  if (HD_StopRow <> 0) and (Row = HD_StopRow) then
    Sender.Stop;
end;

procedure HD_OnRun(Sender: TPSExec);
begin
  Inc(HD_RunLines);
end;

{ runs with a step plan: the first letter is applied before the run }
procedure HD_Plan(const Src: TbtString; const Plan: string);
var
  E: TPSDebugExec;
begin
  E := HD_New(Src);
  try
    E.OnSourceLine := HD_Line;
    E.OnIdleCall := HD_Idle;
    HD_Queue := Plan;
    if HD_Queue <> '' then
      HD_Idle(E);
    HD_Log := '';
    E.RunScript;
    RN(HD_Log);
    RN(HD_Status(E));
    RN(HD_Mode(E));
    if E.ExceptionCode <> erNoError then
      RN('#R:' + ErrName(E.ExceptionCode));
  finally
    E.Free;
  end;
end;

var
  HD_PlanSrc: TbtString;
  HD_PlanText: string;

procedure HD_PlanRun;
begin
  HD_Plan(HD_PlanSrc, HD_PlanText);
end;

procedure HDP(const Name: string; const Src: TbtString; const Plan, Want: string);
begin
  HD_PlanSrc := Src;
  HD_PlanText := Plan;
  P(Name, HD_PlanRun, Want);
end;

{ ---- the tables ---- }

function HD_Val(p: PIfVariant): string;
begin
  if p = nil then
    Result := 'nil'
  else
    Result := string(PSVariantToString(NewTPSVariantIFC(p, False), ''));
end;

procedure HD_NamesList(L: TIfStringList; const Title: string);
var
  i: Integer;
  s: string;
begin
  s := Title + '=';
  if L = nil then
    s := s + 'nil'
  else
    for i := 0 to L.Count - 1 do
      s := s + string(L[i]) + ';';
  RN(s);
end;

procedure HD_VarsAtRow(Sender: TPSDebugExec; const Name: TbtString; Position, Row, Col: Cardinal);
begin
  if Row <> HD_WatchRow then
    Exit;
  HD_NamesList(Sender.CurrentProcParams, 'params');
  HD_NamesList(Sender.CurrentProcVars, 'vars');
  RN('g0=' + HD_Val(Sender.GetGlobalVar(Cardinal(0))));
  RN('p0=' + HD_Val(Sender.GetProcParam(Cardinal(0))));
  RN('p1=' + HD_Val(Sender.GetProcParam(Cardinal(1))));
  RN('v0=' + HD_Val(Sender.GetProcVar(Cardinal(0))));
  RN('proc=' + string(Sender.ProcNames[Sender.GetCurrentProcNo]));
  RB(Sender.GetGlobalVar(Cardinal(99)) = nil);
  HD_WatchRow := 0;
end;

procedure HD_VarsByNumber;
var
  E: TPSDebugExec;
begin
  E := HD_New(HD_Nested);
  try
    E.OnSourceLine := HD_VarsAtRow;
    HD_WatchRow := 6;
    E.RunScript;
  finally
    E.Free;
  end;
end;

var
  HD_NG: AnsiString = 'g';
  HD_NP: AnsiString = 'a';
  HD_NL: AnsiString = 'l';

procedure HD_NameAtRow(Sender: TPSDebugExec; const Name: TbtString; Position, Row, Col: Cardinal);
begin
  if Row <> HD_WatchRow then
    Exit;
  RN('g=' + HD_Val(Sender.FindVariable(HD_NG)));
  RN('a=' + HD_Val(Sender.FindVariable(HD_NP)));
  RN('l=' + HD_Val(Sender.FindVariable(HD_NL)));
  RN('none=' + HD_Val(Sender.FindVariable('nosuch')));
  RN('Gg=' + HD_Val(Sender.GetGlobalVar(HD_NG)));
  RN('Pa=' + HD_Val(Sender.GetProcParam(HD_NP)));
  RN('Vl=' + HD_Val(Sender.GetProcVar(HD_NL)));
  RN('Gn=' + HD_Val(Sender.GetGlobalVar(AnsiString('nosuch'))));
  RN('Pn=' + HD_Val(Sender.GetProcParam(AnsiString('nosuch'))));
  RN('Vn=' + HD_Val(Sender.GetProcVar(AnsiString('nosuch'))));
  HD_WatchRow := 0;
end;

procedure HD_VarsByName;
var
  E: TPSDebugExec;
begin
  HD_NG := 'g';
  HD_NP := 'a';
  HD_NL := 'l';
  E := HD_New(HD_Nested);
  try
    E.OnSourceLine := HD_NameAtRow;
    HD_WatchRow := 6;
    E.RunScript;
  finally
    E.Free;
  end;
end;

procedure HD_VarsByUpperName;
var
  E: TPSDebugExec;
begin
  { names the script wrote in capitals are found, asked for in any case }
  HD_NG := 'gv';
  HD_NP := 'pa';
  HD_NL := 'LV';
  E := HD_New('var GV: Integer;'#13#10'procedure Q(PA: Integer);'#13#10'var LV: Integer;'#13#10'begin'#13#10'  LV := PA;'#13#10'  RI(LV);'#13#10'end;'#13#10'begin'#13#10'  GV := 3;'#13#10'  Q(4);'#13#10'end.');
  try
    E.OnSourceLine := HD_NameAtRow;
    HD_WatchRow := 6;
    E.RunScript;
  finally
    E.Free;
  end;
end;

procedure HD_NoDebugNames;
var
  E: TPSDebugExec;
begin
  { nothing to look a name up in }
  E := HD_New(HD_Nested, False);
  try
    RB(E.DebugDataLoaded);
    RI(E.ProcNames.Count);
    RI(E.GlobalVarNames.Count);
    RB(E.CurrentProcVars = nil);
    RB(E.CurrentProcParams = nil);
    RB(E.FindVariable('g') = nil);
    RB(E.GetGlobalVar(AnsiString('g')) = nil);
    RB(E.GetProcParam(AnsiString('a')) = nil);
    RB(E.GetProcVar(AnsiString('l')) = nil);
    RB(E.HasCodeAtRow(5));
    RI(E.TranslatePosition(0, 0));
  finally
    E.Free;
  end;
end;

procedure HD_NamesLoaded;
var
  E: TPSDebugExec;
begin
  E := HD_New(HD_Nested);
  try
    RB(E.DebugDataLoaded);
    HD_NamesList(E.ProcNames, 'procs');
    HD_NamesList(E.GlobalVarNames, 'globals');
    { nothing runs yet: no current routine }
    HD_NamesList(E.CurrentProcVars, 'vars');
    HD_NamesList(E.CurrentProcParams, 'params');
    RI(Integer(E.GetCurrentProcNo));
    RI(E.GetCurrentPosition);
    E.RunScript;
    { and after the run }
    HD_NamesList(E.CurrentProcVars, 'vars');
    RI(Integer(E.GetCurrentProcNo));
    E.Clear;
    RB(E.DebugDataLoaded);
    RI(E.ProcNames.Count);
    RI(E.GlobalVarNames.Count);
    RB(E.HasCodeAtRow(5));
  finally
    E.Free;
  end;
end;

procedure HD_HasCode;
var
  E: TPSDebugExec;
  r: Cardinal;
  s: string;
begin
  E := HD_New(HD_Nested);
  try
    s := '';
    for r := 0 to 18 do
      if E.HasCodeAtRow(r) then
        s := s + IntToStr(r) + ' ';
    RN(s);
    RB(E.HasCodeAtRow(5, ''));
    RB(E.HasCodeAtRow(5, 'x.pas'));
  finally
    E.Free;
  end;
  E := HD_New(HD_Nested, True, True);
  try
    RB(E.HasCodeAtRow(5, 'x.pas'));
    RB(E.HasCodeAtRow(5, 'y.pas'));
    RB(E.HasCodeAtRow(5));
    RB(E.HasCodeAtRow(1000, 'x.pas'));
  finally
    E.Free;
  end;
end;

procedure HD_LineNamed(Sender: TPSDebugExec; const Name: TbtString; Position, Row, Col: Cardinal);
begin
  HD_Log := HD_Log + ' ' + string(Name) + ':' + IntToStr(Row) + ':' + IntToStr(Col) + ':' + IntToStr(Position);
end;

procedure HD_SourceLineArgs;
var
  E: TPSDebugExec;
begin
  E := HD_New('begin'#13#10'  RI(1);'#13#10'  RI(2); RI(3);'#13#10'end.', True, True);
  try
    E.OnSourceLine := HD_LineNamed;
    E.RunScript;
    RN(HD_Log);
  finally
    E.Free;
  end;
end;

procedure HD_Translate;
var
  E: TPSDebugExec;
  Main, Pos, Row, Col, i, LastRow: Cardinal;
  Fn: TbtString;
  s: string;
  ok: Boolean;
begin
  E := HD_New(HD_Nested, True, True);
  try
    Main := E.GetProc('!MAIN');
    s := '';
    LastRow := 0;
    { each row once, in code order }
    for i := 0 to 200 do
    begin
      Pos := 0;
      Row := 0;
      Col := 0;
      Fn := '';
      if E.TranslatePositionEx(Main, i, Pos, Row, Col, Fn) and (Row <> LastRow) then
      begin
        s := s + string(Fn) + ':' + IntToStr(Row) + ':' + IntToStr(Col) + ':' + IntToStr(Pos) + ' ';
        LastRow := Row;
      end;
    end;
    RN(s);
    { far past the code: the last row; a position in the last line }
    RB(E.TranslatePositionEx(Main, 1000000, Pos, Row, Col, Fn));
    RI(Row);
    { the plain form }
    RB(E.TranslatePosition(Main, 1000000) = Pos);
    { a routine with no debug record, and one that is not there }
    ok := E.TranslatePositionEx(E.GetProc('RI'), 0, Pos, Row, Col, Fn);
    RB(ok);
    RB(E.TranslatePositionEx(99999, 0, Pos, Row, Col, Fn));
    RB(E.TranslatePositionEx(Cardinal(-1), 0, Pos, Row, Col, Fn));
    RI(E.TranslatePosition(99999, 0));
  finally
    E.Free;
  end;
end;

{ ---- the current place, the error's place ---- }

procedure HD_PlaceLine(Sender: TPSDebugExec; const Name: TbtString; Position, Row, Col: Cardinal);
begin
  if Row = HD_WatchRow then
  begin
    RB(Sender.GetCurrentPosition = Position);
    RN(string(Sender.ProcNames[Sender.GetCurrentProcNo]));
  end;
end;

procedure HD_CurrentPlace;
var
  E: TPSDebugExec;
begin
  E := HD_New(HD_Nested);
  try
    E.OnSourceLine := HD_PlaceLine;
    HD_WatchRow := 5;
    E.RunScript;
  finally
    E.Free;
  end;
end;

procedure HD_ErrorPlace;
var
  E: TPSDebugExec;
  Pos, Row, Col: Cardinal;
  Fn: TbtString;
begin
  E := HD_New('procedure Q;'#13#10'var a: array of Integer;'#13#10'begin'#13#10'  a[3] := 1;'#13#10'end;'#13#10'begin'#13#10'  Q;'#13#10'end.');
  try
    E.RunScript;
    RN(ErrName(E.ExceptionCode));
    RN(string(E.ProcNames[E.ExceptionProcNo]));
    RB(E.TranslatePositionEx(E.ExceptionProcNo, E.ExceptionPos, Pos, Row, Col, Fn));
    RI(Row);
    RI(Col);
  finally
    E.Free;
  end;
end;

{ ---- the call stack ---- }

procedure HD_StackRun(const Src: TbtString; WithDebug: Boolean);
var
  E: TPSDebugExec;
begin
  E := HD_New(Src, WithDebug);
  try
    HD_Stack := '';
    HD_Depth := 0;
    E.RunScript;
    RI(HD_Depth);
    RS(string(HD_Stack));
    if E.ExceptionCode <> erNoError then
      RN('#R:' + ErrName(E.ExceptionCode));
  finally
    E.Free;
  end;
end;

const
  HD_NestSrc = 'function Q(a: Integer; const s: string): Integer;'#13#10'begin'#13#10'  HStack;'#13#10'  Result := a;'#13#10'end;'#13#10 +
    'procedure P(b: Integer);'#13#10'var l: Integer;'#13#10'begin'#13#10'  l := Q(5, ''hi'');'#13#10'end;'#13#10'begin'#13#10'  P(15);'#13#10'end.';
  HD_CBSrc = 'procedure CB;'#13#10'begin'#13#10'  HStack;'#13#10'end;'#13#10'procedure P;'#13#10'begin'#13#10'  HCall(''CB'');'#13#10'end;'#13#10'begin'#13#10'  P;'#13#10'end.';

procedure HD_StackDebug;
begin
  HD_StackRun(HD_NestSrc, True);
end;

procedure HD_StackNoDebug;
begin
  HD_StackRun(HD_NestSrc, False);
end;

procedure HD_StackMain;
begin
  HD_StackRun('begin'#13#10'  HStack;'#13#10'end.', True);
end;

procedure HD_StackMainNoDebug;
begin
  HD_StackRun('begin'#13#10'  HStack;'#13#10'end.', False);
end;

procedure HD_StackCB;
begin
  HD_StackRun(HD_CBSrc, True);
end;

procedure HD_StackIdle;
var
  E: TPSDebugExec;
  n: Cardinal;
  s: TbtString;
begin
  { no routine current, before and after a run }
  E := HD_New('begin end.');
  try
    s := E.GetCallStack(n);
    RI(n);
    RS(string(s));
    E.RunScript;
    s := E.GetCallStack(n);
    RI(n);
    RS(string(s));
  finally
    E.Free;
  end;
end;

procedure HD_StackPartial;
var
  E: TPSDebugExec;
begin
  { names, but no routine's record: a caller has no parameters to show }
  E := HD_New(HD_NestSrc, False);
  try
    E.LoadDebugData(#0'n0'#1'n1'#1'n2'#1'n3'#1'n4'#1'n5'#1#0);
    HD_Stack := '';
    E.RunScript;
    RI(HD_Depth);
    RS(string(HD_Stack));
  finally
    E.Free;
  end;
end;

{ ---- the host's calls ---- }

procedure HD_PauseResume;
var
  E: TPSDebugExec;
begin
  { no idle call: the executor's own pause, the script goes on where it was }
  E := HD_New('begin'#13#10'  RI(1);'#13#10'  HPause;'#13#10'  RI(2);'#13#10'  RI(3);'#13#10'end.');
  try
    E.RunScript;
    RN(HD_Status(E));
    RN('|');
    E.RunScript;
    RN(HD_Status(E));
  finally
    E.Free;
  end;
end;

procedure HD_StepNoIdle;
var
  E: TPSDebugExec;
begin
  { a step with nobody to wait: the executor's own pause, resumed by RunScript }
  E := HD_New('begin'#13#10'  RI(1);'#13#10'  RI(2);'#13#10'end.');
  try
    E.OnSourceLine := HD_Line;
    E.StepInto;
    E.RunScript;
    RN(HD_Status(E));
    RN(HD_Mode(E));
    RN('|');
    E.StepInto;
    E.RunScript;
    RN(HD_Status(E));
    RN('|');
    E.RunScript;
    RN(HD_Status(E));
    RN(HD_Log);
  finally
    E.Free;
  end;
end;

procedure HD_VarsAfterCall;
var
  E: TPSDebugExec;
begin
  E := HD_New('procedure CB;'#13#10'var inner: Integer;'#13#10'begin'#13#10'  inner := 1;'#13#10'end;'#13#10'procedure P;'#13#10'var outer: Integer;'#13#10'begin'#13#10'  outer := 1;'#13#10'  HCallV(''CB'');'#13#10'end;'#13#10'begin'#13#10'  P;'#13#10'end.');
  try
    E.RunScript;
  finally
    E.Free;
  end;
end;

procedure HD_PauseThenStop;
var
  E: TPSDebugExec;
begin
  E := HD_New('begin'#13#10'  RI(1);'#13#10'  HPause;'#13#10'  RI(2);'#13#10'end.');
  try
    E.RunScript;
    RN(HD_Status(E));
    E.Stop;
    RN(HD_Status(E));
    RN(HD_Mode(E));
    { and a new run starts at the top }
    E.RunScript;
    RN(HD_Status(E));
  finally
    E.Free;
  end;
end;

procedure HD_PauseLineNoIdle;
var
  E: TPSDebugExec;
begin
  { a pause from the line hook with no idle call }
  E := HD_New('begin'#13#10'  RI(1);'#13#10'  RI(2);'#13#10'  RI(3);'#13#10'end.');
  try
    E.OnSourceLine := HD_Line;
    HD_PauseRow := 3;
    E.RunScript;
    RN(HD_Status(E));
    HD_PauseRow := 0;
    RN('|');
    E.RunScript;
    RN(HD_Status(E));
    RN(HD_Log);
  finally
    E.Free;
  end;
end;

procedure HD_PauseLineIdle;
var
  E: TPSDebugExec;
begin
  { with an idle call the wait is in it, and it says when to go on }
  E := HD_New('begin'#13#10'  RI(1);'#13#10'  RI(2);'#13#10'  RI(3);'#13#10'end.');
  try
    E.OnSourceLine := HD_Line;
    E.OnIdleCall := HD_Idle;
    HD_PauseRow := 3;
    HD_Queue := 'PP';
    E.RunScript;
    RN(HD_Log);
    RN(HD_Status(E));
  finally
    E.Free;
  end;
end;

procedure HD_StopInLine;
var
  E: TPSDebugExec;
begin
  E := HD_New('begin'#13#10'  RI(1);'#13#10'  RI(2);'#13#10'  RI(3);'#13#10'end.');
  try
    E.OnSourceLine := HD_Line;
    HD_StopRow := 3;
    E.RunScript;
    RN(HD_Log);
    RN(HD_Status(E));
    RN(HD_Mode(E));
    { and again from the top }
    HD_StopRow := 0;
    HD_Log := '';
    E.RunScript;
    RN(HD_Log);
  finally
    E.Free;
  end;
end;

procedure HD_DisabledRuns;
var
  E: TPSDebugExec;
begin
  E := HD_New('begin'#13#10'  RI(1);'#13#10'end.');
  try
    RB(E.DebugEnabled);
    E.DebugEnabled := False;
    RB(E.DebugEnabled);
    E.OnSourceLine := HD_Line;
    E.OnIdleCall := HD_Idle;
    E.StepInto;
    E.RunScript;
    RI(HD_Lines);
    RN(HD_Mode(E));
  finally
    E.Free;
  end;
end;

procedure HD_NoDataRuns;
var
  E: TPSDebugExec;
begin
  { no debug data: no line, no wait }
  E := HD_New('begin'#13#10'  RI(1);'#13#10'end.', False);
  try
    E.OnSourceLine := HD_Line;
    E.OnIdleCall := HD_Idle;
    E.StepInto;
    E.RunScript;
    RI(HD_Lines);
    RN(HD_Status(E));
  finally
    E.Free;
  end;
end;

procedure HD_RunLineStill;
var
  E: TPSDebugExec;
begin
  { OnRunLine runs with a debugger as without }
  E := HD_New('begin'#13#10'  RI(1);'#13#10'end.');
  try
    E.OnRunLine := HD_OnRun;
    E.RunScript;
    RB(HD_RunLines > 0);
  finally
    E.Free;
  end;
end;

procedure HD_ModeOfLoad;
var
  E: TPSDebugExec;
begin
  { a load, a run and a clear end a step mode }
  E := HD_New('begin end.');
  try
    RN(HD_Mode(E));
    E.StepInto;
    RN(HD_Mode(E));
    E.Run;
    RN(HD_Mode(E));
    E.StepOver;
    RN(HD_Mode(E));
    E.StepTo(5);
    RN(HD_Mode(E));
    E.LoadData(HD_Data);
    RN(HD_Mode(E));
    E.StepInto;
    E.LoadDebugData(HD_Dbg);
    RN(HD_Mode(E));
    E.StepInto;
    E.Stop;
    RN(HD_Mode(E));
    E.StepInto;
    E.Clear;
    RN(HD_Mode(E));
    RN(HD_Status(E));
  finally
    E.Free;
  end;
end;

procedure HD_RunAfterError;
var
  E: TPSDebugExec;
begin
  { a run that ended on an error is over: the next one starts at the top }
  E := HD_New('var a: array of Integer;'#13#10'begin'#13#10'  RI(1);'#13#10'  a[1] := 1;'#13#10'  RI(2);'#13#10'end.');
  try
    E.RunScript;
    RN(ErrName(E.ExceptionCode));
    RN('|');
    E.RunScript;
    RN(ErrName(E.ExceptionCode));
  finally
    E.Free;
  end;
end;

procedure HD_StatusAfterError;
var
  E: TPSDebugExec;
begin
  E := HD_New('var a: array of Integer;'#13#10'begin'#13#10'  a[1] := 1;'#13#10'end.');
  try
    E.RunScript;
    RN(HD_Status(E));
    E.Stop;
    RN(HD_Status(E));
    RN(ErrName(E.ExceptionCode));
  finally
    E.Free;
  end;
end;

procedure HD_LoadBad;
var
  E: TPSDebugExec;
begin
  { a refused load leaves no script and no debugger state; debug data for nothing is not taken }
  E := HD_New('begin end.');
  try
    E.StepInto;
    RB(E.LoadData('not bytecode'));
    RN(HD_Status(E));
    RN(HD_Mode(E));
    RI(E.LoadDebugData(HD_Dbg));
    RB(E.DebugDataLoaded);
  finally
    E.Free;
  end;
end;

procedure HD_LoadTwice;
var
  E: TPSDebugExec;
  a, b: Integer;
begin
  { the second load replaces the first: the names are not there twice }
  E := HD_New(HD_Nested, False);
  try
    a := E.LoadDebugData(HD_Dbg);
    b := E.LoadDebugData(HD_Dbg);
    RB(a = b);
    RB(a > 0);
    RI(E.GlobalVarNames.Count);
    { the empty data ends what was loaded }
    RI(E.LoadDebugData(''));
    RB(E.DebugDataLoaded);
    RI(E.GlobalVarNames.Count);
  finally
    E.Free;
  end;
end;

procedure HD_CustomExec;
var
  E: TPSCustomDebugExec;
  n: Cardinal;
begin
  { the base class alone, nothing loaded }
  E := TPSCustomDebugExec.Create;
  try
    RB(E.DebugDataLoaded);
    RI(E.LoadDebugData(''));
    RB(E.HasCodeAtRow(1));
    RB(E.CurrentProcVars = nil);
    RS(string(E.GetCallStack(n)));
    RI(n);
    E.Clear;
    RI(E.GlobalVarNames.Count);
  finally
    E.Free;
  end;
end;

{ ---- damaged debug data ---- }

{ the script runs and answers as before whatever the debug data holds }
function HD_RunWith(E: TPSDebugExec; const Dbg: TbtString): Boolean;
var
  n: Cardinal;
  Pos, Row, Col: Cardinal;
  Fn: TbtString;
  i: Integer;
begin
  GOut := '';
  E.LoadDebugData(Dbg);
  for i := 0 to 3 do
    E.TranslatePositionEx(Cardinal(i), 4, Pos, Row, Col, Fn);
  E.HasCodeAtRow(5);
  E.RunScript;
  E.GetCallStack(n);
  Result := (GOut = '2,3,7') and (E.ExceptionCode = erNoError);
end;

{ every length the data can be cut to }
procedure HD_CutEverywhere;
var
  E: TPSDebugExec;
  i, Bad: Integer;
  Full: TbtString;
begin
  E := HD_New(HD_Nested, False);
  try
    E.OnSourceLine := HD_Line;
    Full := HD_Dbg;
    Bad := 0;
    for i := 0 to Length(Full) do
    begin
      if not HD_RunWith(E, Copy(Full, 1, i)) then
        Inc(Bad);
    end;
    GOut := '';
    RI(Bad);
  finally
    E.Free;
  end;
end;

{ every character replaced by each value that means something there }
procedure HD_FlipEverywhere;
const
  Vals: array[0..4] of Integer = (0, 1, 2, 4, 255);
var
  E: TPSDebugExec;
  i, j, Bad: Integer;
  Full, Bent: TbtString;
begin
  E := HD_New(HD_Nested, False);
  try
    E.OnSourceLine := HD_Line;
    Full := HD_Dbg;
    Bad := 0;
    for i := 1 to Length(Full) do
      for j := Low(Vals) to High(Vals) do
      begin
        Bent := Full;
        Bent[i] := TbtChar(Vals[j]);
        if not HD_RunWith(E, Bent) then
          Inc(Bad);
      end;
    GOut := '';
    RI(Bad);
  finally
    E.Free;
  end;
end;

procedure HD_Crafted(const Dbg: TbtString);
var
  E: TPSDebugExec;
begin
  E := HD_New(HD_Nested, False);
  try
    RI(E.LoadDebugData(Dbg));
    RB(E.DebugDataLoaded);
    RI(E.ProcNames.Count);
    RI(E.GlobalVarNames.Count);
    GOut := '';
    RB(HD_RunWith(E, Dbg));
    GOut := '';
    RI(E.LoadDebugData(Dbg));
    RB(E.DebugDataLoaded);
    RI(E.ProcNames.Count);
    RI(E.GlobalVarNames.Count);
  finally
    E.Free;
  end;
end;

var
  HD_CraftText: TbtString;

procedure HD_CraftRun;
begin
  HD_Crafted(HD_CraftText);
end;

procedure HDC(const Name: string; const Dbg: TbtString; const Want: string);
begin
  HD_CraftText := Dbg;
  P(Name, HD_CraftRun, Want);
end;

procedure HD_NoLeak;
var
  i: Integer;
  a: Int64;
  E: TPSDebugExec;
begin
  a := 0;
  for i := 1 to 3 do
  begin
    if i = 3 then
      a := HeapBytes;
    E := HD_New(HD_Nested);
    try
      E.OnSourceLine := HD_Line;
      E.OnIdleCall := HD_Idle;
      HD_Queue := 'SSOR';
      E.StepInto;
      E.RunScript;
      E.LoadDebugData(Copy(HD_Dbg, 1, Length(HD_Dbg) div 2));
      E.RunScript;
      E.LoadDebugData(#0'a'#1#0#9);
      E.Clear;
    finally
      E.Free;
    end;
    GOut := '';
    HD_Log := '';
    HD_Queue := '';
  end;
  RI(HeapBytes - a);
end;

procedure HD_Tables;
var
  Rec: TbtString;
begin
  { stepping: the rows the line hook saw, i where the idle call waited }
  HDP('step: no plan', HD_Nested, '', '2,3,7, 14 15 10 5 6 7 11 5 6 7 12 16 17,loaded,run');
  HDP('step: into, from the start, all the way', HD_Nested, 'SSSSSSSSSSSSSSSSSSSSSSSSSSSS', '2,3,7, 14i 15i 10i 5i 6i 7i 11i 5i 6i 7i 12i 16i 17i,loaded,into');
  HDP('step: over in the main block', HD_Nested, 'SOOOOOO', '2,3,7, 14i 15i 10 5 6 7 11 5 6 7 12 16i 17i,loaded,over');
  HDP('step: into P, then over its calls', HD_Nested, 'SSSSOOOOO', '2,3,7, 14i 15i 10i 5i 6i 7i 11i 5 6 7 12i 16i 17,loaded,run');
  HDP('step: over out of a routine', HD_Nested, 'SSSSSSSSSOOOOO', '2,3,7, 14i 15i 10i 5i 6i 7i 11i 5i 6i 7i 12i 16i 17i,loaded,over');
  HDP('step: run after a step', HD_Nested, 'SSR', '2,3,7, 14i 15i 10 5 6 7 11 5 6 7 12 16 17,loaded,run');
  HDP('step: stop in the wait', HD_Nested, 'SSX', ' 14i 15i,loaded,run');
  HD_StepTo := 6;
  HDP('step: to row, into a routine', HD_Nested, 'ST', '2,3,7, 14i 15 10 5 6i 7 11 5 6 7 12 16 17,loaded,run');
  HD_StepTo := 16;
  HDP('step: to row, in the main block', HD_Nested, 'ST', '2,3,7, 14i 15 10 5 6 7 11 5 6 7 12 16i 17,loaded,run');
  HD_StepTo := 1000;
  HDP('step: to a row that never comes', HD_Nested, 'ST', '2,3,7, 14i 15 10 5 6 7 11 5 6 7 12 16 17,loaded,to');
  HDP('step: over a recursion', 'procedure R(n: Integer);'#13#10'begin'#13#10'  if n > 0 then'#13#10'    R(n - 1);'#13#10'  RI(n);'#13#10'end;'#13#10'begin'#13#10'  R(2);'#13#10'  RI(9);'#13#10'end.', 'SSSOOOOOOO', '0,1,2,9, 8i 3i 4i 3 4 3 5 6 5 6 5i 6i 9i 10i,loaded,over');
  HDP('step: over a host call into the script', 'procedure CB;'#13#10'begin'#13#10'  RI(1);'#13#10'  RI(2);'#13#10'end;'#13#10'begin'#13#10'  HCall(''CB'');'#13#10'  RI(3);'#13#10'end.', 'SOOO', '1,2,3, 7i 3 4 5 8i 9i,loaded,over');
  HDP('step: into a host call into the script', 'procedure CB;'#13#10'begin'#13#10'  RI(1);'#13#10'  RI(2);'#13#10'end;'#13#10'begin'#13#10'  HCall(''CB'');'#13#10'  RI(3);'#13#10'end.', 'SSSSSS', '1,2,3, 7i 3i 4i 5i 8i 9i,loaded,run');
  HDP('step: a stop from the script', 'begin'#13#10'  RI(1);'#13#10'  HStop;'#13#10'  RI(2);'#13#10'end.', 'S', '1, 2i 3,loaded,run');
  HDP('step: a runtime error ends the plan', 'var a: array of Integer;'#13#10'begin'#13#10'  RI(1);'#13#10'  a[1] := 1;'#13#10'  RI(2);'#13#10'end.', 'SSSSS', '1, 3i 4i,paused,into,#R:erCustomError');
  P('host: pause without an idle call, resume', HD_PauseResume, '1,paused,|,2,3,loaded');
  K('BUG: without an idle call a resumed RunLine reports the position it paused at again, and a step mode pauses there again, so stepping never leaves the line: uPSDebugger.pas:805');
  P('host: a step without an idle call', HD_StepNoIdle, 'paused,run,|,1,paused,|,2,loaded, 2 3 4');
  P('host: names back from a routine a host ran', HD_VarsAfterCall, 'vars=outer;');
  P('host: pause, then stop, then run', HD_PauseThenStop, '1,paused,loaded,run,1,paused');
  K('BUG: without an idle call a resumed RunLine reports the position it paused at again: uPSDebugger.pas:805');
  P('host: pause in the line hook, no idle call', HD_PauseLineNoIdle, '1,paused,|,2,3,loaded, 2 3 4 5');
  P('host: pause in the line hook, idle call decides', HD_PauseLineIdle, '1,2,3, 2 3iii 4 5,loaded');
  P('host: stop in the line hook', HD_StopInLine, '1, 2 3,loaded,run,1,2,3, 2 3 4 5');
  K('BUG: an uncaught runtime error leaves the status isPaused, so the next RunScript resumes behind the fault with the stack gone instead of starting over: uPSRuntime.pas:3408');
  P('host: the next run after an error', HD_RunAfterError, '1,erCustomError,|,1,erCustomError');
  K('BUG: an uncaught runtime error leaves the status isPaused, not isLoaded: uPSRuntime.pas:3408');
  P('host: the status after an error', HD_StatusAfterError, 'loaded,loaded,erCustomError');
  P('host: DebugEnabled False', HD_DisabledRuns, 'T,F,1,0,into');
  P('host: no debug data', HD_NoDataRuns, '1,0,loaded');
  P('host: OnRunLine still runs', HD_RunLineStill, '1,T');
  P('host: modes of load, run, stop, clear', HD_ModeOfLoad, 'run,into,run,over,to,run,run,run,run,notloaded');
  P('host: a refused load', HD_LoadBad, 'F,notloaded,run,0,F');
  P('host: debug data loaded twice', HD_LoadTwice, 'T,T,1,0,F,0');
  P('host: the base class alone', HD_CustomExec, 'F,0,F,T,(),1,0');
  { the tables }
  P('table: names loaded, before and after a run', HD_NamesLoaded, 'T,procs=;Q;RI;P;Master proc;,globals=g;,vars=nil,params=nil,-1,0,2,3,7,vars=nil,4,F,0,0,F');
  P('table: HasCodeAtRow', HD_HasCode, '5 6 7 10 11 12 14 15 16 17 ,T,F,T,F,T,F');
  P('table: the line hook''s arguments', HD_SourceLineArgs, '1,2,3, x.pas:2:3:9 x.pas:3:3:19 x.pas:3:10:26 x.pas:4:1:34');
  P('table: TranslatePosition', HD_Translate, 'x.pas:14:3:179 x.pas:15:3:190 x.pas:16:3:196 x.pas:17:1:204 ,T,17,T,F,F,F,0');
  P('table: variables by number', HD_VarsByNumber, 'params=a;s;,vars=l;,g0=7,p0=1,p1=''x'',v0=2,proc=Q,T,2,3,7');
  K('BUG: the debug names keep the script''s case but FindVariable, GetGlobalVar, GetProcParam and GetProcVar upper-case the name asked for and compare exactly, so only names written in capitals are found: uPSDebugger.pas:304,325,346');
  P('table: variables by name', HD_VarsByName, 'g=7,a=1,l=2,none=nil,Gg=7,Pa=1,Vl=2,Gn=nil,Pn=nil,Vn=nil,2,3,7');
  P('table: variables named in capitals', HD_VarsByUpperName, 'g=3,a=4,l=4,none=nil,Gg=3,Pa=4,Vl=4,Gn=nil,Pn=nil,Vn=nil,4');
  P('table: no debug data, nothing to find', HD_NoDebugNames, 'F,0,0,T,T,T,T,T,T,F,0');
  P('table: the current place', HD_CurrentPlace, 'T,Q,2,T,Q,3,7');
  P('table: the place of an error', HD_ErrorPlace, 'erCustomError,Q,T,4,3');
  { the call stack }
  P('stack: nested with parameters', HD_StackDebug, '3,Q(a: 5; s: ''hi'')\0D\0AP(b: 15)\0D\0A!MAIN()');
  P('stack: nested without debug data', HD_StackNoDebug, '3,()\0D\0A(???)\0D\0A!MAIN(???)');
  P('stack: main block', HD_StackMain, '1,!MAIN()');
  P('stack: main block without debug data', HD_StackMainNoDebug, '1,!MAIN()');
  P('stack: nothing running', HD_StackIdle, '1,(),1,Master proc()');
  P('stack: names but no routine''s records', HD_StackPartial, '3,n1()\0D\0An3(???)\0D\0A!MAIN(???)');
  P('stack: stops at a host call', HD_StackCB, '1,CB()');
  { damaged data }
  P('leak: nothing stays behind', HD_NoLeak, '0');
  P('damaged: cut at every length', HD_CutEverywhere, '0');
  P('damaged: every character bent', HD_FlipEverywhere, '0');
  { made by hand: tag, what it holds.  Compiled names: routines Q P !MAIN and the rest }
  HDC('crafted: nothing', '', '0,F,0,0');
  HDC('crafted: unknown record', #9, '0,F,0,0');
  K('BUG: LoadDebugData clears everything at a bad record and still answers with the count read before and DebugDataLoaded True: uPSDebugger.pas:574 and 580');
  HDC('crafted: unknown record behind good ones', #0'a'#1'b'#1#0#1'g'#1#0#9, '0,F,0,0');
  K('BUG: LoadDebugData clears everything at a bad record and still answers with the count read before and DebugDataLoaded True: uPSDebugger.pas:547 and 580');
  HDC('crafted: a position with no mark behind good ones', #0'a'#1'b'#1#0#4'abc'#0, '0,F,0,0');
  HDC('crafted: names, then the text ends', #0'a'#1'b', '1,T,1,0');
  HDC('crafted: names, no name at all', #0, '0,F,0,0');
  HDC('crafted: globals, then the text ends', #1'g'#1'h', '1,T,0,1');
  HDC('crafted: globals, no name at all', #1, '0,F,0,0');
  HDC('crafted: only a tag of params', #2, '0,F,0,0');
  HDC('crafted: only a tag of vars', #3, '0,F,0,0');
  HDC('crafted: only a tag of positions', #4, '0,F,0,0');
  HDC('crafted: positions, name cut', #4'abc', '0,F,0,0');
  HDC('crafted: positions, the name ends without its mark', #4'abc'#0, '0,F,0,0');
  Rec := PS_mi2s(0);
  HDC('crafted: params of routine 0', #2 + Rec + 'A'#1'B'#1#0, '3,T,0,0');
  HDC('crafted: params, then the text ends', #2 + Rec + 'A', '1,T,0,0');
  HDC('crafted: params, no names', #2 + Rec, '1,T,0,0');
  HDC('crafted: vars of routine 0', #3 + Rec + 'A'#1#0, '2,T,0,0');
  HDC('crafted: vars, then the text ends', #3 + Rec + 'A', '1,T,0,0');
  HDC('crafted: vars, no names', #3 + Rec, '1,T,0,0');
  HDC('crafted: params of 0, vars of 1', #2 + Rec + 'A'#1#0#3 + PS_mi2s(1) + 'B'#1#0, '4,T,0,0');
  HDC('crafted: a position of routine 0', #4'f'#1 + Rec + PS_mi2s(0) + PS_mi2s(0) + PS_mi2s(1) + PS_mi2s(1), '2,T,0,0');
  HDC('crafted: a position cut', #4'f'#1 + Rec + PS_mi2s(0), '1,T,0,0');
  HDC('crafted: a position, routine number cut', #4'f'#1, '0,F,0,0');
  HDC('crafted: params of routine -1', #2 + PS_mi2s(Cardinal(-1)) + 'A'#1#0, '0,F,0,0');
  HDC('crafted: vars of routine -1', #3 + PS_mi2s(Cardinal(-1)) + 'A'#1#0, '0,F,0,0');
  HDC('crafted: a position of routine -1', #4'f'#1 + PS_mi2s(Cardinal(-1)) + PS_mi2s(0) + PS_mi2s(0) + PS_mi2s(1) + PS_mi2s(1), '0,F,0,0');
  HDC('crafted: params of a routine that is not there', #2 + PS_mi2s(99999) + 'A'#1#0, '0,F,0,0');
  HDC('crafted: vars of a routine that is not there', #3 + PS_mi2s(99999) + 'A'#1#0, '0,F,0,0');
  HDC('crafted: a position of a routine that is not there', #4'f'#1 + PS_mi2s(99999) + PS_mi2s(0) + PS_mi2s(0) + PS_mi2s(1) + PS_mi2s(1), '0,F,0,0');
end;

procedure Sec_hostdebug;
begin
  Section('hostdebug');
  HD_Tables;
end;
