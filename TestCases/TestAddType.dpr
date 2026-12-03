program TestAddType;

{$APPTYPE CONSOLE}

uses
  SysUtils,
  TypInfo,
  uPSUtils,
  uPSCompiler,
  uPSRuntime;

type
  TFruit = (frApple, frBanana, frCherry);
  TFruits = set of TFruit;
  TIntArr = array of Integer;
  TMyInt = type Integer;
  TMyByte = type Byte;
  TMyDouble = type Double;
  TMyI64 = type Int64;
  TMyU64 = type UInt64;
  TMyAnsiChar = type AnsiChar;
  TMyWChar = type WideChar;
  TMyAnsi = type AnsiString;
  TMyWide = type WideString;
  TMyUni = type UnicodeString;
  TShort = string[20];
  TMyEvent = procedure(A: Integer; var S: string) of object;
  TMyFunc = function(const X: Double): Integer of object;
  TBuf8 = array[0..7] of AnsiChar;
  TInner = packed record
    X, Y: Integer;
  end;
  TFull = packed record
    A: AnsiChar;
    N: Integer;
    Buf: TBuf8; // a named type: anonymous array fields have no RTTI

    D: Double;
    Fr: TFruit;
    S: string;
    Inner: TInner;
    Arr: TIntArr;
  end;
  TBad = record // not packed: padding between B and D, aligned as here since bytecode build 24
    B: Byte;
    D: Double;
  end;
  TAnon = packed record
    Buf: array[0..3] of Byte; // an anonymous field type: no RTTI
  end;

var
  GBadRejected: Boolean = False;
  GAnonRejected: Boolean = False;

procedure FillFull(var r: TFull);
begin
  r.A := 'Q';
  r.N := 123;
  FillChar(r.Buf, SizeOf(r.Buf), 0);
  r.Buf[0] := 'a';
  r.Buf[7] := 'z';
  r.D := 2.5;
  r.Fr := frCherry;
  r.S := 'txt';
  r.Inner.X := 11;
  r.Inner.Y := 22;
  SetLength(r.Arr, 2);
  r.Arr[0] := 8;
  r.Arr[1] := 9;
end;

procedure FillBad(var r: TBad);
begin
  r.B := 7;
  r.D := 1.5;
end;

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

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
  begin
    Sender.AddDelphiFunction('procedure Check(b: Boolean; const msg: string)');
    // the set first: registers TFruit along with it
    Sender.AddType(TypeInfo(TFruits));
    Sender.AddType(TypeInfo(TIntArr));
    Sender.AddType(TypeInfo(TMyInt));
    Sender.AddType(TypeInfo(TMyByte));
    Sender.AddType(TypeInfo(TMyDouble));
    Sender.AddType(TypeInfo(TMyI64));
    Sender.AddType(TypeInfo(TMyU64));
    Sender.AddType(TypeInfo(TMyAnsiChar));
    Sender.AddType(TypeInfo(TMyWChar));
    Sender.AddType(TypeInfo(TMyAnsi));
    Sender.AddType(TypeInfo(TMyWide));
    Sender.AddType(TypeInfo(TMyUni));
    Sender.AddType(TypeInfo(TShort));
    Sender.AddType('TMyVar', TypeInfo(Variant)); // expliziter Name (Alias)
    Sender.AddType(TypeInfo(TMyEvent));
    Sender.AddType(TypeInfo(TMyFunc));
    Sender.AddType(TypeInfo(TFull)); // tkRecord: registers TInner along with it
    try
      Sender.AddType(TypeInfo(TBad));
    except
      on EPSCompilerException do
        GBadRejected := True;
    end;
    try
      Sender.AddType(TypeInfo(TAnon));
    except
      on EPSCompilerException do
        GAnonRejected := True;
    end;
    Sender.AddDelphiFunction('procedure FillFull(var r: TFull)');
    Sender.AddDelphiFunction('procedure FillBad(var r: TBad)');
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'procedure H(A: Integer; var S: string);'#13#10 +
    'begin'#13#10 +
    '  S := ''h'';'#13#10 +
    'end;'#13#10 +
    'var'#13#10 +
    '  f: TFruit;'#13#10 +
    '  fs: TFruits;'#13#10 +
    '  ia: TIntArr;'#13#10 +
    '  mi: TMyInt;'#13#10 +
    '  mb: TMyByte;'#13#10 +
    '  md: TMyDouble;'#13#10 +
    '  i6: TMyI64;'#13#10 +
    '  u6: TMyU64;'#13#10 +
    '  ac: TMyAnsiChar;'#13#10 +
    '  wc: TMyWChar;'#13#10 +
    '  an: TMyAnsi;'#13#10 +
    '  ws: TMyWide;'#13#10 +
    '  un: TMyUni;'#13#10 +
    '  sh: TShort;'#13#10 +
    '  v: TMyVar;'#13#10 +
    '  ev: TMyEvent;'#13#10 +
    '  r: TFull;'#13#10 +
    '  b: TBad;'#13#10 +
    '  s: string;'#13#10 +
    'begin'#13#10 +
    '  f := frBanana;'#13#10 +
    '  Check(Ord(f) = 1, ''tkEnumeration'');'#13#10 +
    '  fs := [frApple, frCherry];'#13#10 +
    '  Check((frApple in fs) and not (frBanana in fs), ''tkSet with its element type registered along'');'#13#10 +
    '  SetLength(ia, 2);'#13#10 +
    '  ia[0] := 5;'#13#10 +
    '  ia[1] := 7;'#13#10 +
    '  Check(ia[0] + ia[1] = 12, ''tkDynArray'');'#13#10 +
    '  mi := 42;'#13#10 +
    '  mb := 250;'#13#10 +
    '  Check((mi = 42) and (mb = 250), ''tkInteger (S32/U8)'');'#13#10 +
    '  md := 1.5;'#13#10 +
    '  Check(md = 1.5, ''tkFloat'');'#13#10 +
    '  i6 := 4000000000;'#13#10 +
    '  u6 := 5;'#13#10 +
    '  Check((i6 = 4000000000) and (u6 = 5), ''tkInt64 signed/unsigned'');'#13#10 +
    '  ac := ''x'';'#13#10 +
    '  an := ''abc'';'#13#10 +
    '  Check((ac = ''x'') and (Length(an) = 3), ''tkChar/tkLString'');'#13#10 +
    '  wc := ''y'';'#13#10 +
    '  ws := ''wide'';'#13#10 +
    '  un := ''uni'';'#13#10 +
    '  Check((wc = ''y'') and (ws = ''wide'') and (un = ''uni''), ''tkWChar/tkWString/tkUString'');'#13#10 +
    '  sh := ''short'';'#13#10 +
    '  Check(sh = ''short'', ''tkString (ShortString->AnsiString)'');'#13#10 +
    '  v := 7;'#13#10 +
    '  Check(v = 7, ''tkVariant with an explicit name'');'#13#10 +
    '  ev := @H;'#13#10 +
    '  s := '''';'#13#10 +
    '  ev(3, s);'#13#10 +
    '  Check(s = ''h'', ''tkMethod (Signatur aus RTTI, aufrufbar)'');'#13#10 +
    '  FillFull(r);'#13#10 +
    '  Check((r.A = ''Q'') and (r.N = 123), ''tkRecord: AnsiChar/Integer-Offsets'');'#13#10 +
    '  Check((r.Buf[0] = ''a'') and (r.Buf[7] = ''z''), ''tkRecord: inline static array field'');'#13#10 +
    '  Check((r.D = 2.5) and (r.Fr = frCherry), ''tkRecord: Double/Enum-Offsets'');'#13#10 +
    '  Check(r.S = ''txt'', ''tkRecord: string field'');'#13#10 +
    '  Check((r.Inner.X = 11) and (r.Inner.Y = 22), ''tkRecord: nested record (rekursiv)'');'#13#10 +
    '  Check(r.Arr[0] + r.Arr[1] = 17, ''tkRecord: dynarray field'');'#13#10 +
    '  FillBad(b);'#13#10 +
    '  Check((b.B = 7) and (b.D = 1.5) and (SizeOf(b) = 16), ''tkRecord with a gap: the offsets and size of Delphi'');'#13#10 +
    'end.';

var
  Compiler: TPSPascalCompiler;
  Exec: TPSExec;
  Data: TbtAnsiString;
  i: Integer;
begin
  Compiler := TPSPascalCompiler.Create;
  try
    Compiler.OnUses := ScriptOnUses;
    if not Compiler.Compile(Script) then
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
    Exec.RegisterDelphiFunction(@FillFull, 'FILLFULL', cdRegister);
    Exec.RegisterDelphiFunction(@FillBad, 'FILLBAD', cdRegister);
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
  Check(not GBadRejected, 'a record with gaps accepted via RTTI');
  Check(GAnonRejected, 'an anonymous field type refused via RTTI (a clear message)');
end.
