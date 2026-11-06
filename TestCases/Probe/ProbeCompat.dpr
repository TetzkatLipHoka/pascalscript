program ProbeCompat;
{ IsCompatibleType: a dangling condition made ANY destination accept
  UnicodeString sources at compile time }
{$APPTYPE CONSOLE}
uses
  SysUtils, uPSUtils, uPSCompiler, uPSRuntime;

procedure TryCompile(const Title, Script: string; ExpectOK: Boolean);
var
  Compiler: TPSPascalCompiler;
  ok: Boolean;
  i: Integer;
begin
  Compiler := TPSPascalCompiler.Create;
  try
    ok := Compiler.Compile(TbtString(Script));
    Write(Title, ': ');
    if ok = ExpectOK then
      WriteLn('PASS (compiles=', ok, ')')
    else
    begin
      WriteLn('FAIL (compiles=', ok, ', expected=', ExpectOK, ')');
      for i := 0 to Compiler.MsgCount - 1 do
        WriteLn('    ', Compiler.Msg[i].MessageToString);
      ExitCode := 1;
    end;
  finally
    Compiler.Free;
  end;
end;

begin
  // must be rejected at compile time
  TryCompile('integer := string ', 'var i: Integer; s: string; begin i := s; end.', False);
  TryCompile('boolean := string ', 'var b: Boolean; s: string; begin b := s; end.', False);
  TryCompile('double  := string ', 'var d: Double; s: string; begin d := s; end.', False);
  // must keep compiling
  TryCompile('string := string  ', 'var a, b: string; begin a := b; end.', True);
  TryCompile('string := widestr ', 'var a: string; b: WideString; begin a := b; end.', True);
  TryCompile('widestr := string ', 'var a: WideString; b: string; begin a := b; end.', True);
  TryCompile('string := char    ', 'var a: string; c: Char; begin a := c; end.', True);
  TryCompile('variant := string ', 'var v: Variant; s: string; begin v := s; end.', True);
end.
