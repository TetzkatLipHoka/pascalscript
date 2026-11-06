program ProbeNexusCore;
{ The engine core of the NexusDB series (#325) as this tree has it: the places adapted for a script Char as
  wide as TbtChar, and the fix groups whose failure was an access violation or overwritten memory.
  PASS / FAIL lines, exit code 1 on any FAIL.  Build with -DPS_NATIVESTRINGS, and -DPS_USECLASSICINVOKE for the
  classic call layer.  Compiles on Delphi 7 too: checks that need a wide script Char are guarded by
  SizeOf(TbtChar). }
{$APPTYPE CONSOLE}
uses
  SysUtils, Classes, uPSUtils, uPSCompiler, uPSRuntime, uPSC_std, uPSR_std;

type
  TScrStr = {$IFDEF UNICODE}UnicodeString{$ELSE}string{$ENDIF};
  TSmall = (s0, s1);

  { in the program file on purpose: TRttiContext.GetTypes does not list it, which skipped the call of a routine
    returning it on the Rtti path }
  TProbeObj = class(TPersistent)
  private
    FC: Char;
    FI: Integer;
    FOnEv: TNotifyEvent;
    FSm: TSmall;
  public
    function GetSelfInt(X: Integer): Integer; cdecl;
    function GetSelfIntStd(X: Integer): Integer; stdcall;
  published
    property C: Char read FC write FC;
    property I: Integer read FI write FI;
    property OnEv: TNotifyEvent read FOnEv write FOnEv;
    property Sm: TSmall read FSm write FSm;
  end;

  THostRec = record
    A, B, C: Integer;
  end;
  THostArr = array[0..2] of Integer;

  TFloatMethod = function(X: Integer; D: Double; const S: TbtString): Double of object;
  TAnsiMethod = function(const A: TbtAnsiString; C: AnsiChar; W: TbtChar): Integer of object;
  TAnsiResultMethod = function(X: Integer): AnsiChar of object;
  TAnsiStringResultMethod = function(X: Integer): TbtAnsiString of object;

var
  Fails: Integer = 0;
  Passes: Integer = 0;
  LastLog: string;
  CurExec: TPSExec;
  CbCalls: Integer;
  HostPWide: array[0..3] of WideChar;
  HostPAnsi: array[0..3] of AnsiChar;
  HostObj: TProbeObj;

function TProbeObj.GetSelfInt(X: Integer): Integer;
begin
  Result := FI + X;
end;

function TProbeObj.GetSelfIntStd(X: Integer): Integer;
begin
  Result := FI + X;
end;

procedure Report(Ok: Boolean; const Title: string; const Extra: string = '');
begin
  if Ok then
  begin
    Inc(Passes);
    WriteLn('PASS: ', Title);
  end
  else
  begin
    Inc(Fails);
    WriteLn('FAIL: ', Title, ' ', Extra);
  end;
end;

procedure ScrCheck(b: Boolean; const Msg: TbtString);
begin
  Report(b, string(Msg));
end;

procedure ScrLog(const S: TbtString);
begin
  LastLog := string(S);
end;

function HostChar: TbtChar;
begin
  {$IF SizeOf(TbtChar) = 2}
  Result := TbtChar(Word($0141));
  {$ELSE}
  Result := TbtChar($E4);
  {$IFEND}
end;

function HostNewObj: TProbeObj;
begin
  Inc(CbCalls);
  Result := TProbeObj.Create;
  Result.I := 9;
end;

function HostRecord: THostRec;
begin
  Result.A := 7;
  Result.B := 8;
  Result.C := 9;
end;

function HostStaticArray: THostArr;
begin
  Result[0] := 7;
  Result[1] := 8;
  Result[2] := 9;
end;

function HostAnsiChar: AnsiChar;
begin
  Result := AnsiChar('q');
end;

function HostAnsiString: TbtAnsiString;
begin
  Result := 'as';
end;

function HostPAnsiChar: PAnsiChar;
begin
  HostPAnsi[0] := 'p'; HostPAnsi[1] := 'a'; HostPAnsi[2] := #0;
  Result := @HostPAnsi[0];
end;

function HostPWideChar: PWideChar;
begin
  HostPWide[0] := 'p'; HostPWide[1] := WideChar(Word($0141)); HostPWide[2] := #0;
  Result := @HostPWide[0];
end;

function HostCharBack(C: TbtChar): Integer;
begin
  Result := Ord(C);
end;

{ runs the script routine CALLBACK, which grows the script's stack, then writes its var parameter }
function HostCallBack(var V: Integer): Integer;
var
  lNo: Cardinal;
begin
  Inc(CbCalls);
  lNo := CurExec.GetProc('CALLBACK');
  CurExec.RunProcP([], lNo);
  V := 77;
  Result := 55;
end;

{ runs the script routine RAISER and handles what it raises }
function HostCallRaiser: Integer;
var
  lNo: Cardinal;
begin
  lNo := CurExec.GetProc('RAISER');
  Result := 0;
  try
    CurExec.RunProcP([], lNo);
    Result := 1;
  except
    on E: Exception do
      Result := 2;
  end;
end;

{ a script routine made a method: its arguments and result across the native method handler }
function HostCallMethods: Integer;
var
  lFloat: TFloatMethod;
  lAnsi: TAnsiMethod;
  lCharResult: TAnsiResultMethod;
  lStrResult: TAnsiStringResultMethod;
  lCount: Integer;
begin
  Result := 0;
  TMethod(lFloat) := CurExec.GetProcAsMethodN('SCRIPTFLOAT');
  TMethod(lAnsi) := CurExec.GetProcAsMethodN('SCRIPTANSI');
  if lFloat(2, 1.5, 'abc') = 6.5 then
    Inc(Result);
  if lAnsi('hello', 'x', 'y') = 5 + Ord('x') + Ord('y') then
    Inc(Result, 10);
  lCount := Result;
  TMethod(lCharResult) := CurExec.GetProcAsMethodN('SCRIPTANSICHARRESULT');
  if lCharResult(1) = 'r' then
    Inc(lCount, 1000);
  TMethod(lStrResult) := CurExec.GetProcAsMethodN('SCRIPTANSISTRINGRESULT');
  if lStrResult(1) = 'rs' then
    Inc(lCount, 10000);
  TMethod(lFloat) := CurExec.GetProcAsMethodN('SCRIPTRAISES');
  try
    lFloat(1, 1, '');
  except
    Inc(lCount, 100);
  end;
  Result := lCount;
end;

{ an event a host assigned, read by the script and written back }
procedure HostEvent(Self, Sender: TObject);
begin
  Inc(CbCalls);
end;

function HostEventFires: Integer;
begin
  CbCalls := 0;
  if Assigned(HostObj.OnEv) then
    HostObj.OnEv(HostObj);
  Result := CbCalls;
end;

function GetHostObj: TPersistent;
begin
  Result := HostObj;
end;

function SumStd(const A: array of Integer): Integer; stdcall;
var
  I: Integer;
begin
  Result := 0;
  for I := Low(A) to High(A) do
    Result := Result + A[I];
end;

{$IFNDEF FPC} // an FPC cdecl open array has no high bound
function SumCdecl(const A: array of Integer): Integer; cdecl;
var
  I: Integer;
begin
  Result := 0;
  for I := Low(A) to High(A) do
    Result := Result + A[I];
end;
{$ENDIF}

function NoParamInt64Cdecl: Int64; cdecl;
begin
  Result := Int64($123456789A);
end;

procedure HostVarOpenInts(var A: array of Integer);
var
  I: Integer;
begin
  for I := Low(A) to High(A) do
    A[I] := A[I] * 2;
end;

function MakeHostEvent: TMethod;
begin
  Result.Code := @HostEvent;
  Result.Data := HostObj;
end;

function ScriptUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
var
  cl: TPSCompileTimeClass;
begin
  Result := Name = 'SYSTEM';
  if not Result then
    Exit;
  Sender.AddDelphiFunction('procedure Check(b: Boolean; const Msg: string)');
  Sender.AddDelphiFunction('procedure Log(const S: string)');
  Sender.AddDelphiFunction('function HostChar: Char');
  Sender.AddDelphiFunction('function HostAnsiChar: AnsiChar');
  Sender.AddDelphiFunction('function HostAnsiString: AnsiString');
  Sender.AddDelphiFunction('function HostPAnsiChar: PAnsiChar');
  Sender.AddDelphiFunction('function HostPWideChar: PWideChar');
  Sender.AddDelphiFunction('function HostCharBack(C: Char): Integer');
  Sender.AddDelphiFunction('function HostCallBack(var V: Integer): Integer');
  Sender.AddDelphiFunction('function HostCallRaiser: Integer');
  Sender.AddDelphiFunction('function SumStd(const A: array of Integer): Integer');
  {$IFNDEF FPC}
  Sender.AddDelphiFunction('function SumCdecl(const A: array of Integer): Integer');
  {$ENDIF}
  Sender.AddDelphiFunction('function NoParamInt64Cdecl: Int64');
  Sender.AddDelphiFunction('function HostCallMethods: Integer');
  Sender.AddDelphiFunction('function HostEventFires: Integer');
  Sender.AddDelphiFunction('procedure HostVarOpenInts(var A: array of Integer)');
  Sender.AddConstantN('KANSI', 'AnsiString').SetString('ka');
  Sender.AddConstantN('KANSICHAR', 'AnsiChar').SetString('k');
  SIRegister_Std(Sender);
  if Sender.FindType('TNOTIFYEVENT') = nil then
    Sender.AddTypeS('TNotifyEvent', 'procedure(Sender: TObject)');
  Sender.AddTypeS('TSmall', '(s0, s1, s2, s3)');
  cl := Sender.AddClassN(Sender.FindClass('TPersistent'), 'TProbeObj');
  cl.RegisterProperty('Sm', 'TSmall', iptRW);
  cl.RegisterProperty('C', 'Char', iptRW);
  cl.RegisterProperty('I', 'Integer', iptRW);
  cl.RegisterProperty('OnEv', 'TNotifyEvent', iptRW);
  Sender.AddDelphiFunction('function HostNewObj: TProbeObj');
  Sender.AddTypeS('THostRec', 'record A, B, C: Integer; end');
  Sender.AddTypeS('THostArr', 'array[0..2] of Integer');
  Sender.AddDelphiFunction('function HostRecord: THostRec');
  Sender.AddDelphiFunction('function HostStaticArray: THostArr');
  Sender.AddDelphiFunction('function ObjCdecl(X: Integer): Integer');
  Sender.AddDelphiFunction('function GetHostObj: TPersistent');
  Sender.AddDelphiFunction('function ObjStd(X: Integer): Integer');
  cl.RegisterMethod('constructor Create');
end;

procedure RegisterHost(E: TPSExec; CI: TPSRuntimeClassImporter);
var
  rc: TPSRuntimeClass;
begin
  E.RegisterDelphiFunction(@ScrCheck, 'CHECK', cdRegister);
  E.RegisterDelphiFunction(@ScrLog, 'LOG', cdRegister);
  E.RegisterDelphiFunction(@HostChar, 'HOSTCHAR', cdRegister);
  E.RegisterDelphiFunction(@HostAnsiChar, 'HOSTANSICHAR', cdRegister);
  E.RegisterDelphiFunction(@HostAnsiString, 'HOSTANSISTRING', cdRegister);
  E.RegisterDelphiFunction(@HostPAnsiChar, 'HOSTPANSICHAR', cdRegister);
  E.RegisterDelphiFunction(@HostPWideChar, 'HOSTPWIDECHAR', cdRegister);
  E.RegisterDelphiFunction(@HostCharBack, 'HOSTCHARBACK', cdRegister);
  E.RegisterDelphiFunction(@HostCallBack, 'HOSTCALLBACK', cdRegister);
  E.RegisterDelphiFunction(@HostCallRaiser, 'HOSTCALLRAISER', cdRegister);
  E.RegisterDelphiFunction(@SumStd, 'SUMSTD', cdStdCall);
  {$IFNDEF FPC}
  E.RegisterDelphiFunction(@SumCdecl, 'SUMCDECL', cdCdecl);
  {$ENDIF}
  E.RegisterDelphiFunction(@NoParamInt64Cdecl, 'NOPARAMINT64CDECL', cdCdecl);
  E.RegisterDelphiFunction(@HostCallMethods, 'HOSTCALLMETHODS', cdRegister);
  E.RegisterDelphiFunction(@HostEventFires, 'HOSTEVENTFIRES', cdRegister);
  E.RegisterDelphiFunction(@GetHostObj, 'GETHOSTOBJ', cdRegister);
  E.RegisterDelphiFunction(@HostNewObj, 'HOSTNEWOBJ', cdRegister);
  E.RegisterDelphiFunction(@HostRecord, 'HOSTRECORD', cdRegister);
  E.RegisterDelphiFunction(@HostStaticArray, 'HOSTSTATICARRAY', cdRegister);
  E.RegisterDelphiFunction(@HostVarOpenInts, 'HOSTVAROPENINTS', cdRegister);
  RIRegister_Std(CI);
  rc := CI.Add(TProbeObj);
  rc.RegisterConstructor(@TProbeObj.Create, 'CREATE');
  E.RegisterDelphiMethod(HostObj, @TProbeObj.GetSelfInt, 'OBJCDECL', cdCdecl);
  E.RegisterDelphiMethod(HostObj, @TProbeObj.GetSelfIntStd, 'OBJSTD', cdStdCall);
  RegisterClassLibraryRuntime(E, CI);
end;

{ compile + load + run; aExpectCompile False: a refused compile is the pass, and no exception may escape }
function Run(const aTitle: string; const aSrc: TbtString; aReportOk: Boolean = False): Boolean;
var
  C: TPSPascalCompiler;
  E: TPSExec;
  CI: TPSRuntimeClassImporter;
  D: TbtAnsiString;
  I: Integer;
  lMsg: string;
begin
  Result := False;
  C := TPSPascalCompiler.Create;
  E := TPSExec.Create;
  CI := TPSRuntimeClassImporter.Create;
  CurExec := E;
  try
    try
      C.OnUses := ScriptUses;
      if not C.Compile(aSrc) then
      begin
        lMsg := '';
        for I := 0 to C.MsgCount - 1 do
          lMsg := lMsg + string(C.Msg[I].MessageToString) + ' ';
        Report(False, aTitle, 'compile: ' + lMsg);
        Exit;
      end;
      C.GetOutput(D);
      RegisterHost(E, CI);
      if not E.LoadData(D) then
      begin
        Report(False, aTitle, 'load: ' + string(PSErrorToString(E.ExceptionCode, E.ExceptionString)));
        Exit;
      end;
      if not E.RunScript or (E.ExceptionCode <> erNoError) then
      begin
        Report(False, aTitle, 'run: ' + string(PSErrorToString(E.ExceptionCode, E.ExceptionString)));
        Exit;
      end;
      Result := True;
      if aReportOk then
        Report(True, aTitle);
    except
      on Ex: Exception do
        Report(False, aTitle, 'exception ' + Ex.ClassName + ': ' + Ex.Message);
    end;
  finally
    CurExec := nil;
    E.Free;
    CI.Free;
    C.Free;
  end;
end;

{ must be refused at compile time, without an exception out of Compile }
procedure Refused(const aTitle: string; const aSrc: TbtString);
var
  C: TPSPascalCompiler;
begin
  C := TPSPascalCompiler.Create;
  try
    try
      C.OnUses := ScriptUses;
      { refused by the script, not by the host's declarations }
      if C.Compile(aSrc) then
        Report(False, aTitle, 'compiled')
      else
        Report((C.MsgCount > 0) and (Pos('System(', string(C.Msg[0].MessageToString)) = 0), aTitle + ': ' +
          string(C.Msg[0].MessageToString), 'in the host declarations');
    except
      on Ex: Exception do
        Report(False, aTitle, 'exception ' + Ex.ClassName + ': ' + Ex.Message);
    end;
  finally
    C.Free;
  end;
end;

{ --- widths --- }

procedure WidthCharResults;
begin
  {$IF SizeOf(TbtChar) = 2}
  Run('Char result', 'begin Check(Ord(HostChar) = $141, ''a Char result keeps its high byte''); ' +
    'Check(HostCharBack(HostChar) = $141, ''a Char argument keeps its high byte''); end.');
  {$ELSE}
  Run('Char result', 'begin Check(Ord(HostChar) = $E4, ''a Char result''); end.');
  {$IFEND}
  Run('Ansi results', 'var a: AnsiChar; s: AnsiString; p: PAnsiChar; begin ' +
    'a := HostAnsiChar; Check(a = ''q'', ''an AnsiChar result reaches the script''); ' +
    's := HostAnsiString; Check(s = ''as'', ''an AnsiString result reaches the script''); ' +
    'p := HostPAnsiChar; s := p; Check(s = ''pa'', ''a PAnsiChar result reaches the script''); end.');
  {$IF SizeOf(TbtChar) = 2}
  Run('PWideChar result', 'var w: PWideChar; u: UnicodeString; begin ' +
    'w := HostPWideChar; u := w; Check((Length(u) = 2) and (Ord(u[2]) = $141), ''a PWideChar result reaches the script''); end.');
  {$IFEND}
end;

procedure WidthConstants;
begin
  Run('host constants', 'var s: AnsiString; c: AnsiChar; begin s := KANSI; ' +
    'Check(s = ''ka'', ''an AnsiString constant is an operand''); c := KANSICHAR; ' +
    'Check(c = ''k'', ''an AnsiChar constant is an operand''); end.');
  {$IF SizeOf(TbtChar) = 2}
  Run('wide folding', 'var u: UnicodeString; begin ' +
    'Check(not (''A'' = #$0100), ''a constant compares with a wide one by its text''); ' +
    'Check(''A'' < #$0100, ''a constant orders with a wide one by its text''); ' +
    'u := ''A'' + #$0100; Check((Length(u) = 2) and (Ord(u[2]) = $100), ''the sum with a wide constant stays wide''); end.');
  Run('wide compare, variables', 'var a: AnsiString; ac: AnsiChar; w: UnicodeString; s: string; wc: WideChar; begin ' +
    'a := ''A''; ac := ''A''; wc := #$0100; w := wc; s := w; ' +
    'Check(not (a = w), ''AnsiString = UnicodeString by text''); Check(a < w, ''AnsiString < UnicodeString by text''); ' +
    'Check(not (a = s), ''AnsiString = string by text''); Check(not (ac = wc), ''AnsiChar = WideChar by text''); ' +
    'Check(not (w = a), ''UnicodeString = AnsiString by text''); Check(not (s = a), ''string = AnsiString by text''); end.');
  {$IFEND}
  Run('AnsiString sum', 'var a: AnsiString; ac: AnsiChar; begin a := ''x''; a := a + ''y''; Check(a = ''xy'', ''AnsiString sum''); ' +
    'ac := ''z''; a := a + ac; Check(a = ''xyz'', ''AnsiString + AnsiChar''); end.');
end;

procedure WidthAnyString;
begin
  Run('AnyString', 'var a: AnsiString; ac: AnsiChar; c: Char; s: string; wc: WideChar; u: UnicodeString; begin ' +
    'a := ''hello''; Check(Copy(a, 2, 2) = ''el'', ''Copy of an AnsiString''); ' +
    'ac := ''q''; Check(Copy(ac, 1, 1) = ''q'', ''Copy of an AnsiChar is a string''); Check(Copy(ac, 2, 1) = '''', ''Copy of an AnsiChar past it''); ' +
    'c := ''r''; Check(Copy(c, 2, 1) = '''', ''Copy of a Char past it''); s := Copy(c, 1, 1); Check(s = ''r'', ''Copy of a Char''); ' +
    'wc := #$0100; u := Copy(wc, 1, 1); Check(Ord(u[1]) = $100, ''Copy of a WideChar stays wide''); ' +
    'u := wc; Check(Copy(Copy(u, 1, 1), 1, 1) = u, ''Copy of Copy stays wide''); ' +
    'Check(Length(StringOfChar(ac, 3)) = 3, ''StringOfChar of an AnsiChar''); ' +
    's := StringOfChar(c, 2); Check(s = ''rr'', ''StringOfChar of a Char''); ' +
    'Check(Pos(a, a) = 1, ''Pos of AnsiStrings''); end.');
  {$IF SizeOf(TbtChar) = 2}
  Run('AnyString, wide', 'var wc: WideChar; u: UnicodeString; begin wc := #$0100; ' +
    'u := StringOfChar(wc, 2); Check(Ord(u[2]) = $100, ''StringOfChar of a WideChar stays wide''); ' +
    'Check(Pos(''A'', u + ''A'') = 3, ''Pos with a wide text''); end.');
  {$IFEND}
  Refused('StringOfChar refuses a string', 'begin StringOfChar(''ab'', 2); end.');
end;

procedure WidthSets;
begin
  Run('Include, a set of characters', 'type TCS = set of AnsiChar; var s: TCS; ac: AnsiChar; c: Char; begin s := []; ' +
    'ac := ''a''; Include(s, ac); Check(ac in s, ''Include an AnsiChar''); ' +
    'c := ''b''; Include(s, c); Check(c in s, ''Include a Char''); ' +
    'Exclude(s, c); Check(not (c in s), ''Exclude a Char''); Exclude(s, ac); Check(not (ac in s), ''Exclude an AnsiChar''); end.');
  Run('Include past the set', 'type TEn = (e1, e2); TSE = set of TEn; TRe = record a: TSE; b: Byte; end; var r: TRe; ok: Boolean; begin ' +
    'r.b := 0; ok := False; try Include(r.a, TEn(8)); except ok := True; end; ' +
    'Check(ok, ''a member past the set is refused''); Check(r.b = 0, ''the memory after the set stays''); end.');
  {$IF SizeOf(TbtChar) = 2}
  Run('Include, a wide Char', 'type TCS = set of AnsiChar; var s: TCS; c: Char; ok: Boolean; begin s := []; c := #$0141; ok := False; ' +
    'try Include(s, c); except ok := True; end; Check(ok, ''a Char past the set of characters is refused''); end.');
  {$IFEND}
  Refused('a Char into a set of an enumeration', 'type TEn = (e1, e2); TSE = set of TEn; var s: TSE; c: Char; begin Include(s, c); end.');
  Refused('an AnsiChar into a set of an enumeration', 'type TEn = (e1, e2); TSE = set of TEn; var s: TSE; c: AnsiChar; begin Include(s, c); end.');
end;

procedure WidthTypes;
begin
  {$IF SizeOf(TbtChar) = 2}
  Run('string and UnicodeString', 'procedure P(var u: UnicodeString); begin u := u + ''x''; end; ' +
    'procedure Q(var s: string); begin s := s + ''y''; end; ' +
    'var s: string; u: UnicodeString; begin s := ''a''; P(s); Check(s = ''ax'', ''a string for a var UnicodeString''); ' +
    'u := ''b''; Q(u); Check(u = ''by'', ''a UnicodeString for a var string''); end.');
  Refused('AnsiString for a var string', 'procedure Q(var s: string); begin end; var a: AnsiString; begin Q(a); end.');
  {$IFEND}
  Run('array by enumeration', 'type TEn = (e1, e2, e3); var a: array[TEn] of Integer; b: array[e2..e3] of Integer; begin ' +
    'a[e3] := 5; Check(a[e3] = 5, ''array[enum]''); b[e3] := 6; Check(b[e3] = 6, ''array[enum..enum]''); ' +
    'Check(Length(b) = 2, ''its length''); end.');
end;

procedure WidthPublishedChar;
begin
  {$IF SizeOf(TbtChar) = 2}
  Run('published Char', 'var o: TProbeObj; begin o := TProbeObj.Create; o.C := #$0141; ' +
    'Check(Ord(o.C) = $141, ''a published Char keeps its high byte''); o.Free; end.');
  {$ELSE}
  Run('published Char', 'var o: TProbeObj; begin o := TProbeObj.Create; o.C := ''x''; ' +
    'Check(o.C = ''x'', ''a published Char''); o.Free; end.');
  {$IFEND}
end;

procedure WidthCastCatch;
begin
  Run('errors are caught once', 'var s: string; hits: Integer; ok: Boolean; begin s := ''a''; hits := 0; ok := False; ' +
    'try try s[5] := ''x''; finally hits := hits + 1; end; except ok := True; end; ' +
    'Check(ok and (hits = 1), ''an external routine''''s error reaches the handler''); ' +
    'ok := False; try Check(StrGet(s, 9) = ''z'', ''not reached''); except ok := True; end; Check(ok, ''StrGet''''s error is caught''); ' +
    'ok := False; try ok := False; s := s; except ok := False; end; Check(not ok, ''nothing pending''); end.');
end;

{ a routine that reports its error and answers False: the error is reported once, the handler runs }
procedure ReportedAndFalse;
begin
  Run('reported, then False', 'var o: TProbeObj; hits: Integer; ok: Boolean; begin o := TProbeObj.Create; hits := 0; ok := False; ' +
    'try try o.Sm := s3; finally hits := hits + 1; end; except ok := True; end; ' +
    'Check(ok and (hits = 1), ''a value outside the property is caught once''); o.Free; end.');
end;

procedure WidthFastUpper;
var
  a, b, u: TbtString;
begin
  a := TbtString(Copy('mixedCase', 1, 9));
  b := a;
  u := FastUpperCase(b);
  Report(a = 'mixedCase', 'FastUpperCase leaves the shared text', string(a));
  Report(u = 'MIXEDCASE', 'FastUpperCase gives the upper case', string(u));
  a := TbtString(Copy('MIXEDCASE', 1, 9));
  b := a;
  u := FastLowerCase(b);
  Report(a = 'MIXEDCASE', 'FastLowerCase leaves the shared text', string(a));
end;

{ --- groups that were an access violation or overwritten memory --- }

procedure CrashCompile;
begin
  Refused('[nil]', 'type TEn = (e1); TSE = set of TEn; var s: TSE; begin s := [nil]; end.');
  Refused('a[nil]', 'var a: array of Integer; begin a[nil] := 1; end.');
  Refused('s[nil]', 'var s: string; begin s[nil] := ''a''; end.');
  Refused('s[1] := nil', 'var s: string; begin s[1] := nil; end.');
  Refused('Pos(nil)', 'begin Check(Pos(nil, ''x'') = 0, ''''); end.');
  Refused('Length(nil)', 'begin Check(Length(nil) = 0, ''''); end.');
  Refused('Low(nil)', 'begin Check(Low(nil) = 0, ''''); end.');
  Refused('High(nil)', 'begin Check(High(nil) = 0, ''''); end.');
  Refused('Include(s, nil)', 'type TEn = (e1); TSE = set of TEn; var s: TSE; begin Include(s, nil); end.');
  Refused('case of nil', 'var x: Integer; begin case nil of 1: x := 1; end; end.');
  Refused('with a refused call', 'function F(i: Integer): Integer; begin Result := i; end; begin with F(''x'') do ; end.');
end;

procedure CrashArrays;
begin
  Run('SetLength', 'var a: array of Integer; ok: Boolean; begin SetLength(a, 2); a[1] := 7; ok := False; ' +
    'try SetLength(a, -1); except ok := True; end; Check(ok and (Length(a) = 2) and (a[1] = 7), ''a negative length is refused and leaves the array''); ' +
    'ok := False; try SetLength(a, 1073741825); except ok := True; end; Check(ok and (Length(a) = 2), ''a length past the size is refused''); end.');
  Run('array aliases', 'type TI = array of Integer; procedure Assign(var d, s: TI); begin d := s; end; ' +
    'var a, b: TI; begin SetLength(a, 2); a[0] := 3; Assign(a, a); Check((Length(a) = 2) and (a[0] = 3), ''an array assigned to itself stays''); ' +
    'b := a; SetLength(a, Length(a)); a[0] := 5; Check(b[0] = 3, ''SetLength to its own length makes it unique''); end.');
  Run('var open array', 'var a: array of Integer; begin SetLength(a, 2); a[0] := 2; a[1] := 3; HostVarOpenInts(a); ' +
    'Check((a[0] = 4) and (a[1] = 6), ''a var open array reaches the routine''); end.');
  Run('open array, the other conventions', 'var a: array of Integer; begin SetLength(a, 3); a[0] := 1; a[1] := 2; a[2] := 3; ' +
    'Check(SumStd(a) = 6, ''stdcall open array''); ' +
    {$IFNDEF FPC}'Check(SumCdecl(a) = 6, ''cdecl open array''); ' +{$ENDIF}
    'end.');
  Run('index in 64 bits', 'var a: array of Integer; i: Int64; s: string; ok: Boolean; begin SetLength(a, 1); i := 4294967296; ok := False; ' +
    'try a[i] := 7; except ok := True; end; Check(ok and (a[0] = 0), ''a 64-bit index is not narrowed''); ' +
    's := ''a''; i := 4294967297; ok := False; try s[i] := ''x''; except ok := True; end; Check(ok and (s = ''a''), ''a 64-bit string index is not narrowed''); end.');
end;

procedure CrashHostCalls;
var
  lEvent: TNotifyEvent;
begin
  Run('native call grows the stack', 'procedure CallBack; var a, b, c, d, e, f, g, h: array[0..4095] of Integer; ' +
    'begin a[1] := 1; b[1] := 1; c[1] := 1; d[1] := 1; e[1] := 1; f[1] := 1; g[1] := 1; h[1] := 1; end; ' +
    'var li, v: Integer; begin li := HostCallBack(v); Check(li = 55, ''the result survives the moved stack''); ' +
    'Check(v = 77, ''the var parameter survives the moved stack''); end.');
  Run('host handles a script''s exception', 'procedure Raiser; begin RaiseException(erCustomError, ''boom''); end; ' +
    'var r, after: Integer; begin after := 0; r := HostCallRaiser; after := 1; Check(r = 2, ''the host got the exception''); ' +
    'Check(after = 1, ''the script goes on behind it''); end.');
  {$IF not (defined(FPC) and defined(CPUX64))} // empty_methods_handler: the call layer has no such stub there
  Run('script routines as methods', 'function ScriptFloat(X: Integer; D: Double; const S: string): Double; begin Result := X + D + Length(S); end; ' +
    'function ScriptAnsi(const A: AnsiString; C: AnsiChar; W: Char): Integer; begin Result := Length(A) + Ord(C) + Ord(W); end; ' +
    'function ScriptRaises(X: Integer; D: Double; const S: string): Double; begin RaiseException(erCustomError, ''m''); end; ' +
    'function ScriptAnsiCharResult(X: Integer): AnsiChar; begin Result := ''r''; end; ' +
    'function ScriptAnsiStringResult(X: Integer): AnsiString; begin Result := ''rs''; end; ' +
    'var r: Integer; begin r := HostCallMethods; Check(r mod 10 = 1, ''floats and a string across the method handler''); ' +
    'Check((r div 10) mod 10 = 1, ''an AnsiString, an AnsiChar and a Char across the method handler''); ' +
    'Check((r div 100) mod 10 = 1, ''a script exception reaches the native caller''); ' +
    'Check((r div 1000) mod 10 = 1, ''an AnsiChar result across the method handler''); ' +
    'Check((r div 10000) mod 10 = 1, ''an AnsiString result across the method handler''); end.');
  {$IFEND}
  TMethod(lEvent) := MakeHostEvent;
  HostObj.OnEv := lEvent;
  Run('a host''s event read and written back', 'var o: TProbeObj; e: TNotifyEvent; begin o := TProbeObj(GetHostObj); e := o.OnEv; o.OnEv := e; ' +
    'Check(HostEventFires = 1, ''the event survives''); end.');
  HostObj.OnEv := nil;
  Run('Int64 result, cdecl, no parameters', 'begin Check(NoParamInt64Cdecl = $123456789A, ''its high half''); end.');
  Run('method, cdecl and stdcall', 'begin Check(ObjCdecl(2) = 42, ''a cdecl method gets its Self''); Check(ObjStd(3) = 43, ''a stdcall method gets its Self''); end.');
  Run('nil method and objects', 'type TNoParamProc = procedure; var o: TObject; pf: TNoParamProc; ok: Boolean; begin o := nil; o.Free; Check(True, ''Free of nil''); ' +
    'pf := nil; ok := False; try pf(); except ok := True; end; Check(ok, ''a call through a nil procedural variable raises''); end.');
  Run('Variant into an object', 'var o: TObject; v: Variant; begin o := nil; o := v; Check(o = nil, ''an empty Variant makes nil''); end.');
end;

{ a result whose type the Rtti path cannot find: called, or refused with an error -- never skipped in silence }
procedure ResultTypes;
begin
  Run('class results', 'var o: TProbeObj; begin o := HostNewObj; Check((o <> nil) and (o.I = 9), ''a routine returning a class runs''); o.Free; ' +
    'o := TProbeObj.Create; Check(o <> nil, ''a constructor runs''); o.Free; end.');
  Run('record result', 'var r: THostRec; ok: Boolean; begin ok := True; r.A := 0; try r := HostRecord; except ok := False; end; ' +
    'Check((ok and (r.A = 7) and (r.C = 9)) or (not ok and (r.A = 0)), ''a record result is called or refused''); end.');
  Run('static array result', 'var r: THostArr; ok: Boolean; begin ok := True; r[0] := 0; try r := HostStaticArray; except ok := False; end; ' +
    'Check((ok and (r[0] = 7) and (r[2] = 9)) or (not ok and (r[0] = 0)), ''a static array result is called or refused''); end.');
end;

procedure CrashPChars;
begin
  Run('PChar owns its text', 'var a, b: PChar; s: string; begin s := ''one''; a := s; b := a; a := ''two''; s := b; ' +
    'Check(s = ''one'', ''a PChar from a PChar keeps its text''); end.');
  Run('PAnsiChar owns its text', 'var a, b: PAnsiChar; s: AnsiString; begin s := ''one''; a := s; b := a; a := ''two''; s := b; ' +
    'Check(s = ''one'', ''a PAnsiChar from a PAnsiChar keeps its text''); end.');
end;

procedure SemanticGroups;
begin
  Run('flow', 'var i, n, hits: Integer; begin n := 2; hits := 0; for i := 1 to n do begin n := 5; hits := hits + 1; end; ' +
    'Check(hits = 2, ''a for loop computes its end once''); hits := 0; for i := 1 to 3 do try if i = 2 then Break; hits := hits + 1; finally hits := hits + 10; end; ' +
    'Check(hits = 21, ''Break leaves through the finally''); end.');
  Run('with depth', 'type TR = record a: Integer; end; TS = record b: Integer; end; var r1: TR; r2: TS; i, l: Integer; ' +
    'begin l := 7; for i := 1 to 2 do with r1, r2 do begin a := 1; b := 2; Break; end; Check(l = 7, ''Break out of a with keeps the stack''); end.');
  Run('numbers', 'var b: Byte; c: Cardinal; i: Integer; i6: Int64; begin i := 300; b := Byte(i); Check(b = 44, ''a cast keeps its own type''); ' +
    'c := 4294967295; i := -1; Check(not (c = i), ''an integer compare is by value''); Check(Round(5000000000.4) = 5000000000, ''Round in 64 bits''); ' +
    'i6 := 4294967297; b := 10; Check(b div i6 = 0, ''a divisor in 64 bits''); end.');
  Refused('Exit(value)', 'function F: Integer; begin Result := 3; end; function G: Integer; begin Exit(F()); end; begin end.');
end;

begin
  HostObj := TProbeObj.Create;
  HostObj.I := 40;
  WriteLn('host: CompilerVersion ', {$IFDEF CONDITIONALEXPRESSIONS}CompilerVersion:0:1{$ELSE}0{$ENDIF},
    ', ptr=', SizeOf(Pointer) * 8, ' bit, SizeOf(TbtChar)=', SizeOf(TbtChar),
    {$IFDEF PS_USECLASSICINVOKE}', classic'{$ELSE}', rtti-or-classic by compiler'{$ENDIF});
  WidthCharResults;
  WidthConstants;
  WidthAnyString;
  WidthSets;
  WidthTypes;
  WidthPublishedChar;
  WidthCastCatch;
  ReportedAndFalse;
  WidthFastUpper;
  CrashCompile;
  CrashArrays;
  CrashHostCalls;
  ResultTypes;
  CrashPChars;
  SemanticGroups;
  WriteLn;
  WriteLn('Passed: ', Passes, '  Failed: ', Fails);
  if Fails > 0 then
    Halt(1);
end.
