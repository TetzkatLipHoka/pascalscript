{ The open issues of github.com/remobjects/pascalscript, each as it was reported, run against this tree.
  A test named i<n> belongs to issue #<n>; Docs/UpstreamTriage.md has the verdict on each.  A test marked
  known still fails here, its reason says why.  Issues another section covers already are named there. }

type
  TUpStrArr = array of TbtString;
  TUpEvResult = record
    dblResult: Double;
  end;

  { #35: a property of record type }
  TUpKomp = class(TPersistent)
  private
    FValue: TUpEvResult;
  public
    constructor Create;
    property Value: TUpEvResult read FValue;
  end;

  { #121: an interface the script calls, a class that implements it }
  IUpOut = interface(IUnknown)
    ['{8B7D2D7D-567D-46F4-A294-A52C9F1F4EAF}']
    procedure WriteOutput(const a: TbtString); stdcall;
  end;

  TUpOut = class(TInterfacedObject, IUpOut)
  public
    procedure WriteOutput(const a: TbtString); stdcall;
  end;

const
  UpOutGuid: TGUID = '{8B7D2D7D-567D-46F4-A294-A52C9F1F4EAF}';

var
  GUpImp: TPSRuntimeClassImporter = nil;
  GUp275: TPSRuntimeClassImporter = nil;

constructor TUpKomp.Create;
begin
  inherited Create;
  FValue.dblResult := 1.5;
end;

procedure TUpOut.WriteOutput(const a: TbtString);
begin
  RS(string(a));
end;

procedure UpKompValue_R(Self: TUpKomp; var T: TUpEvResult);
begin
  T := Self.Value;
end;

{ #33, #150: array of const into a native routine }
function UpFmt(const Data: TbtString; const Args: array of const): TbtString;
begin
  Result := TbtString(Format(string(Data), Args));
end;

{ #198: a dynamic array as the result }
function UpStrArr: TUpStrArr;
begin
  SetLength(Result, 1);
  Result[0] := 'TestReturn';
end;

{ #112: a TDateTime as the result }
function UpDate: TDateTime;
begin
  Result := 43832.75;
end;

{$IFNDEF FPC}
{ #2: a BCD Variant }
function UpBcd: Variant;
begin
  Result := VarFMTBcdCreate('10', 10, 2);
end;
{$ENDIF}

{ #13: a unit in uses that brings nothing }
function UpUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := Name = 'CLASSES';
end;

function UpSysOnly(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := Name = 'SYSTEM';
end;

procedure UpComp(S: TPSPascalCompiler);
var
  cl: TPSCompileTimeClass;
  it: TPSInterface;
begin
  CompLibs(S);
  S.AddDelphiFunction('function UpFmt(const Data: string; const Args: array of const): string');
  S.AddTypeS('TUpStrArr', 'array of string');
  S.AddDelphiFunction('function UpStrArr: TUpStrArr');
  S.AddDelphiFunction('function UpDate: TDateTime');
  {$IFNDEF FPC}
  S.AddDelphiFunction('function UpBcd: Variant');
  {$ENDIF}
  S.AddTypeS('TUpEvResult', 'record dblResult: Double; end');
  cl := S.AddClassN(S.FindClass('TPersistent'), 'TUpKomp');
  cl.RegisterMethod('constructor Create');
  cl.RegisterProperty('Value', 'TUpEvResult', iptR);
  it := S.AddInterface(S.FindInterface('IUnknown'), UpOutGuid, 'IUpOut');
  it.RegisterMethod('procedure WriteOutput(const a: string)', cdStdCall);
  cl := S.AddClassN(S.FindClass('TObject'), 'TUpOut');
  cl.RegisterMethod('constructor Create');
  {$IFDEF MSWINDOWS}
  RegisterDll_Compiletime(S);
  {$ENDIF}
end;

procedure UpExec(E: TPSExec);
begin
  if GUpImp = nil then
  begin
    GUpImp := TPSRuntimeClassImporter.Create;
    RIRegister_Std(GUpImp);
    RIRegister_Classes(GUpImp, True);
    with GUpImp.Add(TUpKomp) do
    begin
      RegisterConstructor(@TUpKomp.Create, 'Create');
      RegisterPropertyHelper(@UpKompValue_R, nil, 'Value');
    end;
    GUpImp.Add(TUpOut).RegisterConstructor(@TUpOut.Create, 'Create');
  end;
  RegisterClassLibraryRuntime(E, GUpImp);
  RegisterDateTimeLibrary_R(E);
  RegisterSysUtilsLibrary_R(E);
  RegisterMathLibrary_R(E);
  RegisterStrUtilsLibrary_R(E);
  E.RegisterDelphiFunction(@UpFmt, 'UpFmt', cdRegister);
  E.RegisterDelphiFunction(@UpStrArr, 'UpStrArr', cdRegister);
  E.RegisterDelphiFunction(@UpDate, 'UpDate', cdRegister);
  {$IFNDEF FPC}
  E.RegisterDelphiFunction(@UpBcd, 'UpBcd', cdRegister);
  {$ENDIF}
  {$IFDEF MSWINDOWS}
  RegisterDLLRuntime(E);
  {$ENDIF}
end;

{ #275: TPersistent.GetNamePath is dynamic in Delphi, virtual in Free Pascal; registered the way the report does }
procedure UpComp275(S: TPSPascalCompiler);
begin
  SIRegister_Std(S);
  S.FindClass('TPersistent').RegisterMethod('function GetNamePath: string');
end;

procedure UpExec275(E: TPSExec);
begin
  if GUp275 = nil then
  begin
    GUp275 := TPSRuntimeClassImporter.Create;
    RIRegister_Std(GUp275);
    GUp275.FindClass('TPersistent').RegisterVirtualMethod(@TPersistent.GetNamePath, 'GetNamePath');
  end;
  RegisterClassLibraryRuntime(E, GUp275);
end;

{ #296: Format on items of registered TStrings variables, on whichever call layer the build uses }
procedure UpRunHelp;
var
  E: TPSExec;
  Data: TbtAnsiString;
  Obs: string;
  h1, h2: TStringList;
begin
  h1 := TStringList.Create;
  h2 := TStringList.Create;
  E := nil;
  try
    h1.Add(' OK');
    h1.Add(' Jane ');
    h2.Add('%s likes %s');
    if not CompileOnly('begin RS(Format(Help2[0], [Trim(Help1[1]), Trim(Help1[1])]));' +
      ' RS(Format(''Test%s'', [Help1[0]])); RS(Format(''Test%s'', [Help1[1]])); end.', Data, Obs) then
    begin
      RN(Obs);
      Exit;
    end;
    E := TPSExec.Create;
    E.RegisterDelphiFunction(@RS, 'RS', cdRegister);
    E.RegisterDelphiFunction(@RN, 'RN', cdRegister);
    UpExec(E);
    if not E.LoadData(Data) then
    begin
      RN('#L');
      Exit;
    end;
    SetVariantToClass(E.GetVarNo(E.GetVar('HELP1')), h1);
    SetVariantToClass(E.GetVarNo(E.GetVar('HELP2')), h2);
    E.RunScript;
    if E.ExceptionCode <> erNoError then
      RN('#R:' + ErrName(E.ExceptionCode));
  finally
    E.Free;
    h1.Free;
    h2.Free;
  end;
end;

procedure UpCompHelp(S: TPSPascalCompiler);
begin
  UpComp(S);
  S.AddUsedVariableN('Help1', 'TStrings');
  S.AddUsedVariableN('Help2', 'TStrings');
end;

{ #100: an external routine in a DLL that is not there: LoadData refuses, and says why }
procedure UpNoDll;
var
  E: TPSExec;
  Data: TbtAnsiString;
  Obs: string;
begin
  if not CompileOnly('function FindWindow(C1, C2: PChar): Longint; external ''FindWindowA@user32.dll2 stdcall'';' +
    ' begin FindWindow('''', ''Form1''); end.', Data, Obs) then
  begin
    RN(Obs);
    Exit;
  end;
  E := TPSExec.Create;
  try
    UpExec(E);
    RB(E.LoadData(Data));
    RN(ErrName(E.ExceptionCode));
    RB(Pos('user32.dll2', string(E.ExceptionString)) > 0);
  finally
    E.Free;
  end;
end;

{ #15: "period expected" through the preprocessor, the script saved under no name and under one }
procedure UpPeriod;
var
  Pr: TPSPreProcessor;
  C: TPSPascalCompiler;
  Dest: TbtString;
  m: TPSPascalCompilerMessage;
  i: Integer;
begin
  for i := 0 to 1 do
  begin
    Pr := TPSPreProcessor.Create;
    C := TPSPascalCompiler.Create;
    try
      Pr.MainFile := 'Program Test;'#13#10'Begin'#13#10'End';
      if i = 1 then
        Pr.MainFileName := 'saved';
      Pr.PreProcess(Pr.MainFileName, Dest);
      C.OnUses := UpSysOnly;
      RB(C.Compile(Dest));
      Pr.AdjustMessages(C);
      m := C.Msg[0];
      RN(string(m.ModuleName) + ':' + IntToStr(m.Row) + ':' + IntToStr(m.Col));
    finally
      C.Free;
      Pr.Free;
    end;
  end;
end;

procedure Sec_upstream;
begin
  Section('upstream', UpComp, UpExec);
  { the language }
  T('i6 PChar from a literal', 'var p: PChar; s: string; begin p := ''123''; s := p; RS(s); p := ''1234''; s := p; RS(s); end.',
    '123,1234');
  T('i12 Double: d + f', 'var f, d: Double; begin f := 1.0; d := 2.0; f := f + d; RF(f); f := 1.0; d := 2.0; f := d + f; RF(f); end.',
    '3,3');
  T('i13 label and goto', 'label A; var i: Integer; begin i := 0; A: i := i + 1; if i < 3 then goto A; RI(i); end.', '3');
  GUsesHook := UpUses;
  T('i13 label and goto behind uses', 'uses Classes; label A; var i: Integer; begin i := 0; A: i := i + 1; if i < 3 then goto A; RI(i); end.', '3');
  GUsesHook := nil;
  K('the compiler counts a jump out of a case branch to a label of the enclosing block as an invalid jump');
  T('i16 goto out of a case', 'label L1; var i: Integer; begin i := 1; case i of 0: begin end; 1: begin goto L1; end; end; Exit;' +
    ' L1: RN(''Label L1''); end.', 'Label L1');
  T('i21 Int64 to its limit', 'const MAXInt64 = $7FFFFFFFFFFFFFFF; var xxl: Int64; i: Integer; begin xxl := 2;' +
    ' for i := 1 to 6 do if i <= 5 then xxl := xxl * xxl else xxl := ((xxl) * (xxl div 2) - 1); RI(xxl); RB(xxl = MAXInt64); RI(MAXInt64); end.',
    '9223372036854775807,T,9223372036854775807');
  {$IF SizeOf(TbtChar) = 2}
  T('i27 a Unicode constant in a concatenation', 'var s: string; begin s := ''abc'' + #1074#1099; RI(Length(s)); RI(Ord(s[4])); RI(Ord(s[5]));' +
    ' RB(s = ''abc'' + #1074#1099); RB(s[4] = #1074); RB(''abc'' + #1074 < ''abc'' + #1099); end.', '5,1074,1099,T,T,T');
  {$IFEND}
  { a feature request: no for-in, pinned }
  T('i52 for in', 'var s: string; sl: TStringList; begin sl := TStringList.Create; sl.Add(''A''); for s in sl do RS(s); sl.Free; end.',
    '#C:ecTypeMismatch@1:84');
  K('a class and an integer pass for each other as arguments');
  T('i71 an object where an integer is wanted', 'procedure HChk(f: Longint); begin RI(f); end; var o: TObject; begin o := TObject.Create; HChk(o); o.Free; end.',
    '#C:ecTypeMismatch@1:95');
  K('a class and an integer pass for each other as arguments');
  T('i71 an integer where an object is wanted', 'procedure CChk(f: TObject); begin RB(f = nil); end; begin CChk(5); end.',
    '#C:ecTypeMismatch@1:64');
  K('no const section inside a routine');
  T('i74 local constants', 'procedure X; const C = 5; S = ''abc''; begin RI(C); RS(S); end; function F: Integer; const D = 7; begin Result := D * 2; end;' +
    ' begin X; RI(F); end.', '5,abc,14');
  T('i246 packed record', 'type R = packed record a: Byte; b: Integer; end; var r: R; begin r.a := 1; r.b := 2; RI(r.a + r.b); end.', '3');
  { a feature request: no bitpacked, pinned }
  T('i246 bitpacked record', 'type R = bitpacked record a: Byte; end; begin end.', '#C:ecUnknownType@1:10');
  { values across the native call }
  T('i33 array of const into a native routine', 'var s: string; begin s := ''x''; RS(UpFmt(''date is %s %s'', [s, s])); end.', 'date is x x');
  T('i150 Format, an open array of constants', 'var s: string; begin RS(Format(''%s; %s'', [''2'', ''2''])); s := ''1''; RS(Format(''%s; %s'', [''2'', ''2''])); end.',
    '2; 2,2; 2');
  T('i150 the same through a native routine', 'var s: string; begin s := ''1''; RS(UpFmt(''%s; %s'', [''2'', ''2''])); RS(UpFmt(''%d %s'', [7, s])); end.',
    '2; 2,7 1');
  T('i198 a dynamic array as the result', 'var a: TUpStrArr; begin a := UpStrArr; RI(Length(a)); RS(a[0]); RI(Length(UpStrArr)); end.', '1,TestReturn,1');
  T('i112 a TDateTime from a native routine', 'var DT: TDateTime; begin DT := UpDate; RF(DT); RF(DT - Trunc(DT)); RF(UpDate - 43832); end.', '43832.75,0.75,0.75');
  {$IFNDEF FPC}
  K('the runtime has one opcode for / and div; a Variant that is no Single, Double or Currency divides with div, see ops_variant');
  T('i2 a BCD Variant divided', 'var v: Variant; begin v := UpBcd; try v := v / 4; RF(v); except RN(''err''); end; end.', '2.5');
  {$ENDIF}
  { classes }
  T('i14 TBits', 'var b: TBits; begin b := TBits.Create; b.Size := 10; b.Bits[3] := True; RI(b.Size); RB(b.Bits[3]); RB(b.Bits[2]); RI(b.OpenBit);' +
    ' b.Size := 2; RI(b.Size); b.Free; end.', '10,T,F,0,2');
  T('i35 a field of a record property', 'var lkomp: TUpKomp; x: Double; begin lkomp := TUpKomp.Create; x := lkomp.Value.dblResult; RF(x); lkomp.Free; end.',
    '1.5');
  T('i88 TFileStream', 'var aStream: TFileStream; n: string; begin n := ''upstream_i88.tmp''; aStream := TFileStream.Create(n, fmCreate);' +
    ' RI(aStream.Size); aStream.Free; end.', '0');
  DeleteFile('upstream_i88.tmp');
  {$IFNDEF MSWINDOWS}
  K('PS_NOIDISPATCH, set outside Windows, leaves out CheckIntf: no method of an interface resolves');
  {$ENDIF}
  T('i121 calling a method of an interface', 'var m: TUpOut; i: IUpOut; begin m := TUpOut.Create; i := m; i.WriteOutput(''1''); end.', '1');
  T('i136 TMemoryStream', 'var MS: TMemoryStream; begin MS := TMemoryStream.Create; MS.Size := 3; RI(MS.Size); RI(MS.Position); MS.Free; end.', '3,0');
  T('i154 a constructor from the script', 'var sl: TStringList; c: TComponent; begin sl := TStringList.Create; sl.Add(''Test''); RI(sl.Count);' +
    ' sl.Free; c := TComponent.Create(nil); c.Name := ''abc''; RS(c.Name); c.Free; end.', '1,abc');
  T('i132 RaiseException, not caught', 'function HTTPStatus(Size: Integer): Boolean; begin RaiseException(erException, ''HTTPStatus Error!''); Result := True; end;' +
    ' begin HTTPStatus(1); end.', '#R:erException');
  T('i132 RaiseException, caught', 'begin try RaiseException(erException, ''HTTPStatus Error!''); except RS(ExceptionParam); end; end.',
    'HTTPStatus Error!');
  {$IFDEF MSWINDOWS}
  {$IF SizeOf(TbtChar) = 2}
  T('i110 i145 PWideChar, PChar and string into a W routine', 'function L1(s: PWideChar): Longint; external ''lstrlenW@kernel32.dll stdcall'';' +
    ' function L2(s: PChar): Longint; external ''lstrlenW@kernel32.dll stdcall''; function L3(s: string): Longint; external ''lstrlenW@kernel32.dll stdcall'';' +
    ' var s: string; p: PWideChar; begin s := ''a'' + #228 + #8364 + #1074; p := s; RI(L1(p)); RI(L2(s)); RI(L3(s)); RS(p); end.',
    '4,4,4,a\E4\20AC\432');
  {$IFEND}
  P('i100 a DLL that is not there', UpNoDll, 'F,erCannotImport,T');
  {$ENDIF}
  Section('upstream', UpCompHelp, UpExec);
  P('i296 Format on items of registered TStrings', UpRunHelp, 'Jane likes Jane,Test OK,Test Jane ');
  Section('upstream', nil, nil);
  P('i15 period expected through the preprocessor', UpPeriod, 'F,:3:4,F,saved:3:4');
  Section('upstream', UpComp275, UpExec275);
  {$IFNDEF FPC}
  K('RegisterVirtualMethod finds only virtual methods: a dynamic one is not in the VMT, LoadData refuses the class');
  {$ENDIF}
  T('i275 TPersistent.GetNamePath, a dynamic method', 'var P: TPersistent; begin P := TPersistent.Create; RS(P.GetNamePath); P.Free; end.',
    'TPersistent');
  {$IFNDEF FPC}
  K('RegisterVirtualMethod finds only virtual methods: a dynamic one is not in the VMT, LoadData refuses the class');
  {$ENDIF}
  T('i275 GetNamePath on a TComponent', 'var P: TPersistent; c: TComponent; begin c := TComponent.Create(nil); c.Name := ''abc''; P := c;' +
    ' RS(P.GetNamePath); c.Free; end.', 'abc');
end;
