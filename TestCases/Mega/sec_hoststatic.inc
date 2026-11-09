{ Static members of a host's types, as Delphi has them: a class function ... static, a class property, a class var.
  Each is a routine of the name TYPE.NAME, a class property's setter TYPE.NAME@, which the host binds as any other
  routine; a script names them through the type, a value of it, a descendant or a with. Plain routines stand in for
  them here, so that Delphi 7 runs the section too; from Delphi 2010 and on FPC some are the static methods of a
  class and a record themselves, bound directly. }

{$IFDEF FPC}{$DEFINE HST_NATIVE}{$ENDIF}
{$IFDEF HOST2010UP}{$DEFINE HST_NATIVE}{$ENDIF}

type
  THSt = class(TObject)
  end;
  THSt2 = class(THSt)
  end;
  THStRec = record a: Integer; end;
  {$IFDEF HST_NATIVE}
  THStNative = class(TObject)
  private
    class var FN: Integer;
  public
    class function Twice(x: Integer): Integer; static;
    class function Join(const a, b: string): string; static;
    class function GetN: Integer; static;
    class procedure SetN(const Value: Integer); static;
    class property N: Integer read GetN write SetN;
  end;
  THStRecN = record
    a: Integer;
    class function Make(x: Integer): THStRecN; static;
  end;
  {$ENDIF}

var
  GHStCount: Integer;
  GHStTag: string;
  GHStNoStatic: string;

function HSt_Twice(x: Integer): Integer; begin Result := 2 * x; end;
function HSt_Join(const a, b: string): string; begin Result := a + '+' + b; end;
procedure HSt_Bump; begin Inc(GHStCount); end;
function HSt_New: THSt; begin Result := THSt.Create; end;
function HSt_GetCount: Integer; begin Result := GHStCount; end;
procedure HSt_SetCount(const Value: Integer); begin GHStCount := Value; end;
function HSt_GetTag: string; begin Result := GHStTag; end;
procedure HSt_SetTag(const Value: string); begin GHStTag := Value; end;
function HSt_RO: Integer; begin Result := 42; end;
procedure HSt_WO(const Value: Integer); begin GHStCount := Value * 10; end;
function HSt_OverI(x: Integer): string; begin Result := 'I' + IntToStr(x); end;
function HSt_OverS(const x: string): string; begin Result := 'S' + x; end;
function HStRec_Make(x: Integer): THStRec; begin Result.a := x; end;
function HSt_NoStatic: string; begin Result := GHStNoStatic; end;

{$IFDEF HST_NATIVE}
class function THStNative.Twice(x: Integer): Integer; begin Result := 2 * x; end;
class function THStNative.Join(const a, b: string): string; begin Result := a + '+' + b; end;
class function THStNative.GetN: Integer; begin Result := FN; end;
class procedure THStNative.SetN(const Value: Integer); begin FN := Value; end;
class function THStRecN.Make(x: Integer): THStRecN; begin Result.a := x; end;
{$ENDIF}

procedure HSt_Comp(Sender: TPSPascalCompiler);
begin
  CompLibs(Sender);
  Sender.AddClassN(Sender.FindClass('TOBJECT'), 'THST');
  Sender.AddClassN(Sender.FindClass('THST'), 'THST2');
  Sender.AddTypeS('THSTREC', 'record a: Integer; end');
  Sender.AddDelphiFunction('class function THSt.Twice(x: Integer): Integer; static');
  Sender.AddDelphiFunction('class function THSt.Join(const a, b: string): string; static');
  Sender.AddDelphiFunction('class procedure THSt.Bump; static');
  Sender.AddDelphiFunction('class function THSt.New: THSt; static');
  Sender.AddClassProperty('THSt', 'Count', 'Integer', iptRW);
  Sender.AddClassProperty('THSt', 'Tag', 'string', iptRW);
  Sender.AddClassProperty('THSt', 'RO', 'Integer', iptR);
  Sender.AddClassProperty('THSt', 'WO', 'Integer', iptW);
  Sender.AddDelphiFunction('class function THSt.Over(x: Integer): string; static; overload');
  Sender.AddDelphiFunction('class function THSt.Over(const x: string): string; static; overload');
  Sender.AddDelphiFunction('class function THStRec.Make(x: Integer): THStRec; static');
  Sender.AddClassProperty('THStRec', 'P', 'Integer', iptRW);
  Sender.AddDelphiFunction('function HSt_NoStatic: string');
  { a class method without static has a Self, which the routine has not: refused }
  try
    Sender.AddDelphiFunction('class function THSt.NoStatic: Integer');
    GHStNoStatic := 'accepted';
  except
    GHStNoStatic := 'refused';
  end;
  {$IFDEF HST_NATIVE}
  Sender.AddClassN(Sender.FindClass('TOBJECT'), 'THSTNATIVE');
  Sender.AddDelphiFunction('class function THStNative.Twice(x: Integer): Integer; static');
  Sender.AddDelphiFunction('class function THStNative.Join(const a, b: string): string; static');
  Sender.AddClassProperty('THStNative', 'N', 'Integer', iptRW);
  Sender.AddTypeS('THSTRECN', 'record a: Integer; end');
  Sender.AddDelphiFunction('class function THStRecN.Make(x: Integer): THStRecN; static');
  {$ENDIF}
end;

procedure HSt_Exec(Exec: TPSExec);
begin
  ExecLibs(Exec);
  Exec.RegisterDelphiFunction(@HSt_Twice, 'THST.TWICE', cdRegister);
  Exec.RegisterDelphiFunction(@HSt_Join, 'THST.JOIN', cdRegister);
  Exec.RegisterDelphiFunction(@HSt_Bump, 'THST.BUMP', cdRegister);
  Exec.RegisterDelphiFunction(@HSt_New, 'THST.NEW', cdRegister);
  Exec.RegisterDelphiFunction(@HSt_GetCount, 'THST.COUNT', cdRegister);
  Exec.RegisterDelphiFunction(@HSt_SetCount, 'THST.COUNT@', cdRegister);
  Exec.RegisterDelphiFunction(@HSt_GetTag, 'THST.TAG', cdRegister);
  Exec.RegisterDelphiFunction(@HSt_SetTag, 'THST.TAG@', cdRegister);
  Exec.RegisterDelphiFunction(@HSt_RO, 'THST.RO', cdRegister);
  Exec.RegisterDelphiFunction(@HSt_WO, 'THST.WO@', cdRegister);
  Exec.RegisterDelphiFunction(@HSt_OverI, 'THST.OVER', cdRegister);
  Exec.RegisterDelphiFunction(@HSt_OverS, 'THST.OVER$2', cdRegister);
  Exec.RegisterDelphiFunction(@HStRec_Make, 'THSTREC.MAKE', cdRegister);
  Exec.RegisterDelphiFunction(@HSt_GetCount, 'THSTREC.P', cdRegister);
  Exec.RegisterDelphiFunction(@HSt_SetCount, 'THSTREC.P@', cdRegister);
  Exec.RegisterDelphiFunction(@HSt_NoStatic, 'HST_NOSTATIC', cdRegister);
  {$IFDEF HST_NATIVE}
  Exec.RegisterDelphiFunction(@THStNative.Twice, 'THSTNATIVE.TWICE', cdRegister);
  Exec.RegisterDelphiFunction(@THStNative.Join, 'THSTNATIVE.JOIN', cdRegister);
  Exec.RegisterDelphiFunction(@THStNative.GetN, 'THSTNATIVE.N', cdRegister);
  Exec.RegisterDelphiFunction(@THStNative.SetN, 'THSTNATIVE.N@', cdRegister);
  Exec.RegisterDelphiFunction(@THStRecN.Make, 'THSTRECN.MAKE', cdRegister);
  {$ENDIF}
end;

procedure Sec_hoststatic;
begin
  Section('hoststatic', HSt_Comp, HSt_Exec);
  T('through the type', 'begin RI(THSt.Twice(3)); RS(THSt.Join(''a'', ''b'')); end.', '6,a+b');
  T('a procedure', 'begin THSt.Count := 0; THSt.Bump; THSt.Bump; RI(THSt.Count); end.', '2');
  T('through a value', 'var o: THSt; begin o := THSt.New; RI(o.Twice(4)); o.Free; end.', '8');
  T('through nil', 'var o: THSt; begin o := nil; RI(o.Twice(5)); end.', '10');
  T('through a descendant', 'var b: THSt2; begin RI(THSt2.Twice(6)); b := nil; RI(b.Twice(7)); end.', '12,14');
  T('through with', 'var o: THSt; begin o := THSt.New; with o do RI(Twice(10)); o.Free; end.', '20');
  T('with the class type', 'begin THSt.Count := 0; with THSt do begin Bump; RI(Twice(10)); Count := Count + 5; RI(Count);' +
    ' RS(Join(''a'', ''b'')); end; end.', '20,6,a+b');
  T('with a descendant class type', 'begin with THSt2 do begin Tag := ''d''; RS(Tag); RI(Twice(2)); end; RS(THSt.Tag); end.',
    'd,4,d');
  T('with a class type hides a local', 'var Count, x: Integer; begin Count := 99; x := 4; THSt.Count := 3;' +
    ' with THSt do begin RI(Count); RI(x); end; RI(Count); end.', '3,4,99');
  T('with a class type and a value', 'var r: THStRec; begin r.a := 6; with THSt, r do begin RI(a); RI(Twice(a)); end;' +
    ' with THSt do with r do RI(Twice(a + 1)); with r, THSt do RI(Make(Twice(a)).a); end.', '6,12,14,12');
  T('with a class type, a call on', 'var o: THSt; begin with THSt do begin o := New; RI(o.Twice(3)); New.Free; end; o.Free; end.',
    '6');
  T('with a class type: a constructor', 'begin with THSt do Create; end.', '#C:ecCustomError@1:20');
  T('with a class type: an instance member', 'begin with THSt do Free; end.', '#C:ecCustomError@1:20');
  T('with a class type: a for counter', 'begin with THSt do for Count := 1 to 2 do ; end.', '#C:ecVariableExpected@1:24');
  T('with a record type', 'begin with THStRec do Make(1); end.', '#C:ecClassTypeExpected@1:20');
  T('a class property', 'var o: THSt; begin THSt.Count := 5; RI(THSt.Count); o := nil; o.Count := 6; RI(o.Count);' +
    ' RI(THSt2.Count); THSt2.Count := 7; RI(THSt.Count); end.', '5,6,6,7');
  T('a class property of a string', 'begin THSt.Tag := ''x''; THSt.Tag := THSt.Tag + ''y''; RS(THSt.Tag); end.', 'xy');
  T('in an expression', 'begin THSt.Count := 3; RI(THSt.Count * 2 + THSt.Twice(THSt.Count)); end.', '12');
  T('read only', 'begin RI(THSt.RO); end.', '42');
  T('writing a read-only one', 'begin THSt.RO := 1; end.', '#C:ecReadOnlyProperty@1:12');
  T('write only', 'begin THSt.WO := 2; RI(THSt.Count); end.', '20');
  T('reading a write-only one', 'begin RI(THSt.WO); end.', '#C:ecWriteOnlyProperty@1:15');
  T('an unknown member', 'begin THSt.Nothing; end.', '#C:ecUnknownIdentifier@1:12');
  T('overloads', 'begin RS(THSt.Over(1)); RS(THSt.Over(''a'')); end.', 'I1,Sa');
  T('of a record', 'var r: THStRec; begin r := THStRec.Make(9); RI(r.a); RI(r.Make(4).a); RI(THStRec.Make(2).a);' +
    ' with r do RI(Make(3).a); end.', '9,4,2,3');
  T('a class property of a record', 'var r: THStRec; begin THStRec.P := 3; r.P := r.P + 1; RI(THStRec.P);' +
    ' with r do begin P := 7; RI(P); end; RI(THSt.Count); end.', '4,7,7');
  T('an unknown member of a record', 'begin THStRec.Nope; end.', '#C:ecClassTypeExpected@1:14');
  T('a class function without static', 'begin RS(HSt_NoStatic); end.', 'refused');
  {$IFDEF HST_NATIVE}
  T('static methods of the class itself', 'begin RI(THStNative.Twice(21)); RS(THStNative.Join(''p'', ''q''));' +
    ' THStNative.N := 4; RI(THStNative.N); RI(THStRecN.Make(8).a); end.', '42,p+q,4,8');
  T('with the class type itself', 'begin with THStNative do begin N := 5; RI(N); RI(Twice(N)); end; end.', '5,10');
  {$ENDIF}
end;
