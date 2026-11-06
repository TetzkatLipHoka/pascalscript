{ Classes, DateUtils, std, ComObj import libraries (86293ed) }

type
  TOverList = class(TStringList)
  public
    function IndexOfName(const Name: string): Integer; override;
    function IndexOfObject(AObject: TObject): Integer; override;
  end;

function TOverList.IndexOfName(const Name: string): Integer; begin Result := 77; end;
function TOverList.IndexOfObject(AObject: TObject): Integer; begin Result := 78; end;

type
  TBigStream = class(TStream)
  public
    FPos: Int64;
    function Seek(const Offset: Int64; Origin: TSeekOrigin): Int64; override;
  end;

function TBigStream.Seek(const Offset: Int64; Origin: TSeekOrigin): Int64;
begin
  case Origin of
    soBeginning: FPos := Offset;
    soCurrent: Inc(FPos, Offset);
    soEnd: FPos := 6000000000 + Offset;
  end;
  Result := FPos;
end;

procedure PR_BigStream(E: TPSExec);
begin
  SetVariantToClass(E.GetVarNo(0), TBigStream.Create);
end;

procedure ChkCollectionCreate;
var
  rc: Integer;
  Err: string;
begin
  { 86293ed "With no Create declared, a script's TCollection.Create ... Count or Add raised an access violation" (#333 refuses the creation with a message) }
  rc := RunSrc(Q('var c: TCollection; begin try c := TCollection.Create; RI(c.Count); c.Free; except RS(ExceptionParam); end; end.'), Err);
  if rc <> 0 then
    SkipBug(Esc(Err))
  else
    Want((Pos('Access violation', GOut) = 0) and (Pos('access violation', GOut) = 0), GOut);
end;

procedure ChkUnixEpoch;
var
  Data: TPSData;
  Err: string;
begin
  { 86293ed uPSR_dateutils "A TDateTime before 30 December 1899 is negative ... UnixToDateTime(-2209204800) gave noon of the 30th" }
  GHosts := [hDateUtils];
  { the workdir declares the routine with Delphi's second parameter }
  if CompileSrc('begin UnixToDateTime(0); end.', Data, Err) = 0 then
    ExpectRun('var d: TDateTime; begin d := UnixToDateTime(-2209204800); RD(d); end.', '-1.5')
  else
    ExpectRun('var d: TDateTime; begin d := UnixToDateTime(-2209204800, True); RD(d); end.', '-1.5');
end;

procedure PR_OverList(E: TPSExec);
begin
  SetVariantToClass(E.GetVarNo(0), TOverList.Create);
end;

function OnUsesNoStreams(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := False;
  if Name <> 'SYSTEM' then Exit;
  SIRegister_Std(Sender);
  SIRegister_Classes(Sender, False);
  Result := True;
end;

procedure ChkParserNeedsStreams;
var
  C: TPSPascalCompiler;
begin
  { 86293ed "The Classes library registered TParser without streams too, where its constructor ... could not be declared" }
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUsesNoStreams;
    Want(not C.Compile('var p: TParser; begin p := nil; end.'), 'TParser declared without streams');
  finally
    C.Free;
  end;
end;

procedure TableClasses;
begin
  Area('H', '86293ed');
  CurHosts := [hClasses];
  // "TStream.Position and Size are Int64 in Delphi ... were declared to scripts and helped as LongInt"
  R('TStream.Position and Size past 32 bits', 'var H: TStream; begin H.Position := 5000000000; R6(H.Position); R6(H.Size); end.', '5000000000,6000000000');
  Checks[High(Checks)].PreRun := PR_BigStream;
  // "Seek is bound by address through TMemoryStream, whose first Seek is the Int64 one ... a negative offset reached it without its sign"
  R('TMemoryStream.Seek with a negative offset', 'var m: TMemoryStream; begin m := TMemoryStream.Create; m.Size := 8; R6(m.Seek(-1, 2)); m.Free; end.', '7');
  // "TBits.Bits, Delphi's default property, was not the script's, so B[0] was refused"
  R('TBits default property', 'var b: TBits; begin b := TBits.Create; b.Size := 8; b[3] := True; RB(b[3]); b.Free; end.', 'True');
  // "FmCreate is $FF00 from Delphi 2010"
  R('fmCreate has Delphi''s value', 'begin RI(fmCreate); end.', IntToStr(Classes.fmCreate));
  // "With no Create declared, a script's TCollection.Create ... compiled against TObject.Create ... Count or Add raised an access violation"
  P('TCollection.Create: no access violation', ChkCollectionCreate);
  // "Upstream's routine for this (STRINGSTREAMFIX) ... a script's TStringStream.Create('object x end') gave an empty stream"
  R('TStringStream.Create keeps the text', 'var s: TStringStream; begin s := TStringStream.Create("object x end"); RI(s.Size); s.Free; end.', '12');
  // "a script's TParser.Create raised an access violation in the constructor" + "TParser.TokenInt is an Int64"
  R('TParser.Create and TokenInt past 32 bits', 'var m: TStringStream; p: TParser; begin m := TStringStream.Create("123456789012 x"); p := TParser.Create(m); R6(p.TokenInt); p.Free; m.Free; end.', '123456789012');
  // "TParser.Error takes the message as a string on every Delphi version ... declared with an Integer"
  R('TParser.Error raises the message', 'var m: TStringStream; p: TParser; begin m := TStringStream.Create("x"); p := TParser.Create(m); try p.Error("bad"); except RB(Pos("bad", ExceptionParam) > 0); end; p.Free; m.Free; end.', 'True');
  // "The read helper wrote a Delphi Char through a pointer to the script's one-byte Char" (TParser.Token)
  R('TParser.Token into a record field leaves the next field', 'type TR = record c: Char; n: Byte; end; var m: TStringStream; p: TParser; r: TR; begin m := TStringStream.Create("x"); p := TParser.Create(m); r.n := 7; r.c := p.Token; RI(r.n); p.Free; m.Free; end.', '7');
  // "A script Char is one byte ... a script reading the property into a record field had the field after it overwritten"
  R('TStrings.Delimiter into a record field leaves the next field', 'type TR = record c: Char; n: Byte; end; var sl: TStringList; r: TR; begin sl := TStringList.Create; r.n := 7; sl.Delimiter := "x"; r.c := sl.Delimiter; RI(r.n); RS(r.c); sl.Free; end.', '7,x');
  // "A script PChar is a PAnsiChar, and from Delphi 2009 TStrings.SetText takes and GetText returns a PWideChar"
  R('TStrings.SetText through a PChar', 'var sl: TStringList; begin sl := TStringList.Create; sl.SetText("a" + #13#10 + "b"); RI(sl.Count); RS(sl[1]); sl.Free; end.', '2,b');
  R('TStrings.GetText through a PChar', 'var sl: TStringList; p: PChar; s: string; begin sl := TStringList.Create; sl.Add("abc"); p := sl.GetText; s := p; RI(Length(s)); sl.Free; end.', '5');
  // "These members are bound by the address of a virtual method, so a script passes over a descendant's override"
  R('IndexOfName reaches a descendant''s override', 'var H: TStringList; begin RI(H.IndexOfName("x")); end.', '77');
  Checks[High(Checks)].PreRun := PR_OverList;
  R('IndexOfObject reaches a descendant''s override', 'var H: TStringList; begin RI(H.IndexOfObject(nil)); end.', '78');
  Checks[High(Checks)].PreRun := PR_OverList;
  // "From 10.4 Sydney upstream declares CopyFrom with BufferSize, which the script must then pass"
  R('CopyFrom(Source, Count) compiles and copies', 'var a, b: TMemoryStream; begin a := TMemoryStream.Create; b := TMemoryStream.Create; a.Size := 4; a.Position := 0; R6(b.CopyFrom(a, 4)); a.Free; b.Free; end.', '4');
  P('TParser is not declared without streams', ChkParserNeedsStreams);
  CurHosts := [];
  P('UnixToDateTime before the epoch of TDateTime', ChkUnixEpoch);
end;
