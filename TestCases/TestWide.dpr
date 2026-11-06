program TestWide;

{$APPTYPE CONSOLE}

uses
  SysUtils,
  uPSUtils,
  uPSCompiler,
  uPSRuntime;

procedure Check(b: Boolean; const msg: TbtString);
begin
  if b then
    WriteLn('PASS: ', msg)
  else
  begin
    WriteLn('FAIL: ', msg);
    ExitCode := 1;
  end;
end;

function WLen(p: PWideChar): Integer;
begin
  Result := Length(WideString(p));
end;

function ALen(p: PAnsiChar): Integer;
begin
  Result := Length(AnsiString(p));
end;

function AUp(s: AnsiString): AnsiString;
begin
  Result := UpperCase(string(s));
end;

function ATakeLen(s: AnsiString): Integer;
begin
  Result := Length(s);
end;

function ARes: AnsiString;
begin
  Result := 'xyz';
end;

function SUp(s: TbtString): TbtString;
begin
  Result := TbtString(UpperCase(string(s)));
end;

// Stack-Spill-Faelle (Params ab Position 4 liegen bei cdRegister auf dem Stack;
// Int64/Double erzwingen den Stack-Pfad sogar in fruehen Positionen)
function Sum8(a, b, c, d, e, f, g, h: Integer): Integer;
begin
  Result := a + 10*b + 100*c + 1000*d + 10000*e + 100000*f + 1000000*g + 10000000*h;
end;

function Cat5(const a, b, c, d, e: TbtString): TbtString;
begin
  Result := a + b + c + d + e;
end;

function AddI64(a, b: Int64): Int64;
begin
  Result := a + b;
end;

function AvgD(a, b: Double): Double;
begin
  Result := (a + b) / 2;
end;

function WLen4(a, b, c: Integer; p: PWideChar): Integer;
begin
  Result := a + b + c + Length(WideString(p));
end;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
  begin
    Sender.AddDelphiFunction('procedure Check(b: Boolean; const msg: string)');
    Sender.AddDelphiFunction('function WLen(p: PWideChar): Integer');
    Sender.AddDelphiFunction('function ALen(p: PAnsiChar): Integer');
    Sender.AddDelphiFunction('function AUp(s: AnsiString): AnsiString');
    Sender.AddDelphiFunction('function ATakeLen(s: AnsiString): Integer');
    Sender.AddDelphiFunction('function ARes: AnsiString');
    Sender.AddDelphiFunction('function SUp(s: string): string');
    Sender.AddDelphiFunction('function Sum8(a, b, c, d, e, f, g, h: Integer): Integer');
    Sender.AddDelphiFunction('function Cat5(const a, b, c, d, e: string): string');
    Sender.AddDelphiFunction('function AddI64(a, b: Int64): Int64');
    Sender.AddDelphiFunction('function AvgD(a, b: Double): Double');
    Sender.AddDelphiFunction('function WLen4(a, b, c: Integer; p: PWideChar): Integer');
    Result := True;
  end
  else
    Result := False;
end;

const
  // native mode: Char/string are wide and can hold U+20AC; in ansi mode use
  // an ASCII payload instead (same code paths, mode-appropriate expectations)
  WideChecks =
    '  c := #8364;'#13#10 +
    '  Check(Ord(c) = 8364, ''Char is native WideChar'');'#13#10 +
    '  u := #8364 + ''x'';'#13#10 +
    '  Check(Length(u) = 2, ''string is native UnicodeString'');'#13#10 +
    '  Check(Ord(u[1]) = 8364, ''no ansi data loss in string'');'#13#10;
  AnsiChecks =
    '  c := ''Z'';'#13#10 +
    '  Check(Ord(c) = 90, ''Char ordinal (ansi mode)'');'#13#10 +
    '  u := ''Z'' + ''x'';'#13#10 +
    '  Check(Length(u) = 2, ''string concat length (ansi mode)'');'#13#10 +
    '  Check(Ord(u[1]) = 90, ''string index ord (ansi mode)'');'#13#10;
  Script =
    'var'#13#10 +
    '  ws: WideString;'#13#10 +
    '  p, q: PWideChar;'#13#10 +
    '  np: PChar;'#13#10 +
    '  c: Char;'#13#10 +
    '  s: AnsiString;'#13#10 +
    '  ac: AnsiChar;'#13#10 +
    '  pa: PAnsiChar;'#13#10 +
    '  u: string;'#13#10 +
    '  ba: array of Byte;'#13#10 +
    'begin'#13#10 +
    '  ws := ''Hello'';'#13#10 +
    '  p := ws;'#13#10 +
    '  u := p;'#13#10 +
    '  Check(u = ''Hello'', ''string := PWideChar'');'#13#10 +
    '  s := ''Hello'';'#13#10 +
    '  Check(u = s, ''round trip via PWideChar'');'#13#10 +
    '  ba := ws;'#13#10 +
    '  Check(Length(ba) = 10, ''ByteArray := WideString length'');'#13#10 +
    '  Check((ba[0] = 72) and (ba[1] = 0) and (ba[8] = 111), ''ByteArray := WideString content'');'#13#10 +
    '  Check(WLen(p) = 5, ''extern WLen(PWideChar)'');'#13#10 +
    '  p := q;'#13#10 +
    '  Check(WLen(p) = 0, ''extern WLen(nil PWideChar)'');'#13#10 +
    '%CHARCHECKS%' +
    '  np := u;'#13#10 +
    '  Check(WLen(np) = 2, ''extern WLen(PChar of 2 chars)'');'#13#10 +
    '  Check(Length(s) = 5, ''AnsiString Length'');'#13#10 +
    '  Check(s[2] = ''e'', ''AnsiString index read'');'#13#10 +
    '  ba := s;'#13#10 +
    '  Check(Length(ba) = 5, ''ByteArray := AnsiString is single-byte'');'#13#10 +
    '  Check((ba[0] = 72) and (ba[1] = 101), ''AnsiString byte content'');'#13#10 +
    '  ac := #228;'#13#10 +
    '  Check(Ord(ac) = 228, ''AnsiChar holds byte value'');'#13#10 +
    '  s := s + ac;'#13#10 +
    '  Check(Length(s) = 6, ''AnsiString + AnsiChar concat'');'#13#10 +
    '  pa := s;'#13#10 +
    '  Check(ALen(pa) = 6, ''extern ALen(PAnsiChar)'');'#13#10 +
    '  s[6] := ''!'';'#13#10 +
    '  Check(Length(s) = 6, ''AnsiString StrSet'');'#13#10 +
    '  Check(ATakeLen(s) = 6, ''extern AnsiString value param'');'#13#10 +
    '  Check(Length(ARes) = 3, ''extern AnsiString result'');'#13#10 +
    '  Check(AUp(s) = ''HELLO!'', ''extern AnsiString param+result'');'#13#10 +
    '  Check(SUp(u) = UpperCase(u), ''extern string param+result'');'#13#10 +
    '  s := ws;'#13#10 +
    '  Check(ALen(s) = 5, ''AnsiString := WideString conversion'');'#13#10 +
    '  Check(Sum8(1, 2, 3, 4, 5, 6, 7, 8) = 87654321, ''stack spill: 8 Integer params'');'#13#10 +
    '  Check(Cat5(''a'', ''b'', ''c'', ''d'', ''e'') = ''abcde'', ''stack spill: 5 string params'');'#13#10 +
    '  Check(AddI64(4000000000, 4000000000) = 8000000000, ''stack: Int64 params + result'');'#13#10 +
    '  Check(AvgD(1.5, 2.5) = 2.0, ''stack: Double params + result'');'#13#10 +
    '  p := ws;'#13#10 +
    '  Check(WLen4(1, 2, 3, p) = 11, ''stack spill: PWideChar in position 4'');'#13#10 +
    'end.';

var
  Compiler: TPSPascalCompiler;
  Exec: TPSExec;
  Data: TbtAnsiString;
  Src: TbtString;
  i: Integer;
begin
  Compiler := TPSPascalCompiler.Create;
  try
    Compiler.OnUses := ScriptOnUses;
    if SizeOf(TbtChar) = 2 then
      Src := TbtString(StringReplace(string(Script), '%CHARCHECKS%', string(WideChecks), []))
    else
      Src := TbtString(StringReplace(string(Script), '%CHARCHECKS%', string(AnsiChecks), []));
    if not Compiler.Compile(Src) then
    begin
      for i := 0 to Compiler.MsgCount - 1 do
        WriteLn('COMPILE ERROR: ', Compiler.Msg[i].MessageToString);
      ExitCode := 2;
      Exit;
    end;
    Compiler.GetOutput(Data);
  finally
    Compiler.Free;
  end;

  Exec := TPSExec.Create;
  try
    Exec.RegisterDelphiFunction(@Check, 'CHECK', cdRegister);
    Exec.RegisterDelphiFunction(@WLen, 'WLEN', cdRegister);
    Exec.RegisterDelphiFunction(@ALen, 'ALEN', cdRegister);
    Exec.RegisterDelphiFunction(@AUp, 'AUP', cdRegister);
    Exec.RegisterDelphiFunction(@ATakeLen, 'ATAKELEN', cdRegister);
    Exec.RegisterDelphiFunction(@ARes, 'ARES', cdRegister);
    Exec.RegisterDelphiFunction(@SUp, 'SUP', cdRegister);
    Exec.RegisterDelphiFunction(@Sum8, 'SUM8', cdRegister);
    Exec.RegisterDelphiFunction(@Cat5, 'CAT5', cdRegister);
    Exec.RegisterDelphiFunction(@AddI64, 'ADDI64', cdRegister);
    Exec.RegisterDelphiFunction(@AvgD, 'AVGD', cdRegister);
    Exec.RegisterDelphiFunction(@WLen4, 'WLEN4', cdRegister);
    if not Exec.LoadData(Data) then
    begin
      WriteLn('LOAD ERROR: ', TIFErrorToString(Exec.ExceptionCode, Exec.ExceptionString));
      ExitCode := 3;
      Exit;
    end;
    Exec.RunScript;
    if Exec.ExceptionCode <> erNoError then
    begin
      WriteLn('RUNTIME ERROR: ', TIFErrorToString(Exec.ExceptionCode, Exec.ExceptionString));
      ExitCode := 4;
      Exit;
    end;
    WriteLn('done.');
  finally
    Exec.Free;
  end;
end.
