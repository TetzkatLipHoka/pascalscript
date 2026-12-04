{ Overloaded host routines and default parameter values in a host's declaration: each group is registered under one
  name with the directive overload, and the call takes the routine Delphi would take, as measured on 13.2 with the
  same declarations in Delphi; each native routine says which it is. }

function HO_BI_B(a: Byte): string; begin Result := 'B' + IntToStr(a); end;
function HO_BI_I(a: Integer): string; begin Result := 'I' + IntToStr(a); end;
function HO_ID_I(a: Integer): string; begin Result := 'I'; end;
function HO_ID_D(a: Double): string; begin Result := 'D'; end;
function HO_SC_S(const a: string): string; begin Result := 'S' + a; end;
function HO_SC_C(a: Char): string; begin Result := 'C' + a; end;
function HO_IL_I(a: Integer): string; begin Result := 'I'; end;
function HO_IL_L(a: Int64): string; begin Result := 'L'; end;
function HO_IS_I(a: Integer): string; begin Result := 'I'; end;
function HO_IS_S(const a: string): string; begin Result := 'S'; end;
function HO_SD_S(a: Single): string; begin Result := 'S'; end;
function HO_SD_D(a: Double): string; begin Result := 'D'; end;
function HO_CI_C(a: Cardinal): string; begin Result := 'C'; end;
function HO_CI_I(a: Integer): string; begin Result := 'I'; end;
function HO_VI_V(const a: Variant): string; begin Result := 'V'; end;
function HO_VI_I(a: Integer): string; begin Result := 'I'; end;
function HO_TWO_II(a, b: Integer): string; begin Result := 'II'; end;
function HO_TWO_DI(a: Double; b: Integer): string; begin Result := 'DI'; end;
function HO_AMB_I(a: Integer): string; begin Result := 'I'; end;
function HO_AMB_IS(a: Integer; const b: string): string; begin Result := 'IS' + b; end;
function HO_VAR_V(var a: Integer): string; begin a := a + 1; Result := 'V'; end;
function HO_VAR_S(const a: string): string; begin Result := 'S'; end;
function HO_AUTO_I(a: Integer): string; begin Result := 'I'; end;
function HO_AUTO_S(const a: string): string; begin Result := 'S'; end;
function HO_CC_I(a: Integer): string; stdcall; begin Result := 'I'; end;
function HO_CC_S(const a: string): string; stdcall; begin Result := 'S'; end;
function HO_ONE(a: Integer): string; begin Result := 'one'; end;
function HO_DEF(a: Integer; const b: string): string; begin Result := IntToStr(a) + b; end;
function HO_DEFR(a: Double; b: Integer): string; begin Result := IntToStr(Round(a * 10)) + '/' + IntToStr(b); end;
function HO_NIL(o: TObject): Boolean; begin Result := o = nil; end;
{ open arrays: the element type tells the overloads apart }
function HO_AR_I(const a: array of Integer): string; begin Result := 'I' + IntToStr(Length(a)); end;
function HO_AR_D(const a: array of Double): string; begin Result := 'D' + IntToStr(Length(a)); end;
function HO_AR_E(const a: array of Extended): string; begin Result := 'E' + IntToStr(Length(a)); end;
function HO_AR_S(const a: array of string): string; begin Result := 'S' + IntToStr(Length(a)); end;
function HO_AF_F(const a: array of Single): string; begin Result := 'F'; end;
{ an open array of Pointer: its length and how many are nil }
function HO_AP(const a: array of Pointer): string;
var
  i, n: Integer;
begin
  n := 0;
  for i := 0 to High(a) do
    if a[i] = nil then
      Inc(n);
  Result := 'P' + IntToStr(Length(a)) + 'n' + IntToStr(n);
end;
function HO_AF_D(const a: array of Double): string; begin Result := 'D'; end;
{$IF defined(UNICODE) or defined(FPC)}
{ strings: a character or string of its own width first, a UnicodeString before a WideString }
function HO_ST_A(const s: AnsiString): string; begin Result := 'A'; end;
function HO_ST_U(const s: UnicodeString): string; begin Result := 'U'; end;
function HO_ST_W(const s: WideString): string; begin Result := 'W'; end;
{$IFEND}

{ a host class with overloaded methods and constructors, and a descendant that adds one }
type
  THOv = class(TObject)
  public
    V: string;
    constructor Create;
    constructor CreateI(a: Integer);
    function MI(a: Integer): string;
    function MS(const a: string): string;
    function MD(a: Double): string;
    function N(a: Integer; const b: string): string;
    function GetV: string;
  end;

  THOv2 = class(THOv)
  public
    function MB(a: Boolean): string;
  end;

  { overloads N anew: THOv's N, not declared overload, is one of its group (Delphi 7 and 13.2) }
  THOv3 = class(THOv2)
  public
    function NS(const a: string): string;
  end;

  { an N of one Integer beside THOv's, which takes one through its default: the class's own is called, not an
    ambiguous call (Delphi 7, 13.2 and FPC, measured; Free Pascal's TIniFile.ReadSectionValues) }
  THOv4 = class(THOv3)
  public
    function NI(a: Integer): string;
  end;

constructor THOv.Create; begin inherited Create; V := 'c'; end;
constructor THOv.CreateI(a: Integer); begin inherited Create; V := 'c' + IntToStr(a); end;
function THOv.MI(a: Integer): string; begin Result := 'I' + IntToStr(a); end;
function THOv.MS(const a: string): string; begin Result := 'S' + a; end;
function THOv.MD(a: Double): string; begin Result := 'D'; end;
function THOv.N(a: Integer; const b: string): string; begin Result := IntToStr(a) + b; end;
function THOv.GetV: string; begin Result := V; end;
function THOv2.MB(a: Boolean): string; begin Result := 'B'; end;
function THOv3.NS(const a: string): string; begin Result := 'N' + a; end;
function THOv4.NI(a: Integer): string; begin Result := 'own' + IntToStr(a); end;

procedure HO_Comp(Sender: TPSPascalCompiler);
begin
  CompLibs(Sender);
  with Sender.AddClassN(Sender.FindClass('TOBJECT'), 'THOV') do
  begin
    RegisterMethod('constructor Create; overload');
    RegisterMethod('constructor Create(a: Integer); overload', 'CREATEI');
    RegisterMethod('function M(a: Integer): string; overload', 'MI');
    RegisterMethod('function M(const a: string): string; overload', 'MS');
    RegisterMethod('function M(a: Double): string; overload', 'MD');
    RegisterMethod('function N(a: Integer; const b: string = ''z''): string');
    RegisterMethod('function GetV: string');
  end;
  with Sender.AddClassN(Sender.FindClass('THOV'), 'THOV2') do
    RegisterMethod('function M(a: Boolean): string; overload', 'MB');
  with Sender.AddClassN(Sender.FindClass('THOV2'), 'THOV3') do
    RegisterMethod('function N(const a: string): string; overload', 'NS');
  with Sender.AddClassN(Sender.FindClass('THOV3'), 'THOV4') do
    RegisterMethod('function N(a: Integer): string; overload', 'NI');
  Sender.AddDelphiFunction('function HOBI(a: Byte): string; overload').ImportName := 'HO_BI_B';
  Sender.AddDelphiFunction('function HOBI(a: Integer): string; overload').ImportName := 'HO_BI_I';
  Sender.AddDelphiFunction('function HOID(a: Integer): string; overload').ImportName := 'HO_ID_I';
  Sender.AddDelphiFunction('function HOID(a: Double): string; overload').ImportName := 'HO_ID_D';
  Sender.AddDelphiFunction('function HOSC(const a: string): string; overload').ImportName := 'HO_SC_S';
  Sender.AddDelphiFunction('function HOSC(a: Char): string; overload').ImportName := 'HO_SC_C';
  Sender.AddDelphiFunction('function HOIL(a: Integer): string; overload').ImportName := 'HO_IL_I';
  Sender.AddDelphiFunction('function HOIL(a: Int64): string; overload').ImportName := 'HO_IL_L';
  Sender.AddDelphiFunction('function HOIS(a: Integer): string; overload').ImportName := 'HO_IS_I';
  Sender.AddDelphiFunction('function HOIS(const a: string): string; overload').ImportName := 'HO_IS_S';
  Sender.AddDelphiFunction('function HOSD(a: Single): string; overload').ImportName := 'HO_SD_S';
  Sender.AddDelphiFunction('function HOSD(a: Double): string; overload').ImportName := 'HO_SD_D';
  Sender.AddDelphiFunction('function HOCI(a: Cardinal): string; overload').ImportName := 'HO_CI_C';
  Sender.AddDelphiFunction('function HOCI(a: Integer): string; overload').ImportName := 'HO_CI_I';
  Sender.AddDelphiFunction('function HOVI(const a: Variant): string; overload').ImportName := 'HO_VI_V';
  Sender.AddDelphiFunction('function HOVI(a: Integer): string; overload').ImportName := 'HO_VI_I';
  Sender.AddDelphiFunction('function HOTWO(a, b: Integer): string; overload').ImportName := 'HO_TWO_II';
  Sender.AddDelphiFunction('function HOTWO(a: Double; b: Integer): string; overload').ImportName := 'HO_TWO_DI';
  Sender.AddDelphiFunction('function HOAMB(a: Integer): string; overload').ImportName := 'HO_AMB_I';
  Sender.AddDelphiFunction('function HOAMB(a: Integer; const b: string = ''x''): string; overload').ImportName := 'HO_AMB_IS';
  Sender.AddDelphiFunction('function HOVAR(var a: Integer): string; overload').ImportName := 'HO_VAR_V';
  Sender.AddDelphiFunction('function HOVAR(const a: string): string; overload').ImportName := 'HO_VAR_S';
  { no import name of the host's own: HOAUTO and HOAUTO$2 }
  Sender.AddDelphiFunction('function HOAUTO(a: Integer): string; overload');
  Sender.AddDelphiFunction('function HOAUTO(const a: string): string; overload');
  { the directives in either order }
  Sender.AddDelphiFunction('function HOCC(a: Integer): string; stdcall; overload').ImportName := 'HO_CC_I';
  Sender.AddDelphiFunction('function HOCC(const a: string): string; overload; stdcall').ImportName := 'HO_CC_S';
  { an overload alone is called as ever }
  Sender.AddDelphiFunction('function HOONE(a: Integer): string; overload');
  { default values }
  Sender.AddDelphiFunction('function HODEF(a: Integer; const b: string = ''x''): string');
  Sender.AddDelphiFunction('function HODEFR(a: Double = 1.5; b: Integer = 2): string');
  Sender.AddDelphiFunction('function HONIL(o: TObject = nil): Boolean');
  Sender.AddDelphiFunction('function HOAR(const a: array of Integer): string; overload').ImportName := 'HO_AR_I';
  Sender.AddDelphiFunction('function HOAR(const a: array of Double): string; overload').ImportName := 'HO_AR_D';
  Sender.AddDelphiFunction('function HOAR(const a: array of Extended): string; overload').ImportName := 'HO_AR_E';
  Sender.AddDelphiFunction('function HOAR(const a: array of string): string; overload').ImportName := 'HO_AR_S';
  Sender.AddDelphiFunction('function HOAF(const a: array of Single): string; overload').ImportName := 'HO_AF_F';
  Sender.AddDelphiFunction('function HOAF(const a: array of Double): string; overload').ImportName := 'HO_AF_D';
  Sender.AddDelphiFunction('function HOAP(const a: array of Pointer): string');
  {$IF defined(UNICODE) or defined(FPC)}
  Sender.AddDelphiFunction('function HOST(const s: AnsiString): string; overload').ImportName := 'HO_ST_A';
  Sender.AddDelphiFunction('function HOST(const s: UnicodeString): string; overload').ImportName := 'HO_ST_U';
  Sender.AddDelphiFunction('function HOST(const s: WideString): string; overload').ImportName := 'HO_ST_W';
  Sender.AddDelphiFunction('function HOSQ(const s: AnsiString): string; overload').ImportName := 'HO_ST_A';
  Sender.AddDelphiFunction('function HOSQ(const s: UnicodeString): string; overload').ImportName := 'HO_ST_U';
  Sender.AddDelphiFunction('function HOSR(const s: AnsiString): string; overload').ImportName := 'HO_ST_A';
  Sender.AddDelphiFunction('function HOSR(const s: WideString): string; overload').ImportName := 'HO_ST_W';
  {$IFEND}
end;

procedure HO_Exec(Exec: TPSExec);
begin
  ExecLibs(Exec);
  if GRuntimeClasses.FindClass('THOV') = nil then
  begin
    with GRuntimeClasses.Add(THOv) do
    begin
      RegisterConstructor(@THOv.Create, 'CREATE');
      RegisterConstructor(@THOv.CreateI, 'CREATEI');
      RegisterMethod(@THOv.MI, 'MI');
      RegisterMethod(@THOv.MS, 'MS');
      RegisterMethod(@THOv.MD, 'MD');
      RegisterMethod(@THOv.N, 'N');
      RegisterMethod(@THOv.GetV, 'GETV');
    end;
    GRuntimeClasses.Add(THOv2).RegisterMethod(@THOv2.MB, 'MB');
    GRuntimeClasses.Add(THOv3).RegisterMethod(@THOv3.NS, 'NS');
    GRuntimeClasses.Add(THOv4).RegisterMethod(@THOv4.NI, 'NI');
  end;
  Exec.RegisterDelphiFunction(@HO_BI_B, 'HO_BI_B', cdRegister);
  Exec.RegisterDelphiFunction(@HO_BI_I, 'HO_BI_I', cdRegister);
  Exec.RegisterDelphiFunction(@HO_ID_I, 'HO_ID_I', cdRegister);
  Exec.RegisterDelphiFunction(@HO_ID_D, 'HO_ID_D', cdRegister);
  Exec.RegisterDelphiFunction(@HO_SC_S, 'HO_SC_S', cdRegister);
  Exec.RegisterDelphiFunction(@HO_SC_C, 'HO_SC_C', cdRegister);
  Exec.RegisterDelphiFunction(@HO_IL_I, 'HO_IL_I', cdRegister);
  Exec.RegisterDelphiFunction(@HO_IL_L, 'HO_IL_L', cdRegister);
  Exec.RegisterDelphiFunction(@HO_IS_I, 'HO_IS_I', cdRegister);
  Exec.RegisterDelphiFunction(@HO_IS_S, 'HO_IS_S', cdRegister);
  Exec.RegisterDelphiFunction(@HO_SD_S, 'HO_SD_S', cdRegister);
  Exec.RegisterDelphiFunction(@HO_SD_D, 'HO_SD_D', cdRegister);
  Exec.RegisterDelphiFunction(@HO_CI_C, 'HO_CI_C', cdRegister);
  Exec.RegisterDelphiFunction(@HO_CI_I, 'HO_CI_I', cdRegister);
  Exec.RegisterDelphiFunction(@HO_VI_V, 'HO_VI_V', cdRegister);
  Exec.RegisterDelphiFunction(@HO_VI_I, 'HO_VI_I', cdRegister);
  Exec.RegisterDelphiFunction(@HO_TWO_II, 'HO_TWO_II', cdRegister);
  Exec.RegisterDelphiFunction(@HO_TWO_DI, 'HO_TWO_DI', cdRegister);
  Exec.RegisterDelphiFunction(@HO_AMB_I, 'HO_AMB_I', cdRegister);
  Exec.RegisterDelphiFunction(@HO_AMB_IS, 'HO_AMB_IS', cdRegister);
  Exec.RegisterDelphiFunction(@HO_VAR_V, 'HO_VAR_V', cdRegister);
  Exec.RegisterDelphiFunction(@HO_VAR_S, 'HO_VAR_S', cdRegister);
  Exec.RegisterDelphiFunction(@HO_AUTO_I, 'HOAUTO', cdRegister);
  Exec.RegisterDelphiFunction(@HO_AUTO_S, 'HOAUTO$2', cdRegister);
  Exec.RegisterDelphiFunction(@HO_CC_I, 'HO_CC_I', cdStdCall);
  Exec.RegisterDelphiFunction(@HO_CC_S, 'HO_CC_S', cdStdCall);
  Exec.RegisterDelphiFunction(@HO_ONE, 'HOONE', cdRegister);
  Exec.RegisterDelphiFunction(@HO_DEF, 'HODEF', cdRegister);
  Exec.RegisterDelphiFunction(@HO_DEFR, 'HODEFR', cdRegister);
  Exec.RegisterDelphiFunction(@HO_NIL, 'HONIL', cdRegister);
  Exec.RegisterDelphiFunction(@HO_AR_I, 'HO_AR_I', cdRegister);
  Exec.RegisterDelphiFunction(@HO_AR_D, 'HO_AR_D', cdRegister);
  Exec.RegisterDelphiFunction(@HO_AR_E, 'HO_AR_E', cdRegister);
  Exec.RegisterDelphiFunction(@HO_AR_S, 'HO_AR_S', cdRegister);
  Exec.RegisterDelphiFunction(@HO_AF_F, 'HO_AF_F', cdRegister);
  Exec.RegisterDelphiFunction(@HO_AP, 'HOAP', cdRegister);
  Exec.RegisterDelphiFunction(@HO_AF_D, 'HO_AF_D', cdRegister);
  {$IF defined(UNICODE) or defined(FPC)}
  Exec.RegisterDelphiFunction(@HO_ST_A, 'HO_ST_A', cdRegister);
  Exec.RegisterDelphiFunction(@HO_ST_U, 'HO_ST_U', cdRegister);
  Exec.RegisterDelphiFunction(@HO_ST_W, 'HO_ST_W', cdRegister);
  {$IFEND}
end;

procedure Sec_hostov;
begin
  Section('hostov', HO_Comp, HO_Exec);
  { an integer constant: the smallest type that holds it, signed before unsigned }
  T('overload: Byte or Integer', 'begin RS(HOBI(1)); RS(HOBI(300)); RS(HOBI(-1)); end.', 'B1,I300,I-1');
  T('overload: Cardinal or Integer', 'begin RS(HOCI(1)); RS(HOCI(-1)); RS(HOCI(3000000000)); end.', 'I,I,C');
  T('overload: Integer or Int64', 'begin RS(HOIL(1)); RS(HOIL(5000000000)); end.', 'I,L');
  { an integer before a real, the smaller real for an integer, the wider for a real constant }
  T('overload: Integer or Double', 'begin RS(HOID(1)); RS(HOID(1.5)); end.', 'I,D');
  T('overload: Single or Double', 'begin RS(HOSD(1.5)); RS(HOSD(1)); end.', 'D,S');
  { a character before a string, a Variant last }
  T('overload: string or Char', 'begin RS(HOSC(''a'')); RS(HOSC(''ab'')); end.', 'Ca,Sab');
  T('overload: Integer or string', 'begin RS(HOIS(1)); RS(HOIS(''a'')); end.', 'I,S');
  T('overload: Variant or Integer', 'begin RS(HOVI(1)); RS(HOVI(''a'')); end.', 'I,V');
  T('overload: two parameters', 'begin RS(HOTWO(1, 2)); RS(HOTWO(1.5, 2)); end.', 'II,DI');
  { variables: their own type first }
  T('overload: variables', 'var b: Byte; i: Integer; c: Cardinal; s: Single; d: Double; ' +
    'begin b := 1; i := 1; c := 1; s := 1; d := 1; RS(HOID(b)); RS(HOIL(i)); RS(HOCI(c)); RS(HOSD(s)); RS(HOID(d)); end.',
    'I,I,C,S,D');
  T('overload: a var parameter takes a variable', 'var i: Integer; begin i := 1; RS(HOVAR(i)); RI(i); RS(HOVAR(''s'')); end.', 'V,2,S');
  T('overload: in an expression', 'begin RS(HOIS(1) + HOIS(''a'')); end.', 'IS');
  T('overload: the import names given by the compiler', 'begin RS(HOAUTO(1)); RS(HOAUTO(''a'')); end.', 'I,S');
  T('overload: the directives in either order', 'begin RS(HOCC(1)); RS(HOCC(''a'')); end.', 'I,S');
  T('overload: alone, as ever', 'begin RS(HOONE(1)); end.', 'one');
  T('overload: with a default the call is ambiguous', 'begin RS(HOAMB(1)); end.',
    '#C:ecCustomError@1:18');
  T('overload: the default one with all arguments', 'begin RS(HOAMB(1, ''y'')); end.', 'ISy');
  T('overload: none takes the arguments', 'begin RS(HOID(''x'')); end.',
    '#C:ecCustomError@1:19');
  T('overload: a constant for a var parameter', 'begin RS(HOVAR(5)); end.',
    '#C:ecCustomError@1:18');
  { open arrays, as Delphi 13.2 chooses (Delphi 7 finds several of these ambiguous): an array's element type
    exactly; a constructor by its elements, a real among integers making them reals, a real the wider type }
  T('overload: open arrays of variables', 'var di: array of Integer; dd: array of Double; de: array of Extended; ' +
    'ds: array of string; sd: array[0..1] of Double; begin SetLength(dd, 2); RS(HOAR(di)); RS(HOAR(dd)); ' +
    'RS(HOAR(de)); RS(HOAR(ds)); RS(HOAR(sd)); end.', 'I0,D2,E0,S0,D2');
  T('overload: open arrays of constructors', 'begin RS(HOAR([1, 2])); RS(HOAR([1.5])); RS(HOAR([''a'', ''b'', ''c''])); ' +
    'RS(HOAR([1, 2.5])); RS(HOAF([1.5])); RS(HOAF([1])); end.', 'I2,E1,S3,E2,D,F');
  { an open array of Pointer takes the script's pointers, as Delphi's does: it was an array of Cardinal (of
    UInt64 on Win64), which took neither an array of Pointer nor a constructor of pointers }
  T('open array of Pointer', 'var a: array of Pointer; p, q: Pointer; begin SetLength(a, 2); a[1] := Pointer(1); ' +
    'RS(HOAP(a)); p := nil; q := Pointer(7); RS(HOAP([p, q])); RS(HOAP([q, Pointer(5), q])); end.', 'P2n1,P2n1,P3n0');
  T('open array of Pointer: an integer needs a cast', 'var i: Integer; begin RS(HOAP([i])); end.',
    '#C:ecTypeMismatch@1:36');
  {$IF defined(UNICODE) or defined(FPC)}
  { strings, as Delphi 13.2 and FPC choose (measured): a character or string of one byte into the AnsiString,
    one of two bytes into the UnicodeString, then the WideString; a literal is the compiler's own Char and string }
  { where Free Pascal's WideString is its UnicodeString (Linux) the two forms are one: there a call is ambiguous }
  {$IFNDEF FPC_WIDESTRING_EQUAL_UNICODESTRING}
  T('overload: strings', 'var ac: AnsiChar; wc: WideChar; c: Char; a: AnsiString; u: UnicodeString; w: WideString; ' +
    'begin ac := ''a''; wc := ''a''; c := ''a''; RS(HOST(ac)); RS(HOST(wc)); RS(HOST(c)); RS(HOST(a)); RS(HOST(u)); ' +
    'RS(HOST(w)); RS(HOST(''a'')); RS(HOST(''abc'')); end.', {$IFDEF UNICODE}'A,U,U,A,U,W,U,U'{$ELSE}'A,U,A,A,U,W,A,A'{$ENDIF});
  {$ENDIF}
  T('overload: strings, Ansi or Unicode', 'var ac: AnsiChar; wc: WideChar; c: Char; w: WideString; ' +
    'begin ac := ''a''; wc := ''a''; c := ''a''; RS(HOSQ(ac)); RS(HOSQ(wc)); RS(HOSQ(c)); RS(HOSQ(w)); ' +
    'RS(HOSQ(''a'')); RS(HOSQ(''abc'')); end.', {$IFDEF UNICODE}'A,U,U,U,U,U'{$ELSE}'A,U,A,U,A,A'{$ENDIF});
  T('overload: strings, Ansi or Wide', 'var ac: AnsiChar; wc: WideChar; c: Char; u: UnicodeString; ' +
    'begin ac := ''a''; wc := ''a''; c := ''a''; RS(HOSR(ac)); RS(HOSR(wc)); RS(HOSR(c)); RS(HOSR(u)); ' +
    'RS(HOSR(''a'')); RS(HOSR(''abc'')); end.', {$IFDEF UNICODE}'A,W,W,W,W,W'{$ELSE}'A,W,A,W,A,A'{$ENDIF});
  {$IFEND}
  { default values in a host's declaration }
  T('default: left out', 'begin RS(HODEF(1)); RS(HODEF(2, ''y'')); end.', '1x,2y');
  T('default: all left out', 'begin RS(HODEFR); RS(HODEFR(2.5)); RS(HODEFR(3, 4)); end.', '15/2,25/2,30/4');
  T('default: nil', 'begin RB(HONIL); RB(HONIL(nil)); end.', 'T,T');
  { methods and constructors of a host class }
  T('method overload: by the argument', 'var o: THOv; begin o := THOv.Create; RS(o.M(1)); RS(o.M(''a'')); RS(o.M(1.5)); o.Free; end.',
    'I1,Sa,D');
  T('method overload: constructors', 'var o: THOv; begin o := THOv.Create(5); RS(o.GetV); o.Free; o := THOv.Create; RS(o.GetV); o.Free; end.',
    'c5,c');
  T('method overload: with the ancestor''s', 'var o: THOv2; begin o := THOv2.Create(3); RS(o.M(True)); RS(o.M(2)); RS(o.GetV); o.Free; end.',
    'B,I2,c3');
  T('method overload: the ancestor does not see the descendant''s', 'var o: THOv; begin o := THOv2.Create; RS(o.M(True)); o.Free; end.',
    '#C:ecCustomError@1:51');
  T('method overload: an ancestor''s not declared overload is one of them', 'var o: THOv3; begin o := THOv3.Create; RS(o.N(''a'')); RS(o.N(1)); RS(o.N(2, ''y'')); o.Free; end.',
    'Na,1z,2y');
  T('method overload: the class''s own before an ancestor''s that takes the call through a default',
    'var o: THOv4; begin o := THOv4.Create; RS(o.N(1)); RS(o.N(2, ''y'')); RS(o.N(''a'')); o.Free; end.', 'own1,2y,Na');
  T('method default: left out', 'var o: THOv; begin o := THOv.Create; RS(o.N(1)); RS(o.N(2, ''y'')); o.Free; end.', '1z,2y');
  T('default: too few still', 'begin RS(HODEF); end.', '#C:ecInvalidnumberOfParameters@1:15');
end;
