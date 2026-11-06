program Probe;
{$APPTYPE CONSOLE}
uses Windows;
var p: PWideChar; f: Pointer;
begin
  f := GetProcAddress(0, p);
  if f = nil then WriteLn('nil');
end.
