program P;
{$APPTYPE CONSOLE}
{$IF declared(UInt64)}
var u: UInt64;
{$IFEND}
begin
{$IF declared(UInt64)}
  u := High(UInt64);
  WriteLn(u);
  WriteLn(Low(UInt64));
{$ELSE}
  WriteLn('no UInt64');
{$IFEND}
end.
