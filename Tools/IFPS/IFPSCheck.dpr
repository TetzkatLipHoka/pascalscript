program IFPSCheck;

{ The checks of the IFPS toolkit.
    IFPSCheck [-fixtures <dir>] [-corpus <dir>] [-fuzz <n>]
  Round trips: bytes -> model -> bytes and bytes -> text -> model -> bytes must give the bytes, the second text the
  first. On scripts compiled here, on IFPSTools.NET's test files (-fixtures; their texts must assemble to their
  files) and on every file of a directory (-corpus: MegaSuite -bcdump <dir> writes one). Then bytecode made
  malformed through the model, saved by its writer, goes to TPSExec.LoadData: LoadData has to refuse what breaks
  the format's rules and must never crash; such a case is a FINDING, it does not fail this program. -fuzz 0 leaves
  that out, -fuzz n tries every n-th case. }

{$APPTYPE CONSOLE}
{$IFDEF FPC}{$MODE DELPHI}{$ENDIF}

uses
  SysUtils, Classes, uPSUtils, uPSCompiler, uPSRuntime, uPSC_std, uPSC_classes, uPSC_dll,
  IFPSLib, IFPSText;

var
  GChecks: Integer = 0;
  GFails: Integer = 0;
  GFindings: Integer = 0;
  GFuzzCases: Integer = 0;
  GFuzzRefused: Integer = 0;
  GFuzzStep: Integer = 1;
  GRawBodies: Integer = 0;

procedure Fail(const What: string);
begin
  Inc(GFails);
  WriteLn('FAIL ', What);
end;

function ToBytes(const S: TbtAnsiString): TIFPSBytes;
begin
  Result := nil;
  SetLength(Result, Length(S));
  if Length(S) > 0 then
    Move(S[1], Result[0], Length(S));
end;

function ToAnsi(const B: TIFPSBytes): TbtAnsiString;
begin
  SetLength(Result, Length(B));
  if Length(B) > 0 then
    Move(B[0], Result[1], Length(B));
end;

{ bytes -> model -> bytes, bytes -> text -> model -> bytes -> text; the Char and Extended sizes found are checked
  when known (0: not) }
procedure RoundTrip(const Name: string; const B: TIFPSBytes; aCharSize, aExtSize: Integer);
var
  i: Integer;
  S, S2: TIFPSScript;
  T, T2: AnsiString;
begin
  Inc(GChecks);
  S := nil;
  S2 := nil;
  try
    try
      S := IFPSLoad(B);
      if (aCharSize <> 0) and (S.CharSize <> aCharSize) then
        Fail(Format('%s: read as Char %d, is %d', [Name, S.CharSize, aCharSize]));
      if (aExtSize <> 0) and (S.ExtSize <> aExtSize) then
        Fail(Format('%s: read as Extended %d, is %d', [Name, S.ExtSize, aExtSize]));
      if not IFPSSameBytes(S.Save, B) then
        Fail(Name + ': saved unchanged, the bytes differ');
      for i := 0 to High(S.Functions) do
        if Length(S.Functions[i].RawCode) > 0 then
        begin
          Inc(GRawBodies);
          WriteLn('raw body: ', Name, ' function ', i, ': ', S.Functions[i].RawError);
        end;
      T := IFPSDisassemble(S);
      S2 := IFPSAssemble(T);
      if not IFPSSameBytes(S2.Save, B) then
        Fail(Name + ': disassembled and assembled, the bytes differ');
      T2 := IFPSDisassemble(S2);
      if T2 <> T then
        Fail(Name + ': the second text differs');
    except
      on E: Exception do
        Fail(Name + ': ' + E.ClassName + ': ' + E.Message);
    end;
  finally
    S.Free;
    S2.Free;
  end;
end;

{ ---- scripts compiled here ---- }

function CheckUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := Name = 'SYSTEM';
  if not Result then
    Exit;
  SIRegister_Std(Sender);
  SIRegister_Classes(Sender, True);
  RegisterDll_Compiletime(Sender);
  with Sender.AddAttributeType do
  begin
    OrgName := 'AInt';
    with AddField do
    begin
      FieldOrgName := 'v';
      FieldType := Sender.FindType('Integer');
    end;
  end;
  with Sender.AddAttributeType do
  begin
    OrgName := 'AStr';
    with AddField do
    begin
      FieldOrgName := 'v';
      FieldType := Sender.FindType('string');
    end;
  end;
  with Sender.AddAttributeType do
  begin
    OrgName := 'AExt';
    with AddField do
    begin
      FieldOrgName := 'v';
      FieldType := Sender.FindType('Extended');
    end;
  end;
  Sender.AddDelphiFunction('procedure Report(const s: string)');
end;

const
  Scripts: array[0..4] of TbtString = (
    { types, constants, attributes }
    'type' + #10 +
    '  TRec = record a: Byte; b: Integer; c: Double; end;' + #10 +
    '  TPRec = packed record a: Byte; b: Integer; end;' + #10 +
    '  TVar = record case k: Integer of 0: (i: Integer); 1: (d: Double; e: Byte); end;' + #10 +
    '  TEnum = (eA, eB, eC = 5);' + #10 +
    '  TSet = set of TEnum;' + #10 +
    '  TBytes2 = set of Byte;' + #10 +
    '  TArr = array[2..5] of string;' + #10 +
    '  TDyn = array of Integer;' + #10 +
    '  [AInt(7)] TTagged = record x: Integer; end;' + #10 +
    '  [AStr(''tag'')] TNamed = Integer;' + #10 +
    '  TProc = procedure(a: Integer; var b: string; const c: Double);' + #10 +
    'var r: TRec; p: TPRec; v: TVar; s: TSet; bs: TBytes2; a: TArr; d: TDyn; t: TTagged;' + #10 +
    '  e: Extended; c: Currency; i64: Int64; u64: UInt64; sg: Single; db: Double;' + #10 +
    '  ws: WideString; us: UnicodeString; ac: AnsiChar; ch: Char; wc: WideChar; an: AnsiString; st: string;' + #10 +
    '  pr: TProc; vr: Variant; b8: Byte; s8: ShortInt; w16: Word; s16: SmallInt; c32: Cardinal;' + #10 +
    '[AExt(2.5)] procedure Proc1(a: Integer; var b: string; const c: Double); begin b := b + IntToStr(a); end;' + #10 +
    'begin' + #10 +
    '  e := 3.14159265358979; c := -12.3456; sg := 1.5; db := 0.1; i64 := -9223372036854775807; u64 := 9223372036854775807; u64 := u64 * 2 + 1;' + #10 +
    '  s := [eA, eC]; bs := [0, 7, 255]; r.c := 1E300; p.a := 200; v.d := 2.5; a[3] := ''x''; SetLength(d, 3); d[2] := 4;' + #10 +
    '  ws := ''w'' + #$263A; us := ''u'' + #$1F600; ac := ''x''; ch := #9; wc := #$263A; an := ''ansi'' + #200; st := ''"q"\'';' + #10 +
    '  pr := @Proc1; st := ''''; pr(1, st, 2.0); vr := 5; vr := vr div 2; b8 := 255; s8 := -128; w16 := 65535; s16 := -32768;' + #10 +
    '  c32 := 4294967295; e := e / 3; db := 5e-324; sg := 3.4e38; t.x := Ord(eC);' + #10 +
    '  Report(st);' + #10 +
    'end.',
    { control flow, exceptions, goto }
    'function F(x: Integer): Integer;' + #10 +
    'var i, j: Integer;' + #10 +
    'label L1, L2;' + #10 +
    'begin' + #10 +
    '  Result := 0; j := 0;' + #10 +
    '  for i := 1 to x do begin' + #10 +
    '    try' + #10 +
    '      if i mod 3 = 0 then Continue;' + #10 +
    '      if i > 7 then Break;' + #10 +
    '      Result := Result + i;' + #10 +
    '    finally' + #10 +
    '      Inc(j);' + #10 +
    '    end;' + #10 +
    '  end;' + #10 +
    '  while j > 0 do begin Dec(j); if j = 2 then goto L1; end;' + #10 +
    '  L1: repeat Inc(j) until j > 4;' + #10 +
    '  case j of 1: Result := 1; 2..4: Result := 2; else Result := Result + 1; end;' + #10 +
    '  try try RaiseException(erCustomError, ''x''); except Result := -Result; end; finally j := 0; end;' + #10 +
    '  try j := 1 div j; except Result := Result + 1; end;' + #10 +
    '  if (x > 0) and not (x = 5) or (x xor 3 = 1) then goto L2;' + #10 +
    '  Result := Result shl 2 shr 1;' + #10 +
    '  L2:' + #10 +
    'end;' + #10 +
    'begin Report(IntToStr(F(10))); end.',
    { classes, dll imports, var/out/const parameters, overloads }
    'function GetTickCount: Cardinal; external ''GetTickCount@kernel32.dll stdcall'';' + #10 +
    'function Beep(f, d: Cardinal): LongBool; external ''Beep@kernel32.dll stdcall delayload'';' + #10 +
    'procedure V(var a: Integer; out b: string; const c: Extended); begin a := a + 1; b := FloatToStr(c); end;' + #10 +
    'function O(a: Integer): Integer; overload; begin Result := a; end;' + #10 +
    'function O(const a: string): Integer; overload; begin Result := Length(a); end;' + #10 +
    'var L: TStringList; i: Integer; s: string; ob: TObject;' + #10 +
    'begin' + #10 +
    '  L := TStringList.Create;' + #10 +
    '  try' + #10 +
    '    L.Add(''a''); L.Add(''b''); L.Sorted := True; i := L.Count; s := L.Text;' + #10 +
    '    ob := L; if ob is TStringList then i := i + TStringList(ob).Count;' + #10 +
    '    V(i, s, 1.25); i := i + O(3) + O(''abc'');' + #10 +
    '  finally' + #10 +
    '    L.Free;' + #10 +
    '  end;' + #10 +
    '  if i < 0 then i := GetTickCount;' + #10 +
    '  Report(s);' + #10 +
    'end.',
    { nothing but the main proc }
    'begin end.',
    { strings and chars of every kind, compared and joined }
    'var a: AnsiString; w: WideString; u: UnicodeString; c: Char; ac: AnsiChar; wc: WideChar; p: PChar; s: string;' + #10 +
    'begin' + #10 +
    '  a := ''abc''; w := ''def''; u := ''ghi'' + #$10000; c := ''c''; ac := #255; wc := #$FFFF; s := a + w + u + c + ac + wc;' + #10 +
    '  if (s = ''x'') or (a < w) or (c in [''a''..''z'']) then s := Copy(s, 2, 3);' + #10 +
    '  p := ''pchar''; s := s + p; s := s + #0#1#13#10#9''\"'';' + #10 +
    '  Report(s);' + #10 +
    'end.');

procedure CheckScripts;
var
  i: Integer;
  C: TPSPascalCompiler;
  lData: TbtAnsiString;
begin
  for i := 0 to High(Scripts) do
  begin
    C := TPSPascalCompiler.Create;
    try
      C.OnUses := CheckUses;
      if not C.Compile(Scripts[i]) then
      begin
        Inc(GChecks);
        if C.MsgCount > 0 then
          Fail(Format('script %d does not compile: %s', [i, string(C.Msg[0].MessageToString)]))
        else
          Fail(Format('script %d does not compile', [i]));
        Continue;
      end;
      C.GetOutput(lData);
    finally
      C.Free;
    end;
    { Extended is known from script 0, which has such a constant }
    if i = 0 then
      RoundTrip(Format('script %d', [i]), ToBytes(lData), SizeOf(TbtChar), SizeOf(Extended))
    else
      RoundTrip(Format('script %d', [i]), ToBytes(lData), SizeOf(TbtChar), 0);
  end;
end;

{ ---- IFPSTools.NET's files ---- }

procedure CheckFixtures(const Dir: string);
const
  cNames: array[0..3] of string = ('CompiledCode', 'CompiledCode_v22', 'CompiledCode_float80', 'TestIsInsn');
var
  i: Integer;
  B, T: TIFPSBytes;
  S: TIFPSScript;
  lText: AnsiString;
begin
  for i := 0 to High(cNames) do
  begin
    B := IFPSReadFile(IncludeTrailingPathDelimiter(Dir) + cNames[i] + '.bin');
    RoundTrip(cNames[i], B, 1, 10);
    { their text, but for the build 22 one: it reads the DelayLoad byte of a DLL import as the result }
    if i = 1 then
      Continue;
    Inc(GChecks);
    T := IFPSReadFile(IncludeTrailingPathDelimiter(Dir) + cNames[i] + '.txt');
    lText := ToAnsi(T);
    try
      S := IFPSAssemble(lText);
      try
        if not IFPSSameBytes(S.Save, B) then
          Fail(cNames[i] + '.txt: assembled, the bytes differ from the file');
      finally
        S.Free;
      end;
    except
      on E: Exception do
        Fail(cNames[i] + '.txt: ' + E.Message);
    end;
  end;
end;

{ ---- a directory of bytecode files ---- }

procedure CheckCorpus(const Dir: string);
var
  R: TSearchRec;
  n: Integer;
begin
  n := 0;
  if FindFirst(IncludeTrailingPathDelimiter(Dir) + '*.bin', faAnyFile, R) = 0 then
  begin
    repeat
      RoundTrip(R.Name, IFPSReadFile(IncludeTrailingPathDelimiter(Dir) + R.Name), 0, 0);
      Inc(n);
    until FindNext(R) <> 0;
    FindClose(R);
  end;
  WriteLn('corpus: ', n, ' files, ', GRawBodies, ' bodies kept as raw code');
  if n = 0 then
    Fail('no files in ' + Dir);
end;

{ ---- malformed bytecode for LoadData ---- }

type
  TFuzzExec = class(TPSExec)
  public
    function ImportProc(const Name: ShortString; proc: TPSExternalProcRec): Boolean; override;
  end;

function TFuzzExec.ImportProc(const Name: ShortString; proc: TPSExternalProcRec): Boolean;
begin
  Result := True;   { every import is there: the load goes on behind the functions }
end;

const
  Interesting: array[0..17] of Cardinal = (0, 1, 2, 3, 4, 255, 256, 257, $FFFF, $10000, $3FFFFFFF, $40000000,
    $40000001, $7FFFFFFF, $80000000, $FFFFFFFE, $FFFFFFFF, 1048577);

{ a byte string of a kind: empty, long, every byte, a declaration's start }
function Pattern(Kind, CharSize: Integer): TIFPSBytes;
var
  s: AnsiString;
  i: Integer;
begin
  case Kind of
    0: s := '';
    1: s := StringOfChar(AnsiChar('A'), 255);
    2: s := StringOfChar(AnsiChar('B'), 256);
    3: s := StringOfChar(AnsiChar('C'), 5000);
    4: begin SetLength(s, 256); for i := 1 to 256 do s[i] := AnsiChar(i - 1); end;
    5: s := 'dll:';
    6: s := 'dll:k.dll'#0'Proc';
    7: s := 'dll:k.dll'#0'Proc'#0;
    8: s := 'dll:k.dll'#0'Proc'#0#3#1#1#1#0#1#2#3#255;
    9: s := 'class:';
    10: s := 'class:+';
    11: s := 'class:X|Y|';
    12: s := 'class:X|Y@|'#255#255#255#255;
    13: s := 'intf:.';
    14: s := 'intf:.'#255#255#255#255#1;
    15: s := 'intf:.'#1#0#0#0#3#1#0#1#2;
    16: s := #1;
    17: s := #1#9#9#9;
    18: s := '-1';
    19: s := '-1 @999999 !-3 #0';
    20: s := '99999';
    21: s := 'x y z';
  else
    s := StringOfChar(AnsiChar(#0), 7);
  end;
  Result := nil;
  SetLength(Result, Length(s) * CharSize);
  for i := 1 to Length(s) do
    Result[(i - 1) * CharSize] := Ord(s[i]);
end;

const
  PatternCount = 23;

procedure LoadCase(const Base: TIFPSBytes; const Tag: string; aMustRefuse: Boolean; Mutate: Integer; A, B: Integer);
var
  S: TIFPSScript;
  lOut: TIFPSBytes;
  E: TFuzzExec;
  lOk: Boolean;
  i: Integer;
  T: TIFPSType;
  F: TIFPSFunction;
begin
  Inc(GFuzzCases);
  if GFuzzCases mod GFuzzStep <> 0 then
    Exit;
  S := IFPSLoad(Base);
  try
    try
      case Mutate of
        { the header }
        0: S.Version := Cardinal(A);
        1: S.MainProc := Interesting[A];
        2: S.ImportSize := Interesting[A];
        { a type }
        10: S.Types[A].BaseType := B;
        11: S.Types[A].ElemType := Interesting[B];
        12: S.Types[A].Size := Interesting[B];
        13: S.Types[A].Start := Interesting[B];
        14: if Length(S.Types[A].Fields) > 0 then S.Types[A].Fields[0] := Interesting[B] else Exit;
        15: S.Types[A].Fields := nil;
        16: S.Types[A].Layout := Interesting[B];
        17:
          begin
            T := S.Types[A];
            T.Layout := 2 + Cardinal(B and 1);
            SetLength(T.Variants, (B div 2) mod 9);
            for i := 0 to High(T.Variants) do
              T.Variants[i] := Interesting[(B * 7 + i * 5) mod Length(Interesting)];
          end;
        18: S.Types[A].Name := Pattern(B, S.CharSize);
        19:
          begin
            S.Types[A].Exported := True;
            S.Types[A].ExportName := Pattern(B, S.CharSize);
          end;
        20:
          begin
            T := S.Types[A];
            SetLength(T.Attributes, 1);
            T.Attributes[0].Name := Pattern(1, S.CharSize);
            SetLength(T.Attributes[0].Values, 1);
            T.Attributes[0].Values[0].TypeNo := Interesting[B];
            T.Attributes[0].Values[0].Data := Pattern(B mod PatternCount, 1);
          end;
        { a function }
        30: S.Functions[A].Flags := B;
        31:
          begin
            S.Functions[A].Flags := S.Functions[A].Flags or 2;
            S.Functions[A].Decl := Pattern(B, S.CharSize);
          end;
        32: S.Functions[A].Name := Pattern(B, S.CharSize);
        33: S.Functions[A].Code := nil;
        34:
          begin
            F := S.Functions[A];
            F.Flags := F.Flags or 4;
            SetLength(F.Attributes, 1);
            F.Attributes[0].Name := Pattern(B mod 4, S.CharSize);
            SetLength(F.Attributes[0].Values, 1);
            F.Attributes[0].Values[0].TypeNo := (Cardinal(B) * 2654435761) mod Cardinal(Length(S.Types) + 3);
            F.Attributes[0].Values[0].Data := Pattern(B mod PatternCount, 1);
          end;
        { a global }
        40: S.Globals[A].TypeNo := Interesting[B];
        41:
          begin
            S.Globals[A].Flags := 1;
            S.Globals[A].Name := Pattern(B, S.CharSize);
          end;
        42: S.Globals[A].Flags := B;
        43: S.Globals[A].TypeNo := Cardinal(B);   { each type as a global's: a large one is refused, not allocated }
      end;
      lOut := S.Save;
    except
      Exit;   { the writer cannot write it }
    end;
  finally
    S.Free;
  end;
  E := TFuzzExec.Create;
  try
    try
      lOk := E.LoadData(ToAnsi(lOut));
      if not lOk then
      begin
        Inc(GFuzzRefused);
        if Mutate < 0 then
        begin
          Inc(GFindings);
          WriteLn('FINDING ', Tag, ': LoadData refuses it: ', string(TIFErrorToString(E.ExceptionCode, E.ExceptionString)));
        end;
      end
      else if aMustRefuse then
      begin
        Inc(GFindings);
        WriteLn('FINDING ', Tag, ': LoadData accepts it');
      end;
    except
      on X: Exception do
      begin
        Inc(GFindings);
        WriteLn('FINDING ', Tag, ': ', X.ClassName, ' out of LoadData: ', X.Message);
      end;
    end;
  finally
    try
      E.Free;
    except
      on X: Exception do
      begin
        Inc(GFindings);
        WriteLn('FINDING ', Tag, ': ', X.ClassName, ' out of TPSExec.Free: ', X.Message);
      end;
    end;
  end;
end;

procedure Fuzz(const Name: string; const Base: TIFPSBytes);
var
  S: TIFPSScript;
  nT, nF, nG, a, b: Integer;
  lT: TIFPSType;
begin
  S := IFPSLoad(Base);
  try
    nT := Length(S.Types);
    nF := Length(S.Functions);
    nG := Length(S.Globals);
    { the runtime reads its own Char and Extended: a file of others is not its }
    if (S.CharSize = SizeOf(TbtChar)) and (S.ExtSize = SizeOf(Extended)) then
      LoadCase(Base, Name + ' unchanged', False, -1, 0, 0);
    for b := 10 to 26 do
      LoadCase(Base, Format('%s version %d', [Name, b]), (b < PSLowBuildSupport) or (b > PSCurrentBuildNo), 0, b, 0);
    for b := 0 to High(Interesting) do
    begin
      LoadCase(Base, Format('%s main proc %u', [Name, Interesting[b]]),
        (Interesting[b] <> $FFFFFFFF) and (Interesting[b] >= Cardinal(nF)), 1, b, 0);
      LoadCase(Base, Format('%s import size %u', [Name, Interesting[b]]), False, 2, b, 0);
    end;
    for a := 0 to nT - 1 do
    begin
      lT := S.Types[a];
      for b := 0 to 35 do
        LoadCase(Base, Format('%s type %d base %d', [Name, a, b]),
          (b = 0) or (b = 15) or (b = 27) or (b > 33), 10, a, b);
      { 127 the highest: the top bit of the byte is the export flag }
      LoadCase(Base, Format('%s type %d base %d', [Name, a, 127]), True, 10, a, 127);
      for b := 0 to High(Interesting) do
      begin
        if (lT.BaseType = btArray) or (lT.BaseType = btStaticArray) then
          LoadCase(Base, Format('%s type %d element %u', [Name, a, Interesting[b]]),
            Interesting[b] >= Cardinal(a), 11, a, b);
        if lT.BaseType = btStaticArray then
        begin
          LoadCase(Base, Format('%s type %d length %u', [Name, a, Interesting[b]]), Interesting[b] > MaxInt div 4, 12, a, b);
          LoadCase(Base, Format('%s type %d start %u', [Name, a, Interesting[b]]), False, 13, a, b);
        end;
        if lT.BaseType = btSet then
          LoadCase(Base, Format('%s type %d bits %u', [Name, a, Interesting[b]]), Interesting[b] > 256, 12, a, b);
        if lT.BaseType = btRecord then
        begin
          LoadCase(Base, Format('%s type %d field %u', [Name, a, Interesting[b]]), Interesting[b] >= Cardinal(a), 14, a, b);
          if S.Version >= 24 then
            LoadCase(Base, Format('%s type %d layout %u', [Name, a, Interesting[b]]), Interesting[b] > 3, 16, a, b);
        end;
        LoadCase(Base, Format('%s type %d attribute of type %u', [Name, a, Interesting[b]]),
          Interesting[b] > Cardinal(a), 20, a, b);
      end;
      if lT.BaseType = btRecord then
      begin
        LoadCase(Base, Format('%s type %d no fields', [Name, a]), True, 15, a, 0);
        if S.Version >= 24 then
          for b := 0 to 40 do
            LoadCase(Base, Format('%s type %d variant structure %d', [Name, a, b]), False, 17, a, b);
      end;
      for b := 0 to PatternCount - 1 do
      begin
        if (lT.BaseType = btClass) or (lT.BaseType = btProcPtr) then
          LoadCase(Base, Format('%s type %d name pattern %d', [Name, a, b]), False, 18, a, b);
        LoadCase(Base, Format('%s type %d export name pattern %d', [Name, a, b]), False, 19, a, b);
      end;
    end;
    for a := 0 to nF - 1 do
    begin
      for b := 0 to 7 do
        LoadCase(Base, Format('%s function %d flags %d', [Name, a, b]), False, 30, a, b);
      for b := 0 to PatternCount - 1 do
      begin
        LoadCase(Base, Format('%s function %d declaration pattern %d', [Name, a, b]), False, 31, a, b);
        LoadCase(Base, Format('%s function %d name pattern %d', [Name, a, b]), False, 32, a, b);
      end;
      for b := 0 to 40 do
        LoadCase(Base, Format('%s function %d attribute %d', [Name, a, b]), False, 34, a, b);
      if not S.Functions[a].External then
        LoadCase(Base, Format('%s function %d no code', [Name, a]), True, 33, a, 0);
    end;
    for a := 0 to nG - 1 do
    begin
      for b := 0 to High(Interesting) do
        LoadCase(Base, Format('%s global %d type %u', [Name, a, Interesting[b]]), Interesting[b] >= Cardinal(nT), 40, a, b);
      for b := 0 to nT - 1 do
        LoadCase(Base, Format('%s global %d type %d', [Name, a, b]), False, 43, a, b);
      for b := 0 to PatternCount - 1 do
        LoadCase(Base, Format('%s global %d name pattern %d', [Name, a, b]), False, 41, a, b);
      for b := 0 to 7 do
        LoadCase(Base, Format('%s global %d flags %d', [Name, a, b]), False, 42, a, b);
    end;
  finally
    S.Free;
  end;
end;

procedure FuzzAll(const Fixtures: string);
var
  i: Integer;
  C: TPSPascalCompiler;
  lData: TbtAnsiString;
begin
  for i := 0 to High(Scripts) do
  begin
    C := TPSPascalCompiler.Create;
    try
      C.OnUses := CheckUses;
      if not C.Compile(Scripts[i]) then
        Continue;
      C.GetOutput(lData);
    finally
      C.Free;
    end;
    Fuzz(Format('script %d', [i]), ToBytes(lData));
  end;
  if Fixtures <> '' then
  begin
    Fuzz('CompiledCode_v22', IFPSReadFile(IncludeTrailingPathDelimiter(Fixtures) + 'CompiledCode_v22.bin'));
    Fuzz('CompiledCode_float80', IFPSReadFile(IncludeTrailingPathDelimiter(Fixtures) + 'CompiledCode_float80.bin'));
  end;
  WriteLn(Format('fuzz: %d cases, %d tried, %d refused', [GFuzzCases, GFuzzCases div GFuzzStep, GFuzzRefused]));
end;

var
  i: Integer;
  lFixtures, lCorpus: string;
begin
  lFixtures := '';
  lCorpus := '';
  i := 1;
  while i <= ParamCount do
  begin
    if ParamStr(i) = '-fixtures' then
    begin
      Inc(i);
      lFixtures := ParamStr(i);
    end
    else if ParamStr(i) = '-corpus' then
    begin
      Inc(i);
      lCorpus := ParamStr(i);
    end
    else if ParamStr(i) = '-fuzz' then
    begin
      Inc(i);
      GFuzzStep := StrToInt(ParamStr(i));
    end;
    Inc(i);
  end;
  CheckScripts;
  if lFixtures <> '' then
    CheckFixtures(lFixtures);
  if lCorpus <> '' then
    CheckCorpus(lCorpus);
  if GFuzzStep > 0 then
    FuzzAll(lFixtures);
  WriteLn(Format('Checks: %d  Fails: %d  Findings: %d', [GChecks, GFails, GFindings]));
  if GFails > 0 then
    ExitCode := 1;
end.
