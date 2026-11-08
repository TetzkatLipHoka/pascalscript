{ x86_64 System V: classification of records up to 16 bytes, each eightbyte
  travels in a general purpose or in a SSE register. }
type
  TSysVClass = (scNone, scSse, scInt);
  TSysVClasses = array[0..1] of TSysVClass;


procedure SysVMark(var c: TSysVClasses; ofs, size: Integer; cl: TSysVClass);
var i: Integer;
begin
  for i := ofs div 8 to (ofs + size - 1) div 8 do
    if (i <= 1) and (c[i] <> scInt) then
      c[i] := cl;
end;

procedure SysVWalk(t: TPSTypeRec; ofs: Integer; var c: TSysVClasses);
var i, n: Integer; r: TPSTypeRec_Record; a: TPSTypeRec_StaticArray;
begin
  case t.BaseType of
    btRecord:
      begin
        r := TPSTypeRec_Record(t);
        for i := 0 to r.FieldTypes.Count - 1 do
          SysVWalk(TPSTypeRec(r.FieldTypes[i]),
            ofs + Integer(IPointer(r.RealFieldOffsets[i])), c);
      end;
    btStaticArray:
      begin
        a := TPSTypeRec_StaticArray(t);
        n := a.Size;
        for i := 0 to n - 1 do
          SysVWalk(a.ArrayType, ofs + i * Integer(a.ArrayType.RealSize), c);
      end;
    btSingle:
      SysVMark(c, ofs, 4, scSse);
    btDouble:
      SysVMark(c, ofs, 8, scSse);
  else
    SysVMark(c, ofs, t.RealSize, scInt);
  end;
end;


{ A field off its natural alignment -- a packed record's -- or an Extended makes a
  record of class MEMORY: it does not travel in registers }
function SysVAligned(t: TPSTypeRec; ofs: Integer): Boolean;
var i: Integer; r: TPSTypeRec_Record; a: TPSTypeRec_StaticArray;
begin
  Result := True;
  case t.BaseType of
    btRecord:
      begin
        r := TPSTypeRec_Record(t);
        for i := 0 to r.FieldTypes.Count - 1 do
          if not SysVAligned(TPSTypeRec(r.FieldTypes[i]), ofs + Integer(IPointer(r.RealFieldOffsets[i]))) then
          begin
            Result := False;
            Exit;
          end;
      end;
    btStaticArray:
      begin
        a := TPSTypeRec_StaticArray(t);
        for i := 0 to a.Size - 1 do
          if not SysVAligned(a.ArrayType, ofs + i * Integer(a.ArrayType.RealSize)) then
          begin
            Result := False;
            Exit;
          end;
      end;
    btExtended:
      Result := False;
  else
    if t.RealSize in [2, 4, 8] then
      Result := ofs mod Integer(t.RealSize) = 0;
  end;
end;

{ whether a record travels in registers: up to 16 bytes, every field aligned }
function SysVInRegisters(t: TPSTypeRec): Boolean;
begin
  Result := (t.RealSize <= 16) and SysVAligned(t, 0);
end;
