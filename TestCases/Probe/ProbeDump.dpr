program ProbeDump;
{ debug/watch helpers: PSVariantToString / StringToPSVariant / PSBaseTypeToStr }
{$APPTYPE CONSOLE}
uses
  SysUtils, uPSUtils, uPSCompiler, uPSRuntime;

procedure Check(b: Boolean; const msg: UnicodeString);
begin
  if b then WriteLn('PASS: ', msg) else begin WriteLn('FAIL: ', msg); ExitCode := 1; end;
end;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Sender.AddTypeS('TRec', 'record A: Integer; B: string; end');
  Sender.AddTypeS('TByteSet', 'set of Byte');
  Result := True;
end;

const
  Script =
    'var'#13#10 +
    '  I: Integer;'#13#10 +
    '  U: string;'#13#10 +
    '  W: WideString;'#13#10 +
    '  C: Char;'#13#10 +
    '  BA: array of Byte;'#13#10 +
    '  R: TRec;'#13#10 +
    '  BS: TByteSet;'#13#10 +
    '  V: Variant;'#13#10 +
    '  D: Double;'#13#10 +
    'begin'#13#10 +
    '  I := 42;'#13#10 +
    '  U := ''Hi'';'#13#10 +
    '  W := ''wide'';'#13#10 +
    '  C := ''x'';'#13#10 +
    '  SetLength(BA, 3);'#13#10 +
    '  BA[0] := 1; BA[1] := 2; BA[2] := 3;'#13#10 +
    '  R.A := 7;'#13#10 +
    '  R.B := ''f'';'#13#10 +
    '  BS := [1, 3, 200];'#13#10 +
    '  V := 5;'#13#10 +
    '  D := 1.5;'#13#10 +
    'end.';

var
  Compiler: TPSPascalCompiler;
  Exec: TPSExec;
  Data: TbtString;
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
      for i := 0 to Compiler.MsgCount - 1 do WriteLn('CE: ', Compiler.Msg[i].MessageToString);
      ExitCode := 2; Exit;
    end;
    Compiler.GetOutput(Data);
  finally
    Compiler.Free;
  end;
  Exec := TPSExec.Create;
  try
    if not Exec.LoadData(Data) then begin WriteLn('LE'); ExitCode := 3; Exit; end;
    Exec.RunScript;
    if Exec.ExceptionCode <> erNoError then
    begin
      WriteLn('RE: ', TIFErrorToString(Exec.ExceptionCode, Exec.ExceptionString));
      ExitCode := 4; Exit;
    end;
    Check(Dump(0) = '42', 'Integer -> ' + Dump(0));
    Check(Dump(0, True) = 'Integer = 42', 'AppendType -> ' + Dump(0, True));
    Check(Dump(1) = '''Hi''', 'string quoted -> ' + Dump(1));
    Check(Dump(1, False, True) = 'Hi', 'string NoQuotes -> ' + Dump(1, False, True));
    Check(Dump(2) = '''wide''', 'WideString -> ' + Dump(2));
    Check(Dump(3) = '''x''', 'Char -> ' + Dump(3));
    Check(Dump(4) = 'Array of Byte = [ 1, 2, 3 ]', 'dyn array -> ' + Dump(4));
    Check(Dump(5) = 'Record = (7, ''f'')', 'record -> ' + Dump(5));
    Check(Dump(6) = '[1, 3, 200]', 'set -> ' + Dump(6));
    Check(Dump(7, True) = 'Variant (Integer) = 5', 'variant typed -> ' + Dump(7, True));
    Check(Dump(8) = FloatToStr(1.5), 'double -> ' + Dump(8));
    // write back
    SetVal(0, '123');
    Check(Dump(0) = '123', 'StringToPSVariant Integer -> ' + Dump(0));
    SetVal(1, 'neu');
    Check(Dump(1, False, True) = 'neu', 'StringToPSVariant string -> ' + Dump(1, False, True));
    SetVal(8, FloatToStr(2.5));
    Check(Dump(8) = FloatToStr(2.5), 'StringToPSVariant Double -> ' + Dump(8));
    SetVal(7, 'vtext');
    Check(Dump(7, False, True) = 'vtext', 'StringToPSVariant Variant -> ' + Dump(7, False, True));
    WriteLn('done.');
  finally
    Exec.Free;
  end;
end.
