program psdasm;

{ psdasm [-ansi|-unicode] [-x86|-nonx86] file.bin [file.txt]: disassembles compiled Pascal Script bytecode.
  Without the switches the Char and Extended sizes are found out. See README.md. }

{$APPTYPE CONSOLE}
{$IFDEF FPC}{$MODE DELPHI}{$ENDIF}

uses
  SysUtils, IFPSLib, IFPSText;

var
  i, lChar, lExt: Integer;
  lIn, lOut: string;
  S: TIFPSScript;
  T: AnsiString;
  B: TIFPSBytes;
begin
  lChar := 0;
  lExt := 0;
  lIn := '';
  lOut := '';
  for i := 1 to ParamCount do
    if ParamStr(i) = '-ansi' then
      lChar := 1
    else if ParamStr(i) = '-unicode' then
      lChar := 2
    else if ParamStr(i) = '-x86' then
      lExt := 10
    else if ParamStr(i) = '-nonx86' then
      lExt := 8
    else if lIn = '' then
      lIn := ParamStr(i)
    else
      lOut := ParamStr(i);
  if lIn = '' then
  begin
    WriteLn('psdasm [-ansi|-unicode] [-x86|-nonx86] file.bin [file.txt]');
    Halt(2);
  end;
  if lOut = '' then
    lOut := ChangeFileExt(lIn, '.txt');
  try
    S := IFPSLoad(IFPSReadFile(lIn), lChar, lExt);
    try
      for i := 0 to High(S.Functions) do
        if Length(S.Functions[i].RawCode) > 0 then
          WriteLn(ErrOutput, lIn, ': function ', i, ' kept as .code, its body does not decode: ',
            S.Functions[i].RawError);
      T := IFPSDisassemble(S);
    finally
      S.Free;
    end;
    SetLength(B, Length(T));
    if T <> '' then
      Move(T[1], B[0], Length(T));
    IFPSWriteFile(lOut, B);
  except
    on E: Exception do
    begin
      WriteLn(ErrOutput, lIn, ': ', E.Message);
      Halt(1);
    end;
  end;
end.
