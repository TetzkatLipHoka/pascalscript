program dupuses;
{
  dupuses - does the lazy StdLibRegisterUses resolver survive typical `uses`
  lines?  (host-side OnCompUses = StdLibRegisterUses, as documented in uPSStdLib)
}
{$APPTYPE CONSOLE}
uses SysUtils, uPSUtils, uPSCompiler, uPSStdLib, uPSC_std;

function OnUses(Sender: TPSPascalCompiler; const Name: tbtString): Boolean;
begin
  {$IFDEF HOST_STD}
  if Name = 'SYSTEM' then SIRegister_Std(Sender);
  {$ENDIF}
  Result := StdLibRegisterUses(Sender, Name);
end;

procedure Run(const Script: string);
var C: TPSPascalCompiler; i: Integer;
begin
  C := TPSPascalCompiler.Create;
  try
    try
      C.OnUses := OnUses;
      if C.Compile(tbtString(Script)) then WriteLn('OK      ', Script)
      else begin
        WriteLn('FAILED  ', Script);
        for i := 0 to C.MsgCount - 1 do WriteLn('           ', C.Msg[i].MessageToString);
      end;
    except
      on E: Exception do WriteLn('EXC     ', Script, '  ', E.ClassName, ': ', E.Message);
    end;
  finally
    C.Free;
  end;
end;

begin
  Run('uses SysUtils, DateUtils; begin end.');
  Run('uses Classes; begin end.');
  Run('uses Graphics; begin end.');
  Run('uses Controls; begin end.');
  Run('uses Classes, Controls; begin end.');
  Run('uses Classes, Controls, Forms; begin end.');
  Run('uses Classes, Forms, Controls; begin end.');
  Run('uses Classes, StdCtrls, ExtCtrls; begin end.');
  Run('uses Classes, Graphics, Controls; begin end.');
end.
