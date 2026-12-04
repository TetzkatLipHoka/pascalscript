{ uPSComponent, uPSComponentExt, uPSComponent_*: the components as a host uses them.  VCL side, so not on FPC. }

{$IFNDEF FPC}

type
  THC_Bar = procedure(Sender: TObject; var A: Integer; const S: string; out O: Integer) of object;
  THC_Fun = function(X: Integer): Integer of object;
  THC_Arr = procedure(B: array of Integer) of object;
  THC_Unt = procedure(var X) of object;

  THC_Target = class(TComponent)
  private
    FOnFoo, FOnBoom: TNotifyEvent;
    FOnBar: THC_Bar;
    FOnFun: THC_Fun;
    FOnArr: THC_Arr;
    FOnUnt: THC_Unt;
    FOnKill: TNotifyEvent;
    FBoom: Boolean;
    procedure SetOnBoom(const Value: TNotifyEvent);
    procedure SetOnKill(const Value: TNotifyEvent);
  published
    property OnKill: TNotifyEvent read FOnKill write SetOnKill;
    property OnFoo: TNotifyEvent read FOnFoo write FOnFoo;
    property OnBoom: TNotifyEvent read FOnBoom write SetOnBoom;
    property OnBar: THC_Bar read FOnBar write FOnBar;
    property OnFun: THC_Fun read FOnFun write FOnFun;
    property OnArr: THC_Arr read FOnArr write FOnArr;
    property OnUnt: THC_Unt read FOnUnt write FOnUnt;
    property Boom: Boolean read FBoom write FBoom;
  end;

  THC_Plugin = class(TPSPlugin)
  public
    Tag2: string;
    procedure CompOnUses(CompExec: TPSScript); override;
    procedure ExecOnUses(CompExec: TPSScript); override;
    procedure CompileImport1(CompExec: TPSScript); override;
    procedure CompileImport2(CompExec: TPSScript); override;
    procedure ExecImport1(CompExec: TPSScript; const ri: TPSRuntimeClassImporter); override;
    procedure ExecImport2(CompExec: TPSScript; const ri: TPSRuntimeClassImporter); override;
  end;

  THC_Ev = class(TObject)
  public
    procedure Comp(Sender: TPSScript);
    procedure CompAdd(Sender: TPSScript);
    procedure CompBad(Sender: TPSScript);
    procedure CompMissing(Sender: TPSScript);
    procedure CompError(Sender: TPSScript);
    procedure CompTypes(Sender: TPSScript);
    procedure CompList(Sender: TPSScript);
    procedure CompLog(Sender: TPSScript);
    procedure CompImport(Sender: TObject; x: TPSPascalCompiler);
    function CompUses(Sender: TObject; x: TPSPascalCompiler; Name: TbtString): Boolean;
    procedure ExecImp(Sender: TObject; se: TPSExec; x: TPSRuntimeClassImporter);
    procedure ExecLog(Sender: TObject; se: TPSExec; x: TPSRuntimeClassImporter);
    procedure OnExec(Sender: TPSScript);
    procedure OnAfter(Sender: TPSScript);
    procedure OnLine(Sender: TObject);
    procedure OnLineStop(Sender: TObject);
    procedure OnLineRunning(Sender: TObject);
    procedure OnLineBind(Sender: TObject);
    procedure Verify(Sender: TPSScript; Proc: TPSInternalProcedure; const Decl: TbtString; var Error: Boolean);
    function GetNV(Sender: TPSScript; const Name: TbtString): Variant;
    procedure SetNV(Sender: TPSScript; const Name: TbtString; V: Variant);
    function NeedFile(Sender: TObject; const OrginFileName: TbtString; var FileName, Output: TbtString): Boolean;
    function FindUnit(Sender: TObject; const OrginFileName: TbtString; var FileName, Output: TbtString): Boolean;
    procedure Dir(Sender: TPSPreProcessor; Parser: TPSPascalPreProcessorParser; const Active: Boolean;
      const DirectiveName, DirectiveParam: TbtString; var Continue: Boolean);
    procedure UnkDir(Sender: TPSPreProcessor; Parser: TPSPascalPreProcessorParser; const Active: Boolean;
      const DirectiveName, DirectiveParam: TbtString; var Continue: Boolean);
    procedure LineInfo(Sender: TObject; const FileName: TbtString; Position, Row, Col: Cardinal);
    procedure Breakp(Sender: TObject; const FileName: TbtString; Position, Row, Col: Cardinal);
    procedure Idle(Sender: TObject);
    function Host2(a: Integer): Integer;
    function HostPas(a, b: Integer): Integer; pascal;
    procedure Inserted(Sender: TObject; aProc: TbtString; OnTop: Boolean);
    procedure InsertedKeep(Sender: TObject; aProc: TbtString; OnTop: Boolean);
    procedure ScriptChanged(Sender: TObject);
    function Cleanup(Sender: TObject; aComp: TPSPascalCompiler): Boolean;
    function CleanupNo(Sender: TObject; aComp: TPSPascalCompiler): Boolean;
    procedure OnExc(Sender: TPSExec; ExError: TPSError; const ExParam: TbtString; ExObject: TObject; ProcNo, Position: Cardinal);
    procedure PlugEv(Sender: TPSScript);
    procedure PlugExecEv(Sender: TObject; se: TPSExec; x: TPSRuntimeClassImporter);
  end;

var
  HC_Ev: THC_Ev = nil;
  HC_Log: string = '';
  HC_NV: Variant;
  HC_NoVerify: string = '';
  HC_IncText: string = '';
  HC_UnitText: string = '';
  HC_UnitName: string = '';
  HC_Actions: string = '';
  HC_VarAtBreak: TbtString = '';
  HC_StopAt: Cardinal = 0;
  HC_Int: Integer = 0;
  HC_Self: TPSScript = nil;
  HC_Target: THC_Target = nil;
  HC_Killer: TPSScriptExtension = nil;

function HC_Q(const s: string): string;
var
  i: Integer;
begin
  Result := '';
  for i := 1 to Length(s) do
    if s[i] = '|' then
      Result := Result + #13#10
    else
      Result := Result + s[i];
end;

{ the type name a compiler gives a string differs: AnsiString on Delphi 7, String in its RTTI }
function HC_Norm(const s: string): string;
begin
  Result := StringReplace(StringReplace(s, 'AnsiString', 'string', [rfReplaceAll]), ': String', ': string', [rfReplaceAll]);
end;

function HC_Show(const s: string): string;
var
  i: Integer;
begin
  Result := '';
  for i := 1 to Length(s) do
    if s[i] = #13 then
      Result := Result + '|'
    else if s[i] <> #10 then
      Result := Result + s[i];
end;

procedure THC_Target.SetOnKill(const Value: TNotifyEvent);
var
  k: TPSScriptExtension;
begin
  FOnKill := Value;
  if not Assigned(Value) and (HC_Killer <> nil) then
  begin
    k := HC_Killer;
    HC_Killer := nil;
    k.RemoveObjEvents(nil);
  end;
end;

procedure THC_Target.SetOnBoom(const Value: TNotifyEvent);
begin
  if FBoom then
    raise Exception.Create('boom setter');
  FOnBoom := Value;
end;

function HC_Host1(a: Integer): Integer;
begin
  Result := a * 2;
end;

function HC_Std(a, b: Integer): Integer; stdcall;
begin
  Result := a - b;
end;

function HC_Cdecl(a, b: Integer): Integer; cdecl;
begin
  Result := a - b;
end;

procedure HC_RunAgain;
begin
  { the engine refuses to change under a run }
  try
    HC_Self.Compile;
    RN('compiled');
  except
    on E: Exception do
      RN('C:' + E.Message);
  end;
  try
    HC_Self.Execute;
    RN('executed');
  except
    on E: Exception do
      RN('E:' + E.Message);
  end;
  try
    HC_Self.SetCompiled('');
    RN('set');
  except
    on E: Exception do
      RN('S:' + E.Message);
  end;
  try
    HC_Self.LoadExec;
    RN('loaded');
  except
    on E: Exception do
      RN('L:' + E.Message);
  end;
end;

{ ---- the events ---- }

procedure THC_Ev.Comp(Sender: TPSScript);
begin
  Sender.Comp.AddDelphiFunction('procedure RI(v: Int64)');
  Sender.Comp.AddDelphiFunction('procedure RS(const s: string)');
  Sender.Comp.AddDelphiFunction('procedure RN(const s: string)');
  Sender.Comp.AddDelphiFunction('procedure RunAgain');
end;

procedure THC_Ev.CompAdd(Sender: TPSScript);
begin
  Comp(Sender);
  RB(Sender.AddFunction(@HC_Host1, 'function Host1(a: Integer): Integer'));
  RB(Sender.AddFunctionEx(@HC_Std, 'function HostStd(a, b: Integer): Integer', cdStdCall));
  RB(Sender.AddFunctionEx(@HC_Cdecl, 'function HostCdecl(a, b: Integer): Integer', CdCdecl));
  RB(Sender.AddMethod(Self, @THC_Ev.Host2, 'function Host2(a: Integer): Integer'));
  RB(Sender.AddMethodEx(Self, @THC_Ev.HostPas, 'function HostPas(a, b: Integer): Integer', cdPascal));
  RB(Sender.AddRegisteredVariable('RV', 'Integer'));
  RB(Sender.AddRegisteredPTRVariable('PV', 'Integer'));
  RB(Sender.AddNotificationVariant('NV'));
end;

procedure THC_Ev.CompBad(Sender: TPSScript);
begin
  Comp(Sender);
  try
    RB(Sender.AddRegisteredVariable('RBAD', 'NoSuchType'));
  except
    on E: Exception do
      RN(E.ClassName);
  end;
  try
    RB(Sender.AddRegisteredPTRVariable('PBAD', 'NoSuchType'));
  except
    on E: Exception do
      RN(E.ClassName);
  end;
  try
    RB(Sender.AddFunction(@HC_Host1, 'function 1Bad(: Integer'));
  except
    on E: Exception do
      RN(E.ClassName);
  end;
  try
    RB(Sender.AddMethod(Self, @THC_Ev.Host2, 'function 2Bad(: Integer'));
  except
    on E: Exception do
      RN(E.ClassName);
  end;
end;

procedure THC_Ev.CompMissing(Sender: TPSScript);
begin
  Comp(Sender);
  Sender.Comp.AddDelphiFunction('procedure NotAtRun');
end;

procedure THC_Ev.CompError(Sender: TPSScript);
begin
  Comp(Sender);
  Sender.Comp.MakeError('', ecCustomError, 'said no');
end;

procedure THC_Ev.CompTypes(Sender: TPSScript);
begin
  Comp(Sender);
  Sender.Comp.AddTypeS('THC_Bar', 'procedure(Sender: TObject; var A: Integer; const S: string; out O: Integer)');
  Sender.Comp.AddTypeS('THC_Fun', 'function(X: Integer): Integer');
end;

procedure THC_Ev.CompList(Sender: TPSScript);
begin
  Comp(Sender);
  Sender.Comp.AddDelphiFunction('function HostList: TStringList');
end;

procedure THC_Ev.CompLog(Sender: TPSScript);
begin
  HC_Log := HC_Log + '[OnCompile]';
  Comp(Sender);
end;

procedure THC_Ev.CompImport(Sender: TObject; x: TPSPascalCompiler);
begin
  HC_Log := HC_Log + '[OnCompImport]';
end;

function THC_Ev.CompUses(Sender: TObject; x: TPSPascalCompiler; Name: TbtString): Boolean;
begin
  HC_Log := HC_Log + '[OnCompUses:' + string(Name) + ']';
  Result := Name = 'YESUNIT';
end;

procedure THC_Ev.ExecImp(Sender: TObject; se: TPSExec; x: TPSRuntimeClassImporter);
begin
  se.RegisterDelphiFunction(@RI, 'RI', cdRegister);
  se.RegisterDelphiFunction(@RS, 'RS', cdRegister);
  se.RegisterDelphiFunction(@RN, 'RN', cdRegister);
  se.RegisterDelphiFunction(@HC_RunAgain, 'RUNAGAIN', cdRegister);
end;

procedure THC_Ev.ExecLog(Sender: TObject; se: TPSExec; x: TPSRuntimeClassImporter);
begin
  HC_Log := HC_Log + '[OnExecImport]';
  ExecImp(Sender, se, x);
end;

procedure THC_Ev.OnExec(Sender: TPSScript);
begin
  HC_Log := HC_Log + '[OnExecute]';
end;

procedure THC_Ev.OnAfter(Sender: TPSScript);
begin
  HC_Log := HC_Log + '[OnAfterExecute]';
end;

procedure THC_Ev.OnLine(Sender: TObject);
begin
  HC_Log := HC_Log + 'l';
end;

procedure THC_Ev.OnLineStop(Sender: TObject);
begin
  TPSScript(Sender).Stop;
end;

procedure THC_Ev.OnLineRunning(Sender: TObject);
begin
  RB(TPSScript(Sender).Running);
  TPSScript(Sender).OnLine := nil;
end;

procedure THC_Ev.OnLineBind(Sender: TObject);
var
  X: TPSScriptExtension;
begin
  X := TPSScriptExtension(Sender);
  X.OnLine := nil;
  try
    X.ProcName[HC_Target, 'OnFoo'] := 'NotThere';
    RN('bound');
  except
    on E: Exception do
      RN(E.Message);
  end;
end;

procedure THC_Ev.Verify(Sender: TPSScript; Proc: TPSInternalProcedure; const Decl: TbtString; var Error: Boolean);
begin
  HC_Log := HC_Log + '[' + string(Proc.OriginalName) + ':' + string(Decl) + ']';
  Error := SameText(string(Proc.OriginalName), HC_NoVerify);
end;

function THC_Ev.GetNV(Sender: TPSScript; const Name: TbtString): Variant;
begin
  HC_Log := HC_Log + '[get ' + string(Name) + ']';
  Result := HC_NV;
end;

procedure THC_Ev.SetNV(Sender: TPSScript; const Name: TbtString; V: Variant);
begin
  HC_Log := HC_Log + '[set ' + string(Name) + ']';
  HC_NV := V;
end;

function THC_Ev.NeedFile(Sender: TObject; const OrginFileName: TbtString; var FileName, Output: TbtString): Boolean;
begin
  HC_Log := HC_Log + '[need ' + string(OrginFileName) + '>' + string(FileName) + ']';
  Result := HC_IncText <> '';
  Output := TbtString(HC_IncText);
end;

function THC_Ev.FindUnit(Sender: TObject; const OrginFileName: TbtString; var FileName, Output: TbtString): Boolean;
begin
  HC_Log := HC_Log + '[find ' + string(FileName) + ']';
  Result := UpperCase(string(FileName)) = UpperCase(HC_UnitName);
  Output := TbtString(HC_UnitText);
end;

procedure THC_Ev.Dir(Sender: TPSPreProcessor; Parser: TPSPascalPreProcessorParser; const Active: Boolean;
  const DirectiveName, DirectiveParam: TbtString; var Continue: Boolean);
begin
  HC_Log := HC_Log + '[dir ' + string(DirectiveName) + ']';
end;

procedure THC_Ev.UnkDir(Sender: TPSPreProcessor; Parser: TPSPascalPreProcessorParser; const Active: Boolean;
  const DirectiveName, DirectiveParam: TbtString; var Continue: Boolean);
begin
  HC_Log := HC_Log + '[unk ' + string(DirectiveName) + ']';
  Continue := False;
end;

procedure THC_Ev.LineInfo(Sender: TObject; const FileName: TbtString; Position, Row, Col: Cardinal);
begin
  HC_Log := HC_Log + ' ' + string(FileName) + ':' + IntToStr(Row);
  if Row = HC_StopAt then
    TPSScript(Sender).Stop;
end;

procedure THC_Ev.Breakp(Sender: TObject; const FileName: TbtString; Position, Row, Col: Cardinal);
begin
  HC_Log := HC_Log + ' B' + IntToStr(Row);
  if HC_VarAtBreak <> '' then
    HC_Log := HC_Log + '=' + string(TPSScriptDebugger(Sender).GetVarContents(HC_VarAtBreak));
end;

procedure THC_Ev.Idle(Sender: TObject);
var
  d: TPSScriptDebugger;
  c: Char;
begin
  d := TPSScriptDebugger(Sender);
  HC_Log := HC_Log + 'i';
  if HC_Actions = '' then
  begin
    d.Resume;
    Exit;
  end;
  c := HC_Actions[1];
  Delete(HC_Actions, 1, 1);
  case c of
    'S': d.StepInto;
    'O': d.StepOver;
    'T': d.StepTo(HC_StopAt);
    'X': d.Stop;
    'P': d.Pause;
  else
    d.Resume;
  end;
end;

function THC_Ev.Host2(a: Integer): Integer;
begin
  if Self = HC_Ev then
    Result := a + 100
  else
    Result := -1;
end;

function THC_Ev.HostPas(a, b: Integer): Integer;
begin
  if Self = HC_Ev then
    Result := a - b
  else
    Result := -1;
end;

procedure THC_Ev.Inserted(Sender: TObject; aProc: TbtString; OnTop: Boolean);
begin
  HC_Log := HC_Log + '[inserted ' + HC_Show(string(aProc)) + ']';
  TPSScriptExtension(Sender).MethodList.InsertMethod(aProc, OnTop);
end;

procedure THC_Ev.InsertedKeep(Sender: TObject; aProc: TbtString; OnTop: Boolean);
begin
  HC_Log := HC_Log + '[not inserted]';
end;

procedure THC_Ev.ScriptChanged(Sender: TObject);
begin
  HC_Log := HC_Log + '[changed]';
end;

function THC_Ev.Cleanup(Sender: TObject; aComp: TPSPascalCompiler): Boolean;
begin
  HC_Log := HC_Log + '[cleanup]';
  Result := True;
end;

function THC_Ev.CleanupNo(Sender: TObject; aComp: TPSPascalCompiler): Boolean;
begin
  HC_Log := HC_Log + '[cleanup no]';
  Result := False;
end;

procedure THC_Ev.OnExc(Sender: TPSExec; ExError: TPSError; const ExParam: TbtString; ExObject: TObject; ProcNo, Position: Cardinal);
begin
  HC_Log := HC_Log + '[exc ' + ErrName(ExError) + ' ' + string(ExParam) + ']';
end;

procedure THC_Ev.PlugEv(Sender: TPSScript);
begin
  HC_Log := HC_Log + '[plug ev]';
end;

procedure THC_Ev.PlugExecEv(Sender: TObject; se: TPSExec; x: TPSRuntimeClassImporter);
begin
  HC_Log := HC_Log + '[plug exec ev]';
end;

procedure THC_Plugin.CompOnUses(CompExec: TPSScript);
begin
  HC_Log := HC_Log + '[' + Tag2 + ' CompOnUses]';
end;

procedure THC_Plugin.ExecOnUses(CompExec: TPSScript);
begin
  HC_Log := HC_Log + '[' + Tag2 + ' ExecOnUses]';
end;

procedure THC_Plugin.CompileImport1(CompExec: TPSScript);
begin
  HC_Log := HC_Log + '[' + Tag2 + ' CompileImport1]';
end;

procedure THC_Plugin.CompileImport2(CompExec: TPSScript);
begin
  HC_Log := HC_Log + '[' + Tag2 + ' CompileImport2]';
end;

procedure THC_Plugin.ExecImport1(CompExec: TPSScript; const ri: TPSRuntimeClassImporter);
begin
  HC_Log := HC_Log + '[' + Tag2 + ' ExecImport1]';
end;

procedure THC_Plugin.ExecImport2(CompExec: TPSScript; const ri: TPSRuntimeClassImporter);
begin
  HC_Log := HC_Log + '[' + Tag2 + ' ExecImport2]';
end;

{ ---- how a test gets its component ---- }

procedure HC_Wire(S: TPSScript; const Src: string);
begin
  S.OnCompile := HC_Ev.Comp;
  S.OnExecImport := HC_Ev.ExecImp;
  S.Script.Text := HC_Q(Src);
  HC_Log := '';
  HC_Self := S;
end;

function HC_New(const Src: string): TPSScript;
begin
  Result := TPSScript.Create(nil);
  HC_Wire(Result, Src);
end;

function HC_NewD(const Src: string): TPSScriptDebugger;
begin
  Result := TPSScriptDebugger.Create(nil);
  HC_Wire(Result, Src);
  Result.MainFileName := 'main';
  HC_Actions := '';
  HC_StopAt := 0;
  HC_VarAtBreak := '';
end;

function HC_NewX(const Src: string): TPSScriptExtension;
begin
  Result := TPSScriptExtension.Create(nil);
  HC_Wire(Result, Src);
  HC_Log := '';
end;

procedure HC_FirstMsg(S: TPSScript);
var
  i: Integer;
begin
  RI(S.CompilerMessageCount);
  for i := 0 to S.CompilerMessageCount - 1 do
    RN(string(S.CompilerErrorToStr(i)));
end;

{ ---- TPSScript ---- }

procedure HC_LoadRefused;
var
  S: TPSScript;
begin
  { compiled, but the executor has no such routine: the load refuses, with and without the preprocessor }
  S := HC_New('procedure X; begin end; begin NotAtRun; end.');
  try
    S.OnCompile := HC_Ev.CompMissing;
    RB(S.Compile);
    RN(ErrName(S.ExecErrorCode));
    RS(string(S.ExecErrorParam));
    S.UsePreProcessor := True;
    S.MainFileName := 'm';
    RB(S.Compile);
    RN(ErrName(S.ExecErrorCode));
    { the load left to the run }
    S.SuppressLoadData := True;
    RB(S.Compile);
    RB(S.Execute);
    RN(ErrName(S.ExecErrorCode));
    try
      S.ExecuteFunction([], 'X');
      RN('ran');
    except
      on E: Exception do
        RN(E.Message);
    end;
  finally
    S.Free;
  end;
end;

procedure HC_CompRefuses;
var
  S: TPSScript;
begin
  { the host's own error in the event refuses the compilation }
  S := HC_New('begin end.');
  try
    S.OnCompile := HC_Ev.CompError;
    RB(S.Compile);
    HC_FirstMsg(S);
  finally
    S.Free;
  end;
end;

procedure HC_Lists;
var
  S: TPSScript;
  L: TStringList;
begin
  S := HC_New('begin end.');
  L := TStringList.Create;
  try
    L.Add('begin RI(3); end.');
    S.Script := L;
    L.Clear;
    RI(S.Script.Count);
    RB(S.Compile);
    RB(S.Execute);
    L.Add('MINE');
    S.Defines := L;
    L.Clear;
    RS(S.Defines.Text);
  finally
    L.Free;
    S.Free;
  end;
end;

procedure HC_About;
var
  S: TPSScript;
begin
  S := HC_New('begin end.');
  try
    RB(S.About <> '');
    RB(S.UseDebugInfo);
    RB(S.Comp <> nil);
    RB(S.Exec <> nil);
    RB(S.Running);
    RB(S.UsePreProcessor);
    RB(S.SuppressLoadData);
    RB(S.CompilerOptions = []);
    RB(S.RuntimeImporter = nil);
    RS(string(S.MainFileName));
    RB(S.Defines <> nil);
    RB(S.Plugins <> nil);
  finally
    S.Free;
  end;
end;

procedure HC_CompileExecute;
var
  S: TPSScript;
begin
  S := HC_New('var g: Integer; begin g := g + 1; RI(g); end.');
  try
    { nothing compiled yet }
    RB(S.Execute);
    RN('|');
    RB(S.Compile);
    RI(S.CompilerMessageCount);
    RB(S.RuntimeImporter <> nil);
    RB(S.Execute);
    RN('|');
    { a second run of what is loaded }
    RB(S.Execute);
    RN('|');
    { compiled again }
    RB(S.Compile);
    RB(S.Execute);
    RN('|');
    { and a new text }
    S.Script.Text := 'begin RI(77); end.';
    RB(S.Execute);
    RN('|');
    RB(S.Compile);
    RB(S.Execute);
  finally
    S.Free;
  end;
end;

procedure HC_CompileErrors;
var
  S: TPSScript;
begin
  S := HC_New('var u: Integer;'#13#10'begin nope; end.');
  try
    RB(S.Compile);
    HC_FirstMsg(S);
    RB(S.Comp.Msg[0] = S.CompilerMessages[0]);
    { refused: nothing to run; the next good text clears the messages }
    RB(S.Execute);
    S.Script.Text := 'begin RI(1); end.';
    RB(S.Compile);
    HC_FirstMsg(S);
    RB(S.Execute);
  finally
    S.Free;
  end;
end;

procedure HC_Options;
var
  S: TPSScript;
begin
  { no main block at all }
  S := HC_New('var x: Integer;');
  try
    RB(S.Compile);
    S.CompilerOptions := [icAllowNoBegin];
    RB(S.Compile);
    S.CompilerOptions := [icAllowNoEnd];
    RB(S.Compile);
    { only the final end }
    S.Script.Text := 'var x: Integer; end.';
    S.CompilerOptions := [];
    RB(S.Compile);
    S.CompilerOptions := [icAllowNoEnd];
    RB(S.Compile);
    S.CompilerOptions := [icAllowNoBegin];
    RB(S.Compile);
    { a main block is closed whatever the options }
    S.Script.Text := 'begin RI(1);';
    S.CompilerOptions := [icAllowNoBegin, icAllowNoEnd];
    RB(S.Compile);
    { a unit }
    S.Script.Text := 'unit U; interface implementation end.';
    S.CompilerOptions := [];
    RB(S.Compile);
    HC_FirstMsg(S);
    S.CompilerOptions := [icAllowUnit];
    RB(S.Compile);
    HC_FirstMsg(S);
    { and boolean evaluation }
    S.Script.Text := 'function F: Boolean; begin RI(9); Result := True; end; begin if False and F then RI(1); RI(2); end.';
    S.CompilerOptions := [];
    RB(S.Compile);
    RB(S.Execute);
    RN('|');
    S.CompilerOptions := [icBooleanShortCircuit];
    RB(S.Compile);
    RB(S.Execute);
  finally
    S.Free;
  end;
end;

procedure HC_EventOrder;
var
  S: TPSScript;
begin
  S := HC_New('begin RI(1); end.');
  try
    S.OnCompile := HC_Ev.CompLog;
    S.OnCompImport := HC_Ev.CompImport;
    S.OnExecImport := HC_Ev.ExecLog;
    S.OnExecute := HC_Ev.OnExec;
    S.OnAfterExecute := HC_Ev.OnAfter;
    S.Compile;
    S.Execute;
    RN(HC_Log);
  finally
    S.Free;
  end;
end;

procedure HC_OnLineEvents;
var
  S: TPSScript;
begin
  S := HC_New('begin RI(1); RI(2); end.');
  try
    S.Compile;
    S.OnLine := HC_Ev.OnLine;
    S.Execute;
    RB(Pos('l', HC_Log) > 0);
    S.OnLine := HC_Ev.OnLineStop;
    RN('|');
    S.Execute;
    RN(HC_Log);
    S.OnLine := HC_Ev.OnLineRunning;
    S.Execute;
  finally
    S.Free;
  end;
end;

procedure HC_UnderRun;
var
  S: TPSScript;
begin
  S := HC_New('begin RI(1); RunAgain; RI(2); end.');
  try
    S.Compile;
    S.Execute;
  finally
    S.Free;
  end;
end;

procedure HC_StopNotRunning;
var
  S: TPSScript;
begin
  S := HC_New('begin end.');
  try
    try
      S.Stop;
      RN('stopped');
    except
      on E: Exception do
        RN(E.Message);
    end;
    S.Compile;
    try
      S.Stop;
      RN('stopped');
    except
      on E: Exception do
        RN(E.Message);
    end;
  finally
    S.Free;
  end;
end;

procedure HC_GetSet;
var
  A, B: TPSScript;
  D: TbtAnsiString;
begin
  A := HC_New('begin RI(5); end.');
  B := HC_New('begin nope; end.');
  try
    try
      A.GetCompiled(D);
      RN('got');
    except
      on E: Exception do
        RN(E.Message);
    end;
    A.Compile;
    A.GetCompiled(D);
    RB(Length(D) > 0);
    B.SetCompiled(D);
    RB(B.Execute);
    { the loaded code runs again }
    RB(B.Execute);
    try
      B.SetCompiled('not bytecode');
      RN('set');
    except
      on E: Exception do
        RN('refused');
    end;
    RB(B.Execute);
  finally
    A.Free;
    B.Free;
  end;
end;

procedure HC_LoadExecCalls;
var
  S: TPSScript;
begin
  S := HC_New('begin RI(1); end.');
  try
    { nothing compiled }
    RB(S.LoadExec);
    S.Compile;
    RB(S.LoadExec);
    RB(S.Exec.DebugDataLoaded);
    S.UseDebugInfo := False;
    RB(S.LoadExec);
    RB(S.Exec.DebugDataLoaded);
    RB(S.Execute);
  finally
    S.Free;
  end;
end;

procedure HC_Suppress;
var
  S: TPSScript;
begin
  { the load waits for the run, also through the plain branch of Compile }
  S := HC_New('begin RI(1); end.');
  try
    S.SuppressLoadData := True;
    S.UsePreProcessor := True;
    RB(S.Compile);
    RI(Ord(S.Exec.Status));
    RB(S.Execute);
    RI(Ord(S.Exec.Status));
  finally
    S.Free;
  end;
end;

procedure HC_SuppressNothing;
var
  S: TPSScript;
begin
  { nothing compiled, nothing loaded }
  S := HC_New('begin end.');
  try
    S.SuppressLoadData := True;
    RB(S.Execute);
    try
      S.ExecuteFunction([], 'P');
      RN('ran');
    except
      on E: Exception do
        RN(E.Message);
    end;
  finally
    S.Free;
  end;
end;

procedure HC_Adds;
var
  S: TPSScript;
  v: PIfVariant;
begin
  S := HC_New('var L: Integer; begin RV := 3; PV := 4; L := Host1(10) + Host2(1) + HostStd(9, 2) + HostCdecl(3, 1) + HostPas(5, 1); RI(L); RI(RV); RI(PV); end.');
  try
    S.OnCompile := HC_Ev.CompAdd;
    RB(S.Compile);
    HC_FirstMsg(S);
    { after the compilation nothing can be added }
    RB(S.AddFunction(@HC_Host1, 'function Late1(a: Integer): Integer'));
    RB(S.AddFunctionEx(@HC_Host1, 'function Late2(a: Integer): Integer', cdRegister));
    RB(S.AddMethod(HC_Ev, @THC_Ev.Host2, 'function Late3(a: Integer): Integer'));
    RB(S.AddMethodEx(HC_Ev, @THC_Ev.Host2, 'function Late4(a: Integer): Integer', cdRegister));
    RB(S.AddRegisteredVariable('LV', 'Integer'));
    RB(S.AddRegisteredPTRVariable('LP', 'Integer'));
    RB(S.AddNotificationVariant('LN'));
    { no such variable, no such type }
    HC_Int := 40;
    try
      S.SetPointerToData('NOSUCH', @HC_Int, S.FindBaseType(btS32));
    except
      on E: Exception do
        RN(E.Message);
    end;
    try
      S.SetPointerToData('PV', @HC_Int, nil);
    except
      on E: Exception do
        RN(E.Message);
    end;
    S.SetPointerToData('PV', @HC_Int, S.FindBaseType(btS32));
    RB(S.Execute);
    { the script wrote through the pointer }
    RI(HC_Int);
    v := S.GetVariable('RV');
    RB(v <> nil);
    RI(VGetInt(v));
    RB(S.GetVariable('NOSUCH') = nil);
  finally
    S.Free;
  end;
end;

procedure HC_AddOutside;
var
  S: TPSScript;
begin
  { nothing can be added before a compilation, nor after one }
  S := HC_New('begin end.');
  try
    RB(S.AddFunction(@HC_Host1, 'function Before: Integer'));
    RB(S.AddRegisteredVariable('RV', 'Integer'));
    S.Compile;
    RB(S.AddFunction(@HC_Host1, 'function After: Integer'));
    RB(S.AddMethod(HC_Ev, @THC_Ev.Host2, 'function After2: Integer'));
  finally
    S.Free;
  end;
end;

procedure HC_AddAfterRefused;
var
  S: TPSScript;
begin
  S := HC_New('begin nope; end.');
  try
    S.Compile;
    RB(S.AddFunction(@HC_Host1, 'function After: Integer'));
    RB(S.AddRegisteredVariable('RV', 'Integer'));
  finally
    S.Free;
  end;
end;

procedure HC_AddBadThings;
var
  S: TPSScript;
begin
  { an unknown type or an unreadable declaration in the event }
  S := HC_New('begin end.');
  try
    S.OnCompile := HC_Ev.CompBad;
    RB(S.Compile);
    HC_FirstMsg(S);
  finally
    S.Free;
  end;
end;

type
  THC_Var = class(TPSPlugin)
  public
    procedure CompileImport2(CompExec: TPSScript); override;
  end;

procedure THC_Var.CompileImport2(CompExec: TPSScript);
begin
  RB(CompExec.AddRegisteredVariable('RL', 'TStringList'));
end;

procedure HC_InstanceSet;
var
  S: TPSScript;
  L: TStringList;
  Pl: TPSImport_Classes;
  Pv: THC_Var;
begin
  S := HC_New('begin RI(RL.Count); RL.Add(''from script''); end.');
  Pl := TPSImport_Classes.Create(nil);
  Pv := THC_Var.Create(nil);
  L := TStringList.Create;
  try
    TPSPluginItem(S.Plugins.Add).Plugin := Pl;
    TPSPluginItem(S.Plugins.Add).Plugin := Pv;
    RB(S.Compile);
    HC_FirstMsg(S);
    RB(S.SetVarToInstance('RL', L));
    RB(S.SetVarToInstance('NOSUCH', L));
    RB(S.Execute);
    RS(L.Text);
  finally
    L.Free;
    S.Free;
    Pv.Free;
    Pl.Free;
  end;
end;

procedure HC_Fn;
var
  S: TPSScript;
  v: Variant;
  m: TMethod;
  Pc: TPSImport_Classes;
begin
  S := HC_New('function F(a: Integer; const b: string): string; begin Result := b + IntToStr(a); RN(Result); end;' +
    ' procedure PR(Sender: TObject); begin RN(''PR''); end; var g: Integer; begin g := 1; end.');
  Pc := TPSImport_Classes.Create(S);
  try
    TPSPluginItem(S.Plugins.Add).Plugin := Pc;
    S.OnExecute := HC_Ev.OnExec;
    S.OnAfterExecute := HC_Ev.OnAfter;
    RB(S.Compile);
    v := S.ExecuteFunction([12, 'n'], 'F');
    RS(string(v));
    v := S.ExecuteFunction([13, 'm'], 'f');
    RS(string(v));
    try
      S.ExecuteFunction([], 'NOSUCH');
    except
      on E: Exception do
        RN(E.Message);
    end;
    RN(HC_Log);
    m := S.GetProcMethod('PR');
    RB(m.Code <> nil);
    TNotifyEvent(m)(nil);
    m := S.GetProcMethod('NOSUCH');
    RB(m.Code = nil);
  finally
    S.Free;
  end;
end;

procedure HC_Types;
var
  S: TPSScript;
begin
  S := HC_New('type TMine = Integer; var i: TMine; s: string; begin i := 1; s := ''a''; end.');
  try
    RB(S.FindBaseType(btS32) = nil);
    RB(S.Compile);
    RB(S.FindBaseType(btS32) <> nil);
    RB(S.FindBaseType(btS8) = nil);
    RB(S.FindNamedType('NOSUCH') = nil);
    RB(S.FindNamedType('TMINE') <> nil);
  finally
    S.Free;
  end;
end;

procedure HC_ExecErrors;
var
  S: TPSScript;
begin
  S := HC_New('procedure Q;'#13#10'begin'#13#10'  RaiseException(erCustomError, ''boom'');'#13#10'end;'#13#10'begin'#13#10'  Q;'#13#10'end.');
  try
    RB(S.Compile);
    RN(ErrName(S.ExecErrorCode));
    RB(S.Execute);
    RN(ErrName(S.ExecErrorCode));
    RS(string(S.ExecErrorParam));
    RS(string(S.ExecErrorToString));
    RB(S.ExecErrorProcNo <> Cardinal(-1));
    RB(S.ExecErrorByteCodePosition <> Cardinal(-1));
    RB(S.ExecErrorPosition > 0);
    RI(S.ExecErrorRow);
    RI(S.ExecErrorCol);
    RS(string(S.ExecErrorFileName));
    { no debug information: no place }
    S.UseDebugInfo := False;
    RB(S.Compile);
    RB(S.Execute);
    RI(S.ExecErrorPosition);
    RI(S.ExecErrorRow);
    RI(S.ExecErrorCol);
    RS(string(S.ExecErrorFileName));
    RS(string(S.ExecErrorParam));
  finally
    S.Free;
  end;
end;

procedure HC_ErrorPreproc;
var
  S: TPSScript;
begin
  { the place of an error with the preprocessor on names the file }
  S := HC_New('begin'#13#10'  RaiseException(erCustomError, ''boom'');'#13#10'end.');
  try
    S.UsePreProcessor := True;
    S.MainFileName := 'main.pas';
    RB(S.Compile);
    RB(S.Execute);
    RI(S.ExecErrorRow);
    RI(S.ExecErrorCol);
    RS(string(S.ExecErrorFileName));
  finally
    S.Free;
  end;
end;

procedure HC_EventsOnError;
var
  S: TPSScript;
begin
  { the events around a run that ends on an error, around one that does not compile }
  S := HC_New('begin RI(1); RaiseException(erCustomError, ''boom''); end.');
  try
    S.OnExecute := HC_Ev.OnExec;
    S.OnAfterExecute := HC_Ev.OnAfter;
    RB(S.Compile);
    RB(S.Execute);
    RN(HC_Log);
    RS(string(S.ExecErrorToString));
    HC_Log := '';
    S.Script.Text := 'begin nope; end.';
    RB(S.Compile);
    RB(S.Execute);
    RN(HC_Log);
  finally
    S.Free;
  end;
end;

procedure HC_RunAfterErr;
var
  S: TPSScript;
begin
  { Execute after a run that ended on an error runs the script again from the top }
  S := HC_New('begin RI(1); RaiseException(erCustomError, ''boom''); RI(2); end.');
  try
    RB(S.Compile);
    RB(S.Execute);
    RN('|');
    RB(S.Execute);
    RN('|');
    RN(ErrName(S.ExecErrorCode));
  finally
    S.Free;
  end;
end;

procedure HC_Translate;
var
  S: TPSScript;
  Main, Pos1, R, C: Cardinal;
  Fn: TbtString;
begin
  S := HC_New('begin'#13#10'  RI(1);'#13#10'  RI(2);'#13#10'end.');
  try
    S.UsePreProcessor := True;
    S.MainFileName := 'main.pas';
    RB(S.Compile);
    Main := S.Exec.GetProc('!MAIN');
    RB(S.TranslatePositionPos(Main, 0, Pos1, Fn));
    RI(Pos1);
    RS(string(Fn));
    RB(S.TranslatePositionRC(Main, 0, R, C, Fn));
    RI(R);
    RI(C);
    RB(S.TranslatePositionPos(99999, 0, Pos1, Fn));
    RB(S.TranslatePositionRC(99999, 0, R, C, Fn));
  finally
    S.Free;
  end;
end;

procedure HC_Notif;
var
  S: TPSScript;
begin
  HC_NV := 5;
  S := HC_New('begin RI(NV); NV := 8; RI(NV); end.');
  try
    S.OnCompile := HC_Ev.CompAdd;
    S.OnGetNotificationVariant := HC_Ev.GetNV;
    S.OnSetNotificationVariant := HC_Ev.SetNV;
    RB(S.Compile);
    RB(S.Execute);
    RN(HC_Log);
    RI(HC_NV);
  finally
    S.Free;
  end;
end;

procedure HC_NotifNoHandler;
var
  S: TPSScript;
begin
  { without handlers: the run stops with the engine's text, both ways }
  S := HC_New('begin try RI(NV); except RN(''read raised''); end; try NV := 1; except RN(''write raised''); end; RN(''after''); end.');
  try
    S.OnCompile := HC_Ev.CompAdd;
    RB(S.Compile);
    RB(S.Execute);
    RS(string(S.ExecErrorToString));
  finally
    S.Free;
  end;
end;

procedure HC_VerifyProc;
var
  S: TPSScript;
begin
  S := HC_New('procedure A(x: Integer); begin end; function B: Integer; begin end; begin end.');
  try
    S.OnVerifyProc := HC_Ev.Verify;
    HC_NoVerify := '';
    RB(S.Compile);
    RN(HC_Log);
    HC_Log := '';
    HC_NoVerify := 'B';
    RB(S.Compile);
    RN(HC_Log);
    HC_FirstMsg(S);
    HC_NoVerify := '';
  finally
    S.Free;
  end;
end;

procedure HC_Uses;
var
  S: TPSScript;
begin
  S := HC_New('uses NoUnit; begin end.');
  try
    { nobody knows the unit }
    RB(S.Compile);
    HC_FirstMsg(S);
    { the host's handler is told }
    S.OnCompUses := HC_Ev.CompUses;
    RB(S.Compile);
    RN(HC_Log);
    HC_FirstMsg(S);
    HC_Log := '';
    S.Script.Text := 'uses YesUnit; begin RI(1); end.';
    RB(S.Compile);
    RN(HC_Log);
    RB(S.Execute);
  finally
    S.Free;
  end;
end;

procedure HC_UnitFile;
var
  S: TPSScript;
begin
  HC_UnitName := 'MyUnit';
  HC_UnitText := 'unit MyUnit;'#13#10'interface'#13#10'procedure U(a: Integer);'#13#10'implementation'#13#10'procedure U(a: Integer);'#13#10'begin'#13#10'  RI(a);'#13#10'end;'#13#10'end.';
  S := HC_New('uses MyUnit; begin U(4); end.');
  try
    S.OnFindUnknownFile := HC_Ev.FindUnit;
    RB(S.Compile);
    HC_FirstMsg(S);
    RN(HC_Log);
    RB(S.Execute);
    RN('|');
    { a name the finder has no file for }
    HC_Log := '';
    S.Script.Text := 'uses OtherUnit; begin end.';
    RB(S.Compile);
    RN(HC_Log);
    HC_FirstMsg(S);
    { through the preprocessor }
    S.UsePreProcessor := True;
    S.MainFileName := 'main';
    S.Script.Text := 'uses MyUnit; begin U(5); end.';
    RB(S.Compile);
    RB(S.Execute);
    { a unit with an error: its message and place }
    HC_UnitText := 'unit MyUnit;'#13#10'interface'#13#10'implementation'#13#10'begin nope; end.';
    RB(S.Compile);
    HC_FirstMsg(S);
    S.UsePreProcessor := False;
    RB(S.Compile);
    HC_FirstMsg(S);
  finally
    S.Free;
  end;
end;

procedure HC_Preproc;
var
  S: TPSScript;
begin
  S := HC_New('{$I x.inc}{$IFDEF HOSTDEF}RI(1);{$ELSE}RI(2);{$ENDIF}{$BOGUS}'#13#10'end.');
  try
    S.UsePreProcessor := True;
    S.MainFileName := 'main';
    S.OnNeedFile := HC_Ev.NeedFile;
    S.OnProcessDirective := HC_Ev.Dir;
    S.OnProcessUnknowDirective := HC_Ev.UnkDir;
    HC_IncText := 'begin ';
    S.Defines.Add('HOSTDEF');
    RB(S.Compile);
    RN(HC_Log);
    RB(S.Execute);
    RN('|');
    HC_Log := '';
    S.Defines.Clear;
    RB(S.Compile);
    RB(S.Execute);
    { Defines := copies; to itself keeps }
    S.Defines := S.Defines;
    S.Script := S.Script;
    RB(S.Script.Count = 2);
  finally
    S.Free;
  end;
end;

procedure HC_PreprocRefused;
var
  S: TPSScript;
begin
  S := HC_New('{$I x.inc}begin end.');
  try
    S.UsePreProcessor := True;
    S.MainFileName := 'main';
    { no finder at all }
    try
      RB(S.Compile);
    except
      on E: Exception do
        RN(E.Message);
    end;
    S.OnNeedFile := HC_Ev.NeedFile;
    HC_IncText := '';
    try
      RB(S.Compile);
    except
      on E: Exception do
        RN(E.Message);
    end;
    RN(HC_Log);
  finally
    S.Free;
  end;
end;

{ ---- plugins ---- }

procedure HC_PluginOrder;
var
  S: TPSScript;
  A, B: THC_Plugin;
  N: TPSPlugin;
  D: TbtAnsiString;
begin
  S := HC_New('begin RI(1); end.');
  A := THC_Plugin.Create(nil);
  B := THC_Plugin.Create(nil);
  N := TPSPlugin.Create(nil); { the base class does nothing at every call }
  try
    A.Tag2 := 'a';
    B.Tag2 := 'b';
    TPSPluginItem(S.Plugins.Add).Plugin := A;
    S.Plugins.Add; { an item with no plugin is passed over }
    TPSPluginItem(S.Plugins.Add).Plugin := N;
    TPSPluginItem(S.Plugins.Add).Plugin := B;
    RB(S.Compile);
    RN(HC_Log);
    S.GetCompiled(D);
    HC_Log := '';
    S.SetCompiled(D);
    RN(HC_Log);
    RB(S.Execute);
  finally
    S.Free;
    A.Free;
    B.Free;
    N.Free;
  end;
end;

procedure HC_PluginItem;
var
  S, T: TPSScript;
  P1: THC_Plugin;
  It, Jt: TPSPluginItem;
begin
  S := TPSScript.Create(nil);
  T := TPSScript.Create(nil);
  P1 := THC_Plugin.Create(nil);
  try
    P1.Name := 'MyPlugin';
    It := TPSPluginItem(S.Plugins.Add);
    RS(It.DisplayName);
    It.Plugin := P1;
    RS(It.DisplayName);
    RB(It.Plugin = P1);
    { Assign copies the plugin, from nothing else }
    Jt := TPSPluginItem(T.Plugins.Add);
    Jt.Assign(It);
    RB(Jt.Plugin = P1);
    try
      Jt.Assign(P1);
      RN('assigned');
    except
      on E: Exception do
        RN(E.ClassName);
    end;
    { the collection names its owner }
    RB(S.Plugins.Owner = S);
    { a copy of the whole collection }
    T.Plugins := S.Plugins;
    RI(T.Plugins.Count);
    RB(TPSPluginItem(T.Plugins.Items[0]).Plugin = P1);
    S.Plugins := S.Plugins;
    RI(S.Plugins.Count);
    { the plugin goes: every item naming it goes }
    FreeAndNil(P1);
    RI(S.Plugins.Count);
    RI(T.Plugins.Count);
  finally
    P1.Free;
    T.Free;
    S.Free;
  end;
end;

procedure HC_CustomPlugin;
var
  S: TPSScript;
  C: TPSCustomPlugin;
begin
  S := HC_New('begin RI(1); end.');
  C := TPSCustomPlugin.Create(nil);
  try
    TPSPluginItem(S.Plugins.Add).Plugin := C;
    { no handlers }
    RB(S.Compile);
    RN(HC_Log);
    { handlers }
    C.OnCompOnUses := HC_Ev.PlugEv;
    C.OnExecOnUses := HC_Ev.PlugEv;
    C.OnCompileImport1 := HC_Ev.PlugEv;
    C.OnCompileImport2 := HC_Ev.PlugEv;
    C.OnExecImport1 := HC_Ev.PlugExecEv;
    C.OnExecImport2 := HC_Ev.PlugExecEv;
    RB(S.Compile);
    RN(HC_Log);
  finally
    S.Free;
    C.Free;
  end;
end;

procedure HC_DllPlugin;
var
  S: TPSScript;
  D: TPSDllPlugin;
begin
  S := HC_New('function GetTickCount: Cardinal; external ''GetTickCount@kernel32.dll stdcall''; var c: Cardinal; begin c := GetTickCount; RN(''called''); end.');
  D := TPSDllPlugin.Create(nil);
  try
    { without the plugin an external routine is not understood }
    RB(S.Compile);
    TPSPluginItem(S.Plugins.Add).Plugin := D;
    RB(S.Compile);
    HC_FirstMsg(S);
    RB(S.Execute);
    RS(string(S.ExecErrorToString));
  finally
    S.Free;
    D.Free;
  end;
end;

{ issue #100: a load that fails is an error among the compiler's messages, with no place in the script, the routine
  named, and for a DLL import the library too }
procedure HC_LoadMessage;
var
  S: TPSScript;
  D: TPSDllPlugin;
begin
  S := HC_New('begin NotAtRun; end.');
  D := TPSDllPlugin.Create(nil);
  try
    S.OnCompile := HC_Ev.CompMissing;
    RB(S.Compile);
    HC_FirstMsg(S);
    S.UsePreProcessor := True;
    S.MainFileName := 'm';
    RB(S.Compile);
    HC_FirstMsg(S);
    S.UsePreProcessor := False;
    S.OnCompile := HC_Ev.Comp;
    TPSPluginItem(S.Plugins.Add).Plugin := D;
    S.Script.Text := 'function FindWindow(C1, C2: PChar): Longint; external ''FindWindowA@user32.dll2 stdcall''; begin end.';
    RB(S.Compile);
    HC_FirstMsg(S);
    { left to the run, the load is not the compilation's }
    S.SuppressLoadData := True;
    RB(S.Compile);
    RI(S.CompilerMessageCount);
  finally
    S.Free;
    D.Free;
  end;
end;

{ SuppressLoadData through the branch of Compile without the preprocessor: it loaded all the same }
procedure HC_SuppressPlain;
var
  S: TPSScript;
begin
  S := HC_New('begin RI(1); end.');
  try
    S.SuppressLoadData := True;
    RB(S.Compile);
    RI(Ord(S.Exec.Status));
    RB(S.Execute);
    RI(Ord(S.Exec.Status));
  finally
    S.Free;
  end;
end;

procedure HC_DefaultPlugins;
var
  S: TPSScript;
  Pc: TPSImport_Classes;
  Dt: TPSImport_DateUtils;
begin
  S := HC_New('var l: TStringList; begin l := TStringList.Create; l.Add(''a''); RI(l.Count); l.Free; RI(Trunc(EncodeDate(2000, 1, 1))); end.');
  Pc := TPSImport_Classes.Create(nil);
  Dt := TPSImport_DateUtils.Create(nil);
  try
    RB(Pc.EnableStreams);
    RB(Pc.EnableClasses);
    TPSPluginItem(S.Plugins.Add).Plugin := Pc;
    TPSPluginItem(S.Plugins.Add).Plugin := Dt;
    RB(S.Compile);
    HC_FirstMsg(S);
    RB(S.Execute);
    { the classes off: TObject stays, TStringList goes }
    Pc.EnableClasses := False;
    RB(S.Compile);
    Pc.EnableClasses := True;
    { streams off }
    Pc.EnableStreams := False;
    S.Script.Text := 'var l: TStream; begin end.';
    RB(S.Compile);
    Pc.EnableStreams := True;
    RB(S.Compile);
  finally
    S.Free;
    Pc.Free;
    Dt.Free;
  end;
end;

procedure HC_VclPlugins;
var
  S: TPSScript;
  Pc: TPSImport_Classes;
  Pg: TPSImport_Controls;
  Ps: TPSImport_StdCtrls;
  Pf: TPSImport_Forms;
begin
  S := HC_New('var f: TForm; e: TEdit; b: TBitBtn; p: TPanel; m: TMainMenu; bm: TBitmap;' +
    ' begin f := TForm.CreateNew(nil, 0); e := TEdit.Create(f); e.Text := ''x''; RS(e.Text); bm := TBitmap.Create; bm.Width := 2; RI(bm.Width); bm.Free; f.Free; end.');
  Pc := TPSImport_Classes.Create(nil);
  Pg := TPSImport_Controls.Create(nil);
  Ps := TPSImport_StdCtrls.Create(nil);
  Pf := TPSImport_Forms.Create(nil);
  try
    RB(Pg.EnableStreams);
    RB(Pg.EnableGraphics);
    RB(Pg.EnableControls);
    RB(Ps.EnableExtCtrls);
    RB(Ps.EnableButtons);
    RB(Pf.EnableForms);
    RB(Pf.EnableMenus);
    TPSPluginItem(S.Plugins.Add).Plugin := Pc;
    TPSPluginItem(S.Plugins.Add).Plugin := Pg;
    TPSPluginItem(S.Plugins.Add).Plugin := Pf;
    TPSPluginItem(S.Plugins.Add).Plugin := Ps;
    RB(S.Compile);
    HC_FirstMsg(S);
    RB(S.Execute);
    RS(string(S.ExecErrorToString));
    { each switch off: the script names what it took away }
    Ps.EnableButtons := False;
    S.Script.Text := 'var b: TBitBtn; begin end.';
    RB(S.Compile);
    Ps.EnableButtons := True;
    Ps.EnableExtCtrls := False;
    S.Script.Text := 'var b: TPanel; begin end.';
    RB(S.Compile);
    Ps.EnableExtCtrls := True;
    Pf.EnableMenus := False;
    S.Script.Text := 'var b: TMainMenu; begin end.';
    RB(S.Compile);
    Pf.EnableMenus := True;
    Pf.EnableForms := False;
    S.Script.Text := 'var b: TApplication; begin end.';
    RB(S.Compile);
    Pf.EnableForms := True;
    Pg.EnableStreams := False;
    S.Script.Text := 'var b: TBitmap; begin b.SaveToStream(nil); end.';
    RB(S.Compile);
  finally
    S.Free;
    Pc.Free;
    Pg.Free;
    Ps.Free;
    Pf.Free;
  end;
end;

procedure HC_DBPlugin;
var
  S: TPSScript;
  Pc: TPSImport_Classes;
  Pd: TPSImport_DB;
begin
  S := HC_New('var p: TParams; begin p := TParams.Create; RI(p.Count); p.Free; end.');
  Pc := TPSImport_Classes.Create(nil);
  Pd := TPSImport_DB.Create(nil);
  try
    RB(S.Compile);
    TPSPluginItem(S.Plugins.Add).Plugin := Pc;
    TPSPluginItem(S.Plugins.Add).Plugin := Pd;
    RB(S.Compile);
    HC_FirstMsg(S);
    RB(S.Execute);
  finally
    S.Free;
    Pc.Free;
    Pd.Free;
  end;
end;

procedure HC_ComPlugin;
var
  S: TPSScript;
  Pc: TPSImport_Classes;
  Pd: TPSImport_ComObj;
begin
  S := HC_New('var v: Variant; begin try v := CreateOleObject(''No.Such.Object.Anywhere''); except RN(''no object''); end; end.');
  Pc := TPSImport_Classes.Create(nil);
  Pd := TPSImport_ComObj.Create(nil);
  try
    RB(S.Compile);
    TPSPluginItem(S.Plugins.Add).Plugin := Pc;
    TPSPluginItem(S.Plugins.Add).Plugin := Pd;
    RB(S.Compile);
    HC_FirstMsg(S);
    RB(S.Execute);
  finally
    S.Free;
    Pc.Free;
    Pd.Free;
  end;
end;

procedure HC_ImportPlugins;
var
  S: TPSScript;
  Pc: TPSImport_Classes;
  Pv: TPSImport_Controls;
  Pf: TPSImport_Forms;
  Pd: TPSImport_Dialogs;
  Pi: TPSImport_IniFiles;
  Pr: TPSImport_Registry;
begin
  S := HC_New('var d: TOpenDialog; i: TMemIniFile; r: TRegistry; begin d := TOpenDialog.Create(nil); d.Title := ''t''; RS(d.Title); d.Free; r := TRegistry.Create; if r.RootKey <> 0 then RN(''key''); r.Free; end.');
  Pc := TPSImport_Classes.Create(nil);
  Pv := TPSImport_Controls.Create(nil);
  Pf := TPSImport_Forms.Create(nil);
  Pd := TPSImport_Dialogs.Create(nil);
  Pi := TPSImport_IniFiles.Create(nil);
  Pr := TPSImport_Registry.Create(nil);
  try
    TPSPluginItem(S.Plugins.Add).Plugin := Pc;
    TPSPluginItem(S.Plugins.Add).Plugin := Pv;
    TPSPluginItem(S.Plugins.Add).Plugin := Pf;
    TPSPluginItem(S.Plugins.Add).Plugin := Pd;
    TPSPluginItem(S.Plugins.Add).Plugin := Pi;
    TPSPluginItem(S.Plugins.Add).Plugin := Pr;
    RB(S.Compile);
    HC_FirstMsg(S);
    RB(S.Execute);
  finally
    S.Free;
    Pc.Free;
    Pv.Free;
    Pf.Free;
    Pd.Free;
    Pi.Free;
    Pr.Free;
  end;
end;

{ uPSI_Mask, around the generated Mask: its TMaskEdit on StdCtrls' TCustomEdit, the routines of MaskUtils }
procedure HC_MaskPlugin;
var
  S: TPSScript;
  Pc: TPSImport_Classes;
  Pg: TPSImport_Controls;
  Ps: TPSImport_StdCtrls;
  Pf: TPSImport_Forms;
  Pm: TPSImport_Mask;
begin
  S := HC_New('var f: TForm; e: TMaskEdit; begin f := TForm.CreateNew(nil, 0); e := TMaskEdit.Create(f); e.Parent := f;' +
    ' e.EditMask := ''000;1;_''; e.Text := ''12''; RS(e.Text); RS(e.EditText); if e.IsMasked then RN(''masked''); f.Free;' +
    ' RS(FormatMaskText(''000-00;1;_'', ''12345'')); RS(DefaultBlank); end.');
  Pc := TPSImport_Classes.Create(nil);
  Pg := TPSImport_Controls.Create(nil);
  Ps := TPSImport_StdCtrls.Create(nil);
  Pf := TPSImport_Forms.Create(nil);
  Pm := TPSImport_Mask.Create(nil);
  try
    TPSPluginItem(S.Plugins.Add).Plugin := Pc;
    TPSPluginItem(S.Plugins.Add).Plugin := Pg;
    TPSPluginItem(S.Plugins.Add).Plugin := Pf;
    TPSPluginItem(S.Plugins.Add).Plugin := Ps;
    TPSPluginItem(S.Plugins.Add).Plugin := Pm;
    RB(S.Compile);
    HC_FirstMsg(S);
    RB(S.Execute);
    RS(string(S.ExecErrorToString));
  finally
    S.Free;
    Pc.Free;
    Pg.Free;
    Ps.Free;
    Pf.Free;
    Pm.Free;
  end;
end;

var
  HC_TypesWhich: Integer = 0;

function HC_TypesOnly(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  { a type another import would have declared is declared here, whichever comes alone }
  Result := Name = 'SYSTEM';
  if not Result then
    Exit;
  SIRegister_Std(Sender);
  case HC_TypesWhich of
    0: SIRegister_Controls_TypesAndConsts(Sender);
    1: SIRegister_Forms_TypesAndConsts(Sender);
  end;
end;

procedure HC_TypesAlone;
var
  C: TPSPascalCompiler;
begin
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := HC_TypesOnly;
    HC_TypesWhich := 0;
    RB(C.Compile('var h: HWND; d: HDC; t: THandle; begin end.'));
  finally
    C.Free;
  end;
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := HC_TypesOnly;
    HC_TypesWhich := 1;
    RB(C.Compile('var h: HWND; c: THelpContext; begin end.'));
  finally
    C.Free;
  end;
end;

procedure HC_Aliases;
var
  c: TComponent;
begin
  { the old names still make working objects }
  c := TIFPS3CompExec.Create(nil);
  RB(c is TPSScript);
  c.Free;
  c := TIFPS3DebugCompExec.Create(nil);
  RB(c is TPSScriptDebugger);
  c.Free;
  c := TIFPS3Plugin.Create(nil);
  RB(c is TPSPlugin);
  c.Free;
  c := TIFPS3DllPlugin.Create(nil);
  RB(c is TPSDllPlugin);
  c.Free;
  c := TIFPS3CE_Std.Create(nil);
  RB(c is TPSImport_Classes);
  c.Free;
  c := TIFPS3CE_DateUtils.Create(nil);
  RB(c is TPSImport_DateUtils);
  c.Free;
  c := TIFPS3CE_DB.Create(nil);
  RB(c is TPSImport_DB);
  c.Free;
  c := TIFPS3CE_ComObj.Create(nil);
  RB(c is TPSImport_ComObj);
  c.Free;
  c := TIFPS3CE_Forms.Create(nil);
  RB(c is TPSImport_Forms);
  c.Free;
  c := TIFPS3CE_Controls.Create(nil);
  RB(c is TPSImport_Controls);
  c.Free;
  c := TIFPS3CE_StdCtrls.Create(nil);
  RB(c is TPSImport_StdCtrls);
  c.Free;
end;

{ ---- TPSScriptDebugger ---- }

const
  HC_DSrc = 'var g: Integer;'#13#10 + { 1 }
    'procedure Q(a: Integer);'#13#10 + { 2 }
    'var l: Integer;'#13#10 + { 3 }
    'begin'#13#10 + { 4 }
    '  l := a + 1;'#13#10 + { 5 }
    '  RI(l);'#13#10 + { 6 }
    'end;'#13#10 + { 7 }
    'begin'#13#10 + { 8 }
    '  g := 7;'#13#10 + { 9 }
    '  Q(1);'#13#10 + { 10 }
    '  RI(g);'#13#10 + { 11 }
    'end.'; { 12 }

procedure HC_BreakList;
var
  D: TPSScriptDebugger;
begin
  D := HC_NewD('begin end.');
  try
    RI(D.BreakPointCount);
    RB(D.HasBreakPoint('main', 3));
    D.SetBreakPoint('main', 3);
    D.SetBreakPoint('main', 3); { twice is once }
    D.SetBreakPoint('main', 4);
    D.SetBreakPoint('other', 3);
    RI(D.BreakPointCount);
    RB(D.HasBreakPoint('main', 3));
    RB(D.HasBreakPoint('main', 5));
    RB(D.HasBreakPoint('none', 3));
    RS(string(D.BreakPoint[0].FileName));
    RI(D.BreakPoint[1].Line);
    RB(D.BreakPoint[2].FileNameHash = MakeHash('other'));
    D.ClearBreakPoint('main', 99); { none there }
    D.ClearBreakPoint('none', 3);
    RI(D.BreakPointCount);
    D.ClearBreakPoint('main', 3);
    RI(D.BreakPointCount);
    RB(D.HasBreakPoint('main', 3));
    D.ClearBreakPoints;
    RI(D.BreakPointCount);
    D.SetBreakPoint('main', 1); { left for the destructor }
  finally
    D.Free;
  end;
end;

procedure HC_BreakRename;
var
  D: TPSScriptDebugger;
begin
  D := HC_NewD('begin end.');
  try
    { the main file's new name takes its breakpoints; one already there under the new name goes }
    D.MainFileName := 'a';
    D.SetBreakPoint('a', 1);
    D.SetBreakPoint('b', 2);
    D.SetBreakPoint('c', 3);
    D.MainFileName := 'a';
    RI(D.BreakPointCount);
    D.MainFileName := 'b';
    RS(string(D.MainFileName));
    RI(D.BreakPointCount);
    RB(D.HasBreakPoint('b', 1));
    RB(D.HasBreakPoint('b', 2));
    RB(D.HasBreakPoint('a', 1));
    RB(D.HasBreakPoint('c', 3));
  finally
    D.Free;
  end;
end;

procedure HC_BreakRun;
var
  D: TPSScriptDebugger;
begin
  D := HC_NewD(HC_DSrc);
  try
    D.OnBreakpoint := HC_Ev.Breakp;
    D.OnLineInfo := HC_Ev.LineInfo;
    D.SetBreakPoint('main', 6);
    D.SetBreakPoint('main', 11);
    D.SetBreakPoint('other', 9); { another file }
    RB(D.Compile);
    RB(D.Execute);
    RN(HC_Log);
    { a second run meets them again }
    HC_Log := '';
    D.ClearBreakPoint('main', 6);
    RB(D.Execute);
    RN(HC_Log);
  finally
    D.Free;
  end;
end;

procedure HC_BreakIdle;
var
  D: TPSScriptDebugger;
begin
  D := HC_NewD(HC_DSrc);
  try
    D.OnBreakpoint := HC_Ev.Breakp;
    D.OnIdle := HC_Ev.Idle;
    D.SetBreakPoint('main', 9);
    RB(D.Compile);
    { at the break: into Q, over the rest }
    HC_Actions := 'SSOOR';
    RB(D.Execute);
    RN(HC_Log);
    HC_Log := '';
    HC_Actions := 'T';
    HC_StopAt := 11;
    RB(D.Execute);
    RN(HC_Log);
    HC_Log := '';
    HC_Actions := 'X';
    RB(D.Execute);
    RN(HC_Log);
    RB(D.Running);
  finally
    D.Free;
  end;
end;

procedure HC_BreakNoIdle;
var
  D: TPSScriptDebugger;
begin
  { nobody waits: the run goes on }
  D := HC_NewD(HC_DSrc);
  try
    D.OnBreakpoint := HC_Ev.Breakp;
    D.SetBreakPoint('main', 9);
    RB(D.Compile);
    RB(D.Execute);
    RN(HC_Log);
  finally
    D.Free;
  end;
end;

procedure HC_DebugCalls;
var
  D: TPSScriptDebugger;

  procedure Try1(n: Integer);
  begin
    try
      case n of
        0: D.Pause;
        1: D.Resume;
        2: D.StepInto;
        3: D.StepOver;
        4: D.StepTo(3);
      end;
      RN('ok');
    except
      on E: Exception do
        RN(E.Message);
    end;
  end;

var
  i: Integer;
begin
  D := HC_NewD('begin end.');
  try
    { nothing loaded }
    for i := 0 to 4 do
      Try1(i);
    RB(D.Compile);
    { loaded: the steps are taken, a pause and a resume are not }
    for i := 0 to 4 do
      Try1(i);
  finally
    D.Free;
  end;
end;

procedure HC_VarsAtBreak;
var
  D: TPSScriptDebugger;
begin
  D := HC_NewD('type TR = record N: Integer; S: string; end;'#13#10'var g: Integer; r: TR;'#13#10'procedure Q(a: Integer);'#13#10'var l: Integer;'#13#10'begin'#13#10'  l := a + 1;'#13#10'  RI(l);'#13#10'end;'#13#10'begin'#13#10'  g := 7;'#13#10'  r.N := 3;'#13#10'  Q(1);'#13#10'end.');
  try
    D.OnBreakpoint := HC_Ev.Breakp;
    D.SetBreakPoint('main', 7);
    RB(D.Compile);
    HC_VarAtBreak := 'l';
    RB(D.Execute);
    HC_VarAtBreak := 'L';
    RB(D.Execute);
    HC_VarAtBreak := 'a';
    RB(D.Execute);
    HC_VarAtBreak := 'g';
    RB(D.Execute);
    HC_VarAtBreak := 'nosuch';
    RB(D.Execute);
    HC_VarAtBreak := 'r';
    RB(D.Execute);
    HC_VarAtBreak := 'r.N';
    RB(D.Execute);
    HC_VarAtBreak := 'nosuch.N';
    RB(D.Execute);
    RN(HC_Log);
    { with nothing running }
    RS(string(D.GetVarContents('g')));
    RS(string(D.GetVarContents('nosuch')));
  finally
    D.Free;
  end;
end;

var
  HC_ValueLog: string = '';

type
  THC_ValueEv = class
  public
    procedure Brk(Sender: TObject; const FileName: TbtString; Position, Row, Col: Cardinal);
  end;

procedure THC_ValueEv.Brk(Sender: TObject; const FileName: TbtString; Position, Row, Col: Cardinal);
var
  D: TPSScriptDebugger;
  p: PInteger;

  procedure Show(const Name: TbtString);
  begin
    p := D.GetVarValue(Name);
    if p = nil then
      HC_ValueLog := HC_ValueLog + string(Name) + '=nil '
    else
      HC_ValueLog := HC_ValueLog + string(Name) + '=' + IntToStr(p^) + ' ';
  end;

begin
  D := TPSScriptDebugger(Sender);
  Show('l');
  Show('A');
  Show('g');
  Show('nosuch');
  Show('r.N');
end;

procedure HC_ValuesAtBreak;
var
  D: TPSScriptDebugger;
  V: THC_ValueEv;
begin
  HC_ValueLog := '';
  V := THC_ValueEv.Create;
  D := HC_NewD('type TR = record N: Integer; end;'#13#10'var g: Integer; r: TR;'#13#10'procedure Q(a: Integer);'#13#10'var l: Integer;'#13#10'begin'#13#10'  l := a + 1;'#13#10'  RI(l);'#13#10'end;'#13#10'begin'#13#10'  g := 7;'#13#10'  r.N := 3;'#13#10'  Q(1);'#13#10'end.');
  try
    D.OnBreakpoint := V.Brk;
    D.SetBreakPoint('main', 7);
    RB(D.Compile);
    RB(D.Execute);
    RN(HC_ValueLog);
  finally
    D.Free;
    V.Free;
  end;
end;

procedure HC_LineInfoNames;
var
  D: TPSScriptDebugger;
begin
  { a position without a file name is the main file's }
  D := HC_NewD('begin'#13#10'  RI(1);'#13#10'end.');
  try
    D.MainFileName := 'mine';
    D.OnLineInfo := HC_Ev.LineInfo;
    RB(D.Compile);
    RB(D.Execute);
    RN(HC_Log);
    { through the preprocessor it has one }
    HC_Log := '';
    D.UsePreProcessor := True;
    RB(D.Compile);
    RB(D.Execute);
    RN(HC_Log);
  finally
    D.Free;
  end;
end;

procedure HC_LineInfoStop;
var
  D: TPSScriptDebugger;
begin
  { a handler that stops: the row does not run, its breakpoint is not reached }
  D := HC_NewD(HC_DSrc);
  try
    D.OnLineInfo := HC_Ev.LineInfo;
    D.OnBreakpoint := HC_Ev.Breakp;
    D.SetBreakPoint('main', 11);
    HC_StopAt := 11;
    RB(D.Compile);
    RB(D.Execute);
    RN(HC_Log);
  finally
    D.Free;
  end;
end;

{ ---- TPSScriptExtension ---- }

procedure HC_XWire(X: TPSScriptExtension);
var
  Pc: TPSImport_Classes;
begin
  Pc := TPSImport_Classes.Create(X);
  TPSPluginItem(X.Plugins.Add).Plugin := Pc;
end;

procedure HC_XCompile;
var
  X: TPSScriptExtension;
begin
  X := HC_NewX('begin RI(1); end.');
  try
    X.OnScriptChance := HC_Ev.ScriptChanged;
    RB(X.NeedCompiling);
    X.CompileIfNeeded;
    RB(X.NeedCompiling);
    RB(X.Execute);
    { unchanged text: no compile, runs }
    RB(X.Execute);
    X.Script.Text := 'begin RI(2); end.';
    RN(HC_Log);
    RB(X.NeedCompiling);
    { Execute compiles what changed }
    RB(X.Execute);
    RB(X.NeedCompiling);
    { and a text that does not compile stays to be compiled }
    X.Script.Text := 'begin nope; end.';
    RB(X.Execute);
    RB(X.NeedCompiling);
    X.CompileIfNeeded;
    RB(X.NeedCompiling);
  finally
    X.Free;
  end;
end;

procedure HC_XUnderRun;
var
  X: TPSScriptExtension;
begin
  X := HC_NewX('begin RI(1); RunAgain; RI(2); end.');
  try
    RB(X.Compile);
    RB(X.Execute);
  finally
    X.Free;
  end;
end;

procedure HC_XEvents;
var
  X: TPSScriptExtension;
begin
  X := HC_NewX('procedure A(Sender: TObject); begin end; begin RaiseException(erCustomError, ''oops''); end.');
  try
    HC_XWire(X);
    X.OnBeforeCleanUp := HC_Ev.Cleanup;
    X.OnVerifyProc := HC_Ev.Verify;
    RB(X.Compile);
    X.OnException := HC_Ev.OnExc;
    RB(X.Execute);
    X.OnException := nil;
    RN(HC_Log);
    { a host's refusal of a routine }
    HC_Log := '';
    HC_NoVerify := 'A';
    RB(X.Compile);
    RN(HC_Log);
    HC_NoVerify := '';
    { a cleanup that says no }
    HC_Log := '';
    X.OnBeforeCleanUp := HC_Ev.CleanupNo;
    RB(X.Compile);
    RN(HC_Log);
  finally
    X.Free;
  end;
end;

procedure HC_XExcOnCompile;
var
  X: TPSScriptExtension;
begin
  X := HC_NewX('begin end.');
  try
    X.OnException := HC_Ev.OnExc;
    RB(X.Compile);
    RN(HC_Log);
    RB(X.Execute);
    RN(HC_Log);
  finally
    X.Free;
  end;
end;

function HC_Has(L: TStrings; const S: string): Boolean;
begin
  Result := L.IndexOf(S) >= 0;
end;

const
  HC_ValSrc = 'type TRec = record F1: Integer; S2: string; end;'#13#10 +
    'TBox = record Inner: TRec; end;'#13#10 +
    'const CC = 3;'#13#10 +
    'var GI: Integer; GR: TBox; GL: TStringList; GC: TComponent;'#13#10 +
    'function FR(var a: Integer; const s: string; b: Integer): TStringList;'#13#10 +
    'var LOC: TStringList; LR: TRec;'#13#10 +
    'begin'#13#10 +
    '  Result := nil;'#13#10 +
    'end;'#13#10 +
    'procedure PX(pl: TStringList; pr: TRec);'#13#10 +
    'begin'#13#10 +
    'end;'#13#10 +
    'procedure PN;'#13#10 +
    'begin'#13#10 +
    'end;'#13#10 +
    'begin'#13#10 +
    'end.';

{ what GetValueDefs finds under this nest }
procedure HC_Defs(const Nest: string; ScriptPos: Integer; const Names: array of string);
var
  X: TPSScriptExtension;
  Items, Ins: TStringList;
  i: Integer;
begin
  X := HC_NewX(HC_ValSrc);
  Items := TStringList.Create;
  Ins := TStringList.Create;
  try
    HC_XWire(X);
    X.GetValueDefs(Items, Ins, TbtString(Nest), ScriptPos);
    RB(Items.Count = Ins.Count);
    RB(Items.Count > 0);
    for i := Low(Names) to High(Names) do
      RB(HC_Has(Ins, Names[i]));
    { each item says what it is }
    for i := 0 to Items.Count - 1 do
      if SameText(Ins[i], Names[0]) then
        RS(HC_Norm(Items[i]));
  finally
    Ins.Free;
    Items.Free;
    X.Free;
  end;
end;

procedure HC_DefsAll;
begin
  HC_Defs('', 0, ['GI', 'FR', 'PN', 'CC', 'TRec', 'RI', 'GL', 'TStringList']);
end;

procedure HC_DefsItems;
var
  X: TPSScriptExtension;
  Items, Ins: TStringList;
  i: Integer;
begin
  { the items' text, the script's own names; nothing named !... }
  X := HC_NewX(HC_ValSrc);
  Items := TStringList.Create;
  Ins := TStringList.Create;
  try
    HC_XWire(X);
    X.GetValueDefs(Items, Ins);
    for i := 0 to Ins.Count - 1 do
      if (Ins[i] = 'GI') or (Ins[i] = 'FR') or (Ins[i] = 'PN') or (Ins[i] = 'CC') or (Ins[i] = 'TBox') or (Ins[i] = 'RI') then
        RS(HC_Norm(Items[i]));
    for i := 0 to Ins.Count - 1 do
      if Copy(Ins[i], 1, 1) = '!' then
        RS(Ins[i]);
    { the helper's lists are not touched by a later compile }
    i := Items.Count;
    X.Compile;
    RB(Items.Count = i);
  finally
    Ins.Free;
    Items.Free;
    X.Free;
  end;
end;

procedure HC_DefsNil;
var
  X: TPSScriptExtension;
  L: TStringList;
begin
  { no lists: nothing to fill, the compile still runs }
  X := HC_NewX(HC_ValSrc);
  L := TStringList.Create;
  try
    HC_XWire(X);
    X.GetValueDefs(nil, nil);
    RB(not X.NeedCompiling);
    X.GetValueDefs(L, nil);
    RI(L.Count);
  finally
    L.Free;
    X.Free;
  end;
end;

procedure HC_DefsRec;
begin
  HC_Defs('GR', 0, ['Inner']);
end;

procedure HC_DefsRecRec;
begin
  HC_Defs('GR.Inner', 0, ['F1', 'S2']);
end;

procedure HC_DefsClass;
begin
  HC_Defs('GL', 0, ['Add', 'Count', 'Create', 'Sorted', 'Free']);
end;

procedure HC_DefsClassOfMethod;
begin
  { a method's result, a function's }
  HC_Defs('FR', 0, ['Add', 'Count']);
end;

procedure HC_DefsType;
begin
  HC_Defs('TStringList', 0, ['Add', 'Count']);
end;

procedure HC_DefsProp;
begin
  { a property's class, a method's result }
  HC_Defs('GC.Owner', 0, ['Name', 'Owner', 'Tag']);
end;

procedure HC_DefsMethod;
begin
  HC_Defs('GC.FindComponent', 0, ['Name', 'Owner']);
end;

procedure HC_DefsChain;
begin
  { further along a property, a record's field }
  HC_Defs('GC.Owner.Owner', 0, ['Name', 'Owner']);
end;

procedure HC_DefsChainEnd;
var
  X: TPSScriptExtension;
  Items, Ins: TStringList;
begin
  { a chain that ends in what has no members }
  X := HC_NewX(HC_ValSrc);
  Items := TStringList.Create;
  Ins := TStringList.Create;
  try
    HC_XWire(X);
    X.GetValueDefs(Items, Ins, 'GR.Inner.F1');
    RI(Items.Count);
    X.GetValueDefs(Items, Ins, 'GR.Inner.Nope');
    RI(Items.Count);
    X.GetValueDefs(Items, Ins, 'GC.Owner.Nope');
    RI(Items.Count);
  finally
    Ins.Free;
    Items.Free;
    X.Free;
  end;
end;

procedure HC_DefsParam;
begin
  { a routine's parameter of a class }
  HC_Defs('pl', 1000, ['Add', 'Count']);
end;

procedure HC_DefsParamRec;
begin
  HC_Defs('pr', 1000, ['F1', 'S2']);
end;

procedure HC_DefsLocal;
begin
  { a routine's local, its parameter, from a place behind its head }
  HC_Defs('LOC', 1000, ['Add']);
end;

procedure HC_DefsLocalRec;
begin
  HC_Defs('LR', 1000, ['F1', 'S2']);
end;

procedure HC_DefsAllAtPlace;
begin
  HC_Defs('', 1000, ['LOC', 'LR', 'a', 's', 'b', 'GI', 'pl', 'pr']);
end;

procedure HC_DefsNone;
var
  X: TPSScriptExtension;
  Items, Ins: TStringList;
begin
  { what is not there, what has no members }
  X := HC_NewX(HC_ValSrc);
  Items := TStringList.Create;
  Ins := TStringList.Create;
  try
    HC_XWire(X);
    X.GetValueDefs(Items, Ins, 'NOSUCH');
    RI(Items.Count);
    X.GetValueDefs(Items, Ins, 'GI');
    RI(Items.Count);
    X.GetValueDefs(Items, Ins, 'PN');
    RI(Items.Count);
    X.GetValueDefs(Items, Ins, 'GR.Nope');
    RI(Items.Count);
    X.GetValueDefs(Items, Ins, 'GL.Nope');
    RI(Items.Count);
    X.GetValueDefs(Items, Ins, 'GL.Strings');
    RI(Items.Count);
    X.GetValueDefs(Items, Ins, 'NOSUCH', 1000);
    RI(Items.Count);
  finally
    Ins.Free;
    Items.Free;
    X.Free;
  end;
end;

procedure HC_DefsOfRegFunc;
var
  X: TPSScriptExtension;
  Items, Ins: TStringList;
begin
  { the result of a function the host registered }
  X := HC_NewX('begin end.');
  Items := TStringList.Create;
  Ins := TStringList.Create;
  try
    HC_XWire(X);
    X.OnCompile := HC_Ev.CompList;
    X.GetValueDefs(Items, Ins, 'RI');
    RI(Items.Count);
    X.GetValueDefs(Items, Ins, 'HOSTLIST');
    RB(HC_Has(Ins, 'Add'));
  finally
    Ins.Free;
    Items.Free;
    X.Free;
  end;
end;

{ ---- bound events ---- }

const
  HC_XSrc = 'procedure Foo(Sender: TObject);'#13#10'begin'#13#10'  RN(''Foo'');'#13#10'end;'#13#10 +
    'procedure Foo2(Sender: TObject);'#13#10'begin'#13#10'  RN(''Foo2'');'#13#10'end;'#13#10 +
    'procedure Other(a: Integer; b: Integer; c: Integer; d: Integer);'#13#10'begin'#13#10'end;'#13#10 +
    'begin'#13#10'end.';

procedure HC_XBind;
var
  X: TPSScriptExtension;
  T: THC_Target;
  L: TStringList;
begin
  X := HC_NewX(HC_XSrc);
  T := THC_Target.Create(nil);
  L := TStringList.Create;
  try
    HC_XWire(X);
    RB(X.Compile);
    { what the script offers }
    RI(X.MethodList.ProcCount);
    RS(string(X.MethodList.Procs[0].Name));
    RI(X.MethodList.ProcIndexOf('foo2'));
    RI(X.MethodList.ProcIndexOf('nosuch'));
    X.MethodList.ListEventsName('TNotifyEvent', L);
    RS(L.Text);
    X.MethodList.ListEventsName('NoSuchType', L);
    RI(L.Count);
    X.MethodList.ListEventsName('TNotifyEvent', nil);
    { nothing bound }
    RS(string(X.ProcName[T, 'OnFoo']));
    RI(X.MethodList.MethodCount);
    { bound by name, in any case of the property }
    X.ProcName[T, 'OnFoo'] := 'Foo';
    RI(X.MethodList.MethodCount);
    RS(string(X.ProcName[T, 'onfoo']));
    RI(X.MethodList.methodIndexOf(T, 'ONFOO'));
    RI(X.MethodList.methodIndexOf(T, ''));
    RI(X.MethodList.methodIndexOf(T, 'OnBar'));
    RB(X.MethodList.Methods[0].Instance = T);
    RS(string(X.MethodList.Methods[0].PropName));
    { filled at the next run }
    RB(Assigned(T.OnFoo));
    RB(X.Execute);
    RB(Assigned(T.OnFoo));
    T.OnFoo(T);
    { another routine }
    X.ProcName[T, 'OnFoo'] := 'Foo2';
    X.FillMethods;
    T.OnFoo(T);
    RS(string(X.ProcName[T, 'OnFoo']));
    { unbound: the event is cleared }
    X.ProcName[T, 'OnFoo'] := '';
    RB(Assigned(T.OnFoo));
    RI(X.MethodList.MethodCount);
    X.ProcName[T, 'OnFoo'] := '';
    { all of an object's }
    X.ProcName[T, 'OnFoo'] := 'Foo';
    X.ProcName[T, 'OnBoom'] := 'Foo2';
    RI(X.MethodList.MethodCount);
    X.FillMethods;
    X.RemoveObjEvents(T);
    RI(X.MethodList.MethodCount);
    RB(Assigned(T.OnFoo));
    RB(Assigned(T.OnBoom));
  finally
    L.Free;
    X.Free;
    T.Free;
  end;
end;

procedure HC_XBindRecompile;
var
  X: TPSScriptExtension;
  T: THC_Target;
begin
  X := HC_NewX(HC_XSrc);
  T := THC_Target.Create(nil);
  try
    HC_XWire(X);
    RB(X.Compile);
    X.ProcName[T, 'OnFoo'] := 'Foo';
    RB(X.Execute);
    RB(Assigned(T.OnFoo));
    { the text changes: the routine's method is gone with the code }
    X.Script.Text := HC_Q('procedure Foo(Sender: TObject);'#13#10'begin'#13#10'  RN(''Foo new'');'#13#10'end;'#13#10'begin'#13#10'end.');
    RB(Assigned(T.OnFoo));
    RB(X.Compile);
    RB(Assigned(T.OnFoo));
    T.OnFoo(T);
    { a routine the new text lacks: the event stays empty }
    X.Script.Text := 'begin end.';
    RB(X.Compile);
    RB(Assigned(T.OnFoo));
    RI(X.MethodList.MethodCount);
  finally
    X.Free;
    T.Free;
  end;
end;

procedure HC_XSetCompiled;
var
  X, Y: TPSScriptExtension;
  T: THC_Target;
  D: TbtAnsiString;
begin
  X := HC_NewX(HC_XSrc);
  Y := HC_NewX('begin nope; end.');
  T := THC_Target.Create(nil);
  try
    HC_XWire(X);
    RB(X.Compile);
    X.GetCompiled(D);
    { bound by the name the loaded code has; the text is not compiled over it }
    Y.SetCompiled(D);
    RB(Y.NeedCompiling);
    Y.MethodList.AddProcedure('Foo', 'TNotifyEvent');
    Y.ProcName[T, 'OnFoo'] := 'Foo';
    Y.FillMethods;
    RB(Assigned(T.OnFoo));
    T.OnFoo(T);
    RB(Y.Execute);
    { a text change ends the loaded code }
    Y.Script.Text := 'begin RN(''text''); end.';
    RB(Y.Execute);
    RB(Assigned(T.OnFoo));
    { a bad load leaves the text to be compiled }
    try
      Y.SetCompiled('not bytecode');
    except
      on E: Exception do
        RN('refused');
    end;
    RB(Y.NeedCompiling);
    RB(Y.Execute);
    RN('|');
    { LoadExec with nothing compiled }
    Y.Script.Text := 'begin nope; end.';
    Y.Compile;
    RB(Y.LoadExec);
  finally
    X.Free;
    Y.Free;
    T.Free;
  end;
end;

procedure HC_XCodeProc;
var
  X, Y: TPSScriptExtension;
  T: THC_Target;
  D: TbtAnsiString;
begin
  { a binding whose routine only the loaded code has }
  X := HC_NewX(HC_XSrc);
  Y := HC_NewX('procedure Foo(Sender: TObject); begin end; begin end.');
  T := THC_Target.Create(nil);
  try
    HC_XWire(X);
    HC_XWire(Y);
    RB(X.Compile);
    X.GetCompiled(D);
    RB(Y.Compile);
    Y.ProcName[T, 'OnFoo'] := 'Foo';
    Y.MethodList.Methods[0].ProcName := 'Foo2';
    Y.SetCompiled(D);
    RB(Assigned(T.OnFoo));
    T.OnFoo(T);
    { a name the code does not have, and one that is the host's }
    Y.MethodList.Methods[0].ProcName := 'Nothing';
    Y.FillMethods;
    Y.MethodList.Methods[0].ProcName := 'RN';
    Y.FillMethods;
  finally
    X.Free;
    Y.Free;
    T.Free;
  end;
end;

procedure HC_XNew;
var
  X: TPSScriptExtension;
  T: THC_Target;
begin
  { the routine is not there yet: it is written into the script }
  X := HC_NewX('begin'#13#10'end.');
  T := THC_Target.Create(nil);
  try
    HC_XWire(X);
    X.OnCompile := HC_Ev.CompTypes;
    X.ProcName[T, 'OnFoo'] := 'MadeFoo';
    RS(HC_Norm(HC_Show(X.Script.Text)));
    RI(X.MethodList.MethodCount);
    RB(X.Execute);
    HC_FirstMsg(X);
    RB(Assigned(T.OnFoo));
    X.ProcName[T, 'OnBar'] := 'MadeBar';
    RS(HC_Norm(HC_Show(X.Script.Text)));
    X.ProcName[T, 'OnFun'] := 'MadeFun';
    RS(HC_Norm(HC_Show(X.Script.Text)));
    { an open array is no type a procedural type can name: no event type takes it }
    try
      X.ProcName[T, 'OnArr'] := 'MadeArr';
    except
      on E: Exception do
        RN(E.Message);
    end;
    RS(HC_Norm(HC_Show(X.Script.Text)));
    { the rest stays filled }
    RB(X.Execute);
    RB(Assigned(T.OnBar));
    RB(Assigned(T.OnFun));
  finally
    X.Free;
    T.Free;
  end;
end;

procedure HC_XNewRefused;
var
  X: TPSScriptExtension;
  T: THC_Target;
begin
  X := HC_NewX('begin'#13#10'end.');
  T := THC_Target.Create(nil);
  try
    HC_XWire(X);
    { an event with an untyped parameter cannot be written }
    try
      X.ProcName[T, 'OnUnt'] := 'MadeUnt';
    except
      on E: Exception do
        RN(E.Message);
    end;
    { the name of something else the script declares: the text stays as it was }
    X.Script.Text := HC_Q('var Clash: Integer;|begin|end.');
    try
      X.ProcName[T, 'OnFoo'] := 'Clash';
      RN('bound');
    except
      on E: Exception do
        RN(E.Message);
    end;
    RS(HC_Show(X.Script.Text));
    { a host function's name: the script's own hides it }
    X.Script.Text := HC_Q('begin|end.');
    X.ProcName[T, 'OnFoo'] := 'RI';
    RS(HC_Show(X.Script.Text));
    X.ProcName[T, 'OnFoo'] := '';
    { a routine no event type takes }
    X.Script.Text := HC_Q('procedure Wrong(a, b, c, d: Integer);|begin|end;|begin|end.');
    try
      X.ProcName[T, 'OnFoo'] := 'Wrong';
    except
      on E: Exception do
        RN(E.Message);
    end;
    RS(HC_Show(X.Script.Text));
  finally
    X.Free;
    T.Free;
  end;
end;

procedure HC_XNewHandler;
var
  X: TPSScriptExtension;
  T: THC_Target;
begin
  { the host's handler puts it in; or leaves it out }
  X := HC_NewX('begin'#13#10'end.');
  T := THC_Target.Create(nil);
  try
    HC_XWire(X);
    X.OnInsertMethod := HC_Ev.Inserted;
    X.ProcName[T, 'OnFoo'] := 'ViaHost';
    RN(HC_Log);
    RS(HC_Show(X.Script.Text));
    HC_Log := '';
    X.OnInsertMethod := HC_Ev.InsertedKeep;
    try
      X.ProcName[T, 'OnBoom'] := 'Kept';
      RN('bound');
    except
      on E: Exception do
        RN(E.Message);
    end;
    RN(HC_Log);
  finally
    X.Free;
    T.Free;
  end;
end;

procedure HC_XNewOverLoaded;
var
  X, Y: TPSScriptExtension;
  T: THC_Target;
  D: TbtAnsiString;
begin
  { a new routine ends the code SetCompiled loaded: the text is compiled first }
  X := HC_NewX('begin RN(''code''); end.');
  Y := HC_NewX('begin RN(''text''); end.');
  T := THC_Target.Create(nil);
  try
    HC_XWire(Y);
    RB(X.Compile);
    X.GetCompiled(D);
    Y.SetCompiled(D);
    RB(Y.Execute);
    Y.ProcName[T, 'OnFoo'] := 'Brand';
    RS(HC_Show(Y.Script.Text));
    RB(Y.Execute);
    RB(Assigned(T.OnFoo));
  finally
    X.Free;
    Y.Free;
    T.Free;
  end;
end;

procedure HC_XBrokenText;
var
  X: TPSScriptExtension;
  T: THC_Target;
begin
  { a text that does not compile: the binding waits for it }
  X := HC_NewX('begin nope;'#13#10'end.');
  T := THC_Target.Create(nil);
  try
    HC_XWire(X);
    X.ProcName[T, 'OnFoo'] := 'Later';
    RS(HC_Show(X.Script.Text));
    RI(X.MethodList.MethodCount);
    RB(X.NeedCompiling);
  finally
    X.Free;
    T.Free;
  end;
end;

procedure HC_XRunning;
var
  X: TPSScriptExtension;
  T: THC_Target;
begin
  { a routine is not written into the script under its run }
  X := HC_NewX('begin RI(1); end.');
  T := THC_Target.Create(nil);
  try
    HC_XWire(X);
    HC_Target := T;
    RB(X.Compile);
    X.OnLine := HC_Ev.OnLineBind;
    RB(X.Execute);
    RS(HC_Show(X.Script.Text));
  finally
    X.Free;
    T.Free;
  end;
end;

procedure HC_XFillRaises;
var
  X: TPSScriptExtension;
  T: THC_Target;
begin
  { a setter that raises: the binding stays with what it had, the exception reaches the caller }
  X := HC_NewX(HC_XSrc);
  T := THC_Target.Create(nil);
  try
    HC_XWire(X);
    RB(X.Compile);
    X.ProcName[T, 'OnBoom'] := 'Foo';
    T.Boom := True;
    try
      X.FillMethods;
      RN('filled');
    except
      on E: Exception do
        RN(E.Message);
    end;
    RB(Assigned(T.OnBoom));
    T.Boom := False;
    X.FillMethods;
    RB(Assigned(T.OnBoom));
    T.OnBoom(T);
    { the setter raises on the way out too }
    T.Boom := True;
    try
      X.RemoveObjEvents(T);
      RN('removed');
    except
      on E: Exception do
        RN(E.Message);
    end;
    T.Boom := False;
    RI(X.MethodList.MethodCount);
  finally
    X.Free;
    T.Free;
  end;
end;

procedure HC_XRetire;
var
  X: TPSScriptExtension;
  T: THC_Target;
begin
  { a routine's method retired: a setter that raises does not stop it; one that removes bindings neither }
  X := HC_NewX(HC_XSrc);
  T := THC_Target.Create(nil);
  try
    HC_XWire(X);
    RB(X.Compile);
    X.ProcName[T, 'OnBoom'] := 'Foo';
    X.FillMethods;
    T.Boom := True;
    X.ClearProcList;
    T.Boom := False;
    RB(Assigned(T.OnBoom));
    T.OnBoom := nil;
    RI(X.MethodList.MethodCount);
    X.RemoveObjEvents(T);
    RB(X.Compile);
    X.ProcName[T, 'OnFoo'] := 'Foo';
    X.ProcName[T, 'OnKill'] := 'Foo';
    X.ProcName[T, 'OnBoom'] := 'Foo';
    X.FillMethods;
    RI(X.MethodList.MethodCount);
    HC_Killer := X;
    X.ClearProcList;
    RI(X.MethodList.MethodCount);
    RB(Assigned(T.OnFoo));
    RB(Assigned(T.OnKill));
    RB(Assigned(T.OnBoom));
  finally
    HC_Killer := nil;
    X.Free;
    T.Free;
  end;
end;

procedure HC_XComponentGoes;
var
  X: TPSScriptExtension;
  T, U: THC_Target;
begin
  { a component freed: its bindings go }
  X := HC_NewX(HC_XSrc);
  T := THC_Target.Create(nil);
  U := THC_Target.Create(X); { one the extension owns }
  try
    HC_XWire(X);
    RB(X.Compile);
    X.ProcName[T, 'OnFoo'] := 'Foo';
    X.ProcName[U, 'OnFoo'] := 'Foo2';
    X.FillMethods;
    RI(X.MethodList.MethodCount);
    FreeAndNil(T);
    RI(X.MethodList.MethodCount);
    FreeAndNil(U);
    RI(X.MethodList.MethodCount);
    { and one that outlives the extension }
    T := THC_Target.Create(nil);
    X.ProcName[T, 'OnFoo'] := 'Foo';
    X.FillMethods;
    RB(Assigned(T.OnFoo));
    FreeAndNil(X);
    RB(Assigned(T.OnFoo));
  finally
    X.Free;
    T.Free;
  end;
end;

procedure HC_XList;
var
  X: TPSScriptExtension;
  T: THC_Target;
begin
  X := HC_NewX(HC_XSrc);
  T := THC_Target.Create(nil);
  try
    HC_XWire(X);
    RB(X.Compile);
    { a routine listed twice keeps one entry, its types added }
    X.MethodList.AddProcedure('Foo', 'TNOTIFYEVENT');
    X.MethodList.AddProcedure('Foo', 'TOtherEvent');
    RI(X.MethodList.Procs[X.MethodList.ProcIndexOf('Foo')].ProcType.Count);
    RB(X.MethodList.ProcCount > 0);
    { renaming a routine follows in the bindings }
    X.ProcName[T, 'OnFoo'] := 'Foo';
    X.MethodList.Procs[X.MethodList.ProcIndexOf('Foo')].Name := 'Renamed';
    RS(string(X.MethodList.Methods[0].ProcName));
    X.MethodList.Procs[X.MethodList.ProcIndexOf('Renamed')].Name := 'Renamed';
    X.ClearProcList;
    RI(X.MethodList.ProcCount);
    RI(X.MethodList.MethodCount);
    X.MethodList.ClearAll;
    RI(X.MethodList.MethodCount);
    { the property through its Fill with no routines }
    X.FillMethods;
  finally
    X.Free;
    T.Free;
  end;
end;

procedure HC_NoLeak;
var
  i: Integer;
  a: Int64;
  X: TPSScriptExtension;
  T: THC_Target;
begin
  a := 0;
  for i := 1 to 3 do
  begin
    if i = 3 then
      a := HeapBytes;
    X := HC_NewX(HC_XSrc);
    T := THC_Target.Create(nil);
    try
      { no routine bound to an event here: its method record stays by design, uPSRuntime.pas:13619 }
      HC_XWire(X);
      X.Compile;
      X.Execute;
      X.SetBreakPoint('main', 3);
      X.Script.Text := HC_XSrc;
      X.Execute;
      X.GetValueDefs(nil, nil);
      X.UsePreProcessor := True;
      X.MainFileName := 'main';
      X.Compile;
      X.Execute;
    finally
      X.Free;
      T.Free;
    end;
    GOut := '';
    HC_Log := '';
  end;
  RI(HeapBytes - a);
end;

{ InsertMethod: where a routine goes }
var
  HC_InsSrc: string;
  HC_InsTop: Boolean;

procedure HC_InsRun;
var
  X: TPSScriptExtension;
begin
  X := HC_NewX(HC_InsSrc);
  try
    try
      X.MethodList.InsertMethod('procedure NEWP;'#13#10'begin end;', HC_InsTop);
      RN(HC_Show(X.Script.Text));
    except
      on E: Exception do
        RN('#E:' + E.Message);
    end;
  finally
    X.Free;
  end;
end;

procedure HC_InsLead;
var
  X: TPSScriptExtension;
begin
  { what stands before the routine's head in the text put in }
  X := HC_NewX('procedure NEWP;|begin|end;|begin|end.');
  try
    X.MethodList.InsertMethod('x y procedure NEWP;'#13#10'begin end;');
    RN(HC_Show(X.Script.Text));
    X.MethodList.InsertMethod('nothing of the kind');
    RN(HC_Show(X.Script.Text));
    X.MethodList.InsertMethod('procedure (a: Integer);');
    RN(HC_Show(X.Script.Text));
  finally
    X.Free;
  end;
end;

procedure HCI(const Name, Src, Want: string; OnTop: Boolean = False);
begin
  HC_InsSrc := Src;
  HC_InsTop := OnTop;
  P(Name, HC_InsRun, Want);
end;

{$ENDIF}

procedure Sec_hostcomp;
begin
  Section('hostcomp');
  {$IFNDEF FPC}
  HC_Ev := THC_Ev.Create;
  { TPSScript }
  P('script: a load the executor refuses', HC_LoadRefused, 'F,erCannotImport,NOTATRUN,F,erCannotImport,T,F,erCannotImport,Cannot Import NOTATRUN');
  P('script: the host refuses in the event', HC_CompRefuses, 'F,1,[Error] System(1:1): said no');
  P('script: Script and Defines take copies', HC_Lists, '1,T,3,T,MINE\0D\0A');
  P('script: the defaults', HC_About, 'T,T,T,T,F,F,F,T,T,,T,T');
  P('script: compile and execute, again and again', HC_CompileExecute, 'F,|,T,0,T,1,T,|,2,T,|,T,1,T,|,2,T,|,T,77,T');
  P('script: messages', HC_CompileErrors, 'F,1,[Error] (2:7): Unknown identifier ''nope'',T,F,T,0,1,T');
  P('script: the compiler options', HC_Options, 'F,F,T,F,F,T,F,F,1,[Error] (1:1): ''BEGIN'' expected,T,0,T,9,2,T,|,T,2,T');
  P('script: events in order', HC_EventOrder, '1,[OnExecImport][OnCompImport][OnCompile][OnExecute][OnAfterExecute]');
  P('script: OnLine', HC_OnLineEvents, '1,2,T,|,lllllllllll,T,1,2');
  P('script: under a run', HC_UnderRun, '1,C:Script engine already running,E:Script engine already running,S:Script engine already running,L:Script engine already running,2');
  P('script: Stop not running', HC_StopNotRunning, 'Not running,Not running');
  P('script: GetCompiled, SetCompiled', HC_GetSet, 'Script is not compiled,T,5,T,5,T,refused,F');
  P('script: LoadExec', HC_LoadExecCalls, 'F,T,T,T,F,1,T');
  P('script: SuppressLoadData', HC_Suppress, 'T,0,1,T,1');
  P('script: SuppressLoadData without the preprocessor', HC_SuppressPlain, 'T,0,1,T,1');
  P('script: i100 the load error among the messages', HC_LoadMessage, 'F,1,[Error] (0:0): Cannot Import NOTATRUN,' +
    'F,1,[Error] (0:0): Cannot Import NOTATRUN,F,1,[Error] (0:0): Cannot Import FindWindowA from user32.dll2,T,0');
  P('script: SuppressLoadData, nothing compiled', HC_SuppressNothing, 'F,Script is not compiled');
  P('script: AddFunction and the variables', HC_Adds, 'T,T,T,T,T,T,T,T,T,0,F,F,F,F,F,F,F,Unable to find variable,Unable to find variable,134,3,4,T,4,T,3,T');
  P('script: nothing added outside the event', HC_AddOutside, 'F,F,F,F');
  P('script: nothing added after a refused compile', HC_AddAfterRefused, 'F,F');
  P('script: bad things added in the event', HC_AddBadThings, 'EPSCompilerException,EPSCompilerException,EPSCompilerException,EPSCompilerException,T,0');
  P('script: SetVarToInstance', HC_InstanceSet, 'T,T,0,T,F,0,T,from script\0D\0A');
  P('script: ExecuteFunction, GetProcMethod', HC_Fn, 'T,n12,n12,m13,m13,Unknown procedure,[OnExecute][OnAfterExecute][OnExecute][OnAfterExecute][OnExecute],T,PR,T');
  P('script: FindBaseType, FindNamedType', HC_Types, 'T,T,T,F,T,F');
  P('script: the error''s details', HC_ExecErrors, 'T,ErNoError,F,erCustomError,boom,boom,T,T,T,3,3,,T,F,0,0,0,,boom');
  P('script: events around an error', HC_EventsOnError, 'T,1,F,[OnExecute][OnAfterExecute],boom,F,F,[OnExecute][OnAfterExecute]');
  P('script: the error''s place through the preprocessor', HC_ErrorPreproc, 'T,F,2,3,main.pas');
  P('script: Execute after an error starts over', HC_RunAfterErr, 'T,1,F,|,1,F,|,erCustomError');
  P('script: TranslatePositionPos, TranslatePositionRC', HC_Translate, 'T,T,9,main.pas,T,2,3,F,F');
  P('script: notification variant', HC_Notif, 'T,T,T,T,T,T,T,T,T,5,8,T,[get NV][set NV][get NV],8');
  P('script: notification variant without handlers', HC_NotifNoHandler, 'T,T,T,T,T,T,T,T,T,read raised,write raised,after,T,No Error');
  P('script: OnVerifyProc', HC_VerifyProc, 'T,[Main Proc:0][A:0 @LONGINT][B:LONGINT],F,[Main Proc:0][A:0 @LONGINT][B:LONGINT],1,[Hint] (1:46): Variable ''Result'' never used');
  P('script: uses, OnCompUses', HC_Uses, 'F,1,[Error] (1:6): Unit ''NoUnit'' not found or contains errors,F,[OnCompUses:NOUNIT],1,[Error] (1:6): Unit ''NoUnit'' not found or contains errors,T,[OnCompUses:YESUNIT],1,T');
  P('script: uses, OnFindUnknownFile', HC_UnitFile, 'T,0,[find MYUNIT],4,T,|,F,[find OTHERUNIT],1,[Error] (1:6): Unit ''OtherUnit'' not found or contains errors,T,5,T,F,2,[Error] MYUNIT(4:7): Unknown identifier ''nope'',[Error] main(' + '1:6): Unit ''MyUnit'' not found or contains errors,F,2,[Error] MyUnit(4:7): Unknown identifier ''nope'',[Error] (1:6): Unit ''MyUnit'' not found or contains errors');
  P('script: preprocessor events', HC_Preproc, 'T,[dir I][need main>x.inc][dir IFDEF][dir ELSE][dir ENDIF][dir BOGUS][unk BOGUS],1,T,|,T,2,T,T');
  P('script: preprocessor refusals', HC_PreprocRefused, 'Unable to find file ''x.inc'' used from ''main'',Unable to find file ''x.inc'' used from ''main'',[need main>x.inc]');
  { plugins }
  P('plugin: order of the calls', HC_PluginOrder, 'T,[a ExecImport1][b ExecImport1][a ExecImport2][b ExecImport2][a ExecOnUses][b ExecOnUses][a CompOnUses][b CompOnUses][a CompileImport1][b CompileImport1][a CompileImport2][b Compi' + 'leImport2],[a ExecImport1][b ExecImport1][a ExecImport2][b ExecImport2][a ExecOnUses][b ExecOnUses],1,T');
  P('plugin: items and the collection', HC_PluginItem, '<nil>,MyPlugin,T,T,EConvertError,T,1,T,1,0,0');
  P('plugin: TPSCustomPlugin', HC_CustomPlugin, 'T,,T,[plug exec ev][plug exec ev][plug ev][plug ev][plug ev][plug ev]');
  P('plugin: TPSDllPlugin', HC_DllPlugin, 'F,T,0,called,T,No Error');
  P('plugin: uPSComponent_Default', HC_DefaultPlugins, 'T,T,T,0,1,36526,T,F,F,T');
  { a library registers the libraries whose classes it names: TForm.Menu is a TMainMenu, so Menus stays with
    Forms (Delphi's Forms uses Menus); the others go, a class waits for its parent (TBaseNavigator) }
  P('plugin: uPSComponent_Controls, _StdCtrls, _Forms', HC_VclPlugins, 'T,T,T,T,T,T,T,T,3,[Hint] (1:25): Variable ''B'' never used,[Hint] (1:37): Variable ''P'' never used,[Hint] (1:48): Variable ''M'' never used,x,2,T,No Error,F,F,T,F,F');
  P('plugin: uPSComponent_DB', HC_DBPlugin, 'F,T,0,0,T');
  P('plugin: uPSComponent_COM', HC_ComPlugin, 'F,T,0,no object,T');
  P('plugin: uPSI_Dialogs, uPSI_IniFiles, uPSI_Registry', HC_ImportPlugins, 'T,1,[Hint] (1:21): Variable ''I'' never used,t,key,T');
  P('plugin: uPSI_Mask', HC_MaskPlugin, 'T,0,12 ,12_,masked,123-  ,_,T,No Error');
  P('import: the types of the controls and forms alone', HC_TypesAlone, 'T,T');
  P('plugin: the old names', HC_Aliases, 'T,T,T,T,T,T,T,T,T,T,T');
  { TPSScriptDebugger }
  P('debugger: the breakpoint list', HC_BreakList, '0,F,3,T,F,F,main,4,T,3,2,F,0');
  P('debugger: the main file renamed', HC_BreakRename, '3,b,2,T,F,F,T');
  P('debugger: a run through breakpoints', HC_BreakRun, 'T,2,7,T, main:9 main:10 main:5 main:6 B6 main:7 main:11 B11 main:12,2,7,T, main:9 main:10 main:5 main:6 main:7 main:11 B11 main:12');
  P('debugger: the idle call steps', HC_BreakIdle, 'T,2,7,T, B9iiiii,2,7,T, B9ii,T, B9i,F');
  P('debugger: no idle call', HC_BreakNoIdle, 'T,2,7,T, B9');
  P('debugger: calls at each status', HC_DebugCalls, 'Not running,Not running,No script,No script,No script,T,Not running,Not running,ok,ok,ok');
  P('debugger: GetVarContents', HC_VarsAtBreak, 'T,2,T,2,T,2,T,2,T,2,T,2,T,2,T,2,T, B7=2 B7=2 B7=1 B7=7 B7=Unknown Identifier B7=(3, '''') B7=(3, '''') B7=Unknown Identifier,7,Unknown Identifier');
  P('debugger: GetVarValue', HC_ValuesAtBreak, 'T,2,T,l=2 A=1 g=7 nosuch=nil r.N=nil ');
  P('debugger: the file name of a line', HC_LineInfoNames, 'T,1,T, mine:2 mine:3,T,1,T, mine:2 mine:3');
  P('debugger: a stop in the line handler', HC_LineInfoStop, 'T,2,T, main:9 main:10 main:5 main:6 main:7 main:11');
  { TPSScriptExtension }
  P('ext: compile when needed', HC_XCompile, 'T,F,1,T,1,T,[changed],T,2,T,F,F,T,T');
  P('ext: under a run', HC_XUnderRun, 'T,1,C:Script engine already running,E:Script engine already running,S:Script engine already running,L:Script engine already running,2,T');
  P('ext: its events', HC_XEvents, 'T,F,[Main Proc:0][A:0 @TOBJECT][cleanup][exc erCustomError oops],F,[Main Proc:0][A:0 @TOBJECT][cleanup],T,[Main Proc:0][A:0 @TOBJECT][cleanup no]');
  P('ext: OnException only on an exception', HC_XExcOnCompile, 'T,,T,');
  P('ext: GetValueDefs, all', HC_DefsAll, 'T,T,T,T,T,T,T,T,T,T,var \5Ccolumn{}\5Cstyle{+B}GI\5Cstyle{-B} : LongInt');
  P('ext: GetValueDefs, the items', HC_DefsItems, 'const \5Ccolumn{}\5Cstyle{+B}CC\5Cstyle{-B} ,Function \5Ccolumn{}\5Cstyle{+B}FR\5Cstyle{-B} (\5Cstyle{+B}Var\5Cstyle{-B} a:LongInt;s:string;b:LongInt):TStringList,var \5Ccolumn{}\5' + 'Cstyle{+B}GI\5Cstyle{-B} : LongInt,Procedure \5Ccolumn{}\5Cstyle{+B}PN\5Cstyle{-B} ,Procedure \5Ccolumn{}\5Cstyle{+B}RI\5Cstyle{-B} (v:Int64),Type \5Ccolumn{}\5Cstyle{+B}TBox\5Csty' + 'le{-B} ,T');
  P('ext: GetValueDefs, no lists', HC_DefsNil, 'T,0');
  P('ext: GetValueDefs, a record', HC_DefsRec, 'T,T,T,var \5Ccolumn{}\5Cstyle{+B}Inner\5Cstyle{-B} TRec');
  P('ext: GetValueDefs, a record in a record', HC_DefsRecRec, 'T,T,T,T,var \5Ccolumn{}\5Cstyle{+B}F1\5Cstyle{-B} LongInt');
  P('ext: GetValueDefs, a class', HC_DefsClass, 'T,T,T,T,T,T,T,Function \5Ccolumn{}\5Cstyle{+B}Add\5Cstyle{-B} (S:string):LongInt');
  P('ext: GetValueDefs, a function''s result', HC_DefsClassOfMethod, 'T,T,T,T,Function \5Ccolumn{}\5Cstyle{+B}Add\5Cstyle{-B} (S:string):LongInt');
  P('ext: GetValueDefs, a type', HC_DefsType, 'T,T,T,T,Function \5Ccolumn{}\5Cstyle{+B}Add\5Cstyle{-B} (S:string):LongInt');
  P('ext: GetValueDefs, a property', HC_DefsProp, 'T,T,T,T,T,Property \5Ccolumn{}\5Cstyle{+B}Name\5Cstyle{-B} : string');
  P('ext: GetValueDefs, a method', HC_DefsMethod, 'T,T,T,T,Property \5Ccolumn{}\5Cstyle{+B}Name\5Cstyle{-B} : string');
  P('ext: GetValueDefs, a chain', HC_DefsChain, 'T,T,T,T,Property \5Ccolumn{}\5Cstyle{+B}Name\5Cstyle{-B} : string');
  P('ext: GetValueDefs, a chain to nothing', HC_DefsChainEnd, '0,0,0');
  P('ext: GetValueDefs, a parameter', HC_DefsParam, 'T,T,T,T,Function \5Ccolumn{}\5Cstyle{+B}Add\5Cstyle{-B} (S:string):LongInt');
  P('ext: GetValueDefs, a record parameter', HC_DefsParamRec, 'T,T,T,T,var \5Ccolumn{}\5Cstyle{+B}F1\5Cstyle{-B} LongInt');
  P('ext: GetValueDefs, a local', HC_DefsLocal, 'T,T,T,Function \5Ccolumn{}\5Cstyle{+B}Add\5Cstyle{-B} (S:string):LongInt');
  P('ext: GetValueDefs, a local record', HC_DefsLocalRec, 'T,T,T,T,var \5Ccolumn{}\5Cstyle{+B}F1\5Cstyle{-B} LongInt');
  P('ext: GetValueDefs, all at a place', HC_DefsAllAtPlace, 'T,T,T,T,T,T,T,T,T,T,var \5Ccolumn{}\5Cstyle{+B}LOC\5Cstyle{-B} : TStringList');
  P('ext: GetValueDefs, nothing there', HC_DefsNone, '0,0,0,0,0,0,0');
  P('ext: GetValueDefs, a host function', HC_DefsOfRegFunc, '0,T');
  P('ext: binding by name', HC_XBind, 'T,2,Foo,1,-1,Foo\0D\0AFoo2\0D\0A,0,,0,1,Foo,0,0,-1,T,OnFoo,F,T,T,Foo,Foo2,Foo2,F,0,2,0,F,F');
  P('ext: binding across a compile', HC_XBindRecompile, 'T,T,T,F,T,T,Foo new,T,F,1');
  P('ext: SetCompiled', HC_XSetCompiled, 'T,T,T,Foo,T,text,T,F,refused,T,text,T,|,F');
  P('ext: routines only the loaded code has', HC_XCodeProc, 'T,T,T,Foo2');
  P('ext: a routine written into the script', HC_XNew, 'procedure MadeFoo(Sender : TObject);|Begin||End;||begin|end.|,1,T,0,T,procedure MadeFoo(Sender : TObject);|Begin||End;||procedure MadeBar(Sender : TObject; var A : Integer; const S' + ' : string; out O : Integer);|Begin||End;||begin|end.|,procedure MadeFoo(Sender : TObject);|Begin||End;||procedure MadeBar(Sender : TObject; var A : Integer; const S : string; out O' + ' : Integer);|Begin||End;||function MadeFun(X : Integer):Integer;|Begin||End;||begin|end.|,No event type the script declares takes the routine MadeArr,procedure MadeFoo(Sender : TOb' + 'ject);|Begin||End;||procedure MadeBar(Sender : TObject; var A : Integer; const S : string; out O : Integer);|Begin||End;||function MadeFun(X : Integer):Integer;|Begin||End;||proced' + 'ure MadeArr(B : array of Integer);|Begin||End;||begin|end.|,T,T,T');
  P('ext: a new routine over loaded code', HC_XNewOverLoaded, 'T,code,T,procedure Brand(Sender : TObject);|Begin||End;||begin RN(''text''); end.|,text,T,T');
  P('ext: refused routines', HC_XNewRefused, 'An event with an untyped parameter cannot be given a script routine,Putting the routine Clash in leaves the script not compiling: Duplicate identifier ''CLASH'',var Clash: Integer;' + '|begin|end.|,procedure RI(Sender : TObject);|Begin||End;||begin|end.|,No event type the script declares takes the routine Wrong,procedure Wrong(a\2C b\2C c\2C d: Integer);|begin|en' + 'd;|begin|end.|');
  P('ext: OnInsertMethod', HC_XNewHandler, '[inserted procedure ViaHost(Sender : TObject);|Begin||End;|],procedure ViaHost(Sender : TObject);|Begin||End;||begin|end.|,No event type the script declares takes the routine Kept,' + '[not inserted]');
  P('ext: binding to a text that does not compile', HC_XBrokenText, 'procedure Later(Sender : TObject);|Begin||End;||begin nope;|end.|,1,T');
  P('ext: no routine written under a run', HC_XRunning, 'T,Script engine already running,1,T,begin RI(1); end.|');
  P('ext: a setter that raises', HC_XFillRaises, 'T,boom setter,F,T,Foo,boom setter,0');
  P('ext: a routine retired', HC_XRetire, 'T,T,1,T,3,0,F,F,F');
  P('leak: nothing stays behind', HC_NoLeak, '0');
  P('ext: a component goes', HC_XComponentGoes, 'T,2,1,0,T,F');
  P('ext: the lists', HC_XList, 'T,2,T,Renamed,0,1,0');
  { InsertMethod }
  HCI('insert: before the main begin', 'begin|end.', 'procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: on top', 'procedure A;|begin|end;|begin|end.', '?', True);
  HCI('insert: behind a routine', 'procedure A;|begin|end;|begin|end.', 'procedure A;|begin|end;||procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: blank line kept', 'procedure A;|begin|end;||begin|end.', 'procedure A;|begin|end;||procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: a routine of the name is there', 'procedure NEWP;|begin|end;|begin|end.', 'procedure NEWP;|begin|end;|begin|end.|');
  HCI('insert: a routine of the name in other case', 'procedure newp;|begin|end;|begin|end.', 'procedure newp;|begin|end;|begin|end.|');
  HCI('insert: only forward', 'procedure NEWP; forward;|begin|end.', 'procedure NEWP; forward;||procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: declared external', 'procedure NEWP; external ''a@b'';|begin|end.', 'procedure NEWP; external ''a@b'';|begin|end.|');
  HCI('insert: another external', 'procedure Z; external ''a@b'';|begin|end.', 'procedure Z; external ''a@b'';||procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: a record type', 'type R = record a: Integer; end;|begin|end.', 'type R = record a: Integer; end;||procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: a record with a variant', 'type R = record case Integer of 0: (a: Integer); end;|begin|end.', 'type R = record case Integer of 0: (a: Integer); end;||procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: an interface type', 'type I = interface end;|begin|end.', 'type I = interface end;||procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: try and case in a body', 'procedure A;|begin|try|case 1 of 1: ; end;|finally|end;|begin end;|end;|begin|end.', 'procedure A;|begin|try|case 1 of 1: ; end;|finally|end;|begin end;|end;||procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: a procedural type', 'type T = procedure(a: Integer);|begin|end.', 'type T = procedure(a: Integer);||procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: a procedural local', 'procedure A;|var p: procedure;|begin|end;|begin|end.', 'procedure A;|var p: procedure;|begin|end;||procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: a header with a record in place', 'procedure A(x: record b: Integer; end);|begin|end;|begin|end.', 'procedure A(x: record b: Integer; end);|begin|end;||procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: a header with an interface in place', 'procedure A(x: interface end);|begin|end;|begin|end.', 'procedure A(x: interface end);|begin|end;||procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: a function header', 'function F(a: Integer): Integer;|begin|end;|begin|end.', 'function F(a: Integer): Integer;|begin|end;||procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: a comment with begin', '{ begin } // begin|begin|end.', '{ begin } // begin||procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: a string with begin', 'const C = ''begin'';|begin|end.', 'const C = ''begin'';||procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: code before begin on its line', 'var x: Integer; begin|end.', 'var x: Integer; ||procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: comment before begin on its line', '{c} begin|end.', '{c} ||procedure NEWP;|begin end;|begin|end.|');
  HCI('insert: no main block', 'procedure A;|begin|end;', 'procedure A;|begin|end;||procedure NEWP;|begin end;|');
  HCI('insert: empty text', '', 'procedure NEWP;|begin end;|');
  HCI('insert: unit, end', 'unit U;|interface|implementation|end.', 'unit U;|interface|implementation||procedure NEWP;|begin end;|end.|');
  HCI('insert: unit, initialization', 'unit U;|interface|implementation|initialization|end.', 'unit U;|interface|implementation||procedure NEWP;|begin end;|initialization|end.|');
  HCI('insert: unit, finalization', 'unit U;|interface|implementation|finalization|end.', 'unit U;|interface|implementation||procedure NEWP;|begin end;|finalization|end.|');
  HCI('insert: unit with an interface section type', 'unit U;|interface|type I = interface end;|implementation|end.', 'unit U;|interface|type I = interface end;|implementation||procedure NEWP;|begin end;|end.|');
  HCI('insert: code before end on its line', 'unit U;|interface|implementation|var x: Integer; end.', 'unit U;|interface|implementation|var x: Integer; ||procedure NEWP;|begin end;|end.|');
  P('insert: the text put in', HC_InsLead, 'procedure NEWP;|begin|end;|begin|end.|,procedure NEWP;|begin|end;||nothing of the kind|begin|end.|,procedure NEWP;|begin|end;||nothing of the kind||procedure (a: Integer);|begin|en' + 'd.|');
  HCI('insert: unterminated block', 'procedure A;|begin|', '#E:Missing some ''End'' statments');
  HCI('insert: unterminated comment', 'procedure A; {', '#E:Missing some ''End'' statments');
  HCI('insert: unterminated string', 'const C = ''abc', '#E:Missing some ''End'' statments');
  FreeAndNil(HC_Ev);
  {$ENDIF}
end;
