program ProbeLoad;
{$APPTYPE CONSOLE}
uses SysUtils, uPSUtils, uPSCompiler, uPSRuntime;
var
  Compiler: TPSPascalCompiler;
  Exec: TPSExec;
  Data, Cut: TbtString;
  i: Integer;
begin
  Compiler := TPSPascalCompiler.Create;
  try
    if not Compiler.Compile('var s: string; begin s := ''x''; end.') then Exit;
    Compiler.GetOutput(Data);
  finally
    Compiler.Free;
  end;
  for i := 1 to 4 do
  begin
    Exec := TPSExec.Create;
    try
      Cut := Copy(Data, 1, (Length(Data) * i) div 5);
      if Exec.LoadData(Cut) then
        WriteLn('cut ', i, '/5: loaded?!')
      else
        WriteLn('cut ', i, '/5: ', TIFErrorToString(Exec.ExceptionCode, Exec.ExceptionString));
    finally
      Exec.Free;
    end;
  end;
  Exec := TPSExec.Create;
  try
    if Exec.LoadData(Data) then WriteLn('full: OK') else WriteLn('full: LOAD FAIL');
  finally
    Exec.Free;
  end;
end.
