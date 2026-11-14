unit IFPSFloat;

{ Floating point numbers as decimal text and back, exact and alike on every compiler: the shortest decimal that
  reads back to the same bits, and a reader that rounds to nearest even. Single (4), Double (8) and the 80 bits
  of x86 Extended (10), also where the compiler has no such type (Win64). A small integer of 32-bit words does
  the arithmetic; nothing goes through the run-time library's floats. }

{$IFDEF FPC}{$MODE DELPHI}{$ENDIF}
{$R-}{$Q-}

interface

{ the shortest decimal of the bits (Kind 4, 8 or 10) that reads back to them; '' for NaN and infinity }
function IFPSFloatToStr(const Bits; Kind: Integer): AnsiString;
{ the bits nearest to the decimal; False for no decimal or one too large for the kind }
function IFPSStrToFloat(const S: AnsiString; var Bits; Kind: Integer): Boolean;
{ an unsigned 64-bit number of two words, as decimal and back }
function IFPSU64ToStr(Lo, Hi: Cardinal): AnsiString;
function IFPSStrToU64(const S: AnsiString; var Lo, Hi: Cardinal): Boolean;

implementation

uses
  SysUtils;

type
  TBig = array of Cardinal;   { little endian, no leading zero words; empty is 0 }

procedure Norm(var A: TBig);
var
  lLen: Integer;
begin
  lLen := Length(A);
  while (lLen > 0) and (A[lLen - 1] = 0) do
    Dec(lLen);
  SetLength(A, lLen);
end;

{ A := A * M + Add, M and Add below 2^31 }
procedure MulAdd(var A: TBig; M, Add: Cardinal);
var
  i: Integer;
  c: Int64;
begin
  c := Add;
  for i := 0 to High(A) do
  begin
    c := Int64(A[i]) * M + c;
    A[i] := Cardinal(c and $FFFFFFFF);
    c := c shr 32;
  end;
  if c <> 0 then
  begin
    SetLength(A, Length(A) + 1);
    A[High(A)] := Cardinal(c);
  end;
end;

{ A := A * Base^Count, Base 5 or 10 }
procedure MulPow(var A: TBig; Base, Count: Integer);
var
  lChunk, lSteps, i: Cardinal;
begin
  if Base = 5 then
  begin
    lChunk := 1220703125;   { 5^13 }
    lSteps := 13;
  end
  else
  begin
    lChunk := 1000000000;
    lSteps := 9;
  end;
  while Count >= Integer(lSteps) do
  begin
    MulAdd(A, lChunk, 0);
    Dec(Count, lSteps);
  end;
  lChunk := 1;
  for i := 1 to Count do
    lChunk := lChunk * Cardinal(Base);
  MulAdd(A, lChunk, 0);
end;

{ A := A div D, the remainder as result; D below 2^31 }
function DivMod(var A: TBig; D: Cardinal): Cardinal;
var
  i: Integer;
  r: Int64;
begin
  r := 0;
  for i := High(A) downto 0 do
  begin
    r := r shl 32 + Int64(A[i]);
    A[i] := Cardinal(r div D);
    r := r mod D;
  end;
  Norm(A);
  Result := Cardinal(r);
end;

function ShlBig(const A: TBig; Count: Integer): TBig;
var
  w, b, i: Integer;
begin
  Result := nil;
  if Length(A) = 0 then
    Exit;
  w := Count div 32;
  b := Count mod 32;
  SetLength(Result, Length(A) + w + 1);
  for i := 0 to High(Result) do
    Result[i] := 0;
  for i := 0 to High(A) do
  begin
    Result[i + w] := Result[i + w] or (A[i] shl b);
    if b > 0 then
      Result[i + w + 1] := A[i] shr (32 - b);
  end;
  Norm(Result);
end;

function ShrBig(const A: TBig; Count: Integer): TBig;
var
  w, b, i: Integer;
begin
  Result := nil;
  w := Count div 32;
  b := Count mod 32;
  if w >= Length(A) then
    Exit;
  SetLength(Result, Length(A) - w);
  for i := 0 to High(Result) do
  begin
    Result[i] := A[i + w] shr b;
    if (b > 0) and (i + w + 1 <= High(A)) then
      Result[i] := Result[i] or (A[i + w + 1] shl (32 - b));
  end;
  Norm(Result);
end;

function Cmp(const A, B: TBig): Integer;
var
  i: Integer;
begin
  if Length(A) <> Length(B) then
  begin
    if Length(A) > Length(B) then
      Result := 1
    else
      Result := -1;
    Exit;
  end;
  for i := High(A) downto 0 do
    if A[i] <> B[i] then
    begin
      if A[i] > B[i] then
        Result := 1
      else
        Result := -1;
      Exit;
    end;
  Result := 0;
end;

{ A := A - B, A not below B }
procedure Sub(var A: TBig; const B: TBig);
var
  i: Integer;
  c: Int64;
begin
  c := 0;
  for i := 0 to High(A) do
  begin
    c := Int64(A[i]) - c;
    if i <= High(B) then
      c := c - Int64(B[i]);
    if c < 0 then
    begin
      A[i] := Cardinal(c + 4294967296);
      c := 1;
    end
    else
    begin
      A[i] := Cardinal(c);
      c := 0;
    end;
  end;
  Norm(A);
end;

function BitLen(const A: TBig): Integer;
var
  t: Cardinal;
begin
  Result := 0;
  if Length(A) = 0 then
    Exit;
  Result := High(A) * 32;
  t := A[High(A)];
  while t <> 0 do
  begin
    Inc(Result);
    t := t shr 1;
  end;
end;

function Bit(const A: TBig; I: Integer): Boolean;
begin
  Result := (I >= 0) and (I div 32 <= High(A)) and ((A[I div 32] shr (I mod 32)) and 1 <> 0);
end;

function Digits(V: Cardinal; aWidth: Integer): AnsiString;
begin
  Result := '';
  repeat
    Result := AnsiChar(Ord('0') + V mod 10) + Result;
    V := V div 10;
  until V = 0;
  while Length(Result) < aWidth do
    Result := '0' + Result;
end;

function ToDec(const A: TBig): AnsiString;
var
  lRest: TBig;
  r: Cardinal;
begin
  lRest := Copy(A, 0, Length(A));
  Result := '';
  if Length(lRest) = 0 then
    Result := '0';
  while Length(lRest) > 0 do
  begin
    r := DivMod(lRest, 1000000000);
    if Length(lRest) > 0 then
      Result := Digits(r, 9) + Result
    else
      Result := Digits(r, 1) + Result;
  end;
end;

{ the float's sign, M and E of its value M * 2^E; False for NaN and infinity }
function Decompose(const Bits; Kind: Integer; var Neg: Boolean; var M: TBig; var E: Integer): Boolean;
var
  b: array[0..9] of Byte;
  lo, hi: Cardinal;
  ex: Integer;
begin
  Result := False;
  Move(Bits, b, Kind);
  lo := 0;
  hi := 0;
  case Kind of
    4:
      begin
        Move(b[0], lo, 4);
        Neg := lo shr 31 <> 0;
        ex := (lo shr 23) and $FF;
        lo := lo and $7FFFFF;
        if ex = $FF then
          Exit;
        if ex = 0 then
          E := -149
        else
        begin
          lo := lo or $800000;
          E := ex - 150;
        end;
      end;
    8:
      begin
        Move(b[0], lo, 4);
        Move(b[4], hi, 4);
        Neg := hi shr 31 <> 0;
        ex := (hi shr 20) and $7FF;
        hi := hi and $FFFFF;
        if ex = $7FF then
          Exit;
        if ex = 0 then
          E := -1074
        else
        begin
          hi := hi or $100000;
          E := ex - 1075;
        end;
      end;
  else
    begin
      Move(b[0], lo, 4);
      Move(b[4], hi, 4);
      Neg := b[9] and $80 <> 0;
      ex := b[8] or (b[9] and $7F) shl 8;
      if ex = $7FFF then
        Exit;
      if ex = 0 then
        E := -16445
      else
        E := ex - 16446;
    end;
  end;
  SetLength(M, 2);
  M[0] := lo;
  M[1] := hi;
  Norm(M);
  Result := True;
end;

{ Neg, M * 2^E, M below 2^P, to the bits; M of P bits is a normal number }
procedure Compose(Neg: Boolean; const M: TBig; E, Kind: Integer; var Bits);
var
  b: array[0..9] of Byte;
  lo, hi, ex, lSign: Cardinal;
begin
  lo := 0;
  hi := 0;
  if Length(M) > 0 then
    lo := M[0];
  if Length(M) > 1 then
    hi := M[1];
  lSign := Cardinal(Ord(Neg));
  case Kind of
    4:
      begin
        ex := 0;
        if BitLen(M) = 24 then
          ex := Cardinal(E + 150);
        lo := (lo and $7FFFFF) or (ex shl 23) or (lSign shl 31);
        Move(lo, b[0], 4);
      end;
    8:
      begin
        ex := 0;
        if BitLen(M) = 53 then
          ex := Cardinal(E + 1075);
        hi := (hi and $FFFFF) or (ex shl 20) or (lSign shl 31);
        Move(lo, b[0], 4);
        Move(hi, b[4], 4);
      end;
  else
    begin
      ex := 0;
      if BitLen(M) = 64 then
        ex := Cardinal(E + 16446);
      Move(lo, b[0], 4);
      Move(hi, b[4], 4);
      b[8] := Byte(ex and $FF);
      b[9] := Byte(((ex shr 8) and $7F) or (lSign shl 7));
    end;
  end;
  Move(b, Bits, Kind);
end;

procedure Limits(Kind: Integer; var P, EminLsb, EmaxMsb, MaxDigits: Integer);
begin
  case Kind of
    4:
      begin
        P := 24;
        EminLsb := -149;
        EmaxMsb := 127;
        MaxDigits := 9;
      end;
    8:
      begin
        P := 53;
        EminLsb := -1074;
        EmaxMsb := 1023;
        MaxDigits := 17;
      end;
  else
    begin
      P := 64;
      EminLsb := -16445;
      EmaxMsb := 16383;
      MaxDigits := 21;
    end;
  end;
end;

{ the decimal: sign, digits as a number N, the value N * 10^DExp; False for no decimal }
function ParseDec(const S: AnsiString; var Neg: Boolean; var N: TBig; var DExp: Integer): Boolean;
var
  i, lExp, lDigits: Integer;
  lPoint, lExpNeg: Boolean;
begin
  Result := False;
  N := nil;
  DExp := 0;
  i := 1;
  Neg := (Length(S) > 0) and (S[1] = '-');
  if (Length(S) > 0) and (S[1] in ['-', '+']) then
    Inc(i);
  lPoint := False;
  lDigits := 0;
  while i <= Length(S) do
  begin
    if S[i] in ['0'..'9'] then
    begin
      MulAdd(N, 10, Ord(S[i]) - Ord('0'));
      Inc(lDigits);
      if lPoint then
        Dec(DExp);
    end
    else if (S[i] = '.') and not lPoint then
      lPoint := True
    else
      Break;
    Inc(i);
  end;
  Norm(N);
  if lDigits = 0 then
    Exit;
  if (i <= Length(S)) and (S[i] in ['e', 'E']) then
  begin
    Inc(i);
    lExpNeg := (i <= Length(S)) and (S[i] = '-');
    if (i <= Length(S)) and (S[i] in ['-', '+']) then
      Inc(i);
    if i > Length(S) then
      Exit;
    lExp := 0;
    while (i <= Length(S)) and (S[i] in ['0'..'9']) do
    begin
      if lExp < 1000000 then
        lExp := lExp * 10 + Ord(S[i]) - Ord('0');
      Inc(i);
    end;
    if lExpNeg then
      lExp := -lExp;
    Inc(DExp, lExp);
  end;
  Result := i > Length(S);
end;

{ N * 10^DExp rounded to nearest even as M * 2^E, M below 2^P; False when too large }
function MakeFloat(const N: TBig; DExp, P, EminLsb, EmaxMsb: Integer; var M: TBig; var E: Integer): Boolean;
var
  lNum, lDen, q, lShifted: TBig;
  k, s, L, t, i: Integer;
  lRound, lSticky: Boolean;
begin
  Result := True;
  M := nil;
  E := EminLsb;
  if Length(N) = 0 then
    Exit;
  { far outside every kind: no need to build huge numbers }
  if DExp > 5000 then
  begin
    Result := False;
    Exit;
  end;
  if DExp < -5000 - Length(N) * 10 then
    Exit;
  lNum := Copy(N, 0, Length(N));
  SetLength(lDen, 1);
  lDen[0] := 1;
  if DExp >= 0 then
    MulPow(lNum, 10, DExp)
  else
    MulPow(lDen, 10, -DExp);
  k := BitLen(lNum) - BitLen(lDen);
  s := P + 2 - k;
  if s >= 0 then
    lNum := ShlBig(lNum, s)
  else
    lDen := ShlBig(lDen, -s);
  { the quotient has P + 2 or P + 3 bits; lNum becomes the remainder }
  q := nil;
  for i := P + 3 downto 0 do
  begin
    lShifted := ShlBig(lDen, i);
    if Cmp(lNum, lShifted) >= 0 then
    begin
      Sub(lNum, lShifted);
      if Length(q) <= i div 32 then
        SetLength(q, i div 32 + 1);
      q[i div 32] := q[i div 32] or (Cardinal(1) shl (i mod 32));
    end;
  end;
  Norm(q);
  lSticky := Length(lNum) > 0;
  L := BitLen(q);
  t := L - P;
  E := t - s;
  if E < EminLsb then
  begin
    Inc(t, EminLsb - E);
    E := EminLsb;
  end;
  lRound := Bit(q, t - 1);
  for i := 0 to t - 2 do
    if Bit(q, i) then
      lSticky := True;
  M := ShrBig(q, t);
  if lRound and (lSticky or Bit(M, 0)) then
  begin
    MulAdd(M, 1, 1);
    if BitLen(M) > P then
    begin
      M := ShrBig(M, 1);
      Inc(E);
    end;
  end;
  if (Length(M) > 0) and (E + BitLen(M) - 1 > EmaxMsb) then
    Result := False;
end;

function IFPSStrToFloat(const S: AnsiString; var Bits; Kind: Integer): Boolean;
var
  lNeg: Boolean;
  N, M: TBig;
  lDExp, E, P, EminLsb, EmaxMsb, lMax: Integer;
begin
  Limits(Kind, P, EminLsb, EmaxMsb, lMax);
  Result := ParseDec(S, lNeg, N, lDExp) and MakeFloat(N, lDExp, P, EminLsb, EmaxMsb, M, E);
  if Result then
    Compose(lNeg, M, E, Kind, Bits);
end;

{ D * 10^DExp as text: plain from 1E-6 to 1E21, else with an exponent }
function Format10(const D: AnsiString; DExp: Integer): AnsiString;
var
  lLen, lPoint: Integer;
begin
  lLen := Length(D);
  lPoint := lLen + DExp;   { digits before the point }
  if (DExp >= 0) and (lPoint <= 21) then
    Result := D + Copy(Digits(0, DExp + 1), 2, DExp)
  else if (lPoint > 0) and (lPoint <= 21) then
    Result := Copy(D, 1, lPoint) + '.' + Copy(D, lPoint + 1, lLen)
  else if (lPoint <= 0) and (lPoint > -6) then
    Result := '0.' + Copy(Digits(0, 1 - lPoint), 2, -lPoint) + D
  else
  begin
    Result := Copy(D, 1, 1);
    if lLen > 1 then
      Result := Result + '.' + Copy(D, 2, lLen);
    if lPoint - 1 < 0 then
      Result := Result + 'E-' + Digits(Cardinal(1 - lPoint), 1)
    else
      Result := Result + 'E' + Digits(Cardinal(lPoint - 1), 1);
  end;
end;

function IFPSFloatToStr(const Bits; Kind: Integer): AnsiString;
var
  lNeg: Boolean;
  M, lExact: TBig;
  E, lDExp, P, EminLsb, EmaxMsb, lMax, lLo, lHi, lMid: Integer;
  D: AnsiString;

  { D to aDigits digits, rounded half to even, signed }
  function Candidate(aDigits: Integer): AnsiString;
  var
    i, k, lLen: Integer;
    lUp: Boolean;
  begin
    lLen := Length(D);
    if lLen <= aDigits then
    begin
      Result := D;
      k := lDExp;
    end
    else
    begin
      Result := Copy(D, 1, aDigits);
      k := lDExp + (lLen - aDigits);
      lUp := D[aDigits + 1] > '5';
      if D[aDigits + 1] = '5' then
      begin
        lUp := Odd(Ord(Result[aDigits]));
        for i := aDigits + 2 to lLen do
          if D[i] <> '0' then
            lUp := True;
      end;
      if lUp then
      begin
        i := aDigits;
        while (i > 0) and (Result[i] = '9') do
        begin
          Result[i] := '0';
          Dec(i);
        end;
        if i = 0 then
          Result := '1' + Result
        else
          Result[i] := AnsiChar(Ord(Result[i]) + 1);
      end;
    end;
    { trailing zeros go into the exponent }
    while (Length(Result) > 1) and (Result[Length(Result)] = '0') do
    begin
      SetLength(Result, Length(Result) - 1);
      Inc(k);
    end;
    Result := Format10(Result, k);
    if lNeg then
      Result := '-' + Result;
  end;

  function ReadsBack(const S: AnsiString): Boolean;
  var
    b: array[0..9] of Byte;
  begin
    Result := IFPSStrToFloat(S, b, Kind) and CompareMem(@b, @Bits, Kind);
  end;

begin
  Result := '';
  if not Decompose(Bits, Kind, lNeg, M, E) then
    Exit;
  Limits(Kind, P, EminLsb, EmaxMsb, lMax);
  if Length(M) = 0 then
  begin
    Result := '0';
    if lNeg then
      Result := '-0';
    Exit;
  end;
  { the exact decimal: M * 2^E = D * 10^lDExp }
  if E >= 0 then
  begin
    lExact := ShlBig(M, E);
    lDExp := 0;
  end
  else
  begin
    lExact := Copy(M, 0, Length(M));
    MulPow(lExact, 5, -E);
    lDExp := E;
  end;
  D := ToDec(lExact);
  { more digits read back at least as well as fewer: the fewest by halving; none for an unnormal Extended }
  if not ReadsBack(Candidate(lMax)) then
    Exit;
  lLo := 1;
  lHi := lMax;
  while lLo < lHi do
  begin
    lMid := (lLo + lHi) div 2;
    if ReadsBack(Candidate(lMid)) then
      lHi := lMid
    else
      lLo := lMid + 1;
  end;
  Result := Candidate(lLo);
end;

function IFPSU64ToStr(Lo, Hi: Cardinal): AnsiString;
var
  A: TBig;
begin
  SetLength(A, 2);
  A[0] := Lo;
  A[1] := Hi;
  Norm(A);
  Result := ToDec(A);
end;

function IFPSStrToU64(const S: AnsiString; var Lo, Hi: Cardinal): Boolean;
var
  i: Integer;
  A: TBig;
begin
  Result := False;
  A := nil;
  if S = '' then
    Exit;
  for i := 1 to Length(S) do
  begin
    if not (S[i] in ['0'..'9']) or (Length(A) > 2) then
      Exit;
    MulAdd(A, 10, Ord(S[i]) - Ord('0'));
    Norm(A);
  end;
  if Length(A) > 2 then
    Exit;
  SetLength(A, 2);
  Lo := A[0];
  Hi := A[1];
  Result := True;
end;

end.
