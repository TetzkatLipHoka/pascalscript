program psasm;

{ psasm file.txt [file.bin]: assembles the text psdasm writes, or IFPSTools.NET's, to Pascal Script bytecode.
  See README.md. }

{$APPTYPE CONSOLE}
{$IFDEF FPC}{$MODE DELPHI}{$ENDIF}

uses
  SysUtils, IFPSLib, IFPSText;

var
  lIn, lOut: string;
  S: TIFPSScript;
  T: AnsiString;
  B: TIFPSBytes;
begin
  if (ParamCount < 1) or (ParamCount > 2) then
  begin
    WriteLn('psasm file.txt [file.bin]');
    Halt(2);
  end;
  lIn := ParamStr(1);
  lOut := ChangeFileExt(lIn, '.bin');
  if ParamCount = 2 then
    lOut := ParamStr(2);
  try
    B := IFPSReadFile(lIn);
    SetLength(T, Length(B));
    if Length(B) > 0 then
      Move(B[0], T[1], Length(B));
    S := IFPSAssemble(T);
    try
      IFPSWriteFile(lOut, S.Save);
    finally
      S.Free;
    end;
  except
    on E: Exception do
    begin
      WriteLn(ErrOutput, lIn, ': ', E.Message);
      Halt(1);
    end;
  end;
end.
