{ Records a host and a script share, laid out alike since bytecode build 24: a record's fields on their alignment as
  the compiler of the host aligns them, a packed one without gaps. The host writes each field through a var parameter
  and reads them back from a const one; a field the script would see at another offset would come back wrong. }

type
  THAlign = record a: Byte; d: Double; c: Word; s: string; e: Byte; end;
  THAlignP = packed record a: Byte; i: Integer; w: Word; end;
  THAlignN = record b: Byte; r: THAlign; p: THAlignP; z: Byte; end;
  { an enumeration of four bytes ($Z4, MinEnumSize on the host's side) and a signed one with values: a field
    of either takes the size and the alignment Delphi gives it }
  {$Z4}
  THAZ4 = (hz0, hz1, hz2);
  {$Z1}
  THASigned = (hsm2 = -2, hs1 = 1);
  THAEnRec = record a: Byte; z: THAZ4; s: THASigned; b: Byte; end;
  {$IFDEF HOST2010UP}
  { registered from its RTTI: gaps after a and w }
  THAlignR = record a: Byte; i: Int64; w: Word; end;
  {$ENDIF}

procedure HA_Fill(var r: THAlign);
begin
  r.a := 7; r.d := 2.5; r.c := 513; r.s := 'host'; r.e := 9;
end;

function HA_Read(const r: THAlign): string;
begin
  Result := IntToStr(r.a) + '/' + IntToStr(Round(r.d * 100)) + '/' + IntToStr(r.c) + '/' + r.s + '/' + IntToStr(r.e);
end;

procedure HA_FillP(var r: THAlignP);
begin
  r.a := 3; r.i := 70000; r.w := 600;
end;

function HA_ReadP(const r: THAlignP): string;
begin
  Result := IntToStr(r.a) + '/' + IntToStr(r.i) + '/' + IntToStr(r.w);
end;

procedure HA_FillN(var r: THAlignN);
begin
  r.b := 1; HA_Fill(r.r); HA_FillP(r.p); r.z := 2;
end;

function HA_ReadN(const r: THAlignN): string;
begin
  Result := IntToStr(r.b) + '|' + HA_Read(r.r) + '|' + HA_ReadP(r.p) + '|' + IntToStr(r.z);
end;

procedure HA_FillE(var r: THAEnRec);
begin
  r.a := 1; r.z := hz2; r.s := hsm2; r.b := 9;
end;

function HA_ReadE(const r: THAEnRec): string;
begin
  Result := IntToStr(r.a) + '/' + IntToStr(Ord(r.z)) + '/' + IntToStr(Ord(r.s)) + '/' + IntToStr(r.b) + '/' +
    IntToStr(SizeOf(THAEnRec));
end;

function HA_Size: string;
begin
  Result := IntToStr(SizeOf(THAlign)) + '/' + IntToStr(SizeOf(THAlignP)) + '/' + IntToStr(SizeOf(THAlignN));
end;

{$IFDEF HOST2010UP}
procedure HA_FillR(var r: THAlignR);
begin
  r.a := 5; r.i := 5000000000; r.w := 700;
end;

function HA_ReadR(const r: THAlignR): string;
begin
  Result := IntToStr(r.a) + '/' + IntToStr(r.i) + '/' + IntToStr(r.w);
end;
{$ENDIF}

procedure HA_Comp(Sender: TPSPascalCompiler);
begin
  CompLibs(Sender);
  Sender.AddTypeS('THALIGN', 'record a: Byte; d: Double; c: Word; s: string; e: Byte; end');
  Sender.AddTypeS('THALIGNP', 'packed record a: Byte; i: Integer; w: Word; end');
  Sender.AddTypeS('THALIGNN', 'record b: Byte; r: THAlign; p: THAlignP; z: Byte; end');
  Sender.AddDelphiFunction('procedure HA_Fill(var r: THAlign)');
  Sender.AddDelphiFunction('function HA_Read(const r: THAlign): string');
  Sender.AddDelphiFunction('procedure HA_FillP(var r: THAlignP)');
  Sender.AddDelphiFunction('function HA_ReadP(const r: THAlignP): string');
  Sender.AddDelphiFunction('procedure HA_FillN(var r: THAlignN)');
  Sender.AddDelphiFunction('function HA_ReadN(const r: THAlignN): string');
  Sender.AddDelphiFunction('function HA_Size: string');
  Sender.MinEnumSize := 4;
  Sender.AddTypeS('THAZ4', '(hz0, hz1, hz2)');
  Sender.MinEnumSize := 1;
  Sender.AddTypeS('THASIGNED', '(hsm2 = -2, hs1 = 1)');
  Sender.AddTypeS('THAENREC', 'record a: Byte; z: THAZ4; s: THASigned; b: Byte; end');
  Sender.AddDelphiFunction('procedure HA_FillE(var r: THAEnRec)');
  Sender.AddDelphiFunction('function HA_ReadE(const r: THAEnRec): string');
  Sender.ScopedEnums := True;
  Sender.AddTypeS('THASCOPED', '(Left, Right)');
  Sender.ScopedEnums := False;
  {$IFDEF HOST2010UP}
  Sender.AddType(TypeInfo(THAlignR));
  Sender.AddDelphiFunction('procedure HA_FillR(var r: THAlignR)');
  Sender.AddDelphiFunction('function HA_ReadR(const r: THAlignR): string');
  {$ENDIF}
end;

procedure HA_Exec(Exec: TPSExec);
begin
  ExecLibs(Exec);
  Exec.RegisterDelphiFunction(@HA_Fill, 'HA_FILL', cdRegister);
  Exec.RegisterDelphiFunction(@HA_Read, 'HA_READ', cdRegister);
  Exec.RegisterDelphiFunction(@HA_FillP, 'HA_FILLP', cdRegister);
  Exec.RegisterDelphiFunction(@HA_ReadP, 'HA_READP', cdRegister);
  Exec.RegisterDelphiFunction(@HA_FillN, 'HA_FILLN', cdRegister);
  Exec.RegisterDelphiFunction(@HA_ReadN, 'HA_READN', cdRegister);
  Exec.RegisterDelphiFunction(@HA_Size, 'HA_SIZE', cdRegister);
  Exec.RegisterDelphiFunction(@HA_FillE, 'HA_FILLE', cdRegister);
  Exec.RegisterDelphiFunction(@HA_ReadE, 'HA_READE', cdRegister);
  {$IFDEF HOST2010UP}
  Exec.RegisterDelphiFunction(@HA_FillR, 'HA_FILLR', cdRegister);
  Exec.RegisterDelphiFunction(@HA_ReadR, 'HA_READR', cdRegister);
  {$ENDIF}
end;

procedure Sec_hostalign;
begin
  Section('hostalign', HA_Comp, HA_Exec);
  { the script's sizes are the host's }
  T('sizes', 'var r: THAlign; p: THAlignP; n: THAlignN; begin RS(IntToStr(SizeOf(r)) + ''/'' + IntToStr(SizeOf(p)) + ''/'' +' +
    ' IntToStr(SizeOf(n))); RS(HA_Size); end.', {$IFDEF CPUX64}'40/7/56,40/7/56'{$ELSE}'32/7/48,32/7/48'{$ENDIF});
  T('aligned record from the host', 'var r: THAlign; begin HA_Fill(r); RI(r.a); RF(r.d); RI(r.c); RS(r.s); RI(r.e); end.',
    '7,2.5,513,host,9');
  T('aligned record to the host', 'var r: THAlign; begin r.a := 1; r.d := 0.5; r.c := 2; r.s := ''x''; r.e := 3; RS(HA_Read(r)); end.',
    '1/50/2/x/3');
  T('packed record from the host', 'var p: THAlignP; begin HA_FillP(p); RI(p.a); RI(p.i); RI(p.w); end.', '3,70000,600');
  T('packed record to the host', 'var p: THAlignP; begin p.a := 4; p.i := -5; p.w := 6; RS(HA_ReadP(p)); end.', '4/-5/6');
  T('nested records from the host', 'var n: THAlignN; begin HA_FillN(n); RI(n.b); RF(n.r.d); RS(n.r.s); RI(n.r.e); RI(n.p.i); RI(n.z); end.',
    '1,2.5,host,9,70000,2');
  T('nested records to the host', 'var n: THAlignN; begin n.b := 8; n.r.a := 1; n.r.d := 0.25; n.r.c := 2; n.r.s := ''y''; n.r.e := 3;' +
    ' n.p.a := 4; n.p.i := 5; n.p.w := 6; n.z := 9; RS(HA_ReadN(n)); end.', '8|1/25/2/y/3|4/5/6|9');
  T('enumerations of four bytes and signed from the host', 'var r: THAEnRec; begin HA_FillE(r); RI(r.a); RI(Ord(r.z));' +
    ' RI(Ord(r.s)); RI(r.b); RI(SizeOf(r)); end.', '1,2,-2,9,12');
  T('enumerations of four bytes and signed to the host', 'var r: THAEnRec; begin r.a := 3; r.z := hz1; r.s := hs1; r.b := 4;' +
    ' RS(HA_ReadE(r)); r.s := hsm2; RS(HA_ReadE(r)); end.', '3/1/1/4/12,3/1/-2/4/12');
  T('a scoped enumeration of the host', 'var x: THAScoped; begin x := THAScoped.Right; RI(Ord(x)); end.', '1');
  T('a scoped member of the host alone', 'begin RI(Ord(Right)); end.', '#C:ecUnknownIdentifier@1:14');
  {$IFDEF HOST2010UP}
  T('record from RTTI', 'var r: THAlignR; begin HA_FillR(r); RI(r.a); RS(IntToStr(r.i)); RI(r.w); r.w := r.w + 1; RS(HA_ReadR(r));' +
    ' RI(SizeOf(r)); end.', '5,5000000000,700,5/5000000000/701,24');
  {$ENDIF}
end;
