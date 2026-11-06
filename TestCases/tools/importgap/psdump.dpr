program psdump;
{
  psdump - dumps what the stock import units really register in the compiler,
  one step per SIRegister_* call, as a diff against the previous step.

    psdump <out.txt>

  Output (TAB separated, one entry per line, after a "@STEP <name>" line):
    T  <type>  <kind>  [<n>]       type; n = fields (record) / HighValue (enum)
    L  <class> <parent>            class and its parent
    M  <class> <name>  <decl>      method / constructor
    P  <class> <name>  <type> <rw> property
    F  <name>  <decl>              global routine
    C  <name>  <type>              constant
  A line "@LOSS <kind> <class> <a> <b> <c>" is written for every silently
  dropped property/method when built against the logging copy of uPSCompiler
  (-DPSLOSS, see make_loss_copy.py).

  Build (Delphi 12, stock tree):
    dcc32 -B -Q "-NSSystem.Win;Winapi;System;Vcl;Data" -I<tree> -U<tree> psdump.dpr
}

{$APPTYPE CONSOLE}
{$I PascalScript.inc}

uses
  SysUtils, Classes,
  uPSUtils, uPSCompiler,
  {$IFDEF PSLOSS} uPSLoss, {$ENDIF}
  uPSC_std, uPSC_classes, uPSC_SysUtils, uPSC_dateutils, uPSC_Math, uPSC_StrUtils
  {$IFDEF PS_STDLIB_VCL}
  , uPSC_graphics, uPSC_controls, uPSC_forms, uPSC_stdctrls, uPSC_extctrls
  , uPSC_buttons, uPSC_menus, uPSI_Dialogs
  {$ENDIF}
  {$IFDEF PS_STDLIB_DB} , uPSC_DB {$ENDIF}
  {$IFDEF PS_STDLIB_COMOBJ} , uPSC_comobj {$ENDIF}
  {$IFDEF PS_STDLIB_REGISTRY} , uPSI_Registry {$ENDIF}
  {$IFDEF PS_STDLIB_INIFILES} , uPSI_IniFiles {$ENDIF}
  ;

var
  Seen: TStringList;      // everything dumped so far (sorted, for the diff)
  Outp: TStringList;
  LossIx: Integer = 0;

function TypeName(T: TPSType): string;
begin
  if T = nil then Result := '-'
  else if T.OriginalName <> '' then Result := string(T.OriginalName)
  else Result := string(T.Name);
end;

function DeclStr(D: TPSParametersDecl): string;
var
  i: Integer;
  m: string;
begin
  Result := '(';
  for i := 0 to D.ParamCount - 1 do
  begin
    case D.Params[i].Mode of
      pmOut: m := 'out ';
      pmInOut: m := 'var ';
    else
      m := '';
    end;
    if i > 0 then Result := Result + '; ';
    Result := Result + m + string(D.Params[i].OrgName) + ':' + TypeName(D.Params[i].aType);
  end;
  Result := Result + ')';
  if D.Result <> nil then Result := Result + ':' + TypeName(D.Result);
end;

function KindOf(T: TPSType): string;
begin
  if T is TPSClassType then Result := 'class'
  else if T is TPSRecordType then Result := 'record'
  else if T is TPSEnumType then Result := 'enum'
  else if T is TPSSetType then Result := 'set'
  else if T is TPSProceduralType then Result := 'proc'
  else if T is TPSInterfaceType then Result := 'intf'
  else if T is TPSStaticArrayType then Result := 'sarray'
  else if T is TPSArrayType then Result := 'darray'
  else Result := 'base' + IntToStr(Ord(T.BaseType));
end;

procedure Emit(const S: string);
begin
  if Seen.IndexOf(S) < 0 then
  begin
    Seen.Add(S);
    Outp.Add(S);
  end;
end;

procedure Snapshot(C: TPSPascalCompiler);
var
  i, j: Integer;
  T: TPSType;
  Cl: TPSCompileTimeClass;
  It: TPSDelphiClassItem;
  Pr: TPSRegProc;
  Co: TPSConstant;
  n: string;
begin
  for i := 0 to C.GetTypeCount - 1 do
  begin
    T := C.GetType(i);
    if T is TPSRecordType then
      Emit('T'#9 + TypeName(T) + #9'record'#9 + IntToStr(TPSRecordType(T).RecValCount))
    else if T is TPSEnumType then
      Emit('T'#9 + TypeName(T) + #9'enum'#9 + IntToStr(TPSEnumType(T).HighValue))
    else
      Emit('T'#9 + TypeName(T) + #9 + KindOf(T));
    if T is TPSRecordType then
      for j := 0 to TPSRecordType(T).RecValCount - 1 do
        Emit('M'#9 + TypeName(T) + #9 + string(TPSRecordType(T).RecVal(j).FieldOrgName) + #9'(field)');
    if T is TPSClassType then
    begin
      Cl := TPSClassType(T).Cl;
      if Cl = nil then Continue;
      if Cl.ClassInheritsFrom <> nil then
        Emit('L'#9 + TypeName(T) + #9 + TypeName(Cl.ClassInheritsFrom.aType))
      else
        Emit('L'#9 + TypeName(T) + #9'-');
      for j := 0 to Cl.Count - 1 do
      begin
        It := Cl.Items[j];
        n := string(It.OrgName);
        if It is TPSDelphiClassItemProperty then
          Emit('P'#9 + TypeName(T) + #9 + n + #9 + DeclStr(It.Decl) + #9 +
            IntToStr(Ord(TPSDelphiClassItemProperty(It).AccessType)))
        else if It is TPSDelphiClassItemConstructor then
          Emit('M'#9 + TypeName(T) + #9 + n + #9'constructor ' + DeclStr(It.Decl))
        else
          Emit('M'#9 + TypeName(T) + #9 + n + #9 + DeclStr(It.Decl));
      end;
    end;
  end;
  for i := 0 to C.GetRegProcCount - 1 do
  begin
    Pr := C.GetRegProc(i);
    Emit('F'#9 + string(Pr.OrgName) + #9 + DeclStr(Pr.Decl));
  end;
  for i := 0 to C.GetConstCount - 1 do
  begin
    Co := C.GetConst(i);
    Emit('C'#9 + string(Co.OrgName));
  end;
end;

procedure Step(C: TPSPascalCompiler; const Name: string);
begin
  Outp.Add('@STEP ' + Name);
  Snapshot(C);
{$IFDEF PSLOSS}
  while LossIx < PSLossLog.Count do
  begin
    Outp.Add('@LOSS'#9 + PSLossLog[LossIx]);
    Inc(LossIx);
  end;
{$ENDIF}
end;

function OnUses(Sender: TPSPascalCompiler; const Name: tbtString): Boolean;
begin
  Result := True;
  if Name <> 'SYSTEM' then Exit;
  Step(Sender, 'engine');                 // what the compiler itself knows
  SIRegister_Std(Sender);                 Step(Sender, 'std');
  SIRegister_Classes(Sender, True);       Step(Sender, 'Classes');
  RegisterDateTimeLibrary_C(Sender);      Step(Sender, 'DateUtils');
  RegisterSysUtilsLibrary_C(Sender);      Step(Sender, 'SysUtils');
  RegisterMathLibrary_C(Sender);          Step(Sender, 'Math');
  RegisterStrUtilsLibrary_C(Sender);      Step(Sender, 'StrUtils');
  {$IFDEF PSFWD}
  // experiment: class shells for the Menus classes before anything refers to
  // them (AddClassN reuses a shell that has no parent yet)
  Sender.AddClassN(nil, 'TPopupMenu');
  Sender.AddClassN(nil, 'TMainMenu');
  Sender.AddClassN(nil, 'TMenuItem');
  Step(Sender, 'fwd');
  {$ENDIF}
  {$IFDEF PS_STDLIB_VCL}
  SIRegister_Graphics(Sender, True);      Step(Sender, 'Graphics');
  SIRegister_Controls(Sender);            Step(Sender, 'Controls');
  SIRegister_Forms(Sender);               Step(Sender, 'Forms');
  SIRegister_StdCtrls(Sender);            Step(Sender, 'StdCtrls');
  SIRegister_ExtCtrls(Sender);            Step(Sender, 'ExtCtrls');
  SIRegister_Buttons(Sender);             Step(Sender, 'Buttons');
  SIRegister_Menus(Sender);               Step(Sender, 'Menus');
  SIRegister_Dialogs(Sender);             Step(Sender, 'Dialogs');
  {$ENDIF}
  {$IFDEF PS_STDLIB_DB}
  SIRegister_DB(Sender);                  Step(Sender, 'DB');
  {$ENDIF}
  {$IFDEF PS_STDLIB_COMOBJ}
  SIRegister_ComObj(Sender);              Step(Sender, 'ComObj');
  {$ENDIF}
  {$IFDEF PS_STDLIB_REGISTRY}
  SIRegister_Registry(Sender);            Step(Sender, 'Registry');
  {$ENDIF}
  {$IFDEF PS_STDLIB_INIFILES}
  SIRegister_IniFiles(Sender);            Step(Sender, 'IniFiles');
  {$ENDIF}
end;

var
  C: TPSPascalCompiler;
  i: Integer;
begin
  Seen := TStringList.Create;
  Seen.Sorted := True;
  Seen.CaseSensitive := True;
  Outp := TStringList.Create;
  {$IFDEF PSLOSS}
  PSLossLog := TStringList.Create;
  {$ENDIF}
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUses;
    if not C.Compile('program p; begin end.') then
      for i := 0 to C.MsgCount - 1 do
        WriteLn('ERR: ', C.Msg[i].MessageToString);
  finally
    C.Free;
  end;
  if ParamCount >= 1 then
    Outp.SaveToFile(ParamStr(1), TEncoding.UTF8);
  WriteLn('lines: ', Outp.Count);
end.
