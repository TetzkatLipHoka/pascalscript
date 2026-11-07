unit MegaLibs;
{ Only in the oracle program of gen_mega.py (Delphi 13.2): the names the import libraries give to scripts that Delphi
  does not have, each one the routine the name means. FormatS is what uPSC_SysUtils declares, Format with its
  settings is what it stands for. Beside them the helpers of libs_common.inc and the types a test's declarations
  name that live in a unit the oracle does not use. }

interface

uses
  SysUtils, Classes, Types, Math, Windows, ActiveX, ComObj;

type
  TStringDynArray = Types.TStringDynArray;
  TSystemTime = Windows.TSystemTime;
  TLibFloats = array of Extended;
  TRect = Types.TRect;
  TGUID = System.TGUID;
  TCLSID = ActiveX.TCLSID;
  TIID = ActiveX.TIID;
  TOleEnum = ActiveX.TOleEnum;
  HResult = System.HRESULT;

const
  MSecPerDay = 86400000;

procedure LibFmtOn;
procedure LibFmtOff;
function LibTemp(const Name: string): string;
procedure LibTempDel;
function LibTouch(const Name: string; Size: Integer): string;
function LibPtr(const s: string): Pointer;
function LibCollection: TCollection;

{ ComObj: the routines of uPSC_comobj are those of these units }
function CreateOleObject(const ClassName: string): IDispatch;
function GetActiveOleObject(const ClassName: string): IDispatch;
function CreateComObject(const ClassID: TGUID): IUnknown;
procedure OleCheck(Result: HResult);

{ SysUtils }
function UpperCaseS(const S: string; LocaleOptions: TLocaleOptions): string;
function LowerCaseS(const S: string; LocaleOptions: TLocaleOptions): string;
function CompareStrS(const S1, S2: string; LocaleOptions: TLocaleOptions): Integer;
function SameStrS(const S1, S2: string; LocaleOptions: TLocaleOptions): Boolean;
function CompareTextS(const S1, S2: string; LocaleOptions: TLocaleOptions): Integer;
function SameTextS(const S1, S2: string; LocaleOptions: TLocaleOptions): Boolean;
function FormatS(const Format: string; const Args: array of const; const AFormatSettings: TFormatSettings): string;
procedure FmtStrS(var Result: string; const Format: string; const Args: array of const; const AFormatSettings: TFormatSettings);
function StrFmtS(Buffer, Format: PChar; const Args: array of const; const FormatSettings: TFormatSettings): PChar;
function StrLFmtS(Buffer: PChar; MaxBufLen: Cardinal; Format: PChar; const Args: array of const; const FormatSettings: TFormatSettings): PChar;
function WideFormatS(const Format: WideString; const Args: array of const; const AFormatSettings: TFormatSettings): WideString;
procedure WideFmtStrS(var Result: WideString; const Format: WideString; const Args: array of const; const AFormatSettings: TFormatSettings);
function IntToHexD(Value: Integer; Digits: Integer): string;
function Int64ToHexD(Value: Int64; Digits: Integer): string;
function UInt64ToHexD(Value: UInt64; Digits: Integer): string;
function ShortIntToHex(Value: ShortInt): string;
function ByteToHex(Value: Byte): string;
function SmallIntToHex(Value: SmallInt): string;
function WordToHex(Value: Word): string;
function CardinalToHex(Value: Cardinal): string;
function Int64ToHex(Value: Int64): string;
function UInt64ToHex(Value: UInt64): string;
function FileCreateA(const FileName: string; Rights: Integer): THandle;
function FloatToStrS(Value: Extended; const FormatSettings: TFormatSettings): string;
function CurrToStrS(Value: Currency; const FormatSettings: TFormatSettings): string;
function FloatToStrFS(Value: Extended; Format: TFloatFormat; Precision: Integer; Digits: Integer; const FormatSettings: TFormatSettings): string;
function CurrToStrFS(Value: Currency; Format: TFloatFormat; Digits: Integer; const FormatSettings: TFormatSettings): string;
function FormatFloatS(const Format: string; Value: Extended; const FormatSettings: TFormatSettings): string;
function FormatCurrS(const Format: string; Value: Currency; const FormatSettings: TFormatSettings): string;
function StrToFloatS(const S: string; const FormatSettings: TFormatSettings): Extended;
function StrToFloatDefS(const S: string; const Default: Extended; const FormatSettings: TFormatSettings): Extended;
function TryStrToFloatS(const S: string; out Value: Extended; const FormatSettings: TFormatSettings): Boolean; overload;
function TryStrToFloatS(const S: string; out Value: Double; const FormatSettings: TFormatSettings): Boolean; overload;
function TryStrToFloatS(const S: string; out Value: Single; const FormatSettings: TFormatSettings): Boolean; overload;
function StrToCurrS(const S: string; const FormatSettings: TFormatSettings): Currency;
function StrToCurrDefS(const S: string; const Default: Currency; const FormatSettings: TFormatSettings): Currency;
function TryStrToCurrS(const S: string; out Value: Currency; const FormatSettings: TFormatSettings): Boolean;
function TextToExtended(const S: string; var Value: Extended): Boolean;
function TextToDouble(const S: string; var Value: Double): Boolean;
function TextToCurrency(const S: string; var Value: Currency): Boolean;
function TextToExtendedS(const S: string; var Value: Extended; const AFormatSettings: TFormatSettings): Boolean;
function TextToDoubleS(const S: string; var Value: Double; const AFormatSettings: TFormatSettings): Boolean;
function TextToCurrencyS(const S: string; var Value: Currency; const AFormatSettings: TFormatSettings): Boolean;

{ the date part of SysUtils, from uPSC_dateutils }
function DateToStrS(const DateTime: TDateTime; const AFormatSettings: TFormatSettings): string;
function TimeToStrS(const DateTime: TDateTime; const AFormatSettings: TFormatSettings): string;
function DateTimeToStrS(const DateTime: TDateTime; const AFormatSettings: TFormatSettings): string;
function StrToDateS(const S: string; const AFormatSettings: TFormatSettings): TDateTime;
function StrToDateDefS(const S: string; const Default: TDateTime; const AFormatSettings: TFormatSettings): TDateTime;
function TryStrToDateS(const S: string; out Value: TDateTime; const AFormatSettings: TFormatSettings): Boolean;
function StrToTimeS(const S: string; const AFormatSettings: TFormatSettings): TDateTime;
function StrToTimeDefS(const S: string; const Default: TDateTime; const AFormatSettings: TFormatSettings): TDateTime;
function TryStrToTimeS(const S: string; out Value: TDateTime; const AFormatSettings: TFormatSettings): Boolean;
function StrToDateTimeS(const S: string; const AFormatSettings: TFormatSettings): TDateTime;
function StrToDateTimeDefS(const S: string; const Default: TDateTime; const AFormatSettings: TFormatSettings): TDateTime;
function TryStrToDateTimeS(const S: string; out Value: TDateTime; const AFormatSettings: TFormatSettings): Boolean;
function FormatDateTimeS(const Format: string; DateTime: TDateTime; const AFormatSettings: TFormatSettings): string;
procedure DateTimeToStringS(var Result: string; const Format: string; DateTime: TDateTime; const AFormatSettings: TFormatSettings);

{ Math }
function Hypot_(const X, Y, Z: Extended): Extended;
function MinF(const A, B: Extended): Extended;
function MaxF(const A, B: Extended): Extended;
function CompareValueF(const A: Extended; B: Extended; Epsilon: Extended): ShortInt;
function SameValueF(const A: Extended; B: Extended; Epsilon: Extended): Boolean;

implementation

{$I libs_common.inc}

function UpperCaseS(const S: string; LocaleOptions: TLocaleOptions): string;
begin
  Result := UpperCase(S, LocaleOptions);
end;

function LowerCaseS(const S: string; LocaleOptions: TLocaleOptions): string;
begin
  Result := LowerCase(S, LocaleOptions);
end;

function CompareStrS(const S1, S2: string; LocaleOptions: TLocaleOptions): Integer;
begin
  Result := CompareStr(S1, S2, LocaleOptions);
end;

function SameStrS(const S1, S2: string; LocaleOptions: TLocaleOptions): Boolean;
begin
  Result := SameStr(S1, S2, LocaleOptions);
end;

function CompareTextS(const S1, S2: string; LocaleOptions: TLocaleOptions): Integer;
begin
  Result := CompareText(S1, S2, LocaleOptions);
end;

function SameTextS(const S1, S2: string; LocaleOptions: TLocaleOptions): Boolean;
begin
  Result := SameText(S1, S2, LocaleOptions);
end;

function FormatS(const Format: string; const Args: array of const; const AFormatSettings: TFormatSettings): string;
begin
  Result := SysUtils.Format(Format, Args, AFormatSettings);
end;

procedure FmtStrS(var Result: string; const Format: string; const Args: array of const; const AFormatSettings: TFormatSettings);
begin
  FmtStr(Result, Format, Args, AFormatSettings);
end;

function StrFmtS(Buffer, Format: PChar; const Args: array of const; const FormatSettings: TFormatSettings): PChar;
begin
  Result := StrFmt(Buffer, Format, Args, FormatSettings);
end;

function StrLFmtS(Buffer: PChar; MaxBufLen: Cardinal; Format: PChar; const Args: array of const; const FormatSettings: TFormatSettings): PChar;
begin
  Result := StrLFmt(Buffer, MaxBufLen, Format, Args, FormatSettings);
end;

function WideFormatS(const Format: WideString; const Args: array of const; const AFormatSettings: TFormatSettings): WideString;
begin
  Result := WideFormat(Format, Args, AFormatSettings);
end;

procedure WideFmtStrS(var Result: WideString; const Format: WideString; const Args: array of const; const AFormatSettings: TFormatSettings);
begin
  WideFmtStr(Result, Format, Args, AFormatSettings);
end;

function IntToHexD(Value: Integer; Digits: Integer): string;
begin
  Result := IntToHex(Value, Digits);
end;

function Int64ToHexD(Value: Int64; Digits: Integer): string;
begin
  Result := IntToHex(Value, Digits);
end;

function UInt64ToHexD(Value: UInt64; Digits: Integer): string;
begin
  Result := IntToHex(Value, Digits);
end;

function ShortIntToHex(Value: ShortInt): string;
begin
  Result := IntToHex(Value);
end;

function ByteToHex(Value: Byte): string;
begin
  Result := IntToHex(Value);
end;

function SmallIntToHex(Value: SmallInt): string;
begin
  Result := IntToHex(Value);
end;

function WordToHex(Value: Word): string;
begin
  Result := IntToHex(Value);
end;

function CardinalToHex(Value: Cardinal): string;
begin
  Result := IntToHex(Value);
end;

function Int64ToHex(Value: Int64): string;
begin
  Result := IntToHex(Value);
end;

function UInt64ToHex(Value: UInt64): string;
begin
  Result := IntToHex(Value);
end;

function FileCreateA(const FileName: string; Rights: Integer): THandle;
begin
  Result := FileCreate(FileName, Rights);
end;

function FloatToStrS(Value: Extended; const FormatSettings: TFormatSettings): string;
begin
  Result := FloatToStr(Value, FormatSettings);
end;

function CurrToStrS(Value: Currency; const FormatSettings: TFormatSettings): string;
begin
  Result := CurrToStr(Value, FormatSettings);
end;

function FloatToStrFS(Value: Extended; Format: TFloatFormat; Precision: Integer; Digits: Integer; const FormatSettings: TFormatSettings): string;
begin
  Result := FloatToStrF(Value, Format, Precision, Digits, FormatSettings);
end;

function CurrToStrFS(Value: Currency; Format: TFloatFormat; Digits: Integer; const FormatSettings: TFormatSettings): string;
begin
  Result := CurrToStrF(Value, Format, Digits, FormatSettings);
end;

function FormatFloatS(const Format: string; Value: Extended; const FormatSettings: TFormatSettings): string;
begin
  Result := FormatFloat(Format, Value, FormatSettings);
end;

function FormatCurrS(const Format: string; Value: Currency; const FormatSettings: TFormatSettings): string;
begin
  Result := FormatCurr(Format, Value, FormatSettings);
end;

function StrToFloatS(const S: string; const FormatSettings: TFormatSettings): Extended;
begin
  Result := StrToFloat(S, FormatSettings);
end;

function StrToFloatDefS(const S: string; const Default: Extended; const FormatSettings: TFormatSettings): Extended;
begin
  Result := StrToFloatDef(S, Default, FormatSettings);
end;

function TryStrToFloatS(const S: string; out Value: Extended; const FormatSettings: TFormatSettings): Boolean;
begin
  Result := TryStrToFloat(S, Value, FormatSettings);
end;

function TryStrToFloatS(const S: string; out Value: Double; const FormatSettings: TFormatSettings): Boolean;
begin
  Result := TryStrToFloat(S, Value, FormatSettings);
end;

function TryStrToFloatS(const S: string; out Value: Single; const FormatSettings: TFormatSettings): Boolean;
begin
  Result := TryStrToFloat(S, Value, FormatSettings);
end;

function StrToCurrS(const S: string; const FormatSettings: TFormatSettings): Currency;
begin
  Result := StrToCurr(S, FormatSettings);
end;

function StrToCurrDefS(const S: string; const Default: Currency; const FormatSettings: TFormatSettings): Currency;
begin
  Result := StrToCurrDef(S, Default, FormatSettings);
end;

function TryStrToCurrS(const S: string; out Value: Currency; const FormatSettings: TFormatSettings): Boolean;
begin
  Result := TryStrToCurr(S, Value, FormatSettings);
end;

function TextToExtended(const S: string; var Value: Extended): Boolean;
begin
  Result := TextToFloat(S, Value);
end;

function TextToDouble(const S: string; var Value: Double): Boolean;
begin
  Result := TextToFloat(S, Value);
end;

function TextToCurrency(const S: string; var Value: Currency): Boolean;
begin
  Result := TextToFloat(S, Value);
end;

function TextToExtendedS(const S: string; var Value: Extended; const AFormatSettings: TFormatSettings): Boolean;
begin
  Result := TextToFloat(S, Value, AFormatSettings);
end;

function TextToDoubleS(const S: string; var Value: Double; const AFormatSettings: TFormatSettings): Boolean;
begin
  Result := TextToFloat(S, Value, AFormatSettings);
end;

function TextToCurrencyS(const S: string; var Value: Currency; const AFormatSettings: TFormatSettings): Boolean;
begin
  Result := TextToFloat(S, Value, AFormatSettings);
end;

function DateToStrS(const DateTime: TDateTime; const AFormatSettings: TFormatSettings): string;
begin
  Result := DateToStr(DateTime, AFormatSettings);
end;

function TimeToStrS(const DateTime: TDateTime; const AFormatSettings: TFormatSettings): string;
begin
  Result := TimeToStr(DateTime, AFormatSettings);
end;

function DateTimeToStrS(const DateTime: TDateTime; const AFormatSettings: TFormatSettings): string;
begin
  Result := DateTimeToStr(DateTime, AFormatSettings);
end;

function StrToDateS(const S: string; const AFormatSettings: TFormatSettings): TDateTime;
begin
  Result := StrToDate(S, AFormatSettings);
end;

function StrToDateDefS(const S: string; const Default: TDateTime; const AFormatSettings: TFormatSettings): TDateTime;
begin
  Result := StrToDateDef(S, Default, AFormatSettings);
end;

function TryStrToDateS(const S: string; out Value: TDateTime; const AFormatSettings: TFormatSettings): Boolean;
begin
  Result := TryStrToDate(S, Value, AFormatSettings);
end;

function StrToTimeS(const S: string; const AFormatSettings: TFormatSettings): TDateTime;
begin
  Result := StrToTime(S, AFormatSettings);
end;

function StrToTimeDefS(const S: string; const Default: TDateTime; const AFormatSettings: TFormatSettings): TDateTime;
begin
  Result := StrToTimeDef(S, Default, AFormatSettings);
end;

function TryStrToTimeS(const S: string; out Value: TDateTime; const AFormatSettings: TFormatSettings): Boolean;
begin
  Result := TryStrToTime(S, Value, AFormatSettings);
end;

function StrToDateTimeS(const S: string; const AFormatSettings: TFormatSettings): TDateTime;
begin
  Result := StrToDateTime(S, AFormatSettings);
end;

function StrToDateTimeDefS(const S: string; const Default: TDateTime; const AFormatSettings: TFormatSettings): TDateTime;
begin
  Result := StrToDateTimeDef(S, Default, AFormatSettings);
end;

function TryStrToDateTimeS(const S: string; out Value: TDateTime; const AFormatSettings: TFormatSettings): Boolean;
begin
  Result := TryStrToDateTime(S, Value, AFormatSettings);
end;

function FormatDateTimeS(const Format: string; DateTime: TDateTime; const AFormatSettings: TFormatSettings): string;
begin
  Result := FormatDateTime(Format, DateTime, AFormatSettings);
end;

procedure DateTimeToStringS(var Result: string; const Format: string; DateTime: TDateTime; const AFormatSettings: TFormatSettings);
begin
  DateTimeToString(Result, Format, DateTime, AFormatSettings);
end;

function CreateOleObject(const ClassName: string): IDispatch;
begin
  Result := ComObj.CreateOleObject(ClassName);
end;

function GetActiveOleObject(const ClassName: string): IDispatch;
begin
  Result := ComObj.GetActiveOleObject(ClassName);
end;

function CreateComObject(const ClassID: TGUID): IUnknown;
begin
  Result := ComObj.CreateComObject(ClassID);
end;

procedure OleCheck(Result: HResult);
begin
  ComObj.OleCheck(Result);
end;

function Hypot_(const X, Y, Z: Extended): Extended;
begin
  Result := Hypot(X, Y, Z);
end;

function MinF(const A, B: Extended): Extended;
begin
  Result := Min(A, B);
end;

function MaxF(const A, B: Extended): Extended;
begin
  Result := Max(A, B);
end;

function CompareValueF(const A: Extended; B: Extended; Epsilon: Extended): ShortInt;
begin
  Result := CompareValue(A, B, Epsilon);
end;

function SameValueF(const A: Extended; B: Extended; Epsilon: Extended): Boolean;
begin
  Result := SameValue(A, B, Epsilon);
end;

initialization
  CoInitialize(nil);
end.
