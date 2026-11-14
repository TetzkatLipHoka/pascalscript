unit MegaRtlState;
{ Free Pascal: the RTL's string state as a program without the LCL has it. The LCL's LazUtils makes AnsiString
  UTF-8 when it starts: FPCAdds the code pages of AnsiString and of the RTL's file names, LazUTF8 on Windows the
  AnsiString procedures of the widestring manager (AnsiUpperCase, AnsiCompareText ...) and the format settings
  (Windows only: outside Windows MegaSink pins the suite's own in its initialization, after this unit's).
  This unit, early in MegaSuite's uses, keeps that state before LazUtils starts; RestoreRtlState gives it back, so
  that the suite tests the RTL's own (sec_hostlcl's texts are ASCII). }
{$IFDEF FPC}
  {$MODE DELPHI}
{$ENDIF}

interface

procedure RestoreRtlState;

implementation

uses
  SysUtils;

{$IFDEF FPC}
var
  GManager: TUnicodeStringManager;
  GCodePage, GRtlFileCodePage: TSystemCodePage;
  {$IFDEF MSWINDOWS}
  GFormat: TFormatSettings;
  {$ENDIF}
{$ENDIF}

procedure RestoreRtlState;
begin
  {$IFDEF FPC}
  widestringmanager := GManager;
  SetMultiByteConversionCodePage(GCodePage);
  SetMultiByteRTLFileSystemCodePage(GRtlFileCodePage);
  {$IFDEF MSWINDOWS}
  FormatSettings := GFormat;
  {$ENDIF}
  {$ENDIF}
end;

{$IFDEF FPC}
initialization
  GManager := widestringmanager;
  GCodePage := DefaultSystemCodePage;
  GRtlFileCodePage := DefaultRTLFileSystemCodePage;
  {$IFDEF MSWINDOWS}
  GFormat := FormatSettings;
  {$ENDIF}
{$ENDIF}
end.
