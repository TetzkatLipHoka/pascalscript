unit MegaCore;
{ The runner of the mega suite: one entry per test, what a script reports is compared as text.

  What a test observes:
    the values reported through MegaSink (RI, RS, ...), comma separated
    #C:<error>@<row>:<col>      the script does not compile: its first error
    <values>#R:<error>          the script stops on an uncaught runtime error; erCustomError with its text
    #L:<error>                  LoadData refuses the bytecode
    #X:<class>                  a Delphi exception left the engine: always a defect

  Command line, all optional:
    -v            also print the passed tests
    -only <text>  only tests whose section.name contains the text
    -from <n>     start at test number n, after a crash (TestCases/tools/megarun.py does this)
    -list         only list the tests
    -supervised   print "RUN n name" before each test, for megarun.py
    -dump <file>  add name, tab, observation of each test to the file; a want of '?' passes and is filled in from this
    -strict       a test marked as known that passes counts as a failure
    -break        stop at the first failure, known test that passes or leak: what follows a broken heap or a
                  broken machine says nothing new
    -leaks        run each test three times and report what the last run left on the heap
    -dirty        see PSDirtyHeap
    -bcdump <dir> write each bytecode compiled to the directory, a file per content, for Tools/IFPS's IFPSCheck }

interface

uses
  SysUtils, Classes, TypInfo, uPSUtils, uPSCompiler, uPSRuntime, PSDirtyHeap, MegaSink;

{$IFDEF MSWINDOWS}
function GetCurrentProcessId: Cardinal; stdcall; external 'kernel32.dll';
{$ENDIF}

type
  TCompHook = procedure(Sender: TPSPascalCompiler);
  TExecHook = procedure(Exec: TPSExec);
  TUsesHook = function(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
  TTestProc = procedure;

var
  { what the section's scripts see, set by Section }
  GCompHook: TCompHook = nil;
  GExecHook: TExecHook = nil;
  GUsesHook: TUsesHook = nil;
  { called on the compiler just before Compile, and on the executor before LoadData }
  GPreCompile: TCompHook = nil;
  GPreLoad: TExecHook = nil;
  { bytes a run of the next tests may leave on the heap by design: a script routine made a method keeps a record, on purpose }
  GLeakAllowed: Int64 = 0;

procedure Section(const Name: string; Comp: TCompHook = nil; Exec: TExecHook = nil);
{ the next test is expected to fail, for this reason }
procedure K(const Reason: string);
{ compiles and runs, compares the observation }
procedure T(const Name: string; const Src: TbtString; const Want: string);
{ compiles only: every message of the compiler as kind@row:col, hints and warnings too; Want may be '' }
procedure M(const Name: string; const Src: TbtString; const Want: string);
{ a test written in Delphi: compares what it returns }
procedure P(const Name: string; Fn: TTestProc; const Want: string);
{ for use in a P test: compile and run as T does and return the observation }
function Observe(const Src: TbtString): string;
{ with -bcdump: the bytecode as a file of the directory }
procedure DumpBytecode(const Data: TbtAnsiString);
function CompileOnly(const Src: TbtString; var Data: TbtAnsiString; var Obs: string): Boolean;
function ErrName(E: TPSError): string;

{ the program's main: Run calls the sections }
procedure RunSuite(Run: TTestProc);

implementation

var
  GSection: string = '';
  GKnown: string = '';
  GIdx: Integer = 0;
  GFrom: Integer = 0;
  GOnly: string = '';
  GVerbose: Boolean = False;
  GList: Boolean = False;
  GSupervised: Boolean = False;
  GStrict: Boolean = False;
  GLeaks: Boolean = False;
  GDumping: Boolean = False;
  GBreak: Boolean = False;
  GStopped: Boolean = False;
  GDumpFile: TextFile;
  GBCDump: string = '';
  GSteps: Int64 = 0;
  GPassed: Integer = 0;
  GFailed: Integer = 0;
  GKnownFail: Integer = 0;
  GXPass: Integer = 0;
  GLeaked: Integer = 0;

const
  MAX_STEPS = 50000000;

function ErrName(E: TPSError): string;
begin
  Result := GetEnumName(TypeInfo(TPSError), Ord(E));
end;

procedure StepGuard(Sender: TPSExec);
begin
  Inc(GSteps);
  if GSteps > MAX_STEPS then
    Sender.Stop;
end;

function SysOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
  begin
    Sender.AddDelphiFunction('procedure RI(v: Int64)');
    Sender.AddDelphiFunction('procedure RU(v: UInt64)');
    Sender.AddDelphiFunction('procedure RF(v: Extended)');
    Sender.AddDelphiFunction('procedure RS(const s: string)');
    Sender.AddDelphiFunction('procedure RA(const s: AnsiString)');
    Sender.AddDelphiFunction('procedure RW(const s: WideString)');
    Sender.AddDelphiFunction('procedure RB(b: Boolean)');
    Sender.AddDelphiFunction('procedure RC(c: Char)');
    Sender.AddDelphiFunction('procedure RN(const s: string)');
    if Assigned(GCompHook) then
      GCompHook(Sender);
    Result := True;
  end
  else if Assigned(GUsesHook) then
    Result := GUsesHook(Sender, Name)
  else
    Result := False;
end;

procedure RegSinks(E: TPSExec);
begin
  E.RegisterDelphiFunction(@RI, 'RI', cdRegister);
  E.RegisterDelphiFunction(@RU, 'RU', cdRegister);
  E.RegisterDelphiFunction(@RF, 'RF', cdRegister);
  E.RegisterDelphiFunction(@RS, 'RS', cdRegister);
  E.RegisterDelphiFunction(@RA, 'RA', cdRegister);
  E.RegisterDelphiFunction(@RW, 'RW', cdRegister);
  E.RegisterDelphiFunction(@RB, 'RB', cdRegister);
  E.RegisterDelphiFunction(@RC, 'RC', cdRegister);
  E.RegisterDelphiFunction(@RN, 'RN', cdRegister);
end;

function FirstError(C: TPSPascalCompiler): string;
var
  i: Integer;
  m: TPSPascalCompilerMessage;
begin
  Result := '#C:?';
  for i := 0 to C.MsgCount - 1 do
  begin
    m := C.Msg[i];
    if m is TPSPascalCompilerError then
    begin
      Result := '#C:' + GetEnumName(TypeInfo(TPSPascalCompilerErrorType), Ord(TPSPascalCompilerError(m).Error)) +
        '@' + IntToStr(m.Row) + ':' + IntToStr(m.Col);
      Exit;
    end;
  end;
end;

procedure DumpBytecode(const Data: TbtAnsiString);
var
  h1, h2: Cardinal;
  i: Integer;
  lName: string;
  F: TFileStream;
begin
  if (GBCDump = '') or (Data = '') then
    Exit;
  { two FNV-1a hashes: one alone would collide among some ten thousand files }
  h1 := 2166136261;
  h2 := 2166136261 xor $5BD1E995;
  for i := 1 to Length(Data) do
  begin
    h1 := (h1 xor Ord(Data[i])) * 16777619;
    h2 := (h2 xor Ord(Data[i])) * 805306457;
  end;
  lName := IncludeTrailingPathDelimiter(GBCDump) + IntToHex(h1, 8) + IntToHex(h2, 8) + '_' + IntToStr(Length(Data)) + '.bin';
  if FileExists(lName) then
    Exit;
  F := TFileStream.Create(lName, fmCreate);
  try
    F.WriteBuffer(Data[1], Length(Data));
  finally
    F.Free;
  end;
end;

function CompileOnly(const Src: TbtString; var Data: TbtAnsiString; var Obs: string): Boolean;
var
  C: TPSPascalCompiler;
begin
  Result := False;
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := SysOnUses;
    if Assigned(GPreCompile) then
      GPreCompile(C);
    if C.Compile(Src) then
    begin
      C.GetOutput(Data);
      DumpBytecode(Data);
      Result := True;
    end
    else
      Obs := FirstError(C);
  finally
    C.Free;
  end;
end;

function Observe(const Src: TbtString): string;
var
  E: TPSExec;
  Data: TbtAnsiString;
  Obs: string;
begin
  GOut := '';
  if not CompileOnly(Src, Data, Obs) then
  begin
    Result := Obs;
    Exit;
  end;
  E := TPSExec.Create;
  try
    RegSinks(E);
    if Assigned(GExecHook) then
      GExecHook(E);
    if Assigned(GPreLoad) then
      GPreLoad(E);
    if not E.LoadData(Data) then
    begin
      Result := '#L:' + ErrName(E.ExceptionCode);
      Exit;
    end;
    GSteps := 0;
    E.OnRunLine := StepGuard;
    E.RunScript;
    Result := GOut;
    if GSteps > MAX_STEPS then
      Result := Result + '#HANG'
    else if E.ExceptionCode <> erNoError then
    begin
      Result := Result + '#R:' + ErrName(E.ExceptionCode);
      if E.ExceptionCode = erCustomError then
        Result := Result + ':' + string(E.ExceptionString);
    end;
  finally
    E.Free;
  end;
end;

function Messages(const Src: TbtString): string;
var
  C: TPSPascalCompiler;
  i: Integer;
  m: TPSPascalCompilerMessage;
  s: string;
begin
  Result := '';
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := SysOnUses;
    if Assigned(GPreCompile) then
      GPreCompile(C);
    C.Compile(Src);
    for i := 0 to C.MsgCount - 1 do
    begin
      m := C.Msg[i];
      if m is TPSPascalCompilerError then
        s := GetEnumName(TypeInfo(TPSPascalCompilerErrorType), Ord(TPSPascalCompilerError(m).Error))
      else if m is TPSPascalCompilerHint then
        s := GetEnumName(TypeInfo(TPSPascalCompilerHintType), Ord(TPSPascalCompilerHint(m).Hint))
      else if m is TPSPascalCompilerWarning then
        s := GetEnumName(TypeInfo(TPSPascalCompilerWarningType), Ord(TPSPascalCompilerWarning(m).Warning))
      else
        s := '?';
      s := s + '@' + IntToStr(m.Row) + ':' + IntToStr(m.Col);
      if Result <> '' then
        Result := Result + ',';
      Result := Result + s;
    end;
  finally
    C.Free;
  end;
end;

procedure Section(const Name: string; Comp: TCompHook; Exec: TExecHook);
begin
  GSection := Name;
  GCompHook := Comp;
  GExecHook := Exec;
  GUsesHook := nil;
  GPreCompile := nil;
  GPreLoad := nil;
end;

procedure K(const Reason: string);
begin
  GKnown := Reason;
end;

procedure Verdict(const Id, Obs, Want: string; Leak: Int64);
var
  Same: Boolean;
begin
  if GDumping then
  begin
    WriteLn(GDumpFile, Id, #9, Obs);
    Flush(GDumpFile); { a crash in the next test must not cost this one }
  end;
  Same := (Want = '?') or (Obs = Want);
  if (Leak > GLeakAllowed) and (GKnown = '') then { what a broken test leaves says nothing }
  begin
    Inc(GLeaked);
    WriteLn('LEAK: ', Id, ' [', Leak, ' bytes]');
  end;
  if GKnown <> '' then
  begin
    if Same then
    begin
      Inc(GXPass);
      WriteLn('XPASS: ', Id, ' [was known: ', GKnown, ']');
    end
    else
    begin
      Inc(GKnownFail);
      WriteLn('XFAIL: ', Id, ' [', GKnown, ']');
    end;
  end
  else if Same then
  begin
    Inc(GPassed);
    if GVerbose then
      WriteLn('PASS: ', Id);
  end
  else
  begin
    Inc(GFailed);
    WriteLn('FAIL: ', Id, ' [got "', Obs, '", want "', Want, '"]');
  end;
  if GBreak and not GStopped and ((GFailed > 0) or (GXPass > 0) or (GLeaked > 0)) then
  begin
    GStopped := True;
    WriteLn('BREAK: ', Id, ' [the run stops here]');
  end;
  GKnown := '';
  if GVerbose or GSupervised then
    Flush(Output);
end;

function Selected(const Id: string): Boolean;
begin
  Inc(GIdx);
  Result := not GStopped and (GIdx >= GFrom) and ((GOnly = '') or (Pos(GOnly, Id) > 0));
  if Result and GSupervised then
  begin
    if GKnown <> '' then
      WriteLn('RUN ', GIdx, ' ', Id, ' ~known')
    else
      WriteLn('RUN ', GIdx, ' ', Id);
    Flush(Output);
  end;
  if Result and GList then
  begin
    WriteLn(GIdx, ' ', Id);
    Result := False;
  end;
  if not Result then
    GKnown := '';
end;

type
  TKind = (kRun, kMessages);

function Once(Kind: TKind; const Src: TbtString): string;
begin
  DirtyStack;
  try
    if Kind = kRun then
      Result := Observe(Src)
    else
      Result := Messages(Src);
  except
    on E: Exception do
      Result := GOut + '#X:' + E.ClassName;
  end;
end;

procedure RunKind(Kind: TKind; const Name: string; const Src: TbtString; const Want: string);
var
  Id, Obs, Again: string;
  Leak: Int64;
begin
  Id := GSection + '.' + Name;
  if not Selected(Id) then
    Exit;
  Obs := Once(Kind, Src);
  Leak := 0;
  if GLeaks then
  begin
    { the first run fills caches; between the later ones Again and GOut stay the same size }
    Again := Once(Kind, Src);
    GOut := '';
    Leak := HeapBytes;
    Again := Once(Kind, Src);
    GOut := '';
    Leak := HeapBytes - Leak;
  end;
  Verdict(Id, Obs, Want, Leak);
end;

procedure T(const Name: string; const Src: TbtString; const Want: string);
begin
  RunKind(kRun, Name, Src, Want);
end;

procedure M(const Name: string; const Src: TbtString; const Want: string);
begin
  RunKind(kMessages, Name, Src, Want);
end;

procedure P(const Name: string; Fn: TTestProc; const Want: string);
var
  Id, Obs: string;
begin
  Id := GSection + '.' + Name;
  if not Selected(Id) then
    Exit;
  GOut := '';
  DirtyStack;
  try
    Fn();
    Obs := GOut;
  except
    on E: Exception do
      Obs := GOut + '#X:' + E.ClassName;
  end;
  Verdict(Id, Obs, Want, 0);
end;

procedure RunSuite(Run: TTestProc);
var
  i: Integer;
begin
  i := 1;
  while i <= ParamCount do
  begin
    if ParamStr(i) = '-v' then
      GVerbose := True
    else if ParamStr(i) = '-list' then
      GList := True
    else if ParamStr(i) = '-supervised' then
      GSupervised := True
    else if ParamStr(i) = '-strict' then
      GStrict := True
    else if ParamStr(i) = '-leaks' then
      GLeaks := True
    else if ParamStr(i) = '-break' then
      GBreak := True
    else if ParamStr(i) = '-only' then
    begin
      Inc(i);
      GOnly := ParamStr(i);
    end
    else if ParamStr(i) = '-from' then
    begin
      Inc(i);
      GFrom := StrToInt(ParamStr(i));
    end
    else if ParamStr(i) = '-bcdump' then
    begin
      Inc(i);
      GBCDump := ParamStr(i);
      ForceDirectories(GBCDump);
    end
    else if ParamStr(i) = '-dump' then
    begin
      Inc(i);
      AssignFile(GDumpFile, ParamStr(i));
      if FileExists(ParamStr(i)) then
        Append(GDumpFile) { behind a crash, megarun's way of going on }
      else
        Rewrite(GDumpFile);
      GDumping := True;
    end;
    Inc(i);
  end;
  {$IFDEF MSWINDOWS}
  { the global atoms the VCL adds for this process and deletes in its
    finalization, which a crash skips: megarun.py deletes them then, the
    table of the session holds 16384 }
  if GSupervised then
  begin
    WriteLn(Format('ATOMS Delphi%.8X ControlOfs%.8X%.8X WndProcPtr%.8X%.8X',
      [GetCurrentProcessId, HInstance, MainThreadID, HInstance, MainThreadID]));
    Flush(Output);
  end;
  {$ENDIF}
  Run();
  if GDumping then
    CloseFile(GDumpFile);
  if GList then
    Exit;
  WriteLn('Total: ', GPassed + GFailed + GKnownFail + GXPass, '  Passed: ', GPassed, '  Failed: ', GFailed,
    '  Known: ', GKnownFail, '  XPass: ', GXPass, '  Leaks: ', GLeaked);
  Flush(Output);
  if (GFailed > 0) or (GStrict and ((GXPass > 0) or (GLeaked > 0))) then
    ExitCode := 1;
end;

end.
