{ Members of a value of a host's type, as Delphi has them: a record's methods and properties, a helper's of any type.
  Each is a routine of the name TYPE.NAME, a property's setter TYPE.NAME@, which takes the value as Self, by
  reference, before its parameters; the host binds a bridge to it as any other routine. Self is the variable, or a
  temporary where the value is none: Delphi calls a method of a function's result and of a literal too. Plain
  routines are the bridges here, so that Delphi 7 runs the section; from Delphi 2010 and on FPC two are the
  methods of a record themselves, bound directly. }

{$IFDEF FPC}{$DEFINE HRC_NATIVE}{$ENDIF}
{$IFDEF HOST2010UP}{$DEFINE HRC_NATIVE}{$ENDIF}

type
  THRc = record L, R: Integer; end;
  THRcO = class(TObject)
  end;
  {$IFDEF HRC_NATIVE}
  THRcN = record
    L, R: Integer;
    function Width: Integer;
    procedure Inflate(d: Integer);
  end;
  {$ENDIF}

function HRc_MakeF(a, b: Integer): THRc; begin Result.L := a; Result.R := b; end;
function HRc_Width(var S: THRc): Integer; begin Result := S.R - S.L; end;
procedure HRc_Inflate(var S: THRc; d: Integer); begin Dec(S.L, d); Inc(S.R, d); end;
procedure HRc_SetW(var S: THRc; const Value: Integer); begin S.R := S.L + Value; end;
function HRc_Moved(var S: THRc; d: Integer): THRc; begin Result.L := S.L + d; Result.R := S.R + d; end;
function HRc_Desc(var S: THRc): string; begin Result := IntToStr(S.L) + '..' + IntToStr(S.R); end;
function HRc_DescP(var S: THRc; const p: string): string; begin Result := p + HRc_Desc(S); end;
function HInt_Twice(var S: Integer): Integer; begin Result := 2 * S; end;
procedure HInt_Incr(var S: Integer); begin Inc(S); end;
function HStr_Bang(var S: string): string; begin Result := S + '!'; end;
function HStr_Len(var S: string): Integer; begin Result := Length(S); end;
function HRcO_New: THRcO; begin Result := THRcO.Create; end;
function HRcO_Hello(var S: THRcO): string; begin Result := 'hello' + IntToStr(Ord(S = nil)); end;

{$IFDEF HRC_NATIVE}
function THRcN.Width: Integer; begin Result := R - L; end;
procedure THRcN.Inflate(d: Integer); begin Dec(L, d); Inc(R, d); end;
{$ENDIF}

procedure HRc_Comp(Sender: TPSPascalCompiler);
begin
  CompLibs(Sender);
  Sender.AddTypeS('THRC', 'record L, R: Integer; end');
  Sender.AddDelphiFunction('function HRc_MakeF(a, b: Integer): THRc');
  Sender.AddDelphiFunction('class function THRc.Make(a, b: Integer): THRc; static');
  Sender.AddDelphiFunction('function THRc.Width: Integer');
  Sender.AddDelphiFunction('procedure THRc.Inflate(d: Integer)');
  Sender.AddDelphiFunction('function THRc.Moved(d: Integer): THRc');
  Sender.AddDelphiFunction('function THRc.Desc: string; overload');
  Sender.AddDelphiFunction('function THRc.Desc(const p: string): string; overload');
  Sender.AddTypeProperty('THRc', 'W', 'Integer', iptRW);
  Sender.AddTypeProperty('THRc', 'RO', 'Integer', iptR);
  Sender.AddDelphiFunction('function Integer.Twice: Integer');
  Sender.AddDelphiFunction('procedure Integer.Incr');
  Sender.AddDelphiFunction('function string.Bang: string');
  Sender.AddTypeProperty('string', 'Len', 'Integer', iptR);
  Sender.AddClassN(Sender.FindClass('TOBJECT'), 'THRCO');
  Sender.AddDelphiFunction('function THRcO.Hello: string');
  Sender.AddDelphiFunction('function HRcO_New: THRcO');
  {$IFDEF HRC_NATIVE}
  Sender.AddTypeS('THRCN', 'record L, R: Integer; end');
  Sender.AddDelphiFunction('function THRcN.Width: Integer');
  Sender.AddDelphiFunction('procedure THRcN.Inflate(d: Integer)');
  {$ENDIF}
end;

procedure HRc_Exec(Exec: TPSExec);
begin
  ExecLibs(Exec);
  Exec.RegisterDelphiFunction(@HRc_MakeF, 'HRC_MAKEF', cdRegister);
  Exec.RegisterDelphiFunction(@HRc_MakeF, 'THRC.MAKE', cdRegister);
  Exec.RegisterDelphiFunction(@HRc_Width, 'THRC.WIDTH', cdRegister);
  Exec.RegisterDelphiFunction(@HRc_Inflate, 'THRC.INFLATE', cdRegister);
  Exec.RegisterDelphiFunction(@HRc_Moved, 'THRC.MOVED', cdRegister);
  Exec.RegisterDelphiFunction(@HRc_Desc, 'THRC.DESC', cdRegister);
  Exec.RegisterDelphiFunction(@HRc_DescP, 'THRC.DESC$2', cdRegister);
  Exec.RegisterDelphiFunction(@HRc_Width, 'THRC.W', cdRegister);
  Exec.RegisterDelphiFunction(@HRc_SetW, 'THRC.W@', cdRegister);
  Exec.RegisterDelphiFunction(@HRc_Width, 'THRC.RO', cdRegister);
  Exec.RegisterDelphiFunction(@HInt_Twice, 'INTEGER.TWICE', cdRegister);
  Exec.RegisterDelphiFunction(@HInt_Incr, 'INTEGER.INCR', cdRegister);
  Exec.RegisterDelphiFunction(@HStr_Bang, 'STRING.BANG', cdRegister);
  Exec.RegisterDelphiFunction(@HStr_Len, 'STRING.LEN', cdRegister);
  Exec.RegisterDelphiFunction(@HRcO_Hello, 'THRCO.HELLO', cdRegister);
  Exec.RegisterDelphiFunction(@HRcO_New, 'HRCO_NEW', cdRegister);
  {$IFDEF HRC_NATIVE}
  Exec.RegisterDelphiFunction(@THRcN.Width, 'THRCN.WIDTH', cdRegister);
  Exec.RegisterDelphiFunction(@THRcN.Inflate, 'THRCN.INFLATE', cdRegister);
  {$ENDIF}
end;

procedure Sec_hostrec;
begin
  Section('hostrec', HRc_Comp, HRc_Exec);
  T('a method', 'var r: THRc; begin r := HRc_MakeF(1, 5); RI(r.Width); end.', '4');
  T('a method changes the record', 'var r: THRc; begin r := HRc_MakeF(1, 5); r.Inflate(1); RI(r.L); RI(r.R); end.', '0,6');
  T('through with', 'var r: THRc; begin r := HRc_MakeF(1, 5); with r do Inflate(1); RI(r.L); RI(r.R); with r do RI(Width);' +
    ' end.', '0,6,6');
  T('of an array element', 'var a: array of THRc; begin SetLength(a, 2); a[1] := HRc_MakeF(0, 1); a[1].Inflate(2);' +
    ' RI(a[1].Width); end.', '5');
  T('of a field', 'var o: record x: Integer; r: THRc; end; begin o.r := HRc_MakeF(2, 3); o.r.Inflate(1); RI(o.r.Width); end.',
    '3');
  T('of a function result', 'begin RI(HRc_MakeF(2, 9).Width); HRc_MakeF(2, 9).Inflate(1); end.', '7');
  T('a static one and chained', 'begin RI(THRc.Make(1, 4).Width); RI(THRc.Make(1, 4).Moved(2).Width);' +
    ' RI(THRc.Make(1, 4).Moved(2).L); end.', '3,3,3');
  T('overloads', 'var r: THRc; begin r := HRc_MakeF(1, 5); RS(r.Desc); RS(r.Desc(''x'')); end.', '1..5,x1..5');
  T('a property', 'var r: THRc; begin r := HRc_MakeF(1, 5); r.W := 10; RI(r.R); RI(r.W); RI(HRc_MakeF(3, 4).W);' +
    ' with r do W := 3; RI(r.R); end.', '11,10,1,4');
  T('a property of a function result', 'begin HRc_MakeF(1, 2).W := 5; RI(1); end.', '1');
  T('writing a read-only property', 'var r: THRc; begin r.RO := 1; end.', '#C:ecReadOnlyProperty@1:22');
  T('an unknown member', 'var r: THRc; begin r.Nothing; end.', '#C:ecUnknownIdentifier@1:22');
  T('a member through the type', 'begin RI(THRc.Width); end.', '#C:ecCustomError@1:15');
  T('a helper of Integer', 'var i: Integer; l: LongInt; begin i := 5; l := 4; RI(i.Twice); RI(l.Twice); RI((i + 1).Twice);' +
    ' end.', '10,8,12');
  T('a helper changes its value', 'var i: Integer; begin i := 5; i.Incr; i.Incr; RI(i); end.', '7');
  T('a helper of string', 'var s: string; begin s := ''a''; RS(s.Bang); RS(''xy''.Bang); RS(s.Bang.Bang); RI(s.Bang.Len);' +
    ' RI(''abc''.Len); end.', 'a!,xy!,a!!,2,3');
  T('a helper of a constant', 'const K = ''ab''; begin RS(K.Bang); end.', 'ab!');
  T('a helper of a class', 'var o: THRcO; begin o := nil; RS(o.Hello); o := HRcO_New; RS(o.Hello); o.Free; end.',
    'hello1,hello0');
  {$IFDEF HRC_NATIVE}
  T('methods of the record itself', 'var r: THRcN; begin r.L := 1; r.R := 5; RI(r.Width); r.Inflate(2); RI(r.L); RI(r.Width);' +
    ' end.', '4,-1,8');
  {$ENDIF}
end;
