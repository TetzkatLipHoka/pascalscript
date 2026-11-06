program P2;
{$APPTYPE CONSOLE}
var u: UInt64; i: Int64;
begin
  u := not UInt64(0);
  i := Int64(u);
  WriteLn(i);
  u := UInt64(-1);
  WriteLn(Int64(u));
end.
