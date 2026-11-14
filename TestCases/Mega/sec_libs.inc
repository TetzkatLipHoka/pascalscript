{ The import libraries without VCL: what the tables libs_*.py share, and what a table cannot express. }

{$IFNDEF FPC}
  {$IF CompilerVersion >= 21}{$DEFINE LIB_CV21}{$IFEND}
  {$IF CompilerVersion >= 23}{$DEFINE LIB_CV23}{$IFEND}
  {$IF CompilerVersion >= 24}{$DEFINE LIB_CV24}{$IFEND}
  {$IF CompilerVersion >= 28}{$DEFINE LIB_CV28}{$IFEND}
{$ELSE}
  {$DEFINE LIB_CV23} { PascalScriptFPC.inc: FPC counts as 23 in the version guards of the library }
{$ENDIF}

{$IF defined(CPUX64) or defined(CPUX86_64)}{$DEFINE LIB_64}{$IFEND}
{$IF defined(LIB_64) or defined(FPC)}{$DEFINE LIB_SLEEPSAFE}{$IFEND}
{ DateTimeToUnix and UnixToDateTime with a second parameter for UTC: not in Delphi 7 and 2009 }
{$IF defined(LIB_CV24) or defined(FPC)}{$DEFINE LIB_UTCARG}{$IFEND}
{ what a wrong overload can do on the stack of a Unicode Delphi on Win32: it can end the program, not always }
{$IF defined(UNICODE) and not defined(LIB_64) and not defined(FPC)}{$DEFINE LIB_U32}{$IFEND}
{$I libs_groups.inc}
{$I libs_common.inc}

var
  GStdLibClasses: TPSRuntimeClassImporter = nil;
  GLibComInit: Boolean = False;

procedure LibCompHost(Sender: TPSPascalCompiler);
begin
  Sender.AddDelphiFunction('procedure LibFmtOn');
  Sender.AddDelphiFunction('procedure LibFmtOff');
  Sender.AddDelphiFunction('function LibTemp(const Name: string): string');
  Sender.AddDelphiFunction('procedure LibTempDel');
  Sender.AddDelphiFunction('function LibTouch(const Name: string; Size: Integer): string');
  Sender.AddDelphiFunction('function LibExists(const Name: string): Boolean');
  Sender.AddDelphiFunction('function LibDirExists(const Name: string): Boolean');
  Sender.AddDelphiFunction('function LibPtr(const s: string): Pointer');
  {$IFDEF LIB_CV28}
  if Sender.FindType('TWin32FindData') <> nil then
    Sender.AddTypeCopyN('TDateTimeInfoRec', 'TWin32FindData'); { as uPSC_SysUtils declares it }
  {$ENDIF}
  {$IFDEF FPC}
  Sender.AddTypeS('TLibFloats', 'array of Extended');
  {$ELSE}
  {$IF CompilerVersion < 22}
  Sender.AddTypeS('TLibFloats', 'array of Double');
  {$ELSE}
  Sender.AddTypeS('TLibFloats', 'array of Extended');
  {$IFEND}
  {$ENDIF}
end;

procedure LibExecHost(Exec: TPSExec);
begin
  LibFmtOff; { what a test that stopped early left }
  Exec.RegisterDelphiFunction(@LibFmtOn, 'LibFmtOn', cdRegister);
  Exec.RegisterDelphiFunction(@LibFmtOff, 'LibFmtOff', cdRegister);
  Exec.RegisterDelphiFunction(@LibTemp, 'LibTemp', cdRegister);
  Exec.RegisterDelphiFunction(@LibTempDel, 'LibTempDel', cdRegister);
  Exec.RegisterDelphiFunction(@LibTouch, 'LibTouch', cdRegister);
  Exec.RegisterDelphiFunction(@LibExists, 'LibExists', cdRegister);
  Exec.RegisterDelphiFunction(@LibDirExists, 'LibDirExists', cdRegister);
  Exec.RegisterDelphiFunction(@LibPtr, 'LibPtr', cdRegister);
end;

procedure CompLibsT(Sender: TPSPascalCompiler);
begin
  CompLibs(Sender);
  LibCompHost(Sender);
end;

procedure ExecLibsT(Exec: TPSExec);
begin
  ExecLibs(Exec);
  LibExecHost(Exec);
end;

procedure CompMathT(Sender: TPSPascalCompiler);
begin
  RegisterMathLibrary_C(Sender);
  LibCompHost(Sender);
end;

procedure ExecMathT(Exec: TPSExec);
begin
  RegisterMathLibrary_R(Exec);
  LibExecHost(Exec);
end;

procedure CompStrUtilsT(Sender: TPSPascalCompiler);
begin
  RegisterStrUtilsLibrary_C(Sender);
  LibCompHost(Sender);
end;

procedure ExecStrUtilsT(Exec: TPSExec);
begin
  RegisterStrUtilsLibrary_R(Exec);
  LibExecHost(Exec);
end;

{ classes: all the libraries, for DeleteFile beside them, and what a script cannot create }
procedure CompClassesT(Sender: TPSPascalCompiler);
begin
  CompLibsT(Sender);
  Sender.AddDelphiFunction('function LibCollection: TCollection');
  Sender.AddDelphiFunction('function LibCollectionA: TCollection');
end;

procedure ExecClassesT(Exec: TPSExec);
begin
  ExecLibsT(Exec);
  Exec.RegisterDelphiFunction(@LibCollection, 'LibCollection', cdRegister);
  Exec.RegisterDelphiFunction(@LibCollectionA, 'LibCollectionA', cdRegister);
end;

{ libs_vcl, the routines of the class libraries of the VCL: the host of sec_hostvcl; Free Pascal's LCL not yet }
procedure CompVclT(Sender: TPSPascalCompiler);
begin
  {$IFNDEF FPC}
  HV_Comp(Sender);
  Sender.AddDelphiFunction('function LibFindControl(Handle: HWND): TObject');
  {$ENDIF}
end;

procedure ExecVclT(Exec: TPSExec);
begin
  {$IFNDEF FPC}
  HV_Exec(Exec);
  Exec.RegisterDelphiFunction(@LibFindControl, 'LibFindControl', cdRegister);
  {$ENDIF}
end;

{ the resolver alone decides what a script sees, as in a host of uPSStdLib }
function LibStdUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := StdLibRegisterUses(Sender, Name);
end;

procedure CompStdLib(Sender: TPSPascalCompiler);
begin
  GUsesHook := LibStdUses;
end;

procedure ExecStdLib(Exec: TPSExec);
begin
  if GStdLibClasses = nil then
  begin
    GStdLibClasses := TPSRuntimeClassImporter.Create;
    StdLibRegisterRuntime(Exec, GStdLibClasses);
  end
  else
  begin
    RegisterDateTimeLibrary_R(Exec);
    RegisterSysUtilsLibrary_R(Exec);
    RegisterMathLibrary_R(Exec);
    RegisterStrUtilsLibrary_R(Exec);
  end;
  RegisterClassLibraryRuntime(Exec, GStdLibClasses);
end;

{ the libraries a Windows host adds to the standard ones }
procedure CompDll(Sender: TPSPascalCompiler);
begin
  {$IFDEF MSWINDOWS}
  RegisterDll_Compiletime(Sender);
  {$ENDIF}
end;

procedure ExecDll(Exec: TPSExec);
begin
  {$IFDEF MSWINDOWS}
  RegisterDLLRuntime(Exec);
  {$ENDIF}
end;

procedure CompComT(Sender: TPSPascalCompiler);
begin
  CompLibsT(Sender);
  {$IFNDEF FPC}
  SIRegister_ComObj(Sender);
  Sender.AddDelphiFunction('function VarToStr(const V: Variant): string');
  Sender.AddDelphiFunction('function VarIsEmpty(const V: Variant): Boolean');
  Sender.AddDelphiFunction('function VarArrayHighBound(const A: Variant; Dim: Integer): Integer');
  {$ENDIF}
end;

procedure ExecComT(Exec: TPSExec);
begin
  ExecLibsT(Exec);
  {$IFNDEF FPC}
  if not GLibComInit then
  begin
    GLibComInit := True;
    CoInitialize(nil);
  end;
  RIRegister_ComObj(Exec);
  Exec.RegisterDelphiFunction(@VarToStr, 'VarToStr', cdRegister);
  Exec.RegisterDelphiFunction(@VarIsEmpty, 'VarIsEmpty', cdRegister);
  Exec.RegisterDelphiFunction(@VarArrayHighBound, 'VarArrayHighBound', cdRegister);
  {$ENDIF}
end;

{ a record by const, of the sizes the calling conventions treat apart: libraries are full of them }
type
  TLibRec1 = record a: Byte; end;
  TLibRec2 = record a: Word; end;
  TLibRec4 = record a: Integer; end;
  TLibRec8 = record a, b: Integer; end;
  TLibRec16 = record a, b, c, d: Integer; end;

function LibRec1(const r: TLibRec1): Integer; begin Result := r.a; end;
function LibRec2(const r: TLibRec2): Integer; begin Result := r.a; end;
function LibRec4(const r: TLibRec4): Integer; begin Result := r.a; end;
function LibRec8(const r: TLibRec8): Integer; begin Result := r.b; end;
function LibRec16(const r: TLibRec16): Integer; begin Result := r.d; end;

{ every library the suite is built with, together }
procedure CompAll(Sender: TPSPascalCompiler);
begin
  StdLibRegisterCompiletime(Sender);
  LibCompHost(Sender);
  CompDll(Sender);
  Sender.AddTypeS('TLibRec1', 'record a: Byte; end');
  Sender.AddTypeS('TLibRec2', 'record a: Word; end');
  Sender.AddTypeS('TLibRec4', 'record a: Integer; end');
  Sender.AddTypeS('TLibRec8', 'record a, b: Integer; end');
  Sender.AddTypeS('TLibRec16', 'record a, b, c, d: Integer; end');
  Sender.AddDelphiFunction('function LibRec1(const r: TLibRec1): Integer');
  Sender.AddDelphiFunction('function LibRec2(const r: TLibRec2): Integer');
  Sender.AddDelphiFunction('function LibRec4(const r: TLibRec4): Integer');
  Sender.AddDelphiFunction('function LibRec8(const r: TLibRec8): Integer');
  Sender.AddDelphiFunction('function LibRec16(const r: TLibRec16): Integer');
  {$IFNDEF FPC}
  SIRegister_ComObj(Sender);
  {$ENDIF}
end;

procedure ExecAll(Exec: TPSExec);
begin
  ExecStdLib(Exec);
  LibExecHost(Exec);
  ExecDll(Exec);
  Exec.RegisterDelphiFunction(@LibRec1, 'LibRec1', cdRegister);
  Exec.RegisterDelphiFunction(@LibRec2, 'LibRec2', cdRegister);
  Exec.RegisterDelphiFunction(@LibRec4, 'LibRec4', cdRegister);
  Exec.RegisterDelphiFunction(@LibRec8, 'LibRec8', cdRegister);
  Exec.RegisterDelphiFunction(@LibRec16, 'LibRec16', cdRegister);
  {$IFNDEF FPC}
  RIRegister_ComObj(Exec);
  {$ENDIF}
end;

{ --- what a table cannot express --- }

const
  LIB_ONCHANGE = 'var sl: TStringList;' + #10 + 'procedure H(Sender: TObject);' + #10 + 'begin' + #10 + '  RB(Sender = sl);' + #10 + 'end;' + #10 + 'begin' + #10;
  LIB_END = #10 + 'end.';

{ a script routine at a native event: the record that makes it a method stays behind on purpose (PFree in uPSRuntime), so
  these are P tests, which -leaks does not look at }
procedure LibP_OnChange;
begin
  GOut := Observe(LIB_ONCHANGE + 'sl := TStringList.Create; sl.OnChange := @H; sl.Add(''a''); sl.Clear; sl.BeginUpdate; sl.Add(''x''); sl.EndUpdate; RB(sl.OnChange <> nil); sl.OnChange := nil; RB(sl.OnChange = nil); sl.Add(''b''); sl.Free;' + LIB_END);
end;

procedure LibP_OnChanging;
begin
  GOut := Observe(LIB_ONCHANGE + 'sl := TStringList.Create; sl.OnChanging := @H; sl.Add(''a''); RB(sl.OnChanging <> nil); sl.OnChanging := nil; RB(sl.OnChanging = nil); sl.Add(''b''); sl.Free;' + LIB_END);
end;

{ the buffer of GetText is the caller's, and StrDispose is not reliable beside the overload rule: a P test, which -leaks does not look at }
procedure LibP_GetText;
begin
  GOut := Observe('var sl: TStringList; p: PChar;' + #10 + 'begin' + #10 + 'sl := TStringList.Create; sl.Add(''a''); sl.Add(''b''); p := sl.GetText; RS(p); sl.Clear; p := sl.GetText; RS(p); sl.Free;' + LIB_END);
end;

{ each library alone on the empty script: a host need not take them all. }
procedure LibAlone(Hook: TCompHook);
begin
  GCompHook := Hook;
  try
    GOut := Observe('begin' + #10 + 'end.');
  finally
    GCompHook := nil;
  end;
end;

procedure LibReg_Std(S: TPSPascalCompiler); begin SIRegister_Std(S); end;
procedure LibReg_StdClasses(S: TPSPascalCompiler); begin SIRegister_Std(S); SIRegister_Classes(S, True); end;
procedure LibReg_StdClassesNoStreams(S: TPSPascalCompiler); begin SIRegister_Std(S); SIRegister_Classes(S, False); end;
procedure LibReg_Classes(S: TPSPascalCompiler); begin SIRegister_Classes(S, True); end;
procedure LibReg_DateTwice(S: TPSPascalCompiler); begin RegisterDateTimeLibrary_C(S); RegisterDateTimeLibrary_C(S); end;
procedure LibReg_SysUtils(S: TPSPascalCompiler); begin RegisterSysUtilsLibrary_C(S); end;
procedure LibReg_SysTwice(S: TPSPascalCompiler); begin RegisterDateTimeLibrary_C(S); RegisterSysUtilsLibrary_C(S); RegisterSysUtilsLibrary_C(S); end;
procedure LibReg_MathTwice(S: TPSPascalCompiler); begin RegisterMathLibrary_C(S); RegisterMathLibrary_C(S); end;
procedure LibReg_StrTwice(S: TPSPascalCompiler); begin RegisterStrUtilsLibrary_C(S); RegisterStrUtilsLibrary_C(S); end;
procedure LibReg_All(S: TPSPascalCompiler); begin StdLibRegisterCompiletime(S); end;
procedure LibReg_UsesAll(S: TPSPascalCompiler);
begin
  StdLibRegisterUses(S, 'SYSTEM');
  StdLibRegisterUses(S, 'DateUtils');
  StdLibRegisterUses(S, 'SysUtils');
  StdLibRegisterUses(S, 'Math');
  StdLibRegisterUses(S, 'StrUtils');
end;

procedure LibP_Std; begin LibAlone(LibReg_Std); end;
procedure LibP_StdClasses; begin LibAlone(LibReg_StdClasses); end;
procedure LibP_StdClassesNoStreams; begin LibAlone(LibReg_StdClassesNoStreams); end;
procedure LibP_Classes; begin LibAlone(LibReg_Classes); end;
procedure LibP_Date; begin LibAlone(RegisterDateTimeLibrary_C); end;
procedure LibP_DateTwice; begin LibAlone(LibReg_DateTwice); end;
procedure LibP_SysUtils; begin LibAlone(LibReg_SysUtils); end;
procedure LibP_SysTwice; begin LibAlone(LibReg_SysTwice); end;
procedure LibP_Math; begin LibAlone(RegisterMathLibrary_C); end;
procedure LibP_MathTwice; begin LibAlone(LibReg_MathTwice); end;
procedure LibP_Str; begin LibAlone(RegisterStrUtilsLibrary_C); end;
procedure LibP_StrTwice; begin LibAlone(LibReg_StrTwice); end;
procedure LibP_All; begin LibAlone(LibReg_All); end;
procedure LibP_UsesAll; begin LibAlone(LibReg_UsesAll); end;

{ the generated libraries drop nothing they declare: under StrictPropertyRegistration a property of a type not
  registered, or a method the compiler cannot parse, raises. Each alone, with what it registers itself, and all. }
const
  LIB_STRICT_COUNT = {$IFNDEF FPC}16{$ELSE}6{$ENDIF};
var
  GLibStrict: Integer = -1;

procedure LibReg_Strict(S: TPSPascalCompiler);
var
  i: Integer;
begin
  S.StrictPropertyRegistration := True;
  for i := 0 to LIB_STRICT_COUNT - 1 do
    if (GLibStrict < 0) or (GLibStrict = i) then
      case i of
        0: SIRegister_Std(S);
        1: SIRegister_Classes(S, True);
        2: RegisterDateTimeLibrary_C(S);
        3: RegisterSysUtilsLibrary_C(S);
        4: RegisterMathLibrary_C(S);
        5: RegisterStrUtilsLibrary_C(S);
        {$IFNDEF FPC}
        6: SIRegister_Graphics(S, True);
        7: SIRegister_Controls(S);
        8: SIRegister_Forms(S);
        9: SIRegister_StdCtrls(S);
        10: SIRegister_ExtCtrls(S);
        11: SIRegister_Buttons(S);
        12: SIRegister_Menus(S);
        13: SIRegister_Grids(S);
        14: SIRegister_DB(S);
        15: SIRegister_ComObj(S);
        {$ENDIF}
      end;
end;

procedure LibP_StrictEach;
var
  i: Integer;
  lOut: string;
begin
  lOut := '';
  for i := 0 to LIB_STRICT_COUNT - 1 do
  begin
    GLibStrict := i;
    LibAlone(LibReg_Strict);
    if GOut <> '' then
      lOut := lOut + IntToStr(i) + ': ' + GOut + ',';
  end;
  GLibStrict := -1;
  GOut := lOut;
end;

procedure LibP_StrictAll; begin GLibStrict := -1; LibAlone(LibReg_Strict); end;

{ what the two tests above would see of a loss }
procedure LibReg_StrictProp(S: TPSPascalCompiler);
begin
  S.StrictPropertyRegistration := True;
  S.AddClassN(nil, 'TLibLoss').RegisterProperty('Lost', 'TNoSuchType', iptR);
end;

procedure LibReg_StrictMethod(S: TPSPascalCompiler);
begin
  S.StrictPropertyRegistration := True;
  S.AddClassN(nil, 'TLibLoss').RegisterMethod('procedure Lost(A: TNoSuchType)');
end;

procedure LibReg_LaxMethod(S: TPSPascalCompiler);
begin
  RB(S.AddClassN(nil, 'TLibLoss').RegisterMethod('procedure Lost(A: TNoSuchType)'));
end;

procedure LibP_StrictProp; begin LibAlone(LibReg_StrictProp); end;
procedure LibP_StrictMethod; begin LibAlone(LibReg_StrictMethod); end;
procedure LibP_LaxMethod; begin LibAlone(LibReg_LaxMethod); end;

procedure LibP_Handles;
begin
  RB(StdLibHandlesUses('SYSTEM'));
  RB(StdLibHandlesUses('sysutils'));
  RB(StdLibHandlesUses('DateUtils'));
  RB(StdLibHandlesUses('MATH'));
  RB(StdLibHandlesUses('StrUtils'));
  RB(StdLibHandlesUses('Classes'));
  RB(StdLibHandlesUses('NoSuchUnit'));
  RB(StdLibHandlesUses(''));
  RB(StdLibRegisterUses(nil, 'Math'));
  RB(StdLibRegisterUses(nil, 'x'));
end;

{$IFDEF MSWINDOWS}
{ uPSR_dll seen from a host: a declaration the compiler would never write, the delay a host can force, and unloading all }
procedure LibP_DllDecl;
var
  E: TPSExec;
  P: TPSExternalProcRec;
  Delay: Boolean;
  Code: LongInt;
  Stack: TPSStack;
begin
  E := TPSExec.Create;
  Stack := TPSStack.Create;
  P := TPSExternalProcRec.Create(E);
  try
    P.Decl := 'dll:x';
    Code := 0;
    RB(ProcessDllImportEx2(E, P, False, Delay, Code));
    RI(Code);
    RB(P.Ext2 <> nil);
    P.Ext2 := nil;
    { forced delay: it takes the routine, and only a call finds the declaration broken }
    RB(ProcessDllImportEx2(E, P, True, Delay, Code));
    RB(Delay);
    RB(P.ProcPtr(E, P, nil, Stack));
    RB(ProcessDllImportEx(E, P, True));
    RB(ProcessDllImport(E, P));
  finally
    P.Free;
    Stack.Free;
    E.Free;
  end;
end;

procedure LibP_DllUnloadAll;
const
  SRC = 'function MulDiv(a, b, c: Integer): Integer; external ''MulDiv@kernel32.dll stdcall'';' + #10 + 'begin' + #10 + 'RI(MulDiv(6, 7, 2));' + #10 + 'end.';
var
  C: TPSPascalCompiler;
  E: TPSExec;
  Data: TbtAnsiString;
  Obs: string;
begin
  if not CompileOnly(SRC, Data, Obs) then
  begin
    GOut := Obs;
    Exit;
  end;
  C := nil;
  E := TPSExec.Create;
  try
    E.RegisterDelphiFunction(@RI, 'RI', cdRegister);
    RegisterDLLRuntimeEx(E, True, False);
    RB(E.LoadData(Data));
    RB(E.RunScript);
    RB(UnloadAll(E));
    RB(E.RunScript);
    RB(UnloadAll(E));
    RB(UnloadAll(E));
  finally
    E.Free;
    C.Free;
  end;
end;

{ a string of the bytecode: its length, its characters }
function LibName(const S: TbtString): TbtAnsiString;
var
  L: Cardinal;
begin
  L := Length(S);
  SetLength(Result, 4 + Length(S) * SizeOf(TbtChar));
  Move(L, Result[1], 4);
  if S <> '' then
    Move(S[1], Result[5], Length(S) * SizeOf(TbtChar));
end;

{ a DLL import of bytecode before build 23, which has no search-path byte in its declaration (Inno Setup's of its
  time): the compiled image made one of build 22, which the run time calls as declared there }
procedure LibP_DllBuild22;
const
  SRC = 'function MulDiv(a, b, c: Integer): Integer; external ''MulDiv@kernel32.dll stdcall'';' + #10 + 'begin' + #10 + 'RI(MulDiv(6, 7, 2));' + #10 + 'end.';
var
  E: TPSExec;
  Data, lOld, lNew: TbtAnsiString;
  Obs: string;
  Decl: TbtString;
  i, k, lTab: Integer;
begin
  if not CompileOnly(SRC, Data, Obs) then
  begin
    GOut := Obs;
    Exit;
  end;
  E := TPSExec.Create;
  try
    E.RegisterDelphiFunction(@RI, 'RI', cdRegister);
    RegisterDLLRuntimeEx(E, True, False);
    RB(E.LoadData(Data));
    Decl := '';
    for i := 0 to E.GetProcCount - 1 do
      if (E.GetProcNo(i) is TPSExternalProcRec) and (Copy(TPSExternalProcRec(E.GetProcNo(i)).Decl, 1, 4) = 'dll:') then
        Decl := TPSExternalProcRec(E.GetProcNo(i)).Decl;
    { dll:<library>#0<routine>#0, the convention, the delay, the search path: that one out, and the build 22 }
    k := 4 + Pos(TbtChar(#0), Copy(Decl, 5, MaxInt));
    k := k + Pos(TbtChar(#0), Copy(Decl, k + 1, MaxInt));
    lOld := LibName(Decl);
    lNew := LibName(Copy(Decl, 1, k + 2) + Copy(Decl, k + 4, MaxInt));
    k := 0;
    for i := 1 to Length(Data) - Length(lOld) + 1 do
      if Copy(Data, i, Length(lOld)) = lOld then
        k := i;
    RB(k > 0);
    { the code of the routines ends the image, at offsets the tables give: the tables are a character shorter now,
      which as much padding before the code makes up }
    lTab := Length(Data);
    for i := 0 to E.GetProcCount - 1 do
      if E.GetProcNo(i) is TPSInternalProcRec then
        Dec(lTab, TPSInternalProcRec(E.GetProcNo(i)).Length);
    Data := Copy(Data, 1, 4) + #22#0#0#0 + Copy(Data, 9, k - 9) + lNew + Copy(Data, k + Length(lOld), lTab + 1 - k - Length(lOld)) +
      Copy(TbtAnsiString(#0#0), 1, SizeOf(TbtChar)) + Copy(Data, lTab + 1, MaxInt);
    RB(E.LoadData(Data));
    RI(E.BuildNo);
    RB(E.RunScript);
  finally
    E.Free;
  end;
end;
{$ENDIF}

procedure Sec_libs;
begin
  LibFmtOff;
  Section('libs_events', CompLibsT, ExecLibsT);
  {$IFNDEF CPUX86_64}
  P('TStringList.OnChange', LibP_OnChange, 'T,T,T,T,T');
  P('TStringList.OnChanging', LibP_OnChanging, 'T,T,T');
  {$ENDIF}
  P('TStrings.GetText', LibP_GetText, {$IFDEF MSWINDOWS}'a\0D\0Ab\0D\0A,'{$ELSE}'a\0Ab\0A,'{$ENDIF}); { a line break of the platform }
  Section('libs_register');
  P('std alone', LibP_Std, '');
  P('std and classes', LibP_StdClasses, '');
  P('std and classes, no streams', LibP_StdClassesNoStreams, '');
  { the generated SIRegister_Classes registers Std itself, as every class library the libraries before it: the
    hand-written one's header said "Register STD first" and failed without it }
  P('classes without std', LibP_Classes, '');
  P('dateutils alone', LibP_Date, '');
  P('dateutils twice', LibP_DateTwice, '');
  { the generated SysUtils registers the date types it needs itself (TDate of TEraInfo): the hand-written one
    needed the date/time library first from XE7 on }
  P('sysutils alone', LibP_SysUtils, '');
  P('sysutils twice', LibP_SysTwice, '');
  P('math alone', LibP_Math, '');
  P('math twice', LibP_MathTwice, '');
  P('strutils alone', LibP_Str, '');
  P('strutils twice', LibP_StrTwice, '');
  P('StdLibRegisterCompiletime', LibP_All, '');
  P('StdLibRegisterUses for each', LibP_UsesAll, '');
  P('each generated library alone, strictly', LibP_StrictEach, '');
  P('all generated libraries, strictly', LibP_StrictAll, '');
  P('a property lost, strictly', LibP_StrictProp, '#C:ecCustomError@1:1');
  P('a method lost, strictly', LibP_StrictMethod, '#C:ecCustomError@1:1');
  P('a method lost', LibP_LaxMethod, 'F'); { without it: the method is not there, nothing said }
  P('StdLibHandlesUses', LibP_Handles, 'T,T,T,T,T,T,F,F,T,F');
  {$IFDEF MSWINDOWS}
  Section('libs_dllhost', CompDll, ExecDll);
  P('declaration too short', LibP_DllDecl, 'F,11,T,T,T,F,T,F');
  P('UnloadAll', LibP_DllUnloadAll, 'T,21,T,T,21,T,T,T');
  P('bytecode of build 22', LibP_DllBuild22, 'T,T,T,22,21,T');
  {$ENDIF}
  LibTempDel; { what a test that stopped early left behind }
end;
