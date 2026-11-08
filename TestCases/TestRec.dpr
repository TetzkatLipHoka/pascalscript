program TestRec;

{$APPTYPE CONSOLE}

uses
  SysUtils,
  uPSUtils,
  uPSCompiler,
  uPSRuntime;

type
  TAnsiRec = packed record
    A: AnsiChar;
    N: Integer;
    Buf: array[0..7] of AnsiChar;
    S: AnsiString;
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

procedure FillRec(var r: TAnsiRec);
begin
  r.A := 'X';
  r.N := 42;
  FillChar(r.Buf, SizeOf(r.Buf), 0);
  r.Buf[0] := 'a';
  r.Buf[1] := 'b';
  r.Buf[7] := 'z';
  r.S := 'host';
end;

function CheckRec(const r: TAnsiRec): Boolean;
begin
  Result := (r.A = 'Y') and (r.N = 43) and (r.Buf[0] = 'q') and (r.Buf[7] = 'z')
    and (r.S = 'host!');
  if not Result then
    WriteLn(Format('  CheckRec sah: A=%d N=%d Buf0=%d Buf7=%d S=%s',
      [Ord(r.A), r.N, Ord(r.Buf[0]), Ord(r.Buf[7]), string(r.S)]));
end;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
  begin
    // PascalScript records are always packed; the parser has no 'packed' keyword
    Sender.AddTypeS('TAnsiRec', 'packed record A: AnsiChar; N: Integer; Buf: array[0..7] of AnsiChar; S: AnsiString; end;');
    Sender.AddTypeS('TSysCharSet', 'set of AnsiChar');
    Sender.AddDelphiFunction('procedure Check(b: Boolean; const msg: string)');
    Sender.AddDelphiFunction('procedure FillRec(var r: TAnsiRec)');
    Sender.AddDelphiFunction('function CheckRec(const r: TAnsiRec): Boolean');
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'var'#13#10 +
    '  r, r2: TAnsiRec;'#13#10 +
    '  cs: TSysCharSet;'#13#10 +
    '  ac: AnsiChar;'#13#10 +
    'begin'#13#10 +
    '  FillRec(r);'#13#10 +
    '  Check(r.A = ''X'', ''AnsiChar record field from host'');'#13#10 +
    '  Check(r.N = 42, ''Integer field after AnsiChar (packed offset)'');'#13#10 +
    '  Check((r.Buf[0] = ''a'') and (r.Buf[1] = ''b'') and (r.Buf[7] = ''z''), ''static AnsiChar array field from host'');'#13#10 +
    '  Check(r.S = ''host'', ''AnsiString record field from host'');'#13#10 +
    '  r.A := ''Y'';'#13#10 +
    '  r.N := r.N + 1;'#13#10 +
    '  r.Buf[0] := ''q'';'#13#10 +
    '  r.S := r.S + ''!'';'#13#10 +
    '  r2 := r;'#13#10 +
    '  Check((r2.N = 43) and (r2.S = ''host!'') and (r2.Buf[0] = ''q''), ''script record assign'');'#13#10 +
    '  Check(CheckRec(r), ''record round trip to host'');'#13#10 +
    '  cs := [''a'', ''b'', ''z''];'#13#10 +
    '  ac := ''b'';'#13#10 +
    '  Check(ac in cs, ''AnsiChar in set of AnsiChar'');'#13#10 +
    '  Check(not (''q'' in cs), ''char literal in set of AnsiChar'');'#13#10 +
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
    Exec.RegisterDelphiFunction(@FillRec, 'FILLREC', cdRegister);
    Exec.RegisterDelphiFunction(@CheckRec, 'CHECKREC', cdRegister);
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
