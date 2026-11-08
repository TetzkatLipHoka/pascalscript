unit uPSUtils;

{$I PascalScript.inc}
interface


uses
  Classes, SysUtils {$IFDEF VER130}, Windows {$ENDIF};

const
  PSMainProcName = '!MAIN';

  PSMainProcNameOrg = 'Main Proc';

  PSLowBuildSupport = 12;

  PSCurrentBuildNo = 24; // 24: a record's layout, aligned or packed

  PSCurrentversion = '1.31';
  (*
  // Sample for checking library version:
  uses ... uPSUtils ...
  {$warn comparison_true off}
  {$if (not declared(PSCurrentversion)) or (PSCurrentversion < 1.31)}
    //{$warn message_directive on}{$MESSAGE WARN 'Need update RemObjects Pascal Script Library'}
    {$MESSAGE FATAL 'Need update RemObjects Pascal Script Library'}
  {$ifend}{$warnings on}
  *)

  PSValidHeader = 1397769801; // == "IFPS"

  PSAddrStackStart = 1610612736;

  PSAddrNegativeStackStart = 1073741824;
type
  {$IFDEF NEXTGEN}
    AnsiChar = UTF8Char;
    PAnsiChar = PUTF8Char;
    AnsiString = RawByteString;
    WideString = String;
  {$ELSE !NEXTGEN}
    {.$if not declared(AnsiChar)}
    {$IFNDEF FPC}{$IFNDEF DELPHI4UP}
    AnsiChar = Char;
    PAnsiChar = ^AnsiChar;
    {$ENDIF}{$ENDIF}
    {.$ifend}
    //
    {.$if not declared(AnsiString)}
    {$IFNDEF FPC}{$IFNDEF DELPHI4UP}
    AnsiString = string;
    PAnsiString = ^AnsiString;
    {$ENDIF}{$ENDIF}
    {.$ifend}
  {$ENDIF !NEXTGEN}

  { pre-D2010 declares NativeInt/NativeUInt as Int64 (or not at all, D7);
    redeclare platform-sized. FPC has correct ones and no CompilerVersion. }
  {$IFNDEF FPC}
  {$IF CompilerVersion <= 20}
  NativeUInt = Cardinal;
  NativeInt  = Integer;
  {$IFEND}
  {$ENDIF}

  { PS_NATIVESTRINGS: TbtChar/TbtPChar/TbtString follow the host compiler's
    native types (Delphi 2009+ = Unicode); without it they are the Ansi types }
  {$IFDEF PS_NATIVESTRINGS}
  TbtChar = Char;
  TbtPChar = PChar;
  TbtString = {$IFDEF FPC}type {$ENDIF} string;
  TbtPString = PString;
  {$ELSE !PS_NATIVESTRINGS}
  TbtChar = {$IFDEF DELPHI4UP}AnsiChar{$ELSE}CHAR{$ENDIF};
  TbtPChar = PAnsiChar;
  TbtString = {$IFDEF FPC}type {$ENDIF} AnsiString;
  TbtPString = PAnsiString;
  {$ENDIF !PS_NATIVESTRINGS}
  TbtAnsiChar = {$if declared(AnsiChar)}AnsiChar{$else}{$if SizeOf(Char)=1}Char{$else}Byte{$ifend}{$ifend};
  { always-Ansi string, independent of PS_NATIVESTRINGS; used for the script
    AnsiString type (btAnsiString) and for compiled bytecode buffers, which the
    runtime executes byte-wise }
  TbtAnsiString = AnsiString;
  TbtPAnsiChar = PAnsiChar;
//  TbtWideChar = WideChar;

  TPSBaseType = Byte;

  TPSVariableType = (ivtGlobal, ivtParam, ivtVariable);

const

  btReturnAddress   = 0;

  btU8              = 1;

  btS8              = 2;

  btU16             = 3;

  btS16             = 4;

  btU32             = 5;

  btS32             = 6;

  btSingle          = 7;

  btDouble          = 8;

  btExtended        = 9;

  btString          = 10;

  btRecord          = 11;

  btArray           = 12;

  btPointer         = 13;

  btPChar           = 14;

  btResourcePointer = 15;

  btVariant         = 16;

{$IFNDEF PS_NOINT64}
  btS64             = 17;
{$ENDIF}

  btChar            = 18;

{$IFNDEF PS_NOWIDESTRING}
  btWideString      = 19;

  btWideChar        = 20;
{$ENDIF}

  btProcPtr         = 21;

  btStaticArray     = 22;

  btSet             = 23;

  btCurrency        = 24;

  btClass           = 25;

  btInterface       = 26;

  btNotificationVariant = 27;

  btUnicodeString   = 28;

{$IFNDEF PS_NOUINT64}
  btu64             = 29;
{$ENDIF}

  btPWideChar       = 30;

  { always-Ansi base types: with PS_NATIVESTRINGS the btChar/btString/btPChar
    base types follow the compiler's native (wide) types, so the script types
    AnsiChar/AnsiString/PAnsiChar need their own base types }
  btAnsiChar        = 31;

  btAnsiString      = 32;

  btPAnsiChar       = 33;

  btType = 130;

  btEnum = 129;

  btExtClass = 131;

// Small hash maker:
function MakeHash(const s: ShortString): Longint; overload;
function MakeHash(const S: AnsiString): Longint; overload;
function MakeHash(const V: WideString): Longint; overload;

const
{ Script internal command: Assign command<br>
    Command: TPSCommand;<br>
    VarDest, // no data<br>
    VarSrc: TPSVariable;<br>
}
  CM_A = 0;
{ Script internal command: Calculate Command<br>
    Command: TPSCommand; <br>
    CalcType: Byte;<br>
    <i><br>
      0 = +<br>
      1 = -<br>
      2 = *<br>
      3 = /<br>
      4 = MOD<br>
      5 = SHL<br>
      6 = SHR<br>
      7 = AND<br>
      8 = OR<br>
      9 = XOR<br>
      10 = AS<br>
    </i><br>
    VarDest, // no data<br>
    VarSrc: TPSVariable;<br>
<br>
}
  CM_CA = 1;
{ Script internal command: Push<br>
    Command: TPSCommand; <br>
    Var: TPSVariable;<br>
}
  CM_P = 2;
{ Script internal command: Push Var<br>
    Command: TPSCommand; <br>
    Var: TPSVariable;<br>
}
  CM_PV = 3;
{ Script internal command: Pop<br>
    Command: TPSCommand; <br>
}
  CM_PO = 4;
{ Script internal command: Call<br>
    Command: TPSCommand; <br>
    ProcNo: Longword;<br>
}
  Cm_C = 5;
{ Script internal command: Goto<br>
    Command: TPSCommand; <br>
    NewPosition: Longint; //relative to end of this instruction<br>
}
  Cm_G = 6;
{ Script internal command: Conditional Goto<br>
    Command: TPSCommand; <br>
    NewPosition: LongWord; //relative to end of this instruction<br>
    Var: TPSVariable; // no data<br>
}
  Cm_CG = 7;
{ Script internal command: Conditional NOT Goto<br>
    Command: TPSCommand; <br>
    NewPosition: LongWord; // relative to end of this instruction<br>
    Var: TPSVariable; // no data<br>
}
  Cm_CNG = 8;
{ Script internal command: Ret<br>
    Command: TPSCommand; <br>
}
  Cm_R = 9;
{ Script internal command: Set Stack Type<br>
    Command: TPSCommand; <br>
    NewType: LongWord;<br>
    OffsetFromBase: LongWord;<br>
}
  Cm_ST = 10;
{ Script internal command: Push Type<br>
    Command: TPSCommand; <br>
    FType: LongWord;<br>
}
  Cm_Pt = 11;
{ Script internal command: Compare<br>
    Command: TPSCommand; <br>
    CompareType: Byte;<br>
    <i><br>
     0 = &gt;=<br>
     1 = &lt;=<br>
     2 = &gt;<br>
     3 = &lt;<br>
     4 = &lt;&gt<br>
     5 = =<br>
     6 = IN<br>
     7 = IS<br>
    <i><br>
    IntoVar: TPSAssignment;<br>
    Compare1, Compare2: TPSAssigment;<br>
}
  CM_CO = 12;
{ Script internal command: Call Var<br>
    Command: TPSCommand; <br>
    Var: TPSVariable;<br>
}
  Cm_cv = 13;
{ Script internal command: Set Pointer<br>
    Command: TPSCommand; <br>
    VarDest: TPSVariable;<br>
    VarSrc: TPSVariable;<br>
}
  cm_sp = 14;
{ Script internal command: Boolean NOT<br>
    Command: TPSCommand; <br>
    Var: TPSVariable;<br>
}
  cm_bn = 15;
{ Script internal command: Var Minus<br>
    Command: TPSCommand; <br>
    Var: TPSVariable;
}
  cm_vm = 16;
{ Script internal command: Set Flag<br>
    Command: TPSCommand; <br>
    Var: TPSVariable;<br>
    DoNot: Boolean;<br>
}
  cm_sf = 17;
{ Script internal command: Flag Goto<br>
    Command: TPSCommand; <br>
    Where: Cardinal;<br>
}
  cm_fg = 18;
{ Script internal command: Push Exception Handler<br>
    Command: TPSCommand; <br>
    FinallyOffset,<br>
    ExceptionOffset, // FinallyOffset or ExceptionOffset need to be set.<br>
    Finally2Offset,<br>
    EndOfBlock: Cardinal;<br>
}
  cm_puexh = 19;
{ Script internal command: Pop Exception Handler<br>
    Command:TPSCommand; <br>
    Position: Byte;<br>
    <i> 0 = end of try/finally/exception block;<br>
      1 = end of first finally<br>
      2 = end of except<br>
      3 = end of second finally<br>
      4 = a jump leaving the frame (Break, Continue)<br>
    </i><br>
}
  cm_poexh = 20;
{ Script internal command: Integer NOT<br>
    Command: TPSCommand; <br>
    Var: TPSVariable;<br>
}
  cm_in = 21;
  {Script internal command: Set Stack Pointer To Copy<br>
      Command: TPSCommand; <br>
    VarDest, VarSrc: TPSVariable;<br>
}
  cm_spc = 22;
  {Script internal command: Inc<br>
    Command: TPSCommand; <br>
    Var: TPSVariable;<br>
  }
  cm_inc = 23;
  {Script internal command: Dec<br>
      Command: TPSCommand; <br>
    Var: TPSVariable;<br>
  }
  cm_dec = 24;
  {Script internal command: nop<br>
      Command: TPSCommand; <br>}
  cm_nop = 255;
{ Script internal command: Pop and Goto<br>
    Command: TPSCommand; <br>
    NewPosition: Longint; //relative to end of this instruction<br>
}
  Cm_PG = 25;
{ Script internal command: Pop*2 and Goto<br>
    Command: TPSCommand; <br>
    NewPosition: Longint; //relative to end of this instruction<br>
}
  Cm_P2G = 26;


type

  TbtU8 = Byte;

  TbtS8 = ShortInt;

  TbtU16 = Word;

  TbtS16 = SmallInt;

  TbtU32 = Cardinal;

  TbtS32 = Longint;

  TbtSingle = Single;

  TbtDouble = double;

  TbtExtended = Extended;

  tbtCurrency = Currency;

{$IFNDEF PS_NOINT64}
  tbts64 = int64;
{$ENDIF}

{$IFNDEF PS_NOUINT64}
  {$if declared(UInt64)}
  TbtU64 = UInt64;
  {$else}
  TbtU64 = Int64;
  {$ifend}
{$ENDIF}


{$IFNDEF PS_NOWIDESTRING}
  TbtWideString = WideString;

  tbtUnicodeString =
    {$IFDEF FPC}
      UnicodeString
    {$ELSE}
      {$IFDEF UNICODE}UnicodeString{$ELSE}WideString{$ENDIF}
    {$ENDIF};

  tbtwidechar = widechar;
  tbtNativeString = {$IFDEF DELPHI2009UP}tbtUnicodeString{$ELSE}tbtString{$ENDIF};
{$ENDIF}
{$IFDEF FPC}
  IPointer = PtrUInt;
{$ELSE}
  {$IFDEF DELPHI16UP}
    IPointer = NativeUInt;
  {$ELSE}
    IPointer = Cardinal;
  {$ENDIF}
{$ENDIF}
  TPSCallingConvention = (cdRegister, cdPascal, cdCdecl, cdStdCall, cdSafeCall);


const

  PointerSize = IPointer(SizeOf( Pointer ));
  PointerSize2 = IPointer(2*PointerSize);
  MaxListSize = Maxint div 16;

type

  PPointerList = ^TPointerList;

  TPointerList = array[0..MaxListSize - 1] of Pointer;


  TPSList = class(TObject)
  protected

    FData: PPointerList;

    FCapacity: Cardinal;

    FCount: Cardinal;

    FCheckCount: Cardinal;
  private
    function GetItem(Nr: Longint): Pointer;
    procedure SetItem(Nr: Longint; P: Pointer);
  public
    {$IFNDEF PS_NOSMARTLIST}

    procedure Recreate;
    {$ENDIF}

    property Data: PPointerList read FData;

    constructor Create;

    function IndexOf(P: Pointer): Longint;

    destructor Destroy; override;

    property Count: Cardinal read FCount;

    property Items[nr: Longint]: Pointer read GetItem write SetItem; default;

    function Add(P: Pointer): Longint;

    procedure AddBlock(List: PPointerList; Count: Longint);

    procedure Remove(P: Pointer);

    procedure Delete(Nr: Cardinal);

    procedure DeleteLast;

    procedure Clear; virtual;
  end;
  TIFList = TPSList;

  TPSStringList = class(TObject)
  private
    List: TPSList;
    function GetItem(Nr: LongInt): TbtString;
    procedure SetItem(Nr: LongInt; const s: TbtString);
  public

    function Count: LongInt;

    property Items[Nr: Longint]: TbtString read GetItem write SetItem; default;


    procedure Add(const P: TbtString);

    procedure Delete(NR: LongInt);

    procedure Clear;

    constructor Create;

    destructor Destroy; override;
  end;
  TIFStringList = TPSStringList;

  TPSUnitList = class;

  TPSUnit = class(TObject)
  private
    fList     : TPSUnitList;
    fUnits    : TPSList;
    fUnitName : TbtString;
    procedure SetUnitName(const Value: TbtString);
  public
    constructor Create(List: TPSUnitList);

    destructor Destroy; override;

    procedure AddUses(const pUnitName: TbtString);

    function HasUses(pUnitName: TbtString): Boolean;

    { the position, among the units this one's uses clause names, of its last
      naming of the unit pUnitName; -1 where it names none so }
    function UsesIndex(const pUnitName: TbtString): Longint;

    {.$WARNINGS OFF}
    property UnitName: TbtString read fUnitName write SetUnitName;
    {.$WARNINGS ON}
  end;

  TPSUnitList = class
  private
    fList: TPSList;
    function Add: TPSUnit;

  public
    constructor Create;

    function GetUnit(UnitName: TbtString): TPSUnit;

    destructor Destroy; override;
  end;



type

  TPSPasToken = (
    CSTI_EOF,

    CSTIINT_Comment,
    CSTIINT_WhiteSpace,

    CSTI_Identifier,
    CSTI_SemiColon,
    CSTI_Comma,
    CSTI_Period,
    CSTI_Colon,
    CSTI_OpenRound,
    CSTI_CloseRound,
    CSTI_OpenBlock,
    CSTI_CloseBlock,
    CSTI_Assignment,
    CSTI_Equal,
    CSTI_NotEqual,
    CSTI_Greater,
    CSTI_GreaterEqual,
    CSTI_Less,
    CSTI_LessEqual,
    CSTI_Plus,
    CSTI_Minus,
    CSTI_Divide,
    CSTI_Multiply,
    CSTI_Integer,
    CSTI_Real,
    CSTI_String,
    CSTI_Char,
    CSTI_HexInt,
    CSTI_AddressOf,
    CSTI_Dereference,
    CSTI_TwoDots,

    CSTII_and,
    CSTII_array,
    CSTII_begin,
    CSTII_case,
    CSTII_const,
    CSTII_div,
    CSTII_do,
    CSTII_downto,
    CSTII_else,
    CSTII_end,
    CSTII_for,
    CSTII_function,
    CSTII_if,
    CSTII_in,
    CSTII_mod,
    CSTII_not,
    CSTII_of,
    CSTII_or,
    CSTII_procedure,
    CSTII_program,
    CSTII_repeat,
    CSTII_record,
    CSTII_set,
    CSTII_shl,
    CSTII_shr,
    CSTII_then,
    CSTII_to,
    CSTII_type,
    CSTII_until,
    CSTII_uses,
    CSTII_var,
    CSTII_while,
    CSTII_with,
    CSTII_xor,
    CSTII_exit,
    CSTII_class,
    CSTII_constructor,
    CSTII_destructor,
    CSTII_inherited,
    CSTII_private,
    CSTII_public,
    CSTII_published,
    CSTII_protected,
    CSTII_property,
    CSTII_virtual,
    CSTII_override,
    //CSTII_default, //Birb
    CSTII_As,
    CSTII_Is,
    CSTII_Unit,
    CSTII_Try,
    CSTII_Except,
    CSTII_Finally,
    CSTII_External,
    CSTII_Forward,
    CSTII_Export,
    CSTII_Label,
    CSTII_Goto,
    CSTII_Chr,
    CSTII_Ord,
    CSTII_Interface,
    CSTII_Implementation,
    CSTII_initialization,            //* Nvds
    CSTII_finalization,              //* Nvds
    CSTII_out,
    CSTII_nil
    );

  TPSParserErrorKind = (
    iNoError,
    iCommentError,
    iStringError,
    iCharError,
    iSyntaxError
  );
  TPSParserErrorEvent = procedure (Parser: TObject; Kind: TPSParserErrorKind) of object;


  TPSPascalParserStateLevel = (pslMini, pslFull);
  TPSPascalParserStateData = record
    FLevel: TPSPascalParserStateLevel;
    //
    FLastEnterPos, FRow, FRealPosition, FTokenLength: Cardinal;
    FTokenId: TPSPasToken;
    FToken: TbtString;
    FOriginalToken: TbtString;
    FTokenRow, FTokenLineStart: Cardinal;
    FScopedEnums: Boolean;
    FMinEnumSize: Byte;
  end;

  TPSPascalParser = class
  protected
    FData: TbtString;
    FText: TbtPChar;
    FLastEnterPos, FRow, FRealPosition, FTokenLength: Cardinal;
    { where the current token starts: its row and that row's first position }
    FTokenRow, FTokenLineStart: Cardinal;
    FTokenId: TPSPasToken;
    FToken: TbtString;
    FOriginalToken: TbtString;
    FParserError: TPSParserErrorEvent;
    FEnableComments: Boolean;
    FEnableWhitespaces: Boolean;
    FScopedEnums: Boolean;
    FMinEnumSize: Byte;
    function GetCol: Cardinal;
    procedure ReadDirective;
    // only applicable when Token in [CSTI_Identifier, CSTI_Integer, CSTI_Real, CSTI_String, CSTI_Char, CSTI_HexInt]
  public
    procedure StateSave(out AState: TPSPascalParserStateData; ALevel: TPSPascalParserStateLevel);
    procedure StateRestore(var AState: TPSPascalParserStateData);

    property EnableComments: Boolean read FEnableComments write FEnableComments;

    { what the directives read so far ask of an enumeration declared now, as Delphi has them:
      $SCOPEDENUMS ON its members are named only through the type, $Z2, $Z4 or
      $MINENUMSIZE 2/4 its least size in bytes (1 for $Z1, and before any) }
    property ScopedEnums: Boolean read FScopedEnums;
    property MinEnumSize: Byte read FMinEnumSize;

    property EnableWhitespaces: Boolean read FEnableWhitespaces write FEnableWhitespaces;

    procedure Next; virtual;

    property GetToken: TbtString read FToken;

    property OriginalToken: TbtString read FOriginalToken;

    property CurrTokenPos: Cardinal read FRealPosition;
    property CurrTokenLength: Cardinal read FTokenLength;

    property CurrTokenID: TPSPasToken read FTokenId;

    property Row: Cardinal read FTokenRow;

    property Col: Cardinal read GetCol;

    procedure SetText(const Data: TbtString); virtual;

    property OnParserError: TPSParserErrorEvent read FParserError write FParserError;
  end;

function FastLowerCase(const s: TbtString): TbtString;

function Fw(const S: TbtString): TbtString;

function FastUpperCase(const s: TbtString): TbtString;

function GRFW(var s: TbtString): TbtString;
function GRLW(var s: TbtString): TbtString;

{ aText as ANSI text in aBuffer, which holds aBufSize bytes: at most aBufSize - 1 of them, ending on a
  whole character, and a #0 after them.  Returns the bytes copied; nothing is written where aBuffer is
  nil or aBufSize is not positive.  A trailing half of a character in aText -- a lead byte, or a high
  surrogate whose low one is missing -- is dropped. }
function PSTextToAnsiBuffer(const aText: string; aBuffer: PAnsiChar; aBufSize: Integer): Integer;

{ A script character -- an ANSI character -- as the 16-bit character the ANSI code page maps it to,
  and the reverse, each converted as the system converts text to and from the ANSI code page: a
  16-bit character the code page lacks becomes its best-fit character there where it has one, and
  '?' where it has none or needs two bytes for it. }
function PSAnsiCharToWideChar(aChar: AnsiChar): WideChar;
function PSWideCharToAnsiChar(aChar: WideChar): AnsiChar;

const

  FCapacityInc = 32;
{$IFNDEF PS_NOSMARTLIST}

  FMaxCheckCount = (FCapacityInc div 4) * 64;
{$ENDIF}

{$IFDEF VER130}
function WideUpperCase(const S: WideString): WideString;
function WideLowerCase(const S: WideString): WideString;
{$ENDIF}

{$IF CompilerVersion < 23}
function ValUInt64( const s: string; var v: UInt64 ): Integer;
function StrToUInt64( const s: string ): UInt64;
function StrToUInt64Def( const s: string; Default : UInt64 ): UInt64;
function UIntToStr( UInt : UInt64 ): string;
{$IFEND}

function IsIntType(b: TPSBaseType): Boolean;
function IsCharType(b: TPSBaseType): Boolean;
function IsStringType(b: TPSBaseType): Boolean;
function IsStringOrCharType(b: TPSBaseType): Boolean;
function IsRealType(b: TPSBaseType): Boolean;
function IsIntRealType(b: TPSBaseType): Boolean;
function BoolToTxt(B: Boolean): string; {$ifdef INLINE_SUPPORT} inline; {$endif}

{ locale-independent float parsing ('.' decimal separator) for the script
  builtin StrToFloat; raises on invalid input (upstream helper) }
function StrToFloat(const s: TbtString): Extended;
{ Always use a dot as decimal separator, like StrToFloat expects }
function FloatToStr(E: Extended): TbtString;
function CurrToStr(C: Currency): TbtString;

implementation

{$IF CompilerVersion < 23}
uses
  Variants;
{$IFEND}

{ aCount less any high surrogate its characters of aText end on }
function _WholeCharCount(const aText: string; aCount: Integer): Integer;
begin
  Result := aCount;
  {$IFDEF UNICODE}
  while (Result > 0) and (Ord(aText[Result]) >= $D800) and (Ord(aText[Result]) <= $DBFF) do
    Dec(Result);
  {$ENDIF}
end;

function PSTextToAnsiBuffer(const aText: string; aBuffer: PAnsiChar; aBufSize: Integer): Integer;
var
  lAnsi : AnsiString;
  lLow  : Integer;
  lHigh : Integer;
  lMid  : Integer;
begin
  Result := 0;
  if (aBuffer = nil) or (aBufSize <= 0) then
    Exit;
  lHigh := _WholeCharCount(aText, Length(aText));
  lAnsi := AnsiString(Copy(aText, 1, lHigh));
  if Length(lAnsi) >= aBufSize then begin
    { the longest beginning that fits, by halves: a longer beginning never
      converts to fewer bytes }
    lLow := 0;
    while lHigh - lLow > 1 do begin
      lMid := lLow + (lHigh - lLow) div 2;
      if Length(AnsiString(Copy(aText, 1, lMid))) < aBufSize then
        lLow := lMid
      else
        lHigh := lMid;
    end;
    lAnsi := AnsiString(Copy(aText, 1, _WholeCharCount(aText, lLow)));
  end;
  Result := Length(lAnsi);
  {$IFNDEF UNICODE}
  if (Result > 0) and (ByteType(lAnsi, Result) = mbLeadByte) then
    Dec(Result);
  {$ENDIF}
  if Result > 0 then
    Move(PAnsiChar(lAnsi)^, aBuffer^, Result);
  aBuffer[Result] := #0;
end;

function PSAnsiCharToWideChar(aChar: AnsiChar): WideChar;
var
  lText : WideString;
begin
  lText := WideString(AnsiString(aChar));
  if Length(lText) = 1 then
    Result := lText[1]
  else
    Result := '?';
end;

function PSWideCharToAnsiChar(aChar: WideChar): AnsiChar;
var
  lText : AnsiString;
begin
  lText := AnsiString(WideString(aChar));
  if Length(lText) = 1 then
    Result := lText[1]
  else
    Result := '?';
end;

{$if Defined( DELPHI3UP ) or Defined( FPC )}
resourceString
{$ELSE}
const
{$IFEND}
  RPS_InvalidFloat = 'Invalid float';

function StrToFloat(const s: TbtString): Extended;
var
  i: longint;
begin
  // upstream PR #299: Val() misparses on Delphi/Linux, use the invariant
  // RTL parser there (POSIX instead of LINUX so Kylix keeps the Val path)
  {$IFDEF POSIX}
  {$IFNDEF FPC}
  Result := SysUtils.StrToFloat(string(s), TFormatSettings.Invariant);
  Exit;
  {$ENDIF}
  {$ENDIF}
  Val(string(s), Result, i);
  if i <> 0 then raise Exception.Create(RPS_InvalidFloat);
end;

{$IFDEF FPC}{$DEFINE PS_HAVEFORMATSETTINGS}{$ENDIF}
{$IFDEF DELPHI7UP}{$DEFINE PS_HAVEFORMATSETTINGS}{$ENDIF}

{$IFDEF PS_HAVEFORMATSETTINGS}
var
  DotFormatSettings: TFormatSettings;
{$ENDIF}

function FloatToStr(E: Extended): TbtString;
{$IFNDEF PS_HAVEFORMATSETTINGS}
var
  s: tbtstring;
{$ENDIF}
begin
{$IFDEF PS_HAVEFORMATSETTINGS}
  Result := TbtString(SysUtils.FloatToStr(E, DotFormatSettings));
{$ELSE}
  Str(e:0:12, s);
  Result := s;
{$ENDIF}
end;

function CurrToStr(C: Currency): TbtString;
{$IFNDEF PS_HAVEFORMATSETTINGS}
var
  s: tbtstring;
{$ENDIF}
begin
{$IFDEF PS_HAVEFORMATSETTINGS}
  Result := TbtString(SysUtils.CurrToStr(C, DotFormatSettings));
{$ELSE}
  Str(c:0:4, s);
  Result := s;
{$ENDIF}
end;

{$IFDEF VER130}

function WideUpperCase(const S: WideString): WideString;
var
  Len: Integer;
begin
  // CharUpperBuffW is stubbed out on Win9x platofmrs
  if Win32Platform = VER_PLATFORM_WIN32_NT then
  begin
    Len := Length(S);
    SetString(Result, PWideChar(S), Len);
    if Len > 0 then CharUpperBuffW(Pointer(Result), Len);
  end
  else
    Result := AnsiUpperCase(S);
end;

function WideLowerCase(const S: WideString): WideString;
var
  Len: Integer;
begin
  // CharLowerBuffW is stubbed out on Win9x platofmrs
  if Win32Platform = VER_PLATFORM_WIN32_NT then
  begin
    Len := Length(S);
    SetString(Result, PWideChar(S), Len);
    if Len > 0 then CharLowerBuffW(Pointer(Result), Len);
  end
  else
    Result := AnsiLowerCase(S);
end;

{$ENDIF}

function BoolToTxt(B: Boolean): string;
begin
  if B
  then Result := 'True'
  else Result := 'False';
end;

function MakeHash(const s: ShortString): Longint;
{small hash maker}
var
  I: Integer;
begin
  Result := 0;
  for I := 1 to Length(s) do
    Result := ((Result shl 7) or (Result shr 25)) + Ord(s[I]);
end;

function MakeHash(const S: AnsiString): Longint;
var
  I: Integer;
begin
  Result := 0;
  for I := 1 to Length(S) do
    Result := ((Result shl 7) or (Result shr 25)) + Ord(S[I]);
end;
function MakeHash(const V: WideString): Longint;
var
  I: Integer;
  S: AnsiString;
begin
  Result := 0;
  S := AnsiString(V);
  for I := 1 to Length(S) do
    Result := ((Result shl 7) or (Result shr 25)) + Ord(S[I]);
end;

function GRFW(var s: TbtString): TbtString;
var
  l: Longint;
begin
  l := 1;
  while l <= Length(s) do
  begin
    if s[l] = ' ' then
    begin
      Result := copy(s, 1, l - 1);
      Delete(s, 1, l);
      exit;
    end;
    l := l + 1;
  end;
  Result := s;
  s := '';
end;

function GRLW(var s: TbtString): TbtString;
var
  l: Longint;
begin
  l := Length(s);
  while l >= 1 do
  begin
    if s[l] = ' ' then
    begin
      Result := copy(s, l+1, MaxInt);
      Delete(s, l, MaxInt);
      exit;
    end;
    Dec(l);
  end;
  Result := s;
  s := '';
end;

//-------------------------------------------------------------------

constructor TPSList.Create;
begin
  inherited Create;
  FCount := 0;
  FCapacity := 16;
  {$IFNDEF PS_NOSMARTLIST}
  FCheckCount := 0;
  {$ENDIF}
  GetMem(FData, FCapacity * PointerSize);
end;


function MM(i1,i2: Integer): Integer;
begin
  if ((i1 div i2) * i2) < i1 then
    mm := (i1 div i2 + 1) * i2
  else
    mm := (i1 div i2) * i2;
end;

{$IFNDEF PS_NOSMARTLIST}
procedure TPSList.Recreate;
var
  NewData: PPointerList;
  NewCapacity: Cardinal;
  I: Longint;

begin

  FCheckCount := 0;
  NewCapacity := mm(FCount, FCapacityInc);
  if NewCapacity < 64 then NewCapacity := 64;
  { trimming the block is no part of the list's state: when the new block
    cannot be had, the list keeps its own }
  NewData := nil;
  try
    GetMem(NewData, NewCapacity * PointerSize);
  except
    on EOutOfMemory do
      NewData := nil;
  end;
  { left after the handler: Delphi XE3 to XE5 for Win64 keep the exception object of a handler left by a jump }
  if NewData = nil then
    Exit;
  for I := 0 to Longint(FCount) -1 do
  begin
    NewData^[i] := FData^[I];
  end;
  FreeMem(FData, FCapacity * PointerSize);
  FData := NewData;
  FCapacity := NewCapacity;
end;
{$ENDIF}

//-------------------------------------------------------------------

function TPSList.Add(P: Pointer): Longint;
begin
  if FCount >= FCapacity then
  begin
    { the block first: when it cannot grow, the list is as it was }
    ReAllocMem(FData, (FCapacity + FCapacityInc) * PointerSize);
    Inc(FCapacity, FCapacityInc);
  end;
  FData[FCount] := P; // Instead of SetItem
  Result := FCount;
  Inc(FCount);
{$IFNDEF PS_NOSMARTLIST}
  Inc(FCheckCount);
  if FCheckCount > FMaxCheckCount then Recreate;
{$ENDIF}
end;

procedure TPSList.AddBlock(List: PPointerList; Count: Longint);
var
  L: Longint;
  lNew: PPointerList;
  lOld: PPointerList;

begin
  lOld := nil;
  if Longint(FCount) + Count > Longint(FCapacity) then
  begin
    { the block added may lie in this list, so the old block stands until it
      has been read; when the new one cannot be had, the list is as it was }
    GetMem(lNew, (FCapacity + Cardinal(mm(Count, FCapacityInc))) * PointerSize);
    Move(FData^, lNew^, FCount * PointerSize);
    lOld := FData;
    FData := lNew;
    Inc(FCapacity, mm(Count, FCapacityInc));
  end;
  for L := 0 to Count -1 do
  begin
    FData^[FCount] := List^[L];
    Inc(FCount);
  end;
  if Assigned(lOld) then
    FreeMem(lOld);
{$IFNDEF PS_NOSMARTLIST}
  Inc(FCheckCount);
  if FCheckCount > FMaxCheckCount then Recreate;
{$ENDIF}
end;


//-------------------------------------------------------------------

procedure TPSList.DeleteLast;
begin
  if FCount = 0 then Exit;
  Dec(FCount);
{$IFNDEF PS_NOSMARTLIST}
    Inc(FCheckCount);
    if FCheckCount > FMaxCheckCount then Recreate;
{$ENDIF}
end;



procedure TPSList.Delete(Nr: Cardinal);
begin
  if FCount = 0 then Exit;
  if Nr < FCount then
  begin
    {dec count first, so we move one element less in the move below}
    Dec(FCount);
    {only move if we aren't deleting the last element}
    if Nr < FCount then
      Move(FData[Nr + 1], FData[Nr], (FCount - Nr) * PointerSize);
{$IFNDEF PS_NOSMARTLIST}
    Inc(FCheckCount);
    if FCheckCount > FMaxCheckCount then Recreate;
{$ENDIF}
  end;
end;
//-------------------------------------------------------------------

procedure TPSList.Remove(P: Pointer);
var
  I: Cardinal;
begin
  if FCount = 0 then Exit;
  I := 0;
  while I < FCount do
  begin
    if FData[I] = P then
    begin
      Delete(I);
      Exit;
    end;
    Inc(I);
  end;
end;
//-------------------------------------------------------------------

procedure TPSList.Clear;
begin
  FCount := 0;
{$IFNDEF PS_NOSMARTLIST}
  Recreate;
{$ENDIF}
end;
//-------------------------------------------------------------------

destructor TPSList.Destroy;
begin
  FreeMem(FData, FCapacity * PointerSize);
  inherited;
end;
//-------------------------------------------------------------------

procedure TPSList.SetItem(Nr: Longint; P: Pointer);
begin
  if (FCount = 0) or (Cardinal(Nr) >= FCount) then
    Exit;
  FData[Nr] := P;
end;
//-------------------------------------------------------------------

function TPSList.GetItem(Nr: Longint): Pointer;  {12}
begin
  if Cardinal(Nr) < FCount then
     GetItem := FData[Nr]
  else
    GetItem := nil;
end;



//-------------------------------------------------------------------

function TPSStringList.Count: LongInt;
begin
  if Assigned( self ) and Assigned(List) then
    Result := List.Count
  else
     Result := 0;
end;

//-------------------------------------------------------------------

function TPSStringList.GetItem(Nr: LongInt): TbtString;
var
  S: TbtPString;
begin
  Result := '';
  if Assigned( self ) and Assigned(List) then
    begin
    s := List.GetItem(Nr);
    if s <> nil then
      Result := s^;
    end;
end;
//-------------------------------------------------------------------


procedure TPSStringList.SetItem(Nr: LongInt; const s: TbtString);
var
  p: TbtPString;
begin
  p := List.GetItem(Nr);
  if p = nil
    then
    Exit;
  p^ := s;
end;
//-------------------------------------------------------------------

procedure TPSStringList.Add(const P: TbtString);
var
  w: TbtPString;
begin
  new(w);
  w^ := p;
  List.Add(w);
end;
//-------------------------------------------------------------------

procedure TPSStringList.Delete(NR: LongInt);
var
  W: TbtPString;
begin
  W := list.getitem(nr);
  if w<>nil then
  begin
    dispose(w);
  end;
  list.Delete(Nr);
end;

procedure TPSStringList.Clear;
var
  W: TbtPString;
  i: Integer;
begin
  if ( List.Count < 1 ) then
    Exit;

  for i := List.Count-1 downto 0 do
  begin
    W := List.FData[i]; // == List.GetItem(i);
    if (W <> nil) then
    begin
      List.FData[i] := nil;
      Dispose(W);
    end;
  end;
  List.Clear;
end;


constructor TPSStringList.Create;
begin
  inherited Create;
  List := TPSList.Create;
end;

destructor TPSStringList.Destroy;
begin
  Clear;
  List.free;
  inherited;
end;

//-------------------------------------------------------------------


function Fw(const S: TbtString): TbtString; //  First word
var
  x: integer;
begin
  x := pos(tbtstring(' '), s);
  if x > 0
    then Fw := Copy(S, 1, x - 1)
  else Fw := S;
end;
//-------------------------------------------------------------------
function FastUpperCase(const s: TbtString): TbtString;
{$if SizeOf(TbtChar)=2}
begin
  Result := UpperCase(S);
end;
{$ELSE}
{Fast uppercase}
var
  p: TbtPChar;
begin
  Result := S;
  if Length(Result) > 0 then
  begin
    { the cast below does not make the text unique: S's other references would change too }
    UniqueString(Result);
    p := TbtPChar(Result);
    while p^ <> #0 do
    begin
      {$if declared(CharInSet)}
      if CharInSet(p^,   [#97..#122]) then
      {$else}
      if (         p^ in [#97..#122]) then
      {$ifend}
        p^ := TbtChar(Ord(p^) - 32);
      Inc(p);
    end;
  end;
end;
{$IFEND}

function FastLowerCase(const s: TbtString): TbtString;
{$if SizeOf(TbtChar)=2}
begin
  Result := LowerCase(S);
end;
{$ELSE}
{Fast lowercase}
var
  p: TbtPChar;
begin
  Result := S;
  if Length(Result) > 0 then
  begin
    { the cast below does not make the text unique: S's other references would change too }
    UniqueString(Result);
    p := TbtPChar(Result);
    while p^ <> #0 do
    begin
      {$if declared(CharInSet)}
      if CharInSet(p^,   [#65..#90]) then
      {$else}
      if (         p^ in [#65..#90]) then
      {$ifend}
        p^ := TbtChar(Ord(p^) + 32);
      Inc(p);
    end;
  end;
end;
{$IFEND}
//-------------------------------------------------------------------

type
  TRTab = record
    name: TbtString;
    c: TPSPasToken;
  end;


const
  KEYWORD_COUNT = 65;  //*NVDS
  LookupTable: array[0..KEYWORD_COUNT - 1] of TRTab = (
      (name: 'AND'; c: CSTII_and),
      (name: 'ARRAY'; c: CSTII_array),
      (name: 'AS'; c: CSTII_as),
      (name: 'BEGIN'; c: CSTII_begin),
      (name: 'CASE'; c: CSTII_case),
      (name: 'CHR'; c: CSTII_chr),
      (name: 'CLASS'; c: CSTII_class),
      (name: 'CONST'; c: CSTII_const),
      (name: 'CONSTRUCTOR'; c: CSTII_constructor),
      (name: 'DESTRUCTOR'; c: CSTII_destructor),
      (name: 'DIV'; c: CSTII_div),
      (name: 'DO'; c: CSTII_do),
      (name: 'DOWNTO'; c: CSTII_downto),
      (name: 'ELSE'; c: CSTII_else),
      (name: 'END'; c: CSTII_end),
      (name: 'EXCEPT'; c: CSTII_except),
      (name: 'EXIT'; c: CSTII_exit),
      (name: 'EXPORT'; c: CSTII_Export),
      (name: 'EXTERNAL'; c: CSTII_External),
      (Name: 'FINALIZATION'; c : CSTII_finalization),//* Nvds
      (name: 'FINALLY'; c: CSTII_finally),
      (name: 'FOR'; c: CSTII_for),
      (name: 'FORWARD'; c: CSTII_Forward),
      (name: 'FUNCTION'; c: CSTII_function),
      (name: 'GOTO'; c: CSTII_Goto),
      (name: 'IF'; c: CSTII_if),
      (name: 'IMPLEMENTATION'; c: CSTII_Implementation),
      (name: 'IN'; c: CSTII_in),
      (name: 'INHERITED'; c: CSTII_inherited),
      (Name: 'INITIALIZATION'; c: CSTII_initialization), //* Nvds
      (name: 'INTERFACE'; c: CSTII_Interface),
      (name: 'IS'; c: CSTII_is),
      (name: 'LABEL'; c: CSTII_Label),
      (name: 'MOD'; c: CSTII_mod),
      (name: 'NIL'; c: CSTII_nil),
      (name: 'NOT'; c: CSTII_not),
      (name: 'OF'; c: CSTII_of),
      (name: 'OR'; c: CSTII_or),
      (name: 'ORD'; c: CSTII_ord),
      (name: 'OUT'; c: CSTII_Out),
      (name: 'OVERRIDE'; c: CSTII_override),
      //(name: 'DEFAULT'; c: CSTII_default), //Birb (if added, don't forget to increase KEYWORD_COUNT)
      (name: 'PRIVATE'; c: CSTII_private),
      (name: 'PROCEDURE'; c: CSTII_procedure),
      (name: 'PROGRAM'; c: CSTII_program),
      (name: 'PROPERTY'; c: CSTII_property),
      (name: 'PROTECTED'; c: CSTII_protected),
      (name: 'PUBLIC'; c: CSTII_public),
      (name: 'PUBLISHED'; c: CSTII_published),
      (name: 'RECORD'; c: CSTII_record),
      (name: 'REPEAT'; c: CSTII_repeat),
      (name: 'SET'; c: CSTII_set),
      (name: 'SHL'; c: CSTII_shl),
      (name: 'SHR'; c: CSTII_shr),
      (name: 'THEN'; c: CSTII_then),
      (name: 'TO'; c: CSTII_to),
      (name: 'TRY'; c: CSTII_try),
      (name: 'TYPE'; c: CSTII_type),
      (name: 'UNIT'; c: CSTII_Unit),
      (name: 'UNTIL'; c: CSTII_until),
      (name: 'USES'; c: CSTII_uses),
      (name: 'VAR'; c: CSTII_var),
      (name: 'VIRTUAL'; c: CSTII_virtual),
      (name: 'WHILE'; c: CSTII_while),
      (name: 'WITH'; c: CSTII_with),
      (name: 'XOR'; c: CSTII_xor));

function TPSPascalParser.GetCol: Cardinal;
begin
  Result := FRealPosition - FTokenLineStart + 1;
end;

procedure TPSPascalParser.StateSave(out AState: TPSPascalParserStateData; ALevel: TPSPascalParserStateLevel);
begin
  AState.FLevel := ALevel;
  //
  // pslMini
  AState.FRealPosition := FRealPosition;
  AState.FTokenLength := FTokenLength;
  AState.FScopedEnums := FScopedEnums;
  AState.FMinEnumSize := FMinEnumSize;
  if ALevel > pslMini then begin
    //
    // pslFull
    AState.FLastEnterPos := FLastEnterPos;
    AState.FRow := FRow;
    AState.FTokenId := FTokenId;
    AState.FToken := FToken;
    AState.FOriginalToken := FOriginalToken;
    AState.FTokenRow := FTokenRow;
    AState.FTokenLineStart := FTokenLineStart;
  end;
end;

procedure TPSPascalParser.StateRestore(var AState: TPSPascalParserStateData);
begin
  //
  // pslMini
  FRealPosition := AState.FRealPosition;
  FTokenLength := AState.FTokenLength;
  FScopedEnums := AState.FScopedEnums;
  FMinEnumSize := AState.FMinEnumSize;
  if AState.FLevel > pslMini then
  begin
    //
    // pslFull
    FLastEnterPos := AState.FLastEnterPos;
    FRow := AState.FRow;
    FTokenId := AState.FTokenId;
    FToken := AState.FToken;
    FOriginalToken := AState.FOriginalToken;
    FTokenRow := AState.FTokenRow;
    FTokenLineStart := AState.FTokenLineStart;
  end;
end;
procedure TPSPascalParser.Next;
var
  Err: TPSParserErrorKind;
  FLastUpToken: TbtString;
  function CheckReserved(Const S: TbtString; var CurrTokenId: TPSPasToken): Boolean;
  var
    L, H, I: LongInt;
    J: SmallInt;
    SName: ShortString;
  begin
    L := 0;
    J := Length(S);
    H := KEYWORD_COUNT-1;
    while L <= H do
    begin
      I := (L + H) shr 1;
      SName := LookupTable[i].Name;
      if J = Length(SName) then
      begin
        if S = SName then
        begin
          Result := True;
          CurrTokenId := LookupTable[I].c;
          Exit;
        end;
        if S > SName then
          L := I + 1
        else
          H := I - 1;
      end else
        if S > SName then
          L := I + 1
        else
          H := I - 1;
    end;
    Result := False;
  end;
  //-------------------------------------------------------------------

  function _GetToken(CurrTokenPos, CurrTokenLen: Cardinal): TbtString;
  var
    s: tbtString;
  begin
    SetLength(s, CurrTokenLen);
    Move(FText[CurrTokenPos], S[1], CurrtokenLen*SizeOf( TbtChar ));
    Result := s;
  end;

  function ParseToken(var CurrTokenPos, CurrTokenLen: Cardinal; var CurrTokenId: TPSPasToken): TPSParserErrorKind;
  {Parse the token}
  var
    ct, ci: Cardinal;
    hs: Boolean;

    {$if SizeOf(TbtChar) <> 2}
    p: {$IFDEF DELPHI4UP}PAnsiChar{$ELSE}PChar{$ENDIF};
    {$IFEND}
    lOpenRow, lOpenLineStart: Cardinal;
  begin
    Result := iNoError;
    ct := CurrTokenPos;
    case FText[ct] of
      #0:
        begin
          CurrTokenId := CSTI_EOF;
          CurrTokenLen := 0;
        end;
      'A'..'Z', 'a'..'z', '_':
        begin
          ci := ct + 1;
          while {$if declared(CharInSet)}
                CharInSet(FText[ci],   ['_', '0'..'9', 'a'..'z', 'A'..'Z'])
                {$else}
                (         FText[ci] in ['_', '0'..'9', 'a'..'z', 'A'..'Z'])
                {$ifend}
          do begin
            Inc(ci);
          end;
          CurrTokenLen := ci - ct;

          FLastUpToken := _GetToken(CurrTokenPos, CurrtokenLen);
          {$if SizeOf(TbtChar) = 2}
          FLastUpToken := {Fast}UpperCase(FLastUpToken);
          {$ELSE}
          p := TbtPChar(FLastUpToken);
          while p^<>#0 do
          begin
            {$if declared(CharInSet)}
            if CharInSet(p^,   [#97..#122]) then
            {$else}
            if (         p^ in [#97..#122]) then
            {$ifend}
            p^ := TbtChar(Ord(p^) - 32);
            inc(p);
          end;
          {$IFEND}
          if not CheckReserved(FLastUpToken, CurrTokenId) then
          begin
            CurrTokenId := CSTI_Identifier;
          end;
        end;
      '$':
        begin
          ci := ct + 1;

        while {$if declared(CharInSet)}
              CharInSet(FText[ci],   ['0'..'9', 'a'..'f', 'A'..'F'])
              {$else}
              (         FText[ci] in ['0'..'9', 'a'..'f', 'A'..'F'])
              {$ifend}
        do
          Inc(ci);

          CurrTokenId := CSTI_HexInt;
          CurrTokenLen := ci - ct;
        end;

      '0'..'9':
        begin
          hs := False;
          ci := ct;
        while {$if declared(CharInSet)}
              CharInSet(FText[ci],   ['0'..'9'])
              {$else}
              (         FText[ci] in ['0'..'9'])
              {$ifend}
        do begin
            Inc(ci);
            if (FText[ci] = '.') and (not hs) then
            begin
              if FText[ci+1] = '.' then break;
              hs := True;
              Inc(ci);
            end;
          end;

        if {$if declared(CharInSet)}
           CharInSet(FText[ci],   ['E','e'])
           {$else}
           (         FText[ci] in ['E','e'])
           {$ifend}
           //
           and
           //
           (
             {$if declared(CharInSet)}
             CharInSet(FText[ci+1],  ['0'..'9'])
             {$else}
             (         FText[ci+1] in ['0'..'9'])
             {$ifend}
             //
             or
             //
             (
               {$if declared(CharInSet)}
               CharInSet(FText[ci+1],   ['+','-'])
               {$else}
               (         FText[ci+1] in ['+','-'])
               {$ifend}
               //
               and
               //
               {$if declared(CharInSet)}
               CharInSet(FText[ci+2],   ['0'..'9'])
               {$else}
               (         FText[ci+2] in ['0'..'9'])
               {$ifend}
             )
           ) then
          begin
            hs := True;
            Inc(ci);
            if {$if declared(CharInSet)}
               CharInSet(FText[ci],   ['+','-'])
               {$else}
               (         FText[ci] in ['+','-'])
               {$ifend}
            then
              Inc(ci);
            repeat
              Inc(ci);
            until (not
              {$if declared(CharInSet)}
              CharInSet(FText[ci],   ['0'..'9'])
              {$else}
              (         FText[ci] in ['0'..'9'])
              {$ifend}
            );
          end;

          if hs
            then CurrTokenId := CSTI_Real
          else CurrTokenId := CSTI_Integer;

          CurrTokenLen := ci - ct;
        end;


      #39:
        begin
          ci := ct + 1;
          while true do
          begin
            if (FText[ci] = #0) or (FText[ci] = #13) or (FText[ci] = #10) then Break;
            if (FText[ci] = #39) then
            begin
              if FText[ci+1] = #39 then
                Inc(ci)
              else
                Break;
            end;
            Inc(ci);
          end;
          if FText[ci] = #39 then
            CurrTokenId := CSTI_String
          else
          begin
            CurrTokenId := CSTI_String;
            Result := iStringError;
          end;
          CurrTokenLen := ci - ct + 1;
        end;
      '#':
        begin
          ci := ct + 1;
          if FText[ci] = '$' then
          begin
            inc(ci);
            while  {$if declared(CharInSet)}
                   CharInSet(FText[ci],   ['A'..'F', 'a'..'f', '0'..'9'])
                   {$else}
                   (         FText[ci] in ['A'..'F', 'a'..'f', '0'..'9'])
                   {$ifend}
            do begin
              Inc(ci);
            end;
            if ci = ct + 2 then
              result := iCharError;
            CurrTokenId := CSTI_Char;
            CurrTokenLen := ci - ct;
          end else
          begin
            while  {$if declared(CharInSet)}
                   CharInSet(FText[ci],   ['0'..'9'])
                   {$else}
                   (         FText[ci] in ['0'..'9'])
                   {$ifend}
            do begin
              Inc(ci);
            end;
            if (ci = ct + 1) or
               {$if declared(CharInSet)}
               CharInSet(FText[ci],   ['A'..'Z', 'a'..'z', '_'])
               {$else}
               (         FText[ci] in ['A'..'Z', 'a'..'z', '_'])
               {$ifend} then
              Result := iCharError;
            CurrTokenId := CSTI_Char;
            CurrTokenLen := ci - ct;
          end;
        end;
      '=':
        begin
          CurrTokenId := CSTI_Equal;
          CurrTokenLen := 1;
        end;
      '>':
        begin
          if FText[ct + 1] = '=' then begin
            CurrTokenid := CSTI_GreaterEqual;
            CurrTokenLen := 2;
          end else begin
            CurrTokenid := CSTI_Greater;
            CurrTokenLen := 1;
          end;
        end;
      '<':
        begin
          if FText[ct + 1] = '=' then begin
            CurrTokenId := CSTI_LessEqual;
            CurrTokenLen := 2;
          end else
            if FText[ct + 1] = '>' then begin
              CurrTokenId := CSTI_NotEqual;
              CurrTokenLen := 2;
            end else begin
              CurrTokenId := CSTI_Less;
              CurrTokenLen := 1;
            end;
        end;
      ')': begin
          CurrTokenId := CSTI_CloseRound;
          CurrTokenLen := 1;
        end;
      '(':
        begin
          if FText[ct + 1] = '*' then
          begin
            lOpenRow := FRow;
            lOpenLineStart := FLastEnterPos;
            { past the opener: its '*' does not close it as '(*)' }
            ci := ct + 2;
            while (FText[ci] <> #0) do begin
              if (FText[ci] = '*') and (FText[ci + 1] = ')') then
                Break;
              if FText[ci] = #13 then begin
                inc(FRow);
                if FText[ci+1] = #10 then
                  inc(ci);
                FLastEnterPos := ci +1;
              end else if FText[ci] = #10 then begin
                inc(FRow);
                FLastEnterPos := ci +1;
              end;
              Inc(ci);
            end;
            if (FText[ci] = #0) then begin
              CurrTokenId := CSTIINT_Comment;
              Result := iCommentError;
              { reported where the comment opens }
              FRow := lOpenRow;
              FLastEnterPos := lOpenLineStart;
            end else begin
              CurrTokenId := CSTIINT_Comment;
              Inc(ci, 2);
            end;
            CurrTokenLen := ci - ct;
          end else begin
            CurrTokenId := CSTI_OpenRound;
            CurrTokenLen := 1;
          end;
        end;
      '[':
        begin
          CurrTokenId := CSTI_OpenBlock;
          CurrTokenLen := 1;
        end;
      ']':
        begin
          CurrTokenId := CSTI_CloseBlock;
          CurrTokenLen := 1;
        end;
      ',':
        begin
          CurrTokenId := CSTI_Comma;
          CurrTokenLen := 1;
        end;
      '.':
        begin
          if FText[ct + 1] = '.' then begin
            CurrTokenLen := 2;
            CurrTokenId := CSTI_TwoDots;
          end else begin
            CurrTokenId := CSTI_Period;
            CurrTokenLen := 1;
          end;
        end;
      '@':
        begin
          CurrTokenId := CSTI_AddressOf;
          CurrTokenLen := 1;
        end;
      '^':
        begin
          CurrTokenId := CSTI_Dereference;
          CurrTokenLen := 1;
        end;
      ';':
        begin
          CurrTokenId := CSTI_Semicolon;
          CurrTokenLen := 1;
        end;
      ':':
        begin
          if FText[ct + 1] = '=' then begin
            CurrTokenId := CSTI_Assignment;
            CurrTokenLen := 2;
          end else begin
            CurrTokenId := CSTI_Colon;
            CurrTokenLen := 1;
          end;
        end;
      '+':
        begin
          CurrTokenId := CSTI_Plus;
          CurrTokenLen := 1;
        end;
      '-':
        begin
          CurrTokenId := CSTI_Minus;
          CurrTokenLen := 1;
        end;
      '*':
        begin
          CurrTokenId := CSTI_Multiply;
          CurrTokenLen := 1;
        end;
      '/':
        begin
          if FText[ct + 1] = '/' then
          begin
            ci := ct + 1;
            while (FText[ci] <> #0) and (FText[ci] <> #13) and
              (FText[ci] <> #10) do begin
              Inc(ci);
            end;
            CurrTokenId := CSTIINT_Comment;
            CurrTokenLen := ci - ct;
          end else
          begin
            CurrTokenId := CSTI_Divide;
            CurrTokenLen := 1;
          end;
        end;
      #32, #9, #13, #10:
        begin
          ci := ct;
          while
            {$if declared(CharInSet)}
            CharInSet(FText[ci],   [#32, #9, #13, #10])
            {$else}
            (         FText[ci] in [#32, #9, #13, #10])
            {$ifend} do
          begin
            if FText[ci] = #13 then
            begin
              inc(FRow);
              if FText[ci+1] = #10 then
                inc(ci);
              FLastEnterPos := ci +1;
            end else if FText[ci] = #10 then
            begin
              inc(FRow);
              FLastEnterPos := ci +1;
            end;
            Inc(ci);
          end;
          CurrTokenId := CSTIINT_WhiteSpace;
          CurrTokenLen := ci - ct;
        end;
      '{':
        begin
          lOpenRow := FRow;
          lOpenLineStart := FLastEnterPos;
          ci := ct + 1;
          while (FText[ci] <> #0) and (FText[ci] <> '}') do begin
            if FText[ci] = #13 then
            begin
              inc(FRow);
              if FText[ci+1] = #10 then
                inc(ci);
              FLastEnterPos := ci + 1;
            end else if FText[ci] = #10 then
            begin
              inc(FRow);
              FLastEnterPos := ci + 1;
            end;
            Inc(ci);
          end;
          if (FText[ci] = #0) then
          begin
            CurrTokenId := CSTIINT_Comment;
            Result := iCommentError;
            { reported where the comment opens }
            FRow := lOpenRow;
            FLastEnterPos := lOpenLineStart;
          end else
            CurrTokenId := CSTIINT_Comment;
          CurrTokenLen := ci - ct + 1;
        end;
    else
      begin
        Result := iSyntaxError;
        CurrTokenId := CSTIINT_Comment;
        CurrTokenLen := 1;
      end;
    end;
  end;
  //-------------------------------------------------------------------
begin
  if FText = nil then
  begin
    FTokenLength := 0;
    FRealPosition := 0;
    FTokenId := CSTI_EOF;
    Exit;
  end;
  repeat
    FRealPosition := FRealPosition + Cardinal(FTokenLength);
    { a token's place is where it starts: its scan counts the line breaks
      inside it }
    FTokenRow := FRow;
    FTokenLineStart := FLastEnterPos;
    Err := ParseToken(FRealPosition, Cardinal(FTokenLength), FTokenID);
    if Err <> iNoError then
    begin
      FTokenLength := 0;
      FTokenId := CSTI_EOF;
      FToken := '';
      FOriginalToken := '';
      if @FParserError <> nil then FParserError(Self, Err);
      exit;
    end;

    case FTokenID of
      CSTIINT_Comment:
        begin
          if (FTokenLength > 3) and (FText[CurrTokenPos] = '{') and (FText[CurrTokenPos + 1] = '$') then
            ReadDirective;
          if not FEnableComments then Continue else
          begin
            SetLength(FOriginalToken, FTokenLength);
            Move(FText[CurrTokenPos], FOriginalToken[1], FTokenLength*SizeOf( TbtChar ));
            FToken := FOriginalToken;
          end;
        end;
      CSTIINT_WhiteSpace: if not FEnableWhitespaces then Continue else
        begin
          SetLength(FOriginalToken, FTokenLength);
          Move(FText[CurrTokenPos], FOriginalToken[1], FTokenLength*SizeOf( TbtChar ));
          FToken := FOriginalToken;
        end;
      CSTI_Integer, CSTI_Real, CSTI_String, CSTI_Char, CSTI_HexInt:
        begin
          SetLength(FOriginalToken, FTokenLength);
          Move(FText[CurrTokenPos], FOriginalToken[1], FTokenLength*SizeOf( TbtChar ));
          FToken := FOriginalToken;
        end;
      CSTI_Identifier:
        begin
          SetLength(FOriginalToken, FTokenLength);
          Move(FText[CurrTokenPos], FOriginalToken[1], FTokenLength*SizeOf( TbtChar ));
          FToken := FLastUpToken;
        end;
    else
      begin

        if FTokenID >= CSTII_and then begin // NEW: allow variant/interface call like: vOutlook.Class or vOutlook.Type
          SetLength(FOriginalToken, FTokenLength);
          Move(FText[CurrTokenPos], FOriginalToken[1], FTokenLength*SizeOf( TbtChar ));
        end else begin
          FOriginalToken := '';
        FToken := '';
        end;
      end;
    end;
    Break;
  until False;
end;

procedure TPSPascalParser.ReadDirective;
var
  s: TbtString;
begin
  s := FastUpperCase(Copy(FData, CurrTokenPos + 3, FTokenLength - 3));
  if (s = 'SCOPEDENUMS ON') or (s = 'SCOPEDENUMS OFF') then
    FScopedEnums := s = 'SCOPEDENUMS ON'
  else if (s = 'Z1') or (s = 'MINENUMSIZE 1') then
    FMinEnumSize := 1
  else if (s = 'Z2') or (s = 'MINENUMSIZE 2') then
    FMinEnumSize := 2
  else if (s = 'Z4') or (s = 'MINENUMSIZE 4') then
    FMinEnumSize := 4;
end;

procedure TPSPascalParser.SetText(const Data: TbtString);
begin
  FData := Data;
  FScopedEnums := False;
  FMinEnumSize := 1;
  FText := Pointer(FData);
  FTokenLength := 0;
  FRealPosition := 0;
  FTokenId := CSTI_EOF;
  FLastEnterPos := 0;
  FRow := 1;
  FTokenRow := 1;
  FTokenLineStart := 0;
  Next;
end;

function TPSList.IndexOf(P: Pointer): Longint;
var
  i: Integer;
begin
  if FCount > 0 then
  begin
    for i := FCount -1 downto 0 do
    begin
      if FData[i] = p then
      begin
        result := i;
        exit;
      end;
    end;
  end;
  result := -1;
end;

{ TPSUnitList }

function TPSUnitList.Add: TPSUnit;
begin
  result := TPSUnit.Create(Self);

  fList.Add(result);
end;

constructor TPSUnitList.Create;
begin
  inherited Create;
  fList := TPSList.Create;
end;

destructor TPSUnitList.Destroy;
var
  Dummy: Integer;
begin
  for Dummy:=0 to fList.Count-1 do
    TObject(fList[Dummy]).Free;

  FreeAndNil(fList);
  
  inherited;
end;

function TPSUnitList.GetUnit(UnitName: TbtString): TPSUnit;
var
  Dummy: Integer;
begin
  UnitName:=FastUpperCase(UnitName);
  for Dummy:=0 to fList.Count-1 do
  begin
    if TPSUnit(fList[Dummy]).UnitName=UnitName then
    begin
      result:=TPSUnit(fList[Dummy]);
      exit;
    end;
  end;

  result:=Add;

  result.UnitName:=UnitName;
end;

{ TPSUnit }

procedure TPSUnit.AddUses(const pUnitName: TbtString);
var
  UsesUnit: TPSUnit;
begin
  UsesUnit:=fList.GetUnit(pUnitName);
  fUnits.Add(UsesUnit);
end;

constructor TPSUnit.Create(List: TPSUnitList);
begin
  inherited Create;
  fUnits := TPSList.Create;
  fList := List;
end;

destructor TPSUnit.Destroy;
begin
  FreeAndNIl(fUnits);
  inherited;
end;

{ Whether aUnit is aUnitName or uses it, directly or not, searching each unit
  once: searched route by route, units that share the units they use would
  take twice as long with each level of sharing }
function _UnitReaches(aUnit: TPSUnit; const aUnitName: TbtString; aVisited: TPSList): Boolean;
var
  lIdx: Integer;
  lUsed: TPSUnit;
begin
  Result := aUnit.fUnitName = aUnitName;
  if Result then
    exit;
  aVisited.Add(aUnit);
  for lIdx := 0 to aUnit.fUnits.Count - 1 do
  begin
    lUsed := TPSUnit(aUnit.fUnits[lIdx]);
    if (aVisited.IndexOf(lUsed) < 0) and _UnitReaches(lUsed, aUnitName, aVisited) then
    begin
      Result := True;
      exit;
    end;
  end;
end;

function TPSUnit.HasUses(pUnitName: TbtString): Boolean;
var
  lVisited: TPSList;
begin
  pUnitName:=FastUpperCase(pUnitName);

  if fUnitName=pUnitName then
  begin
    result:=true;
    exit;
  end;

  result:=false;
  if fUnits.Count = 0 then
    exit;

  lVisited := TPSList.Create;
  try
    result := _UnitReaches(Self, pUnitName, lVisited);
  finally
    lVisited.Free;
  end;
end;

function TPSUnit.UsesIndex(const pUnitName: TbtString): Longint;
var
  lName : TbtString;
  lIdx  : Longint;
begin
  lName := FastUpperCase(pUnitName);
  for lIdx := Pred(fUnits.Count) downto 0 do
    if TPSUnit(fUnits[lIdx]).fUnitName = lName then begin
      Result := lIdx;
      Exit;
    end;
  Result := -1;
end;

procedure TPSUnit.SetUnitName(const Value: TbtString);
begin
  fUnitName := FastUpperCase(Value);
end;

{$IF CompilerVersion < 23}
{$IFOPT R+}
  {$DEFINE RANGECHECK_REENABLE}
  {$RANGECHECKS OFF} // {$R-}
{$ENDIF}
{ Val reads an Int64 before XE2, so plain digits are read here; what else it takes, a hex number, it reads as ever }
function ValUInt64( const s: string; var v: UInt64 ): Integer;
var
  i, d: Integer;
begin
  if ( s = '' ) or ( s[ 1 ] < '0' ) or ( s[ 1 ] > '9' ) then
  begin
    Val( s, v, Result );
    Exit;
  end;
  v := 0;
  for i := 1 to Length( s ) do
  begin
    Result := i;
    if ( s[ i ] < '0' ) or ( s[ i ] > '9' ) then
      Exit;
    d := Ord( s[ i ] ) - Ord( '0' );
    if v > ( High( UInt64 ) - UInt64( d ) ) div 10 then
      Exit;
    v := v * 10 + UInt64( d );
  end;
  Result := 0;
end;

function StrToUInt64( const s: string ): UInt64;
const
  SInvalidUInt64 = '''%s'' is not a valid UInt64 value';
begin
  if ValUInt64( S, result ) <> 0 then
    Raise Exception.Create( Format( SInvalidUInt64, [ S ] ) );
end;

function StrToUInt64Def( const s: string; Default : UInt64 ): UInt64;
begin
  if ValUInt64( S, result ) <> 0 then
    result := Default;
end;

function UIntToStr( UInt : UInt64 ): string;
begin
  result := VarToStr( UInt );
end;
{$IFDEF RANGECHECK_REENABLE}
  {$RANGECHECKS ON} // {$R+}
  {$UNDEF RANGECHECK_REENABLE}
{$ENDIF}  
{$IFEND}

function IsIntType(b: TPSBaseType): Boolean;
begin
  case b of
    btU8, btS8, btU16, btS16, btU32, btS32{$IFNDEF PS_NOINT64}, btS64{$ENDIF}{$IFNDEF PS_NOUINT64}, btU64{$ENDIF}: Result := True;
  else
    Result := False;
  end;
end;

function IsCharType(b: TPSBaseType): Boolean;
begin
  case b of
    btChar, btPChar, btAnsiChar, btPAnsiChar{$IFNDEF PS_NOWIDESTRING}, btWideChar, btPWideChar{$ENDIF}: Result := True;
  else
    Result := False;
  end;
end;

function IsStringType(b: TPSBaseType): Boolean;
begin
  case b of
    btString, btAnsiString{$IFNDEF PS_NOWIDESTRING}, btWideString, btUnicodeString{$ENDIF}: Result := True;
  else
    Result := False;
  end;
end;

function IsStringOrCharType(b: TPSBaseType): Boolean;
begin
  Result := IsStringType(b) or IsCharType(b);
end;

function IsRealType(b: TPSBaseType): Boolean;
begin
  case b of
    btSingle, btDouble, btCurrency, btExtended: Result := True;
  else
    Result := False;
  end;
end;

function IsIntRealType(b: TPSBaseType): Boolean;
begin
  case b of
    btSingle, btDouble, btCurrency, btExtended, btU8, btS8, btU16, btS16, btU32, btS32{$IFNDEF PS_NOINT64}, btS64{$ENDIF}{$IFNDEF PS_NOUINT64}, btU64{$ENDIF}:
      Result := True;
  else
    Result := False;
  end;

end;

{$IFDEF PS_HAVEFORMATSETTINGS}
initialization
  {$IF defined(FPC)}
  DotFormatSettings := DefaultFormatSettings;
  {$ELSEIF defined(DELPHIXEUP)}
  DotFormatSettings := FormatSettings;
  {$ELSE}
  { no FormatSettings yet: what matters is set below, and US English has it anyway }
  GetLocaleFormatSettings(1033, DotFormatSettings);
  {$IFEND}
  { Always use a dot, like Str and Val do }
  DotFormatSettings.DecimalSeparator := '.';
  { FPC's FloatToStr and CurrToStr use ThousandSeparator to decide whether to remove
    a minus sign. #0 never occurs in their output, so then it has no effect, like with Str. }
  DotFormatSettings.ThousandSeparator := #0;
{$ENDIF}
end.
