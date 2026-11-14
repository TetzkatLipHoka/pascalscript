unit IFPSText;

{ IFPSLib's model as text and back: the disassembler, and the assembler that takes its text back to the same
  bytes. The syntax is IFPSTools.NET's (IFPSAsmLib, (c) 2022 zc, MIT license), with what this fork's bytecode
  has beyond it; README.md describes both. The text written is ASCII, string constants escape the rest; text read
  may hold UTF-8 in string constants. }

{$IFDEF FPC}{$MODE DELPHI}{$ENDIF}
{$R-}{$Q-}

interface

uses
  SysUtils, IFPSLib;

type
  EIFPSAsmError = class(EIFPSError);

function IFPSDisassemble(S: TIFPSScript): AnsiString;
{ raises EIFPSAsmError, naming the line }
function IFPSAssemble(const Text: AnsiString): TIFPSScript;

implementation

uses
  uPSUtils, IFPSFloat;

type
  TWords = array of Word;
  TStrs = array of AnsiString;
  TInts = array of Integer;

const
  CRLF = #13#10;
  NotInLabel = [#0..' ', '"', '(', ')', ',', ';', '[', ']', '=', #127..#255];

  PrimNames: array[0..33] of AnsiString = ('', 'U8', 'S8', 'U16', 'S16', 'U32', 'S32', 'Single', 'Double',
    'Extended', 'String', '', '', 'Pointer', 'PChar', '', 'Variant', 'S64', 'Char', 'WideString', 'WideChar', '', '',
    '', 'Currency', '', '', '', 'UnicodeString', 'U64', 'PWideChar', 'AnsiChar', 'AnsiString', 'PAnsiChar');

  CCNames: array[0..3] of AnsiString = ('__fastcall', '__pascal', '__cdecl', '__stdcall');
  ModeNames: array[0..2] of AnsiString = ('__in', '__out', '__const');
  ModeChars: array[0..2] of AnsiChar = ('@', '!', '#');

type
  TOpName = record
    Name: AnsiString;
    Code, Sub: Byte;
  end;

const
  OpNames: array[0..50] of TOpName = (
    (Name: 'assign'; Code: CM_A; Sub: 0),
    (Name: 'add'; Code: CM_CA; Sub: 0), (Name: 'sub'; Code: CM_CA; Sub: 1), (Name: 'mul'; Code: CM_CA; Sub: 2),
    (Name: 'div'; Code: CM_CA; Sub: 3), (Name: 'mod'; Code: CM_CA; Sub: 4), (Name: 'shl'; Code: CM_CA; Sub: 5),
    (Name: 'shr'; Code: CM_CA; Sub: 6), (Name: 'and'; Code: CM_CA; Sub: 7), (Name: 'or'; Code: CM_CA; Sub: 8),
    (Name: 'xor'; Code: CM_CA; Sub: 9), (Name: 'as'; Code: CM_CA; Sub: 10), (Name: 'idiv'; Code: CM_CA; Sub: 11),
    (Name: 'push'; Code: CM_P; Sub: 0), (Name: 'pushvar'; Code: CM_PV; Sub: 0), (Name: 'pop'; Code: CM_PO; Sub: 0),
    (Name: 'call'; Code: Cm_C; Sub: 0), (Name: 'jump'; Code: Cm_G; Sub: 0), (Name: 'jnz'; Code: Cm_CG; Sub: 0),
    (Name: 'jz'; Code: Cm_CNG; Sub: 0), (Name: 'ret'; Code: Cm_R; Sub: 0),
    (Name: 'setstacktype'; Code: Cm_ST; Sub: 0), (Name: 'pushtype'; Code: Cm_Pt; Sub: 0),
    (Name: 'ge'; Code: CM_CO; Sub: 0), (Name: 'le'; Code: CM_CO; Sub: 1), (Name: 'gt'; Code: CM_CO; Sub: 2),
    (Name: 'lt'; Code: CM_CO; Sub: 3), (Name: 'ne'; Code: CM_CO; Sub: 4), (Name: 'eq'; Code: CM_CO; Sub: 5),
    (Name: 'in'; Code: CM_CO; Sub: 6), (Name: 'is'; Code: CM_CO; Sub: 7),
    (Name: 'callvar'; Code: Cm_cv; Sub: 0), (Name: 'setptr'; Code: cm_sp; Sub: 0), (Name: 'setz'; Code: cm_bn; Sub: 0),
    (Name: 'neg'; Code: cm_vm; Sub: 0), (Name: 'sfnz'; Code: cm_sf; Sub: 0), (Name: 'sfz'; Code: cm_sf; Sub: 1),
    (Name: 'jf'; Code: cm_fg; Sub: 0), (Name: 'starteh'; Code: cm_puexh; Sub: 0),
    (Name: 'endtry'; Code: cm_poexh; Sub: 0), (Name: 'endfinally'; Code: cm_poexh; Sub: 1),
    (Name: 'endcatch'; Code: cm_poexh; Sub: 2), (Name: 'endcf'; Code: cm_poexh; Sub: 3),
    (Name: 'leavetry'; Code: cm_poexh; Sub: 4),
    (Name: 'not'; Code: cm_in; Sub: 0), (Name: 'cpval'; Code: cm_spc; Sub: 0), (Name: 'inc'; Code: cm_inc; Sub: 0),
    (Name: 'dec'; Code: cm_dec; Sub: 0), (Name: 'popjump'; Code: Cm_PG; Sub: 0),
    (Name: 'poppopjump'; Code: Cm_P2G; Sub: 0), (Name: 'nop'; Code: cm_nop; Sub: 0));

  { external declarations }
  dkInternal = 0;
  dkDll = 1;
  dkClass = 2;
  dkCom = 3;
  dkCast = 4;
  dkSetNil = 5;
  dkRaw = 6;
  dkNone = 7;

type
  TDecl = record
    Kind: Integer;
    Name1, Name2: TWords;     { the DLL and the procedure; the class and the function }
    Prop: Boolean;            { a class: a property's setter, '@' after the function }
    CC, Delay, Altered, Res: Byte;
    VTable: Cardinal;
    Params: TIFPSBytes;       { 0 in, 1 var or out, 2 const }
  end;

{ small helpers }

function HasSub(Code: Byte): Boolean;
begin
  Result := (Code = CM_CA) or (Code = CM_CO) or (Code = cm_sf) or (Code = cm_poexh);
end;

function OpName(Code, Sub: Byte): AnsiString;
var
  i: Integer;
begin
  for i := 0 to High(OpNames) do
    if (OpNames[i].Code = Code) and (not HasSub(Code) or (OpNames[i].Sub = Sub)) then
    begin
      Result := OpNames[i].Name;
      Exit;
    end;
  Result := '?';
end;

function IntStr(V: Int64): AnsiString;
begin
  Result := AnsiString(IntToStr(V));
end;

function HexLow(V: Cardinal): AnsiString;
begin
  Result := AnsiString(LowerCase(IntToHex(V, 1)));
end;

function UpperA(const S: AnsiString): AnsiString;
var
  i: Integer;
begin
  Result := S;
  for i := 1 to Length(Result) do
    if Result[i] in ['a'..'z'] then
      Result[i] := AnsiChar(Ord(Result[i]) - 32);
end;

function LowerA(const S: AnsiString): AnsiString;
var
  i: Integer;
begin
  Result := S;
  for i := 1 to Length(Result) do
    if Result[i] in ['A'..'Z'] then
      Result[i] := AnsiChar(Ord(Result[i]) + 32);
end;

function TrimA(const S: AnsiString): AnsiString;
var
  a, b: Integer;
begin
  a := 1;
  b := Length(S);
  while (a <= b) and (S[a] <= ' ') do
    Inc(a);
  while (b >= a) and (S[b] <= ' ') do
    Dec(b);
  Result := Copy(S, a, b - a + 1);
end;

function IsDigits(const S: AnsiString): Boolean;
var
  i: Integer;
begin
  Result := S <> '';
  for i := 1 to Length(S) do
    if not (S[i] in ['0'..'9']) then
      Result := False;
end;

function SafeLabel(const L: AnsiString): Boolean;
var
  i: Integer;
begin
  Result := (L <> '') and not (L[1] in ['0'..'9', '-', '+']);
  for i := 1 to Length(L) do
    if L[i] in NotInLabel then
      Result := False;
end;

{ Var1, Arg2, RetVal: the names of locals and arguments }
function Reserved(const L: AnsiString): Boolean;
var
  s: AnsiString;
begin
  s := LowerA(L);
  Result := (s = 'retval') or (s = 'null') or
    (((Copy(s, 1, 3) = 'var') or (Copy(s, 1, 3) = 'arg')) and IsDigits(Copy(s, 4, MaxInt)));
end;

function ToWords(const B: TIFPSBytes; CharSize: Integer): TWords;
var
  i: Integer;
begin
  Result := nil;
  SetLength(Result, Length(B) div CharSize);
  for i := 0 to High(Result) do
    if CharSize = 1 then
      Result[i] := B[i]
    else
      Result[i] := B[i * 2] or B[i * 2 + 1] shl 8;
end;

{ False when a unit does not fit a byte of an Ansi file }
function FromWords(const U: TWords; CharSize: Integer; var B: TIFPSBytes): Boolean;
var
  i: Integer;
begin
  Result := True;
  SetLength(B, Length(U) * CharSize);
  for i := 0 to High(U) do
    if CharSize = 1 then
    begin
      if U[i] > 255 then
        Result := False;
      B[i] := Byte(U[i]);
    end
    else
    begin
      B[i * 2] := Byte(U[i]);
      B[i * 2 + 1] := Byte(U[i] shr 8);
    end;
end;

function AsciiWords(const A: AnsiString): TWords;
var
  i: Integer;
begin
  Result := nil;
  SetLength(Result, Length(A));
  for i := 1 to Length(A) do
    Result[i - 1] := Ord(A[i]);
end;

{ the words as ASCII text without controls, False for others }
function WordsAscii(const U: TWords; var A: AnsiString): Boolean;
var
  i: Integer;
begin
  Result := True;
  SetLength(A, Length(U));
  for i := 0 to High(U) do
  begin
    if (U[i] < 32) or (U[i] > 126) then
      Result := False;
    A[i + 1] := AnsiChar(Byte(U[i]));
  end;
end;

function SameWords(const A, B: TWords): Boolean;
var
  i: Integer;
begin
  Result := Length(A) = Length(B);
  if Result then
    for i := 0 to High(A) do
      if A[i] <> B[i] then
      begin
        Result := False;
        Exit;
      end;
end;

procedure AddW(var U: TWords; W: Word);
begin
  SetLength(U, Length(U) + 1);
  U[High(U)] := W;
end;

procedure AddU(var U: TWords; const V: TWords);
var
  i: Integer;
begin
  for i := 0 to High(V) do
    AddW(U, V[i]);
end;

procedure AddA(var U: TWords; const A: AnsiString);
begin
  AddU(U, AsciiWords(A));
end;

function Lit(const U: TWords): AnsiString;
var
  i: Integer;
begin
  Result := '"';
  for i := 0 to High(U) do
    case U[i] of
      Ord('"'): Result := Result + '\"';
      Ord('\'): Result := Result + '\\';
      0: Result := Result + '\0';
      7: Result := Result + '\a';
      8: Result := Result + '\b';
      9: Result := Result + '\t';
      10: Result := Result + '\n';
      11: Result := Result + '\v';
      12: Result := Result + '\f';
      13: Result := Result + '\r';
      32..33, 35..91, 93..126: Result := Result + AnsiChar(Byte(U[i]));
    else
      if U[i] < 256 then
        Result := Result + '\x' + AnsiString(LowerCase(IntToHex(U[i], 2)))
      else
        Result := Result + '\u' + AnsiString(LowerCase(IntToHex(U[i], 4)));
    end;
  Result := Result + '"';
end;

function HexVal(C: AnsiChar): Integer;
begin
  case C of
    '0'..'9': Result := Ord(C) - Ord('0');
    'a'..'f': Result := Ord(C) - Ord('a') + 10;
    'A'..'F': Result := Ord(C) - Ord('A') + 10;
  else
    Result := -1;
  end;
end;

{ a whole literal "..." to its words: escapes, UTF-8 as its code points, other bytes as they are }
function ParseLit(const T: AnsiString; var U: TWords): Boolean;
var
  i, j, n, lLen, v: Integer;
  cp: Cardinal;
  c: Byte;
begin
  Result := False;
  U := nil;
  lLen := Length(T);
  if (lLen < 2) or (T[1] <> '"') or (T[lLen] <> '"') then
    Exit;
  i := 2;
  while i < lLen do
  begin
    c := Ord(T[i]);
    if c = Ord('"') then
      Exit;
    if c = Ord('\') then
    begin
      if i + 1 >= lLen then
        Exit;
      Inc(i);
      case T[i] of
        '"': AddW(U, Ord('"'));
        '\': AddW(U, Ord('\'));
        '0': AddW(U, 0);
        'a': AddW(U, 7);
        'b': AddW(U, 8);
        'f': AddW(U, 12);
        'n': AddW(U, 10);
        'r': AddW(U, 13);
        't': AddW(U, 9);
        'v': AddW(U, 11);
        'x', 'u':
          begin
            if T[i] = 'x' then
              n := 2
            else
              n := 4;
            if i + n >= lLen then
              Exit;
            v := 0;
            for j := 1 to n do
            begin
              if HexVal(T[i + j]) < 0 then
                Exit;
              v := v * 16 + HexVal(T[i + j]);
            end;
            AddW(U, v);
            Inc(i, n);
          end;
      else
        Exit;
      end;
      Inc(i);
    end
    else if c < $80 then
    begin
      AddW(U, c);
      Inc(i);
    end
    else
    begin
      { UTF-8 }
      n := 0;
      cp := 0;
      if (c >= $C2) and (c <= $DF) then begin n := 1; cp := c and $1F; end
      else if (c >= $E0) and (c <= $EF) then begin n := 2; cp := c and $0F; end
      else if (c >= $F0) and (c <= $F4) then begin n := 3; cp := c and $07; end;
      for j := 1 to n do
        if (i + j >= lLen) or (Ord(T[i + j]) and $C0 <> $80) then
          n := 0;
      if n = 0 then
      begin
        AddW(U, c);
        Inc(i);
      end
      else
      begin
        for j := 1 to n do
          cp := cp shl 6 or (Ord(T[i + j]) and $3F);
        if cp > $FFFF then
        begin
          AddW(U, $D800 + (cp - $10000) shr 10);
          AddW(U, $DC00 + (cp - $10000) and $3FF);
        end
        else
          AddW(U, cp);
        Inc(i, n + 1);
      end;
    end;
  end;
  Result := True;
end;

{ the items of a list split at its commas, not those in quotes or brackets }
function SplitTop(const S: AnsiString): TStrs;
var
  i, lDepth, lStart: Integer;
  lQuote: Boolean;

  procedure Add(aEnd: Integer);
  begin
    SetLength(Result, Length(Result) + 1);
    Result[High(Result)] := TrimA(Copy(S, lStart, aEnd - lStart));
  end;

begin
  Result := nil;
  if TrimA(S) = '' then
    Exit;
  lDepth := 0;
  lQuote := False;
  lStart := 1;
  i := 1;
  while i <= Length(S) do
  begin
    if lQuote then
    begin
      if S[i] = '\' then
        Inc(i)
      else if S[i] = '"' then
        lQuote := False;
    end
    else
      case S[i] of
        '"': lQuote := True;
        '(', '[': Inc(lDepth);
        ')', ']': Dec(lDepth);
        ',':
          if lDepth = 0 then
          begin
            Add(i);
            lStart := i + 1;
          end;
      end;
    Inc(i);
  end;
  Add(Length(S) + 1);
end;

{ a name and number dictionary }

type
  TNameMap = class
  private
    FKeys: TStrs;
    FVals: TInts;
    FCount: Integer;
    function Slot(const S: AnsiString): Integer;
  public
    function Find(const S: AnsiString): Integer;
    procedure Put(const S: AnsiString; V: Integer);
  end;

function TNameMap.Slot(const S: AnsiString): Integer;
var
  h: Cardinal;
  i: Integer;
begin
  h := 2166136261;
  for i := 1 to Length(S) do
    h := (h xor Ord(S[i])) * 16777619;
  Result := Integer(h and Cardinal(High(FKeys)));
  while (FKeys[Result] <> '') and (FKeys[Result] <> S) do
    Result := (Result + 1) and High(FKeys);
end;

function TNameMap.Find(const S: AnsiString): Integer;
var
  k: Integer;
begin
  Result := -1;
  if (S = '') or (FCount = 0) then
    Exit;
  k := Slot(S);
  if FKeys[k] <> '' then
    Result := FVals[k];
end;

procedure TNameMap.Put(const S: AnsiString; V: Integer);
var
  lKeys: TStrs;
  lVals: TInts;
  i, k: Integer;
begin
  if (FCount + 1) * 2 > Length(FKeys) then
  begin
    lKeys := FKeys;
    lVals := FVals;
    FKeys := nil;
    SetLength(FKeys, Length(lKeys) * 2 + 64);
    SetLength(FVals, Length(FKeys));
    for i := 0 to High(lKeys) do
      if lKeys[i] <> '' then
      begin
        k := Slot(lKeys[i]);
        FKeys[k] := lKeys[i];
        FVals[k] := lVals[i];
      end;
  end;
  k := Slot(S);
  if FKeys[k] = '' then
    Inc(FCount);
  FKeys[k] := S;
  FVals[k] := V;
end;

{ declarations }

function StartsA(const U: TWords; const A: AnsiString): Boolean;
var
  i: Integer;
begin
  Result := Length(U) >= Length(A);
  if Result then
    for i := 1 to Length(A) do
      if U[i - 1] <> Ord(A[i]) then
        Result := False;
end;

procedure ClearDecl(var D: TDecl);
begin
  D.Kind := dkRaw;
  D.Name1 := nil;
  D.Name2 := nil;
  D.Prop := False;
  D.CC := 0;
  D.Delay := 0;
  D.Altered := 0;
  D.Res := 0;
  D.VTable := 0;
  D.Params := nil;
end;

function EncodeDecl(const D: TDecl; Version: Cardinal): TWords;
var
  i: Integer;
begin
  Result := nil;
  case D.Kind of
    dkDll:
      begin
        AddA(Result, 'dll:');
        AddU(Result, D.Name1);
        AddW(Result, 0);
        AddU(Result, D.Name2);
        AddW(Result, 0);
        AddW(Result, D.CC);
        AddW(Result, D.Delay);
        if Version >= 23 then
          AddW(Result, D.Altered);
      end;
    dkClass:
      begin
        AddA(Result, 'class:');
        AddU(Result, D.Name1);
        AddA(Result, '|');
        AddU(Result, D.Name2);
        if D.Prop then
          AddA(Result, '@');
        AddA(Result, '|');
        AddW(Result, D.CC);
      end;
    dkCom:
      begin
        AddA(Result, 'intf:.');
        for i := 0 to 3 do
          AddW(Result, (D.VTable shr (i * 8)) and $FF);
        AddW(Result, D.CC);
      end;
    dkCast:
      begin
        AddA(Result, 'class:+');
        Exit;
      end;
    dkSetNil:
      begin
        AddA(Result, 'class:-');
        Exit;
      end;
  end;
  AddW(Result, D.Res);
  for i := 0 to High(D.Params) do
    AddW(Result, D.Params[i]);
end;

{ a declaration as its parts; dkRaw when it has none or they do not give it back }
procedure ParseDecl(const U: TWords; Version: Cardinal; var D: TDecl);
var
  p: Integer;

  function Take(var V: Byte; aMax: Byte): Boolean;
  begin
    Result := (p <= High(U)) and (U[p] <= aMax);
    if Result then
    begin
      V := U[p];
      Inc(p);
    end;
  end;

  function UpTo(aStop: Word; var V: TWords): Boolean;
  var
    k: Integer;
  begin
    k := p;
    while (k <= High(U)) and (U[k] <> aStop) do
      Inc(k);
    Result := k <= High(U);
    V := Copy(U, p, k - p);
    p := k + 1;
  end;

  function Parts: Boolean;
  var
    i: Integer;
  begin
    Result := False;
    p := 0;
    if StartsA(U, 'dll:') then
    begin
      D.Kind := dkDll;
      p := 4;
      if not UpTo(0, D.Name1) or not UpTo(0, D.Name2) or not Take(D.CC, 3) or not Take(D.Delay, 1) or
        ((Version >= 23) and not Take(D.Altered, 1)) then
        Exit;
    end
    else if StartsA(U, 'class:') then
    begin
      if Length(U) = 7 then
      begin
        Result := True;
        if U[6] = Ord('+') then
          D.Kind := dkCast
        else if U[6] = Ord('-') then
          D.Kind := dkSetNil
        else
          Result := False;
        if Result then
          Exit;
      end;
      D.Kind := dkClass;
      p := 6;
      if not UpTo(Ord('|'), D.Name1) or not UpTo(Ord('|'), D.Name2) or not Take(D.CC, 3) then
        Exit;
      D.Prop := (Length(D.Name2) > 0) and (D.Name2[High(D.Name2)] = Ord('@'));
      if D.Prop then
        SetLength(D.Name2, Length(D.Name2) - 1);
    end
    else if StartsA(U, 'intf:.') then
    begin
      D.Kind := dkCom;
      if Length(U) < 10 then
        Exit;
      D.VTable := 0;
      for i := 0 to 3 do
      begin
        if U[6 + i] > 255 then
          Exit;
        D.VTable := D.VTable or Cardinal(U[6 + i]) shl (i * 8);
      end;
      p := 10;
      if not Take(D.CC, 3) then
        Exit;
    end
    else
      D.Kind := dkInternal;
    if not Take(D.Res, 1) then
      Exit;
    SetLength(D.Params, Length(U) - p);
    for i := 0 to High(D.Params) do
    begin
      if U[p + i] > 2 then
        Exit;
      D.Params[i] := U[p + i];
    end;
    Result := True;
  end;

begin
  ClearDecl(D);
  if not Parts or not SameWords(EncodeDecl(D, Version), U) then
    D.Kind := dkRaw;
end;

{ a script function's export declaration: the result's type or -1, then @ in, ! var or out, # const and a type each }
function ParseExport(const U: TWords; aTypes: Integer; var Ret: Integer; var Modes: TIFPSBytes;
  var Args: TIFPSCards): Boolean;
var
  A, lRebuilt: AnsiString;
  Parts: TStrs;
  i, k, m, v: Integer;
begin
  Result := False;
  Modes := nil;
  Args := nil;
  if not WordsAscii(U, A) or (A = '') then
    Exit;
  Parts := nil;
  k := 1;
  for i := 1 to Length(A) + 1 do
    if (i > Length(A)) or (A[i] = ' ') then
    begin
      SetLength(Parts, Length(Parts) + 1);
      Parts[High(Parts)] := Copy(A, k, i - k);
      k := i + 1;
    end;
  if Parts[0] = '-1' then
    Ret := -1
  else if IsDigits(Parts[0]) and (Length(Parts[0]) < 10) and (StrToInt(string(Parts[0])) < aTypes) then
    Ret := StrToInt(string(Parts[0]))
  else
    Exit;
  SetLength(Modes, High(Parts));
  SetLength(Args, High(Parts));
  for i := 1 to High(Parts) do
  begin
    m := -1;
    for k := 0 to 2 do
      if Copy(Parts[i], 1, 1) = ModeChars[k] then
        m := k;
    if (m < 0) or not IsDigits(Copy(Parts[i], 2, MaxInt)) or (Length(Parts[i]) > 10) then
      Exit;
    v := StrToInt(string(Copy(Parts[i], 2, MaxInt)));
    if v >= aTypes then
      Exit;
    Modes[i - 1] := m;
    Args[i - 1] := v;
  end;
  lRebuilt := IntStr(Ret);
  for i := 0 to High(Modes) do
    lRebuilt := lRebuilt + ' ' + ModeChars[Modes[i]] + IntStr(Args[i]);
  Result := lRebuilt = A;
end;

{ a procedure pointer's bits: the result, then each parameter's mode }
function ParseBits(const U: TWords; var Res: Byte; var Modes: TIFPSBytes): Boolean;
var
  i: Integer;
begin
  Result := (Length(U) > 0) and (U[0] <= 1);
  Modes := nil;
  if not Result then
    Exit;
  Res := U[0];
  SetLength(Modes, High(U));
  for i := 1 to High(U) do
  begin
    if U[i] > 2 then
      Result := False;
    Modes[i - 1] := Byte(U[i]);
  end;
end;

{ numbers }

function GetU32(const B: TIFPSBytes; P: Integer): Cardinal;
begin
  Move(B[P], Result, 4);
end;

{ a decimal or 0x number's magnitude, up to 64 bits, and its sign }
function ParseInt(const T: AnsiString; var Neg: Boolean; var Lo, Hi: Cardinal): Boolean;
var
  s: AnsiString;
  i, h: Integer;
begin
  Result := False;
  s := T;
  Neg := Copy(s, 1, 1) = '-';
  if (Copy(s, 1, 1) = '-') or (Copy(s, 1, 1) = '+') then
    Delete(s, 1, 1);
  if (Copy(s, 1, 2) = '0x') or (Copy(s, 1, 2) = '0X') then
  begin
    Delete(s, 1, 2);
    if (s = '') or (Length(s) > 16) then
      Exit;
    Lo := 0;
    Hi := 0;
    for i := 1 to Length(s) do
    begin
      h := HexVal(s[i]);
      if h < 0 then
        Exit;
      Hi := Hi shl 4 or Lo shr 28;
      Lo := Lo shl 4 or Cardinal(h);
    end;
    Result := True;
  end
  else
    Result := IFPSStrToU64(s, Lo, Hi);
end;

{ T as a two's complement number of Size bytes }
function IntBytes(const T: AnsiString; Size: Integer; Signed: Boolean; var B: TIFPSBytes): Boolean;
var
  lNeg: Boolean;
  Lo, Hi, MLo, MHi: Cardinal;
begin
  Result := ParseInt(T, lNeg, Lo, Hi);
  if not Result then
    Exit;
  { the largest magnitude }
  if Size = 8 then
  begin
    MLo := $FFFFFFFF;
    MHi := $FFFFFFFF;
    if Signed then
    begin
      MHi := $7FFFFFFF;
      if lNeg then
      begin
        MLo := 0;
        MHi := $80000000;
      end;
    end;
  end
  else
  begin
    MHi := 0;
    if Signed then
      MLo := (Cardinal(1) shl (Size * 8 - 1)) - 1 + Cardinal(Ord(lNeg))
    else if Size = 4 then
      MLo := $FFFFFFFF
    else
      MLo := (Cardinal(1) shl (Size * 8)) - 1;
  end;
  if lNeg and not Signed then
  begin
    MLo := 0;
    MHi := 0;
  end;
  if (Hi > MHi) or ((Hi = MHi) and (Lo > MLo)) then
  begin
    Result := False;
    Exit;
  end;
  if lNeg then
  begin
    Lo := not Lo;
    Hi := not Hi;
    Inc(Lo);
    if Lo = 0 then
      Inc(Hi);
  end;
  SetLength(B, Size);
  if Size >= 4 then
    Move(Lo, B[0], 4)
  else
    Move(Lo, B[0], Size);
  if Size = 8 then
    Move(Hi, B[4], 4);
end;

function CurrencyText(const B: TIFPSBytes): AnsiString;
var
  Lo, Hi: Cardinal;
  lNeg: Boolean;
  s, f: AnsiString;
begin
  Move(B[0], Lo, 4);
  Move(B[4], Hi, 4);
  lNeg := Hi and $80000000 <> 0;
  if lNeg then
  begin
    Lo := not Lo;
    Hi := not Hi;
    Inc(Lo);
    if Lo = 0 then
      Inc(Hi);
  end;
  s := IFPSU64ToStr(Lo, Hi);
  while Length(s) < 5 do
    s := '0' + s;
  f := Copy(s, Length(s) - 3, 4);
  s := Copy(s, 1, Length(s) - 4);
  while (f <> '') and (f[Length(f)] = '0') do
    SetLength(f, Length(f) - 1);
  if f <> '' then
    s := s + '.' + f;
  if lNeg then
    s := '-' + s;
  Result := s;
end;

function CurrencyBytes(const T: AnsiString; var B: TIFPSBytes): Boolean;
var
  s, i0, f: AnsiString;
  k: Integer;
  lSign: AnsiString;
begin
  Result := False;
  s := T;
  lSign := '';
  if (Copy(s, 1, 1) = '-') or (Copy(s, 1, 1) = '+') then
  begin
    lSign := Copy(s, 1, 1);
    Delete(s, 1, 1);
  end;
  k := Pos(AnsiString('.'), s);
  if k = 0 then
  begin
    i0 := s;
    f := '';
  end
  else
  begin
    i0 := Copy(s, 1, k - 1);
    f := Copy(s, k + 1, MaxInt);
  end;
  if (i0 = '') and (f = '') then
    Exit;
  if (i0 <> '') and not IsDigits(i0) or (f <> '') and not IsDigits(f) then
    Exit;
  while Length(f) > 4 do
  begin
    if f[Length(f)] <> '0' then
      Exit;
    SetLength(f, Length(f) - 1);
  end;
  while Length(f) < 4 do
    f := f + '0';
  if lSign = '+' then
    lSign := '';
  Result := IntBytes(lSign + i0 + f, 8, True, B);
end;

function FloatText(const B: TIFPSBytes): AnsiString;
var
  i: Integer;
begin
  Result := IFPSFloatToStr(B[0], Length(B));
  if Result = '' then
  begin
    Result := '0x';
    for i := High(B) downto 0 do
      Result := Result + AnsiString(IntToHex(B[i], 2));
  end;
end;

function FloatBytes(const T: AnsiString; Size: Integer; var B: TIFPSBytes): Boolean;
var
  i: Integer;
begin
  SetLength(B, Size);
  if (Copy(T, 1, 2) = '0x') or (Copy(T, 1, 2) = '0X') then
  begin
    Result := Length(T) = 2 + Size * 2;
    if Result then
      for i := 0 to Size - 1 do
      begin
        if (HexVal(T[3 + i * 2]) < 0) or (HexVal(T[4 + i * 2]) < 0) then
          Result := False
        else
          B[Size - 1 - i] := HexVal(T[3 + i * 2]) * 16 + HexVal(T[4 + i * 2]);
      end;
  end
  else
    Result := IFPSStrToFloat(T, B[0], Size);
end;

function GuidText(const G: array of Byte): AnsiString;
var
  i: Integer;
  s: string;
begin
  s := IntToHex(G[3], 2) + IntToHex(G[2], 2) + IntToHex(G[1], 2) + IntToHex(G[0], 2) + '-' +
    IntToHex(G[5], 2) + IntToHex(G[4], 2) + '-' + IntToHex(G[7], 2) + IntToHex(G[6], 2) + '-' +
    IntToHex(G[8], 2) + IntToHex(G[9], 2) + '-';
  for i := 10 to 15 do
    s := s + IntToHex(G[i], 2);
  Result := AnsiString(LowerCase(s));
end;

function GuidBytes(const T: AnsiString; var G: array of Byte): Boolean;
const
  cOrder: array[0..15] of Integer = (3, 2, 1, 0, 5, 4, 7, 6, 8, 9, 10, 11, 12, 13, 14, 15);
var
  s: AnsiString;
  i: Integer;
begin
  s := T;
  if (Copy(s, 1, 1) = '{') and (Copy(s, Length(s), 1) = '}') then
    s := Copy(s, 2, Length(s) - 2);
  Result := (Length(s) = 36) and (s[9] = '-') and (s[14] = '-') and (s[19] = '-') and (s[24] = '-');
  if not Result then
    Exit;
  s := Copy(s, 1, 8) + Copy(s, 10, 4) + Copy(s, 15, 4) + Copy(s, 20, 4) + Copy(s, 25, 12);
  for i := 0 to 15 do
  begin
    if (HexVal(s[i * 2 + 1]) < 0) or (HexVal(s[i * 2 + 2]) < 0) then
    begin
      Result := False;
      Exit;
    end;
    G[cOrder[i]] := HexVal(s[i * 2 + 1]) * 16 + HexVal(s[i * 2 + 2]);
  end;
end;

{ the output }

type
  TOut = class
    Buf: AnsiString;
    Len: Integer;
    procedure Add(const S: AnsiString);
    procedure Line(const S: AnsiString);
  end;

procedure TOut.Add(const S: AnsiString);
begin
  if Len + Length(S) > Length(Buf) then
    SetLength(Buf, (Len + Length(S)) * 2 + 4096);
  if S <> '' then
    Move(S[1], Buf[Len + 1], Length(S));
  Inc(Len, Length(S));
end;

procedure TOut.Line(const S: AnsiString);
begin
  Add(S);
  Add(CRLF);
end;

{ ---------------------------------------------------------------- the disassembler }

type
  TDasm = class
    S: TIFPSScript;
    O: TOut;
    Labels: TNameMap;     { types and globals: one name space, so that is's type is never a variable }
    FLabels: TNameMap;
    TypeL, GlobalL, FuncL: TStrs;
    CanonU32: Integer;
    function Uniq(const L: AnsiString; M: TNameMap): AnsiString;
    function Words(const B: TIFPSBytes): TWords;
    function Name(const B: TIFPSBytes): AnsiString;
    function DefaultName(const L: AnsiString): TIFPSBytes;
    function NameOption(const L: AnsiString; const Stored: TIFPSBytes; aDefault: Boolean): AnsiString;
    function Value(const V: TIFPSValue): AnsiString;
    function VarName(V: Cardinal; NonVoid: Boolean): AnsiString;
    function Operand(const Op: TIFPSOperand; NonVoid: Boolean): AnsiString;
    procedure Attributes(const A: TIFPSAttributes);
    procedure MakeLabels;
    procedure Types;
    procedure Globals;
    procedure Func(i: Integer);
    procedure Body(F: TIFPSFunction; NonVoid: Boolean);
    procedure RawBody(F: TIFPSFunction);
  end;

function TDasm.Uniq(const L: AnsiString; M: TNameMap): AnsiString;
var
  n: Integer;
begin
  Result := L;
  n := 1;
  while Reserved(Result) or (M.Find(Result) >= 0) do
  begin
    Inc(n);
    Result := L + '_' + IntStr(n);
  end;
end;

function TDasm.Words(const B: TIFPSBytes): TWords;
begin
  Result := ToWords(B, S.CharSize);
end;

{ a stored name as a label, '' when it cannot be one }
function TDasm.Name(const B: TIFPSBytes): AnsiString;
begin
  Result := '';
  if not WordsAscii(Words(B), Result) or not SafeLabel(Result) then
    Result := '';
end;

function TDasm.DefaultName(const L: AnsiString): TIFPSBytes;
begin
  Result := nil;
  FromWords(AsciiWords(UpperA(L)), S.CharSize, Result);
end;

{ name="..." when the stored name is not the one the label gives }
function TDasm.NameOption(const L: AnsiString; const Stored: TIFPSBytes; aDefault: Boolean): AnsiString;
var
  lDefault: TIFPSBytes;
begin
  lDefault := nil;
  if aDefault then
    lDefault := DefaultName(L);
  Result := '';
  if not IFPSSameBytes(lDefault, Stored) then
    Result := 'name=' + Lit(Words(Stored));
end;

{ (a, b) of the options that are there }
function Opts(const A, B: AnsiString): AnsiString;
begin
  Result := A;
  if (Result <> '') and (B <> '') then
    Result := Result + ', ';
  Result := Result + B;
  if Result <> '' then
    Result := '(' + Result + ')';
end;

function TDasm.Value(const V: TIFPSValue): AnsiString;
var
  B: TIFPSBytes;
  T: TIFPSType;
  U: TWords;
  i, n, lBits: Integer;
  c: Cardinal;
  lPad: Boolean;
begin
  B := V.Data;
  T := S.Types[V.TypeNo];
  case T.BaseType of
    btU8: Result := IntStr(B[0]);
    btS8: Result := IntStr(ShortInt(B[0]));
    btU16: Result := IntStr(Word(B[0] or B[1] shl 8));
    btS16: Result := IntStr(SmallInt(B[0] or B[1] shl 8));
    btU32: Result := IntStr(GetU32(B, 0));
    btS32: Result := IntStr(Integer(GetU32(B, 0)));
    btS64: Result := IntStr(Int64(GetU32(B, 0)) or Int64(GetU32(B, 4)) shl 32);
    btU64: Result := IFPSU64ToStr(GetU32(B, 0), GetU32(B, 4));
    btSingle, btDouble, btExtended: Result := FloatText(B);
    btCurrency: Result := CurrencyText(B);
    btChar, btAnsiChar, btWideChar:
      begin
        SetLength(U, 1);
        U[0] := B[0];
        if Length(B) = 2 then
          U[0] := B[0] or B[1] shl 8;
        Result := Lit(U);
      end;
    btString, btPChar, btAnsiString, btPAnsiChar, btWideString, btUnicodeString, btPWideChar:
      begin
        n := 2;
        if (T.BaseType = btAnsiString) or (T.BaseType = btPAnsiChar) then
          n := 1
        else if (T.BaseType = btString) or (T.BaseType = btPChar) then
          n := S.CharSize;
        Result := Lit(ToWords(Copy(B, 4, MaxInt), n));
      end;
    btProcPtr:
      begin
        c := GetU32(B, 0);
        if c < Cardinal(Length(FuncL)) then
          Result := FuncL[c]
        else
          Result := IntStr(c);
      end;
    btSet:
      begin
        lBits := T.Size;
        lPad := False;
        for i := lBits to Length(B) * 8 - 1 do
          if B[i div 8] and (1 shl (i mod 8)) <> 0 then
            lPad := True;
        if lPad then
          lBits := Length(B) * 8;
        Result := '0b';
        for i := lBits - 1 downto 0 do
          if B[i div 8] and (1 shl (i mod 8)) <> 0 then
            Result := Result + '1'
          else
            Result := Result + '0';
      end;
  else
    Result := '?';
  end;
  Result := TypeL[V.TypeNo] + '(' + Result + ')';
end;

function TDasm.VarName(V: Cardinal; NonVoid: Boolean): AnsiString;
var
  k: Cardinal;
begin
  if V < IFPSStackNeg then
    Result := GlobalL[V]
  else if V >= IFPSStackStart then
    Result := 'Var' + IntStr(V - IFPSStackStart)
  else
  begin
    k := IFPSStackStart - 1 - V;
    if not NonVoid then
      Result := 'Arg' + IntStr(Int64(k) + 1)
    else if k = 0 then
      Result := 'RetVal'
    else
      Result := 'Arg' + IntStr(k);
  end;
end;

function TDasm.Operand(const Op: TIFPSOperand; NonVoid: Boolean): AnsiString;
begin
  case Op.Kind of
    0: Result := VarName(Op.Variable, NonVoid);
    1: Result := Value(Op.Value);
    2: Result := VarName(Op.Variable, NonVoid) + '[' + IntStr(Op.Index) + ']';
  else
    Result := VarName(Op.Variable, NonVoid) + '[' + VarName(Op.Index, NonVoid) + ']';
  end;
end;

procedure TDasm.Attributes(const A: TIFPSAttributes);
var
  i, j: Integer;
  x, n: AnsiString;
begin
  for i := 0 to High(A) do
  begin
    n := Name(A[i].Name);
    if (n = '') or (UpperA(n) <> n) then
      n := Lit(Words(A[i].Name));
    x := '[' + n + '(';
    for j := 0 to High(A[i].Values) do
    begin
      if j > 0 then
        x := x + ', ';
      x := x + Value(A[i].Values[j]);
    end;
    O.Line(x + ')]');
  end;
end;

procedure TDasm.MakeLabels;
var
  i: Integer;
  L: AnsiString;
  T: TIFPSType;
  F: TIFPSFunction;
  D: TDecl;
  A1, A2: AnsiString;
begin
  SetLength(TypeL, Length(S.Types));
  CanonU32 := -1;
  for i := 0 to High(S.Types) do
  begin
    T := S.Types[i];
    if (T.BaseType = btU32) and (CanonU32 < 0) then
      CanonU32 := i;
    L := '';
    if T.Exported then
      L := Name(T.ExportName)
    else if T.BaseType <= High(PrimNames) then
      L := PrimNames[T.BaseType];
    if L = '' then
      L := 'Type' + IntStr(i);
    TypeL[i] := Uniq(L, Labels);
    Labels.Put(TypeL[i], i);
  end;
  SetLength(GlobalL, Length(S.Globals));
  for i := 0 to High(S.Globals) do
  begin
    L := '';
    if S.Globals[i].Flags and 1 <> 0 then
      L := Name(S.Globals[i].Name);
    if L = '' then
      L := 'Global' + IntStr(i);
    GlobalL[i] := Uniq(L, Labels);
    Labels.Put(GlobalL[i], i);
  end;
  SetLength(FuncL, Length(S.Functions));
  for i := 0 to High(S.Functions) do
  begin
    F := S.Functions[i];
    L := Name(F.Name);
    if not F.External and (F.Flags and 2 = 0) then
      L := 'func_' + HexLow(F.Offset)
    else if (L = '') and F.External and (F.Flags and 2 <> 0) then
    begin
      ParseDecl(Words(F.Decl), S.Version, D);
      A1 := '';
      A2 := '';
      if (D.Kind = dkDll) or (D.Kind = dkClass) then
        if not WordsAscii(D.Name1, A1) or not WordsAscii(D.Name2, A2) then
          D.Kind := dkRaw;
      case D.Kind of
        dkDll: L := A1 + '!' + A2;
        dkClass: L := A1 + '->' + A2;
        dkCom: L := 'CoInterface->vtbl' + IntStr(D.VTable);
        dkCast: L := 'Class->CastToType';
        dkSetNil: L := 'Class->SetNil';
      end;
      if not SafeLabel(L) then
        L := '';
    end;
    if L = '' then
      L := 'Function' + IntStr(i);
    FuncL[i] := Uniq(L, FLabels);
    FLabels.Put(FuncL[i], i);
  end;
end;

procedure TDasm.Types;
var
  i, j: Integer;
  T: TIFPSType;
  x, lOpt: AnsiString;
  U: TWords;
  lRes: Byte;
  lModes: TIFPSBytes;
begin
  for i := 0 to High(S.Types) do
  begin
    T := S.Types[i];
    Attributes(T.Attributes);
    lOpt := '';
    if T.Exported then
      lOpt := Opts('export', NameOption(TypeL[i], T.ExportName, True));
    case T.BaseType of
      btRecord:
        begin
          x := 'record(';
          for j := 0 to High(T.Fields) do
          begin
            if j > 0 then
              x := x + ',';
            x := x + TypeL[T.Fields[j]];
          end;
          x := x + ')';
          if (S.Version >= 24) and ((T.Layout <> 0) or (Length(T.Variants) > 0)) then
          begin
            x := x + ' layout(' + IntStr(T.Layout);
            for j := 0 to High(T.Variants) do
              x := x + ',' + IntStr(Integer(T.Variants[j]));
            x := x + ')';
          end;
        end;
      btArray: x := 'array(' + TypeL[T.ElemType] + ')';
      btStaticArray:
        begin
          x := 'array(' + TypeL[T.ElemType] + ',' + IntStr(T.Size);
          if S.Version >= 23 then
            x := x + ',' + IntStr(Integer(T.Start));
          x := x + ')';
        end;
      btClass:
        begin
          x := Name(T.Name);
          if (x = '') or (UpperA(x) <> x) then
            x := Lit(Words(T.Name));
          x := 'class(' + x + ')';
        end;
      btInterface: x := 'interface("' + GuidText(T.Guid) + '")';
      btProcPtr:
        begin
          U := Words(T.Name);
          if ParseBits(U, lRes, lModes) then
          begin
            if lRes = 0 then
              x := 'funcptr(void('
            else
              x := 'funcptr(returnsval(';
            for j := 0 to High(lModes) do
            begin
              if j > 0 then
                x := x + ',';
              x := x + ModeNames[lModes[j]];
            end;
            x := x + '))';
          end
          else
            x := 'funcptr(' + Lit(U) + ')';
        end;
      btSet: x := 'set(' + IntStr(T.Size) + ')';
    else
      if (T.BaseType <= High(PrimNames)) and (PrimNames[T.BaseType] <> '') then
        x := 'primitive(' + PrimNames[T.BaseType] + ')'
      else
        x := 'primitive(' + IntStr(T.BaseType) + ')';
    end;
    if T.Exported then
      O.Line('.type' + lOpt + ' ' + x + ' ' + TypeL[i])
    else
      O.Line('.type ' + x + ' ' + TypeL[i]);
  end;
  if Length(S.Types) > 0 then
    O.Line('');
end;

procedure TDasm.Globals;
var
  i: Integer;
  G: TIFPSGlobal;
begin
  for i := 0 to High(S.Globals) do
  begin
    G := S.Globals[i];
    if G.Flags and 1 <> 0 then
      O.Line('.global' + Opts('import', NameOption(GlobalL[i], G.Name, True)) + ' ' + TypeL[G.TypeNo] + ' ' +
        GlobalL[i])
    else
      O.Line('.global ' + TypeL[G.TypeNo] + ' ' + GlobalL[i]);
  end;
  if Length(S.Globals) > 0 then
    O.Line('');
end;

procedure TDasm.Func(i: Integer);
var
  F: TIFPSFunction;
  D: TDecl;
  x, lOpt, A1, A2: AnsiString;
  j, lRet: Integer;
  lModes: TIFPSBytes;
  lArgs: TIFPSCards;
  lNonVoid, lRaw: Boolean;
begin
  F := S.Functions[i];
  Attributes(F.Attributes);
  if F.External then
  begin
    if F.Flags and 2 = 0 then
    begin
      O.Line('.function' + Opts('', NameOption(FuncL[i], F.Name, True)) + ' external nodecl ' + FuncL[i]);
      O.Line('');
      Exit;
    end;
    ParseDecl(Words(F.Decl), S.Version, D);
    if D.Kind = dkClass then
      if not WordsAscii(D.Name1, A1) or not WordsAscii(D.Name2, A2) or not SafeLabel(A1) or not SafeLabel(A2) or
        (A1 = 'Class') and ((A2 = 'CastToType') or (A2 = 'SetNil')) then
        D.Kind := dkRaw;
    lOpt := Opts('import', NameOption(FuncL[i], F.Name, D.Kind in [dkInternal, dkRaw]));
    x := '.function' + lOpt + ' external ';
    case D.Kind of
      dkRaw:
        begin
          O.Line(x + 'decl(' + Lit(Words(F.Decl)) + ') ' + FuncL[i]);
          O.Line('');
          Exit;
        end;
      dkInternal: x := x + 'internal ';
      dkDll:
        begin
          x := x + 'dll(' + Lit(D.Name1) + ',' + Lit(D.Name2);
          if D.Delay <> 0 then
            x := x + ', delayload';
          if D.Altered <> 0 then
            x := x + ', alteredsearchpath';
          x := x + ') ' + CCNames[D.CC] + ' ';
        end;
      dkClass:
        begin
          x := x + 'class(' + A1 + ', ' + A2;
          if D.Prop then
            x := x + ', property';
          x := x + ') ' + CCNames[D.CC] + ' ';
        end;
      dkCom: x := x + 'com(' + IntStr(D.VTable) + ') ' + CCNames[D.CC] + ' ';
      dkCast:
        begin
          O.Line(x + 'class(Class, CastToType) __pascal returnsval ' + FuncL[i] + '(__out __unknown,__out __unknown)');
          O.Line('');
          Exit;
        end;
      dkSetNil:
        begin
          O.Line(x + 'class(Class, SetNil) __pascal returnsval ' + FuncL[i] + '(__out __unknown)');
          O.Line('');
          Exit;
        end;
    end;
    if D.Res <> 0 then
      x := x + 'returnsval '
    else
      x := x + 'void ';
    x := x + FuncL[i] + '(';
    for j := 0 to High(D.Params) do
    begin
      if j > 0 then
        x := x + ',';
      x := x + ModeNames[D.Params[j]] + ' __unknown';
    end;
    O.Line(x + ')');
    O.Line('');
    Exit;
  end;
  { a script function }
  lNonVoid := False;
  if F.Flags and 2 = 0 then
    x := '.function void ' + FuncL[i] + '()'
  else
  begin
    lRaw := not ParseExport(Words(F.Decl), Length(S.Types), lRet, lModes, lArgs);
    lOpt := NameOption(FuncL[i], F.Name, True);
    if lRaw then
    begin
      if lOpt <> '' then
        lOpt := lOpt + ', ';
      x := '.function' + Opts('export', lOpt + 'decl=' + Lit(Words(F.Decl))) + ' void ' + FuncL[i] + '()';
    end
    else
    begin
      lNonVoid := lRet >= 0;
      x := '.function' + Opts('export', lOpt) + ' ';
      if lNonVoid then
        x := x + TypeL[lRet] + ' '
      else
        x := x + 'void ';
      x := x + FuncL[i] + '(';
      for j := 0 to High(lModes) do
      begin
        if j > 0 then
          x := x + ',';
        x := x + ModeNames[lModes[j]] + ' ' + TypeL[lArgs[j]] + ' Arg' + IntStr(j + 1);
      end;
      x := x + ')';
    end;
  end;
  O.Line(x);
  if Length(F.RawCode) > 0 then
    RawBody(F)
  else
    Body(F, lNonVoid);
  O.Line('');
end;

{ a body that does not decode: its bytes }
procedure TDasm.RawBody(F: TIFPSFunction);
var
  i: Integer;
  x: AnsiString;
begin
  O.Line(#9'; the body does not decode, its bytes:');
  x := '';
  for i := 0 to High(F.RawCode) do
  begin
    x := x + AnsiString(IntToHex(F.RawCode[i], 2));
    if (i mod 32 = 31) or (i = High(F.RawCode)) then
    begin
      O.Line(#9'.code ' + x);
      x := '';
    end;
  end;
end;

procedure TDasm.Body(F: TIFPSFunction; NonVoid: Boolean);
var
  lAt: array of Integer;
  lRef: array of Boolean;
  i, j, lForm, lStack: Integer;
  x: AnsiString;
  lChanged: Boolean;

  function Target(t: Integer): AnsiString;
  begin
    if t < 0 then
      Result := 'null'
    else
      Result := 'loc_' + HexLow(lAt[t]);
  end;

begin
  SetLength(lAt, Length(F.Code) + 1);
  SetLength(lRef, Length(F.Code) + 1);
  lAt[0] := 0;
  for i := 0 to High(F.Code) do
  begin
    lAt[i + 1] := lAt[i] + IFPSInstrLen(F.Code[i], S.Version);
    for j := 0 to 3 do
      if F.Code[i].Targets[j] >= 0 then
        lRef[F.Code[i].Targets[j]] := True;
  end;
  lStack := 0;
  for i := 0 to High(F.Code) do
    with F.Code[i] do
    begin
      if lRef[i] then
        O.Line(Target(i) + ':');
      lForm := IFPSOpForm(Code, S.Version);
      x := #9 + OpName(Code, Sub);
      case lForm of
        ofFunc: x := x + ' ' + FuncL[Num];
        ofType: x := x + ' ' + TypeL[Num];
        ofTypeVar: x := x + ' ' + TypeL[Num] + ', ' + VarName(Ops[0].Variable, NonVoid);
        ofJump: x := x + ' ' + Target(Targets[0]);
        ofJumpV: x := x + ' ' + Target(Targets[0]) + ', ' + Operand(Ops[0], NonVoid);
        ofEH: x := x + ' ' + Target(Targets[0]) + ', ' + Target(Targets[1]) + ', ' + Target(Targets[2]) + ', ' +
          Target(Targets[3]);
      else
        for j := 0 to High(Ops) do
        begin
          if j = 0 then
            x := x + ' '
          else
            x := x + ', ';
          { is: a type as the canonical U32's constant, as IFPSTools writes it }
          if (j = 2) and (Code = CM_CO) and (Sub = 7) and (Ops[2].Kind = 1) and
            (Integer(Ops[2].Value.TypeNo) = CanonU32) and (GetU32(Ops[2].Value.Data, 0) < Cardinal(Length(TypeL))) then
            x := x + TypeL[GetU32(Ops[2].Value.Data, 0)]
          else
            x := x + Operand(Ops[j], NonVoid);
        end;
      end;
      lChanged := True;
      case Code of
        CM_P, CM_PV, Cm_Pt, Cm_cv: Inc(lStack);
        CM_PO, Cm_PG: Dec(lStack);
        Cm_P2G: Dec(lStack, 2);
      else
        lChanged := False;
      end;
      if lChanged then
        x := x + ' ; StackCount = ' + IntStr(lStack);
      O.Line(x);
    end;
  if lRef[Length(F.Code)] then
    O.Line(Target(Length(F.Code)) + ':');
end;

function IFPSDisassemble(S: TIFPSScript): AnsiString;
var
  D: TDasm;
  i: Integer;
begin
  D := TDasm.Create;
  try
    D.S := S;
    D.O := TOut.Create;
    D.Labels := TNameMap.Create;
    D.FLabels := TNameMap.Create;
    D.MakeLabels;
    D.O.Line('.version ' + IntStr(S.Version));
    D.O.Line('');
    if S.ExtSize = 8 then
      D.O.Line('.nonx86');
    if S.CharSize = 2 then
      D.O.Line('.unicode');
    if S.ImportSize <> 0 then
      D.O.Line('.importsize ' + IntStr(S.ImportSize));
    if S.MainProc <> IFPSNone then
    begin
      D.O.Line('.entry ' + D.FuncL[S.MainProc]);
      D.O.Line('');
    end;
    D.Types;
    D.Globals;
    for i := 0 to High(S.Functions) do
      D.Func(i);
    D.O.Line('');
    Result := Copy(D.O.Buf, 1, D.O.Len);
  finally
    D.O.Free;
    D.Labels.Free;
    D.FLabels.Free;
    D.Free;
  end;
end;

{ ---------------------------------------------------------------- the assembler }

type
  { a line being read }
  TLine = class
    S: AnsiString;
    P: Integer;
    procedure Skip;
    function AtEnd: Boolean;
    function Peek: AnsiChar;
    function Token: AnsiString;
    function Group: AnsiString;
  end;

  TFuncInfo = record
    Line: Integer;            { the .function line }
    First, Last: Integer;     { its body's lines }
    NonVoid: Boolean;
    ArgNames: TStrs;
  end;

  TAsm = class
    S: TIFPSScript;
    Lines: TStrs;
    LineNo: Integer;
    Labels, FLabels, Defines, Aliases, ArgMap: TNameMap;
    DefineText, AliasText: TStrs;
    Funcs: array of TFuncInfo;
    CanonU32: Integer;
    NonVoid: Boolean;
    procedure Fail(const Msg: string);
    function Words(const B: TIFPSBytes): TWords;
    function Bytes(const U: TWords): TIFPSBytes;
    function NameBytes(const L: AnsiString): TIFPSBytes;
    function LitBytes(const T: AnsiString): TIFPSBytes;
    procedure Options(L: TLine; var Exported: Boolean; var Name, Decl: TIFPSBytes; var HasName, HasDecl: Boolean);
    function TypeNo(const L: AnsiString): Integer;
    function FuncNo(const L: AnsiString): Integer;
    function Num(const T: AnsiString): Int64;
    procedure ParseType(L: TLine);
    procedure ParseGlobal(L: TLine);
    procedure ParseFunc(L: TLine; Index: Integer);
    function ParseAttribute(const Line: AnsiString): TIFPSAttribute;
    function ImmBytes(aType: Integer; const Inner: AnsiString; var B: TIFPSBytes): Boolean;
    function ParseImm(const T: AnsiString; var V: TIFPSValue): Boolean;
    function ParseVar(const T: AnsiString; var V: Cardinal): Boolean;
    function ParseValue(const T: AnsiString; var Op: TIFPSOperand): Boolean;
    procedure Body(F: TIFPSFunction; const Info: TFuncInfo);
    procedure Run(const Text: AnsiString);
  end;

procedure TLine.Skip;
begin
  while (P <= Length(S)) and (S[P] <= ' ') do
    Inc(P);
end;

function TLine.AtEnd: Boolean;
begin
  Skip;
  Result := P > Length(S);
end;

function TLine.Peek: AnsiChar;
begin
  Skip;
  if P <= Length(S) then
    Result := S[P]
  else
    Result := #0;
end;

function TLine.Token: AnsiString;
var
  k: Integer;
begin
  Skip;
  k := P;
  while (P <= Length(S)) and not (S[P] in NotInLabel) do
    Inc(P);
  Result := Copy(S, k, P - k);
end;

{ the text between a bracket and its match }
function TLine.Group: AnsiString;
var
  k, lDepth: Integer;
  lQuote: Boolean;
begin
  Result := '';
  if Peek <> '(' then
    Exit;
  k := P + 1;
  lDepth := 0;
  lQuote := False;
  while P <= Length(S) do
  begin
    if lQuote then
    begin
      if S[P] = '\' then
        Inc(P)
      else if S[P] = '"' then
        lQuote := False;
    end
    else if S[P] = '"' then
      lQuote := True
    else if S[P] = '(' then
      Inc(lDepth)
    else if S[P] = ')' then
    begin
      Dec(lDepth);
      if lDepth = 0 then
      begin
        Result := Copy(S, k, P - k);
        Inc(P);
        Exit;
      end;
    end;
    Inc(P);
  end;
  raise EIFPSAsmError.Create('a bracket without its match');
end;

procedure TAsm.Fail(const Msg: string);
begin
  raise EIFPSAsmError.CreateFmt('line %d: %s', [LineNo + 1, Msg]);
end;

function TAsm.Words(const B: TIFPSBytes): TWords;
begin
  Result := ToWords(B, S.CharSize);
end;

function TAsm.Bytes(const U: TWords): TIFPSBytes;
begin
  Result := nil;
  if not FromWords(U, S.CharSize, Result) then
    Fail('a character past 255 in an Ansi file');
end;

function TAsm.NameBytes(const L: AnsiString): TIFPSBytes;
begin
  Result := Bytes(AsciiWords(UpperA(L)));
end;

function TAsm.LitBytes(const T: AnsiString): TIFPSBytes;
var
  U: TWords;
begin
  if not ParseLit(TrimA(T), U) then
    Fail('not a string: ' + string(T));
  Result := Bytes(U);
end;

procedure TAsm.Options(L: TLine; var Exported: Boolean; var Name, Decl: TIFPSBytes; var HasName, HasDecl: Boolean);
var
  lItems: TStrs;
  i: Integer;
begin
  Exported := False;
  HasName := False;
  HasDecl := False;
  if (L.P > Length(L.S)) or (L.S[L.P] <> '(') then
    Exit;
  lItems := SplitTop(L.Group);
  for i := 0 to High(lItems) do
    if (lItems[i] = 'export') or (lItems[i] = 'import') then
      Exported := True
    else if Copy(lItems[i], 1, 5) = 'name=' then
    begin
      Name := LitBytes(Copy(lItems[i], 6, MaxInt));
      HasName := True;
    end
    else if Copy(lItems[i], 1, 5) = 'decl=' then
    begin
      Decl := LitBytes(Copy(lItems[i], 6, MaxInt));
      HasDecl := True;
    end
    else
      Fail('unknown option ' + string(lItems[i]));
end;

function TAsm.TypeNo(const L: AnsiString): Integer;
begin
  Result := Labels.Find(L);
  if (Result < 0) or (Result >= Length(S.Types)) or (Labels.Find(L + #1) >= 0) then
    Fail('unknown type ' + string(L));
end;

function TAsm.FuncNo(const L: AnsiString): Integer;
begin
  Result := FLabels.Find(L);
  if Result < 0 then
    Fail('unknown function ' + string(L));
end;

function TAsm.Num(const T: AnsiString): Int64;
var
  lNeg: Boolean;
  Lo, Hi: Cardinal;
begin
  if not ParseInt(TrimA(T), lNeg, Lo, Hi) or (Hi <> 0) then
    Fail('not a number: ' + string(T));
  Result := Lo;
  if lNeg then
    Result := -Result;
end;

procedure TAsm.ParseType(L: TLine);
var
  T: TIFPSType;
  lKw, lInner, lLabel: AnsiString;
  lItems: TStrs;
  i, j, k: Integer;
  U: TWords;
  lName, lDecl: TIFPSBytes;
  lHasName, lHasDecl, lExp: Boolean;
  lVoid: Boolean;
  lInnerLine: TLine;
begin
  Options(L, lExp, lName, lDecl, lHasName, lHasDecl);
  lKw := L.Token;
  lInner := L.Group;
  T := S.AddType(0);
  T.Exported := lExp;
  if lKw = 'primitive' then
  begin
    k := -1;
    for i := 0 to High(PrimNames) do
      if (PrimNames[i] <> '') and (PrimNames[i] = TrimA(lInner)) then
        k := i;
    if (k < 0) and IsDigits(TrimA(lInner)) then
      k := Num(lInner);
    if (k < 0) or (k > 127) then
      Fail('unknown primitive ' + string(lInner));
    T.BaseType := k;
  end
  else if lKw = 'array' then
  begin
    lItems := SplitTop(lInner);
    if (Length(lItems) < 1) or (Length(lItems) > 3) then
      Fail('array(type) or array(type,length,start)');
    T.ElemType := TypeNo(lItems[0]);
    if Length(lItems) = 1 then
      T.BaseType := btArray
    else
    begin
      T.BaseType := btStaticArray;
      T.Size := Cardinal(Num(lItems[1]));
      if Length(lItems) = 3 then
        T.Start := Cardinal(Num(lItems[2]));
      if (S.Version < 23) and (T.Start <> 0) then
        Fail('a static array has its start since build 23');
    end;
  end
  else if lKw = 'class' then
  begin
    T.BaseType := btClass;
    if Copy(TrimA(lInner), 1, 1) = '"' then
      T.Name := LitBytes(lInner)
    else
      T.Name := NameBytes(TrimA(lInner));
  end
  else if lKw = 'interface' then
  begin
    T.BaseType := btInterface;
    if not ParseLit(TrimA(lInner), U) or not WordsAscii(U, lLabel) or not GuidBytes(lLabel, T.Guid) then
      Fail('not a GUID: ' + string(lInner));
  end
  else if lKw = 'funcptr' then
  begin
    T.BaseType := btProcPtr;
    if Copy(TrimA(lInner), 1, 1) = '"' then
      T.Name := LitBytes(lInner)
    else
    begin
      lInnerLine := TLine.Create;
      try
        lInnerLine.S := lInner;
        lInnerLine.P := 1;
        lLabel := lInnerLine.Token;
        lVoid := lLabel = 'void';
        if not lVoid and (lLabel <> 'returnsval') then
          Fail('funcptr(void(...)) or funcptr(returnsval(...))');
        U := nil;
        AddW(U, Ord(not lVoid));
        lItems := SplitTop(lInnerLine.Group);
        for i := 0 to High(lItems) do
        begin
          k := -1;
          for j := 0 to 2 do
            if lItems[i] = ModeNames[j] then
              k := j;
          if lItems[i] = '__val' then
            k := 0;
          if lItems[i] = '__ref' then
            k := 1;
          if k < 0 then
            Fail('unknown parameter mode ' + string(lItems[i]));
          AddW(U, k);
        end;
        T.Name := Bytes(U);
      finally
        lInnerLine.Free;
      end;
    end;
  end
  else if lKw = 'record' then
  begin
    T.BaseType := btRecord;
    lItems := SplitTop(lInner);
    SetLength(T.Fields, Length(lItems));
    for i := 0 to High(lItems) do
    begin
      { a field's name after its type is IFPSTools' and not kept }
      lLabel := lItems[i];
      k := 1;
      while (k <= Length(lLabel)) and (lLabel[k] > ' ') do
        Inc(k);
      T.Fields[i] := TypeNo(Copy(lLabel, 1, k - 1));
    end;
    k := L.P;
    if L.Token <> 'layout' then
      L.P := k
    else
    begin
      if S.Version < 24 then
        Fail('a record has its layout since build 24');
      lItems := SplitTop(L.Group);
      if Length(lItems) = 0 then
        Fail('layout(n[,structure])');
      T.Layout := Cardinal(Num(lItems[0]));
      SetLength(T.Variants, High(lItems));
      for i := 1 to High(lItems) do
        T.Variants[i - 1] := Cardinal(Num(lItems[i]));
    end;
  end
  else if lKw = 'set' then
  begin
    T.BaseType := btSet;
    T.Size := Cardinal(Num(lInner));
  end
  else
    Fail('unknown type ' + string(lKw));
  lLabel := L.Token;
  if lLabel = 'layout' then
    Fail('layout belongs to a record');
  if (lLabel = '') or not L.AtEnd then
    Fail('.type kind(...) name');
  if Labels.Find(lLabel) >= 0 then
    Fail('a second ' + string(lLabel));
  Labels.Put(lLabel, High(S.Types));
  if lExp then
  begin
    if lHasName then
      T.ExportName := lName
    else
      T.ExportName := NameBytes(lLabel);
  end;
end;

procedure TAsm.ParseGlobal(L: TLine);
var
  lName, lDecl: TIFPSBytes;
  lHasName, lHasDecl, lExp: Boolean;
  lLabel: AnsiString;
  i: Integer;
begin
  Options(L, lExp, lName, lDecl, lHasName, lHasDecl);
  i := Length(S.Globals);
  SetLength(S.Globals, i + 1);
  S.Globals[i].TypeNo := TypeNo(L.Token);
  lLabel := L.Token;
  if (lLabel = '') or not L.AtEnd then
    Fail('.global type name');
  if Labels.Find(lLabel) >= 0 then
    Fail('a second ' + string(lLabel));
  Labels.Put(lLabel, i);
  Labels.Put(lLabel + #1, i);   { a global, not a type }
  if lExp then
  begin
    S.Globals[i].Flags := 1;
    if lHasName then
      S.Globals[i].Name := lName
    else
      S.Globals[i].Name := NameBytes(lLabel);
  end;
end;

procedure TAsm.ParseFunc(L: TLine; Index: Integer);
var
  F: TIFPSFunction;
  D: TDecl;
  lName, lDecl: TIFPSBytes;
  lHasName, lHasDecl, lExp, lExternal: Boolean;
  lKw, lLabel, lRet, lExport: AnsiString;
  lItems, lArg: TStrs;
  i, k: Integer;

  { mode type [name] }
  function ArgParts(const A: AnsiString): TStrs;
  var
    p, q: Integer;
  begin
    Result := nil;
    p := 1;
    while p <= Length(A) do
    begin
      while (p <= Length(A)) and (A[p] <= ' ') do
        Inc(p);
      q := p;
      while (q <= Length(A)) and (A[q] > ' ') do
        Inc(q);
      if q > p then
      begin
        SetLength(Result, Length(Result) + 1);
        Result[High(Result)] := Copy(A, p, q - p);
      end;
      p := q;
    end;
  end;

  function ModeOf(const A: AnsiString): Integer;
  var
    n: Integer;
  begin
    Result := -1;
    for n := 0 to 2 do
      if A = ModeNames[n] then
        Result := n;
    if A = '__val' then
      Result := 0;
    if A = '__ref' then
      Result := 1;
    if Result < 0 then
      Fail('unknown parameter mode ' + string(A));
  end;

  function CC: Byte;
  var
    n: Integer;
    t: AnsiString;
  begin
    t := L.Token;
    for n := 0 to 3 do
      if t = CCNames[n] then
      begin
        Result := n;
        Exit;
      end;
    Fail('unknown calling convention ' + string(t));
    Result := 0;
  end;

begin
  F := S.Functions[Index];
  Options(L, lExp, lName, lDecl, lHasName, lHasDecl);
  lKw := L.Token;
  lExternal := lKw = 'external';
  ClearDecl(D);
  D.Kind := dkNone;
  if lExternal then
  begin
    lKw := L.Token;
    if lKw = 'internal' then
      D.Kind := dkInternal
    else if lKw = 'nodecl' then
      D.Kind := dkNone
    else if lKw = 'decl' then
    begin
      D.Kind := dkRaw;
      F.Decl := LitBytes(L.Group);
    end
    else if lKw = 'dll' then
    begin
      D.Kind := dkDll;
      lItems := SplitTop(L.Group);
      if (Length(lItems) < 2) or not ParseLit(lItems[0], D.Name1) or not ParseLit(lItems[1], D.Name2) then
        Fail('dll("dll", "procedure"[, delayload][, alteredsearchpath])');
      for i := 2 to High(lItems) do
        if lItems[i] = 'delayload' then
          D.Delay := 1
        else if lItems[i] = 'alteredsearchpath' then
          D.Altered := 1
        else
          Fail('unknown ' + string(lItems[i]));
      D.CC := CC;
    end
    else if lKw = 'class' then
    begin
      lItems := SplitTop(L.Group);
      if (Length(lItems) < 2) or (Length(lItems) > 3) or (Length(lItems) = 3) and (lItems[2] <> 'property') then
        Fail('class(class, function[, property])');
      if (lItems[0] = 'Class') and (lItems[1] = 'CastToType') then
        D.Kind := dkCast
      else if (lItems[0] = 'Class') and (lItems[1] = 'SetNil') then
        D.Kind := dkSetNil
      else
      begin
        D.Kind := dkClass;
        D.Name1 := AsciiWords(lItems[0]);
        D.Name2 := AsciiWords(lItems[1]);
        D.Prop := Length(lItems) = 3;
      end;
      D.CC := CC;
    end
    else if lKw = 'com' then
    begin
      D.Kind := dkCom;
      D.VTable := Cardinal(Num(L.Group));
      D.CC := CC;
    end
    else
      Fail('unknown external kind ' + string(lKw));
    if (D.Kind <> dkNone) and (D.Kind <> dkRaw) then
    begin
      lRet := L.Token;
      if lRet = 'void' then
        D.Res := 0
      else
        D.Res := 1;
    end;
  end
  else
    lRet := lKw;
  lLabel := L.Token;
  if lLabel = '' then
    Fail('a function without a name');
  if FLabels.Find(lLabel) >= 0 then
    Fail('a second ' + string(lLabel));
  FLabels.Put(lLabel, Index);
  { the parameters }
  lExport := '';
  Funcs[Index].NonVoid := False;
  if not lExternal then
  begin
    Funcs[Index].NonVoid := lRet <> 'void';
    if Funcs[Index].NonVoid then
      lExport := IntStr(TypeNo(lRet))
    else
      lExport := '-1';
  end;
  if not ((D.Kind = dkNone) and lExternal) and (D.Kind <> dkRaw) then
  begin
    if L.Peek <> '(' then
      Fail('a function needs its parameters, () for none');
    lItems := SplitTop(L.Group);
    SetLength(D.Params, Length(lItems));
    SetLength(Funcs[Index].ArgNames, Length(lItems));
    for i := 0 to High(lItems) do
    begin
      lArg := ArgParts(lItems[i]);
      if Length(lArg) < 2 then
        Fail('a parameter is mode type [name]');
      k := ModeOf(lArg[0]);
      D.Params[i] := k;
      if not lExternal then
        lExport := lExport + ' ' + ModeChars[k] + IntStr(TypeNo(lArg[1]));
      if Length(lArg) > 2 then
        Funcs[Index].ArgNames[i] := lArg[2];
    end;
  end;
  if not L.AtEnd then
    Fail('more after the function''s name and parameters');
  { the bytes }
  if lExternal then
  begin
    F.Flags := 1;
    if lExp then
    begin
      if D.Kind = dkNone then
        Fail('nodecl has no declaration to import');
      F.Flags := F.Flags or 2;
      if D.Kind <> dkRaw then
        F.Decl := Bytes(EncodeDecl(D, S.Version));
    end
    else if D.Kind <> dkNone then
      Fail('an external function with a declaration is (import)');
    if lHasName then
      F.Name := lName
    else if D.Kind in [dkNone, dkInternal, dkRaw] then
    begin
      F.Name := NameBytes(lLabel);
      if Length(F.Name) div S.CharSize > 255 then
        SetLength(F.Name, 255 * S.CharSize);
    end;
  end
  else
  begin
    F.Flags := 0;
    if lExp then
    begin
      F.Flags := 2;
      if lHasName then
        F.Name := lName
      else
        F.Name := NameBytes(lLabel);
      if lHasDecl then
        F.Decl := lDecl
      else
        F.Decl := Bytes(AsciiWords(lExport));
    end;
  end;
end;

function TAsm.ParseAttribute(const Line: AnsiString): TIFPSAttribute;
var
  L: TLine;
  lName: AnsiString;
  lItems: TStrs;
  i: Integer;
begin
  L := TLine.Create;
  try
    L.S := Line;
    L.P := 2;
    if L.Peek = '"' then
    begin
      i := L.P;
      L.P := L.P + 1;
      while (L.P <= Length(L.S)) and (L.S[L.P] <> '"') do
      begin
        if L.S[L.P] = '\' then
          L.P := L.P + 1;
        L.P := L.P + 1;
      end;
      L.P := L.P + 1;
      Result.Name := LitBytes(Copy(L.S, i, L.P - i));
    end
    else
    begin
      lName := L.Token;
      if lName = '' then
        Fail('[name(values)]');
      Result.Name := NameBytes(lName);
    end;
    lItems := SplitTop(L.Group);
    if L.Peek <> ']' then
      Fail('[name(values)]');
    L.P := L.P + 1;
    if not L.AtEnd then
      Fail('more after the attribute');
    SetLength(Result.Values, Length(lItems));
    for i := 0 to High(lItems) do
      if not ParseImm(lItems[i], Result.Values[i]) then
        Fail('not a constant: ' + string(lItems[i]));
  finally
    L.Free;
  end;
end;

function TAsm.ImmBytes(aType: Integer; const Inner: AnsiString; var B: TIFPSBytes): Boolean;
var
  T: TIFPSType;
  U: TWords;
  t0: AnsiString;
  i, n, lUnit: Integer;
  lSize: Cardinal;
begin
  Result := False;
  T := S.Types[aType];
  t0 := TrimA(Inner);
  case T.BaseType of
    btU8: Result := IntBytes(t0, 1, False, B);
    btS8: Result := IntBytes(t0, 1, True, B);
    btU16: Result := IntBytes(t0, 2, False, B);
    btS16: Result := IntBytes(t0, 2, True, B);
    btU32: Result := IntBytes(t0, 4, False, B);
    btS32: Result := IntBytes(t0, 4, True, B);
    btS64: Result := IntBytes(t0, 8, True, B);
    btU64: Result := IntBytes(t0, 8, False, B);
    btSingle: Result := FloatBytes(t0, 4, B);
    btDouble: Result := FloatBytes(t0, 8, B);
    btExtended: Result := FloatBytes(t0, S.ExtSize, B);
    btCurrency: Result := CurrencyBytes(t0, B);
    btChar, btAnsiChar, btWideChar:
      begin
        lUnit := 2;
        if T.BaseType = btAnsiChar then
          lUnit := 1
        else if T.BaseType = btChar then
          lUnit := S.CharSize;
        Result := ParseLit(t0, U) and (Length(U) = 1) and FromWords(U, lUnit, B);
      end;
    btString, btPChar, btAnsiString, btPAnsiChar, btWideString, btUnicodeString, btPWideChar:
      begin
        lUnit := 2;
        if (T.BaseType = btAnsiString) or (T.BaseType = btPAnsiChar) then
          lUnit := 1
        else if (T.BaseType = btString) or (T.BaseType = btPChar) then
          lUnit := S.CharSize;
        Result := ParseLit(t0, U) and FromWords(U, lUnit, B);
        if Result then
        begin
          n := Length(U);
          SetLength(B, Length(B) + 4);
          Move(B[0], B[4], Length(B) - 4);
          Move(n, B[0], 4);
        end;
      end;
    btProcPtr:
      begin
        n := FLabels.Find(t0);
        if n >= 0 then
        begin
          SetLength(B, 4);
          Move(n, B[0], 4);
          Result := True;
        end
        else
          Result := IntBytes(t0, 4, False, B);
      end;
    btSet:
      begin
        lSize := (T.Size + 7) div 8;
        SetLength(B, lSize);
        for i := 0 to High(B) do
          B[i] := 0;
        if (Copy(t0, 1, 2) <> '0b') or (Cardinal(Length(t0) - 2) > lSize * 8) then
          Exit;
        n := Length(t0) - 2;
        for i := 0 to n - 1 do
          if t0[Length(t0) - i] = '1' then
            B[i div 8] := B[i div 8] or (1 shl (i mod 8))
          else if t0[Length(t0) - i] <> '0' then
            Exit;
        Result := True;
      end;
  end;
end;

{ type(value) }
function TAsm.ParseImm(const T: AnsiString; var V: TIFPSValue): Boolean;
var
  k, n: Integer;
begin
  Result := False;
  k := Pos(AnsiString('('), T);
  if (k < 2) or (Copy(T, Length(T), 1) <> ')') then
    Exit;
  n := Labels.Find(TrimA(Copy(T, 1, k - 1)));
  if (n < 0) or (n >= Length(S.Types)) or (Labels.Find(TrimA(Copy(T, 1, k - 1)) + #1) >= 0) then
    Exit;
  V.TypeNo := n;
  Result := ImmBytes(n, Copy(T, k + 1, Length(T) - k - 1), V.Data);
end;

function TAsm.ParseVar(const T: AnsiString; var V: Cardinal): Boolean;
var
  x, lLow: AnsiString;
  k: Integer;
  n: Int64;
begin
  Result := True;
  x := TrimA(T);
  k := Aliases.Find(x);
  if k >= 0 then
    x := AliasText[k];
  k := Labels.Find(x + #1);
  if k >= 0 then
  begin
    V := k;
    Exit;
  end;
  k := ArgMap.Find(x);
  if k >= 0 then
  begin
    V := IFPSStackStart - 1 - Cardinal(k);
    Exit;
  end;
  lLow := LowerA(x);
  if lLow = 'retval' then
  begin
    Result := NonVoid;
    V := IFPSStackStart - 1;
    Exit;
  end;
  Result := (Length(lLow) > 3) and (Length(lLow) < 14) and IsDigits(Copy(lLow, 4, MaxInt)) and
    ((Copy(lLow, 1, 3) = 'var') or (Copy(lLow, 1, 3) = 'arg'));
  if not Result then
    Exit;
  n := StrToInt64(string(Copy(lLow, 4, MaxInt)));
  if Copy(lLow, 1, 3) = 'var' then
  begin
    Result := n <= $9FFFFFFF;
    V := Cardinal(IFPSStackStart + n);
  end
  else
  begin
    if not NonVoid then
      Dec(n);
    Result := (n >= 0) and (n < $20000000);
    V := Cardinal(Int64(IFPSStackStart) - 1 - n);
  end;
end;

function TAsm.ParseValue(const T: AnsiString; var Op: TIFPSOperand): Boolean;
var
  x, lIdx: AnsiString;
  k: Integer;
  lNeg: Boolean;
  Lo, Hi: Cardinal;
begin
  x := TrimA(T);
  k := Defines.Find(x);
  if k >= 0 then
    x := DefineText[k];
  Op.Kind := 0;
  if Copy(x, Length(x), 1) = ')' then
  begin
    Op.Kind := 1;
    Result := ParseImm(x, Op.Value);
  end
  else if Copy(x, Length(x), 1) = ']' then
  begin
    k := Pos(AnsiString('['), x);
    Result := (k > 1) and ParseVar(Copy(x, 1, k - 1), Op.Variable);
    lIdx := TrimA(Copy(x, k + 1, Length(x) - k - 1));
    if Result and ParseInt(lIdx, lNeg, Lo, Hi) and not lNeg and (Hi = 0) and (Copy(lIdx, 1, 1) <> '+') then
    begin
      Op.Kind := 2;
      Op.Index := Lo;
    end
    else if Result then
    begin
      Op.Kind := 3;
      Result := ParseVar(lIdx, Op.Index);
    end;
  end
  else
    Result := ParseVar(x, Op.Variable);
end;

procedure TAsm.Body(F: TIFPSFunction; const Info: TFuncInfo);
var
  lLabels: TNameMap;
  lTargets: array of array[0..3] of AnsiString;
  lCount, i, j, k, lForm, ln: Integer;
  L: TLine;
  lOp, lRest: AnsiString;
  lItems: TStrs;
  lFound: Boolean;

  procedure NeedItems(n: Integer);
  begin
    if Length(lItems) <> n then
      Fail(Format('%s takes %d operands', [string(lOp), n]));
  end;

  procedure Value(Index, Slot: Integer);
  begin
    if not ParseValue(lItems[Slot], F.Code[lCount].Ops[Index]) then
      Fail('not a value: ' + string(lItems[Slot]));
  end;

begin
  NonVoid := Info.NonVoid;
  ArgMap := TNameMap.Create;
  Aliases := TNameMap.Create;
  AliasText := nil;
  lLabels := TNameMap.Create;
  L := TLine.Create;
  try
    for i := 0 to High(Info.ArgNames) do
      if Info.ArgNames[i] <> '' then
        ArgMap.Put(Info.ArgNames[i], i + Ord(NonVoid));
    lCount := 0;
    SetLength(F.Code, Info.Last - Info.First + 1);
    SetLength(lTargets, Length(F.Code));
    for ln := Info.First to Info.Last do
    begin
      LineNo := ln;
      L.S := Lines[LineNo];
      L.P := 1;
      if L.AtEnd then
        Continue;
      if Copy(L.S, 1, 6) = '.alias' then
      begin
        L.P := 7;
        lOp := L.Token;
        lRest := L.Token;
        if (lOp = '') or (lRest = '') or not L.AtEnd then
          Fail('.alias name variable');
        SetLength(AliasText, Length(AliasText) + 1);
        AliasText[High(AliasText)] := lRest;
        Aliases.Put(lOp, High(AliasText));
        Continue;
      end;
      if Copy(L.S, 1, 7) = '.define' then
        Continue;
      if Copy(L.S, 1, 5) = '.code' then
      begin
        lRest := TrimA(Copy(L.S, 6, MaxInt));
        if Odd(Length(lRest)) then
          Fail('.code takes pairs of hex digits');
        k := Length(F.RawCode);
        SetLength(F.RawCode, k + Length(lRest) div 2);
        for j := 0 to Length(lRest) div 2 - 1 do
        begin
          if (HexVal(lRest[j * 2 + 1]) < 0) or (HexVal(lRest[j * 2 + 2]) < 0) then
            Fail('.code takes pairs of hex digits');
          F.RawCode[k + j] := HexVal(lRest[j * 2 + 1]) * 16 + HexVal(lRest[j * 2 + 2]);
        end;
        Continue;
      end;
      lOp := L.Token;
      if (Copy(L.S, Length(L.S), 1) = ':') and L.AtEnd and (lOp <> '') then
      begin
        lOp := Copy(L.S, 1, Length(L.S) - 1);
        if lLabels.Find(lOp) >= 0 then
          Fail('a second label ' + string(lOp));
        lLabels.Put(lOp, lCount);
        Continue;
      end;
      lFound := False;
      for k := 0 to High(OpNames) do
        if OpNames[k].Name = lOp then
        begin
          F.Code[lCount].Code := OpNames[k].Code;
          F.Code[lCount].Sub := OpNames[k].Sub;
          lFound := True;
        end;
      if not lFound then
        Fail('unknown instruction ' + string(lOp));
      lForm := IFPSOpForm(F.Code[lCount].Code, S.Version);
      if lForm = ofBad then
        Fail(string(lOp) + ' is not in this build');
      lItems := SplitTop(Copy(L.S, L.P, MaxInt));
      for j := 0 to 3 do
        F.Code[lCount].Targets[j] := -1;
      case lForm of
        ofNone, ofSub: NeedItems(0);
        ofV, ofVSub:
          begin
            NeedItems(1);
            SetLength(F.Code[lCount].Ops, 1);
            Value(0, 0);
          end;
        ofVV, ofSubVV:
          begin
            NeedItems(2);
            SetLength(F.Code[lCount].Ops, 2);
            Value(0, 0);
            Value(1, 1);
          end;
        ofSubVVV:
          begin
            NeedItems(3);
            SetLength(F.Code[lCount].Ops, 3);
            Value(0, 0);
            Value(1, 1);
            if not ParseValue(lItems[2], F.Code[lCount].Ops[2]) then
            begin
              { is: a type, as the canonical U32's constant }
              k := Labels.Find(lItems[2]);
              if (F.Code[lCount].Sub <> 7) or (k < 0) or (k >= Length(S.Types)) or (CanonU32 < 0) or
                (Labels.Find(lItems[2] + #1) >= 0) then
                Fail('not a value: ' + string(lItems[2]));
              F.Code[lCount].Ops[2].Kind := 1;
              F.Code[lCount].Ops[2].Value.TypeNo := CanonU32;
              SetLength(F.Code[lCount].Ops[2].Value.Data, 4);
              Move(k, F.Code[lCount].Ops[2].Value.Data[0], 4);
            end;
          end;
        ofFunc:
          begin
            NeedItems(1);
            F.Code[lCount].Num := FuncNo(lItems[0]);
          end;
        ofType:
          begin
            NeedItems(1);
            F.Code[lCount].Num := TypeNo(lItems[0]);
          end;
        ofTypeVar:
          begin
            NeedItems(2);
            F.Code[lCount].Num := TypeNo(lItems[0]);
            SetLength(F.Code[lCount].Ops, 1);
            if not ParseVar(lItems[1], F.Code[lCount].Ops[0].Variable) then
              Fail('not a variable: ' + string(lItems[1]));
          end;
        ofJump:
          begin
            NeedItems(1);
            lTargets[lCount][0] := lItems[0];
          end;
        ofJumpV:
          begin
            NeedItems(2);
            lTargets[lCount][0] := lItems[0];
            SetLength(F.Code[lCount].Ops, 1);
            Value(0, 1);
          end;
        ofEH:
          begin
            NeedItems(4);
            for j := 0 to 3 do
              lTargets[lCount][j] := lItems[j];
          end;
      end;
      Inc(lCount);
    end;
    SetLength(F.Code, lCount);
    if (lCount > 0) and (Length(F.RawCode) > 0) then
      Fail('a body is instructions or .code, not both');
    for i := 0 to lCount - 1 do
      for j := 0 to 3 do
        if lTargets[i][j] <> '' then
        begin
          if lTargets[i][j] = 'null' then
          begin
            if F.Code[i].Code <> cm_puexh then
              Fail('only starteh takes null');
            Continue;
          end;
          k := lLabels.Find(lTargets[i][j]);
          if k < 0 then
          begin
            LineNo := Info.Line;
            Fail('unknown label ' + string(lTargets[i][j]));
          end;
          F.Code[i].Targets[j] := k;
        end;
  finally
    L.Free;
    lLabels.Free;
    FreeAndNil(Aliases);
    FreeAndNil(ArgMap);
  end;
end;

{ ; to the end of a line, but not in a string }
function StripComment(const S: AnsiString): AnsiString;
var
  i: Integer;
  lQuote: Boolean;
begin
  lQuote := False;
  i := 1;
  while i <= Length(S) do
  begin
    if lQuote then
    begin
      if S[i] = '\' then
        Inc(i)
      else if S[i] = '"' then
        lQuote := False;
    end
    else if S[i] = '"' then
      lQuote := True
    else if S[i] = ';' then
    begin
      Result := TrimA(Copy(S, 1, i - 1));
      Exit;
    end;
    Inc(i);
  end;
  Result := TrimA(S);
end;

procedure TAsm.Run(const Text: AnsiString);
var
  i, k, lStart, lFunc, ln: Integer;
  lKw, lEntry: AnsiString;
  L: TLine;
  lAttrs: TInts;   { the attribute lines before the element }
  lTypeLines, lGlobalLines: TInts;
  lTypeAttrs, lFuncAttrs: array of TInts;
  lHasVersion: Boolean;
  lBody: Integer;
  A: TIFPSAttributes;
begin
  { the lines }
  Lines := nil;
  lStart := 1;
  if Copy(Text, 1, 3) = #$EF#$BB#$BF then
    lStart := 4;
  for i := lStart to Length(Text) + 1 do
    if (i > Length(Text)) or (Text[i] = #10) then
    begin
      SetLength(Lines, Length(Lines) + 1);
      Lines[High(Lines)] := StripComment(Copy(Text, lStart, i - lStart));
      lStart := i + 1;
    end;
  L := TLine.Create;
  try
    { what holds for the whole file first }
    lHasVersion := False;
    for ln := 0 to High(Lines) do
    begin
      LineNo := ln;
      L.S := Lines[LineNo];
      L.P := 1;
      if Copy(L.S, 1, 1) <> '.' then
        Continue;
      L.P := 2;
      lKw := L.Token;
      if lKw = 'version' then
      begin
        if lHasVersion then
          Fail('a second .version');
        lHasVersion := True;
        S.Version := Cardinal(Num(Copy(L.S, L.P, MaxInt)));
        if (S.Version < IFPSLowBuild) or (S.Version > IFPSHighBuild) then
          Fail(Format('build %d is not one of %d to %d', [S.Version, IFPSLowBuild, IFPSHighBuild]));
      end
      else if lKw = 'nonx86' then
        S.ExtSize := 8
      else if lKw = 'unicode' then
        S.CharSize := 2
      else if lKw = 'importsize' then
        S.ImportSize := Cardinal(Num(Copy(L.S, L.P, MaxInt)));
    end;
    { the elements, with their attributes and bodies }
    lAttrs := nil;
    lTypeLines := nil;
    lGlobalLines := nil;
    lEntry := '';
    lBody := -1;
    for ln := 0 to High(Lines) do
    begin
      LineNo := ln;
      L.S := Lines[LineNo];
      L.P := 1;
      if L.S = '' then
        Continue;
      if L.S[1] = '[' then
      begin
        lBody := -1;
        SetLength(lAttrs, Length(lAttrs) + 1);
        lAttrs[High(lAttrs)] := LineNo;
        Continue;
      end;
      if L.S[1] <> '.' then
      begin
        if lBody < 0 then
          Fail('an instruction outside a function');
        Funcs[lBody].Last := LineNo;
        Continue;
      end;
      L.P := 2;
      lKw := L.Token;
      if (lKw = 'alias') or (lKw = 'define') or (lKw = 'code') then
      begin
        if lBody >= 0 then
          Funcs[lBody].Last := LineNo;
        if lKw <> 'define' then
        begin
          if lBody < 0 then
            Fail('.' + string(lKw) + ' outside a function');
          Continue;
        end;
        L.Skip;
        k := L.P;
        lKw := L.Token;
        if L.Peek = '(' then
          L.Group;
        lKw := Copy(L.S, k, L.P - k);
        SetLength(DefineText, Length(DefineText) + 1);
        DefineText[High(DefineText)] := TrimA(lKw);
        lKw := L.Token;
        if (lKw = '') or not L.AtEnd then
          Fail('.define value name');
        if Defines.Find(lKw) >= 0 then
          Fail('a second .define ' + string(lKw));
        Defines.Put(lKw, High(DefineText));
        Continue;
      end;
      lBody := -1;
      if (lKw <> 'type') and (lKw <> 'function') and (Length(lAttrs) > 0) then
        Fail('attributes belong to a .type or a .function');
      if lKw = 'type' then
      begin
        SetLength(lTypeLines, Length(lTypeLines) + 1);
        lTypeLines[High(lTypeLines)] := LineNo;
        SetLength(lTypeAttrs, Length(lTypeLines));
        lTypeAttrs[High(lTypeAttrs)] := lAttrs;
      end
      else if lKw = 'global' then
      begin
        SetLength(lGlobalLines, Length(lGlobalLines) + 1);
        lGlobalLines[High(lGlobalLines)] := LineNo;
      end
      else if lKw = 'function' then
      begin
        SetLength(Funcs, Length(Funcs) + 1);
        Funcs[High(Funcs)].Line := LineNo;
        Funcs[High(Funcs)].First := LineNo + 1;
        Funcs[High(Funcs)].Last := LineNo;
        SetLength(lFuncAttrs, Length(Funcs));
        lFuncAttrs[High(lFuncAttrs)] := lAttrs;
        lBody := High(Funcs);
      end
      else if lKw = 'entry' then
      begin
        if lEntry <> '' then
          Fail('a second .entry');
        lEntry := L.Token;
      end
      else if (lKw <> 'version') and (lKw <> 'nonx86') and (lKw <> 'unicode') and (lKw <> 'importsize') then
        Fail('unknown .' + string(lKw));
      lAttrs := nil;
    end;
    if Length(lAttrs) > 0 then
      Fail('attributes at the end');
    { the elements in order: what they refer to is there before them }
    for i := 0 to High(lTypeLines) do
    begin
      LineNo := lTypeLines[i];
      L.S := Lines[LineNo];
      L.P := 6;
      ParseType(L);
    end;
    CanonU32 := -1;
    for i := High(S.Types) downto 0 do
      if S.Types[i].BaseType = btU32 then
        CanonU32 := i;
    for i := 0 to High(lGlobalLines) do
    begin
      LineNo := lGlobalLines[i];
      L.S := Lines[LineNo];
      L.P := 8;
      ParseGlobal(L);
    end;
    for i := 0 to High(Funcs) do
      S.AddFunction(0);
    for i := 0 to High(Funcs) do
    begin
      LineNo := Funcs[i].Line;
      L.S := Lines[LineNo];
      L.P := 10;
      ParseFunc(L, i);
    end;
    for i := 0 to High(lTypeLines) do
    begin
      SetLength(A, Length(lTypeAttrs[i]));
      for k := 0 to High(A) do
      begin
        LineNo := lTypeAttrs[i][k];
        A[k] := ParseAttribute(Lines[LineNo]);
      end;
      if (Length(A) > 0) and (S.Version < 21) then
        Fail('attributes are there since build 21');
      S.Types[i].Attributes := A;
    end;
    for i := 0 to High(Funcs) do
    begin
      SetLength(A, Length(lFuncAttrs[i]));
      for k := 0 to High(A) do
      begin
        LineNo := lFuncAttrs[i][k];
        A[k] := ParseAttribute(Lines[LineNo]);
      end;
      S.Functions[i].Attributes := A;
      if Length(A) > 0 then
        S.Functions[i].Flags := S.Functions[i].Flags or 4;
    end;
    for lFunc := 0 to High(Funcs) do
      if S.Functions[lFunc].External then
      begin
        if Funcs[lFunc].Last >= Funcs[lFunc].First then
        begin
          LineNo := Funcs[lFunc].First;
          Fail('an external function has no body');
        end;
      end
      else
        Body(S.Functions[lFunc], Funcs[lFunc]);
    if lEntry <> '' then
      S.MainProc := FuncNo(lEntry);
  finally
    L.Free;
  end;
end;

function IFPSAssemble(const Text: AnsiString): TIFPSScript;
var
  A: TAsm;
begin
  Result := TIFPSScript.Create;
  A := TAsm.Create;
  try
    A.S := Result;
    A.Labels := TNameMap.Create;
    A.FLabels := TNameMap.Create;
    A.Defines := TNameMap.Create;
    A.Run(Text);
  except
    A.Labels.Free;
    A.FLabels.Free;
    A.Defines.Free;
    A.Free;
    Result.Free;
    raise;
  end;
  A.Labels.Free;
  A.FLabels.Free;
  A.Defines.Free;
  A.Free;
end;

end.
