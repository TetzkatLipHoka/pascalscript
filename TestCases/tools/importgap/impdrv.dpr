program impdrv;
{
  impdrv - headless driver for the unit importer's TUnitParser (ParserU.pas of
  <PascalScript copy>\__Unit-Importing).  CMDimp.dpr cannot
  be used as is: it never sets Writeln/Readln, so the parser calls a nil
  method (EAccessViolation at address 0, measured).

    impdrv <unit.pas> <outdir> [conv.ini] [auto]

  Writes <outdir>\uPSI_<Unit>.pas (SingleUnit mode = the repo's uPSI_ layout)
  and <outdir>\<Unit>.log (parser messages and the prompts it auto-answered).
  Exit code 0 = parsed and saved, 2 = parser exception (message on stdout).

  Build (the importer's BigIni.pas needs 2 small fixes for Delphi 12, see doc):
    dcc32 -B -Q "-NSSystem.Win;Winapi;System;Vcl;Data" -U<repo>;<importer dir> impdrv.dpr
}
{$APPTYPE CONSOLE}

uses
  SysUtils, Classes, ParserU;

type
  THost = class
    Log: TStringList;
    Prompts: Integer;
    procedure DoWriteln(const S: string);
    procedure DoReadln(var S: string; const Promote, Caption: string);
  end;

procedure THost.DoWriteln(const S: string);
begin
  Log.Add(S);
end;

procedure THost.DoReadln(var S: string; const Promote, Caption: string);
begin
  // the GUI asks the user; unattended we take the default (empty = keep name)
  Inc(Prompts);
  Log.Add('PROMPT ' + Caption + ' / ' + Promote + ' -> <default>');
  S := '';
end;

var
  P: TUnitParser;
  H: THost;
  Src: TStringList;
  OutDir, Ini, UnitName: string;
begin
  if ParamCount < 2 then
  begin
    WriteLn('impdrv <unit.pas> <outdir> [conv.ini] [auto]');
    Halt(1);
  end;
  OutDir := IncludeTrailingPathDelimiter(ExpandFileName(ParamStr(2)));
  ForceDirectories(OutDir);
  Ini := '';
  if (ParamCount >= 3) and (ParamStr(3) <> '-') then Ini := ParamStr(3);
  UnitName := ChangeFileExt(ExtractFileName(ParamStr(1)), '');
  H := THost.Create;
  H.Log := TStringList.Create;
  Src := TStringList.Create;
  P := TUnitParser.Create(Ini);
  try
    Src.LoadFromFile(ParamStr(1));
    P.Writeln := H.DoWriteln;
    P.Readln := H.DoReadln;
    P.SingleUnit := True;
    P.UnitPrefix := 'uPS';
    P.AutoRenameOverloadedMethods := (ParamCount >= 4) and (ParamStr(4) = 'auto');
    try
      P.ParseUnit(Src.Text);
      P.SaveToPath(OutDir);
      WriteLn('OK ', P.UnitNameCmp, ' prompts=', H.Prompts);
    except
      on E: Exception do
      begin
        WriteLn('EXC ', E.ClassName, ': ', E.Message);
        H.Log.SaveToFile(OutDir + UnitName + '.log');
        Halt(2);
      end;
    end;
    H.Log.SaveToFile(OutDir + UnitName + '.log');
  finally
    P.Free;
    Src.Free;
    H.Log.Free;
    H.Free;
  end;
end.
