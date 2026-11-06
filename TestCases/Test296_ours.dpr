program Test296_ours;

{ Reproduction for remobjects/pascalscript issue #296:
  "Array of const broken in 32bit, Stack issue in 64bit"
  - 32 bit: Format() with inline array-of-const parameters raises a script exception
  - 64 bit: inline array elements with index > 0 arrive empty }

{$APPTYPE CONSOLE}

uses
  SysUtils,
  uPSUtils,
  uPSCompiler,
  uPSRuntime;

procedure Check(b: Boolean; const msg: UnicodeString);
begin
  if b then
    WriteLn('PASS: ', msg)
  else
  begin
    WriteLn('FAIL: ', msg);
    ExitCode := 1;
  end;
end;

function MyFormat(const Fmt: UnicodeString; const Args: array of const): UnicodeString;
begin
  Result := UnicodeString(Format(string(Fmt), Args));
end;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  if Name = 'SYSTEM' then
  begin
    Sender.AddDelphiFunction('procedure Check(b: Boolean; const msg: string)');
    Sender.AddDelphiFunction('function MyFormat(const Fmt: string; const Args: array of const): string');
    Result := True;
  end
  else
    Result := False;
end;

const
  Script =
    'var'#13#10 +
    '  Help1: array of string;'#13#10 +
    '  i: Integer;'#13#10 +
    '  s: string;'#13#10 +
    'begin'#13#10 +
    '  SetLength(Help1, 3);'#13#10 +
    '  Help1[0] := ''A0'';'#13#10 +
    '  Help1[1] := ''B1'';'#13#10 +
    '  Help1[2] := ''C2'';'#13#10 +
    '  // index 0 works even on broken builds'#13#10 +
    '  s := MyFormat(''Test%s'', [ Help1[0] ]);'#13#10 +
    '  Check(s = ''TestA0'', ''inline array-of-const, element 0: '' + s);'#13#10 +
    '  // issue #296: index > 0 crashes (32 bit) or arrives empty (64 bit)'#13#10 +
    '  s := MyFormat(''Test%s'', [ Help1[1] ]);'#13#10 +
    '  Check(s = ''TestB1'', ''inline array-of-const, element 1: '' + s);'#13#10 +
    '  s := MyFormat(''%s|%s'', [ Trim(Help1[1]), Trim(Help1[2]) ]);'#13#10 +
    '  Check(s = ''B1|C2'', ''two trimmed elements: '' + s);'#13#10 +
    '  for i := 0 to 2 do'#13#10 +
    '  begin'#13#10 +
    '    s := MyFormat(''<%s>'', [ Help1[i] ]);'#13#10 +
    '    Check(Length(s) = 4, ''loop element '' + IntToStr(i) + '': '' + s);'#13#10 +
    '  end;'#13#10 +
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
    Exec.RegisterDelphiFunction(@MyFormat, 'MYFORMAT', cdRegister);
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
