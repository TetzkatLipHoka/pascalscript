program TypeProbe;

{$APPTYPE CONSOLE}

uses
  SysUtils, uPSUtils, uPSCompiler;

var
  Comp: TPSPascalCompiler;

function ScriptOnUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;

  procedure Try_(const n, d: TbtString);
  begin
    try
      if Sender.AddTypeS(n, d) <> nil then
        WriteLn('ok   : ', n)
      else
        WriteLn('NIL  : ', n);
    except
      on E: Exception do
        WriteLn('FAIL : ', n, ' -> ', E.Message);
    end;
  end;

begin
  if Name = 'SYSTEM' then
  begin
    Try_('T1', 'record N: Integer; end;');
    Try_('T2', 'record A: AnsiChar; end;');
    Try_('T3', 'record S: AnsiString; end;');
    Try_('T4', 'array[0..7] of AnsiChar');
    Try_('T5', 'record Buf: array[0..7] of AnsiChar; end;');
    Try_('T6', 'set of AnsiChar');
    Try_('T7', 'packed record A: AnsiChar; N: Integer; end;');
    Try_('T8', 'record A: AnsiChar; N: Integer; Buf: array[0..7] of AnsiChar; S: AnsiString; end;');
    Result := True;
  end
  else
    Result := False;
end;

begin
  Comp := TPSPascalCompiler.Create;
  try
    Comp.OnUses := ScriptOnUses;
    Comp.Compile('begin end.');
  finally
    Comp.Free;
  end;
end.
