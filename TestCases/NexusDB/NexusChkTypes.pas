unit NexusChkTypes;

{ Host types the RTTI call path must find: it looks a record result's type up by
  name in the extended RTTI, which only sees types of a unit's interface. }

interface

type
  TBigRec = packed record
    A, B, C, D: Integer;
  end;

var
  { kept alive: unreferenced type information does not reach the executable }
  KeepRtti: Pointer;

implementation

initialization
  KeepRtti := TypeInfo(TBigRec);
end.
