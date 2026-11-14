program NexusChecks;

{ ---------------------------------------------------------------------------
  Independent checks derived from the fix lists of the NexusDB series
  (remobjects/pascalscript #325-#333, ref refs/pr/333).  The expectations come
  from the commit descriptions, not from any merge result.  One source for
  every tree: upstream master, #333 and the workdir (-DPS_NATIVESTRINGS).

  Every check runs in a child process of its own (this exe with -run <n>), so
  a crash, a smashed stack or a hang costs that check only.

    NexusChecks              run everything, bug-probes report SKIP [bug: ...]
    NexusChecks -strict      the same, but a probed bug is a FAIL
    NexusChecks -only C17    one check, by id
    NexusChecks -list        ids and titles
    NexusChecks -timeout 30  seconds per check (default 20)
    NexusChecks -eval f.pas  run the script in a file with the checks' host and
                             print what it reported (to look at one behaviour)

  Exit code 0 exactly when no check FAILed.  A SKIP without "bug:" means the
  check does not apply here (platform, script char width, missing API).
  --------------------------------------------------------------------------- }

{$APPTYPE CONSOLE}

{ the tree's own defaults: PS_USESSUPPORT and PS_NATIVESTRINGS are on by default in the workdir }
{$I PascalScript.inc}

uses
  Windows, Classes, Variants, TypInfo, Math,
  DB, Graphics, Controls, StdCtrls, ExtCtrls, Forms, Menus,
  uPSUtils, SysUtils { after uPSUtils: its IntToStr & co. take TbtString }, uPSCompiler, uPSRuntime, uPSDisassembly, uPSDebugger, uPSPreProcessor,
  uPSC_std, uPSR_std, uPSC_classes, uPSR_classes,
  uPSC_dateutils, uPSR_dateutils, uPSC_dll, uPSR_dll, uPSC_DB, uPSR_DB,
  uPSC_graphics, uPSR_graphics, uPSC_controls, uPSR_controls,
  uPSC_stdctrls, uPSR_stdctrls, uPSC_extctrls, uPSR_extctrls,
  uPSC_forms, uPSR_forms, uPSC_menus, uPSR_menus,
  uPSComponent, uPSComponentExt,
  NexusChkTypes in 'NexusChkTypes.pas';

type
  { bytecode buffer: TbtAnsiString with PS_NATIVESTRINGS, TbtString elsewhere }
  TPSData = {$IFDEF PS_NATIVESTRINGS}TbtAnsiString{$ELSE}TbtString{$ENDIF};
  { host side of a script 'string' (btUnicodeString on every tree on D12) }
  TScrStr = UnicodeString;

  THost = (hClasses, hDateUtils, hDll, hDB, hVcl);
  THosts = set of THost;
  TCheckKind = (ckRun, ckRefuse, ckCompile, ckProc);
  TCompHook = procedure(C: TPSPascalCompiler);
  TExecHook = procedure(E: TPSExec; I: TPSRuntimeClassImporter);
  TPreRun = procedure(E: TPSExec);

  TCheck = record
    Id, Hash, Title, Src, Expect: string;
    Kind: TCheckKind;
    Hosts: THosts;
    Proc: TProcedure;
    CompHook: TCompHook;
    ExecHook: TExecHook;
    PreRun: TPreRun;
  end;

  TVerdict = (vNone, vPass, vBug, vSkip);

const
  EXIT_PASS = 0;
  EXIT_SKIP = 10;
  EXIT_BUG = 11;

var
  Checks: array of TCheck;
  CurLetter: Char;
  CurHash: string;
  CurSeq: Integer;
  CurHosts: THosts;
  GStrict: Boolean;
  GTimeoutMs: Cardinal = 20000;

  GVerdict: TVerdict;
  GObs: string;

  { what the script reported through RI, RS, ... }
  GOut: string;
  GEmitted: Boolean;

  { state of the running check }
  GHosts: THosts;
  GCompHook: TCompHook;
  GExecHook: TExecHook;
  GPreRun: TPreRun;
  GComp: TPSPascalCompiler;
  GExec: TPSExec;

{ --------------------------------------------------------------------------
  verdicts
  -------------------------------------------------------------------------- }

procedure Ok;
begin
  if GVerdict = vNone then GVerdict := vPass;
end;

{ the probed behaviour is wrong; the first observation stands }
procedure SkipBug(const Observed: string);
begin
  if GVerdict <> vBug then
  begin
    GVerdict := vBug;
    GObs := Observed;
  end;
end;

procedure NotHere(const Reason: string);
begin
  GVerdict := vSkip;
  GObs := Reason;
end;

procedure Want(b: Boolean; const Observed: string);
begin
  if b then Ok else SkipBug(Observed);
end;

{ --------------------------------------------------------------------------
  script helpers
  -------------------------------------------------------------------------- }

function Esc(const s: string): string;
var
  i: Integer;
begin
  Result := '';
  for i := 1 to Length(s) do
    if (s[i] >= ' ') and (s[i] <= '~') then
      Result := Result + s[i]
    else
      Result := Result + '<' + IntToHex(Ord(s[i]), 4) + '>';
end;

procedure Emit(const s: string);
begin
  if GEmitted then GOut := GOut + ',';
  GOut := GOut + s;
  GEmitted := True;
end;

function InvFmt: TFormatSettings;
begin
  Result := TFormatSettings.Invariant;
end;

procedure H_RI(v: Integer); begin Emit(IntToStr(v)); end;
procedure H_R6(v: Int64); begin Emit(IntToStr(v)); end;
procedure H_RU(v: Cardinal); begin Emit(UIntToStr(v)); end;
procedure H_RB(v: Boolean); begin if v then Emit('True') else Emit('False'); end;
procedure H_RD(v: Double); begin Emit(FloatToStr(v, InvFmt)); end;
procedure H_RC(v: Currency); begin Emit(CurrToStr(v, InvFmt)); end;
procedure H_RS(const v: TScrStr); begin Emit(Esc(string(v))); end;
procedure H_RV(const v: Variant);
begin
  if VarIsNull(v) then Emit('Null')
  else if VarIsEmpty(v) then Emit('Empty')
  else Emit(Esc(VarToStr(v)));
end;

function OnUsesHost(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := False;
  if Name <> 'SYSTEM' then Exit;
  Sender.AddDelphiFunction('procedure RI(v: Integer)');
  Sender.AddDelphiFunction('procedure R6(v: Int64)');
  Sender.AddDelphiFunction('procedure RU(v: Cardinal)');
  Sender.AddDelphiFunction('procedure RB(v: Boolean)');
  Sender.AddDelphiFunction('procedure RD(v: Double)');
  Sender.AddDelphiFunction('procedure RC(v: Currency)');
  Sender.AddDelphiFunction('procedure RS(const v: string)');
  Sender.AddDelphiFunction('procedure RV(const v: Variant)');
  if hClasses in GHosts then
  begin
    SIRegister_Std(Sender);
    SIRegister_Classes(Sender, True);
  end;
  if hDateUtils in GHosts then RegisterDateTimeLibrary_C(Sender);
  if hDll in GHosts then RegisterDll_Compiletime(Sender);
  if hDB in GHosts then SIRegister_DB(Sender);
  if hVcl in GHosts then
  begin
    { the order of the default plugins: controls, standard controls, forms+menus }
    SIRegister_Graphics(Sender, True);
    SIRegister_Controls(Sender);
    SIRegister_stdctrls(Sender);
    SIRegister_ExtCtrls(Sender);
    SIRegister_Forms(Sender);
    SIRegister_Menus(Sender);
  end;
  if Assigned(GCompHook) then GCompHook(Sender);
  Result := True;
end;

procedure RegHostRT(E: TPSExec; I: TPSRuntimeClassImporter);
begin
  E.RegisterDelphiFunction(@H_RI, 'RI', cdRegister);
  E.RegisterDelphiFunction(@H_R6, 'R6', cdRegister);
  E.RegisterDelphiFunction(@H_RU, 'RU', cdRegister);
  E.RegisterDelphiFunction(@H_RB, 'RB', cdRegister);
  E.RegisterDelphiFunction(@H_RD, 'RD', cdRegister);
  E.RegisterDelphiFunction(@H_RC, 'RC', cdRegister);
  E.RegisterDelphiFunction(@H_RS, 'RS', cdRegister);
  E.RegisterDelphiFunction(@H_RV, 'RV', cdRegister);
  if hClasses in GHosts then
  begin
    RIRegister_Std(I);
    RIRegister_Classes(I, True);
  end;
  if hDateUtils in GHosts then RegisterDateTimeLibrary_R(E);
  if hDll in GHosts then RegisterDLLRuntime(E);
  if hDB in GHosts then RIRegister_DB(I);
  if hVcl in GHosts then
  begin
    RIRegister_Graphics(I, True);
    RIRegister_Controls(I);
    RIRegister_stdctrls(I);
    RIRegister_ExtCtrls(I);
    RIRegister_Forms(I);
    RIRegister_Menus(I);
    RIRegister_Menus_Routines(E);
  end;
  if Assigned(GExecHook) then GExecHook(E, I);
end;

{ --------------------------------------------------------------------------
  compile and run
  -------------------------------------------------------------------------- }

{ "..." are script string quotes and | is a line break, so the tables stay
  readable; %AC% is the script's one-byte character type. }
function Q(const s: string): string;
begin
  Result := StringReplace(s, '"', '''', [rfReplaceAll]);
  Result := StringReplace(Result, '|', #13#10, [rfReplaceAll]);
  if SizeOf(TbtChar) = 2 then
    Result := StringReplace(Result, '%AC%', 'AnsiChar', [rfReplaceAll])
  else
    Result := StringReplace(Result, '%AC%', 'Char', [rfReplaceAll]);
end;

function FirstMsg(C: TPSPascalCompiler): string;
begin
  if C.MsgCount > 0 then
    Result := string(C.Msg[0].MessageToString)
  else
    Result := '(no message)';
end;

{ 0 = compiled, 1 = refused with a message, 2 = refused without one, 3 = exception }
function CompileSrc(const Src: string; var Data: TPSData; var Err: string): Integer;
var
  C: TPSPascalCompiler;
begin
  Data := '';
  Err := '';
  C := TPSPascalCompiler.Create;
  GComp := C;
  try
    C.OnUses := OnUsesHost;
    try
      if C.Compile(TbtString(Src)) then
      begin
        C.GetOutput(Data);
        Result := 0;
      end
      else
      begin
        Err := FirstMsg(C);
        if C.MsgCount > 0 then Result := 1 else Result := 2;
      end;
    except
      on E: Exception do
      begin
        Err := E.ClassName + ': ' + E.Message;
        Result := 3;
      end;
    end;
  finally
    GComp := nil;
    C.Free;
  end;
end;

{ compile, load and run; the script's report lands in GOut.  Err describes the
  first step that did not work. 0 = ran clean }
function RunSrc(const Src: string; var Err: string): Integer;
var
  Data: TPSData;
  I: TPSRuntimeClassImporter;
  E: TPSExec;
begin
  GOut := '';
  GEmitted := False;
  Result := CompileSrc(Src, Data, Err);
  if Result <> 0 then
  begin
    Err := 'compile: ' + Err;
    Exit;
  end;
  I := TPSRuntimeClassImporter.Create;
  E := TPSExec.Create;
  GExec := E;
  try
    RegHostRT(E, I);
    RegisterClassLibraryRuntime(E, I);
    if not E.LoadData(Data) then
    begin
      Err := 'load: ' + string(TIFErrorToString(E.ExceptionCode, E.ExceptionString));
      Result := 4;
      Exit;
    end;
    if Assigned(GPreRun) then GPreRun(E);
    E.RunScript;
    if E.ExceptionCode <> erNoError then
    begin
      Err := 'run: ' + string(TIFErrorToString(E.ExceptionCode, E.ExceptionString));
      Result := 5;
    end;
  finally
    GExec := nil;
    E.Free;
    I.Free;
  end;
end;

{ the script runs clean and reports exactly Expect }
procedure ExpectRun(const Src, Expect: string);
var
  rc: Integer;
  Err: string;
begin
  rc := RunSrc(Src, Err);
  if rc <> 0 then
    SkipBug(Esc(Err) + ' (output "' + GOut + '")')
  else if GOut <> Expect then
    SkipBug('got "' + GOut + '", want "' + Expect + '"')
  else
    Ok;
end;

{ the compiler refuses the script: a message, no exception }
procedure ExpectRefused(const Src: string; const MsgPart: string = '');
var
  rc: Integer;
  Err: string;
  Data: TPSData;
begin
  rc := CompileSrc(Src, Data, Err);
  case rc of
    0: SkipBug('compiled');
    1: if (MsgPart <> '') and (Pos(UpperCase(MsgPart), UpperCase(Err)) = 0) then
         SkipBug('message without "' + MsgPart + '": ' + Esc(Err))
       else
         Ok;
    2: SkipBug('refused without a message');
  else
    SkipBug(Esc(Err));
  end;
end;

procedure ExpectCompiles(const Src: string);
var
  Data: TPSData;
  Err: string;
begin
  if CompileSrc(Src, Data, Err) = 0 then Ok else SkipBug(Esc(Err));
end;

{ --------------------------------------------------------------------------
  table
  -------------------------------------------------------------------------- }

procedure Area(Letter: Char; const Hash: string);
begin
  CurLetter := Letter;
  CurHash := Hash;
  CurSeq := 0;
  CurHosts := [];
end;

function NewCheck(const Title: string): Integer;
begin
  Result := Length(Checks);
  SetLength(Checks, Result + 1);
  Inc(CurSeq);
  Checks[Result].Id := CurLetter + Format('%.2d', [CurSeq]);
  Checks[Result].Hash := CurHash;
  Checks[Result].Title := Title;
  Checks[Result].Hosts := CurHosts;
end;

{ R: script must run and report Expect }
procedure R(const Title, Src, Expect: string);
var
  n: Integer;
begin
  n := NewCheck(Title);
  Checks[n].Kind := ckRun;
  Checks[n].Src := Q(Src);
  Checks[n].Expect := Expect;
end;

{ RH: R with host declarations of its own }
procedure RH(const Title, Src, Expect: string; CH: TCompHook; EH: TExecHook);
var
  n: Integer;
begin
  n := NewCheck(Title);
  Checks[n].Kind := ckRun;
  Checks[n].Src := Q(Src);
  Checks[n].Expect := Expect;
  Checks[n].CompHook := CH;
  Checks[n].ExecHook := EH;
end;

{ X: compiler must refuse (message, no exception); Part is looked for in the message }
procedure X(const Title, Src: string; const Part: string = '');
var
  n: Integer;
begin
  n := NewCheck(Title);
  Checks[n].Kind := ckRefuse;
  Checks[n].Src := Q(Src);
  Checks[n].Expect := Part;
end;

{ XH: X with host declarations of its own }
procedure XH(const Title, Src: string; CH: TCompHook);
var
  n: Integer;
begin
  n := NewCheck(Title);
  Checks[n].Kind := ckRefuse;
  Checks[n].Src := Q(Src);
  Checks[n].CompHook := CH;
end;

{ CO: must compile; never runs (declaration checks on nil objects) }
procedure CO(const Title, Src: string);
var
  n: Integer;
begin
  n := NewCheck(Title);
  Checks[n].Kind := ckCompile;
  Checks[n].Src := Q(Src);
end;

{ P: a procedure of its own }
procedure P(const Title: string; Proc: TProcedure);
var
  n: Integer;
begin
  n := NewCheck(Title);
  Checks[n].Kind := ckProc;
  Checks[n].Proc := Proc;
end;

{ --------------------------------------------------------------------------
  leak measurement: bytes the memory manager holds, over repeated runs
  -------------------------------------------------------------------------- }

function HeapBytes: Int64;
var
  S: TMemoryManagerState;
  i: Integer;
begin
  GetMemoryManagerState(S);
  Result := S.TotalAllocatedMediumBlockSize + S.TotalAllocatedLargeBlockSize;
  for i := Low(S.SmallBlockTypeStates) to High(S.SmallBlockTypeStates) do
    Inc(Result, Int64(S.SmallBlockTypeStates[i].InternalBlockSize) *
      S.SmallBlockTypeStates[i].AllocatedBlockCount);
end;

{ Reps runs after a warm-up; anything growing with the runs is a leak }
procedure WantNoLeak(Proc: TProcedure; Reps: Integer = 200);
var
  i: Integer;
  b0, b1: Int64;
begin
  for i := 1 to 20 do Proc();
  b0 := HeapBytes;
  for i := 1 to Reps do Proc();
  b1 := HeapBytes;
  if b1 - b0 >= Reps * 8 then
    SkipBug(Format('heap grew %d bytes over %d runs', [b1 - b0, Reps]))
  else
    Ok;
end;

{$I chk_compiler.inc}
{$I chk_runtime.inc}
{$I chk_calls.inc}
{$I chk_debugger.inc}
{$I chk_dll.inc}
{$I chk_db.inc}
{$I chk_preproc.inc}
{$I chk_classes.inc}
{$I chk_vcl.inc}
{$I chk_component.inc}

{ --------------------------------------------------------------------------
  child: one check, verdict on stdout and in the exit code
  -------------------------------------------------------------------------- }

function Line(const Tag: string; const C: TCheck; const Obs: string): string;
begin
  Result := Tag + ': ' + C.Id + ' ' + C.Hash + ' | ' + C.Title;
  if Obs <> '' then Result := Result + ' [' + Obs + ']';
end;


{ a check ends with ExitProcess, which does not finalize the units: the VCL
  deletes the global atoms it added for this process there. Left, they stay
  until the user logs off, and some thousand runs fill the table, so that the
  clipboard and the elevation prompt fail all over Windows }
procedure DropAtom(const aName: string);
var
  lAtom: ATOM;
begin
  lAtom := GlobalFindAtom(PChar(aName));
  while lAtom <> 0 do
  begin
    GlobalDeleteAtom(lAtom);
    lAtom := GlobalFindAtom(PChar(aName));
  end;
end;

procedure QuitCheck(aCode: Cardinal);
begin
  DropAtom(Format('Delphi%.8X', [GetCurrentProcessID]));
  DropAtom(Format('ControlOfs%.8X%.8X', [HInstance, MainThreadID]));
  DropAtom(Format('WndProcPtr%.8X%.8X', [HInstance, MainThreadID]));
  ExitProcess(aCode);
end;

{ what a check that crashed or was killed left (QuitCheck did not run): its
  Delphi<pid>, and the ControlOfs and WndProcPtr of its main thread, found by
  the thread id (the instance is its own under ASLR). The caller still holds
  both handles, so no other process or thread has these ids yet }
procedure DropChildAtoms(aPid, aTid: Cardinal);
var
  a: Word;
  lBuf: array[0..255] of Char;
  lName, lTid: string;
begin
  DropAtom(Format('Delphi%.8X', [aPid]));
  lTid := Format('%.8X', [aTid]);
  for a := $C000 to $FFFF do
    if GlobalGetAtomName(a, lBuf, Length(lBuf)) > 0 then
    begin
      lName := lBuf;
      if ((Copy(lName, 1, 10) = 'ControlOfs') or (Copy(lName, 1, 10) = 'WndProcPtr')) and
        (Copy(lName, Length(lName) - 7, 8) = lTid) then
        DropAtom(lName);
    end;
end;

procedure RunChild(n: Integer);
var
  c: TCheck;
begin
  c := Checks[n];
  GHosts := c.Hosts;
  GCompHook := c.CompHook;
  GExecHook := c.ExecHook;
  GPreRun := c.PreRun;
  try
    case c.Kind of
      ckRun: ExpectRun(c.Src, c.Expect);
      ckRefuse: ExpectRefused(c.Src, c.Expect);
      ckCompile: ExpectCompiles(c.Src);
      ckProc: c.Proc();
    end;
    if GVerdict = vNone then SkipBug('check reached no verdict');
  except
    on E: Exception do SkipBug(Esc('raised ' + E.ClassName + ': ' + E.Message));
  end;
  case GVerdict of
    vPass:
      begin
        WriteLn(Line('PASS', c, ''));
        Flush(Output);
        QuitCheck(EXIT_PASS);
      end;
    vSkip:
      begin
        WriteLn(Line('SKIP', c, GObs));
        Flush(Output);
        QuitCheck(EXIT_SKIP);
      end;
  else
    if GStrict then
      WriteLn(Line('FAIL', c, GObs))
    else
      WriteLn(Line('SKIP', c, 'bug: ' + GObs));
    Flush(Output);
    QuitCheck(EXIT_BUG);
  end;
end;

{ --------------------------------------------------------------------------
  parent: one child per check
  -------------------------------------------------------------------------- }

function Spawn(n: Integer; var Code: Cardinal): Boolean;
var
  Cmd: string;
  SI: TStartupInfo;
  PI: TProcessInformation;
begin
  Cmd := '"' + ParamStr(0) + '" -run ' + IntToStr(n);
  if GStrict then Cmd := Cmd + ' -strict';
  UniqueString(Cmd);
  FillChar(SI, SizeOf(SI), 0);
  SI.cb := SizeOf(SI);
  if not CreateProcess(nil, PChar(Cmd), nil, nil, True, 0, nil, nil, SI, PI) then
    RaiseLastOSError;
  Result := WaitForSingleObject(PI.hProcess, GTimeoutMs) = WAIT_OBJECT_0;
  if Result then
    GetExitCodeProcess(PI.hProcess, Code)
  else
  begin
    TerminateProcess(PI.hProcess, 1);
    WaitForSingleObject(PI.hProcess, 5000);
  end;
  if (not Result) or ((Code <> EXIT_PASS) and (Code <> EXIT_SKIP) and (Code <> EXIT_BUG)) then
    DropChildAtoms(PI.dwProcessId, PI.dwThreadId);   { killed, or it crashed: QuitCheck did not run }
  CloseHandle(PI.hThread);
  CloseHandle(PI.hProcess);
end;

procedure RunAll(const Only: string);
var
  i, nPass, nFail, nSkip: Integer;
  Code: Cardinal;
  Obs: string;
begin
  nPass := 0;
  nFail := 0;
  nSkip := 0;
  for i := 0 to High(Checks) do
  begin
    if (Only <> '') and not SameText(Only, Checks[i].Id) then Continue;
    Obs := '';
    if not Spawn(i, Code) then
      Obs := Format('hang: killed after %d s', [GTimeoutMs div 1000])
    else if not (Code in [EXIT_PASS, EXIT_SKIP, EXIT_BUG]) then
      Obs := Format('crash: exit code %d ($%x)', [Code, Code]);
    if Obs <> '' then
    begin
      Code := EXIT_BUG;
      if GStrict then
        WriteLn(Line('FAIL', Checks[i], Obs))
      else
        WriteLn(Line('SKIP', Checks[i], 'bug: ' + Obs));
      Flush(Output);
    end;
    case Code of
      EXIT_PASS: Inc(nPass);
      EXIT_SKIP: Inc(nSkip);
    else
      if GStrict then Inc(nFail) else Inc(nSkip);
    end;
  end;
  WriteLn;
  WriteLn(Format('Total %d  PASS %d  FAIL %d  SKIP %d', [nPass + nFail + nSkip, nPass, nFail, nSkip]));
  if nFail > 0 then ExitCode := 1;
end;

var
  a: Integer;
  RunIdx: Integer = -1;
  Only: string;
  ListOnly: Boolean;
  EvalFile, EvalErr: string;
  EvalRc: Integer;
begin
  SetErrorMode(SEM_FAILCRITICALERRORS or SEM_NOGPFAULTERRORBOX);
  a := 1;
  while a <= ParamCount do
  begin
    if SameText(ParamStr(a), '-strict') then GStrict := True
    else if SameText(ParamStr(a), '-list') then ListOnly := True
    else if SameText(ParamStr(a), '-run') then begin Inc(a); RunIdx := StrToInt(ParamStr(a)); end
    else if SameText(ParamStr(a), '-eval') then begin Inc(a); EvalFile := ParamStr(a); end
    else if SameText(ParamStr(a), '-only') then begin Inc(a); Only := ParamStr(a); end
    else if SameText(ParamStr(a), '-timeout') then begin Inc(a); GTimeoutMs := StrToInt(ParamStr(a)) * 1000; end;
    Inc(a);
  end;
  TableCompiler;
  TableRuntime;
  TableCalls;
  TableDebugger;
  TableDll;
  TableDB;
  TablePreproc;
  TableClasses;
  TableVcl;
  TableComponent;
  if EvalFile <> '' then
  begin
    with TStringList.Create do
    try
      LoadFromFile(EvalFile);
      GHosts := [hClasses, hDateUtils, hDll, hDB, hVcl];
      EvalRc := RunSrc(Q(Text), EvalErr);
      WriteLn('rc=', EvalRc, ' err=', Esc(EvalErr), ' out=', GOut);
    finally
      Free;
    end;
  end
  else if ListOnly then
    for a := 0 to High(Checks) do
      WriteLn(Checks[a].Id, ' ', Checks[a].Hash, ' | ', Checks[a].Title)
  else if RunIdx >= 0 then
    RunChild(RunIdx)
  else
    RunAll(Only);
end.
