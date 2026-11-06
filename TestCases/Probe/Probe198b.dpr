program Probe198b;
{ dynarray as BY-VALUE parameter of an imported function (Rtti-Invoke path) }
{$APPTYPE CONSOLE}
uses
  SysUtils, uPSUtils, uPSCompiler, uPSRuntime;

type
  TTestArrayType = array of UnicodeString;

function JoinArr(const A: TTestArrayType): UnicodeString;
var i: Integer;
begin
  Result := '';
  for i := 0 to High(A) do Result := Result + A[i] + '|';
end;

procedure Check(b: Boolean; const msg: UnicodeString);
begin
  if b then WriteLn('PASS: ', msg) else begin WriteLn('FAIL: ', msg); ExitCode := 1; end;
end;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Sender.AddTypeS('TTestArrayType', 'array of string');
  Sender.AddDelphiFunction('function JoinArr(const A: TTestArrayType): string');
  Sender.AddDelphiFunction('procedure Check(b: Boolean; const msg: string)');
  Result := True;
end;

const
  Script =
    'var a: TTestArrayType; s: string;'#13#10 +
    'begin'#13#10 +
    '  SetLength(a, 2);'#13#10 +
    '  a[0] := ''x'';'#13#10 +
    '  a[1] := ''y'';'#13#10 +
    '  s := JoinArr(a);'#13#10 +
    '  Check(s = ''x|y|'', ''byval dynarray param: "'' + s + ''"'');'#13#10 +
    'end.';

var
  Compiler: TPSPascalCompiler;
  Exec: TPSExec;
  Data: TbtString;
  i: Integer;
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
    Exec.RegisterDelphiFunction(@JoinArr, 'JOINARR', cdRegister);
    Exec.RegisterDelphiFunction(@Check, 'CHECK', cdRegister);
    if not Exec.LoadData(Data) then begin WriteLn('LE'); ExitCode := 3; Exit; end;
    Exec.RunScript;
    if Exec.ExceptionCode <> erNoError then
    begin
      WriteLn('RE: ', TIFErrorToString(Exec.ExceptionCode, Exec.ExceptionString));
      ExitCode := 4;
    end
    else WriteLn('done.');
  finally
    Exec.Free;
  end;
end.
