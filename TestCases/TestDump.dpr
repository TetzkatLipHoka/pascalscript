program TestDump;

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

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
  begin
    Sender.AddTypeS('TRec', 'record A: Integer; B: string; end;');
    Sender.AddTypeS('TByteSet', 'set of Byte');
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'var'#13#10 +
    '  I: Integer;'#13#10 +
    '  U: string;'#13#10 +
    '  A: AnsiString;'#13#10 +
    '  AC: AnsiChar;'#13#10 +
    '  WS: WideString;'#13#10 +
    '  BA: array of Byte;'#13#10 +
    '  R: TRec;'#13#10 +
    '  BS: TByteSet;'#13#10 +
    '  PA: PAnsiChar;'#13#10 +
    '  PW: PWideChar;'#13#10 +
    '  V: Variant;'#13#10 +
    '  D: Double;'#13#10 +
    'begin'#13#10 +
    '  I := 42;'#13#10 +
    '  U := ''Hi'';'#13#10 +
    '  A := ''abc'';'#13#10 +
    '  AC := ''x'';'#13#10 +
    '  WS := ''wide'';'#13#10 +
    '  BA := [1, 2, 3];'#13#10 +
    '  R.A := 7;'#13#10 +
    '  R.B := ''f'';'#13#10 +
    '  BS := [1, 3, 200];'#13#10 +
    '  A := ''pdata'';'#13#10 +
    '  PA := A;'#13#10 +
    '  PW := WS;'#13#10 +
    '  V := 5;'#13#10 +
    '  D := 1.5;'#13#10 +
    'end.';

var
  Compiler: TPSPascalCompiler;
  Exec: TPSExec;
  Data: TbtAnsiString;
  i: Integer;

  // script globals are not name-exported; access them by declaration order
  function Dump(VarNo: Cardinal; AppendType: Boolean = False; NoQuotes: Boolean = False): string;
  var
    ifc: TPSVariantIFC;
  begin
    ifc := NewTPSVariantIFC(Exec.GetVarNo(VarNo), False);
    Result := PSVariantToString(ifc, AppendType, NoQuotes);
  end;

  procedure SetVal(VarNo: Cardinal; const Value: string);
  var
    ifc: TPSVariantIFC;
  begin
    ifc := NewTPSVariantIFC(Exec.GetVarNo(VarNo), True);
    StringToPSVariant(ifc, Value);
  end;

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

    Check(Dump(0) = '42', 'Integer -> ' + Dump(0));
    Check(Dump(0, True) = 'Integer = 42', 'Integer AppendType -> ' + Dump(0, True));
    Check(Dump(1) = '''Hi''', 'string -> ' + Dump(1));
    Check(Dump(1, False, True) = 'Hi', 'string NoQuotes -> ' + Dump(1, False, True));
    Check(Dump(2) = '''pdata''', 'AnsiString -> ' + Dump(2));
    Check(Dump(3) = '''x''', 'AnsiChar -> ' + Dump(3));
    Check(Dump(4) = '''wide''', 'WideString -> ' + Dump(4));
    Check(Dump(5) = 'Array of Byte = [ 1, 2, 3 ]', 'byte array -> ' + Dump(5));
    Check(Pos('Record = (7, ''f'')', Dump(6)) = 1, 'record -> ' + Dump(6));
    Check(Dump(7) = '[1, 3, 200]', 'set -> ' + Dump(7));
    Check(Dump(8) = '''pdata''', 'PAnsiChar -> ' + Dump(8));
    Check(Dump(9) = '''wide''', 'PWideChar -> ' + Dump(9));
    Check(Dump(10) = '5', 'Variant -> ' + Dump(10));
    Check(Dump(10, True) = 'Variant (Integer) = 5', 'Variant AppendType -> ' + Dump(10, True));

    SetVal(0, '123');
    Check(Dump(0) = '123', 'StringToTPSVariant Integer -> ' + Dump(0));
    SetVal(2, 'xyz');
    Check(Dump(2) = '''xyz''', 'StringToTPSVariant AnsiString -> ' + Dump(2));
    SetVal(3, 'q');
    Check(Dump(3) = '''q''', 'StringToTPSVariant AnsiChar -> ' + Dump(3));
    SetVal(1, 'neu');
    Check(Dump(1) = '''neu''', 'StringToTPSVariant string -> ' + Dump(1));
    SetVal(8, 'pset');
    Check(Dump(8) = '''pset''', 'StringToTPSVariant PAnsiChar -> ' + Dump(8));
    SetVal(9, 'wset');
    Check(Dump(9) = '''wset''', 'StringToTPSVariant PWideChar -> ' + Dump(9));
    SetVal(11, FloatToStr(2.5));
    Check(Dump(11) = FloatToStr(2.5), 'StringToTPSVariant Double -> ' + Dump(11));
    SetVal(10, 'vtext');
    Check(Dump(10, False, True) = 'vtext', 'StringToTPSVariant Variant -> ' + Dump(10, False, True));

    WriteLn('done.');
  finally
    Exec.Free;
  end;
end.
