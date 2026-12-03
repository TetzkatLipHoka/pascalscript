{ What the tests of the import libraries call, in the script as a host routine and in the oracle program from
  MegaLibs.pas: the same code on both sides, so the two print the same. It builds on every compiler of the suite.

  LibFmtOn makes the formats independent of the machine's locale and masks the floating point exceptions, LibFmtOff
  puts them back: a table's expected values must not depend on the locale or the compiler's start-up, and a test in
  another section must not see these.
  LibTemp names a file in a temporary folder of this process, LibTempDel removes the folder again.
  LibTouch makes a file there, so that tests of the file routines do not rest on the routines they test.
  LibPtr hands out the address of a string's text: a script cannot write a pointer.
  LibCollection is a collection of plain items, which a script cannot create. }

{$IFDEF FPC}
  {$DEFINE LIB_FMTRECORD}
{$ELSE}
  {$IF CompilerVersion >= 22}
    {$DEFINE LIB_FMTRECORD}
  {$IFEND}
{$ENDIF}

type
  {$IFDEF FPC}
  TLibMask = TFPUExceptionMask;
  {$ELSE}
  {$IF Declared(TArithmeticExceptionMask)}
  TLibMask = TArithmeticExceptionMask;
  {$ELSE}
  TLibMask = TFPUExceptionMask;
  {$IFEND}
  {$ENDIF}

  TLibFmtSaved = record
    Saved: Boolean;
    Mask: TLibMask;
    Decimal, Thousand, DateSep, TimeSep, List: Char;
    ShortDate, LongDate, ShortTime, LongTime, AM, PM, Curr: string;
    CurrFormat, NegCurr, CurrDecimals: Byte;
    TwoDigit: Word;
  end;

var
  GLibFmt: TLibFmtSaved;
  GLibTempDir: string = '';

procedure LibFmtOn;
begin
  if GLibFmt.Saved then
    Exit;
  GLibFmt.Saved := True;
  { what a compiler's start-up leaves differs: 13.2 masks all, Delphi 7 raises }
  GLibFmt.Mask := SetExceptionMask([exInvalidOp, exDenormalized, exZeroDivide, exOverflow, exUnderflow, exPrecision]);
  {$IFDEF LIB_FMTRECORD}
  GLibFmt.Decimal := FormatSettings.DecimalSeparator;
  GLibFmt.Thousand := FormatSettings.ThousandSeparator;
  GLibFmt.DateSep := FormatSettings.DateSeparator;
  GLibFmt.TimeSep := FormatSettings.TimeSeparator;
  GLibFmt.List := FormatSettings.ListSeparator;
  GLibFmt.ShortDate := FormatSettings.ShortDateFormat;
  GLibFmt.LongDate := FormatSettings.LongDateFormat;
  GLibFmt.ShortTime := FormatSettings.ShortTimeFormat;
  GLibFmt.LongTime := FormatSettings.LongTimeFormat;
  GLibFmt.AM := FormatSettings.TimeAMString;
  GLibFmt.PM := FormatSettings.TimePMString;
  GLibFmt.Curr := FormatSettings.CurrencyString;
  GLibFmt.CurrFormat := FormatSettings.CurrencyFormat;
  GLibFmt.NegCurr := FormatSettings.NegCurrFormat;
  GLibFmt.CurrDecimals := FormatSettings.CurrencyDecimals;
  GLibFmt.TwoDigit := FormatSettings.TwoDigitYearCenturyWindow;
  FormatSettings.DecimalSeparator := '.';
  FormatSettings.ThousandSeparator := ',';
  FormatSettings.DateSeparator := '-';
  FormatSettings.TimeSeparator := ':';
  FormatSettings.ListSeparator := ';';
  FormatSettings.ShortDateFormat := 'yyyy/mm/dd';
  FormatSettings.LongDateFormat := 'dd mm yyyy';
  FormatSettings.ShortTimeFormat := 'hh:nn';
  FormatSettings.LongTimeFormat := 'hh:nn:ss';
  FormatSettings.TimeAMString := 'AM';
  FormatSettings.TimePMString := 'PM';
  FormatSettings.CurrencyString := '$';
  FormatSettings.CurrencyFormat := 0;
  FormatSettings.NegCurrFormat := 1;
  FormatSettings.CurrencyDecimals := 2;
  FormatSettings.TwoDigitYearCenturyWindow := 50;
  {$ELSE}
  GLibFmt.Decimal := DecimalSeparator;
  GLibFmt.Thousand := ThousandSeparator;
  GLibFmt.DateSep := DateSeparator;
  GLibFmt.TimeSep := TimeSeparator;
  GLibFmt.List := ListSeparator;
  GLibFmt.ShortDate := ShortDateFormat;
  GLibFmt.LongDate := LongDateFormat;
  GLibFmt.ShortTime := ShortTimeFormat;
  GLibFmt.LongTime := LongTimeFormat;
  GLibFmt.AM := TimeAMString;
  GLibFmt.PM := TimePMString;
  GLibFmt.Curr := CurrencyString;
  GLibFmt.CurrFormat := CurrencyFormat;
  GLibFmt.NegCurr := NegCurrFormat;
  GLibFmt.CurrDecimals := CurrencyDecimals;
  GLibFmt.TwoDigit := TwoDigitYearCenturyWindow;
  DecimalSeparator := '.';
  ThousandSeparator := ',';
  DateSeparator := '-';
  TimeSeparator := ':';
  ListSeparator := ';';
  ShortDateFormat := 'yyyy/mm/dd';
  LongDateFormat := 'dd mm yyyy';
  ShortTimeFormat := 'hh:nn';
  LongTimeFormat := 'hh:nn:ss';
  TimeAMString := 'AM';
  TimePMString := 'PM';
  CurrencyString := '$';
  CurrencyFormat := 0;
  NegCurrFormat := 1;
  CurrencyDecimals := 2;
  TwoDigitYearCenturyWindow := 50;
  {$ENDIF}
end;

procedure LibFmtOff;
begin
  if not GLibFmt.Saved then
    Exit;
  GLibFmt.Saved := False;
  SetExceptionMask(GLibFmt.Mask);
  {$IFDEF LIB_FMTRECORD}
  FormatSettings.DecimalSeparator := GLibFmt.Decimal;
  FormatSettings.ThousandSeparator := GLibFmt.Thousand;
  FormatSettings.DateSeparator := GLibFmt.DateSep;
  FormatSettings.TimeSeparator := GLibFmt.TimeSep;
  FormatSettings.ListSeparator := GLibFmt.List;
  FormatSettings.ShortDateFormat := GLibFmt.ShortDate;
  FormatSettings.LongDateFormat := GLibFmt.LongDate;
  FormatSettings.ShortTimeFormat := GLibFmt.ShortTime;
  FormatSettings.LongTimeFormat := GLibFmt.LongTime;
  FormatSettings.TimeAMString := GLibFmt.AM;
  FormatSettings.TimePMString := GLibFmt.PM;
  FormatSettings.CurrencyString := GLibFmt.Curr;
  FormatSettings.CurrencyFormat := GLibFmt.CurrFormat;
  FormatSettings.NegCurrFormat := GLibFmt.NegCurr;
  FormatSettings.CurrencyDecimals := GLibFmt.CurrDecimals;
  FormatSettings.TwoDigitYearCenturyWindow := GLibFmt.TwoDigit;
  {$ELSE}
  DecimalSeparator := GLibFmt.Decimal;
  ThousandSeparator := GLibFmt.Thousand;
  DateSeparator := GLibFmt.DateSep;
  TimeSeparator := GLibFmt.TimeSep;
  ListSeparator := GLibFmt.List;
  ShortDateFormat := GLibFmt.ShortDate;
  LongDateFormat := GLibFmt.LongDate;
  ShortTimeFormat := GLibFmt.ShortTime;
  LongTimeFormat := GLibFmt.LongTime;
  TimeAMString := GLibFmt.AM;
  TimePMString := GLibFmt.PM;
  CurrencyString := GLibFmt.Curr;
  CurrencyFormat := GLibFmt.CurrFormat;
  NegCurrFormat := GLibFmt.NegCurr;
  CurrencyDecimals := GLibFmt.CurrDecimals;
  TwoDigitYearCenturyWindow := GLibFmt.TwoDigit;
  {$ENDIF}
end;

{ a folder that belongs to this process alone: parallel runs must not meet }
function LibTempDir: string;
begin
  if GLibTempDir = '' then
  begin
    { named by the process: a random name seeded by the clock was the same for two runs started in one tick, and the
      one deleted the other's files (Free Pascal Win32 beside Win64 and 13.2 in the matrix) }
    {$IFDEF UNIX}
    GLibTempDir := GetTempDir(False) + 'megalib' + IntToStr(GetProcessID) + PathDelim; { TEMP is Windows' }
    {$ELSE}
    GLibTempDir := IncludeTrailingPathDelimiter(SysUtils.GetEnvironmentVariable('TEMP')) + 'megalib' +
      IntToStr(GetCurrentProcessId) + PathDelim;
    {$ENDIF}
    ForceDirectories(GLibTempDir);
  end;
  Result := GLibTempDir;
end;

{ a name below the temp folder; a backslash in it is the path delimiter there too }
function LibTemp(const Name: string): string;
begin
  Result := LibTempDir + {$IFDEF UNIX}StringReplace(Name, '\', PathDelim, [rfReplaceAll]){$ELSE}Name{$ENDIF};
end;

{ removes the files named here and the folder; what a failed test left behind goes with the temp folder's next cleanup }
procedure LibTempDel;
var
  sr: TSearchRec;
begin
  if GLibTempDir = '' then
    Exit;
  if FindFirst(GLibTempDir + '*', faAnyFile, sr) = 0 then
  begin
    repeat
      if sr.Attr and faDirectory = 0 then
        SysUtils.DeleteFile(GLibTempDir + sr.Name);
    until FindNext(sr) <> 0;
    SysUtils.FindClose(sr);
  end;
  RemoveDir(GLibTempDir);
  GLibTempDir := '';
end;

function LibTouch(const Name: string; Size: Integer): string;
var
  f: TFileStream;
begin
  Result := LibTemp(Name);
  f := TFileStream.Create(Result, fmCreate);
  try
    f.Size := Size;
  finally
    f.Free;
  end;
end;

{ whether it is there, for the tests of what makes it: what the library's FileExists takes differs by compiler }
function LibExists(const Name: string): Boolean;
begin
  Result := FileExists(Name);
end;

function LibDirExists(const Name: string): Boolean;
begin
  Result := DirectoryExists(Name);
end;

function LibPtr(const s: string): Pointer;
begin
  Result := Pointer(s);
end;

function LibCollection: TCollection;
begin
  Result := TCollection.Create(TCollectionItem);
end;

type
  { an item that takes another's name: TCollectionItem itself refuses Assign }
  TLibItem = class(TCollectionItem)
  public
    procedure Assign(Source: TPersistent); override;
  end;

procedure TLibItem.Assign(Source: TPersistent);
begin
  DisplayName := TCollectionItem(Source).DisplayName;
end;

function LibCollectionA: TCollection;
begin
  Result := TCollection.Create(TLibItem);
end;

{$IFNDEF FPC}
{ the VCL's own answer for a window: its FindControl does not know the program's own new form in many runs of a
  program (measured on 12.3 and 13.2), so a test compares the import's answer with it, in the same process }
function LibFindControl(Handle: HWND): TObject;
begin
  Result := Controls.FindControl(Handle);
end;
{$ENDIF}
