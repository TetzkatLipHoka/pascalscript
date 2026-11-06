program ProbePreProcess;
{ TPSPreProcessor.PreProcess must return exactly the source text. With wide
  strings it used to pass the BYTE count to SetLength: the result was twice as
  long and its second half uninitialized heap, so the parser ran into garbage
  behind the last line ("Syntax error" one line past the end, typically on the
  first compile of a process). }
{$APPTYPE CONSOLE}
uses
  SysUtils, uPSCompiler, uPSUtils, uPSPreProcessor;

var
  Fails: Integer = 0;

procedure Check(b: Boolean; const Name, Detail: string);
begin
  if b then
    WriteLn('PASS ', Name)
  else
  begin
    WriteLn('FAIL ', Name, ' -> ', Detail);
    Inc(Fails);
  end;
end;

{ leaves freed blocks full of an invalid source character on the heap }
procedure DirtyHeap(MaxBytes: Integer);
var
  s: array[0..255] of TbtString;
  i, j, Len: Integer;
begin
  for i := Low(s) to High(s) do
  begin
    Len := (MaxBytes div SizeOf(TbtChar)) * (i + 1) div (High(s) + 1) + 16;
    SetLength(s[i], Len);
    for j := 1 to Len do
      s[i][j] := TbtChar(#1);
  end;
end;

function OnUsesH(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := True;
end;

function NeedFile(Sender: TPSPreProcessor; const CallingFileName: TbtString;
  var FileName, Output: TbtString): Boolean;
begin
  Result := True;
  if FileName = 'BAD.INC' then
    Output := TbtString('var i: Integer;' + #13#10 + 'var j: Integer' + #13#10)
  else
    Output := TbtString('var i: Integer;' + #13#10);
end;

{ an error behind or inside an include must be reported at its own line }
function ErrorPlace(const Src: TbtString): string;
var
  PP: TPSPreProcessor;
  C: TPSPascalCompiler;
  dta: TbtString;
begin
  Result := 'no message';
  PP := TPSPreProcessor.Create;
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUsesH;
    PP.OnNeedFile := NeedFile;
    PP.MainFile := Src;
    PP.MainFileName := 'UNNAMED';
    PP.PreProcess('UNNAMED', dta);
    C.Compile(dta);
    PP.AdjustMessages(C);
    if C.MsgCount > 0 then
      Result := string(C.Msg[0].ModuleName) + ':' + IntToStr(C.Msg[0].Row);
  finally
    C.Free;
    PP.Free;
  end;
end;

function Run(const Src: TbtString; out Msg: string; out OutLen: Integer): Boolean;
var
  PP: TPSPreProcessor;
  C: TPSPascalCompiler;
  dta: TbtString;
  i: Integer;
begin
  Msg := '';
  PP := TPSPreProcessor.Create;
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUsesH;
    PP.MainFile := Src;
    PP.MainFileName := 'Unnamed';
    PP.PreProcess('Unnamed', dta);
    OutLen := Length(dta);
    Result := C.Compile(dta);
    for i := 0 to C.MsgCount - 1 do
      Msg := Msg + string(C.Msg[i].MessageToString) + ' ';
  finally
    C.Free;
    PP.Free;
  end;
end;

const
  CR = #13#10;
var
  Src: TbtString;
  m: string;
  n, Round: Integer;
  Ok: Boolean;
begin
  Src := TbtString('var i: Integer;' + CR + 'begin' + CR + '  i := 1;' + CR + 'end.' + CR);

  Run(Src, m, n);
  Check(n = Length(Src), 'output has the length of the source', IntToStr(n) + ' <> ' + IntToStr(Length(Src)));

  Run('', m, n);
  Check(n = 0, 'empty source stays empty', IntToStr(n));

  Ok := True;
  for Round := 1 to 20 do
  begin
    DirtyHeap(8192);
    if not Run(Src, m, n) or (m <> '') then
    begin
      Ok := False;
      Break;
    end;
  end;
  Check(Ok, 'no messages on a dirty heap', m);

  Run(TbtString('{$DEFINE X}' + CR + '{$IFDEF X}' + CR + 'begin end.' + CR + '{$ENDIF}' + CR), m, n);
  Check(m = '', 'directives still work', m);

  m := ErrorPlace(TbtString('var i: Integer;' + CR + 'begin' + CR + '  i := ''x'';' + CR + 'end.' + CR));
  Check(m = 'UNNAMED:3', 'error row without include', m);
  m := ErrorPlace(TbtString('{$I OK.INC}' + CR + 'begin' + CR + '  i := ''x'';' + CR + 'end.' + CR));
  Check(m = 'UNNAMED:3', 'error row behind an include', m);
  m := ErrorPlace(TbtString('{$I BAD.INC}' + CR + 'begin' + CR + 'end.' + CR));
  Check(Pos('BAD.INC:', m) = 1, 'error inside an include names the include', m);

  WriteLn('Fails: ', Fails);
  Halt(Ord(Fails > 0));
end.
