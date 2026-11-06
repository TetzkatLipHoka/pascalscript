program MiniTest;

{$APPTYPE CONSOLE}

uses
  SysUtils,
  uPSUtils,
  uPSCompiler,
  uPSRuntime;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := Name = 'SYSTEM';
end;

procedure Run(const Title: string; const Script: TbtString);
var
  Compiler: TPSPascalCompiler;
  Exec: TPSExec;
  Data: TbtAnsiString;
  i, j: Integer;
begin
  Write(Title, ': ');
  Compiler := TPSPascalCompiler.Create;
  try
    Compiler.OnUses := ScriptOnUses;
    if not Compiler.Compile(Script) then
    begin
      for i := 0 to Compiler.MsgCount - 1 do
        Write('COMPILE ERROR: ', Compiler.Msg[i].MessageToString, ' ');
      WriteLn;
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
    for i := 0 to Exec.GetProcCount - 1 do
      if Exec.GetProcNo(i) is TPSInternalProcRec then
      begin
        Write('  proc', i, ' len=', TPSInternalProcRec(Exec.GetProcNo(i)).Length, ': ');
        for j := 0 to TPSInternalProcRec(Exec.GetProcNo(i)).Length - 1 do
          Write(IntToHex(TPSInternalProcRec(Exec.GetProcNo(i)).Data^[j], 2), ' ');
        WriteLn;
      end;
    Exec.RunScript;
    if Exec.ExceptionCode <> erNoError then
    begin
      WriteLn('RUNTIME ERROR: ', TIFErrorToString(Exec.ExceptionCode, Exec.ExceptionString),
        ' proc=', Exec.ExceptionProcNo, ' pos=', Exec.ExceptionPos);
      ExitCode := 4;
      Exit;
    end;
    WriteLn('ok');
  finally
    Exec.Free;
  end;
end;

begin
  Run('empty', 'begin end.');
  Run('int-decl', 'var i: Integer; begin end.');
  Run('int', 'var i: Integer; begin i := 1; end.');
  Run('byte', 'var b: Byte; begin b := 1; end.');
  Run('int-local', 'procedure P; var i: Integer; begin i := 1; end; begin P; end.');
  Run('str', 'var s: string; begin s := ''abc''; end.');
  Run('ansistr', 'var s: AnsiString; begin s := ''abc''; end.');
  Run('proc', 'procedure P; begin end; begin P; end.');
  Run('func', 'function F: Integer; begin Result := 42; end; var i: Integer; begin i := F; end.');
  Run('ansichar-assign', 'var ac: AnsiChar; begin ac := #228; end.');
  Run('ansichar-ord', 'var ac: AnsiChar; i: Integer; begin ac := #97; i := Ord(ac); end.');
  Run('ansistr-concat', 'var s: AnsiString; ac: AnsiChar; begin s := ''ab''; ac := ''c''; s := s + ac; end.');
  Run('ansistr-strset', 'var s: AnsiString; begin s := ''abc''; s[2] := ''x''; end.');
  Run('str-strset', 'var s: string; begin s := ''abc''; s[2] := ''x''; end.');
end.
