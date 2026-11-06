{ uPSRuntime (42ab35c) }

var
  GImp: TPSRuntimeClassImporter;

{ compile, register the host, load }
function LoadExec(E: TPSExec; const Src: string): Boolean;
var
  C: TPSPascalCompiler;
  Data: TPSData;
begin
  Result := False;
  GExec := E;
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUsesHost;
    if not C.Compile(TbtString(Q(Src))) then
    begin
      SkipBug('compile: ' + Esc(FirstMsg(C)));
      Exit;
    end;
    C.GetOutput(Data);
  finally
    C.Free;
  end;
  GImp := TPSRuntimeClassImporter.Create;
  RegHostRT(E, GImp);
  RegisterClassLibraryRuntime(E, GImp);
  if not E.LoadData(Data) then
  begin
    SkipBug('load: ' + Esc(string(TIFErrorToString(E.ExceptionCode, E.ExceptionString))));
    Exit;
  end;
  Result := True;
end;

{ -- host declarations ------------------------------------------------------ }

type
  TMyRec = packed record
    A, B: Integer;
  end;
  TGetFn = function: Integer of object;
  TProcI = procedure(v: Integer) of object;
  TFuncD = function(v: Double): Double of object;
  TProcBig = procedure(r: TBigRec) of object;
  TFuncI = function: Integer of object;

  TTwoEn = (te0, te1);
  TSmallEn = (se0, se1, se2, se3);
  TSmallSet = set of TSmallEn;

  {$M+}
  TEvHolder = class(TObject)
  private
    FOnGet: TGetFn;
    FWC: WideChar;
    FTwo: TTwoEn;
    FSm: TSmallSet;
    FAfter: Integer;
  public
    function Answer: Integer;
    function Boom: Integer;
  published
    property OnGet: TGetFn read FOnGet write FOnGet;
    property WC: WideChar read FWC write FWC;
    property Two: TTwoEn read FTwo write FTwo;
    property Sm: TSmallSet read FSm write FSm;
    property After: Integer read FAfter write FAfter;
  end;
  {$M-}

  IFoo = interface
    ['{5B2D3E6A-6C7E-4F1A-9B57-0C4E71C7A010}']
    function Val: Integer;
  end;

function TEvHolder.Answer: Integer; begin Result := 42; end;
function TEvHolder.Boom: Integer; begin raise Exception.Create('boom'); end;

var
  GHolder: TEvHolder;

procedure CH_Holder(C: TPSPascalCompiler);
begin
  C.AddTypeS('TGetFn', 'function: Integer');
  C.AddTypeS('TBig', '(b0, b1, b2, b3)');
  C.AddTypeS('TBigE', '(' +
    'x00,x01,x02,x03,x04,x05,x06,x07,x08,x09,x10,x11,x12,x13,x14,x15,x16,x17,x18,x19,' +
    'x20,x21,x22,x23,x24,x25,x26,x27,x28,x29,x30,x31,x32,x33,x34,x35,x36,x37,x38,x39)');
  C.AddTypeS('TBigS', 'set of TBigE');
  with C.AddClassN(C.FindClass('TObject'), 'TEvHolder') do
  begin
    RegisterProperty('OnGet', 'TGetFn', iptrw);
    RegisterProperty('WC', 'Char', iptrw);
    RegisterProperty('Two', 'TBig', iptrw);
    RegisterProperty('Sm', 'TBigS', iptrw);
    RegisterProperty('After', 'Integer', iptrw);
  end;
end;

{ the script's first global, "var H: TEvHolder", is the host's object.  (A host
  function returning the class does not do: the RTTI call path looks the result
  type up by name in the extended RTTI and silently does not call the routine
  when it finds none, on every tree.) }
procedure PR_Holder(E: TPSExec);
begin
  SetVariantToClass(E.GetVarNo(0), GHolder);
end;

procedure EH_Holder(E: TPSExec; I: TPSRuntimeClassImporter);
begin
  I.Add(TEvHolder);
  if GHolder = nil then GHolder := TEvHolder.Create;
  GHolder.OnGet := GHolder.Answer;
end;

{ 42ab35c "Two array types whose elements are one record type were refused" }
function H_SumRecs(const a: array of TMyRec): Integer;
var
  i: Integer;
begin
  Result := 0;
  for i := 0 to High(a) do Inc(Result, a[i].A + a[i].B);
end;

procedure CH_Recs(C: TPSPascalCompiler);
begin
  C.AddTypeS('TMyRec', 'record A, B: Integer; end');
  C.AddDelphiFunction('function SumRecs(const a: array of TMyRec): Integer');
end;

procedure EH_Recs(E: TPSExec; I: TPSRuntimeClassImporter);
begin
  E.RegisterDelphiFunction(@H_SumRecs, 'SUMRECS', cdRegister);
end;

{ 42ab35c "An array of const element without data ... the cleanup after the call read its (nil) type" }
function H_CountAoC(const a: array of const): Integer;
begin
  Result := Length(a);
end;

procedure CH_AoC(C: TPSPascalCompiler);
begin
  C.AddDelphiFunction('function CountAoC(const a: array of const): Integer');
end;

procedure EH_AoC(E: TPSExec; I: TPSRuntimeClassImporter);
begin
  E.RegisterDelphiFunction(@H_CountAoC, 'COUNTAOC', cdRegister);
end;

{ 42ab35c "A cast of a nil interface to another interface type stopped the script" }
procedure CH_IFoo(C: TPSPascalCompiler);
const
  G: TGUID = '{5B2D3E6A-6C7E-4F1A-9B57-0C4E71C7A010}';
var
  It: TPSInterface;
begin
  It := C.AddInterface(C.FindInterface('IUnknown'), G, 'IFoo');
  TPSInterfaceType(C.FindType('IFoo')).ExportName := True;
  if It = nil then SkipBug('no interface');
end;

{ 42ab35c "A Variant array assigned to a dynamic array whose element did not convert was reported twice" }
function H_MkVar: Variant;
begin
  Result := VarArrayOf(['not a number']);
end;

procedure CH_MkVar(C: TPSPascalCompiler);
begin
  C.AddDelphiFunction('function MkVar: Variant');
end;

procedure EH_MkVar(E: TPSExec; I: TPSRuntimeClassImporter);
begin
  E.RegisterDelphiFunction(@H_MkVar, 'MKVAR', cdRegister);
end;

{ a native routine that lets a script routine run }
procedure H_CallSix(x: Integer);
begin
  GExec.RunProcPN([1, 2, 3, 4, 5, 6], 'CB6');
end;

procedure H_CallHandled;
begin
  try
    GExec.RunProcPN([], 'BOOM');
    Emit('nothing raised');
  except
    on E: Exception do Emit('caught');
  end;
end;

procedure H_Raise;
begin
  raise Exception.Create('native');
end;

procedure H_RunCB;
begin
  GExec.RunProcPN([], 'CB');
end;

procedure H_Stop;
begin
  GExec.Stop;
end;

procedure CH_Cb(C: TPSPascalCompiler);
begin
  C.AddDelphiFunction('procedure CallSix(x: Integer)');
  C.AddDelphiFunction('procedure CallHandled');
  C.AddDelphiFunction('procedure HRaise');
  C.AddDelphiFunction('procedure RunCB');
  C.AddDelphiFunction('procedure HStop');
end;

procedure EH_Cb(E: TPSExec; I: TPSRuntimeClassImporter);
begin
  E.RegisterDelphiFunction(@H_CallSix, 'CALLSIX', cdRegister);
  E.RegisterDelphiFunction(@H_CallHandled, 'CALLHANDLED', cdRegister);
  E.RegisterDelphiFunction(@H_Raise, 'HRAISE', cdRegister);
  E.RegisterDelphiFunction(@H_RunCB, 'RUNCB', cdRegister);
  E.RegisterDelphiFunction(@H_Stop, 'HSTOP', cdRegister);
end;

{ -- procedure checks ------------------------------------------------------- }

procedure ChkHostMethod;
var
  E: TPSExec;
  M: TMethod;
begin
  { 42ab35c "TPSExec.GetProcAsMethodN finds a host routine by its name ... the method it made faulted" }
  E := TPSExec.Create;
  try
    if not LoadExec(E, 'begin RI(1); end.') then Exit;
    M := E.GetProcAsMethodN('RI');
    if M.Code = nil then
    begin
      Ok;
      Exit;
    end;
    try
      TProcI(M)(5);
      SkipBug('the call ran');
    except
      on X: EAccessViolation do SkipBug('AV: ' + Esc(X.Message));
      on X: Exception do Ok;
    end;
  finally
    E.Free;
  end;
end;

procedure ChkMethodAfterEnd;
var
  E: TPSExec;
  M: TMethod;
begin
  { 42ab35c "A script routine handed to native code as a method and called after its script ended raises" }
  E := TPSExec.Create;
  try
    if not LoadExec(E, 'function F: Integer; begin Result := 1; end; begin end.') then Exit;
    M := E.GetProcAsMethodN('F');
    E.Clear;
    try
      TFuncI(M)();
      SkipBug('the call ran');
    except
      on X: EAccessViolation do SkipBug('AV: ' + Esc(X.Message));
      on X: Exception do Ok;
    end;
  finally
    E.Free;
  end;
end;

var
  GPauseOnce: Boolean;

procedure H_PauseOnce;
begin
  if GPauseOnce then
  begin
    GPauseOnce := False;
    GExec.Pause;
  end;
end;

procedure CH_Pause(C: TPSPascalCompiler);
begin
  C.AddDelphiFunction('procedure PauseOnce');
end;

procedure EH_Pause(E: TPSExec; I: TPSRuntimeClassImporter);
begin
  E.RegisterDelphiFunction(@H_PauseOnce, 'PAUSEONCE', cdRegister);
end;

procedure ChkResumeEnds;
var
  E: TPSExec;
begin
  { 42ab35c "A run resumed at the top ... ended, when the script reached its end, with the status it was resumed from, paused" }
  GCompHook := CH_Pause;
  GExecHook := EH_Pause;
  GPauseOnce := True;
  E := TPSExec.Create;
  try
    if not LoadExec(E, 'begin PauseOnce; RI(1); end.') then Exit;
    E.RunScript;
    if E.Status <> isPaused then
    begin
      SkipBug('not paused after Pause');
      Exit;
    end;
    E.RunScript;
    if E.Status <> isLoaded then
    begin
      SkipBug('resumed run ended paused');
      Exit;
    end;
    E.RunScript;
    Want((E.ExceptionCode = erNoError) and (GOut = '1,1'), 'third run: ' +
      Esc(string(TIFErrorToString(E.ExceptionCode, E.ExceptionString))) + ', output "' + GOut + '"');
  finally
    E.Free;
  end;
end;

procedure ChkPauseInRunProc;
var
  E: TPSExec;
begin
  { 42ab35c "The executor's Pause inside a run RunProc began ... ended that run where it stood" }
  GCompHook := CH_Pause;
  GExecHook := EH_Pause;
  GPauseOnce := True;
  E := TPSExec.Create;
  try
    if not LoadExec(E, 'procedure Sub; begin PauseOnce; RI(1); end; begin end.') then Exit;
    E.RunProcPN([], 'SUB');
    Want(GOut = '1', 'output "' + GOut + '"');
  finally
    E.Free;
  end;
end;

procedure ChkStopNested;
var
  E: TPSExec;
begin
  { 42ab35c "A Stop inside a nested run stops the script" }
  GCompHook := CH_Cb;
  GExecHook := EH_Cb;
  E := TPSExec.Create;
  try
    if not LoadExec(E, 'procedure CB; begin HStop; RI(1); end; begin RunCB; RI(2); end.') then Exit;
    E.RunScript;
    Want(GOut = '', 'ran on after Stop, output "' + GOut + '"');
  finally
    E.Free;
  end;
end;

procedure ChkImporterAutoFree;
var
  E: TPSExec;
  C: TPSPascalCompiler;
  Data: TPSData;
  I: TPSRuntimeClassImporter;
begin
  { 42ab35c "A class importer made with CreateAndRegister and AutoFree lives as long as its executor, where the first LoadData freed it" }
  GHosts := [hClasses];
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUsesHost;
    if not C.Compile('var o: TObject; begin o := TObject.Create; o.Free; end.') then
    begin
      SkipBug(Esc(FirstMsg(C)));
      Exit;
    end;
    C.GetOutput(Data);
  finally
    C.Free;
  end;
  E := TPSExec.Create;
  try
    I := TPSRuntimeClassImporter.CreateAndRegister(E, True);
    RIRegister_Std(I);
    RIRegister_Classes(I, True);
    RegHostRT(E, I);
    if not E.LoadData(Data) then
    begin
      SkipBug('first load refused');
      Exit;
    end;
    E.RunScript;
    Want(E.LoadData(Data), 'second load refused: ' +
      Esc(string(TIFErrorToString(E.ExceptionCode, E.ExceptionString))));
    if GVerdict <> vBug then
    begin
      E.RunScript;
      Want(E.ExceptionCode = erNoError, Esc(string(TIFErrorToString(E.ExceptionCode, E.ExceptionString))));
    end;
  finally
    E.Free;
  end;
end;

procedure ResA(Sender: TPSExec; P: Pointer); begin end;
procedure ResB(Sender: TPSExec; P: Pointer); begin end;

procedure ChkValidResource;
var
  E: TPSExec;
  d, d2: Integer;
begin
  { 42ab35c "IsValidResource answers for the routine and the data together" }
  E := TPSExec.Create;
  try
    E.AddResource(@ResA, @d);
    E.AddResource(@ResA, @d2);
    Want(not E.IsValidResource(@ResB, @d), 'answered for another routine''s data');
    Want(E.IsValidResource(@ResA, @d), 'lost the first resource');
    Want(E.IsValidResource(@ResA, @d2), 'lost the second resource of one routine');
  finally
    E.Free;
  end;
end;

procedure ChkHeapVariantNil;
begin
  { 42ab35c "CreateHeapVariant read the size of a nil type" }
  Want(CreateHeapVariant(nil) = nil, 'gave a value for a nil type');
end;

procedure ChkRunProcRecord;
var
  E: TPSExec;
  V: Variant;
begin
  { 42ab35c "RunProcP of a routine whose result no Variant can hold answers Null" }
  E := TPSExec.Create;
  try
    if not LoadExec(E, 'type TR = record N: Integer; end; function F: TR; begin Result.N := 1; end; begin end.') then Exit;
    V := E.RunProcPN([], 'F');
    Want(VarIsNull(V), 'answered ' + Esc(VarTypeAsText(VarType(V))));
  finally
    E.Free;
  end;
end;

procedure ChkFpuAfterRaise;
{$IFNDEF WIN64}
var
  E: TPSExec;
  M: TMethod;
  i: Integer;
  d: Double;
{$ENDIF}
begin
  { 42ab35c "A script routine of a real result that native code calls through a method pointer puts the result on the x87 stack only when it returns normally" }
  {$IFNDEF WIN64}
  E := TPSExec.Create;
  try
    if not LoadExec(E, 'function F(v: Double): Double; begin if v < 0 then RaiseException(erCustomError, "x"); Result := v * 2; end; begin end.') then Exit;
    M := E.GetProcAsMethodN('F');
    for i := 1 to 12 do
      try
        TFuncD(M)(-1);
      except
      end;
    d := TFuncD(M)(0.75);
    Want(d = 1.5, 'result after 12 raises: ' + FloatToStr(d));
  finally
    E.Free;
  end;
  {$ELSE}
  NotHere('x87 only');
  {$ENDIF}
end;

procedure ChkValueParamCopy;
var
  E: TPSExec;
  M: TMethod;
  r: TBigRec;
begin
  { 42ab35c "A value parameter a native caller passes by reference is the script routine's own copy, not the caller's variable" }
  E := TPSExec.Create;
  try
    if not LoadExec(E, 'type TB = record A, B, C, D: Integer; end; procedure P(r: TB); begin r.A := 99; end; begin end.') then Exit;
    M := E.GetProcAsMethodN('P');
    r.A := 1;
    r.B := 2;
    r.C := 3;
    r.D := 4;
    TProcBig(M)(r);
    Want(r.A = 1, 'the caller''s record became A=' + IntToStr(r.A));
  finally
    E.Free;
  end;
end;

procedure ChkPublishedEventWriteBack;
begin
  { 42ab35c "A script reading an event property that holds a handler Delphi assigned ... writing the value back cleared the event" + "As above: the published-property write" }
  GHosts := [hClasses];
  GCompHook := CH_Holder;
  GExecHook := EH_Holder;
  GPreRun := PR_Holder;
  ExpectRun('var H: TEvHolder; begin H.OnGet := H.OnGet; RI(1); end.', '1');
  Want(Assigned(GHolder.OnGet), 'the event was cleared');
  if Assigned(GHolder.OnGet) then
    Want(GHolder.OnGet() = 42, 'the event changed');
end;

procedure DoStoredRaise;
var
  Err: string;
begin
  RunSrc(Q('var H: TEvHolder; f: TGetFn; begin f := H.OnGet; try f(); except end; end.'), Err);
end;

procedure EH_HolderBoom(E: TPSExec; I: TPSRuntimeClassImporter);
begin
  EH_Holder(E, I);
  GHolder.OnGet := GHolder.Boom;
end;

procedure ChkStoredRaises;
begin
  { 42ab35c "A stored native method called through a procedural variable gets its result, its exception reaches the script" }
  GHosts := [hClasses];
  GCompHook := CH_Holder;
  GExecHook := EH_HolderBoom;
  GPreRun := PR_Holder;
  ExpectRun('var H: TEvHolder; f: TGetFn; begin f := H.OnGet; try RI(f()); except RI(7); end; RI(8); end.', '7,8');
end;

procedure ChkStoredRaiseLeak;
begin
  { 42ab35c "A stored native method that raises leaves nothing behind, where each such call leaked its parameter list" }
  GHosts := [hClasses];
  GCompHook := CH_Holder;
  GExecHook := EH_HolderBoom;
  GPreRun := PR_Holder;
  WantNoLeak(DoStoredRaise);
end;

procedure DoEventRead;
var
  Err: string;
begin
  { no event is assigned here: the series deliberately never frees the record behind a method made
    from a script routine (PFree), so an event that outlives the script is refused instead of crashing }
  RunSrc(Q('var sl: TStringList; e: TNotifyEvent; ' +
    'begin sl := TStringList.Create; e := sl.OnChange; sl.Free; end.'), Err);
end;

procedure ChkEventReadLeak;
begin
  { this tree: the read helper's carrier variant owns no text, also where it is a btPWideChar }
  GHosts := [hClasses];
  WantNoLeak(DoEventRead);
end;

{ -- table ----------------------------------------------------------------- }

{ R with the holder object as the script's first global H }
procedure HO(const Title, Src, Expect: string);
begin
  RH(Title, Src, Expect, CH_Holder, EH_Holder);
  Checks[High(Checks)].PreRun := PR_Holder;
end;

procedure TableRuntime;
begin
  Area('R', '42ab35c');
  // "The compiler declares StrGet2 ... and the runtime never registered it, so a script calling it did not load"
  R('StrGet2 loads and reads', 'var s: string; c: Char; begin s := "abc"; c := StrGet2(s, 2); RS(c); end.', 'b');
  // "A dynamic array assigned to itself through two var parameters naming one variable"
  R('dynamic array self-assignment through var parameters', 'type TI = array of Integer; procedure Asg(var d, s: TI); begin d := s; end; var a: TI; begin SetLength(a, 2); a[1] := 5; Asg(a, a); RI(Length(a)); RI(a[1]); end.', '2,5');
  // "SetLength to an array's own length left it shared"
  R('SetLength to the same length unshares', 'var a, b: array of Integer; begin SetLength(a, 1); a[0] := 1; b := a; SetLength(a, Length(a)); a[0] := 5; RI(b[0]); end.', '1');
  // "A PChar assigned from a PChar took the text of a string made from it, which is freed"
  R('PChar := PChar keeps the text', 'var p, q: PChar; t: string; begin p := "abc"; q := p; t := q; RS(t); end.', 'abc');
  // "A Variant assigned to an object variable wrote four bytes of the pointer"
  CurHosts := [hClasses];
  R('object := Unassigned Variant is nil', 'var o: TObject; v: Variant; begin o := TObject.Create; o := v; RB(o = nil); end.', 'True');
  // "`o.Free` with o nil stopped the script with "Null Pointer Exception""
  R('nil.Free does nothing', 'var o: TObject; begin o := nil; o.Free; RI(1); end.', '1');
  CurHosts := [];
  // "Two array types whose elements are one record type were refused"
  RH('dynamic array of records to a native open array of records', 'var r: array of TMyRec; begin SetLength(r, 2); r[0].A := 1; r[1].B := 2; RI(SumRecs(r)); end.', '3', CH_Recs, EH_Recs);
  // "An array of const element without data ... the cleanup after the call read its (nil) type: an access violation"
  RH('array of const with an unset element', 'var a: array of ___Pointer; begin SetLength(a, 2); RI(CountAoC(a)); end.', '2', CH_AoC, EH_AoC);
  // "SetLength to a length whose size overflows a Longint"
  R('SetLength past the Longint size raises', 'var a: array of Integer; begin try SetLength(a, 1073741825); except RI(1); end; RI(Length(a)); end.', '1,0');
  // "SetLength of an array to a negative length emptied the array"
  R('SetLength negative raises and leaves the array', 'var a: array of Integer; begin SetLength(a, 2); try SetLength(a, -1); except RI(1); end; RI(Length(a)); end.', '1,2');
  // "A Variant holding one character of text, assigned to a Byte, a Word or a Cardinal, gave the character's code"
  R('Byte/Word/Cardinal := Variant "7"', 'var v: Variant; b: Byte; w: Word; c: Cardinal; begin v := "7"; b := v; w := v; c := v; RI(b); RI(w); RU(c); end.', '7,7,7');
  // "A comparison of two integers read the right operand in the left one's width and sign"
  R('integer comparison by value', 'var b: Byte; i: Integer; c: Cardinal; g: Int64; begin b := 0; i := -1; RB(b < i); c := $FFFFFFFF; RB(c = i); RB(i < c); c := 1; g := -1; RB(c > g); end.', 'False,False,True,True');
  // "and a Byte, Word, Cardinal or Int64 compared with a real stopped the script with "Type Mismatch""
  R('integer compared with a real', 'var b: Byte; c: Cardinal; g: Int64; d: Double; begin d := 1.5; b := 1; c := 1; g := 1; RB(b < d); RB(c < d); RB(g < d); end.', 'True,True,True');
  // "A Currency compared with a real read the real as a Currency (0 = 0.00004 was True)"
  R('Currency compared with a real', 'var c: Currency; d: Double; begin c := 0; d := 0.00004; RB(c = d); end.', 'False');
  // "an AnsiString or Char compared with a wide string read the wide one through the code page"
  R('AnsiString compared with a wide string', 'var a: AnsiString; u: string; begin a := "A"; u := #$0100; RB(a = u); RB(u = a); end.', 'False,False');
  // "Include of a member past the set's size ... set a bit in the memory after the set"
  R('Include past the set size leaves the next field', 'type TE = (e1, e2); TS = set of TE; TR = record s: TS; n: Byte; end; var r: TR; begin try Include(r.s, TE(8)); except end; RI(r.n); end.', '0');
  // "Exclude, as Include in the previous entry"
  R('Exclude past the set size leaves the next field', 'type TE = (e1, e2); TS = set of TE; TR = record s: TS; n: Byte; end; var r: TR; begin r.n := 255; try Exclude(r.s, TE(8)); except end; RI(r.n); end.', '255');
  // "An array index variable of a 64-bit type stopped the script with "Type Mismatch""
  R('a[i6] with an Int64 index', 'var a: array of Integer; i6: Int64; begin SetLength(a, 1); i6 := 0; a[i6] := 7; RI(a[i6]); end.', '7');
  // "Pos picked its arm by the substring's type"
  R('Pos("A", wide text)', 'var us: string; begin us := #$0100 + "A"; RI(Pos("A", us)); end.', '2');
  // "WStrSet's character parameter is AnyString, so a WideChar argument now arrives as a UnicodeString"
  R('WStrSet with a WideChar', 'var ws: WideString; wc: WideChar; begin ws := "a"; wc := #$0100; WStrSet(wc, 1, ws); RS(ws); end.', '<0100>');
  // "A Byte, ShortInt, Word or SmallInt variable div by a 64-bit one read the divisor in 32 bits" + mod
  R('b div/mod i6', 'var b: Byte; i6: Int64; begin b := 10; i6 := 4294967297; R6(b div i6); R6(b mod i6); end.', '0,10');
  // "A Byte, ShortInt, Word or SmallInt div by a divisor of the other signedness" + mod
  R('b mod negative Integer', 'var b: Byte; i: Integer; begin b := 10; i := -3; RI(b mod i); end.', '1');
  R('b div negative Integer (Delphi: -3)', 'var b: Byte; i: Integer; g: Int64; begin b := 10; i := -3; g := b div i; R6(g); end.', '-3');
  // "A Cardinal div by a signed divisor read the divisor as a Cardinal" + mod
  R('c mod negative Integer', 'var c: Cardinal; i: Integer; begin c := 10; i := -3; R6(c mod i); end.', '1');
  R('c div negative Integer (Delphi: -3)', 'var c: Cardinal; i: Integer; g: Int64; begin c := 10; i := -3; g := c div i; R6(g); end.', '-3');
  // "An Integer div by a Cardinal read the divisor as an Integer" + mod
  R('i div/mod Cardinal', 'var i: Integer; c: Cardinal; begin i := 10; c := 4294967295; R6(i div c); R6(i mod c); end.', '0,10');
  // "`Include(s, c)` / `Exclude(s, c)` of a Char into a set of Char stopped the script"
  R('Include/Exclude of a character', 'var s: set of %AC%; c: %AC%; begin c := "a"; Include(s, c); RB(c in s); Exclude(s, c); RB(c in s); end.', 'True,False');
  // "A Char was accepted into any set"
  X('Include(enumeration set, Char) refused', 'type TE = (e1, e2); var es: set of TE; ch: Char; begin ch := #1; Include(es, ch); end.');
  // "It entered the finally with the values a case or with inside the try body had pushed still on the stack"
  R('Break out of a case inside try/finally reads the finally right', 'var it, i: Integer; begin it := 1; for i := 1 to 1 do try case it of 1: Break; end; finally RI(42); end; end.', '42');
  R('Break out of a with inside try/finally', 'type TR = record N: Integer; end; var r: TR; i: Integer; begin r.N := 42; for i := 1 to 1 do try with r do Break; finally RI(r.N); end; end.', '42');
  // "A string index of a 64-bit type was narrowed to its low 32 bits before the bounds check"
  R('s[i] with an Int64 past 32 bits raises', 'var s: string; i: Int64; c: Char; begin s := "a"; i := 4294967297; try c := s[i]; RI(0); except RI(1); end; end.', '1');
  // "A native routine that called a script routine back could grow the script's stack"
  CurHosts := [hClasses];
  R('li := sl.Add with a script OnChange that grows the stack',
    'procedure H(Sender: TObject); var big: array[0..50000] of Integer; begin big[0] := 1; end; ' +
    'procedure P; var sl: TStringList; li: Integer; begin sl := TStringList.Create; sl.OnChange := @H; li := -1; li := sl.Add("x"); RI(li); sl.Free; end; begin P; end.', '0');
  CurHosts := [];
  // "After a script callback raised, RunProc popped its parameters a second time"
  RH('callback of six parameters raising reaches the except', 'procedure CB6(a, b, c, d, e, f: Integer); begin RaiseException(erCustomError, "x"); end; begin try CallSix(1); RI(0); except RI(1); end; RI(2); end.', '1,2', CH_Cb, EH_Cb);
  // "A host routine that ran a script routine through ExecuteFunction, RunProcP ... and handled what the routine raised, broke the running script"
  RH('host handles what a script routine raised (in try/except)', 'procedure Boom; begin RaiseException(erCustomError, "x"); end; begin try CallHandled; RI(1); except RI(2); end; RI(3); end.', 'caught,1,3', CH_Cb, EH_Cb);
  RH('host handles what a script routine raised (in try/finally)', 'procedure Boom; begin RaiseException(erCustomError, "x"); end; begin try CallHandled; RI(1); finally RI(2); end; RI(3); end.', 'caught,1,2,3', CH_Cb, EH_Cb);
  RH('host handles what a script routine raised (no try)', 'procedure Boom; begin RaiseException(erCustomError, "x"); end; begin CallHandled; RI(1); try RI(2); except RI(3); end; end.', 'caught,1,2', CH_Cb, EH_Cb);
  // "The Last* functions read the top frame only, so inside a nested try in a handler ExceptionParam and the rest were empty"
  R('ExceptionParam inside a nested try in the handler', 'begin try RaiseException(erCustomError, "boom"); except try RS(ExceptionParam); finally RI(1); end; end; end.', 'boom,1');
  // "RaiseLastException looked at the top frame only, so under a nested try in the handler it did nothing"
  R('RaiseLastException under a nested try in the handler', 'begin try try RaiseException(erCustomError, "boom"); except try RaiseLastException; finally RI(1); end; end; except RS(ExceptionParam); end; end.', '1,boom');
  // "LOCAL FIX (with the entries around it): Exit out of a finally an exception runs ends that exception"
  R('Exit out of a finally ends the exception', 'procedure P; begin try RaiseException(erCustomError, "x"); finally Exit; end; end; begin try P; RI(1); except RI(2); end; end.', '1');
  // "LOCAL FIX (with the entries around it): Break / Continue out of a finally an exception runs ends that exception (it resurfaced later)"
  R('Break out of a finally ends the exception', 'var i: Integer; begin for i := 1 to 2 do try RaiseException(erCustomError, "x"); finally Break; end; RI(1); try RI(2); except RI(3); end; end.', '1,2');
  // "A try body ending normally went on to the second finally with the except before it still armed"
  R('second finally: exception not caught by its own except', 'begin try try RI(1); except RI(2); finally RaiseException(erCustomError, "x"); end; except RI(3); end; end.', '1,3');
  // "A callee's error that entered a finally was reported again as erCouldNotCallProc, which passed that finally by"
  RH('native exception runs the finally once', 'begin try try HRaise; finally RI(1); end; except RI(2); end; end.', '1,2', CH_Cb, EH_Cb);
  // "LOCAL FIX (with the entries around it): an exception escaping a finally replaces the one it ran for"
  R('exception escaping a finally replaces the first', 'begin try try RaiseException(erCustomError, "a"); finally RaiseException(erCustomError, "b"); end; except RS(ExceptionParam); end; end.', 'b');
  // "An exception caught by the except of the statement whose finally an Exit / Break / Continue ran left the jump pending"
  R('exception in the finally a Break ran drops the Break', 'var i: Integer; begin for i := 1 to 2 do begin try try Break; finally RaiseException(erCustomError, "x"); end; except RI(i); end; end; end.', '1,2');
  // "A call through a nil procedural variable re-ran the main block"
  R('call through a nil procedural variable raises', 'type TP = procedure; var p: TP; n: Integer; begin n := n + 1; RI(n); try p(); except RI(99); end; end.', '1,99');
  // "An integer compared with a Currency on its right went through a real"
  R('integer against Currency exactly', 'var i: Int64; c: Currency; begin i := 922337203685477; c := 922337203685477.0001; RB(i < c); RB(i = c); RB(c > i); end.', 'True,False,True');
  // "A Currency compared with an integer on its right converted the integer to a Currency"
  R('Currency against an integer past its range', 'var c: Currency; i: Int64; begin c := 922337203685477.5807; i := 922337203685478; RB(c < i); RB(i > c); end.', 'True,True');
  // "A number, a character or a text compared with a Variant compares as two Variants"
  R('text compared with a numeric Variant compares as numbers', 'var v: Variant; s: string; begin v := 10; s := "9"; RB(s < v); RB(v > s); end.', 'True,True');
  // "CreateHeapVariant read the size of a nil type, so a loaded script that lacks a type a helper builds a value of ... stopped the event property helper's read with an access violation"
  CurHosts := [hClasses];
  R('event property read through its helper (TStringList.OnChange)', 'procedure H(Sender: TObject); begin end; var sl: TStringList; e: TNotifyEvent; begin sl := TStringList.Create; sl.OnChange := @H; e := sl.OnChange; RI(1); sl.Free; end.', '1');
  CurHosts := [];
  // "A Variant array assigned to a dynamic array whose element did not convert was reported twice"
  RH('failing Variant array assignment is caught once', 'var a: array of Integer; begin try a := MkVar; except RI(1); end; RI(2); end.', '1,2', CH_MkVar, EH_MkVar);
  // "A cast of a nil interface to another interface type stopped the script"
  RH('cast of a nil interface', 'var a: IUnknown; b: IFoo; begin b := IFoo(a); RI(1); end.', '1', CH_IFoo, nil);
  // "As the previous entry: a nil object cast to an interface type" + "Assigning a nil object to an interface variable"
  CurHosts := [hClasses];
  RH('nil object cast to an interface', 'var o: TObject; b: IFoo; begin o := nil; b := IFoo(o); RI(1); end.', '1', CH_IFoo, nil);
  RH('nil object assigned to an interface', 'var o: TObject; b: IUnknown; begin o := nil; b := o; RI(1); end.', '1', CH_IFoo, nil);
  // "the published-property fallback stored an enumerated value outside the property's Delphi type"
  HO('published enumeration keeps a value inside its type', 'var H: TEvHolder; begin H.Two := b1; RI(Ord(H.Two)); end.', '1');
  HO('published enumeration refuses a value outside its type', 'var H: TEvHolder; begin try H.Two := b3; RI(1); except RI(2); end; end.', '2');
  // "The published-property fallback moves a script set of any size through a four-byte Longint"
  HO('published set refuses a script set too wide for it', 'var H: TEvHolder; s: TBigS; begin H.After := 5; try H.Sm := s; RI(1); except RI(2); end; RI(H.After); end.', '2,5');
  // "A published property of Delphi type WideChar declared to scripts as Char"
  HO('published WideChar round trip', 'var H: TEvHolder; c: Char; begin H.WC := "x"; c := H.WC; RS(c); end.', 'x');
  CurHosts := [];
  P('host routine as a method refuses instead of faulting', ChkHostMethod);
  P('script method called after the script ended raises', ChkMethodAfterEnd);
  P('resumed run ends loaded', ChkResumeEnds);
  P('Pause inside RunProc does not lose the rest', ChkPauseInRunProc);
  P('Stop inside a nested run stops the script', ChkStopNested);
  P('AutoFree class importer survives LoadData', ChkImporterAutoFree);
  P('IsValidResource answers for routine and data', ChkValidResource);
  P('CreateHeapVariant(nil) gives nil', ChkHeapVariantNil);
  P('RunProcP of a record result answers Null', ChkRunProcRecord);
  P('x87 stack stays balanced when a real-result method raises', ChkFpuAfterRaise);
  P('value record from native code is the script''s own copy', ChkValueParamCopy);
  P('published event read and written back stays', ChkPublishedEventWriteBack);
  P('stored native method that raises reaches the except', ChkStoredRaises);
  P('stored native method that raises does not leak', ChkStoredRaiseLeak);
  P('event property read does not leak', ChkEventReadLeak);
end;
