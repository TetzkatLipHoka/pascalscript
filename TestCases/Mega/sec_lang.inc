{ The language and the compiler: the hooks of the tables lang_*, and what a table cannot express: other options of
  the compiler, units, hosts' declarations, the compiler's events, one compiler used again after an error. }

procedure LangComp(Sender: TPSPascalCompiler);
begin
  SIRegister_Std(Sender);
  SIRegister_Classes(Sender, True);
  { declared only: a test with them does not get to run }
  Sender.AddDelphiFunction('procedure LangConsts(const a: array of const)');
  with Sender.AddClassN(Sender.FindClass('TObject'), 'TLangRO') do
  begin
    RegisterProperty('RO', 'Integer', iptR);
    RegisterProperty('WO', 'Integer', iptW);
    RegisterProperty('Items', 'Integer Integer', iptR);
    SetDefaultPropery('Items');
  end;
  with Sender.AddClassN(Sender.FindClass('TObject'), 'TLangWO') do
  begin
    RegisterProperty('Items', 'Integer Integer', iptW);
    SetDefaultPropery('Items');
  end;
end;

procedure LangExec(Exec: TPSExec);
begin
  if GRuntimeClasses = nil then
  begin
    GRuntimeClasses := TPSRuntimeClassImporter.Create;
    RIRegister_Std(GRuntimeClasses);
    RIRegister_Classes(GRuntimeClasses, True);
  end;
  RegisterClassLibraryRuntime(Exec, GRuntimeClasses);
end;

procedure LangCompSC(Sender: TPSPascalCompiler);
begin
  LangComp(Sender);
  Sender.BooleanShortCircuit := True;
end;

{ ---- tests the leak round should not count: what a known fault leaves, or what is left on purpose ---------------------- }

var
  GLangSrc: TbtString = '';

procedure LangObserve;
begin
  GOut := Observe(GLangSrc);
end;

procedure LangLeakProbe;
var
  lBytes: Int64;
  s: string;
begin
  s := '';
  try
    s := Observe(GLangSrc);
  except
    on E: Exception do
      s := E.ClassName;
  end;
  GOut := '';
  lBytes := HeapBytes;
  try
    s := Observe(GLangSrc);
  except
    on E: Exception do
      s := E.ClassName;
  end;
  GOut := '';
  lBytes := HeapBytes - lBytes;
  GOut := IntToStr(lBytes);
end;

procedure Sec_lang_probes;
begin
  Section('lang_probe', LangComp, LangExec);
  { an event of a script routine holds a record the run time never frees, on purpose: native code can outlive the
    script (uPSRuntime PFree), so these would count as leaks; RN instead of RI: the object is reached from native code }
  GLangSrc := 'var o: TStringList; procedure Changed(Sender: TObject); begin RI(1); end; begin o := TStringList.Create; o.OnChange := @Changed; o.Add(''a''); o.Free; end.';
  { Free Pascal has no handler for such a method on Win64: the run time refuses it (Linux has x64sysvhandler.inc) }
  P('method event from a script routine', LangObserve, {$IF defined(FPC) and defined(CPUX64) and defined(MSWINDOWS)}'#R:erException'{$ELSE}'1'{$IFEND});
  GLangSrc := 'var o: TStringList; procedure Changed(Sender: TObject); begin end; begin o := TStringList.Create; RB(Assigned(o.OnChange)); o.OnChange := @Changed; RB(Assigned(o.OnChange)); o.OnChange := nil; RB(Assigned(o.OnChange)); o.Free; end.';
  P('method event read back', LangObserve, {$IF defined(FPC) and defined(CPUX64) and defined(MSWINDOWS)}'F#R:erException'{$ELSE}'F,T,F'{$IFEND});
  GLangSrc := 'var o: TStringList; e: TNotifyEvent; procedure Changed(Sender: TObject); begin RI(1); end; begin o := TStringList.Create; e := @Changed; o.OnChange := e; o.Add(''a''); e(nil); o.Free; end.';
  P('method event through a variable', LangObserve, {$IF defined(FPC) and defined(CPUX64) and defined(MSWINDOWS)}'#R:erException'{$ELSE}'1,1'{$IFEND});
  { what fails here takes its compile state with it: P does not count that }
  GLangSrc := 'type TR = record a: Integer; end; function F(x: Integer): TR; begin Result.a := x + 1; end; begin RI(F(F(1).a).a); end.';
  P('a field of a result, in a call read by field', LangObserve, '3');
  GLangSrc := 'var v: Variant; begin v := 1; try v[0].x; except RN(''x''); end; end.';
  {$IFDEF MSWINDOWS} { a member of a Variant is IDispatch's, which only Windows has }
  P('a member behind an index of a variant', LangObserve, 'x');
  {$ENDIF}
end;

{ ---- options of the compiler --------------------------------------------------------------------------------------- }

procedure LangNoBegin(Sender: TPSPascalCompiler);
begin
  Sender.AllowNoBegin := True;
end;

procedure LangNoEnd(Sender: TPSPascalCompiler);
begin
  Sender.AllowNoEnd := True;
end;

procedure LangNoUnit(Sender: TPSPascalCompiler);
begin
  Sender.AllowUnit := False;
end;

procedure LangUtf8(Sender: TPSPascalCompiler);
begin
  Sender.UTF8Decode := True;
end;

procedure Sec_lang_options;
begin
  Section('lang_opt');
  T('plain script needs its begin', 'var x: Integer;', '#C:ecUnexpectedEndOfFile@1:16');
  T('plain script needs its end', 'end.', '#C:ecBeginExpected@1:1');
  GPreCompile := LangNoEnd;
  T('no end: nothing', '', '');
  T('no end: only a space', '  ', '');
  T('no end: declarations', 'var x: Integer;', '');
  T('no end: routines, never run', 'procedure P; begin RI(1); end;', '');
  T('no end: still a whole main', 'begin RI(1); end.', '1');
  T('no end: main without its end', 'begin RI(1);', '#C:ecUnexpectedEndOfFile@1:13');
  T('no end: comment not closed', '{', '#C:ecCommentError@1:1');
  T('no end: string not closed', 'var s: string; ''', '#C:ecStringError@1:16');
  GPreCompile := LangNoBegin;
  T('no begin: end', 'end.', '');
  T('no begin: declarations', 'var x: Integer; end.', '');
  T('no begin: routine', 'procedure P; begin RI(1); end; end.', '');
  T('no begin: end without its period', 'end', '#C:ecPeriodExpected@1:4');
  T('no begin: end, not a period', 'end;', '#C:ecPeriodExpected@1:4');
  T('no begin: still a main', 'begin RI(1); end.', '1');
  GPreCompile := LangNoUnit;
  T('no units: unit', 'unit U; begin end.', '#C:ecBeginExpected@1:1');
  T('no units: plain', 'begin RI(1); end.', '1');
  GPreCompile := nil;
  T('unit as the main text', 'unit U; begin RI(1); end.', '1');
  T('unit with parts', 'unit U; interface var V: Integer; procedure P; implementation procedure P; begin V := 1; end; initialization P; RI(V); finalization RI(2); end.', '1,2');
  T('unit with only an end', 'unit U; end.', '');
  T('unit, parts and an end', 'unit U; interface implementation end.', '');
  T('unit, end without a period', 'unit U; interface implementation end', '#C:ecPeriodExpected@1:37');
  T('unit without a name', 'unit 1; begin end.', '#C:ecIdentifierExpected@1:6');
  T('unit without a semicolon', 'unit U begin end.', '#C:ecSemicolonExpected@1:8');
  T('unit twice', 'unit U; unit V; begin end.', '#C:ecBeginExpected@1:9');
  T('implementation without interface', 'unit U; implementation begin end.', '#C:ecBeginExpected@1:9');
  T('interface twice', 'unit U; interface interface begin end.', '#C:ecBeginExpected@1:19');
  T('interface in a program', 'interface begin end.', '#C:ecBeginExpected@1:1');
  T('implementation in a program', 'implementation begin end.', '#C:ecBeginExpected@1:1');
  T('interface after a declaration', 'unit U; var x: Integer; interface begin end.', '#C:ecBeginExpected@1:25');
  T('program after unit', 'unit U; program P; begin end.', '#C:ecBeginExpected@1:9');
  T('body in the interface', 'unit U; interface procedure P; begin end; implementation begin end.', '#C:ecPeriodExpected@1:41');
  T('routine of the interface, no body', 'unit U; interface procedure P; implementation begin end.', '#C:ecUnsatisfiedForward@1:29');
  T('routine of the interface, other parameters', 'unit U; interface procedure P(a: Integer); implementation procedure P(a: Byte); begin end; begin end.', '#C:ecForwardParameterMismatch@1:81');
  T('var, const, type in the interface', 'unit U; interface var V: Integer; const C = 1; type T = Byte; uses_ = Integer; implementation initialization V := C; RI(V); end.', '1');
  { a label outside of a routine is the main block's, a unit's blocks do not see it }
  T('a label in the interface', 'unit U; interface label L; implementation initialization L: RI(1); end.', '#C:ecUnknownIdentifier@1:58');
  T('label in the implementation', 'unit U; interface implementation label L; initialization goto L; RI(1); L: RI(2); end.', '#C:ecUnknownIdentifier@1:63');
  T('uses in the interface', 'unit U; interface uses System; implementation begin RI(1); end.', '1');
  T('uses before the interface', 'unit U; uses System; begin RI(1); end.', '1');
  T('uses in the implementation', 'unit U; interface implementation uses System; begin end.', '#C:ecBeginExpected@1:34');
  T('initialization of a program', 'initialization end.', '#C:ecBeginExpected@1:1');
  T('finalization of a program', 'finalization end.', '#C:ecBeginExpected@1:1');
  T('finalization in a body', 'begin finalization end.', '#C:ecIdentifierExpected@1:7');
  T('finalization in a routine', 'procedure P; begin finalization end; begin end.', '#C:ecIdentifierExpected@1:20');
  T('finalization in an if', 'begin if 1 < 2 then finalization end.', '#C:ecIdentifierExpected@1:21');
  T('finalization alone', 'unit U; finalization RI(1); end.', '1');
  T('initialization, no finalization', 'unit U; initialization RI(1); end.', '1');
  T('finalization after initialization', 'unit U; initialization RI(1); finalization RI(2); end.', '1,2');
  T('finalization after a begin', 'unit U; begin RI(1); finalization RI(2); end.', '1,2');
  T('finalization twice', 'unit U; initialization finalization finalization end.', '#C:ecIdentifierExpected@1:37');
  T('initialization twice', 'unit U; initialization initialization end.', '#C:ecIdentifierExpected@1:24');
  T('initialization, wrong end', 'unit U; initialization end', '#C:ecPeriodExpected@1:27');
  T('finalization, wrong end', 'unit U; finalization end;', '#C:ecPeriodExpected@1:25');
  T('finalization, a statement fails', 'unit U; finalization x; end.', '#C:ecUnknownIdentifier@1:22');
  T('initialization, a statement fails', 'unit U; initialization x; end.', '#C:ecUnknownIdentifier@1:24');
  T('a unit''s body, a statement fails', 'unit U; begin x; end.', '#C:ecUnknownIdentifier@1:15');
  T('a unit''s body, no end', 'unit U; begin', '#C:ecUnexpectedEndOfFile@1:14');
  T('after a unit''s body, nothing', 'unit U; begin RI(1); end.   ', '1');
  T('program with its own name again', 'program x; var x: Integer; begin x := 1; RI(x); end.', '1');
  T('program, uses, declarations', 'program x; uses System; var y: Integer; begin y := 1; RI(y); end.', '1');
  T('text behind the end is not read', 'begin RI(1); end. ) not read { (', '1');
end;

{ ---- units ---------------------------------------------------------------------------------------------------------- }

function LangUnitText(const Name: TbtString; var Text: TbtString): Boolean;
begin
  Result := True;
  if Name = 'UA' then
    Text := 'unit UA; interface var VA: Integer; const CA = 11; type TA = Byte; procedure PA; function FA(x: Integer): Integer; ' +
      'implementation var Hidden: Integer; procedure PA; begin RI(10); end; function FA(x: Integer): Integer; begin Result := x + 1; end; ' +
      'initialization VA := 5; RI(100); finalization RI(200); end.'
  else if Name = 'UB' then
    Text := 'unit UB; interface uses UA; var VB: Integer; implementation begin VB := VA + 1; RI(101); end.'
  else if Name = 'UC' then
    Text := 'unit UC; interface var VC: Integer; implementation initialization RI(102); finalization RI(202); end.'
  else if Name = 'UD' then
    Text := 'unit UD; interface var VA: Integer; const CA = 22; implementation initialization VA := 6; end.'
  else if Name = 'HEADERLESS' then
    Text := 'var VH: Integer; procedure PH; begin RI(7); end; begin VH := 3; RI(103); end.'
  else if Name = 'ONLYDECL' then
    Text := 'unit OnlyDecl; interface var VO: Integer; implementation end.'
  else if Name = 'EMPTY' then
    Text := ''
  else if Name = 'PROG' then
    Text := 'program p; begin end.'
  else if Name = 'BROKEN' then
    Text := 'unit Broken; interface'#10'  var x y;'#10'implementation end.'
  else if Name = 'BROKENBODY' then
    Text := 'unit BrokenBody; begin x; end.'
  else if Name = 'BROKENUSES' then
    Text := 'unit BrokenUses; interface uses Nothing; implementation end.'
  else if Name = 'NOFORWARD' then
    Text := 'unit NoForward; interface procedure P; implementation end.'
  else if Name = 'NOLABEL' then
    Text := 'unit NoLabel; label L; begin end.'
  else if Name = 'CROSS1' then
    Text := 'unit Cross1; interface uses Cross2; implementation end.'
  else if Name = 'CROSS2' then
    Text := 'unit Cross2; interface uses Cross1; implementation end.'
  else if Name = 'SELFUSE' then
    Text := 'unit SelfUse; interface uses SelfUse; implementation end.'
  else if Name = 'USESRAISER' then
    Text := 'unit UsesRaiser; interface uses Raiser; implementation end.'
  else if Name = 'USESTWO' then
    Text := 'unit UsesTwo; interface uses UA, UC; var VT: Integer; implementation begin VT := VA + 1; end.'
  else if Name = 'UCOMMENT' then
    Text := 'unit UComment; { not closed'
  else if Name = 'UTYPES' then
    Text := 'unit UTypes; interface type TR = record a: Integer; end; TE = (ue0, ue1); TS = set of TE; TQ = array of TR; ' +
      'var VR: TR; function FR: TR; implementation function FR: TR; begin Result.a := 9; end; end.'
  else if Name = 'UNOPARTS' then
    Text := 'unit UNoParts; var VN: Integer; procedure PN; begin RI(8); end; begin VN := 1; end.'
  else
    Result := False;
end;

function LangUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
var
  lText: TbtString;
begin
  if Name = 'RAISER' then
    raise Exception.Create('host refuses');
  if Name = 'LATERAISER' then
  begin
    Sender.Compile('unit LateRaiser; end.');
    raise Exception.Create('host refuses later');
  end;
  if Name = 'REFUSED' then
  begin
    Result := False;
    Exit;
  end;
  if Name = 'NOTEXT' then
  begin
    Result := True; { what the host declares itself }
    Sender.AddDelphiFunction('procedure FromHost');
    Exit;
  end;
  Result := LangUnitText(Name, lText) and Sender.Compile(lText);
end;

procedure LangFromHost;
begin
  RN('host');
end;

procedure LangUnitsExec(Exec: TPSExec);
begin
  Exec.RegisterDelphiFunction(@LangFromHost, 'FROMHOST', cdRegister);
end;

procedure Sec_lang_units;
begin
  Section('lang_uses', nil, LangUnitsExec);
  { without a hook, only System is known }
  T('no hook: unknown', 'uses UA; begin end.', '#C:ecUnitNotFoundOrContainsErrors@1:6');
  T('no hook: system', 'uses System; begin RI(1); end.', '1');
  T('no hook: system twice', 'uses System, System; begin RI(1); end.', '1');
  T('no hook: system in another case', 'uses sYsTeM; begin RI(1); end.', '1');
  T('no hook: no name', 'uses 1; begin end.', '#C:ecIdentifierExpected@1:6');
  T('no hook: nothing', 'uses ; begin end.', '#C:ecIdentifierExpected@1:6');
  T('no hook: no separator', 'uses System System; begin end.', '#C:ecSemicolonExpected@1:13');
  T('no hook: no semicolon', 'uses System begin end.', '#C:ecSemicolonExpected@1:13');
  T('no hook: comma, then nothing', 'uses System, ; begin end.', '#C:ecIdentifierExpected@1:14');
  T('no hook: comma, then a number', 'uses System, 1; begin end.', '#C:ecIdentifierExpected@1:14');
  T('no hook: end of the text', 'uses System', '#C:ecSemicolonExpected@1:12');
  T('no hook: after a declaration', 'var x: Integer; uses System; begin end.', '#C:ecBeginExpected@1:17');
  T('no hook: twice', 'uses System; uses System; begin end.', '#C:ecBeginExpected@1:14');
  T('no hook: after program', 'program p; uses System; begin RI(1); end.', '1');
  T('no hook: in a body', 'begin uses System; end.', '#C:ecIdentifierExpected@1:7');
  GUsesHook := LangUses;
  T('order of a unit and the main', 'uses UA; begin RI(1); end.', '100,1,200');
  T('declarations seen', 'uses UA; var t: TA; begin PA; RI(FA(1)); RI(VA); RI(CA); t := 200; RI(t); end.', '100,10,2,5,11,200,200');
  T('prefix on nothing', 'uses UA; begin RI(UA.VA); end.', '#C:ecUnknownIdentifier@1:19');
  T('name in another case', 'uses ua; begin RI(va); end.', '100,5,200');
  T('used twice', 'uses UA, UA; begin RI(1); end.', '100,1,200');
  T('units run in order', 'uses UA, UC; begin RI(1); end.', '100,102,1,202,200');
  T('units run in order, other way', 'uses UC, UA; begin RI(1); end.', '102,100,1,200,202');
  T('a unit using a unit', 'uses UB; begin RI(VB); end.', '100,101,6,200');
  T('a unit using a unit, both named', 'uses UA, UB; begin RI(VA + VB); end.', '100,101,11,200');
  T('a unit using a unit, reversed', 'uses UB, UA; begin RI(VA + VB); end.', '100,101,11,200');
  T('a unit using two', 'uses UsesTwo; begin RI(VT); end.', '100,102,6,202,200');
  T('without its text', 'uses NoText; begin FromHost; end.', 'host');
  T('text without a header', 'uses Headerless; begin PH; RI(VH); end.', '103,7,3');
  T('text of declarations', 'uses OnlyDecl; begin VO := 2; RI(VO); end.', '2');
  T('an empty text', 'uses Empty; begin RI(1); end.', '#C:ecUnexpectedEndOfFile@1:1');
  T('a unit without parts', 'uses UNoParts; begin PN; RI(VN); end.', '8,1');
  T('types of a unit', 'uses UTypes; var r: TR; e: TE; s: TS; q: TQ; begin r := FR; RI(r.a); e := ue1; RI(Ord(e)); s := [ue0]; RB(ue0 in s); SetLength(q, 1); RI(Length(q)); end.', '9,1,T,1');
  T('name of the unit''s', 'uses UA; var VA: Integer; begin VA := 1; RI(VA); end.', '#C:ecDuplicateIdentifier@1:14');
  T('later unit, same names', 'uses UA, UD; begin RI(VA); RI(CA); end.', '#C:ecDuplicateIdentifier@1:24');
  T('later unit, same names, other way', 'uses UD, UA; begin RI(VA); RI(CA); end.', '#C:ecDuplicateIdentifier@1:24');
  T('a unit''s constant', 'uses UA; const CA = 33; begin RI(CA); end.', '#C:ecDuplicateIdentifier@1:16');
  T('a unit''s routine', 'uses UA; procedure PA; begin RI(44); end; begin PA; end.', '#C:ecDuplicateIdentifier@1:20');
  T('a unit''s type', 'uses UA; type TA = string; var t: TA; begin t := ''x''; RS(t); end.', '#C:ecDuplicateIdentifier@1:15');
  T('a unit''s var by a type', 'uses UA; type VA = Integer; var t: VA; begin t := 1; RI(t); end.', '#C:ecDuplicateIdentifier@1:15');
  T('a unit''s routine by a var', 'uses UA; var PA: Integer; begin PA := 1; RI(PA); end.', '#C:ecDuplicateIdentifier@1:14');
  T('main twice the same name', 'uses UC; var X1: Integer; const X1 = 1; begin end.', '#C:ecDuplicateIdentifier@1:33');
  T('main twice a type', 'uses UC; type X1 = Byte; X1 = Word; begin end.', '#C:ecDuplicateIdentifier@1:26');
  T('implementation names seen', 'uses UA; begin Hidden := 1; RI(Hidden); end.', '100,1,200');
  T('not found', 'uses Nothing; begin end.', '#C:ecUnitNotFoundOrContainsErrors@1:6');
  T('not found, second', 'uses UA, Nothing; begin end.', '#C:ecUnitNotFoundOrContainsErrors@1:10');
  T('refused', 'uses Refused; begin end.', '#C:ecUnitNotFoundOrContainsErrors@1:6');
  T('host raises', 'uses Raiser; begin end.', '#C:ecCustomError@1:6');
  T('host raises in a unit', 'uses UsesRaiser; begin end.', '#C:ecCustomError@1:33');
  T('host raises after a unit', 'uses LateRaiser; begin end.', '#C:ecCustomError@1:6');
  T('a program as a unit', 'uses Prog; begin end.', '#C:ecNotAllowed@1:1');
  T('a unit with an error', 'uses Broken; begin end.', '#C:ecColonExpected@2:9');
  T('a unit with an error in its body', 'uses BrokenBody; begin end.', '#C:ecUnknownIdentifier@1:24');
  T('a unit using a missing one', 'uses BrokenUses; begin end.', '#C:ecUnitNotFoundOrContainsErrors@1:33');
  T('a unit with a comment not closed', 'uses UComment; begin end.', '#C:ecCommentError@1:16');
  T('a unit with a forward left', 'uses NoForward; begin end.', '#C:ecUnsatisfiedForward@1:37');
  T('a unit with a label left', 'uses NoLabel; RI(1); begin end.', '#C:ecBeginExpected@1:15');
  T('two units, each using the other', 'uses Cross1; begin end.', '#C:ecCrossReference@1:29');
  T('a unit using itself', 'uses SelfUse; begin end.', '#C:ecCrossReference@1:30');
  T('good after a uses with an error is its own compile', 'begin RI(1); end.', '1');
  M('messages of a unit with an error', 'uses Broken; begin end.', 'ecColonExpected@2:9,ecUnitNotFoundOrContainsErrors@1:6');
  M('messages of a missing unit', 'uses Nothing; begin end.', 'ecUnitNotFoundOrContainsErrors@1:6');
  M('hints of a unit', 'uses UC; begin end.', 'ehVariableNotUsed@1:24');
  M('hints of two units', 'uses UC, OnlyDecl; begin end.', 'ehVariableNotUsed@1:24,ehVariableNotUsed@1:30');
end;

{ ---- external routines ---------------------------------------------------------------------------------------------- }

function LangExtNil(Sender: TPSPascalCompiler; Decl: TPSParametersDecl; const Name, FExternal: TbtString): TPSRegProc;
begin
  Result := nil;
end;

function LangExtOwnError(Sender: TPSPascalCompiler; Decl: TPSParametersDecl; const Name, FExternal: TbtString): TPSRegProc;
begin
  Sender.MakeError('', ecCustomError, 'own error');
  Result := nil;
end;

function LangExtOwnWarning(Sender: TPSPascalCompiler; Decl: TPSParametersDecl; const Name, FExternal: TbtString): TPSRegProc;
begin
  Sender.MakeWarning('', ewCustomWarning, 'own warning');
  Result := nil;
end;

function LangExtTake(Sender: TPSPascalCompiler; Decl: TPSParametersDecl; const Name, FExternal: TbtString): TPSRegProc;
var
  i: Longint;
begin
  Result := TPSRegProc.Create;
  Result.Name := FastUpperCase(Name);
  Result.OrgName := Name;
  Result.ExportName := True;
  Result.Decl.Assign(Decl);
  if Decl.Result = nil then
    Result.ImportDecl := Result.ImportDecl + #0
  else
    Result.ImportDecl := Result.ImportDecl + #1;
  for i := 0 to Decl.ParamCount - 1 do
    if Decl.Params[i].Mode <> pmIn then
      Result.ImportDecl := Result.ImportDecl + #1
    else
      Result.ImportDecl := Result.ImportDecl + #0;
end;

procedure LangPreExtNil(Sender: TPSPascalCompiler);
begin
  Sender.OnExternalProc := LangExtNil;
end;

procedure LangPreExtErr(Sender: TPSPascalCompiler);
begin
  Sender.OnExternalProc := LangExtOwnError;
end;

procedure LangPreExtWarn(Sender: TPSPascalCompiler);
begin
  Sender.OnExternalProc := LangExtOwnWarning;
end;

procedure LangPreExtTake(Sender: TPSPascalCompiler);
begin
  Sender.OnExternalProc := LangExtTake;
end;

function LangExtTwice(x: Longint): Longint;
begin
  Result := x * 2;
end;

procedure LangExtSet(var x: Longint);
begin
  x := 7;
end;

procedure LangExtExec(Exec: TPSExec);
begin
  Exec.RegisterDelphiFunction(@LangExtTwice, 'TWICE', cdRegister);
  Exec.RegisterDelphiFunction(@LangExtSet, 'SETIT', cdRegister);
end;

procedure Sec_lang_external;
begin
  Section('lang_ext', nil, LangExtExec);
  T('no handler', 'procedure P; external ''x''; begin end.', '#C:ecCustomError@1:28');
  GPreCompile := LangPreExtNil;
  T('handler refuses, says nothing', 'procedure P; external ''x''; begin end.', '#C:ecCustomError@1:28');
  M('handler refuses, says nothing: messages', 'procedure P; external ''x''; begin end.', 'ecCustomError@1:28');
  GPreCompile := LangPreExtErr;
  T('handler refuses, says why', 'procedure P; external ''x''; begin end.', '#C:ecCustomError@1:28');
  M('handler refuses, says why: one message', 'procedure P; external ''x''; begin end.', 'ecCustomError@1:28');
  GPreCompile := LangPreExtWarn;
  M('handler refuses, warns: an error too', 'procedure P; external ''x''; begin end.', 'ewCustomWarning@1:28,ecCustomError@1:28');
  GPreCompile := LangPreExtTake;
  T('taken', 'function Twice(x: Integer): Integer; external ''x''; begin RI(Twice(4)); end.', '8');
  T('taken, var parameter', 'var i: Integer; procedure SetIt(var x: Integer); external ''x''; begin SetIt(i); RI(i); end.', '7');
  T('taken, never called', 'function Twice(x: Integer): Integer; external ''x''; begin RI(1); end.', '1');
  T('taken, then no such routine at run time', 'procedure Nope; external ''x''; begin Nope; end.', '#L:erCannotImport');
  T('taken, no semicolon', 'procedure P; external ''x'' begin end.', '#C:ecSemicolonExpected@1:27');
  T('taken, no text', 'procedure P; external x; begin end.', '#C:ecStringExpected@1:23');
  T('taken, twice', 'procedure Twice; external ''x''; procedure Twice; external ''y''; begin end.', '#C:ecDuplicateIdentifier@1:42');
  T('after a forward it is the body''s place', 'procedure P; forward; procedure P; external ''x''; begin end.', '#C:ecBeginExpected@1:36');
end;

{ ---- what a host declares ------------------------------------------------------------------------------------------- }

var
  GLangDecl: TbtString = '';
  GLangKind: Integer = 0;

procedure LangAddFunction(Sender: TPSPascalCompiler);
begin
  Sender.AddFunction(GLangDecl);
end;

procedure LangAddDelphi(Sender: TPSPascalCompiler);
begin
  Sender.AddTypeS('TSetB', 'set of Byte');
  Sender.AddTypeS('TArrB', 'array of Byte');
  Sender.AddTypeS('TRecB', 'record a: Byte; end');
  Sender.AddTypeS('TEnumB', '(eb0, eb1)');
  SIRegister_Std(Sender);
  if GLangKind = 1 then
  begin
    Sender.AllowDuplicateRegister := False;
    Sender.UseExternalProc('RI');
  end;
  Sender.AddDelphiFunction(GLangDecl);
end;

procedure LangAddTypeDecl(Sender: TPSPascalCompiler);
begin
  Sender.AddTypeS('THost', GLangDecl);
end;

procedure LangHostDouble(x: Longint; var y: string; out z: Longint; const w: Double);
begin
  y := y + 'x';
  z := x + 1;
end;

procedure LangAddFunctionOk(Sender: TPSPascalCompiler);
begin
  Sender.AddFunction('procedure HostP(x: Integer; var y: string; out z: Integer; const w: Double)');
  Sender.AddFunction('function HostF(a, b: Integer): Integer');
  Sender.AddFunction('procedure HostN');
  Sender.AddFunction('procedure HostE()');
end;

function LangHostF(a, b: Longint): Longint;
begin
  Result := a * 10 + b;
end;

procedure LangHostN;
begin
  RN('n');
end;

procedure LangAddFunctionOkExec(Exec: TPSExec);
begin
  Exec.RegisterDelphiFunction(@LangHostDouble, 'HOSTP', cdRegister);
  Exec.RegisterDelphiFunction(@LangHostF, 'HOSTF', cdRegister);
  Exec.RegisterDelphiFunction(@LangHostN, 'HOSTN', cdRegister);
  Exec.RegisterDelphiFunction(@LangHostN, 'HOSTE', cdRegister);
end;

type
  TLangSub = (lsA, lsB);
  TLangSubs = set of TLangSub;
  TLangDyn = array of Longint;
  TLangEvent = procedure(A: Longint; var S: string) of object;
  TLangEventF = function(const X: Double): Longint of object;

procedure LangAddTypes(Sender: TPSPascalCompiler);
var
  lType: TPSType;
begin
  case GLangKind of
    0:
      begin
        Sender.AddType('T1', btU8);
        Sender.AddType('T2', btS8);
        Sender.AddType('T3', btU16);
        Sender.AddType('T4', btS16);
        Sender.AddType('T5', btU32);
        Sender.AddType('T6', btS32);
        Sender.AddType('T7', btSingle);
        Sender.AddType('T8', btDouble);
        Sender.AddType('T9', btExtended);
        Sender.AddType('T10', btCurrency);
        Sender.AddType('T11', btString);
        Sender.AddType('T12', btPChar);
        Sender.AddType('T13', btVariant);
        Sender.AddType('T14', btNotificationVariant);
        lType := Sender.AddType('T15', btProcPtr);
        lType.ExportName := True;
        Sender.AddType('T17', btRecord);
        Sender.AddType('T18', btArray);
        Sender.AddType('T19', btStaticArray);
        Sender.AddType('T20', btEnum);
        Sender.AddType('T21', btClass);
        Sender.AddType('T22', btExtClass);
        Sender.AddType('T23', btInterface);
      end;
    1:
      begin
        Sender.AllowDuplicateRegister := False;
        Sender.AddType('Integer', btS32);
      end;
    2:
      begin
        Sender.AllowDuplicateRegister := False;
        Sender.UseExternalProc('RI');
        Sender.AddType('RI', btS32);
      end;
    3:
      begin
        Sender.AllowDuplicateRegister := True;
        Sender.AddType('Integer', btU8);
        Sender.AddType('Integer', btS32);
      end;
    4: Sender.AddType('', TypeInfo(TObject));
    5: Sender.AddType(nil);
    6: Sender.AddType('X', nil);
    10:
      begin
        Sender.AddType('T1', TypeInfo(Byte));
        Sender.AddType('T2', TypeInfo(ShortInt));
        Sender.AddType('T3', TypeInfo(Word));
        Sender.AddType('T4', TypeInfo(SmallInt));
        Sender.AddType('T5', TypeInfo(Cardinal));
        Sender.AddType('T6', TypeInfo(Longint));
        Sender.AddType('T7', TypeInfo(AnsiChar));
        Sender.AddType('T8', TypeInfo(WideChar));
        Sender.AddType('T9', TypeInfo(Single));
        Sender.AddType('T10', TypeInfo(Double));
        Sender.AddType('T11', TypeInfo(Extended));
        Sender.AddType('T12', TypeInfo(Currency));
        Sender.AddType('T13', TypeInfo(ShortString));
        {$IFNDEF FPC}
        Sender.AddType('T14', TypeInfo(AnsiString));
        {$ENDIF}
        Sender.AddType('T15', TypeInfo(WideString));
        Sender.AddType('T16', TypeInfo(Variant));
        Sender.AddType('T17', TypeInfo(Int64));
        Sender.AddType(TypeInfo(TLangSub));
        Sender.AddType('T19', TypeInfo(TLangSub));
        {$IFNDEF FPC}
        Sender.AddType('T20', TypeInfo(TLangSubs));
        Sender.AddType('T21', TypeInfo(TLangDyn));
        Sender.AddType('T22', TypeInfo(TLangEvent));
        Sender.AddType('T23', TypeInfo(TLangEventF));
        {$ENDIF}
      end;
    11: Sender.AddType('X', TypeInfo(Comp));
    12: Sender.AddType('X', TypeInfo(IUnknown));
    13: Sender.AddType('X', TypeInfo(AnsiString));
  end;
end;

procedure LangHostOutside;
var
  C: TPSPascalCompiler;

  procedure Try1(aKind: Integer);
  begin
    try
      case aKind of
        0: C.AddType('X', btU8);
        1: C.AddType('X', TypeInfo(Byte));
        2: C.AddFunction('procedure P');
        3: C.AddDelphiFunction('procedure P');
      end;
      RN('no exception');
    except
      on E: EPSCompilerException do
        RN(E.Message);
    end;
  end;

begin
  C := TPSPascalCompiler.Create;
  try
    Try1(0);
    Try1(1);
    Try1(2);
    Try1(3);
  finally
    C.Free;
  end;
end;

function LangHostP(p: PChar): Longint;
begin
  Result := StrLen(p);
end;

procedure LangHostVarOpen(var a: array of Longint);
begin
  if High(a) >= 1 then
    a[1] := 7;
end;

function LangHostCount(const a: array of Longint): Longint;
begin
  Result := Length(a);
end;

procedure LangMoreHost(Sender: TPSPascalCompiler);
var
  lRec, lEnum: TPSType;
begin
  Sender.AddDelphiFunction('function LangHostP(p: PChar): Longint');
  Sender.AddDelphiFunction('procedure LangHostVarOpen(var a: array of Longint)');
  Sender.AddDelphiFunction('function LangHostCount(const a: array of Longint): Longint');
  Sender.AddFunction('procedure NoExport').ExportName := False;
  { a variable the host shares, by name and by pointer }
  Sender.AddVariableN('GShared', 'Integer').ExportName := 'GSHARED';
  Sender.AddUsedPtrVariableN('GPointed', 'Integer');
  { a constant of a record }
  lRec := Sender.AddTypeS('THostRec', 'record a: Integer; end');
  Sender.AddConstantN('CHostRec', 'THostRec');
  Sender.AddTypeS('THostRec2', 'record b: Byte; r: THostRec; end');
  Sender.AddConstantN('CHostRec2', 'THostRec2');
  Sender.AddTypeS('THostArr', 'array[1..3] of THostRec');
  Sender.AddConstantN('CHostArr', 'THostArr');
  { constants of every integer type }
  Sender.AddConstantN('CU8', 'Byte').Value^.tu8 := 3;
  Sender.AddConstantN('CS8', 'ShortInt').Value^.ts8 := 3;
  Sender.AddConstantN('CU16', 'Word').Value^.tu16 := 3;
  Sender.AddConstantN('CS16', 'SmallInt').Value^.ts16 := 3;
  Sender.AddConstantN('CU32', 'Cardinal').Value^.tu32 := 3;
  Sender.AddConstantN('CU32B', 'Cardinal').Value^.tu32 := 4000000000;
  Sender.AddConstantN('CS64', 'Int64').Value^.ts64 := 3;
  Sender.AddConstantN('CS64B', 'Int64').Value^.ts64 := 5000000000;
  Sender.AddConstantN('CU64', 'UInt64').Value^.tu64 := 3;
  Sender.AddConstantN('CU64B', 'UInt64').Value^.tu64 := 5000000000;
  { an enumeration's size }
  lEnum := Sender.AddTypeS('THugeEnum', '(he0, he1)');
  TPSEnumType(lEnum).HighValue := 70000;
end;

procedure LangMoreHostExec(Exec: TPSExec);
begin
  Exec.RegisterDelphiFunction(@LangHostP, 'LANGHOSTP', cdRegister);
  Exec.RegisterDelphiFunction(@LangHostVarOpen, 'LANGHOSTVAROPEN', cdRegister);
  Exec.RegisterDelphiFunction(@LangHostCount, 'LANGHOSTCOUNT', cdRegister);
end;

var
  GLangShared: Longint = 0;

procedure LangSharedRun;
var
  lData: TbtAnsiString;
  lObs: string;
  E: TPSExec;
begin
  if not CompileOnly('var i: Integer; begin i := GShared; RI(i); GShared := i + 1; end.', lData, lObs) then
  begin
    RN(lObs);
    Exit;
  end;
  E := TPSExec.Create;
  try
    E.RegisterDelphiFunction(@RI, 'RI', cdRegister);
    LangMoreHostExec(E);
    if not E.LoadData(lData) then
    begin
      RN('no load');
      Exit;
    end;
    VSetInt(E.GetVar2('GSHARED'), 5);
    E.RunScript;
    RI(VGetInt(E.GetVar2('GSHARED')));
  finally
    E.Free;
  end;
end;

procedure Sec_lang_host;
const
  BAD_FN: array[0..17] of TbtString = ('', 'x', 'procedure', 'procedure 1', 'function 1', 'procedure P(', 'procedure P(1: Integer)',
    'procedure P(a: Integer; a: Integer)', 'procedure P(a, a: Integer)', 'procedure P(a, 1: Integer)', 'procedure P(a)', 'procedure P(a: TNothing)',
    'procedure P(a: Integer b: Integer)', 'function F', 'function F(a: Integer)', 'function F: TNothing', 'procedure P(var 1: Integer)',
    'procedure P(out 1: Integer)');
  BAD_DELPHI: array[0..15] of TbtString = ('', 'x', 'procedure', 'procedure 1', 'procedure P(1: Integer)', 'procedure P(a: Integer; a: Integer)',
    'procedure P(a, 1: Integer)', 'procedure P(a, a: Integer)', 'procedure P(a)', 'procedure P(a: array 1)', 'procedure P(a: array of TNothing)',
    'procedure P(a: TNothing)', 'procedure P(a: Integer b: Integer)', 'function F', 'function F: TNothing', 'constructor C');
  GOOD_DELPHI: array[0..39] of TbtString = ('procedure P(a: array of Byte)', 'procedure P(a: array of ShortInt)', 'procedure P(a: array of Word)',
    'procedure P(a: array of SmallInt)', 'procedure P(a: array of Cardinal)', 'procedure P(a: array of Integer)', 'procedure P(a: array of Single)',
    'procedure P(a: array of Double)', 'procedure P(a: array of Extended)', 'procedure P(a: array of string)', 'procedure P(a: array of PChar)',
    'procedure P(a: array of AnsiChar)', 'procedure P(a: array of AnsiString)', 'procedure P(a: array of PAnsiChar)', 'procedure P(a: array of PWideChar)',
    'procedure P(a: array of Variant)', 'procedure P(a: array of Int64)', 'procedure P(a: array of UInt64)', 'procedure P(a: array of Char)',
    'procedure P(a: array of WideString)', 'procedure P(a: array of UnicodeString)', 'procedure P(a: array of WideChar)', 'procedure P(a: array of TObject)',
    'procedure P(a: array of TRecB)', 'procedure P(a: array of TEnumB)', 'procedure P(a: array of const)', 'procedure P(a: const)', 'procedure P(var a: Integer)',
    'procedure P(out a: Integer)', 'procedure P(const a: Integer)', 'procedure P(a, b: Integer; c: Byte)', 'procedure P()', 'function F(): Integer',
    'procedure P; stdcall', 'procedure P; safecall', 'procedure P; pascal', 'procedure P; cdecl', 'procedure P; register', 'procedure P; other',
    'function F: Integer; stdcall;');
  NO_OPEN: array[0..1] of TbtString = ('procedure P(a: array of TSetB)', 'procedure P(a: array of TArrB)');
  BAD_TYPE: array[0..5] of TbtString = ('', 'record', 'record a: Byte end', '1', 'TNothing', 'array of TNothing');
var
  i: Integer;
begin
  Section('lang_host2', LangMoreHost, LangMoreHostExec);
  T('a PChar parameter', 'begin RI(LangHostP(''abc'')); end.', '3');
  T('a PChar parameter from a string', 'var s: string; begin s := ''ab''; RI(LangHostP(PChar(s))); end.', '2');
  T('a var open array', 'var d: array of Integer; begin SetLength(d, 2); LangHostVarOpen(d); RI(d[1]); end.', '7');
  T('a var open array, other element', 'var d: array of Byte; begin SetLength(d, 2); LangHostVarOpen(d); end.', '#C:ecTypeMismatch@1:64');
  T('a var open array, a literal', 'begin LangHostVarOpen([1]); end.', '#C:ecVariableExpected@1:26');
  T('an open array of a literal', 'begin RI(LangHostCount([1, 2])); end.', '2');
  T('a routine without its name', 'begin NoExport; end.', '#L:erCannotImport');
  P('a shared variable', LangSharedRun, '5,6');
  M('a variable by pointer', 'var i: Integer; begin i := GPointed; RI(i); end.', 'ehVariableNotUsed@0:0');
  { the host gave it no value, which it cannot: zero, as a constant of an Integer it gave none (the compiler wrote
    its type and no value, which the run time refused); a field of it reads as Delphi reads one of a typed constant,
    and cannot be written or passed by reference (Delphi: E2064, E2197) }
  T('a constant of a record as a value', 'var r: THostRec; begin r := CHostRec; RI(r.a); end.', '0');
  T('a constant of a record in a with', 'begin with CHostRec do RI(a); end.', '0');
  T('a constant of a record, a field', 'begin RI(CHostRec.a); end.', '0');
  T('a constant of a record, a field of a field', 'begin RI(CHostRec2.r.a); RI(CHostRec2.b); end.', '0,0');
  T('a constant of a record, a field written', 'begin CHostRec.a := 5; end.', '#C:ecVariableExpected@1:18');
  T('a constant of a record, a field passed by reference', 'procedure P(var i: Integer); begin end; begin P(CHostRec.a); end.', '#C:ecVariableExpected@1:59');
  T('a call''s result, a field of a field', 'function F: THostRec2; begin Result.r.a := 4; end; begin RI(F.r.a); end.', '4');
  T('fields of results and constants in a loop', 'var i, s: Integer; function F(x: Integer): THostRec2; begin Result.r.a := x; end; begin s := 0; for i := 1 to 3 do s := s + F(i).r.a + CHostRec2.r.a; RI(s); end.', '6');
  T('a call''s result, three fields deep', 'type T3 = record x: THostRec2; end; function G: T3; begin Result.x.r.a := 9; end; begin RI(G.x.r.a); end.', '9');
  T('a constant of an array, an element', 'begin RI(CHostArr[2].a); RI(Length(CHostArr)); end.', '0,3');
  T('a call''s result, an element of a field of an element', 'type TA = array of THostRec2; function F: TA; begin SetLength(Result, 2); Result[1].r.a := 3; end; var i: Integer; begin i := 1; RI(F[i].r.a); RI(F[0].r.a); end.', '3,0');
  T('a call''s result, an element out of range', 'type TA = array of Integer; function F: TA; begin SetLength(Result, 1); end; begin try RI(F[5]); except RN(''exc''); end; end.', 'exc');
  T('a call''s result, a string two fields deep', 'type TS = record s: string; end; TS2 = record n: Integer; t: TS; end; function H(const v: string): TS2; begin Result.t.s := v + ''!''; end; var i: Integer; begin for i := 1 to 2 do RS(H(''ab'').t.s); end.', 'ab!,ab!');
  M('nothing used of it', 'begin end.', 'ehVariableNotUsed@0:0');
  T('array bounds: a byte', 'var a: array[CU8..CU8] of Byte; begin RI(Low(a)); RI(Length(a)); end.', '3,1');
  T('array bounds: a shortint', 'var a: array[CS8..CS8] of Byte; begin RI(Low(a)); RI(Length(a)); end.', '3,1');
  T('array bounds: a word', 'var a: array[CU16..CU16] of Byte; begin RI(Low(a)); RI(Length(a)); end.', '3,1');
  T('array bounds: a smallint', 'var a: array[CS16..CS16] of Byte; begin RI(Low(a)); RI(Length(a)); end.', '3,1');
  T('array bounds: a cardinal', 'var a: array[CU32..CU32] of Byte; begin RI(Low(a)); RI(Length(a)); end.', '3,1');
  T('array bounds: an int64', 'var a: array[CS64..CS64] of Byte; begin RI(Low(a)); RI(Length(a)); end.', '3,1');
  T('array bounds: an uint64', 'var a: array[CU64..CU64] of Byte; begin RI(Low(a)); RI(Length(a)); end.', '3,1');
  T('array bounds: a big cardinal', 'var a: array[0..CU32B] of Byte; begin end.', '#C:ecTypeMismatch@1:22');
  T('array bounds: a big int64', 'var a: array[0..CS64B] of Byte; begin end.', '#C:ecTypeMismatch@1:22');
  T('array bounds: a big uint64', 'var a: array[0..CU64B] of Byte; begin end.', '#C:ecTypeMismatch@1:22');
  T('array bounds: a small enumeration', 'var a: array[he0..he0] of Byte; begin RI(Length(a)); end.', '1');
  Section('lang_host', LangAddFunction);
  for i := Low(BAD_FN) to High(BAD_FN) do
  begin
    GLangDecl := BAD_FN[i];
    T('AddFunction refuses ' + string(BAD_FN[i]), 'begin end.', '#C:ecCustomError@1:1');
  end;
  Section('lang_host', LangAddDelphi);
  for i := Low(BAD_DELPHI) to High(BAD_DELPHI) do
  begin
    GLangDecl := BAD_DELPHI[i];
    T('AddDelphiFunction refuses ' + string(BAD_DELPHI[i]), 'begin end.', '#C:ecCustomError@1:1');
  end;
  for i := Low(NO_OPEN) to High(NO_OPEN) do
  begin
    GLangDecl := NO_OPEN[i];
    T('AddDelphiFunction has no ' + string(NO_OPEN[i]), 'begin end.', '#C:ecCustomError@1:1');
  end;
  for i := Low(GOOD_DELPHI) to High(GOOD_DELPHI) do
  begin
    GLangDecl := GOOD_DELPHI[i];
    T('AddDelphiFunction takes ' + string(GOOD_DELPHI[i]), 'begin end.', '');
  end;
  GLangDecl := 'procedure RI(v: Int64)';
  T('AddDelphiFunction takes a name it knows', 'begin end.', '');
  GLangKind := 1;
  T('AddDelphiFunction refuses a name in use', 'begin end.', '#C:ecCustomError@1:1');
  GLangKind := 0;
  Section('lang_host', LangAddTypeDecl);
  for i := Low(BAD_TYPE) to High(BAD_TYPE) do
  begin
    GLangDecl := BAD_TYPE[i];
    T('AddTypeS refuses ' + string(BAD_TYPE[i]), 'begin end.', '#C:ecCustomError@1:1');
  end;
  Section('lang_host', LangAddFunctionOk, LangAddFunctionOkExec);
  T('AddFunction takes', 'var s: string; z: Integer; begin s := ''a''; HostP(1, s, z, 1.5); RS(s); RI(z); RI(HostF(1, 2)); HostN; HostE; end.', 'ax,2,12,n,n');
  T('AddFunction, too few', 'begin HostF(1); end.', '#C:ecInvalidnumberOfParameters@1:15');
  T('AddFunction, var from a literal', 'var z: Integer; s: string; begin HostP(1, ''a'', z, 1.5); end.', '#C:ecVariableExpected@1:46');
  Section('lang_host', LangAddTypes);
  GLangKind := 0;
  T('AddType of every base type', 'var a: T1; b: T5; c: T7; begin a := 200; b := 7; c := 1.5; RI(a); RI(b); RF(c); end.', '200,7,1.5');
  GLangKind := 1;
  T('AddType, name of a type', 'begin end.', '#C:ecCustomError@1:1');
  GLangKind := 2;
  T('AddType, name of a routine', 'begin end.', '#C:ecCustomError@1:1');
  GLangKind := 3;
  T('AddType, duplicates allowed', 'begin RI(1); end.', '1');
  GLangKind := 4;
  T('AddType, no script equivalent', 'begin end.', '#C:ecCustomError@1:1');
  GLangKind := 5;
  T('AddType, no information', 'begin end.', '#C:ecCustomError@1:1');
  GLangKind := 6;
  T('AddType, no information, named', 'begin end.', '#C:ecCustomError@1:1');
  GLangKind := 10;
  T('AddType from run-time types', 'var a: T1; b: T5; c: T17; e: TLangSub; begin a := 200; b := 7; c := 8; e := lsB; RI(a); RI(b); RI(c); RI(Ord(e)); end.', '200,7,8,1');
  GLangKind := 13;
  T('AddType of an AnsiString', 'var x: X; begin x := ''a''; RA(x); end.', 'a:a');
  GLangKind := 11;
  { in Free Pascal for Win64 a Comp is of the kind of an Int64; on Linux x86_64 it is the x87 one, as on Win32 }
  T('AddType of a Comp', 'begin end.', {$IF defined(FPC) and defined(CPUX64) and defined(MSWINDOWS)}''{$ELSE}'#C:ecCustomError@1:1'{$IFEND});
  GLangKind := 12;
  T('AddType of an interface', 'begin end.', '#C:ecCustomError@1:1');
  GLangKind := 0;
  P('declaring outside of a compilation', LangHostOutside,
    'This function can only be called from within the OnUses event,This function can only be called from within the OnUses event,' +
    'This function can only be called from within the OnUses event,This function can only be called from within the OnUses event');
end;

{ ---- messages ------------------------------------------------------------------------------------------------------- }

procedure LangMessages;
var
  C: TPSPascalCompiler;
  e: TPSPascalCompilerErrorType;
  m: TPSPascalCompilerMessage;
begin
  C := TPSPascalCompiler.Create;
  try
    for e := Low(TPSPascalCompilerErrorType) to High(TPSPascalCompilerErrorType) do
    begin
      m := C.MakeError('m', e, 'p');
      GOut := GOut + string(m.ShortMessageToString) + '|';
    end;
    m := C.MakeError('m', ecCustomError, 'p');
    GOut := GOut + string(m.MessageToString) + '|' + m.ClassName + '|' + string(m.ErrorType) + '|' + string(m.ModuleName) + '|' + string(m.Param) + '|';
    m := C.MakeHint('m', ehVariableNotUsed, 'p');
    GOut := GOut + string(m.ShortMessageToString) + '|' + string(m.ErrorType) + '|';
    m := C.MakeHint('m', ehFunctionNotUsed, 'p');
    GOut := GOut + string(m.ShortMessageToString) + '|';
    m := C.MakeHint('m', ehCustomHint, 'p');
    GOut := GOut + string(m.ShortMessageToString) + '|';
    m := C.MakeWarning('m', ewCalculationAlwaysEvaluatesTo, 'p');
    GOut := GOut + string(m.ShortMessageToString) + '|' + string(m.ErrorType) + '|';
    m := C.MakeWarning('m', ewIsNotNeeded, 'p');
    GOut := GOut + string(m.ShortMessageToString) + '|';
    m := C.MakeWarning('m', ewAbstractClass, 'p');
    GOut := GOut + string(m.ShortMessageToString) + '|';
    m := C.MakeWarning('m', ewCustomWarning, 'p');
    GOut := GOut + string(m.ShortMessageToString) + '|';
    { a value past each enumeration }
    GOut := GOut + string(C.MakeError('m', TPSPascalCompilerErrorType(200), 'p').ShortMessageToString) + '|';
    GOut := GOut + string(C.MakeHint('m', TPSPascalCompilerHintType(200), 'p').ShortMessageToString) + '|';
    GOut := GOut + string(C.MakeWarning('m', TPSPascalCompilerWarningType(200), 'p').ShortMessageToString) + '|';
  finally
    C.Free;
  end;
end;

{ ---- one compiler, again and again ---------------------------------------------------------------------------------- }

var
  GLangBad: TbtString = '';
  GLangGood: TbtString = 'var g: Integer; function F(x: Integer): Integer; begin Result := x + 1; end; begin g := 2; RI(F(g)); end.';

function LangReuseUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
var
  lText: TbtString;
begin
  if Name = 'SYSTEM' then
  begin
    Sender.AddDelphiFunction('procedure RI(v: Int64)');
    Sender.AddDelphiFunction('procedure RS(const s: string)');
    SIRegister_Std(Sender);
    SIRegister_Classes(Sender, True);
    Result := True;
    Exit;
  end;
  if Name = 'RAISER' then
    raise Exception.Create('host refuses');
  Result := LangUnitText(Name, lText) and Sender.Compile(lText);
end;

function LangFirst(C: TPSPascalCompiler): string;
var
  i: Integer;
begin
  Result := '';
  for i := 0 to C.MsgCount - 1 do
    if C.Msg[i] is TPSPascalCompilerError then
    begin
      Result := string(C.Msg[i].MessageToString);
      Exit;
    end;
end;

function LangFresh(const Src: TbtString; var Data: TbtAnsiString): string;
var
  C: TPSPascalCompiler;
begin
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := LangReuseUses;
    Data := '';
    if C.Compile(Src) then
    begin
      C.GetOutput(Data);
      DumpBytecode(Data);
      Result := '';
    end
    else
      Result := LangFirst(C);
  finally
    C.Free;
  end;
end;

{ the same text compiled with the used compiler gives the same answer and the same bytes as with a new one }
procedure LangReuseCheck(C: TPSPascalCompiler; const Src: TbtString);
var
  lOk: Boolean;
  lFirst, lWantFirst: string;
  lData, lWantData: TbtAnsiString;
begin
  lWantFirst := LangFresh(Src, lWantData);
  lOk := C.Compile(Src);
  if lOk then
    lFirst := ''
  else
    lFirst := LangFirst(C);
  if lFirst <> lWantFirst then
    RN('error differs: ' + lFirst + ' / ' + lWantFirst);
  if lOk <> (lWantFirst = '') then
    RN('answer differs');
  lData := '';
  if lOk and not C.GetOutput(lData) then
    RN('no output');
  if lData <> lWantData then
    RN('bytes differ');
  if (not lOk) and C.GetOutput(lData) and (Length(lData) > 0) then
    RN('output after an error');
end;

procedure LangReuseOne;
var
  C: TPSPascalCompiler;
  i: Integer;
begin
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := LangReuseUses;
    for i := 1 to 3 do
    begin
      LangReuseCheck(C, GLangBad);
      LangReuseCheck(C, GLangGood);
    end;
    { after an error, nothing of its loop or its try is left }
    LangReuseCheck(C, GLangBad);
    LangReuseCheck(C, 'begin Break; end.');
    LangReuseCheck(C, GLangBad);
    LangReuseCheck(C, 'begin Continue; end.');
    LangReuseCheck(C, GLangBad);
    LangReuseCheck(C, 'label L; var i: Integer; begin for i := 1 to 2 do try goto L; finally end; L: end.');
    LangReuseCheck(C, GLangBad);
    LangReuseCheck(C, 'begin x; end.');
    LangReuseCheck(C, GLangGood);
    LangReuseCheck(C, '');
    LangReuseCheck(C, GLangBad);
  finally
    C.Free;
  end;
  RN('done');
end;

{ messages do not pile up }
procedure LangReuseMessages;
var
  C: TPSPascalCompiler;
begin
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := LangReuseUses;
    C.Compile('var a, b: Integer; begin end.');
    RI(C.MsgCount);
    C.Compile('begin x; end.');
    RI(C.MsgCount);
    C.Compile('begin end.');
    RI(C.MsgCount);
    C.Clear;
    RI(C.MsgCount);
    C.Compile('begin end.');
    RI(C.MsgCount);
  finally
    C.Free;
  end;
end;

{ raising hosts: nothing of the compilation is left for the next }
procedure LangRaiseUses2(Sender: TPSPascalCompiler);
begin
  raise Exception.Create('host refuses');
end;

function LangRaiseBefore(Sender: TPSPascalCompiler): Boolean;
begin
  raise Exception.Create('before output');
end;

function LangFalseBefore(Sender: TPSPascalCompiler): Boolean;
begin
  Result := False;
end;

function LangRefuseSystem(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := False;
end;

function LangRaiseSystem(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  raise Exception.Create('no system');
end;

procedure LangReuseRaising;
var
  C: TPSPascalCompiler;
  lData: TbtAnsiString;
begin
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := LangRefuseSystem;
    RB(C.Compile('begin end.'));
    RI(C.MsgCount);
    C.OnUses := LangRaiseSystem;
    RB(C.Compile('begin end.'));
    RN(LangFirst(C));
    C.OnUses := LangReuseUses;
    C.OnBeforeOutput := LangFalseBefore;
    RB(C.Compile('begin end.'));
    RB(C.GetOutput(lData));
    C.OnBeforeOutput := LangRaiseBefore;
    try
      RB(C.Compile('begin end.'));
    except
      on E: Exception do
        RN(E.Message);
    end;
    C.OnBeforeOutput := nil;
    RB(C.Compile('begin end.'));
    RB(C.GetOutput(lData));
    { and no compiler is taken for a unit of the one before }
    RB(C.Compile('uses UA; begin end.'));
    RB(C.Compile('unit U; begin end.'));
    RB(C.IsUnit);
    RB(C.Compile('begin end.'));
    RB(C.IsUnit);
  finally
    C.Free;
  end;
end;

procedure LangReuseRun;
var
  C: TPSPascalCompiler;
  E: TPSExec;
  lData: TbtAnsiString;
begin
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := LangReuseUses;
    C.Compile('type T = (a, b, a);');
    C.Compile('type T = (a, b); var v: T; begin v := b; RI(Ord(v)); end.');
    C.GetOutput(lData);
  finally
    C.Free;
  end;
  E := TPSExec.Create;
  try
    E.RegisterDelphiFunction(@RI, 'RI', cdRegister);
    E.RegisterDelphiFunction(@RS, 'RS', cdRegister);
    LangExec(E);
    if not E.LoadData(lData) then
      RN('load failed')
    else
      E.RunScript;
  finally
    E.Free;
  end;
end;

procedure Sec_lang_reuse;
const
  BAD: array[0..52] of TbtString = (
    { parser }
    '{', '(*', '''', 'begin RS(''x); end.', 'begin RS(#); end.', '!',
    { frame }
    '', 'begin', 'begin end', 'program', 'program x', 'x',
    { uses }
    'uses Nothing; begin end.', 'uses Raiser; begin end.', 'uses Broken; begin end.', 'uses BrokenBody; begin end.', 'uses Cross1; begin end.',
    'uses UA, Nothing; begin end.', 'uses Prog; begin end.', 'uses 1;',
    { declarations }
    'var 1', 'var x: TNothing;', 'var x: array[0..1.5] of Integer;', 'const a = 1; a = 2;', 'const a = ;', 'type T = record a: Integer; a: Byte; end;',
    'type T = (a, a);', 'type T = array[5..1] of Integer;', 'type I = interface(IUnknown) [''x''];', 'type I = interface(IUnknown) [''{01234567-89AB-CDEF-0123-456789ABCDEF}''] procedure A; x; end;',
    'label L; begin end.', 'procedure P; forward; begin end.', 'procedure P; label L; begin end; begin end.',
    'function F: Integer; begin Result := ''x''; end; begin end.',
    'procedure P(a: Integer); forward; procedure P(a: Byte); begin end; begin end.',
    { in a body, deep in what holds a state }
    'begin x; end.',
    'var i: Integer; begin for i := 1 to 2 do x; end.',
    'var i: Integer; begin for i := 1 to 2 do begin for i := 1 to 2 do begin x; end; end; end.',
    'begin while True do x; end.',
    'begin repeat x; until True; end.',
    'begin repeat until x; end.',
    'begin try x; finally end; end.',
    'begin try except x; end; end.',
    'begin try finally x; end; end.',
    'var i: Integer; begin for i := 1 to 2 do try try x; finally end; except end; end.',
    'var i: Integer; begin case i of 1: x; end; end.',
    'var i: Integer; begin case i of x: RI(1); end; end.',
    'var r: record a: Integer; end; begin with r do x; end.',
    'var r: record a: Integer; end; begin with r, x do; end.',
    'function F: string; begin Result := ''a'' + x; end; begin end.',
    'label L; var i: Integer; begin for i := 1 to 2 do goto L; L: end.',
    'begin raise Exception.Create(x); end.',
    'var a: array of Integer; begin SetLength(a, x); end.');
var
  i: Integer;
begin
  Section('lang_reuse');
  for i := Low(BAD) to High(BAD) do
  begin
    GLangBad := BAD[i];
    P(string('after ' + BAD[i]), LangReuseOne, 'done');
  end;
  P('messages do not pile up', LangReuseMessages, '2,1,0,0,0');
  P('hosts that refuse or raise', LangReuseRaising,
    'F,0,F,[Error] System(1:1): no system,F,F,before output,T,T,T,T,T,T,F');
  P('a good run after an error', LangReuseRun, '1');
  P('messages name their errors', LangMessages,
    'Unknown identifier ''p''|Identifier expected|Comment error|String error|Char error|Syntax error|Unexpected end of file|' +
    'Semicolon ('';'') expected|''BEGIN'' expected|period (''.'') expected|Duplicate identifier ''p''|colon ('':'') expected|Unknown type ''p''|' +
    'Closing parenthesis expected|Type mismatch|Internal error (p)|Assignment expected|''THEN'' expected|''DO'' expected|No result|' +
    'opening parenthesis (''('')expected|comma ('','') expected|''TO'' expected|is (''='') expected|''OF'' expected|' +
    'Closing square bracket ('']'') expected|Variable Expected|String Expected|''END'' expected|Label ''p'' not set|Not in a loop|Invalid jump|' +
    'Opening square brackets (''['') expected|Write-only property|Read-only property|Class type expected|p|Divide by Zero|Math Error|' +
    'Unsatisfied Forward p|Forward Parameter Mismatch|Invalid number of parameters|p is not allowed at this position|' +
    'Unit ''p'' not found or contains errors|Cross-Reference error of ''p''|Attributes not closed|' +
    '[Error] m(0:1): p|TPSPascalCompilerError|Error|m|p|Variable ''p'' never used|Hint|Function ''p'' never used|p|' +
    'Calculation always evaluates to p|Warning|p is not needed|Abstract Class Construction|p|Unknown error|Unknown hint|Unknown warning|');
end;

{ ---- attributes ----------------------------------------------------------------------------------------------------- }

function LangApplyTypeOk(Sender: TPSPascalCompiler; aType: TPSType; Attr: TPSAttribute): Boolean;
begin
  Sender.MakeHint('', ehCustomHint, 'type ' + aType.Name);
  Result := True;
end;

function LangApplyTypeNo(Sender: TPSPascalCompiler; aType: TPSType; Attr: TPSAttribute): Boolean;
begin
  Sender.MakeError('', ecCustomError, 'no type');
  Result := False;
end;

function LangApplyProcOk(Sender: TPSPascalCompiler; aProc: TPSProcedure; Attr: TPSAttribute): Boolean;
begin
  Sender.MakeHint('', ehCustomHint, 'proc');
  Result := True;
end;

function LangApplyProcNo(Sender: TPSPascalCompiler; aProc: TPSProcedure; Attr: TPSAttribute): Boolean;
begin
  Sender.MakeError('', ecCustomError, 'no proc');
  Result := False;
end;

type
  TLangCompilerOpen = class(TPSPascalCompiler);

procedure LangAddAttr(Sender: TPSPascalCompiler; const aName, aFieldType: TbtString);
begin
  with Sender.AddAttributeType do
  begin
    OrgName := aName;
    with AddField do
    begin
      FieldOrgName := 'v';
      FieldType := Sender.FindType(aFieldType);
    end;
  end;
end;

procedure LangAttrs(Sender: TPSPascalCompiler);
var
  lEnum: TPSType;
begin
  LangComp(Sender);
  with Sender.AddAttributeType do
    OrgName := 'ANone';
  LangAddAttr(Sender, 'AInt', 'Integer');
  LangAddAttr(Sender, 'AStr', 'string');
  LangAddAttr(Sender, 'AByte', 'Byte');
  LangAddAttr(Sender, 'AShort', 'ShortInt');
  LangAddAttr(Sender, 'AWord', 'Word');
  LangAddAttr(Sender, 'ASmall', 'SmallInt');
  LangAddAttr(Sender, 'ACard', 'Cardinal');
  LangAddAttr(Sender, 'AInt64', 'Int64');
  LangAddAttr(Sender, 'AU64', 'UInt64');
  LangAddAttr(Sender, 'ASingle', 'Single');
  LangAddAttr(Sender, 'ADouble', 'Double');
  LangAddAttr(Sender, 'AExt', 'Extended');
  LangAddAttr(Sender, 'ACurr', 'Currency');
  LangAddAttr(Sender, 'AChar', 'Char');
  LangAddAttr(Sender, 'AWChar', 'WideChar');
  LangAddAttr(Sender, 'AAnsi', 'AnsiString');
  LangAddAttr(Sender, 'AWide', 'WideString');
  LangAddAttr(Sender, 'AUni', 'UnicodeString');
  LangAddAttr(Sender, 'ABool', 'Boolean');
  with Sender.AddAttributeType do
  begin
    OrgName := 'AType';
    AddField.FieldOrgName := 'v';
    Fields[0].FieldType := TLangCompilerOpen(Sender).FindBaseType(btType);
  end;
  { a value of a type: a host's constant }
  with Sender.AddConstantN('KType', 'Byte') do
  begin
    Value^.FType := TLangCompilerOpen(Sender).FindBaseType(btType);
    Value^.ttype := Sender.FindType('Integer');
  end;
  Sender.AddConstantN('KU8', 'Byte').Value^.tu8 := 3;
  Sender.AddConstantN('KS8', 'ShortInt').Value^.ts8 := 3;
  Sender.AddConstantN('KU16', 'Word').Value^.tu16 := 3;
  Sender.AddConstantN('KS16', 'SmallInt').Value^.ts16 := 3;
  Sender.AddConstantN('KU32', 'Cardinal').Value^.tu32 := 3;
  Sender.AddConstantN('KS64', 'Int64').Value^.ts64 := 3;
  Sender.AddConstantN('KU64', 'UInt64').Value^.tu64 := 3;
  Sender.AddConstantN('KSingle', 'Single').Value^.tsingle := 1.5;
  Sender.AddConstantN('KDouble', 'Double').Value^.tdouble := 1.5;
  Sender.AddConstantN('KCurr', 'Currency').Value^.tcurrency := 1.5;
  Sender.AddConstantN('KWChar', 'WideChar').Value^.twidechar := 'a';
  Sender.AddConstant('KWide', WideString('ab'));
  Sender.AddConstantN('KUni', 'UnicodeString').SetUnicodeString('ab');
  Sender.AddConstant('KAnsi', TbtAnsiString('ab'));
  lEnum := Sender.AddTypeS('TAE', '(ae0, ae1)');
  with Sender.AddAttributeType do
  begin
    OrgName := 'AEnum';
    AddField.FieldOrgName := 'v';
    Fields[0].FieldType := lEnum;
  end;
  with Sender.AddAttributeType do
  begin
    OrgName := 'ATwo';
    AddField.FieldOrgName := 'a';
    Fields[0].FieldType := Sender.FindType('Integer');
    AddField.FieldOrgName := 'b';
    Fields[1].FieldType := Sender.FindType('string');
  end;
  with Sender.AddAttributeType do
  begin
    OrgName := 'AHidden';
    AddField.FieldOrgName := 'h';
    Fields[0].FieldType := Sender.FindType('Integer');
    Fields[0].Hidden := True;
    AddField.FieldOrgName := 'v';
    Fields[1].FieldType := Sender.FindType('Integer');
    AddField.FieldOrgName := 'i';
    Fields[2].FieldType := Sender.FindType('Integer');
    Fields[2].Hidden := True;
    AddField.FieldOrgName := 'w';
    Fields[3].FieldType := Sender.FindType('Integer');
  end;
  with Sender.AddAttributeType do
  begin
    OrgName := 'AOnlyHidden';
    AddField.FieldOrgName := 'h';
    Fields[0].FieldType := Sender.FindType('Integer');
    Fields[0].Hidden := True;
  end;
  with Sender.AddAttributeType do
  begin
    OrgName := 'ATypeOk';
    OnApplyAttributeToType := LangApplyTypeOk;
  end;
  with Sender.AddAttributeType do
  begin
    OrgName := 'ATypeNo';
    OnApplyAttributeToType := LangApplyTypeNo;
  end;
  with Sender.AddAttributeType do
  begin
    OrgName := 'AProcOk';
    OnApplyAttributeToProc := LangApplyProcOk;
  end;
  with Sender.AddAttributeType do
  begin
    OrgName := 'AProcNo';
    OnApplyAttributeToProc := LangApplyProcNo;
  end;
end;

procedure LangPreLess(Sender: TPSPascalCompiler);
begin
  Sender.AttributesOpenTokenID := CSTI_Less;
  Sender.AttributesCloseTokenID := CSTI_Greater;
end;

{ what the run time reads from the bytes: the attribute of a routine named P and its first value as an integer }
function LangAttrRead(const Src: TbtString): string;
var
  lData: TbtAnsiString;
  lObs: string;
  E: TPSExec;
  i: Cardinal;
  lAttr: TPSRuntimeAttributes;
begin
  Result := '';
  if not CompileOnly(Src, lData, lObs) then
  begin
    Result := lObs;
    Exit;
  end;
  E := TPSExec.Create;
  try
    E.RegisterDelphiFunction(@RI, 'RI', cdRegister);
    LangExec(E);
    if not E.LoadData(lData) then
    begin
      Result := 'no load';
      Exit;
    end;
    lAttr := nil;
    i := E.GetProc('P');
    if i <> InvalidVal then
      lAttr := TPSProcRec(E.GetProcNo(i)).Attributes;
    if lAttr = nil then
      Result := 'no attribute'
    else
    begin
      Result := IntToStr(lAttr.Count);
      if lAttr.Count > 0 then
        Result := Result + ':' + string(lAttr[0].AttribType) + ':' + IntToStr(lAttr[0].ValueCount);
    end;
  finally
    E.Free;
  end;
end;

var
  GLangAttrSrc: TbtString = '';

procedure LangAttrP;
begin
  GOut := LangAttrRead(GLangAttrSrc);
end;

procedure LangPreExec64(Sender: TPSPascalCompiler);
begin
  Sender.ExecIs64Bit := True;
end;

procedure LangPreExec32(Sender: TPSPascalCompiler);
begin
  Sender.ExecIs64Bit := False;
end;

procedure Sec_lang_attributes;
const
  VALS: array[0..37] of TbtString = ('AByte(KU8)', 'AShort(KS8)', 'AWord(KU16)', 'ASmall(KS16)', 'ACard(KU32)', 'AInt64(KS64)', 'AU64(KU64)',
    'ASingle(KSingle)', 'ADouble(KDouble)', 'ACurr(KCurr)', 'AWChar(KWChar)', 'AWide(KWide)', 'AUni(KUni)', 'AAnsi(KAnsi)',
    'AInt(1)', 'AInt(-1)', 'AStr(''xy'')', 'AStr('''')', 'AByte(200)', 'AShort(-3)', 'AWord(60000)', 'ASmall(-30000)', 'ACard(4000000000)',
    'AInt64(5000000000)', 'AU64(5000000000)', 'ASingle(1.5)', 'ADouble(1.5)', 'AExt(1.5)', 'ACurr(1.5)', 'AChar(''a'')', 'AWChar(''a'')', 'AAnsi(''ab'')',
    'AWide(''ab'')', 'AUni(''a'')', 'ABool(True)', 'AEnum(ae1)', 'ATwo(1, ''xy'')', 'AHidden(1, 2)');
var
  i: Integer;
  lName: TbtString;
begin
  Section('lang_attr', LangAttrs, LangExec);
  for i := Low(VALS) to High(VALS) do
  begin
    lName := VALS[i];
    GLangAttrSrc := '[' + lName + '] procedure P; begin end; begin P; end.';
    P('on a routine: ' + string(lName), LangAttrP, '1:' + string(FastUpperCase(Copy(lName, 1, Pos(TbtString('('), lName) - 1))) + ':' +
      IntToStr(1 + Ord(i >= 36) * (1 + 2 * Ord(i = 37))));
    T('in a type block: ' + string(lName), 'type [' + lName + '] T = Integer; var v: T; begin v := 1; RI(v); end.', '1');
  end;
  T('a value of a type', '[AType(KType)] procedure P; begin RI(1); end; begin P; end.', '#C:ecTypeMismatch@1:13');
  T('a char for a string', '[AStr(''x'')] procedure P; begin RI(1); end; begin P; end.', '1');
  T('no fields', '[ANone()] procedure P; begin RI(1); end; begin P; end.', '1');
  T('no parentheses', '[ANone] procedure P; begin end; begin end.', '#C:ecOpenRoundExpected@1:7');
  T('only hidden fields', '[AOnlyHidden()] procedure P; begin RI(1); end; begin P; end.', '1');
  T('a function', '[AInt(1)] function F: Integer; begin Result := 1; end; begin RI(F); end.', '1');
  T('in a type block, a routine', 'type [AInt(1)] procedure P; begin RI(1); end; begin P; end.', '1');
  T('in a type block, a function', 'type [AInt(1)] function F: Integer; begin Result := 1; end; begin RI(F); end.', '1');
  T('in a type block, several', 'type [AInt(1)] A = Integer; [AStr(''xy'')] B = Byte; C = Word; var v: A; begin v := 1; RI(v); end.', '1');
  T('in a type block, an array', 'type [AInt(1)] A = array of Integer; var v: A; begin SetLength(v, 2); RI(Length(v)); end.', '2');
  T('in a type block, a record', 'type [AInt(1)] A = record x: Integer; end; var v: A; begin v.x := 1; RI(v.x); end.', '1');
  T('on a forward routine', '[AInt(1)] procedure P; forward; procedure P; begin RI(1); end; begin P; end.', '1');
  T('two in a row', '[AInt(1)] [AStr(''x'')] procedure P; begin end; begin end.', '#C:ecIdentifierExpected@1:17');
  { whatever follows an attribute is read as the word function }
  T('a function assumed behind the attribute', '[AInt(1)] x F: Integer; begin Result := 1; end; begin RI(F); end.', '1');
  T('a function assumed: a type', '[AInt(1)] type T = Integer; begin end.', '#C:ecColonExpected@1:18');
  T('a function assumed: a variable', '[AInt(1)] var x: Integer; begin end.', '#C:ecSemicolonExpected@1:36');
  T('not an identifier', '[1] procedure P; begin end; begin end.', '#C:ecIdentifierExpected@1:2');
  T('nothing in it', '[] procedure P; begin end; begin end.', '#C:ecIdentifierExpected@1:2');
  T('unknown', '[ANothing(1)] procedure P; begin end; begin end.', '#C:ecUnknownIdentifier@1:2');
  T('wrong value', '[AInt(''xy'')] procedure P; begin end; begin end.', '#C:ecTypeMismatch@1:11');
  T('a char for an integer', '[AInt(''x'')] procedure P; begin RI(1); end; begin P; end.', '#C:ecTypeMismatch@1:10');
  T('value of no constant', '[AInt(x)] procedure P; begin end; begin end.', '#C:ecUnknownIdentifier@1:7');
  T('no value', '[AInt()] procedure P; begin end; begin end.', '#C:ecSyntaxError@1:7');
  T('too few', '[ATwo(1)] procedure P; begin end; begin end.', '#C:ecCommaExpected@1:8');
  T('too many', '[AInt(1, 2)] procedure P; begin end; begin end.', '#C:ecCloseRoundExpected@1:8');
  T('too many on none', '[ANone(1)] procedure P; begin end; begin end.', '#C:ecCloseRoundExpected@1:8');
  T('hidden value, too many', '[AOnlyHidden(1)] procedure P; begin end; begin end.', '#C:ecCloseRoundExpected@1:14');
  T('not closed', '[AInt(1) procedure P; begin end; begin end.', '#C:ecUnClosedAttributes@1:10');
  T('not closed, end of the text', '[AInt(1)', '#C:ecUnClosedAttributes@1:9');
  T('wrong closer', '[AInt(1)) procedure P; begin end; begin end.', '#C:ecUnClosedAttributes@1:9');
  T('in a type block: not closed', 'type [AInt(1) T = Integer; begin end.', '#C:ecUnClosedAttributes@1:15');
  T('in a type block: nothing behind', 'type [AInt(1)]', '#C:ecIdentifierExpected@1:15');
  T('in a type block: a number behind', 'type [AInt(1)] 1 = Integer;', '#C:ecIdentifierExpected@1:16');
  T('a type''s attribute accepted', 'type [ATypeOk()] A = Integer; begin RI(1); end.', '1');
  T('a type''s attribute refused', 'type [ATypeNo()] A = Integer; begin RI(1); end.', '#C:ecCustomError@1:29');
  T('a routine''s attribute accepted', '[AProcOk()] procedure P; begin RI(1); end; begin P; end.', '1');
  T('a routine''s attribute refused', '[AProcNo()] procedure P; begin RI(1); end; begin P; end.', '#C:ecCustomError@1:26');
  T('a forward''s attribute refused', '[AProcNo()] procedure P; forward; begin end.', '#C:ecCustomError@1:35');
  T('a routine''s attribute of a type, nothing asked', '[ATypeNo()] procedure P; begin RI(1); end; begin P; end.', '1');
  T('a type''s attribute of a routine, nothing asked', 'type [AProcNo()] A = Integer; begin RI(1); end.', '1');
  M('hints from an attribute', 'type [ATypeOk()] A = Integer; begin end.', 'ehCustomHint@1:29');
  GPreCompile := LangPreExec64;
  M('an extended value for a 64-bit executor', '[AExt(1.5)] procedure P; begin end; begin P; end.', '');
  GPreCompile := LangPreExec32;
  M('an extended value for a 32-bit executor', '[AExt(1.5)] procedure P; begin end; begin P; end.', '');
  GPreCompile := LangPreLess;
  T('other brackets', '<AInt(1)> procedure P; begin RI(1); end; begin P; end.', '1');
  T('other brackets, type block', 'type <AInt(1)> T = Integer; var v: T; begin v := 1; RI(v); end.', '1');
  T('other brackets, not closed', '<AInt(1)] procedure P; begin end; begin end.', '#C:ecUnClosedAttributes@1:9');
  T('other brackets, the old ones are something else', '[AInt(1)] procedure P; begin end; begin end.', '#C:ecBeginExpected@1:1');
end;

{ ---- the compiler's events ------------------------------------------------------------------------------------------- }

type
  TLangEvents = class
    procedure FuncStart(Name: TbtString; Pos, Row, Col: Integer);
    procedure FuncEnd(Name: TbtString; Pos, Row, Col: Integer);
    procedure AddedFunction(Declaration: TbtString);
  end;

procedure TLangEvents.FuncStart(Name: TbtString; Pos, Row, Col: Integer);
begin
  RN('start ' + string(Name) + '@' + IntToStr(Row) + ':' + IntToStr(Col));
end;

procedure TLangEvents.FuncEnd(Name: TbtString; Pos, Row, Col: Integer);
begin
  RN('end ' + string(Name) + '@' + IntToStr(Row) + ':' + IntToStr(Col));
end;

procedure TLangEvents.AddedFunction(Declaration: TbtString);
begin
  if Pos(TbtString('HostN'), Declaration) > 0 then
    RN('added ' + string(Declaration));
end;

var
  GLangEvents: TLangEvents = nil;

procedure LangEvUseVariable(Sender: TPSPascalCompiler; VarType: TPSVariableType; VarNo: Longint; ProcNo, Position: Cardinal; const PropData: TbtString);
begin
  RN('use ' + IntToStr(Ord(VarType)) + ' ' + IntToStr(VarNo) + ' ' + string(PropData));
end;

function LangEvExportYes(Sender: TPSPascalCompiler; Proc: TPSInternalProcedure; const ProcDecl: TbtString): Boolean;
begin
  RN('export ' + string(Proc.Name) + ' ' + string(ProcDecl));
  Result := True;
end;

function LangEvExportNo(Sender: TPSPascalCompiler; Proc: TPSInternalProcedure; const ProcDecl: TbtString): Boolean;
begin
  Result := False;
end;

procedure LangEvAddType(Sender: TPSPascalCompiler; var aType: TPSType);
begin
  if aType.Name <> '' then
    if Copy(aType.Name, 1, 1) = 'Z' then
      RN('type ' + string(aType.Name));
end;

procedure LangEvAddVar(Sender: TPSPascalCompiler; var aGlobalVar: TPSVar);
begin
  RN('var ' + string(aGlobalVar.Name));
end;

procedure LangEvRaiseVar(Sender: TPSPascalCompiler; var aGlobalVar: TPSVar);
begin
  if aGlobalVar.Name = 'VA' then
    raise Exception.Create('no such variable');
end;

function LangEvBefore(Sender: TPSPascalCompiler): Boolean;
begin
  RN('before');
  Result := True;
end;

function LangEvCleanup(Sender: TPSPascalCompiler): Boolean;
begin
  RN('cleanup');
  Result := True;
end;

procedure LangPreEvents(Sender: TPSPascalCompiler);
begin
  Sender.OnFunctionStart := GLangEvents.FuncStart;
  Sender.OnFunctionEnd := GLangEvents.FuncEnd;
  Sender.OnUseVariable := LangEvUseVariable;
  Sender.OnExportCheck := LangEvExportYes;
  Sender.OnAddType := LangEvAddType;
  Sender.OnAddGlobalVar := LangEvAddVar;
  Sender.OnBeforeOutput := LangEvBefore;
  Sender.OnBeforeCleanup := LangEvCleanup;
end;

procedure LangPreEventsNo(Sender: TPSPascalCompiler);
begin
  Sender.OnExportCheck := LangEvExportNo;
end;

procedure LangPreEventAdded(Sender: TPSPascalCompiler);
begin
  Sender.OnAddFunction := GLangEvents.AddedFunction;
end;

procedure LangEventHost(Sender: TPSPascalCompiler);
begin
  LangComp(Sender);
  Sender.AddFunction('procedure HostN');
end;

procedure LangEventExec(Exec: TPSExec);
begin
  LangExec(Exec);
  LangAddFunctionOkExec(Exec);
end;

procedure LangPreRaiseOnVar(Sender: TPSPascalCompiler);
begin
  Sender.OnAddGlobalVar := LangEvRaiseVar;
end;

procedure Sec_lang_events;
begin
  GLangEvents := TLangEvents.Create;
  try
    Section('lang_events', LangEventHost, LangEventExec);
    GPreCompile := LangPreEvents;
    T('variables and routines', 'type ZT = Integer; ZS = set of Byte; var a, b: ZT; procedure P(x, x2: Integer; var y: ZT); var c, d: Integer; begin c := x; d := y; y := c + d; end; begin a := 1; P(a, 2, b); end.',
      'type ZT,type ZS,use 0 0 ,use 0 1 ,var A,var B,start .P@1:52,use 1 0 ,use 1 1 ,use 1 2 ,use 2 0 ,use 2 1 ,use 2 0 ,use 1 0 ,use 2 1 ,use 1 2 ,use 1 2 ,use 2 0 ,use 2 1 ,end .P@1:150,' +
      'use 0 0 ,use 0 0 ,use 0 1 ,export !MAIN 0,export P 0 @LONGINT @LONGINT !LONGINT,before,cleanup');
    T('a function''s result', 'function F: Integer; begin Result := 1; end; begin RI(F); end.', 'start .F@1:1,use 1 0 ,end .F@1:46,export !MAIN 0,export F LONGINT,before,cleanup,1');
    T('in a with', 'var r: record q: Integer; end; begin with r do q := 1; end.', 'use 0 0 ,var R,use 0 0 ,export !MAIN 0,before,cleanup');
    T('a field and an element', 'var r: record q: Integer; end; a: array[0..1] of Integer; begin r.q := a[0]; end.', 'use 0 0 ,var R,use 0 1 ,var A,use 0 0 ,use 0 1 ,export !MAIN 0,before,cleanup');
    T('an object''s property path', 'var o: TStringList; begin o := TStringList.Create; o.Add(''a''); RI(o.Count); RS(o[0]); RS(o.Strings[0]); o.Free; end.',
      'use 0 0 ,var O,use 0 0 ,use 0 0 ,use 0 0 ,use 0 0 Count,use 0 0 ,use 0 0 [Default],use 0 0 ,use 0 0 Strings,use 0 0 ,export !MAIN 0,before,cleanup,1,a,a');
    T('a compile error', 'var a: Integer; begin x; end.', '#C:ecUnknownIdentifier@1:23');
    GPreCompile := LangPreEventAdded;
    T('a host''s function added', 'var q: Integer; begin q := 1; RI(q); end.', 'added procedure HostN,1');
    GPreCompile := LangPreEventsNo;
    T('an export refused', 'procedure P; begin end; begin end.', '#C:?');
    GPreCompile := LangPreRaiseOnVar;
    GUsesHook := LangUses;
    GLangSrc := 'uses UA; begin end.';
    P('an event raises in a unit', LangObserve, '#C:ecCustomError@1:35');
    GLangSrc := 'var VA: Integer; begin end.';
    P('an event raises in the text', LangObserve, '#X:Exception');
    P('an event raises in the text, nothing left', LangLeakProbe, '0');
    T('and the next is new', 'var VB: Integer; begin VB := 1; RI(VB); end.', '1');
  finally
    GLangEvents.Free;
    GLangEvents := nil;
  end;
end;

{ ---- an external class: the type kind no library of this one uses ------------------------------------------------------ }

type
  TLangExt = class(TPSExternalClass)
  public
    function SelfType: TPSType; override;
    function ClassFunc_Find(const Name: TbtString; var Index: Cardinal): Boolean; override;
    function ClassFunc_Call(Index: Cardinal; var ProcNo: Cardinal): Boolean; override;
    function Func_Find(const Name: TbtString; var Index: Cardinal): Boolean; override;
    function Func_Call(Index: Cardinal; var ProcNo: Cardinal): Boolean; override;
    function IsCompatibleWith(Cl: TPSExternalClass): Boolean; override;
    function SetNil(var ProcNo: Cardinal): Boolean; override;
    function CastToType(IntoType: TPSType; var ProcNo: Cardinal): Boolean; override;
    function CompareClass(OtherTypeNo: TPSType; var ProcNo: Cardinal): Boolean; override;
  end;

  TLangExtNone = class(TPSExternalClass)
  public
    function SelfType: TPSType; override;
  end;

function LangExtMake(aKlass: Longint): Longint;
begin
  Result := 1000;
end;

function LangExtMeth(aSelf: Longint; x: Longint): Longint;
begin
  Result := aSelf + x;
end;

procedure LangExtSetNil(var aSelf: Longint);
begin
  aSelf := 0;
end;

function LangExtCompare(a, b: Longint): Boolean;
begin
  Result := a = b;
end;

function LangExtCast(aSelf: Longint; aType: Cardinal): Longint;
begin
  Result := aSelf;
end;

var
  GLangSender: TPSPascalCompiler = nil;

function LangExtProc(const aName: TbtString): Cardinal;
begin
  Result := GLangSender.FindProc(aName);
end;

function TLangExt.SelfType: TPSType;
begin
  Result := SE.FindType('Longint');
end;

function TLangExt.ClassFunc_Find(const Name: TbtString; var Index: Cardinal): Boolean;
begin
  Index := 0;
  Result := (Name = 'MAKE') or (Name = 'NOCALL');
  if Name = 'NOCALL' then
    Index := 1;
end;

function TLangExt.ClassFunc_Call(Index: Cardinal; var ProcNo: Cardinal): Boolean;
begin
  Result := Index = 0;
  if Result then
    ProcNo := LangExtProc('LANGEXTMAKE');
end;

function TLangExt.Func_Find(const Name: TbtString; var Index: Cardinal): Boolean;
begin
  Index := 0;
  Result := (Name = 'METH') or (Name = 'NOCALL');
  if Name = 'NOCALL' then
    Index := 1;
end;

function TLangExt.Func_Call(Index: Cardinal; var ProcNo: Cardinal): Boolean;
begin
  Result := Index = 0;
  if Result then
    ProcNo := LangExtProc('LANGEXTMETH');
end;

function TLangExt.IsCompatibleWith(Cl: TPSExternalClass): Boolean;
begin
  Result := Cl = Self;
end;

function TLangExt.SetNil(var ProcNo: Cardinal): Boolean;
begin
  Result := True;
  ProcNo := LangExtProc('SCRIPTNIL');
  if ProcNo = InvalidVal then
    ProcNo := LangExtProc('LANGEXTSETNIL');
end;

function TLangExt.CastToType(IntoType: TPSType; var ProcNo: Cardinal): Boolean;
begin
  Result := True;
  ProcNo := LangExtProc('LANGEXTCAST');
end;

function TLangExt.CompareClass(OtherTypeNo: TPSType; var ProcNo: Cardinal): Boolean;
begin
  Result := True;
  ProcNo := LangExtProc('LANGEXTCOMPARE');
end;

function TLangExtNone.SelfType: TPSType;
begin
  Result := SE.FindType('Longint');
end;

procedure LangExtComp(Sender: TPSPascalCompiler);
var
  lType: TPSUndefinedClassType;
  lExt: TPSExternalClass;
begin
  GLangSender := Sender;
  LangComp(Sender);
  { a class's routines take the object or the class first, which their declarations leave out }
  Sender.AddDelphiFunction('function LangExtMake: Longint').ImportDecl := #1#0;
  Sender.AddDelphiFunction('function LangExtMeth(x: Longint): Longint').ImportDecl := #1#0#0;
  Sender.AddDelphiFunction('procedure LangExtSetNil(var aSelf: Longint)');
  Sender.AddDelphiFunction('function LangExtCompare(a, b: Longint): Boolean');
  Sender.AddDelphiFunction('function LangExtCast(aSelf: Longint; aType: Cardinal): Longint');
  lType := TPSUndefinedClassType(Sender.AddType('TExt', btExtClass));
  lExt := TLangExt.Create(Sender, lType);
  lType.ExtClass := lExt;
  Sender.AddToFreeList(lExt);
  lType := TPSUndefinedClassType(Sender.AddType('TExtNone', btExtClass));
  lExt := TLangExtNone.Create(Sender, lType);
  lType.ExtClass := lExt;
  Sender.AddToFreeList(lExt);
end;

procedure LangExtExecHook(Exec: TPSExec);
begin
  LangExec(Exec);
  Exec.RegisterDelphiFunction(@LangExtMake, 'LANGEXTMAKE', cdRegister);
  Exec.RegisterDelphiFunction(@LangExtMeth, 'LANGEXTMETH', cdRegister);
  Exec.RegisterDelphiFunction(@LangExtSetNil, 'LANGEXTSETNIL', cdRegister);
  Exec.RegisterDelphiFunction(@LangExtCompare, 'LANGEXTCOMPARE', cdRegister);
  Exec.RegisterDelphiFunction(@LangExtCast, 'LANGEXTCAST', cdRegister);
end;

procedure Sec_lang_extclass;
begin
  Section('lang_extclass', LangExtComp, LangExtExecHook);
  T('a variable', 'var e: TExt; begin e := nil; RI(1); end.', '1');
  T('nil through a script''s routine', 'var e: TExt; procedure ScriptNil(var x: TExt); begin RN(''nil''); end; begin e := nil; end.', 'nil');
  T('a method', 'var e: TExt; begin e := TExt.Make; RI(e.Meth(1)); end.', '1001');
  T('a method then a method', 'var e: TExt; begin e := TExt.Make; RI(e.Meth(1)); RI(e.Meth(2)); end.', '1001,1002');
  T('a class function', 'var e: TExt; begin e := TExt.Make; RI(1); end.', '1');
  T('a class function as a statement', 'begin TExt.Make; RI(1); end.', '1');
  T('a method as a statement', 'var e: TExt; begin e := TExt.Make; e.Meth(1); RI(1); end.', '1');
  T('a method of a parameter', 'procedure P(x: TExt); begin RI(x.Meth(1)); end; begin P(TExt.Make); end.', '1001');
  T('a method of a result', 'function F: TExt; begin Result := TExt.Make; end; begin RI(F.Meth(1)); end.', '1001');
  T('compare', 'var e, f: TExt; begin e := nil; f := nil; RB(e = f); RB(e <> f); end.', 'T,F');
  T('compare with nil', 'var e: TExt; begin e := nil; RB(e = nil); RB(nil = e); end.', '#C:ecTypeMismatch@1:40');
  T('cast', 'var e: TExt; begin e := TExt(e); RI(1); end.', '1');
  T('cast from a class', 'var o: TObject; e: TExt; begin e := TExt(o); end.', '#C:ecTypeMismatch@1:43');
  T('with', 'var e: TExt; begin e := nil; with e do RI(Meth(1)); end.', '#C:ecClassTypeExpected@1:37');
  T('unknown member', 'var e: TExt; begin e.Nothing; end.', '#C:ecUnknownIdentifier@1:22');
  T('member not callable', 'var e: TExt; begin e.NoCall; end.', '#C:ecUnknownIdentifier@1:28');
  T('no member', 'var e: TExt; begin e.; end.', '#C:ecIdentifierExpected@1:22');
  T('member is a number', 'var e: TExt; begin e.1; end.', '#C:ecIdentifierExpected@1:22');
  T('unknown class function', 'begin TExt.Nothing; end.', '#C:ecUnknownIdentifier@1:12');
  T('class function not callable', 'begin TExt.NoCall; end.', '#C:ecUnknownIdentifier@1:12');
  T('type alone', 'begin TExt; end.', '#C:ecPeriodExpected@1:11');
  T('type and something', 'begin TExt 1; end.', '#C:ecPeriodExpected@1:12');
  T('cast unclosed', 'var e: TExt; begin e := TExt(e; end.', '#C:ecCloseRoundExpected@1:31');
  T('cast of nothing', 'var e: TExt; begin e := TExt(); end.', '#C:ecSyntaxError@1:30');
  T('cast of a number', 'var e: TExt; begin e := TExt(1); end.', '#C:ecTypeMismatch@1:31');
  T('method with a wrong argument', 'var e: TExt; begin e.Meth(''a''); end.', '#C:ecTypeMismatch@1:31');
  T('none: nil', 'var e: TExtNone; begin e := nil; end.', '#C:ecTypeMismatch@1:32');
  T('none: compare', 'var e, f: TExtNone; begin RB(e = f); end.', '#C:ecTypeMismatch@1:36');
  T('none: member', 'var e: TExtNone; begin e.Nothing; end.', '#C:ecUnknownIdentifier@1:26');
  T('none: class function', 'begin TExtNone.Nothing; end.', '#C:ecUnknownIdentifier@1:16');
  T('none: cast', 'var e: TExtNone; f: TExt; begin e := TExtNone(f); end.', '#C:ecTypeMismatch@1:48');
end;

{ ---- the parser, on its own ---------------------------------------------------------------------------------------- }

function LangTokens(const Src: TbtString; aComments, aSpaces: Boolean): string;
var
  lParser: TPSPascalParser;
  lMini: TPSPascalParserStateData;
begin
  Result := '';
  lParser := TPSPascalParser.Create;
  try
    lParser.EnableComments := aComments;
    lParser.EnableWhitespaces := aSpaces;
    lParser.SetText(Src);
    while lParser.CurrTokenID <> CSTI_EOF do
    begin
      Result := Result + IntToStr(Ord(lParser.CurrTokenID)) + ':';
      if lParser.CurrTokenID = CSTIINT_WhiteSpace then
        Result := Result + IntToStr(Length(lParser.OriginalToken))
      else
        Result := Result + string(lParser.OriginalToken);
      Result := Result + '@' + IntToStr(lParser.Row) + ':' + IntToStr(lParser.Col) + ' ';
      lParser.Next;
    end;
    lParser.StateSave(lMini, pslMini);
  finally
    lParser.Free;
  end;
end;

procedure LangParserTokens;
begin
  RN(LangTokens('a {c} b', True, False));
  RN(LangTokens('a {c} b', False, False));
  RN(LangTokens('a b', False, True));
  RN(LangTokens('a  '#13#10'b', False, True));
  RN(LangTokens('a (*c*) // d'#10'b', True, True));
  RN(LangTokens('', True, True));
  RN(LangTokens(' ', True, True));
  RN(LangTokens('1 1.5 1e5 1E+5 1e-5 1.5e5 $1F #65 #$41 ''x''', False, False));
  RN(LangTokens('begin End BEGIN', False, False));
end;

procedure LangParserStates;
var
  lParser: TPSPascalParser;
  lFull, lMini: TPSPascalParserStateData;
begin
  lParser := TPSPascalParser.Create;
  try
    lParser.SetText('one two'#10'three four');
    RN(string(lParser.OriginalToken));
    lParser.StateSave(lFull, pslFull);
    lParser.Next;
    lParser.Next;
    RN(string(lParser.OriginalToken));
    RI(lParser.Row);
    lParser.StateRestore(lFull);
    RN(string(lParser.OriginalToken));
    RI(lParser.Row);
    RI(lParser.Col);
    lParser.Next;
    RN(string(lParser.OriginalToken));
    lParser.StateSave(lMini, pslMini);
    lParser.Next;
    RN(string(lParser.OriginalToken));
    lParser.StateRestore(lMini);
    lParser.Next;
    RN(string(lParser.OriginalToken));
  finally
    lParser.Free;
  end;
end;

procedure LangParserNoText;
var
  lParser: TPSPascalParser;
begin
  lParser := TPSPascalParser.Create;
  try
    lParser.Next;
    RB(lParser.CurrTokenID = CSTI_EOF);
    RI(lParser.CurrTokenPos);
    lParser.SetText('x');
    RB(lParser.CurrTokenID = CSTI_Identifier);
    lParser.Next;
    RB(lParser.CurrTokenID = CSTI_EOF);
    lParser.Next;
    RB(lParser.CurrTokenID = CSTI_EOF);
  finally
    lParser.Free;
  end;
end;

procedure LangParserErrorsSilent;
var
  lParser: TPSPascalParser;
begin
  { with nobody listening an error ends the text }
  lParser := TPSPascalParser.Create;
  try
    lParser.SetText('{');
    RB(lParser.CurrTokenID = CSTI_EOF);
    lParser.SetText('''a');
    RB(lParser.CurrTokenID = CSTI_EOF);
    lParser.SetText('#');
    RB(lParser.CurrTokenID = CSTI_EOF);
    lParser.SetText('!');
    RB(lParser.CurrTokenID = CSTI_EOF);
    lParser.SetText('(*');
    RB(lParser.CurrTokenID = CSTI_EOF);
  finally
    lParser.Free;
  end;
end;

procedure Sec_lang_parser;
begin
  Section('lang_parser');
  P('tokens', LangParserTokens,
    '3:a@1:1 1:{c}@1:3 3:b@1:7 ,3:a@1:1 3:b@1:7 ,3:a@1:1 2:1@1:2 3:b@1:3 ,3:a@1:1 2:4@1:2 3:b@2:1 ,3:a@1:1 2:1@1:2 1:(*c*)@1:3 2:1@1:8 1:// d@1:9 2:1@1:13 3:b@2:1 ,,2:1@1:1 ,' +
    '23:1@1:1 24:1.5@1:3 24:1e5@1:7 24:1E+5@1:11 24:1e-5@1:16 24:1.5e5@1:21 27:$1F@1:27 26:#65@1:31 26:#$41@1:35 25:''x''@1:40 ,33:begin@1:1 40:End@1:7 33:BEGIN@1:11 ');
  P('saved states', LangParserStates, 'one,three,2,one,1,1,two,three,three');
  P('no text', LangParserNoText, 'T,0,T,T,T');
  P('errors with nobody listening', LangParserErrorsSilent, 'T,T,T,T,T');
end;

{ ---- debug information: what the compiler writes when asked ---------------------------------------------------------- }

procedure LangDebugOutput;
var
  C: TPSPascalCompiler;
  lDebug: TbtString;
begin
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := LangReuseUses;
    RB(C.Compile('var g: Integer; procedure P(a: Integer); var b: Integer; begin b := a; g := b; end; function F: Integer; begin Result := 1; end; begin P(F); end.'));
    RB(C.GetDebugOutput(lDebug));
    RB(Pos(TbtString('Result'), lDebug) > 0);
    RB(Pos(TbtString('b'), lDebug) > 0);
  finally
    C.Free;
  end;
end;

procedure Sec_lang_misc;
begin
  Section('lang_misc');
  P('debug data', LangDebugOutput, 'T,T,T,T');
end;

{ ---- a Variant's members: COM on Windows, nothing elsewhere ------------------------------------------------------------ }

{$IFDEF MSWINDOWS}
{$IFNDEF FPC}
procedure LangComComp(Sender: TPSPascalCompiler);
begin
  LangComp(Sender);
  SIRegister_ComObj(Sender);
end;

procedure LangComExec(Exec: TPSExec);
begin
  CoInitialize(nil);
  LangExec(Exec);
  RIRegister_ComObj(Exec);
end;

procedure LangComTests;
begin
  Section('lang_com', LangComComp, LangComExec);
  T('a method and a property', 'var d: Variant; begin d := CreateOleObject(''Scripting.Dictionary''); d.Add(''a'', 1); RI(d.Count); end.', '1');
  T('a property with an index', 'var d: Variant; begin d := CreateOleObject(''Scripting.Dictionary''); d.Add(''a'', 1); RI(d.Item[''a'']); d.Item[''a''] := 5; RI(d.Item[''a'']); end.', '1,5');
  T('a default of a variant', 'var d: Variant; begin d := CreateOleObject(''Scripting.Dictionary''); d[''a''] := 5; RI(d[''a'']); end.', '#C:ecTypeMismatch@1:74');
  T('a method without parentheses', 'var d: Variant; begin d := CreateOleObject(''Scripting.Dictionary''); d.Add(''a'', 1); d.RemoveAll; RI(d.Count); end.', '0');
  T('a member fails', 'var d: Variant; begin d.Add(x); end.', '#C:ecUnknownIdentifier@1:29');
  T('a value fails', 'var d: Variant; begin d.Item := x; end.', '#C:ecUnknownIdentifier@1:33');
  T('a keyword as a member', 'var d: Variant; begin d := CreateOleObject(''Scripting.Dictionary''); d.type; end.', '#R:erException');
  T('through an interface', 'var i: IDispatch; d: Variant; begin i := CreateOleObject(''Scripting.Dictionary''); d := i; d.Add(''a'', 1); RI(d.Count); end.', '1');
  T('no such member', 'var d: Variant; begin d := CreateOleObject(''Scripting.Dictionary''); try d.Nothing; except RI(1); end; end.', '1');
end;
{$ENDIF}
{$ENDIF}

procedure Sec_lang_com;
begin
  {$IFDEF MSWINDOWS}
  {$IFNDEF FPC}
  LangComTests;
  {$ENDIF}
  {$ENDIF}
end;

{ ---- the type a host adds for a variable the compiler asks about by name --------------------------------------------- }

function LangNVGet(const Name: string): Variant;
begin
  Result := Length(Name);
end;

procedure LangNVSet(const Name: string; const Value: Variant);
begin
  RN(Name + '=' + string(Value));
end;

procedure LangNVComp(Sender: TPSPascalCompiler);
var
  lType: TPSType;
begin
  Sender.AddFunction('function NVGet(const Name: string): Variant').Name := '!NOTIFICATIONVARIANTGET';
  Sender.AddFunction('procedure NVSet(const Name: string; const Value: Variant)').Name := '!NOTIFICATIONVARIANTSET';
  lType := Sender.AddType('TNotifyVar', btNotificationVariant);
  Sender.AddUsedVariable('NV', lType);
end;

procedure LangNVExec(Exec: TPSExec);
begin
  Exec.RegisterDelphiFunction(@LangNVGet, '!NOTIFICATIONVARIANTGET', cdRegister);
  Exec.RegisterDelphiFunction(@LangNVSet, '!NOTIFICATIONVARIANTSET', cdRegister);
end;

procedure Sec_lang_notify;
begin
  Section('lang_notify', LangNVComp, LangNVExec);
  T('read', 'begin RI(NV); end.', '2');
  T('write', 'begin NV := 5; end.', 'NV=5');
  T('write fails', 'begin NV := x; end.', '#C:ecUnknownIdentifier@1:13');
  T('other names are plain', 'var v: Variant; begin v := 1; RI(v); end.', '1');
end;
