program Probe275b;
{ Issue #275: dynamic methods (TPersistent.GetNamePath is 'dynamic') }
{$APPTYPE CONSOLE}
uses
  SysUtils, Classes, uPSUtils, uPSCompiler, uPSRuntime, uPSC_std, uPSR_std;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  SIRegister_Std(Sender); // TObject + TPersistent
  Sender.FindClass('TPersistent').RegisterMethod('function GetNamePath: string');
  Result := True;
end;

const
  Script =
    'var p: TPersistent; s: string;'#13#10 +
    'begin'#13#10 +
    '  p := TPersistent.Create;'#13#10 +
    '  s := p.GetNamePath;'#13#10 +
    '  p.Free;'#13#10 +
    'end.';

var
  Compiler: TPSPascalCompiler;
  Exec: TPSExec;
  RCI: TPSRuntimeClassImporter;
  Data: TbtString;
  i: Integer;
begin
  Compiler := TPSPascalCompiler.Create;
  try
    Compiler.OnUses := ScriptOnUses;
    if not Compiler.Compile(Script) then
    begin
      for i := 0 to Compiler.MsgCount - 1 do WriteLn('CE: ', Compiler.Msg[i].MessageToString);
      Exit;
    end;
    Compiler.GetOutput(Data);
  finally
    Compiler.Free;
  end;
  Exec := TPSExec.Create;
  RCI := TPSRuntimeClassImporter.CreateAndRegister(Exec, False);
  try
    RIRegister_Std(RCI);
    RCI.FindClass('TPersistent').RegisterMethod(@TPersistent.GetNamePath, 'GetNamePath');
    if not Exec.LoadData(Data) then begin WriteLn('LE'); Exit; end;
    Exec.RunScript;
    if Exec.ExceptionCode <> erNoError then
      WriteLn('RE: ', TIFErrorToString(Exec.ExceptionCode, Exec.ExceptionString))
    else
      WriteLn('OK: dynamic method called without AV');
  finally
    Exec.Free;
    RCI.Free;
  end;
end.
