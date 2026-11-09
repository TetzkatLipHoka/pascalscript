{ uPSCompiler (f0c425e) and uPSUtils (d984b75) }

{ -- host declarations of the procedure checks ------------------------------ }

function H_Dup1(a: Integer): Integer; begin Result := a + 100; end;
function H_Dup2(a, b: Integer): Integer; begin Result := a + b; end;

{ f0c425e "AddDelphiFunction ran its duplicate check even with AllowDuplicateRegister on" }
procedure CH_Dup(C: TPSPascalCompiler);
begin
  C.AddDelphiFunction('function DupF(a: Integer): Integer');
  C.AddDelphiFunction('function DupF(a, b: Integer): Integer');
end;

procedure EH_Dup(E: TPSExec; I: TPSRuntimeClassImporter);
begin
  E.RegisterDelphiFunction(@H_Dup2, 'DUPF', cdRegister);
end;

{ f0c425e "A constant expression ... took the LAST registered constant" }
procedure CH_ConstTwice(C: TPSPascalCompiler);
begin
  C.AddConstantN('KDUP', 'Integer').SetInt(1);
  C.AddConstantN('KDUP', 'Integer').SetInt(2);
end;

{ f0c425e "The compiler declares IUnknown and IInterface as two separate script interfaces" }
procedure CH_Intf(C: TPSPascalCompiler);
const
  G: TGUID = '{5B2D3E6A-6C7E-4F1A-9B57-0C4E71C7A001}';
  G2: TGUID = '{5B2D3E6A-6C7E-4F1A-9B57-0C4E71C7A002}';
begin
  C.AddInterface(C.FindInterface('IInterface'), G, 'IFromIntf');
  C.AddInterface(C.FindInterface('IUnknown'), G2, 'IFromUnk');
end;

{ f0c425e "A native routine's var open array parameter ... refused every script array" }
procedure H_VarOpen(var a: array of Integer);
begin
  a[High(a)] := Length(a) * 10;
end;

procedure CH_VarOpen(C: TPSPascalCompiler);
begin
  C.AddDelphiFunction('procedure VarOpen(var a: array of Integer)');
end;

procedure EH_VarOpen(E: TPSExec; I: TPSRuntimeClassImporter);
begin
  E.RegisterDelphiFunction(@H_VarOpen, 'VAROPEN', cdRegister);
end;

{ f0c425e "A native routine's open array of a class ... was declared to scripts as an open array of TObject" }
function H_SumObjs(const a: array of TStringList): Integer;
var
  i: Integer;
begin
  Result := 0;
  for i := 0 to High(a) do
    if a[i] <> nil then Inc(Result, a[i].Count);
end;

procedure CH_SumObjs(C: TPSPascalCompiler);
begin
  C.AddDelphiFunction('function SumObjs(const a: array of TStringList): Integer');
end;

procedure EH_SumObjs(E: TPSExec; I: TPSRuntimeClassImporter);
begin
  E.RegisterDelphiFunction(@H_SumObjs, 'SUMOBJS', cdRegister);
end;

{ f0c425e "A constant of a record or class type ... failed WITHOUT A MESSAGE" }
procedure CH_ObjConst(C: TPSPascalCompiler);
begin
  C.AddConstantN('KOBJ', 'TObject');
end;

{ f0c425e "`+`, `-` and `*` of two set constants wrote into the text the left constant shares" }
procedure CH_SetConst(C: TPSPascalCompiler);
var
  V1, V2: Byte;
begin
  C.AddTypeS('TEnE', '(ese1, ese2, ese3)');
  C.AddTypeS('TSetE', 'set of TEnE');
  V1 := 1;
  V2 := 6;
  C.AddConstantN('KSET', 'TSetE').SetSet(V1);
  C.AddConstantN('KSET2', 'TSetE').SetSet(V2);
end;

{ f0c425e "A host constant referring to a type nothing else used" }
procedure CH_UnusedConstType(C: TPSPascalCompiler);
begin
  C.AddTypeS('TUnusedEn', '(ue1, ue2)');
  C.AddConstantN('KUNUSED', 'TUnusedEn').SetUInt(1);
end;

{ f0c425e "A message a unit finder ..." family: the compiler is reusable after a raising OnUses }
function OnUsesSystemRaises(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  raise Exception.Create('import exploded');
end;

function OnUsesRaises(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
    Result := OnUsesHost(Sender, Name)
  else
    raise Exception.Create('finder exploded');
end;

procedure ChkReuseAfterException;
var
  C: TPSPascalCompiler;
begin
  { f0c425e "An exception out of a compilation left the compiler nested, so every later compilation on it failed" }
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUsesRaises;
    try
      C.Compile('uses Nope; begin end.');
    except
    end;
    if not C.Compile('var i: Integer; begin i := 1; end.') then
      SkipBug('second compile refused: ' + Esc(FirstMsg(C)))
    else
    begin
      if C.Compile('uses Nope; begin end.') then
        SkipBug('uses Nope compiled')
      else
        Want(Pos(TbtString('Cross-Reference'), C.Msg[0].MessageToString) = 0, Esc(FirstMsg(C)));
    end;
  finally
    C.Free;
  end;
end;

procedure ChkRaisingSystemImport;
var
  C: TPSPascalCompiler;
begin
  { f0c425e "A failing System import left the module 'System' for every later compilation's messages" }
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUsesSystemRaises;
    try
      C.Compile('begin end.');
    except
    end;
    C.OnUses := OnUsesHost;
    if C.Compile('begin undefinedname; end.') then
      SkipBug('undefined name compiled')
    else
      Want((C.MsgCount > 0) and (C.Msg[0].ModuleName = ''),
        'module of the message is "' + string(C.Msg[0].ModuleName) + '"');
  finally
    C.Free;
  end;
end;

{ f0c425e "An `external` declaration the host's handler refused was reported twice" }
function ExtRefuses(Sender: TPSPascalCompiler; Decl: TPSParametersDecl;
  const OriginalName, FExternal: TbtString): TPSRegProc;
begin
  Sender.MakeError('', ecCustomError, 'host says no');
  Result := nil;
end;

procedure ChkExternalOnce;
var
  C: TPSPascalCompiler;
begin
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUsesHost;
    C.OnExternalProc := ExtRefuses;
    if C.Compile('function F: Integer; external ''x''; begin end.') then
      SkipBug('compiled')
    else
      Want(C.MsgCount = 1, Format('%d messages, last "%s"', [C.MsgCount,
        Esc(string(C.Msg[C.MsgCount - 1].MessageToString))]));
  finally
    C.Free;
  end;
end;

{ -- script units: only with PS_USESSUPPORT, which NexusDB builds with -------- }

var
  GUnitText: TbtString;
  GSystemImports: Integer;

function OnUsesUnit(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
  begin
    Inc(GSystemImports);
    Result := OnUsesHost(Sender, Name);
  end
  else if Name = 'U1' then
    Result := Sender.Compile(GUnitText)
  else
    Result := False;
end;

procedure WithUnit(const UnitText, Main: string; var C: TPSPascalCompiler; var Compiled: Boolean);
begin
  GUnitText := TbtString(Q(UnitText));
  C := TPSPascalCompiler.Create;
  C.OnUses := OnUsesUnit;
  C.AllowUnit := True;
  Compiled := C.Compile(TbtString(Q(Main)));
end;

procedure ChkUnitNoHeader;
{$IFDEF PS_USESSUPPORT}
var
  C: TPSPascalCompiler;
  Done: Boolean;
  Data: TPSData;
  I: TPSRuntimeClassImporter;
  E: TPSExec;
{$ENDIF}
begin
  { f0c425e "A unit's text without a unit header took the kind of the file that used it, and from the program its block was added to the program's block, after whose return the program's own block never ran" }
  {$IFDEF PS_USESSUPPORT}
  WithUnit('procedure UP; begin RI(1); end; begin RI(2); end.', 'uses U1; begin RI(3); end.', C, Done);
  try
    if not Done then
    begin
      Ok; { refusing such a unit is an answer too: nothing is lost silently }
      Exit;
    end;
    C.GetOutput(Data);
  finally
    C.Free;
  end;
  I := TPSRuntimeClassImporter.Create;
  E := TPSExec.Create;
  GExec := E;
  RegHostRT(E, I);
  RegisterClassLibraryRuntime(E, I);
  if not E.LoadData(Data) then
    SkipBug('load refused')
  else
  begin
    E.RunScript;
    Want(Pos('3', GOut) > 0, 'the program''s block did not run, output "' + GOut + '"');
  end;
  E.Free;
  {$ELSE}
  NotHere('needs PS_USESSUPPORT');
  {$ENDIF}
end;

procedure ChkUnitLexicalError;
{$IFDEF PS_USESSUPPORT}
var
  C: TPSPascalCompiler;
  Done: Boolean;
{$ENDIF}
begin
  { f0c425e "A unit's parser reported no lexical error, which ended its text instead" }
  {$IFDEF PS_USESSUPPORT}
  WithUnit('unit U1; interface implementation { open', 'uses U1; begin end.', C, Done);
  try
    if Done then
      SkipBug('compiled')
    else
      Want(Pos(TbtString('omment'), C.Msg[0].MessageToString) > 0, Esc(FirstMsg(C)));
  finally
    C.Free;
  end;
  {$ELSE}
  NotHere('needs PS_USESSUPPORT');
  {$ENDIF}
end;

procedure ChkUnitForward;
{$IFDEF PS_USESSUPPORT}
var
  C: TPSPascalCompiler;
  Done: Boolean;
{$ENDIF}
begin
  { f0c425e "An unsatisfied forward declaration in a unit was reported at its place in the unit but named the main script" }
  {$IFDEF PS_USESSUPPORT}
  WithUnit('unit U1; interface procedure UF; implementation end.', 'uses U1; begin end.', C, Done);
  try
    if Done then
      SkipBug('compiled')
    else
      Want(UpperCase(string(C.Msg[0].ModuleName)) = 'U1', 'module "' + Esc(string(C.Msg[0].ModuleName)) + '": ' + Esc(FirstMsg(C)));
  finally
    C.Free;
  end;
  {$ELSE}
  NotHere('needs PS_USESSUPPORT');
  {$ENDIF}
end;

procedure ChkUsesSystemOnce;
var
  C: TPSPascalCompiler;
begin
  { f0c425e "An explicit `uses System` did not find the System entry (mixed case against the parser's upper case) and ran the host's imports again" }
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUsesUnit;
    C.Compile('uses System; begin end.');
    Want(GSystemImports = 1, 'host imports ran ' + IntToStr(GSystemImports) + ' times');
  finally
    C.Free;
  end;
end;

procedure ChkRealUnmasked;
var
  Data: TPSData;
  Err: string;
begin
  SetExceptionMask([]);
  Want(CompileSrc('var d: Double; begin d := 1e5000; end.', Data, Err) <> 3, Esc(Err));
end;

procedure ChkMXCSR;
{$IFDEF WIN64}
var
  Before: Cardinal;
  Data: TPSData;
  Err: string;
{$ENDIF}
begin
  { f0c425e "A real literal read on Win64 left the RTL's DefaultMXCSR with every exception masked" }
  {$IFDEF WIN64}
  Before := DefaultMXCSR;
  CompileSrc('var d: Double; begin d := 1.5; end.', Data, Err);
  Want(DefaultMXCSR = Before, Format('DefaultMXCSR %x -> %x', [Before, DefaultMXCSR]));
  {$ELSE}
  NotHere('Win64 only');
  {$ENDIF}
end;

function OnUsesAddTypeSTwice(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := True;
  Sender.AllowDuplicateRegister := False;
  Sender.AddTypeS('TTwice', 'Integer');
  try
    Sender.AddTypeS('TTwice', 'Integer');
  except
  end;
end;

procedure DoAddTypeSTwice;
var
  C: TPSPascalCompiler;
begin
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUsesAddTypeSTwice;
    C.Compile('begin end.');
  finally
    C.Free;
  end;
end;

procedure ChkAddTypeSLeak;
begin
  { f0c425e "AddTypeS leaked its parser when it refused a name declared already" }
  WantNoLeak(DoAddTypeSTwice);
end;

procedure DoRefusedWithIndex;
var
  Data: TPSData;
  Err: string;
begin
  CompileSrc(Q('var a: array of Integer; function Id(x: Integer): Integer; begin Result := x; end; ' +
    'begin a[Id(0)] := -Id("bad"); end.'), Data, Err);
end;

procedure ChkRefusedLeak;
begin
  { f0c425e "An expression that failed to compile into a destination whose index is computed" }
  WantNoLeak(DoRefusedWithIndex);
end;

procedure DoWithTwoComputed;
var
  Data: TPSData;
  Err: string;
begin
  CompileSrc(Q('type TS = record X: Integer; end; TU = record Y: Integer; end; TA = record S: TS; end; TB = record U: TU; end; ' +
    'var a: array of TA; b: array of TB; i: Integer; ' +
    'begin SetLength(a, 1); SetLength(b, 1); with a[i].S, b[i].U do begin X := 1; Y := 2; end; end.'), Data, Err);
end;

procedure ChkWithLeak;
begin
  { f0c425e "A with statement released its subjects' preparations at its end -- only the LAST subject's" }
  WantNoLeak(DoWithTwoComputed);
end;

type
  {$M+}
  TPubThing = class(TObject)
  private
    FV: Integer;
  published
    property V: Integer read FV write FV;
  end;
  {$M-}

function OnUsesAddClass(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
var
  Idx: TPSDelphiClassItem;
begin
  Result := OnUsesHost(Sender, Name);
  Sender.AddClassN(Sender.FindClass('TObject'), 'TPubThing');
  with Sender.AddClass(Sender.FindClass('TObject'), TPubThing) do
    RegisterPublishedProperties;
  if Sender.FindClass('TPubThing') = nil then
    SkipBug('class not found')
  else if Sender.FindClass('TPubThing').Property_Find('V', Idx) then
    Ok
  else
    SkipBug('published property V not declared');
end;

procedure ChkAddClassCompletes;
var
  C: TPSPascalCompiler;
begin
  { f0c425e "AddClass completes a class declared ahead, as AddClassN does, and the class it returns knows its native class" }
  C := TPSPascalCompiler.Create;
  try
    GHosts := [hClasses];
    C.OnUses := OnUsesAddClass;
    C.Compile('begin end.');
  finally
    C.Free;
  end;
end;

function OnUsesAddClassDup(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
var
  Raised: Boolean;
begin
  Result := OnUsesHost(Sender, Name);
  Sender.AllowDuplicateRegister := False;
  Sender.AddClass(nil, TPubThing);
  Raised := False;
  try
    Sender.AddClassN(nil, 'TPubThing');
  except
    Raised := True;
  end;
  Want(Raised, 'second registration accepted');
end;

procedure ChkAddClassNDuplicate;
var
  C: TPSPascalCompiler;
begin
  { f0c425e "With AllowDuplicateRegister False, AddClassN refuses a class AddClass registered with no ancestor" }
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUsesAddClassDup;
    C.Compile('begin end.');
  finally
    C.Free;
  end;
end;

procedure ChkAddFunctionOutside;
var
  C: TPSPascalCompiler;
  Rp: TPSRegProc;
begin
  { f0c425e "AddDelphiFunction outside a compilation refuses" }
  C := TPSPascalCompiler.Create;
  try
    Rp := nil;
    try
      Rp := C.AddDelphiFunction('procedure LateOne');
    except
      on E: EAccessViolation do raise;
      on E: Exception do ;
    end;
    Want(Rp = nil, 'accepted outside a compilation');
  finally
    C.Free;
  end;
end;

{ -- uPSUtils -------------------------------------------------------------- }

procedure ChkCommentAtEnd;
var
  C: TPSPascalCompiler;
begin
  { d984b75 "A comment the text ends inside was reported on the row the text ends on, at a negative column" }
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUsesHost;
    if C.Compile('begin'#13#10'  { open'#13#10'  more') then
      SkipBug('compiled')
    else
      Want((C.MsgCount > 0) and (C.Msg[0].Col < 1000), Esc(string(C.Msg[0].MessageToString)));
  finally
    C.Free;
  end;
end;

procedure ChkCommentTokenPos;
var
  Pr: TPSPascalParser;
begin
  { d984b75 "With EnableComments or EnableWhitespaces, the compiler's parser reported a comment or white space spanning rows at its last row and a negative column" }
  Pr := TPSPascalParser.Create;
  try
    Pr.EnableComments := True;
    Pr.SetText('a { one'#13#10'two } b');
    Pr.Next;
    Want((Pr.Row = 1) and (Pr.Col = 3), Format('comment token at row %d col %d', [Pr.Row, Pr.Col]));
  finally
    Pr.Free;
  end;
end;

procedure ChkUsesDiamonds;
const
  LEVELS = 40;
var
  L: TPSUnitList;
  U: TPSUnit;
  i: Integer;
begin
  { d984b75 "The search of the units a unit uses walked every route ..., twice as long with each level of sharing" }
  L := TPSUnitList.Create;
  try
    for i := LEVELS downto 0 do
    begin
      U := L.GetUnit(TbtString('A' + IntToStr(i)));
      if i < LEVELS then
      begin
        U.AddUses(TbtString('A' + IntToStr(i + 1)));
        U.AddUses(TbtString('B' + IntToStr(i + 1)));
      end;
      U := L.GetUnit(TbtString('B' + IntToStr(i)));
      if i < LEVELS then
      begin
        U.AddUses(TbtString('A' + IntToStr(i + 1)));
        U.AddUses(TbtString('B' + IntToStr(i + 1)));
      end;
    end;
    Want(not L.GetUnit('A0').HasUses('NEVERTHERE'), 'found a unit nobody declares');
  finally
    L.Free;
  end;
end;

{ -- table ----------------------------------------------------------------- }

procedure TableCompiler;
begin
  Area('C', 'f0c425e');
  // "AddDelphiFunction ran its duplicate check ... a twice-declared name resolves to its last declaration"
  RH('twice-declared host routine resolves to the last declaration', 'begin RI(DupF(1, 2)); end.', '3', CH_Dup, EH_Dup);
  // "so "a := Chr(w)" with w: Word and a: AnsiString stops with Type Mismatch"
  R('Chr(Word) into an AnsiString', 'var w: Word; a: AnsiString; begin w := 65; a := Chr(w); RS(a); end.', 'A');
  // "A constant expression ... took the LAST registered constant of a name while an ordinary expression takes the FIRST"
  // both read one now, the later one: as a later unit's in Delphi, and as a host routine registered twice
  RH('const expression and plain expression read one constant', 'const C = KDUP; begin RI(C); RI(KDUP); end.', '2,2', CH_ConstTwice, nil);
  // "The compiler declares IUnknown and IInterface as two separate script interfaces"
  RH('IUnknown takes an IInterface descendant', 'var f: IFromIntf; u: IUnknown; begin u := f; RI(1); end.', '1', CH_Intf, nil);
  RH('IInterface takes an IUnknown descendant', 'var f: IFromUnk; u: IInterface; begin u := f; RI(1); end.', '1', CH_Intf, nil);
  // "A var or out parameter takes a variable of its own type only, by object identity"
  R('var IInterface takes an IUnknown variable', 'procedure P(var x: IInterface); begin end; var u: IUnknown; begin P(u); RI(1); end.', '1');
  R('var string takes a UnicodeString variable', 'procedure P(var s: string); begin s := "x"; end; var u: UnicodeString; begin P(u); RS(u); end.', 'x');
  R('var dynamic array takes an alias of it', 'type TA1 = array of Integer; TA2 = array of Integer; procedure P(var a: TA1); begin SetLength(a, 1); end; var x: TA2; begin P(x); RI(Length(x)); end.', '1');
  // "A routine fits a procedural type only when each parameter and the result are of the identical type"
  R('routine taking IUnknown fits procedural type taking IInterface', 'type TP = procedure(x: IInterface); procedure Q(x: IUnknown); begin end; var p: TP; begin p := @Q; RI(1); end.', '1');
  R('routine taking UnicodeString fits procedural type taking string', 'type TP = procedure(const x: string); procedure Q(const x: UnicodeString); begin RS(x); end; var p: TP; begin p := @Q; p("y"); end.', 'y');
  // "A native routine's var open array parameter ... refused every script array" + "The call passed a var open array parameter through a pointer to a copy"
  RH('var open array of a native routine', 'var a: array of Integer; begin SetLength(a, 2); VarOpen(a); RI(a[1]); end.', '20', CH_VarOpen, EH_VarOpen);
  // "Assigned refused a procedural or event variable and a dynamic array"
  R('Assigned of a procedural variable and a dynamic array', 'type TP = procedure; var p: TP; a: array of Integer; begin RB(Assigned(p)); RB(Assigned(a)); end.', 'False,False');
  // ""and" binds tighter than "or", so the UnicodeString alternative stood alone"
  X('Integer := UnicodeString refused', 'var i: Integer; s: UnicodeString; begin i := s; end.');
  X('array element := UnicodeString refused', 'var a: array of Integer; s: UnicodeString; begin SetLength(a, 1); a[0] := s; end.');
  // "A set constructor element of no type (`[nil]`) was dereferenced"
  X('[nil] as a set: no AV in Compile', 'var s: set of Byte; begin s := [nil]; end.');
  // "An index of no type (`a[nil]`, `s[nil]`) was dereferenced"
  X('a[nil]: no AV in Compile', 'var a: array of Integer; begin a[nil] := 1; end.');
  X('s[nil]: no AV in Compile', 'var s: string; c: Char; begin c := s[nil]; end.');
  // "`s[1] := nil` dereferenced a value of no type"
  X('s[1] := nil: no AV in Compile', 'var s: string; begin s[1] := nil; end.');
  // "`Pos(nil, 'x')` dereferenced a value of no type"
  X('Pos(nil, s): no AV in Compile', 'begin RI(Pos(nil, "x")); end.');
  // "`Length(nil)`, `Low(nil)`, `High(nil)`, `Include(s, nil)` dereferenced a parameter type of no type"
  X('Length(nil): no AV in Compile', 'begin RI(Length(nil)); end.');
  X('Low(nil): no AV in Compile', 'begin RI(Low(nil)); end.');
  X('High(nil): no AV in Compile', 'begin RI(High(nil)); end.');
  X('Include(s, nil): no AV in Compile', 'var s: set of Byte; begin Include(s, nil); end.');
  // "A cast written into a destination of another type was compiled as an assignment of its operand"
  R('i := Byte(x) truncates', 'var x, i: Integer; begin x := 300; i := Byte(x); RI(i); end.', '44');
  R('RI(Byte(x)) truncates', 'var x: Integer; begin x := 300; RI(Byte(x)); end.', '44');
  R('Result := Byte(a) truncates', 'function F(a: Integer): Integer; begin Result := Byte(a); end; begin RI(F(300)); end.', '44');
  R('i6 := Integer(c) reads the sign', 'var c: Cardinal; g: Int64; begin c := $FFFFFFFF; g := Integer(c); R6(g); end.', '-1');
  R('v := Integer(w) of an empty Variant is 0', 'var w, v: Variant; begin v := Integer(w); RV(v); end.', '0');
  R('d := Single(x) goes through Single', 'var x, d: Double; begin x := 0.1; d := Single(x); RB(d = 0.1); end.', 'False');
  // "`High(e)` of a variable of a two-member enumeration gave 255"
  R('High of a two-member enumeration variable', 'type TE = (e1, e2); var e: TE; begin RI(High(e)); end.', '1');
  // "Comparisons of constants still read the right operand in the left one's width and sign"
  R('folded Byte(0) < Integer(-1)', 'begin RB(Byte(0) < Integer(-1)); RB(Cardinal($FFFFFFFF) = Integer(-1)); end.', 'False,False');
  // "Ord was typed as an unsigned UInt64"
  R('Ord(a) - Ord(b) can be negative', 'var c1, c2: Char; begin c1 := "a"; c2 := "b"; RB(Ord(c1) - Ord(c2) < 0); end.', 'True');
  // "A routine returning the type of its string argument ... typed its result as a Char when given a Char"
  R('Copy(c, 2, 1) of a Char is empty', 'var c: Char; s: string; begin c := "x"; s := Copy(c, 2, 1); RI(Length(s)); end.', '0');
  // "A comparison of an AnsiString or Char constant with a wide one read the wide one through the ANSI code page"
  R('folded "A" = #$0100', 'begin RB("A" = #$0100); RB("A" < #$0100); end.', 'False,True');
  // "And two Currency constants went through Extended, a Double on Win64"
  R('Currency constants keep their decimals', 'var c: Currency; begin c := Currency(900000000000000) + Currency(0.0001); RC(c); end.', '900000000000000.0001');
  // "The sum of a Char or AnsiString constant and a wide one was an AnsiString"
  R('folded "A" + #$0100', 'var s: string; begin s := "A" + #$0100; RS(s); end.', 'A<0100>');
  // "A 32-bit constant divided by a 64-bit one read the divisor in 32 bits" + "`mod` as `div`"
  R('folded Integer div/mod Int64', 'begin R6(Integer(10) div Int64(4294967297)); R6(Integer(10) mod Int64(4294967297)); end.', '0,10');
  // "A Byte, ShortInt, Word or SmallInt constant div by a 64-bit one read the divisor in 32 bits"
  R('folded Byte div/mod Int64', 'begin R6(Byte(10) div Int64(4294967297)); R6(Byte(10) mod Int64(4294967297)); end.', '0,10');
  // "A constant div of a dividend and a divisor of different signedness" + "A constant mod ..."
  R('folded mixed signedness div/mod', 'begin RI(Byte(10) mod Integer(-3)); R6(Integer(10) div Cardinal(4294967295)); end.', '1,0');
  // "A negated unsigned constant kept its width"
  R('folded -Byte(1), -Cardinal(1)', 'var i: Integer; g: Int64; begin i := -Byte(1); RI(i); g := -Cardinal(1); R6(g); end.', '-1,-1');
  // "A constant declaration, as the previous entry -- `const K1 = $FFFFFFFF; K2 = -K1;` gave K2 = 1"
  R('const K2 = -K1 of an unsigned K1', 'const K1 = $FFFFFFFF; K2 = -K1; begin R6(K2); end.', '-4294967295');
  // "`not` of a Boolean constant inverted its lowest bit"
  R('folded not ByteBool(2), not WordBool(256)', 'begin RB(not ByteBool(2)); RB(not WordBool(256)); end.', 'False,False');
  // "A constant cast to an enumeration kept 32 bits"
  R('Ord(TEn(256)) of a two-member enumeration', 'type TE = (e1, e2); begin RI(Ord(TE(256))); end.', '0');
  // "An integer not written into a destination of another type was computed in that destination"
  R('i := not b of a Byte', 'var b: Byte; i: Integer; begin b := 0; i := not b; RI(i); end.', '255');
  R('g := not c of a Cardinal', 'var c: Cardinal; g: Int64; begin c := 0; g := not c; R6(g); end.', '4294967295');
  // "A WideChar argument of Copy, the padding routines ... went through their AnsiString arm"
  R('Copy(wc, 1, 1) keeps U+0100', 'var wc: WideChar; s: string; begin wc := #$0100; s := Copy(wc, 1, 1); RS(s); end.', '<0100>');
  // "A call of such a routine stayed typed AnyString, an AnsiString, until its code was written"
  R('Copy(us) as an operand stays wide', 'var us, t: string; begin us := #$0100; RB(Copy(us, 1, 1) = us); t := Copy(Copy(us, 1, 1), 1, 1); RS(t); end.', 'True,<0100>');
  // "An index expression of a 64-bit type was narrowed to a Cardinal before the bounds check"
  R('a[i6 + 0] out of range does not write a[0]', 'var a: array of Integer; i6: Int64; begin SetLength(a, 1); i6 := 4294967296; try a[i6 + 0] := 7; except end; RI(a[0]); end.', '0');
  // "StringOfChar and Replicate declared their character as the script's one-byte Char"
  R('StringOfChar(wc, 2) keeps U+0100', 'var wc: WideChar; s: string; begin wc := #$0100; s := StringOfChar(wc, 2); RS(s); end.', '<0100><0100>');
  // "A negated unsigned variable kept its type"
  R('(-b) < 0 and (-c) < 0', 'var b: Byte; c: Cardinal; begin b := 1; c := 1; RB((-b) < 0); RB((-c) < 0); end.', 'True,True');
  // "A constant index was read in 32 bits"
  R('ar[Int64(4294967296)] does not write ar[0]', 'var a: array of Integer; begin SetLength(a, 1); try a[Int64(4294967296)] := 7; except end; RI(a[0]); end.', '0');
  // "A static array's index went through a 32-bit subtraction of its start"
  R('sa[i6] does not write sa[0]', 'var sa: array[0..1] of Integer; i6: Int64; begin i6 := 4294967296; try sa[i6] := 7; except end; RI(sa[0]); end.', '0');
  // "A negated ShortInt or SmallInt constant kept its width"
  R('folded -ShortInt(-128)', 'var i: Integer; begin i := -ShortInt(-128); RI(i); end.', '128');
  // "A Currency constant with an integer one went through GetReal, a Double on Win64"
  R('Currency constant + integer constant', 'var c: Currency; begin c := Currency(400000000000000) + Currency(0.0001) + 1; RC(c); end.', '400000000000001.0001');
  // "Round and Trunc were declared LongInt"
  R('Round and Trunc past 32 bits', 'var g: Int64; begin g := Round(5000000000.4); R6(g); g := Trunc(5000000000.4); R6(g); end.', '5000000000,5000000000');
  // "High of a UInt64 variable was typed Int64"
  R('High(u) > 0 for a UInt64', 'var u: UInt64; begin RB(High(u) > 0); end.', 'True');
  // "Low of a UInt64 variable was typed Int64"
  R('Low(u) - u wraps for a UInt64', 'var u: UInt64; begin u := 1; RB((Low(u) - u) > 0); end.', 'True');
  // "A for loop compared its counter with the end expression on every iteration"
  R('for end value computed once (variable)', 'var i, n, cnt: Integer; begin n := 3; for i := 1 to n do begin n := 5; cnt := cnt + 1; end; RI(cnt); end.', '3');
  R('for end value computed once (function)', 'var calls, i: Integer; function F: Integer; begin calls := calls + 1; Result := 2; end; begin for i := 1 to F do calls := calls + 0; RI(calls); end.', '1');
  // "Break and Continue inside try / finally, try / except or an except handler ran the finally and then went on"
  R('Break inside try/finally leaves the loop', 'var i, body, fin: Integer; begin for i := 1 to 3 do try if i = 2 then Break; body := body + 1; finally fin := fin + 1; end; RI(body); RI(fin); end.', '1,2');
  R('Continue inside try/finally', 'var i, body, fin: Integer; begin for i := 1 to 3 do try if i = 2 then Continue; body := body + 1; finally fin := fin + 1; end; RI(body); RI(fin); end.', '2,3');
  R('Break inside an except handler leaves the loop', 'var i, n: Integer; begin for i := 1 to 3 do try n := n + 1; RaiseException(erCustomError, "x"); except Break; end; RI(n); end.', '1');
  // "Break and Continue popped one value per with statement, and a case statement turned their jump into one popping two"
  R('Break out of with r1, r2 leaves the stack right',
    'type TA = record X: Integer; end; TB = record Y: Integer; end; ' +
    'procedure P; var a: TA; b: TB; L, i: Integer; begin L := 7; for i := 1 to 2 do with a, b do begin X := 1; Y := 2; Break; end; RI(L); end; begin P; end.', '7');
  R('Break out of a case within a case leaves the stack right',
    'procedure P; var L, i, k: Integer; begin L := 7; k := 1; for i := 1 to 2 do case k of 1: case k of 1: Break; end; end; RI(L); end; begin P; end.', '7');
  // "A bound reading a field of a function's record result leaves its value on the stack"
  R('for i := First.N to n',
    'type TR = record N: Integer; end; function First: TR; begin Result.N := 1; end; var i, n, c: Integer; begin n := 2; for i := First.N to n do c := c + 1; RI(c); end.', '2');
  R('for i := 1 to F.N',
    'type TR = record N: Integer; end; function F: TR; begin Result.N := 3; end; var i, c: Integer; begin for i := 1 to F.N do c := c + 1; RI(c); end.', '3');
  // "A for loop computed its end before its start, where Delphi computes the start first"
  R('for computes start before end',
    'var log: string; i: Integer; function A: Integer; begin log := log + "a"; Result := 1; end; function B: Integer; begin log := log + "b"; Result := 1; end; ' +
    'begin for i := A to B do log := log + ""; RS(log); end.', 'ab');
  // "A non-constant start was computed after the end was parsed"
  R('for i := StartAt to EndAt.N order',
    'type TR = record N: Integer; end; var log: string; i: Integer; function StartAt: Integer; begin log := log + "s"; Result := 1; end; ' +
    'function EndAt: TR; begin log := log + "e"; Result.N := 1; end; begin for i := StartAt to EndAt.N do log := log + ""; RS(log); end.', 'se');
  // "A while condition reading a field of a function's record result (`while F.N < 2`) materialized the field before the loop's start"
  R('while F.N < 3 re-reads the call',
    'type TR = record N: Integer; end; var pass, c: Integer; function F: TR; begin pass := pass + 1; Result.N := pass; end; begin while F.N < 3 do c := c + 1; RI(c); end.', '2');
  // "`repeat... Until F.Done` ... went with Continue past the code computing the field"
  R('repeat until F.Done with Continue',
    'type TR = record Done: Boolean; end; var n, c: Integer; function F: TR; begin n := n + 1; Result.Done := n >= 3; end; ' +
    'begin repeat c := c + 1; if c = 1 then Continue; until F.Done; RI(c); end.', '3');
  // "`case F.N of` ... the compiler lost the temporary and stopped with an access violation"
  R('case F.N of', 'type TR = record N: Integer; end; function F: TR; begin Result.N := 2; end; begin case F.N of 1: RI(1); 2: RI(2); end; end.', '2');
  // "Two ByteBool, WordBool or LongBool values were combined and compared as integers"
  R('WordBool and/=/xor by truth', 'var a, b: WordBool; begin a := WordBool(256); b := WordBool(1); RB(a and b); RB(a = b); RB(a xor b); end.', 'True,True,False');
  // "A ByteBool, WordBool or LongBool value went into a Boolean ... by its low byte"
  R('if wb, Boolean := LongBool(-1)', 'var wb: WordBool; lb: LongBool; x: Boolean; begin wb := WordBool(256); if wb then RI(1) else RI(0); lb := LongBool(-1); x := lb; RI(Ord(x)); end.', '1,1');
  // "It left every constant operand to the integer operation"
  R('wb and/xor a constant', 'var wb: WordBool; begin wb := WordBool(256); RB(wb and WordBool(1)); RB(wb xor WordBool(1)); end.', 'True,False');
  // "A cast `Boolean(wb)` is typed Boolean, so the assignment's truth test did not see it"
  R('x := Boolean(wb)', 'var wb: WordBool; x: Boolean; begin wb := WordBool(256); x := Boolean(wb); RI(Ord(x)); end.', '1');
  // "It left every operation with a False constant to the integer operation"
  R('wb or WordBool(0) is a Boolean', 'var wb: WordBool; begin wb := WordBool(256); RI(Ord(wb or WordBool(0))); end.', '1');
  // "`WordBool(256) and WordBool(1)` folded to False"
  R('folded WordBool(256) and WordBool(1)', 'begin RB(WordBool(256) and WordBool(1)); end.', 'True');
  // "It went through a temporary only when the destination's base type differed"
  R('w2 := Boolean(n + 0)', 'var w2: WordBool; n: Integer; begin n := 256; w2 := Boolean(n + 0); if w2 then RI(1) else RI(0); end.', '0');
  // "The run time's check by set size let a Char into a set of Byte"
  X('Include(set of Byte, Char) refused', 'var s: set of Byte; c: Char; begin c := #1; Include(s, c); end.');
  // "`F('x').N` with F taking an Integer recorded a type mismatch while emitting the call and compiled anyway"
  X('F("x").N with a wrong argument refused', 'type TR = record N: Integer; end; function F(a: Integer): TR; begin end; var i: Integer; begin i := F("x").N; end.');
  // "`with F('x') do` (F taking an Integer) recorded a type mismatch, compiled anyway"
  X('with F("x") with a wrong argument refused', 'type TR = record N: Integer; end; function F(a: Integer): TR; begin end; begin with F("x") do N := 1; end.');
  // "`Exit(F())` compiled as an Exit and a parenthesized call after it"
  X('Exit(F()) refused, not dropped', 'function F: Integer; begin Result := 7; end; function G: Integer; begin Exit(F()); Result := 1; end; begin RI(G); end.');
  // "An open-array constructor copied each element by size"
  R('[wb] for an array of Boolean', 'function C(a: array of Boolean): Integer; var i: Integer; begin for i := 0 to High(a) do if a[i] then Result := Result + 1; end; var wb: WordBool; begin wb := WordBool(256); RI(C([wb])); end.', '1');
  // "`s := 'b' + IntToStr(StrToInt(5))` ... compiled without an error and assigned `'b'` alone"
  X('operand that fails to compile refuses the whole statement', 'var s: string; begin s := "b" + IntToStr(StrToInt(5)); end.');
  // "An open-array constructor copied each element into the array without the assignment's compatibility check"
  X('[256] refused for an array of Boolean', 'procedure P(a: array of Boolean); begin end; begin P([256]); end.');
  X('[e1] refused for an array of Integer', 'type TE = (e1, e2); procedure P(a: array of Integer); begin end; begin P([e1]); end.');
  // "StringOfChar and Replicate take a character, as in Delphi"
  X('StringOfChar refuses a string', 'var s: string; begin s := StringOfChar("ab", 2); end.');
  // "A set constructor element of an open array of a set type was built as an array"
  R('Take([[e1]])', 'type TE = (e1, e2); TS = set of TE; procedure Take(a: array of TS); begin RI(Length(a)); RB(e1 in a[0]); end; begin Take([[e1]]); end.', '1,True');
  // "The minus or not of a Variant written into a variable of another type converted the Variant first"
  R('s := -v', 'var v: Variant; s: string; begin v := 5; s := -v; RS(s); end.', '-5');
  // "An integer literal no 64-bit integer holds compiled as 0"
  X('integer literal past 64 bits refused', 'var g: Int64; begin g := 99999999999999999999; end.');
  // "A real literal past the range of its type raised EOverflow out of the compiler where the floating-point overflow exception is unmasked"
  P('1e5000 with FP exceptions unmasked: no exception out of Compile', ChkRealUnmasked);
  // "Constant folding ran under the host's floating-point setting -- a real past its range refused the compile, a Currency past its range was a wrong value"
  X('Currency past its range refused', 'var c: Currency; begin c := 1e30; end.');
  // "A character literal past $FFFF was truncated"
  R('#$1F600 is a surrogate pair', 'var s: string; begin s := #$1F600; RI(Length(s)); end.', '2');
  // "An operation of two integer constants past the range of the left one's type wrapped"
  X('Integer(MaxInt) + Integer(1) refused', 'var i: Integer; begin i := Integer(2147483647) + Integer(1); end.');
  // "The negation of a UInt64 constant other than 0 wrapped where Delphi refuses it"
  X('-UInt64(1) refused', 'var u: UInt64; begin u := -UInt64(1); end.');
  // "On Win64, where Extended is a Double, a real constant put into a Currency was stored inexactly"
  R('Currency literal stored exactly', 'var c: Currency; begin c := 461168601842738.5; RC(c); end.', '461168601842738.5');
  // "A for statement took a call as its counter"
  X('for f(7) := refused (could run for ever)', 'type TF = function(x: Integer): Integer; function G(x: Integer): Integer; begin Result := x; end; var f: TF; begin f := @G; for f(7) := 1 to 2 do f := f; end.');
  // "A constant of a record or class type ... as a with subject ... failed WITHOUT A MESSAGE"
  XH('with on a host class constant has a message', 'begin with KOBJ do Free; end.', CH_ObjConst);
  // "`x as T` copied the object into its destination and checked the class there"
  CurHosts := [hClasses];
  R('failed "as" leaves the destination', 'var o: TObject; l: TStringList; begin l := nil; o := TObject.Create; try l := o as TStringList; except end; RB(l = nil); o.Free; end.', 'True');
  // "A native routine's open array of a class" + "An array constructor's elements were written into the array without a check"
  XH('[TObject.Create] refused for an open array of a class', 'begin RI(SumObjs([TObject.Create])); end.', CH_SumObjs);
  // "Completing : an array constructor element for an array of a class may be a number or a Variant"
  XH('[v] Variant refused for an open array of a class', 'var v: Variant; begin RI(SumObjs([v])); end.', CH_SumObjs);
  CurHosts := [];
  // "An `external` declaration in a host that sets no OnExternalProc" -> "External routines are not supported"
  X('external without a handler says so', 'function F: Integer; external "x@y.dll"; begin end.', 'not supported');
  // "A host constant referring to a type nothing else used was written with an invalid type number"
  RH('host constant of an otherwise unused type loads', 'begin RI(Ord(KUNUSED)); end.', '1', CH_UnusedConstType, nil);
  // "A static array bound outside the range of a Longint was cut to 32 bits"
  X('array bound past 32 bits refused', 'type T = array[0..4294967296] of Byte; begin end.');
  // "An unknown name in a constant expression or a set type was reported without the name"
  X('unknown name in a const expression is named', 'const C = Nope; begin end.', 'nope');
  // "An array constructor is refused for a static array, and one nested in an array of arrays is built as the element type"
  X('array constructor refused for a static array', 'var a: array[0..1] of Integer; begin a := [1, 2]; end.');
  R('nested array constructor', 'type TA = array of Integer; TB = array of TA; var b: TB; begin b := [[1, 2], [3]]; RI(Length(b)); RI(b[0][1]); end.', '2,2');
  // "A name repeated in a parameter group, a record field list or a script's enumeration is refused"
  X('repeated parameter name refused', 'procedure P(a, a: Integer); begin end; begin end.');
  X('repeated field name refused', 'type R = record x: Integer; x: Byte; end; begin end.');
  X('repeated enumeration member refused', 'type E = (e1, e1); begin end.');
  // "A name repeated in a procedural type's or a host declaration's parameter list is refused"
  X('repeated name in a procedural type refused', 'type T = procedure(a, a: Integer); begin end.');
  // "Succ, Pred, Assigned, Break and Continue are the script's where it declares the name"
  R('script may declare Succ', 'function Succ(x: Integer): Integer; begin Result := 99; end; begin RI(Succ(1)); end.', '99');
  R('script may declare Assigned', 'function Assigned(x: Integer): Integer; begin Result := x + 1; end; begin RI(Assigned(1)); end.', '2');
  // "A forward routine's implementation names its parameters as its declaration does"
  X('forward implementation with other parameter names refused', 'procedure P(a: Integer); forward; procedure P(b: Integer); begin end; begin end.');
  // "A Variant's method gets an empty result; an array element that is a call of a routine with no result is refused"
  X('array element that is a call without a result refused', 'procedure N; begin end; procedure T(a: array of Integer); begin end; begin T([N]); end.');
  // "Two values of one enumeration type, a Boolean among them, compare with <, >, <= and >= by their ordinals"
  R('enumeration values compare by ordinal', 'type TE = (e1, e2); var x, y: TE; a, b: Boolean; begin x := e1; y := e2; RB(x < y); RB(x >= y); a := False; b := True; RB(a < b); end.', 'True,False,True');
  // "`+`, `-` and `*` of two set constants wrote into the text the left constant shares"
  RH('host set constant survives an operation', 'const K2 = KSET + KSET2; var s: TSetE; begin s := KSET; RB(ese2 in s); RB(ese3 in K2); end.', 'False,True', CH_SetConst, nil);
  // "A with statement released its subjects' preparations" (second pass Null Pointer)
  R('with two computed subjects in a loop',
    'type TS = record X: Integer; end; TU = record Y: Integer; end; TA = record S: TS; end; TB = record U: TU; end; ' +
    'var a: array of TA; b: array of TB; i, k: Integer; begin SetLength(a, 2); SetLength(b, 2); ' +
    'for k := 0 to 1 do begin i := k; with a[i].S, b[i].U do begin X := 1; Y := 2; end; end; RI(a[1].S.X); RI(b[1].U.Y); end.', '1,2');
  P('unit text without a header does not swallow the program', ChkUnitNoHeader);
  P('lexical error in a unit is reported', ChkUnitLexicalError);
  P('unsatisfied forward in a unit names the unit', ChkUnitForward);
  P('explicit uses System imports once', ChkUsesSystemOnce);
  P('compiler reusable after an exception from OnUses', ChkReuseAfterException);
  P('failing System import leaves no module behind', ChkRaisingSystemImport);
  P('refused external reported once', ChkExternalOnce);
  P('real literal leaves DefaultMXCSR alone', ChkMXCSR);
  P('AddTypeS refusal does not leak', ChkAddTypeSLeak);
  P('refused expression into computed index does not leak', ChkRefusedLeak);
  P('with on two computed subjects does not leak', ChkWithLeak);
  P('AddClass completes a class declared ahead', ChkAddClassCompletes);
  P('AddClassN refuses a duplicate of AddClass', ChkAddClassNDuplicate);
  P('AddDelphiFunction outside a compilation refuses', ChkAddFunctionOutside);

  Area('U', 'd984b75');
  // "'(*)' read as a closed comment where Delphi opens one"
  R('(*) opens a comment', 'begin (*) RI(1); *) RI(2); end.', '2');
  P('comment the text ends inside: no negative column', ChkCommentAtEnd);
  P('comment token spanning rows keeps its first row and column', ChkCommentTokenPos);
  P('uses search over shared units is not exponential', ChkUsesDiamonds);
end;
