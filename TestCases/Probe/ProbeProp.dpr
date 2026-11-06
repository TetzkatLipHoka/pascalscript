program ProbeProp;
{$APPTYPE CONSOLE}
uses SysUtils, Classes, uPSUtils, uPSCompiler, uPSRuntime, uPSC_std;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  SIRegister_Std(Sender);
  // TUnknownType is not registered: used to be dropped silently, the script
  // then failed with "Unknown identifier 'BROKENPROP'"
  Sender.FindClass('TPersistent').RegisterProperty('BrokenProp', 'TUnknownType', iptRW);
  Result := True;
end;

var
  Compiler: TPSPascalCompiler;
  i: Integer;
begin
  Compiler := TPSPascalCompiler.Create;
  try
    Compiler.OnUses := ScriptOnUses;
    if Compiler.Compile('begin end.') then
      WriteLn('compiled - registration failure was swallowed')
    else
      for i := 0 to Compiler.MsgCount - 1 do
        WriteLn('compile error (expected): ', Compiler.Msg[i].MessageToString);
  finally
    Compiler.Free;
  end;
end.
