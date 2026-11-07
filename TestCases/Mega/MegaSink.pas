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
begin
  { locale independent, and rounded where the platforms' Extended differ least; Free Pascal writes +Inf and Nan }
  Add(UpperCase(StringReplace(StringReplace(FloatToStrF(v, ffGeneral, 15, 0), ',', '.', []), '+Inf', 'INF', [])));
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

end.
