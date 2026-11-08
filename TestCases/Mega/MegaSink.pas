unit MegaSink;
{ What a test reports its values through. The same routines serve a script and, in the oracle program of
  gen_mega.py, the same statements compiled by Delphi, so the two outputs compare character by character. }

interface

var
  GOut: string = '';

procedure RI(v: Int64);
procedure RU(v: UInt64);
procedure RF(v: Extended);
procedure RS(const s: string);
procedure RA(const s: AnsiString);
procedure RW(const s: WideString);
procedure RB(b: Boolean);
procedure RC(c: Char);
procedure RN(const s: string); { a value without separator, for marks like "after" }

implementation

uses
  SysUtils;

procedure Add(const s: string);
begin
  if GOut <> '' then
    GOut := GOut + ',';
  GOut := GOut + s;
end;

function Esc(const s: string): string;
var
  i: Integer;
begin
  Result := '';
  for i := 1 to Length(s) do
    if (Ord(s[i]) < 32) or (Ord(s[i]) > 126) or (s[i] = '\') or (s[i] = ',') then
      Result := Result + '\' + IntToHex(Ord(s[i]), 2)
    else
      Result := Result + s[i];
end;

procedure RI(v: Int64);
begin
  Add(IntToStr(v));
end;

procedure RU(v: UInt64);
var
  n: UInt64;
  t: string;
begin
  { UIntToStr is not on every compiler }
  n := v;
  t := '';
  repeat
    t := Chr(Ord('0') + Integer(n mod 10)) + t;
    n := n div 10;
  until n = 0;
  Add(t);
end;

procedure RF(v: Extended);
var
  t: string;
begin
  { locale independent, and rounded where the platforms' Extended differ least; Free Pascal writes +Inf and Nan }
  t := StringReplace(FloatToStrF(v, ffGeneral, 15, 0), ',', '.', []);
  {$IFDEF FPC}
  { from 1E-5 up to 1E-4 Free Pascal writes no exponent (0.00001, measured with 3.2.2), Delphi
    one (1E-5): as Delphi }
  if ((Pos('0.0000', t) = 1) or (Pos('-0.0000', t) = 1)) and (Pos('E', UpperCase(t)) = 0) then
    t := StringReplace(FloatToStrF(v * 1E5, ffGeneral, 15, 0), ',', '.', []) + 'E-5';
  {$ENDIF}
  Add(UpperCase(StringReplace(t, '+Inf', 'INF', [])));
end;

procedure RS(const s: string);
begin
  Add(Esc(s));
end;

procedure RA(const s: AnsiString);
begin
  Add('a:' + Esc(string(s)));
end;

procedure RW(const s: WideString);
begin
  Add('w:' + Esc(string(s)));
end;

procedure RB(b: Boolean);
begin
  if b then
    Add('T')
  else
    Add('F');
end;

procedure RC(c: Char);
begin
  Add('c:' + Esc(c));
end;

procedure RN(const s: string);
begin
  Add(s);
end;

{$IFDEF UNIX}
{ The expected values were measured under the format settings of the German Windows the oracle runs on; Free Pascal
  starts from its own outside Windows, for the suite and for a native program of libs_survey.py alike. Its texts are
  bytes there: an umlaut as the Latin-1 byte the output shows }
procedure PinFormatSettings;
const
  SMon: array[1..12] of string = ('Jan', 'Feb', 'Mrz', 'Apr', 'Mai', 'Jun', 'Jul', 'Aug', 'Sep', 'Okt', 'Nov', 'Dez');
  LMon: array[1..12] of string = ('Januar', 'Februar', 'M'#$E4'rz', 'April', 'Mai', 'Juni', 'Juli', 'August', 'September',
    'Oktober', 'November', 'Dezember');
  SDay: array[1..7] of string = ('So', 'Mo', 'Di', 'Mi', 'Do', 'Fr', 'Sa');
  LDay: array[1..7] of string = ('Sonntag', 'Montag', 'Dienstag', 'Mittwoch', 'Donnerstag', 'Freitag', 'Samstag');
var
  i: Integer;
begin
  with DefaultFormatSettings do
  begin
    CurrencyFormat := 3;
    NegCurrFormat := 8;
    CurrencyDecimals := 2;
    ThousandSeparator := '.';
    DecimalSeparator := ',';
    DateSeparator := '.';
    TimeSeparator := ':';
    ListSeparator := ';';
    ShortDateFormat := 'dd/mm/yyyy';
    LongDateFormat := 'dddd, d/ mmmm yyyy';
    TimeAMString := '';
    TimePMString := '';
    ShortTimeFormat := 'hh:nn';
    LongTimeFormat := 'hh:nn:ss';
    TwoDigitYearCenturyWindow := 50;
    for i := 1 to 12 do
    begin
      ShortMonthNames[i] := SMon[i];
      LongMonthNames[i] := LMon[i];
    end;
    for i := 1 to 7 do
    begin
      ShortDayNames[i] := SDay[i];
      LongDayNames[i] := LDay[i];
    end;
  end;
end;
{$ENDIF}

{$IFDEF UNIX}
initialization
  PinFormatSettings;
{$ENDIF}
end.
