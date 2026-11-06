{ uPSComponent, uPSComponentExt (8b5a0b2) }

type
  TEv = class(TObject)
  public
    Missing: Boolean;
    procedure OnComp(Sender: TPSScript);
    procedure OnExecImp(Sender: TObject; se: TPSExec; x: TPSRuntimeClassImporter);
    procedure OnBreak(Sender: TObject; const FileName: TbtString; Position, Row, Col: Cardinal);
  end;

procedure H_Missing;
begin
end;

var
  GPS: TPSScript;
  GCompileResult: string;

procedure H_CompileNow;
begin
  try
    if GPS.Compile then GCompileResult := 'compiled' else GCompileResult := 'refused';
  except
    on E: EAccessViolation do raise;
    on E: Exception do GCompileResult := 'raised';
  end;
end;

procedure TEv.OnComp(Sender: TPSScript);
begin
  Sender.Comp.AddDelphiFunction('procedure RI(v: Integer)');
  Sender.Comp.AddDelphiFunction('procedure CompileNow');
  if Missing then
    Sender.Comp.AddDelphiFunction('procedure NotAtRunTime');
end;

procedure TEv.OnExecImp(Sender: TObject; se: TPSExec; x: TPSRuntimeClassImporter);
begin
  se.RegisterDelphiFunction(@H_RI, 'RI', cdRegister);
  se.RegisterDelphiFunction(@H_CompileNow, 'COMPILENOW', cdRegister);
end;

procedure TEv.OnBreak(Sender: TObject; const FileName: TbtString; Position, Row, Col: Cardinal);
begin
  TPSScriptDebugger(Sender).Stop;
end;

function NewPS(Ev: TEv; const Src: string): TPSScript;
begin
  Result := TPSScript.Create(nil);
  Result.OnCompile := Ev.OnComp;
  Result.OnExecImport := Ev.OnExecImp;
  Result.Script.Text := Q(Src);
end;

procedure ChkSuppressExecute;
var
  Ev: TEv;
  S: TPSScript;
begin
  { 8b5a0b2 "With SuppressLoadData, Execute and ExecuteFunction load the compiled script themselves and ignored a failed load -- Execute went on to run, which cleared the load's error, and answered False with no error" }
  Ev := TEv.Create;
  Ev.Missing := True;
  S := NewPS(Ev, 'begin NotAtRunTime; end.');
  try
    S.SuppressLoadData := True;
    { only the preprocessor's branch of Compile looks at SuppressLoadData, on every tree }
    S.UsePreProcessor := True;
    S.MainFileName := 'main';
    if not S.Compile then
    begin
      SkipBug('compile refused');
      Exit;
    end;
    if S.Execute then
      SkipBug('Execute answered True')
    else
      Want(S.ExecErrorCode <> erNoError, 'False with no error');
  finally
    S.Free;
    Ev.Free;
  end;
end;

procedure ChkSuppressFunction;
var
  Ev: TEv;
  S: TPSScript;
begin
  { same line: "ExecuteFunction raised Unknown procedure" -> "and ExecuteFunction raises it" }
  Ev := TEv.Create;
  Ev.Missing := True;
  S := NewPS(Ev, 'procedure Fn; begin end; begin NotAtRunTime; end.');
  try
    S.SuppressLoadData := True;
    S.UsePreProcessor := True;
    S.MainFileName := 'main';
    if not S.Compile then
    begin
      SkipBug('compile refused');
      Exit;
    end;
    try
      S.ExecuteFunction([], 'FN');
      SkipBug('nothing raised');
    except
      on E: EAccessViolation do SkipBug(Esc(E.Message));
      on E: Exception do Want(Pos('Unknown proc', E.Message) = 0, Esc(E.Message));
    end;
  finally
    S.Free;
    Ev.Free;
  end;
end;

procedure ChkSuppressSetCompiled;
var
  Ev: TEv;
  A, B: TPSScript;
  D: TPSData;
begin
  { 8b5a0b2 "With SuppressLoadData a script SetCompiled loaded is run" + "With SuppressLoadData and nothing compiled to load, a script SetCompiled had loaded no longer ran" }
  Ev := TEv.Create;
  A := NewPS(Ev, 'begin RI(1); end.');
  B := NewPS(Ev, 'begin RI(2); end.');
  try
    if not A.Compile then
    begin
      SkipBug('compile refused');
      Exit;
    end;
    A.GetCompiled(D);
    B.SuppressLoadData := True;
    B.UsePreProcessor := True;
    B.MainFileName := 'main';
    if not B.Compile then
    begin
      SkipBug('compile refused');
      Exit;
    end;
    B.SetCompiled(D);
    GOut := '';
    GEmitted := False;
    Want(B.Execute and (GOut = '1'), 'output "' + GOut + '", error ' + Esc(string(B.ExecErrorToString)));
  finally
    A.Free;
    B.Free;
    Ev.Free;
  end;
end;

procedure ChkRefusedPreprocess;
var
  Ev: TEv;
  S: TPSScript;
  D: TPSData;
begin
  { 8b5a0b2 "After a compilation whose preprocessing was refused, the component kept the previous compilation's messages and compiled output" }
  Ev := TEv.Create;
  S := NewPS(Ev, 'begin RI(1); end.');
  try
    S.UsePreProcessor := True;
    S.MainFileName := 'main';
    if not S.Compile then
    begin
      SkipBug('compile refused');
      Exit;
    end;
    S.Script.Text := '{$IFDEF X';
    try
      if S.Compile then
      begin
        SkipBug('compiled');
        Exit;
      end;
    except
      on E: EAccessViolation do raise;
      on E: Exception do ;
    end;
    D := '';
    try
      S.GetCompiled(D);
    except
      D := '';
    end;
    Want(D = '', 'GetCompiled returned the previous script');
  finally
    S.Free;
    Ev.Free;
  end;
end;

procedure ChkScriptSelfAssign;
var
  Ev: TEv;
  S: TPSScript;
begin
  { 8b5a0b2 "Assigning a list to itself emptied it" }
  Ev := TEv.Create;
  S := NewPS(Ev, 'begin end.');
  try
    S.Script := S.Script;
    Want(S.Script.Count = 1, 'the script text is gone');
  finally
    S.Free;
    Ev.Free;
  end;
end;

procedure ChkPluginsAssign;
var
  A, B: TPSScript;
begin
  { 8b5a0b2 "assigning TPSScript.Plugins took the other collection" }
  A := TPSScript.Create(nil);
  B := TPSScript.Create(nil);
  try
    A.Plugins := B.Plugins;
    Want(A.Plugins <> B.Plugins, 'A holds B''s collection');
  finally
    if A.Plugins <> B.Plugins then
    begin
      A.Free;
      B.Free;
    end;
  end;
end;

procedure ChkVarContentsIdle;
var
  D: TPSScriptDebugger;
begin
  { 8b5a0b2 "GetVarContents with no current routine" }
  D := TPSScriptDebugger.Create(nil);
  try
    D.Script.Text := 'var x: Integer; begin x := 1; end.';
    D.GetVarContents('x');
    Ok;
  finally
    D.Free;
  end;
end;

procedure ChkVarValueDotted;
var
  Ev: TEv;
  D: TPSScriptDebugger;
begin
  { 8b5a0b2 "GetVarValue of a dotted name is nil" }
  Ev := TEv.Create;
  D := TPSScriptDebugger.Create(nil);
  try
    D.OnCompile := Ev.OnComp;
    D.OnExecImport := Ev.OnExecImp;
    D.Script.Text := 'type TR = record N: Integer; end; var x: TR; begin x.N := 1; end.';
    if not D.Compile then
    begin
      SkipBug('compile refused');
      Exit;
    end;
    Want(D.GetVarValue('x.N') = nil, 'answered for a dotted name');
  finally
    D.Free;
    Ev.Free;
  end;
end;

procedure ChkStopAtBreakpoint;
var
  Ev: TEv;
  D: TPSScriptDebugger;
begin
  { 8b5a0b2 "A Stop at a breakpoint ends the run" }
  Ev := TEv.Create;
  D := TPSScriptDebugger.Create(nil);
  try
    D.OnCompile := Ev.OnComp;
    D.OnExecImport := Ev.OnExecImp;
    D.OnBreakpoint := Ev.OnBreak;
    D.MainFileName := 'main';
    D.Script.Text := Q('begin|RI(1);|RI(2);|RI(3);|end.');
    if not D.Compile then
    begin
      SkipBug('compile refused');
      Exit;
    end;
    D.SetBreakPoint('main', 3);
    GOut := '';
    GEmitted := False;
    D.Execute;
    Want(GOut = '1', 'output "' + GOut + '"');
  finally
    D.Free;
    Ev.Free;
  end;
end;

procedure ChkTranslatePositionPos;
var
  Ev: TEv;
  S: TPSScript;
  P0, P1: Cardinal;
  Fn: TbtString;
  ProcNo: Cardinal;
begin
  { 8b5a0b2 "TranslatePositionPos translates the position it is given" }
  Ev := TEv.Create;
  S := NewPS(Ev, 'begin|RI(1);|RI(2);|RI(3);|end.');
  try
    if not S.Compile then
    begin
      SkipBug('compile refused');
      Exit;
    end;
    ProcNo := S.Exec.GetProc('!MAIN');
    P0 := 0;
    P1 := 0;
    S.TranslatePositionPos(ProcNo, 0, P0, Fn);
    S.TranslatePositionPos(ProcNo, 1000, P1, Fn);
    Want(P1 > P0, Format('position 0 gives %d, position 1000 gives %d', [P0, P1]));
  finally
    S.Free;
    Ev.Free;
  end;
end;

procedure ChkCompileUnderRun;
var
  Ev: TEv;
  S: TPSScript;
begin
  { 8b5a0b2 "A compile under a running script, a reload freeing filled methods" }
  Ev := TEv.Create;
  S := NewPS(Ev, 'begin RI(1); CompileNow; RI(2); end.');
  GPS := S;
  try
    GOut := '';
    GEmitted := False;
    if not S.Compile then
    begin
      SkipBug('compile refused');
      Exit;
    end;
    S.Execute;
    Want((GCompileResult <> 'compiled') and (GOut = '1,2'), 'nested compile: ' + GCompileResult + ', output "' + GOut + '"');
  finally
    S.Free;
    Ev.Free;
  end;
end;

procedure ChkExtFailedSetCompiled;
var
  Ev: TEv;
  X: TPSScriptExtension;
begin
  { 8b5a0b2 uPSComponentExt "TPSScriptExtension.SetCompiled leaves the text to be compiled again -- after a SetCompiled that failed, Execute compiled nothing where the text had compiled before" }
  Ev := TEv.Create;
  X := TPSScriptExtension.Create(nil);
  try
    X.OnCompile := Ev.OnComp;
    X.OnExecImport := Ev.OnExecImp;
    X.Script.Text := 'begin RI(1); end.';
    if not X.Compile then
    begin
      SkipBug('compile refused');
      Exit;
    end;
    try
      X.SetCompiled('not bytecode');
    except
    end;
    GOut := '';
    GEmitted := False;
    Want(X.Execute and (GOut = '1'), 'output "' + GOut + '"');
  finally
    X.Free;
    Ev.Free;
  end;
end;

procedure TableComponent;
begin
  Area('M', '8b5a0b2');
  P('SuppressLoadData: Execute reports a failed load', ChkSuppressExecute);
  P('SuppressLoadData: ExecuteFunction raises the load''s error', ChkSuppressFunction);
  P('SuppressLoadData: the script SetCompiled loaded runs', ChkSuppressSetCompiled);
  P('refused preprocessing drops the previous output', ChkRefusedPreprocess);
  P('Script := Script keeps the text', ChkScriptSelfAssign);
  P('Plugins := other copies the collection', ChkPluginsAssign);
  P('GetVarContents with no current routine', ChkVarContentsIdle);
  P('GetVarValue of a dotted name', ChkVarValueDotted);
  P('Stop at a breakpoint ends the run', ChkStopAtBreakpoint);
  P('TranslatePositionPos translates its position', ChkTranslatePositionPos);
  P('compile under a running script is refused', ChkCompileUnderRun);
  P('TPSScriptExtension after a failed SetCompiled', ChkExtFailedSetCompiled);
end;
