{ Every way between script and native code: the helpers of the generated matrix in sec_calls_gen*.inc
  (TestCases/tools/gen_mega_calls.py), and what a matrix cannot express.

  A test of the matrix registers exactly one host routine, so that each script stays small. The host reports every
  parameter it received through MegaSink and writes known values to its var and out parameters and its result, which
  the script then reports: each parameter arrives recognizably, and none can make up for another. }

{ the three call layers: Rtti.Invoke is the default from Delphi 10 Seattle on, the rest uses x86.inc and x64.inc }
{$IFDEF FPC}
  {$DEFINE CA_CLASSIC}
  {$IFDEF CPUX64}
    {$IFDEF MSWINDOWS}
    {$DEFINE CA_NOHANDLER} { Free Pascal Win64 has no native stub for a script method: empty_methods_handler; Unix has x64sysvhandler.inc }
    {$DEFINE CA_FPCW64} { Free Pascal Win64 loses the $unwind$ symbol of about the 8192nd routine: some tests stay out there }
    {$ENDIF}
    {$DEFINE CA_FPC64}
  {$ELSE}
    {$DEFINE CA_FPC32}
  {$ENDIF}
  {$IFNDEF MSWINDOWS}
    {$DEFINE CA_FPCUNIX} { safecall takes no open array there }
  {$ENDIF}
{$ELSE}
  {$IF CompilerVersion < 30}
    {$DEFINE CA_CLASSIC}
  {$IFEND}
  {$IFDEF PS_USECLASSICINVOKE}
    {$DEFINE CA_CLASSIC}
  {$ENDIF}
{$ENDIF}
{$IFNDEF CA_CLASSIC}
  {$DEFINE CA_RTTI}
{$ENDIF}
{$IFNDEF CA_NOHANDLER}
  {$DEFINE CA_HANDLER}
{$ENDIF}
{ E2158 missing @FinalizeArray for a local static array of Variant }
{$IFDEF VER150}{$DEFINE CA_NOVARSTATIC}{$ENDIF}
{$IFDEF VER200}{$DEFINE CA_NOVARSTATIC}{$ENDIF}
{$IFNDEF CPUX64}
  {$IFDEF VER300}{$DEFINE CA_NOVARSTATIC}{$ENDIF}
  {$IFDEF VER310}{$DEFINE CA_NOVARSTATIC}{$ENDIF}
{$ENDIF}

{ this configuration by name: what the matrix measured is looked up by it }
{$IFDEF FPC}
  {$IFDEF CPUX64}{$IFDEF MSWINDOWS}{$DEFINE CA_C_fpc64}{$ELSE}{$DEFINE CA_C_lx64}{$ENDIF}{$ELSE}{$DEFINE CA_C_fpc32}{$ENDIF}
{$ENDIF}
{$IFDEF VER150}{$DEFINE CA_C_D7}{$ENDIF}
{$IFDEF VER200}{$DEFINE CA_C_D2009}{$ENDIF}
{$IFDEF CPUX64}
  {$IFDEF VER300}{$DEFINE CA_C_10_64}{$ENDIF}
  {$IFDEF VER310}{$DEFINE CA_C_10_1_64}{$ENDIF}
  {$IFDEF VER320}{$DEFINE CA_C_10_2_64}{$ENDIF}
  {$IFDEF VER330}{$DEFINE CA_C_10_3_64}{$ENDIF}
  {$IFDEF VER340}{$DEFINE CA_C_10_4_64}{$ENDIF}
  {$IFDEF VER350}{$DEFINE CA_C_11_3_64}{$ENDIF}
  {$IFDEF VER360}{$IFDEF CA_CLASSIC}{$DEFINE CA_C_12_3c_64}{$ELSE}{$DEFINE CA_C_12_3_64}{$ENDIF}{$ENDIF}
  {$IFDEF VER370}{$DEFINE CA_C_13_2_64}{$ENDIF}
{$ELSE}
  {$IFDEF VER300}{$DEFINE CA_C_10_32}{$ENDIF}
  {$IFDEF VER310}{$DEFINE CA_C_10_1_32}{$ENDIF}
  {$IFDEF VER320}{$DEFINE CA_C_10_2_32}{$ENDIF}
  {$IFDEF VER330}{$DEFINE CA_C_10_3_32}{$ENDIF}
  {$IFDEF VER340}{$DEFINE CA_C_10_4_32}{$ENDIF}
  {$IFDEF VER350}{$DEFINE CA_C_11_3_32}{$ENDIF}
  {$IFDEF VER360}{$IFDEF CA_CLASSIC}{$DEFINE CA_C_12_3c_32}{$ELSE}{$DEFINE CA_C_12_3_32}{$ENDIF}{$ENDIF}
  {$IFDEF VER370}{$DEFINE CA_C_13_2_32}{$ENDIF}
{$ENDIF}

{$I calls_known.inc}

type
  TCaForm = (cfFree, cfDMethod, cfCMethod, cfMethod, cfVirtual, cfAbstract, cfCtor, cfVCtor, cfIface, cfEvent, cfNamed, cfProp, cfPub, cfNone);
  TCaHook = procedure(S: TPSPascalCompiler);
  TCaExecHook = procedure(E: TPSExec);
  TCaFactory = function: IUnknown;
  TCaIBase = class(TInterfacedObject)
  public
    Tag: Integer;
  end;

  { the class of the method forms derives from this one, its abstract methods are generated }
  TCaGroupHook = procedure(S: TPSPascalCompiler; N: Integer);
  TCaGroupExec = procedure(E: TPSExec; N: Integer);

var
  GCaGroupC: TCaGroupHook = nil;
  GCaGroupE: TCaGroupExec = nil;
  GCaImp: TPSRuntimeClassImporter = nil;
  GCaExec: TPSExec = nil;
  GCaGroup: Integer;
  GCaForm: TCaForm;
  GCaDecl: TbtString;
  GCaProc: Pointer;
  GCaCC: TPSCallingConvention;
  GCaDummies: Integer;
  GCaFactory: TCaFactory = nil;
  GCaClass, GCaBaseClass: TClass;
  GCaSelf: Pointer = nil;
  GCaPub: Pointer = nil;
  GCaPubClass: TClass;
  GCaTag2: Pointer;
  GCaProc2: Pointer;
  GCaFlags: Integer;

const
  CaGuid: TGUID = '{B7C43F10-29C1-4C7E-9E61-53C1D7A0E101}';

function CaImp(E: TPSExec): TPSRuntimeClassImporter;
begin
  if GCaImp = nil then
  begin
    GCaImp := TPSRuntimeClassImporter.Create;
    RegisterClassLibraryRuntime(E, GCaImp);
  end;
  Result := GCaImp;
end;

function CaIHost: IUnknown;
begin
  Result := GCaFactory();
end;

function CaHostFn: TObject;
begin
  Result := TObject(GCaSelf);
end;

function CaPubFn: TObject;
begin
  Result := TObject(GCaPub);
end;

procedure CaCompGo(S: TPSPascalCompiler);
var
  i: Integer;
  it: TPSInterface;
begin
  if Assigned(GCaGroupC) then
    GCaGroupC(S, GCaGroup);
  case GCaForm of
    cfFree, cfDMethod, cfCMethod:
      S.AddDelphiFunction(GCaDecl);
    cfMethod, cfVirtual, cfCtor, cfVCtor:
      S.FindClass('TCaObj').RegisterMethod(GCaDecl);
    cfAbstract:
      S.FindClass('TCaBase').RegisterMethod(GCaDecl);
    cfIface:
      begin
        it := S.AddInterface(S.FindInterface('IUnknown'), CaGuid, 'ICaI');
        for i := 1 to GCaDummies do
          it.RegisterDummyMethod;
        it.RegisterMethod(GCaDecl, GCaCC);
        S.AddDelphiFunction('function CaI: ICaI');
      end;
    cfEvent:
      begin
        S.AddTypeS('TCaEv', GCaDecl);
        S.AddDelphiFunction('procedure Fire(ev: TCaEv)');
      end;
    cfNamed:
      S.AddDelphiFunction('procedure Fire');
    cfProp:
      with S.FindClass('TCaObj') do
      begin
        RegisterProperty('H', GCaDecl, iptRW);
        if GCaFlags and 1 <> 0 then
          SetDefaultPropery('H');
      end;
    cfPub:
      S.FindClass('TCaPub').RegisterPublishedProperty(GCaDecl);
  end;
end;

procedure CaExecGo(E: TPSExec);
begin
  GCaExec := E;
  { the executor of the test before is gone }
  GCaImp.Free;
  GCaImp := nil;
  if Assigned(GCaGroupE) then
    GCaGroupE(E, GCaGroup);
  case GCaForm of
    cfFree:
      E.RegisterDelphiFunction(GCaProc, 'H', GCaCC);
    cfDMethod:
      E.RegisterDelphiMethod(GCaSelf, GCaProc, 'H', GCaCC);
    cfCMethod:
      E.RegisterDelphiMethod(Pointer(GCaClass), GCaProc, 'H', GCaCC);
    cfMethod:
      CaImp(E).Add(GCaClass).RegisterMethod(GCaProc, 'H');
    cfVirtual:
      CaImp(E).Add(GCaClass).RegisterVirtualMethod(GCaProc, 'H');
    cfAbstract:
      CaImp(E).Add(GCaBaseClass).RegisterVirtualAbstractMethod(GCaClass, GCaProc, 'H');
    cfCtor:
      CaImp(E).Add(GCaClass).RegisterConstructor(GCaProc, 'H');
    cfVCtor:
      CaImp(E).Add(GCaClass).RegisterVirtualConstructor(GCaProc, 'H');
    cfIface:
      E.RegisterDelphiFunction(@CaIHost, 'CaI', cdRegister);
    cfEvent, cfNamed:
      E.RegisterDelphiFunction(GCaProc, 'Fire', cdRegister);
    cfProp:
      if GCaFlags and 2 <> 0 then
        CaImp(E).Add(GCaClass).RegisterPropertyHelperName(GCaProc, GCaProc2, 'H')
      else if GCaFlags and 4 <> 0 then
        CaImp(E).Add(GCaClass).RegisterEventPropertyHelper(GCaProc, GCaProc2, 'H')
      else
        CaImp(E).Add(GCaClass).RegisterPropertyHelper(GCaProc, GCaProc2, 'H');
  end;
end;

{ False leaves the test out: what is known to fail adds nothing to a round for leaks and dirty memory, and costs much,
  each exception seconds there }
procedure CaSinks(E: TPSExec);
begin
  E.RegisterDelphiFunction(@RI, 'RI', cdRegister);
  E.RegisterDelphiFunction(@RU, 'RU', cdRegister);
  E.RegisterDelphiFunction(@RF, 'RF', cdRegister);
  E.RegisterDelphiFunction(@RS, 'RS', cdRegister);
  E.RegisterDelphiFunction(@RA, 'RA', cdRegister);
  E.RegisterDelphiFunction(@RW, 'RW', cdRegister);
  E.RegisterDelphiFunction(@RB, 'RB', cdRegister);
  E.RegisterDelphiFunction(@RC, 'RC', cdRegister);
  E.RegisterDelphiFunction(@RN, 'RN', cdRegister);
end;

function CaRun: Boolean;
begin
  Result := True;
  if GCaQuietOut then
  begin
    GCaQuietOut := False;
    if GCaQuiet then
    begin
      GCaKnown := '';
      Result := False;
      Exit;
    end;
  end;
  if GCaKnown <> '' then
  begin
    if GCaQuiet then
      Result := False
    else
      K(GCaKnown);
    GCaKnown := '';
  end;
end;

{ what the routines below have in common: the section's hooks stay these two }
procedure CaArm(Group: Integer; Form: TCaForm; const Decl: TbtString; Proc: Pointer; CC: TPSCallingConvention);
begin
  GCaGroup := Group;
  GCaForm := Form;
  GCaDecl := Decl;
  GCaProc := Proc;
  GCaCC := CC;
  GCaDummies := 0;
  GCompHook := CaCompGo;
  GExecHook := CaExecGo;
end;

procedure CaGo(const Name: string; Group: Integer; Form: TCaForm; const Decl: TbtString; Proc: Pointer;
  CC: TPSCallingConvention; const Src: TbtString; const Want: string);
begin
  if not CaRun then
    Exit;
  CaArm(Group, Form, Decl, Proc, CC);
  { a script routine made a method keeps a record, on purpose }
  if (Form in [cfEvent, cfNamed]) or (Pos('.mets.', Name) > 0) then
    GLeakAllowed := 96
  else
    GLeakAllowed := 0;
  T(Name, Src, Want);
end;

{ an interface method: Dummies stand for the methods before it in the Delphi interface }
procedure CaGoI(const Name: string; Group: Integer; const Decl: TbtString; Dummies: Integer; Factory: TCaFactory;
  CC: TPSCallingConvention; const Src: TbtString; const Want: string);
begin
  if not CaRun then
    Exit;
  CaArm(Group, cfIface, Decl, nil, CC);
  if Pos('.mets.', Name) > 0 then
    GLeakAllowed := 96
  else
    GLeakAllowed := 0;
  GCaDummies := Dummies;
  GCaFactory := Factory;
  T(Name, Src, Want);
end;

{ a script routine native code finds by its name }
procedure CaGoN(const Name: string; Group: Integer; Fire: Pointer; const Src: TbtString; const Want: string);
begin
  if not CaRun then
    Exit;
  CaArm(Group, cfNamed, '', Fire, cdRegister);
  GLeakAllowed := 96;
  T(Name, Src, Want);
end;

{ a property through helpers: Flags 1 is the default property, 2 the helpers take its name, 4 an event }
procedure CaGoP(const Name: string; Group: Integer; const Decl: TbtString; R, W: Pointer; Flags: Integer; const Src: TbtString; const Want: string);
begin
  if not CaRun then
    Exit;
  CaArm(Group, cfProp, Decl, R, cdRegister);
  if Pos('.mets', Name) > 0 then
    GLeakAllowed := 96
  else
    GLeakAllowed := 0;
  GCaProc2 := W;
  GCaFlags := Flags;
  T(Name, Src, Want);
end;

{ a published property: the script goes through RTTI }
procedure CaGoPub(const Name: string; Group: Integer; const Prop: TbtString; const Src: TbtString; const Want: string);
begin
  if not CaRun then
    Exit;
  CaArm(Group, cfPub, Prop, nil, cdRegister);
  GLeakAllowed := 0;
  T(Name, Src, Want);
end;

{ the elements of an array of const as text: the kind of each, then its value }
function CaVR(const V: TVarRec): string;
begin
  case V.VType of
    vtInteger: Result := 'i:' + IntToStr(V.VInteger);
    vtBoolean: if V.VBoolean then Result := 'b:T' else Result := 'b:F';
    vtChar: Result := 'c:' + IntToStr(Ord(V.VChar));
    vtExtended: Result := 'e:' + StringReplace(FloatToStrF(V.VExtended^, ffGeneral, 15, 0), ',', '.', []);
    vtString: Result := 'S:' + string(V.VString^);
    vtPointer: if V.VPointer = nil then Result := 'P:nil' else Result := 'P:' + IntToStr(NativeInt(V.VPointer));
    vtPChar: Result := 'p:' + string(AnsiString(V.VPChar));
    vtObject: if V.VObject = nil then Result := 'o:nil' else Result := 'o:' + V.VObject.ClassName;
    vtClass: Result := 'C:' + V.VClass.ClassName;
    vtWideChar: Result := 'C:' + IntToStr(Ord(V.VWideChar));
    vtPWideChar: Result := 'q:' + string(WideString(V.VPWideChar));
    vtAnsiString: Result := 'a:' + string(AnsiString(V.VAnsiString));
    vtCurrency: Result := 'y:' + StringReplace(FloatToStrF(V.VCurrency^, ffGeneral, 15, 0), ',', '.', []);
    vtVariant: Result := 'v:' + VarToStr(V.VVariant^);
    vtInterface: if V.VInterface = nil then Result := 'n:nil' else Result := 'n:set';
    vtWideString: Result := 'w:' + string(WideString(V.VWideString));
    vtInt64: Result := 'j:' + IntToStr(V.VInt64^);
    {$IF Declared(vtUnicodeString)}
    vtUnicodeString: Result := 'u:' + string(UnicodeString(V.VUnicodeString));
    {$IFEND}
  else
    Result := '?' + IntToStr(V.VType);
  end;
end;

procedure CaShowVR(const a: array of const);
var
  i: Integer;
begin
  RI(Integer(High(a)));
  for i := 0 to High(a) do
    RN(CaVR(a[i]));
end;

{ ------------------------------------------------------------------- what the matrix cannot express: one host class }

type
  ECaMine = class(Exception);
  TCaHandEv = procedure(a: Integer) of object;
  TCaHandFn = function(a: Integer): Integer of object;
  TCaHandSm = (chA, chB, chC);
  TCaHandSet = set of TCaHandSm;

  ICaHand0 = interface(IUnknown)
    ['{B7C43F10-29C1-4C7E-9E61-53C1D7A0E105}']
    function Twice(a: Integer): Integer; stdcall;
  end;

  TCaHand = class(TPersistent)
  private
    FI: Integer;
    FEv: TCaHandEv;
    FStr: string;
    FSm: TCaHandSm;
    FSet: TCaHandSet;
    FObj: TObject;
    FP: Integer;
  public
    constructor Make(a: Integer);
    constructor VMake(a: Integer); virtual;
    function SAdd(a: Integer): Integer;
    function VAdd(a: Integer): Integer; virtual;
    function DAdd(a: Integer): Integer; dynamic;
    procedure Fire(a: Integer);
    procedure Boom(kind: Integer);
    function NotVirtual(a: Integer): Integer;
    function Me: TCaHand;
  published
    property PI: Integer read FI write FI;
    property PEv: TCaHandEv read FEv write FEv;
    property PStr: string read FStr write FStr;
    property PSm: TCaHandSm read FSm write FSm;
    property PSet: TCaHandSet read FSet write FSet;
    property PObj: TObject read FObj write FObj;
    property PRO: Integer read FI;
    property PWO: Integer write FI;
    { behind these the script declares another type }
    property PBig: TCaHandSet read FSet write FSet;
    property PBigE: TCaHandSm read FSm write FSm;
    property PWordE: TCaHandSm read FSm write FSm;
    property PCardE: TCaHandSm read FSm write FSm;
    property PSm8: TCaHandSm read FSm write FSm;
    property PStrP: string read FStr write FStr;
    property PStrA: string read FStr write FStr;
    property PStrT: string read FStr write FStr;
    property PNum: TCaHandEv read FEv write FEv;
  end;

  { an object implementing an interface, which a script holds as both }
  TCaHandIC = class(TInterfacedObject, ICaHand0)
  public
    function Twice(a: Integer): Integer; stdcall;
  end;

  TCaHandV = class(TObject)
  public
    function V0(a: Integer): Integer; virtual;
    function NotV(a: Integer): Integer;
  end;

  { the conventions named in the declaration of an interface method }
  ICaDir = interface(IUnknown)
    function FReg(a: Integer): Integer; register;
    function FPas(a: Integer): Integer; pascal;
    function FCde(a: Integer): Integer; cdecl;
    function FStd(a: Integer): Integer; stdcall;
    function FSaf(a: Integer): Integer; safecall;
  end;
  TCaDir = class(TInterfacedObject, ICaDir)
  public
    function FReg(a: Integer): Integer; register;
    function FPas(a: Integer): Integer; pascal;
    function FCde(a: Integer): Integer; cdecl;
    function FStd(a: Integer): Integer; stdcall;
    function FSaf(a: Integer): Integer; safecall;
  end;

  { a Variant nothing can copy: what an event does when the copy of its parameter fails }
  TCaBadVarType = class(TCustomVariantType)
  public
    procedure Clear(var V: TVarData); override;
    procedure Copy(var Dest: TVarData; const Source: TVarData; const Indirect: Boolean); override;
  end;

  TCaHandAdded = class(TObject)
  public
    procedure Added(Declaration: tbtString);
  end;

  { a record System.Rtti cannot find: the program has none in its list of types }
  TCaHandRec = packed record
    a, b, c: Integer;
  end;
  TCaHandRecs = array of TCaHandRec;

  TCaHandBare = class(TObject)  { no RTTI: a property the importer does not know cannot be found }
  public
    B: Integer;
  end;

  ICaHand = interface(IUnknown)
    ['{B7C43F10-29C1-4C7E-9E61-53C1D7A0E103}']
    function Twice(a: Integer): Integer; stdcall;
  end;
  ICaHand2 = interface(ICaHand)
    ['{B7C43F10-29C1-4C7E-9E61-53C1D7A0E104}']
    function Thrice(a: Integer): Integer; stdcall;
    procedure BoomI; stdcall;
  end;
  TCaHandI = class(TInterfacedObject, ICaHand, ICaHand2)
  public
    function Twice(a: Integer): Integer; stdcall;
    function Thrice(a: Integer): Integer; stdcall;
    procedure BoomI; stdcall;
  end;
  TCaHandJ = class(TInterfacedObject, ICaHand)
  public
    function Twice(a: Integer): Integer; stdcall;
  end;

const
  CaGuidH0: TGUID = '{B7C43F10-29C1-4C7E-9E61-53C1D7A0E105}';
  CaGuidH1: TGUID = '{B7C43F10-29C1-4C7E-9E61-53C1D7A0E103}';
  CaGuidH2: TGUID = '{B7C43F10-29C1-4C7E-9E61-53C1D7A0E104}';

{ what a test leaves out of the run-time registration, or registers wrongly }
type
  TCaMiss = (cmNone, cmNoLibrary, cmNoClass, cmNoMethod, cmNilMethod, cmNilCtor, cmNilVCtor, cmNilPropR, cmNilPropW, cmNilEvR, cmNilEvW, cmNilNameR, cmNilNameW,
    cmBadVirtual, cmBadVCtor, cmNoFunc, cmNoProp, cmBareClass);

var
  GCaMiss: TCaMiss = cmNone;
  GCaHandObj: TCaHand;
  GCaKept: TMethod;

constructor TCaHand.Make(a: Integer);
begin
  inherited Create;
  FI := a;
end;

constructor TCaHand.VMake(a: Integer);
begin
  inherited Create;
  FI := a + 1;
end;

function TCaHand.SAdd(a: Integer): Integer;
begin
  Result := FI + a;
end;

function TCaHand.VAdd(a: Integer): Integer;
begin
  Result := FI + a + 1000;
end;

function TCaHand.DAdd(a: Integer): Integer;
begin
  Result := FI + a + 2000;
end;

function TCaHand.Me: TCaHand;
begin
  Result := Self;
end;

function TCaHand.NotVirtual(a: Integer): Integer;
begin
  Result := a;
end;

procedure TCaHand.Fire(a: Integer);
begin
  if Assigned(FEv) then
    FEv(a)
  else
    RN('noev');
end;

procedure CaRaiseKind(kind: Integer);
begin
  case kind of
    0: raise Exception.Create('boom');
    1: raise EDivByZero.Create('dz');
    2: raise EZeroDivide.Create('zd');
    3: raise EOverflow.Create('ov');
    4: raise EPSException.Create('ps', nil, 0, 0);
    5: raise TObject.Create;
    6: raise ECaMine.Create('mine');
    7: Abort;
  end;
end;

procedure TCaHand.Boom(kind: Integer);
begin
  CaRaiseKind(kind);
end;

function TCaHandI.Twice(a: Integer): Integer;
begin
  Result := a * 2;
end;

function TCaHandI.Thrice(a: Integer): Integer;
begin
  Result := a * 3;
end;

procedure TCaHandI.BoomI;
begin
  raise ECaMine.Create('intf');
end;

function TCaDir.FReg(a: Integer): Integer; begin Result := a + 1; end;
function TCaDir.FPas(a: Integer): Integer; begin Result := a + 2; end;
function TCaDir.FCde(a: Integer): Integer; begin Result := a + 3; end;
function TCaDir.FStd(a: Integer): Integer; begin Result := a + 4; end;
function TCaDir.FSaf(a: Integer): Integer; begin Result := a + 5; end;

procedure TCaBadVarType.Clear(var V: TVarData);
begin
  V.VType := varEmpty;
end;

procedure TCaBadVarType.Copy(var Dest: TVarData; const Source: TVarData; const Indirect: Boolean);
begin
  raise Exception.Create('cannot copy');
end;

procedure TCaHandAdded.Added(Declaration: tbtString);
begin
  RS('added:' + string(Declaration));
end;

function TCaHandV.V0(a: Integer): Integer;
begin
  Result := a + 700;
end;

function TCaHandV.NotV(a: Integer): Integer;
begin
  Result := a + 800;
end;

function TCaHandIC.Twice(a: Integer): Integer;
begin
  Result := a * 200;
end;

function TCaHandJ.Twice(a: Integer): Integer;
begin
  Result := a * 20;
end;

function CaMakeH: TCaHand;
begin
  Result := GCaHandObj;
end;

function CaMakeV: TCaHandV;
begin
  Result := TCaHandV.Create; { not freed: the method called instead can be the destructor, on Free Pascal it is }
end;

{ what native code hands out and then changes: a P-Char in a result, in a var parameter, in a record }
function CaRetPC: PChar;
begin
  Result := CaPC('keep');
end;

procedure CaVarPC(var a: PChar);
begin
  a := CaPC('keep');
end;

function CaRetRP: TCaRcrp;
begin
  Result.f0 := CaPC('keep');
end;

procedure CaVarRP(var a: TCaRcrp);
begin
  a.f0 := CaPC('keep');
end;

function CaRetAP: TCaArap2;
begin
  Result[0] := CaPC('keep');
  Result[1] := CaPC('keep');
end;

procedure CaOpenPC(var a: array of PChar);
begin
  a[0] := CaPC('keep');
end;

function CaMakeDir: IUnknown;
begin
  Result := ICaDir(TCaDir.Create);
end;

function CaRecR: TCaHandRec;
begin
  Result.a := 1;
  Result.b := 2;
  Result.c := 3;
end;

function CaRecsR: TCaHandRecs;
begin
  SetLength(Result, 1);
  Result[0].b := 22;
end;

{ a routine the way the engine's own are written: it answers False with nothing raised, or reports its error itself }
function CaHFalse(Caller: TPSExec; p: TPSExternalProcRec; Global, Stack: TPSStack): Boolean;
begin
  Result := False;
end;

function CaHErr(Caller: TPSExec; p: TPSExternalProcRec; Global, Stack: TPSStack): Boolean;
begin
  Caller.CMD_Err(erCustomError, 'named');
  Result := True;
end;

{ takes a parameter of any type, and says what it got }
function CaHAny(Caller: TPSExec; p: TPSExternalProcRec; Global, Stack: TPSStack): Boolean;
var
  v: TPSVariantIFC;
begin
  v := NewTPSVariantIFC(Stack[Stack.Count - 1], False);
  RI(Ord(v.aType.BaseType));
  Result := True;
end;

procedure CaStopIt;
begin
  GCaExec.Stop;
end;

function CaNilH: TCaHand;
begin
  Result := nil;
end;

function CaMakeI1: ICaHand2;
begin
  Result := TCaHandI.Create;
end;

function CaMakeJ: ICaHand;
begin
  Result := TCaHandJ.Create;
end;

function CaUnk: IUnknown;
begin
  Result := TCaHandI.Create;
end;

{ the property helpers }
procedure CaHPR(Self: TCaHand; var T: Integer);
begin
  T := Self.FI + 1;
end;

procedure CaHPW(Self: TCaHand; const T: Integer);
begin
  Self.FI := T + 1;
end;

procedure CaHER(Self: TCaHand; var T: TCaHandEv);
begin
  T := Self.FEv;
end;

procedure CaHEW(Self: TCaHand; const T: TCaHandEv);
begin
  Self.FEv := T;
end;

procedure CaHEIR(Self: TCaHand; var T: TCaHandEv; i: Integer);
begin
  RI(i);
  T := Self.FEv;
end;

procedure CaHEIW(Self: TCaHand; const T: TCaHandEv; i: Integer);
begin
  RI(i);
  Self.FEv := T;
end;

procedure CaHNR(Self: TCaHand; var T: Integer; const N: tbtString);
begin
  RS(string(N));
  T := 9;
end;

procedure CaHNW(Self: TCaHand; const T: Integer; const N: tbtString);
begin
  RS(string(N));
  RI(T);
end;

procedure CaHNIR(Self: TCaHand; var T: Integer; i: Integer; const N: tbtString);
begin
  RS(string(N));
  RI(i);
  T := 19;
end;

procedure CaHNIW(Self: TCaHand; const T: Integer; i: Integer; const N: tbtString);
begin
  RS(string(N));
  RI(i);
  RI(T);
end;

{ a method and a property whose call is written as a routine of the engine's own kind }
function CaHNamed(Caller: TPSExec; p: TPSExternalProcRec; Global, Stack: TPSStack): Boolean;
begin
  RN('named:' + string(p.Name));
  RI(NativeInt(p.Ext1));
  Result := True;
end;

function CaHPropGet(Caller: TPSExec; p: TPSExternalProcRec; Global, Stack: TPSStack): Boolean;
begin
  RN('get');
  RI(NativeInt(p.Ext1));
  if NativeInt(p.Ext1) in [43, 45] then
    VSetInt(Stack[Stack.Count - 1], 55);
  Result := True;
end;

function CaHPropSet(Caller: TPSExec; p: TPSExternalProcRec; Global, Stack: TPSStack): Boolean;
begin
  RN('set');
  RI(NativeInt(p.Ext1));
  Result := True;
end;

procedure CaBoomReg(kind: Integer); register; begin CaRaiseKind(kind); end;
procedure CaBoomPas(kind: Integer); pascal; begin CaRaiseKind(kind); end;
procedure CaBoomCde(kind: Integer); cdecl; begin CaRaiseKind(kind); end;
procedure CaBoomStd(kind: Integer); stdcall; begin CaRaiseKind(kind); end;
procedure CaBoomSaf(kind: Integer); safecall; begin CaRaiseKind(kind); end;

{ native code calling a script routine, what it does with the script's exception }
procedure CaFireCatch(ev: TCaHandEv; a: Integer);
begin
  try
    ev(a);
    RN('nothing raised');
  except
    on E: Exception do
      RN(E.ClassName + ':' + E.Message);
  end;
  RN('after');
end;

procedure CaFireFree(ev: TCaHandEv; a: Integer);
begin
  try
    ev(a);
    RN('nothing raised');
  finally
    RN('finally');
  end;
end;

procedure CaFireTwice(ev: TCaHandEv);
begin
  try
    ev(1);
  except
    on E: Exception do
      RN('first:' + E.Message);
  end;
  try
    ev(2);
  except
    on E: Exception do
      RN('second:' + E.Message);
  end;
end;

type
  TCaHandEv2 = procedure(var a: TCaHandEv; var b: TCaHandEv) of object;
  TCaHandEvV = procedure(const a: Variant) of object;

procedure CaFireSame(ev: TCaHandEv2);
var
  m: TCaHandEv;
begin
  m := nil;
  ev(m, m);
  if Assigned(m) then
    m(9)
  else
    RN('nil');
end;

var
  GCaBadVar: TCaBadVarType = nil;

procedure CaFireBadVar(ev: TCaHandEvV);
var
  v: Variant;
begin
  if GCaBadVar = nil then
    GCaBadVar := TCaBadVarType.Create;
  TVarData(v).VType := GCaBadVar.VarType;
  try
    ev(v);
    RN('called');
  except
    on E: Exception do
      RN(E.Message);
  end;
end;

{ a method native code keeps beyond the end of its script }
procedure CaKeep(ev: TCaHandEv);
begin
  GCaKept := TMethod(ev);
end;

procedure CaCallNamed(const Name: tbtString; a: Integer);
var
  ev: TCaHandEv;
begin
  TMethod(ev) := GCaExec.GetProcAsMethodN(Name);
  if Assigned(ev) then
    ev(a)
  else
    RN('no such routine');
end;

procedure CaCallNo(No: Cardinal; a: Integer);
var
  ev: TCaHandEv;
begin
  TMethod(ev) := GCaExec.GetProcAsMethod(No);
  if Assigned(ev) then
    ev(a)
  else
    RN('no routine');
end;

{ a native routine that runs a script routine by name, nested in the running script }
procedure CaRunNested(a: Integer);
var
  v: Variant;
begin
  v := GCaExec.RunProcPN([a], 'NESTED');
  RS(VarToStr(v));
end;

procedure CaHandC(S: TPSPascalCompiler);
var
  cl: TPSCompileTimeClass;
  it: TPSInterface;
begin
  SIRegisterTObject(S);
  SIRegisterTPersistent(S);
  S.AddTypeS('TCaHandEv', 'procedure(a: Integer)');
  S.AddTypeS('TCaHandFn', 'function(a: Integer): Integer');
  S.AddTypeS('TCaHandSm', '(chA, chB, chC)').ExportName := True;
  S.AddTypeS('TCaHandSet', 'set of TCaHandSm').ExportName := True;
  { a script type wider than the Delphi one behind a published property }
  S.AddTypeS('TCaHandBig', '(cb0, cb1, cb2, cb3, cb4, cb5, cb6, cb7, cb8, cb9, cb10, cb11, cb12, cb13, cb14, cb15, cb16, cb17, cb18, cb19, cb20, cb21, ' +
    'cb22, cb23, cb24, cb25, cb26, cb27, cb28, cb29, cb30, cb31, cb32, cb33, cb34, cb35, cb36, cb37, cb38, cb39)');
  S.AddTypeS('TCaHandBigS', 'set of TCaHandBig');
  cl := S.AddClass(S.FindClass('TPersistent'), TCaHand);
  cl.RegisterMethod('constructor Make(a: Integer)');
  cl.RegisterMethod('constructor VMake(a: Integer)');
  cl.RegisterMethod('function SAdd(a: Integer): Integer');
  cl.RegisterMethod('function VAdd(a: Integer): Integer');
  cl.RegisterMethod('function DAdd(a: Integer): Integer');
  cl.RegisterMethod('function NotVirtual(a: Integer): Integer');
  cl.RegisterMethod('procedure Fire(a: Integer)');
  cl.RegisterMethod('procedure Boom(kind: Integer)');
  cl.RegisterMethod('procedure Named');
  cl.RegisterMethod('function Me: TCaHand');
  cl.RegisterProperty('H', 'Integer', iptRW);
  cl.RegisterProperty('HR', 'Integer', iptR);
  cl.RegisterProperty('HW', 'Integer', iptW);
  cl.RegisterProperty('N', 'Integer', iptRW);
  cl.RegisterProperty('NP', 'Integer', iptRW);
  cl.RegisterProperty('NQ', 'Integer', iptRW);
  cl.RegisterProperty('NI', 'Integer Integer', iptRW);
  cl.RegisterProperty('E', 'TCaHandEv', iptRW);
  cl.RegisterProperty('EI', 'TCaHandEv Integer', iptRW);
  cl.RegisterProperty('EN', 'Cardinal', iptRW);
  cl.RegisterProperty('ES', 'string', iptRW);
  cl.RegisterProperty('Missing', 'Integer', iptRW);
  cl.RegisterProperty('NoSuchType', 'TCaNoSuchType', iptRW);  { dropped, as importers rely on }
  { what is published, through RTTI }
  cl.RegisterPublishedProperty('PI');
  cl.RegisterPublishedProperty('PStr');
  cl.RegisterPublishedProperty('PSm');
  cl.RegisterPublishedProperty('PSet');
  cl.RegisterPublishedProperty('PObj');
  cl.RegisterPublishedProperty('PRO');
  cl.RegisterPublishedProperty('PWO');
  cl.RegisterProperty('PEv', 'TCaHandEv', iptRW);
  { script types that do not fit the Delphi property }
  cl.RegisterProperty('PBig', 'TCaHandBigS', iptRW);
  cl.RegisterProperty('PBigE', 'TCaHandBig', iptRW);
  cl.RegisterProperty('PWordE', 'Word', iptRW);
  cl.RegisterProperty('PCardE', 'Cardinal', iptRW);
  cl.RegisterProperty('PSm8', 'Byte', iptRW);
  cl.RegisterProperty('PStrP', 'PChar', iptRW);
  cl.RegisterProperty('PStrA', 'PAnsiChar', iptRW);
  cl.RegisterProperty('PStrT', 'tbtString', iptRW);
  cl.RegisterProperty('PNum', 'Cardinal', iptRW);
  S.AddClassN(S.FindClass('TCaHand'), 'TCaHandDer');
  S.AddClassN(S.FindClass('TObject'), 'TCaHandBare').RegisterProperty('B', 'Integer', iptRW);
  S.AddClassN(S.FindClass('TObject'), 'TCaHandV').RegisterMethod('function NotV(a: Integer): Integer');
  S.AddDelphiFunction('function CaMakeV: TCaHandV');
  S.AddClassN(S.FindClass('TObject'), 'TCaHandAlias').RegisterMethod('function SAdd(a: Integer): Integer');
  S.AddDelphiFunction('function CaMakeAlias: TCaHandAlias');
  S.AddTypeS('TCaRcrp', 'record f0: PChar; end').ExportName := True;
  S.AddTypeS('TCaArap2', 'array[0..1] of PChar').ExportName := True;
  S.AddDelphiFunction('procedure CaScribble');
  S.AddDelphiFunction('function CaRetPC: PChar');
  S.AddDelphiFunction('procedure CaVarPC(var a: PChar)');
  S.AddDelphiFunction('function CaRetRP: TCaRcrp');
  S.AddDelphiFunction('procedure CaVarRP(var a: TCaRcrp)');
  S.AddDelphiFunction('function CaRetAP: TCaArap2');
  S.AddDelphiFunction('procedure CaOpenPC(var a: array of PChar)');
  with S.AddClassN(S.FindClass('TObject'), 'TCaHandDR') do
  begin
    RegisterProperty('D', 'Integer Integer', iptR);
    SetDefaultPropery('D');
  end;
  with S.AddClassN(S.FindClass('TObject'), 'TCaHandDW') do
  begin
    RegisterProperty('D', 'Integer Integer', iptW);
    SetDefaultPropery('D');
  end;
  S.AddClassN(S.FindClass('TCaHandDR'), 'TCaHandDR2');
  S.AddClassN(S.FindClass('TObject'), 'TCaAbstract').IsAbstract := True;
  S.FindClass('TCaAbstract').RegisterMethod('constructor Create');
  S.AddDelphiFunction('function CaMakeH: TCaHand');
  S.AddDelphiFunction('function CaNilH: TCaHand');
  S.AddDelphiFunction('function CaMakeBare: TCaHandBare');
  S.AddDelphiFunction('procedure CaBoomReg(kind: Integer)');
  S.AddDelphiFunction('procedure CaBoomPas(kind: Integer)');
  S.AddDelphiFunction('procedure CaBoomCde(kind: Integer)');
  S.AddDelphiFunction('procedure CaBoomStd(kind: Integer)');
  S.AddDelphiFunction('procedure CaBoomSaf(kind: Integer)');
  S.AddDelphiFunction('procedure CaFireCatch(ev: TCaHandEv; a: Integer)');
  S.AddDelphiFunction('procedure CaFireFree(ev: TCaHandEv; a: Integer)');
  S.AddDelphiFunction('procedure CaFireTwice(ev: TCaHandEv)');
  S.AddDelphiFunction('procedure CaKeep(ev: TCaHandEv)');
  S.AddDelphiFunction('procedure CaCallNamed(const Name: tbtString; a: Integer)');
  S.AddDelphiFunction('procedure CaCallNo(No: Cardinal; a: Integer)');
  S.AddDelphiFunction('procedure CaRunNested(a: Integer)');
  S.AddDelphiFunction('procedure CaMissing(a: Integer)');
  S.AddDelphiFunction('function CaUnk: IUnknown');
  it := S.AddInterface(S.FindInterface('IUnknown'), CaGuidH1, 'ICaHand');
  it.RegisterMethod('function Twice(a: Integer): Integer', cdStdCall);
  it := S.AddInterface(S.FindInterface('ICaHand'), CaGuidH2, 'ICaHand2');
  it.RegisterMethod('function Thrice(a: Integer): Integer', cdStdCall);
  it.RegisterMethod('procedure BoomI', cdStdCall);
  S.AddDelphiFunction('function CaMakeI1: ICaHand2');
  S.AddDelphiFunction('function CaMakeJ: ICaHand');
  it := S.AddInterface(S.FindInterface('IUnknown'), CaGuidH0, 'ICaHand0');
  it.RegisterMethod('function Twice(a: Integer): Integer', cdStdCall);
  S.AddClassN(S.FindClass('TObject'), 'TCaHandIC');
  S.AddDelphiFunction('function CaMakeIC: TCaHandIC');
  { the convention in the declaration overrules the one passed along }
  it := S.AddInterface(S.FindInterface('IUnknown'), CaGuidH0, 'ICaDir');
  it.RegisterMethod('function FReg(a: Integer): Integer; register;', cdStdCall);
  it.RegisterMethod('function FPas(a: Integer): Integer; pascal;', cdRegister);
  it.RegisterMethod('function FCde(a: Integer): Integer; cdecl;', cdRegister);
  it.RegisterMethod('function FStd(a: Integer): Integer; stdcall;', cdRegister);
  it.RegisterMethod('function FSaf(a: Integer): Integer; safecall;', cdRegister);
  S.AddDelphiFunction('function CaMakeDir: ICaDir');
  { a type with no export name: System.Rtti cannot find it }
  S.AddTypeS('TCaHandNoExp', 'record a, b, c: Integer; end');
  S.AddDelphiFunction('function CaRecNoExp: TCaHandNoExp');
  S.AddTypeS('TCaHandRec', 'record a, b, c: Integer; end').ExportName := True;
  S.AddDelphiFunction('function CaRecNoRtti: TCaHandRec');
  S.AddTypeS('TCaHandRecs', 'array of TCaHandRec').ExportName := True;
  S.AddDelphiFunction('function CaRecsNoRtti: TCaHandRecs');
  it := S.AddInterface(S.FindInterface('IUnknown'), CaGuidH0, 'ICaNoExp');
  it.RegisterMethod('function R: TCaHandNoExp', cdRegister);
  S.AddDelphiFunction('function CaMakeNoExp: ICaNoExp');
  S.AddDelphiFunction('procedure CaFalseProc');
  S.AddDelphiFunction('procedure CaErrProc');
  S.AddDelphiFunction('procedure CaStopIt');
  S.AddDelphiFunction('procedure AnyT(a: const)');
  S.AddTypeS('TCaHandEv2', 'procedure(var a: TCaHandEv; var b: TCaHandEv)');
  S.AddDelphiFunction('procedure CaFireSame(ev: TCaHandEv2)');
  S.AddTypeS('TCaHandEvV', 'procedure(const a: Variant)');
  S.AddDelphiFunction('procedure CaFireBadVar(ev: TCaHandEvV)');
end;

function CaMakeBare: TCaHandBare;
begin
  Result := nil;
end;

function CaMakeNoExp: IUnknown;
begin
  Result := ICaDir(TCaDir.Create); { its first method is never reached: the call layer refuses }
end;

var
  GCaIC: TCaHandIC = nil;
  GCaICRef: IUnknown = nil;

function CaMakeIC: TCaHandIC;
begin
  if GCaIC = nil then
  begin
    GCaIC := TCaHandIC.Create;
    GCaICRef := ICaHand0(GCaIC);
  end;
  Result := GCaIC;
end;

procedure CaHandE(E: TPSExec);
var
  imp: TPSRuntimeClassImporter;
  rc: TPSRuntimeClass;
begin
  GCaExec := E;
  GCaImp.Free;
  GCaImp := nil;
  E.RegisterDelphiFunction(@CaMakeH, 'CaMakeH', cdRegister);
  E.RegisterDelphiFunction(@CaNilH, 'CaNilH', cdRegister);
  E.RegisterDelphiFunction(@CaMakeBare, 'CaMakeBare', cdRegister);
  E.RegisterDelphiFunction(@CaBoomReg, 'CaBoomReg', cdRegister);
  E.RegisterDelphiFunction(@CaBoomPas, 'CaBoomPas', cdPascal);
  E.RegisterDelphiFunction(@CaBoomCde, 'CaBoomCde', cdCdecl);
  E.RegisterDelphiFunction(@CaBoomStd, 'CaBoomStd', cdStdCall);
  E.RegisterDelphiFunction(@CaBoomSaf, 'CaBoomSaf', cdSafeCall);
  E.RegisterDelphiFunction(@CaFireCatch, 'CaFireCatch', cdRegister);
  E.RegisterDelphiFunction(@CaFireFree, 'CaFireFree', cdRegister);
  E.RegisterDelphiFunction(@CaFireTwice, 'CaFireTwice', cdRegister);
  E.RegisterDelphiFunction(@CaKeep, 'CaKeep', cdRegister);
  E.RegisterDelphiFunction(@CaCallNamed, 'CaCallNamed', cdRegister);
  E.RegisterDelphiFunction(@CaCallNo, 'CaCallNo', cdRegister);
  E.RegisterDelphiFunction(@CaRunNested, 'CaRunNested', cdRegister);
  E.RegisterDelphiFunction(@CaUnk, 'CaUnk', cdRegister);
  E.RegisterDelphiFunction(@CaMakeI1, 'CaMakeI1', cdRegister);
  E.RegisterDelphiFunction(@CaMakeJ, 'CaMakeJ', cdRegister);
  E.RegisterDelphiFunction(@CaMakeIC, 'CaMakeIC', cdRegister);
  E.RegisterDelphiFunction(@CaMakeDir, 'CaMakeDir', cdRegister);
  E.RegisterDelphiFunction(@CaRecR, 'CaRecNoExp', cdRegister);
  E.RegisterDelphiFunction(@CaRecR, 'CaRecNoRtti', cdRegister);
  E.RegisterDelphiFunction(@CaRecsR, 'CaRecsNoRtti', cdRegister);
  E.RegisterDelphiFunction(@CaMakeNoExp, 'CaMakeNoExp', cdRegister);
  E.RegisterFunctionName('CAFALSEPROC', CaHFalse, nil, nil);
  E.RegisterFunctionName('CAERRPROC', CaHErr, nil, nil);
  E.RegisterFunctionName('ANYT', CaHAny, nil, nil);
  E.RegisterDelphiFunction(@CaStopIt, 'CaStopIt', cdRegister);
  E.RegisterDelphiFunction(@CaFireSame, 'CaFireSame', cdRegister);
  E.RegisterDelphiFunction(@CaFireBadVar, 'CaFireBadVar', cdRegister);
  E.RegisterDelphiFunction(@CaMakeV, 'CaMakeV', cdRegister);
  E.RegisterDelphiFunction(@CaMakeH, 'CaMakeAlias', cdRegister);
  E.RegisterDelphiFunction(@CaScribble, 'CaScribble', cdRegister);
  E.RegisterDelphiFunction(@CaRetPC, 'CaRetPC', cdRegister);
  E.RegisterDelphiFunction(@CaVarPC, 'CaVarPC', cdRegister);
  E.RegisterDelphiFunction(@CaRetRP, 'CaRetRP', cdRegister);
  E.RegisterDelphiFunction(@CaVarRP, 'CaVarRP', cdRegister);
  E.RegisterDelphiFunction(@CaRetAP, 'CaRetAP', cdRegister);
  E.RegisterDelphiFunction(@CaOpenPC, 'CaOpenPC', cdRegister);
  if GCaMiss <> cmNoFunc then
    E.RegisterDelphiFunction(@RI, 'CaMissing', cdRegister);
  if GCaMiss = cmNoLibrary then
    Exit;
  imp := CaImp(E);
  RIRegisterTObject(imp);
  RIRegisterTPersistent(imp);
  imp.Add(TCaHandBare);
  imp.Add(TCaHandIC);
  if GCaMiss = cmNoClass then
    Exit;
  rc := imp.Add(TCaHand);
  if GCaMiss = cmNilCtor then
    rc.RegisterConstructor(nil, 'Make')
  else
    rc.RegisterConstructor(@TCaHand.Make, 'Make');
  if GCaMiss = cmBadVCtor then
    rc.RegisterVirtualConstructorWrapper(nil, TCaHand, 'VMake')
  else if GCaMiss = cmNilVCtor then
    rc.RegisterVirtualConstructorWrapper(Pointer(-1), TCaHand, 'VMake')
  else
    rc.RegisterVirtualConstructor(@TCaHand.VMake, 'VMake');
  if GCaMiss = cmNilMethod then
    rc.RegisterMethod(nil, 'SAdd')
  else if GCaMiss <> cmNoMethod then
    rc.RegisterMethod(@TCaHand.SAdd, 'SAdd');
  if GCaMiss = cmBadVirtual then
    rc.RegisterVirtualMethodWrapper(Pointer(-1), TCaHand, 'VAdd')
  else
    rc.RegisterVirtualMethod(@TCaHand.VAdd, 'VAdd');
  rc.RegisterMethod(@TCaHand.DAdd, 'DAdd');
  rc.RegisterMethod(@TCaHand.NotVirtual, 'NotVirtual');
  rc.RegisterMethod(@TCaHand.Fire, 'Fire');
  rc.RegisterMethod(@TCaHand.Boom, 'Boom');
  rc.RegisterMethod(@TCaHand.Me, 'Me');
  rc.RegisterMethodName('Named', CaHNamed, Pointer(41), Pointer(42));
  if GCaMiss = cmNilPropR then
    rc.RegisterPropertyHelper(nil, @CaHPW, 'H')
  else if GCaMiss = cmNilPropW then
    rc.RegisterPropertyHelper(@CaHPR, nil, 'H')
  else
    rc.RegisterPropertyHelper(@CaHPR, @CaHPW, 'H');
  rc.RegisterPropertyHelper(@CaHPR, nil, 'HR');
  rc.RegisterPropertyHelper(nil, @CaHPW, 'HW');
  if GCaMiss = cmNilNameR then
    rc.RegisterPropertyHelperName(nil, @CaHNW, 'N')
  else if GCaMiss = cmNilNameW then
    rc.RegisterPropertyHelperName(@CaHNR, nil, 'N')
  else
    rc.RegisterPropertyHelperName(@CaHNR, @CaHNW, 'N');
  rc.RegisterPropertyHelperName(@CaHNIR, @CaHNIW, 'NI');
  rc.RegisterEventPropertyHelper(@CaHER, @CaHEW, 'EN');
  rc.RegisterEventPropertyHelper(@CaHER, @CaHEW, 'ES');
  rc.RegisterPropertyNameHelper('NP', CaHPropGet, Pointer(43), nil, Pointer(44), nil);
  rc.RegisterPropertyNameHelper('NQ', CaHPropGet, CaHPropSet, Pointer(45), nil, Pointer(46), nil);
  if GCaMiss = cmNilEvR then
    rc.RegisterEventPropertyHelper(nil, @CaHEW, 'E')
  else if GCaMiss = cmNilEvW then
    rc.RegisterEventPropertyHelper(@CaHER, nil, 'E')
  else
    rc.RegisterEventPropertyHelper(@CaHER, @CaHEW, 'E');
  rc.RegisterEventPropertyHelper(@CaHEIR, @CaHEIW, 'EI');
  imp.Add2(TCaHand, 'TCaHandAlias').RegisterMethod(@TCaHand.SAdd, 'SAdd');
  imp.Add(TCaHandV).RegisterVirtualMethod(@TCaHandV.NotV, 'NotV');
end;

{ a test with hooks of its own }
procedure H0(const Name: string; const Src: TbtString; const Want: string);
begin
  if CaHandKnown(Name) or not CaRun then
    Exit;
  T(Name, Src, Want);
end;

{ compiled, loaded and run with the type hooks of the matrix: for RunProc with each type }
function CaLoadG(const Src: TbtString; Group: Integer): TPSExec;
var
  Data: TbtAnsiString;
  Obs: string;
begin
  CaArm(Group, cfNone, '', nil, cdRegister);
  GOut := '';
  if not CompileOnly(Src, Data, Obs) then
    raise Exception.Create(Obs);
  Result := TPSExec.Create;
  CaSinks(Result);
  CaExecGo(Result);
  if not Result.LoadData(Data) then
    raise Exception.Create('LoadData');
  Result.RunScript;
end;

procedure CaGoR(const Name: string; Fn: TTestProc; const Want: string);
begin
  if not CaRun then
    Exit;
  P(Name, Fn, Want);
end;

{ the hand-written tests see this one host class; each may leave part of it out }
procedure H1(const Name: string; const Src: TbtString; const Want: string; Miss: TCaMiss = cmNone);
begin
  if CaHandKnown(Name) or not CaRun then
    Exit;
  GCaMiss := Miss;
  GCompHook := CaHandC;
  GExecHook := CaHandE;
  GCaGroup := 0;
  GCaHandObj.FI := 40;
  GCaHandObj.FEv := nil;
  if Copy(Name, 1, 5) = 'event' then
    GLeakAllowed := 96
  else
    GLeakAllowed := 0;
  T(Name, Src, Want);
  GLeakAllowed := 0;
  GCaMiss := cmNone;
end;

{ ----------------------------------------------------------------------------------------- native code runs the script }

{ compiled, loaded and run: a test goes on with the routines of the script }
function CaLoad(const Src: TbtString): TPSExec;
var
  Data: TbtAnsiString;
  Obs: string;
begin
  GCompHook := CaHandC;
  GExecHook := nil;
  GOut := '';
  if not CompileOnly(Src, Data, Obs) then
    raise Exception.Create(Obs);
  Result := TPSExec.Create;
  CaSinks(Result);
  CaHandE(Result);
  if not Result.LoadData(Data) then
    raise Exception.Create('LoadData');
  Result.RunScript;
end;

const
  CaRunSrc: TbtString =
    'function Add3(a: Integer; const b: string; c: Double): string; begin RI(a); RS(b); RF(c); Result := ''res''; end; ' +
    'procedure Proc(a: Integer); begin RI(a); end; ' +
    'function NoArgs: Integer; begin Result := 7; end; ' +
    'procedure VarIt(var a: Integer; var b: string; c: Integer); begin RI(a); RS(b); RI(c); a := 11; b := ''new''; end; ' +
    'procedure Raises(a: Integer); begin RaiseException(erCustomError, ''inside''); end; ' +
    'function Handled(a: Integer): Integer; begin try RaiseException(erCustomError, ''x''); except Result := a + 1; end; end; ' +
    'function RecArg(a: TCaRcrr8): Integer; begin Result := a.f0; end; ' +
    'function RecRes: TCaRcrr8; begin Result.f0 := 1; end; ' +
    'procedure Ev(a: Integer); begin RI(a + 500); end; ' +
    'function VarR(var a: Integer): Integer; begin a := a + 1; Result := a * 2; end; ' +
    'procedure StopIt; begin RN(''stopping''); CaStopIt; RN(''not here''); end; ' +
    'procedure UseHosts; begin CaFalseProc; CaErrProc; end; ' +
    'var g: Integer; begin g := 5; end.';

procedure CaCompR8(S: TPSPascalCompiler);
begin
  CaHandC(S);
  S.AddTypeS('TCaRcrr8', 'record f0, f1: Integer; end');
end;

function CaLoadR: TPSExec;
var
  Data: TbtAnsiString;
  Obs: string;
begin
  GCompHook := CaCompR8;
  GExecHook := nil;
  GOut := '';
  if not CompileOnly(CaRunSrc, Data, Obs) then
    raise Exception.Create(Obs);
  Result := TPSExec.Create;
  CaSinks(Result);
  CaHandE(Result);
  if not Result.LoadData(Data) then
    raise Exception.Create('LoadData');
  Result.RunScript;
end;

procedure CaP_order;
var
  E: TPSExec;
begin
  E := CaLoadR;
  try
    RS(VarToStr(E.RunProcPN([1, 'two', 3.5], 'ADD3')));
  finally
    E.Free;
  end;
end;

procedure CaP_noresult;
var
  E: TPSExec;
begin
  E := CaLoadR;
  try
    RB(VarIsNull(E.RunProcPN([9], 'PROC')));
    RI(E.RunProcPN([], 'NOARGS'));
  finally
    E.Free;
  end;
end;

procedure CaP_unknown;
var
  E: TPSExec;
begin
  E := CaLoadR;
  try
    E.RunProcPN([], 'NOSUCH');
  finally
    E.Free;
  end;
end;

procedure CaP_toofew;
var
  E: TPSExec;
begin
  E := CaLoadR;
  try
    E.RunProcPN([], 'PROC');
  finally
    E.Free;
  end;
end;

procedure CaP_toomany;
var
  E: TPSExec;
begin
  E := CaLoadR;
  try
    E.RunProcPN([1, 2], 'PROC');
  finally
    E.Free;
  end;
end;

procedure CaP_outofrange;
var
  E: TPSExec;
begin
  E := CaLoadR;
  try
    E.RunProcP([], 100000);
  finally
    E.Free;
  end;
end;

procedure CaP_invalid;
var
  E: TPSExec;
begin
  E := CaLoadR;
  try
    E.RunProcPN([1], 'RECARG');
  finally
    E.Free;
  end;
end;

procedure CaP_recres;
var
  E: TPSExec;
begin
  E := CaLoadR;
  try
    RB(VarIsNull(E.RunProcPN([], 'RECRES')));
  finally
    E.Free;
  end;
end;

procedure CaP_raises;
var
  E: TPSExec;
begin
  E := CaLoadR;
  try
    try
      E.RunProcPN([1], 'RAISES');
      RN('no exception');
    except
      on X: Exception do
        RN(X.ClassName + ':' + X.Message);
    end;
    { and the executor goes on }
    RI(E.RunProcPN([1], 'HANDLED'));
  finally
    E.Free;
  end;
end;

procedure CaP_pvar;
var
  E: TPSExec;
  a: array[0..2] of Variant;
begin
  E := CaLoadR;
  try
    a[0] := 3;
    a[1] := 'old';
    a[2] := 4;
    RB(VarIsNull(E.RunProcPVar(a, E.GetProc('VARIT'))));
    RI(a[0]);
    RS(VarToStr(a[1]));
    RI(a[2]);
  finally
    E.Free;
  end;
end;

procedure CaP_pvarerr;
var
  E: TPSExec;
  a: array[0..0] of Variant;
begin
  E := CaLoadR;
  try
    a[0] := 3;
    try
      E.RunProcPVar(a, E.GetProc('RAISES'));
    except
      on X: Exception do
        RN(X.ClassName + ':' + X.Message);
    end;
    try
      E.RunProcPVar(a, 100000);
    except
      on X: Exception do
        RN(X.Message);
    end;
    try
      E.RunProcPVar(a, E.GetProc('ADD3'));
    except
      on X: Exception do
        RN(X.Message);
    end;
    try
      E.RunProcPVar(a, E.GetProc('NOARGS'));
    except
      on X: Exception do
        RN(X.Message);
    end;
  finally
    E.Free;
  end;
end;

{ RunProc itself, with the variants made by hand }
procedure CaP_list;
var
  E: TPSExec;
  L: TPSList;
  a, r: PIFVariant;
begin
  E := CaLoadR;
  try
    L := TPSList.Create;
    try
      a := CreateHeapVariant(E.FindType2(btS32));
      VSetInt(a, 8);
      r := CreateHeapVariant(E.FindType2(btS32));
      L.Add(a);
      L.Add(r);
      RB(E.RunProc(L, E.GetProc('HANDLED')));
      RI(VGetInt(r));
    finally
      FreePIFVariantList(L);
    end;
  finally
    E.Free;
  end;
end;

{ what a var run answers with a result, and with one no Variant holds }
procedure CaP_pvarres;
var
  E: TPSExec;
  a: array[0..0] of Variant;
  none: array of Variant;
begin
  E := CaLoadR;
  try
    a[0] := 3;
    RI(E.RunProcPVar(a, E.GetProc('VARR')));
    RI(a[0]);
    SetLength(none, 0);
    RB(VarIsNull(E.RunProcPVar(none, E.GetProc('RECRES'))));
  finally
    E.Free;
  end;
end;

{ a routine that stops the run }
procedure CaP_stop;
var
  E: TPSExec;
begin
  E := CaLoadR;
  try
    RB(E.RunProc(nil, E.GetProc('STOPIT')));
    RI(Ord(E.ExceptionCode));
  finally
    E.Free;
  end;
end;

{ RunProc on a host routine that answers False, or reports its error }
procedure CaRunHost(const Name: tbtString);
var
  E: TPSExec;
  i, no: Cardinal;
begin
  E := CaLoadR;
  try
    no := InvalidVal;
    for i := 0 to E.GetProcCount - 1 do
      if E.GetProcNo(i) is TPSExternalProcRec then
        if TPSExternalProcRec(E.GetProcNo(i)).Name = Name then
          no := i;
    RB(E.RunProc(nil, no));
    RN(ErrName(E.ExceptionCode));
  finally
    E.Free;
  end;
end;

procedure CaP_hostfalse;
begin
  CaRunHost('CAFALSEPROC');
end;

procedure CaP_hostreports;
begin
  CaRunHost('CAERRPROC');
end;

procedure CaP_listbad;
var
  E: TPSExec;
  L: TPSList;
  a: PIFVariant;
begin
  E := CaLoadR;
  try
    L := TPSList.Create;
    try
      L.Add(nil);
      RB(E.RunProc(L, E.GetProc('PROC')));
      { what was pushed before the bad one goes again }
      L.Clear;
      a := CreateHeapVariant(E.FindType2(btS32));
      L.Add(a);
      L.Add(nil);
      RB(E.RunProc(L, E.GetProc('PROC')));
      DestroyHeapVariant(a);
    finally
      L.Free;
    end;
    RB(E.RunProc(nil, 100000));
    RN(ErrName(E.ExceptionCode));
  finally
    E.Free;
  end;
end;

procedure CaP_notloaded;
var
  E: TPSExec;
begin
  E := TPSExec.Create;
  try
    RB(E.RunProc(nil, 0));
    RB(E.Status = isNotLoaded);
  finally
    E.Free;
  end;
end;

{ RunProc on a host routine: what it raises becomes the executor's error }
procedure CaP_host(Kind: Integer);
var
  E: TPSExec;
  L: TPSList;
  a: PIFVariant;
  i: Cardinal;
  no: Cardinal;
  p: PIFProcRec;
begin
  GCompHook := CaHandC;
  E := CaLoad('begin CaBoomReg(-1); end.');
  try
    no := InvalidVal;
    for i := 0 to E.GetProcCount - 1 do
    begin
      p := E.GetProcNo(i);
      if (p is TPSExternalProcRec) and (TPSExternalProcRec(p).Name = 'CABOOMREG') then
        no := i;
    end;
    L := TPSList.Create;
    try
      a := CreateHeapVariant(E.FindType2(btS32));
      VSetInt(a, Kind);
      L.Add(a);
      RB(E.RunProc(L, no));
      RN(ErrName(E.ExceptionCode));
    finally
      FreePIFVariantList(L);
    end;
  finally
    E.Free;
  end;
end;

procedure CaP_host0; begin CaP_host(0); end;
procedure CaP_host1; begin CaP_host(1); end;
procedure CaP_host2; begin CaP_host(2); end;
procedure CaP_host3; begin CaP_host(3); end;
procedure CaP_host4; begin CaP_host(4); end;
procedure CaP_host5; begin CaP_host(5); end;

{ a method made from a script routine, called after RunScript and after the script's end }
procedure CaP_after;
var
  E: TPSExec;
  ev: TCaHandEv;
begin
  E := CaLoadR;
  try
    TMethod(ev) := E.GetProcAsMethodN('EV');
    ev(1);
    GCaKept := TMethod(ev);
  finally
    E.Free;
  end;
  ev := TCaHandEv(GCaKept);
  try
    ev(2);
    RN('called');
  except
    on X: Exception do
      RN(X.Message);
  end;
end;

procedure CaP_hostmethod;
var
  E: TPSExec;
  ev: TCaHandEv;
  i: Cardinal;
begin
  E := CaLoad('begin CaBoomReg(-1); end.');
  try
    for i := 0 to E.GetProcCount - 1 do
      if E.GetProcNo(i) is TPSExternalProcRec then
      begin
        TMethod(ev) := E.GetProcAsMethod(i);
        try
          ev(0);
          RN('called');
        except
          on X: Exception do
            RN(X.Message);
        end;
        Break;
      end;
  finally
    E.Free;
  end;
end;

procedure CaP_nomethod;
var
  E: TPSExec;
  m: TMethod;
begin
  E := CaLoadR;
  try
    m := E.GetProcAsMethodN('NOSUCH');
    RB(m.Code = nil);
    RB(m.Data = nil);
    m := E.GetProcAsMethod(0);
    RB(m.Code = nil);
    m := E.GetProcAsMethod(InvalidVal);
    RB(m.Code = nil);
    { the same routine twice is the same method }
    RB(E.GetProcAsMethodN('EV').Data = E.GetProcAsMethodN('EV').Data);
    RB(E.GetProcAsMethodN('EV').Data <> E.GetProcAsMethodN('PROC').Data);
  finally
    E.Free;
  end;
end;

{ ----------------------------------------------------------------------- the registration calls on the compiler's side }

procedure CaP_regerrors;
var
  C: TPSPascalCompiler;

  procedure Try1(const Name: string; const Decl: TbtString);
  begin
    try
      C.AddDelphiFunction(Decl);
      RN(Name + ':ok');
    except
      on E: Exception do
        RN(Name + ':' + E.ClassName);
    end;
  end;

begin
  C := TPSPascalCompiler.Create;
  try
    try
      C.AddDelphiFunction('procedure TooEarly');
      RN('early:ok');
    except
      on E: Exception do
        RN('early:' + E.ClassName);
    end;
  finally
    C.Free;
  end;
end;

var
  GCaAdded: TCaHandAdded;

function CaOnUses2(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
var
  cl, cl2: TPSCompileTimeClass;
  it: TPSInterface;

  procedure Try1(const Tag: string; const Decl: TbtString);
  begin
    try
      Sender.AddDelphiFunction(Decl);
      RN(Tag + ':ok');
    except
      on E: Exception do
        RN(Tag + ':' + E.ClassName);
    end;
  end;

  { the same declarations through a parser of the caller's: the errors go to the compiler's messages }
  procedure Try3(const Tag: string; const Decl: TbtString);
  var
    pr: TPSPascalParser;
  begin
    pr := TPSPascalParser.Create;
    try
      pr.SetText(Decl);
      RN(Tag);
      RB(it.RegisterMethodEx(Decl, cdStdCall, pr));
      RI(Sender.MsgCount);
    finally
      pr.Free;
    end;
  end;

  procedure Try2(const Tag: string; const PropName: TbtString);
  begin
    try
      cl.SetDefaultPropery(PropName);
      RN(Tag + ':ok');
    except
      on E: Exception do
        RN(Tag + ':' + E.ClassName);
    end;
  end;

begin
  Result := True;
  if Name <> 'SYSTEM' then
    Exit;
  GCaAdded := TCaHandAdded.Create;
  Sender.OnAddFunction := GCaAdded.Added;
  Sender.AddDelphiFunction('procedure Told(a: Integer)');
  Sender.OnAddFunction := nil;
  GCaAdded.Free;
  Sender.AllowDuplicateRegister := False;
  Sender.AddTypeS('TCaRegEn', '(cr1, cr2)');
  Sender.AddTypeS('TCaRegSet', 'set of TCaRegEn');
  Try1('bad', 'procedure');
  Try1('good', 'procedure Dup1');
  Try1('unknown type', 'procedure Dup2(a: TCaNoSuch)');
  Try1('no colon', 'procedure Dup3(a)');
  Try1('no ident', 'procedure Dup4(;)');
  Try1('array no of', 'procedure Dup5(a: array)');
  Try1('array of unknown', 'procedure Dup6(a: array of TCaNoSuch)');
  Try1('array of currency', 'procedure Dup7(a: array of Currency)');
  Try1('dup param', 'procedure Dup8(a: Integer; a: Integer)');
  Try1('open array of a set', 'procedure Dup9(a: array of TCaRegSet)');
  Try1('open array of an interface', 'procedure Dup10(a: array of IUnknown)');
  Try1('open array of a dynamic array', 'procedure Dup11(a: array of TBytes)');
  Try1('no comma', 'procedure Dup12(a b: Integer)');
  Try1('no name after comma', 'procedure Dup13(a,: Integer)');
  Try1('same name after comma', 'procedure Dup14(a, a: Integer)');
  SIRegisterTObject(Sender);
  cl := Sender.AddClassN(Sender.FindClass('TObject'), 'TCaReg');
  RB(cl.RegisterMethod('procedure GoodM'));
  RB(cl.RegisterMethod('nonsense'));
  RI(cl.Count);
  RS(string(cl.Items[0].OrgName));
  cl.RegisterProperty('Plain', 'Integer', iptRW);
  cl.RegisterProperty('Idx', 'Integer Integer', iptRW);
  Try2('default on plain', 'Plain');
  Try2('default on method', 'GoodM');
  Try2('default unknown', 'NoSuch');
  Try2('default on indexed', 'Idx');
  { a class by its Delphi type: what is published of a type the script knows comes along }
  cl2 := Sender.AddClass(Sender.FindClass('TObject'), TCaHand);
  Sender.AddTypeS('TCaHandSm', '(chA, chB, chC)');
  RB(cl2.RegisterPublishedProperty('PI'));
  RB(cl2.RegisterPublishedProperty('NoSuch'));
  RB(cl2.RegisterPublishedProperty('PSet')); { the type is not known here }
  RB(cl2.RegisterPublishedProperty('PRO'));
  RB(cl2.RegisterPublishedProperty('PWO'));
  cl2.RegisterPublishedProperties;
  RB(cl.RegisterPublishedProperty('Plain')); { no Delphi type behind it }
  cl.RegisterPublishedProperties;
  { interfaces }
  it := Sender.AddInterface(Sender.FindInterface('IUnknown'), CaGuidH1, 'ICaReg');
  RB(it.RegisterMethod('procedure I1', cdStdCall));
  RB(it.RegisterMethod('nonsense', cdStdCall));
  try
    Sender.AddInterface(Sender.FindInterface('IUnknown'), CaGuidH1, 'ICaReg');
    RN('dup interface:ok');
  except
    on E: Exception do
      RN('dup interface:' + E.ClassName);
  end;
  Sender.AllowDuplicateRegister := True;
  Try1('dup allowed', 'procedure Dup1');
  try
    it := Sender.AddInterface(Sender.FindInterface('IUnknown'), CaGuidH2, 'ICaReg');
    RB(it.Guid.D1 = CaGuidH2.D1);
    Try3('p1', 'procedure GoodP(a: Integer)');
    Try3('p2', 'function GoodF(a: Integer): Integer; stdcall;');
    Try3('p3', 'function GoodG: Integer; stdcall; other');
    Try3('p4', 'procedure GoodH; other');
    Try3('p5', 'procedure GoodI(a: const)');
    Try3('p6', 'procedure GoodJ(a, b: Integer)');
    Try3('e1', 'function');
    Try3('e2', 'procedure X(1)');
    Try3('e3', 'procedure X(a: Integer; a: Integer)');
    Try3('e4', 'procedure X(a,1: Integer)');
    Try3('e5', 'procedure X(a, a: Integer)');
    Try3('e6', 'procedure X(a)');
    Try3('e7', 'procedure X(a: array)');
    Try3('e8', 'procedure X(a: array of TCaNoSuch)');
    Try3('e9', 'procedure X(a: TCaNoSuch)');
    Try3('e10', 'procedure X(a: Integer b)');
    Try3('e11', 'function X');
    Try3('e12', 'function X: TCaNoSuch');
    Try3('e13', 'nonsense');
    try
      Sender.FindInterface('ICaNoSuch');
      RN('find:ok');
    except
      on E: Exception do
        RN('find:' + E.ClassName);
    end;
    { a class named before its parent is known, the way importers order them }
    cl := Sender.AddClassN(nil, 'TCaForward');
    RB(Sender.AddClassN(Sender.FindClass('TObject'), 'TCaForward') = cl);
    Sender.AllowDuplicateRegister := False;
    try
      Sender.AddClassN(Sender.FindClass('TObject'), 'TCaForward');
      RN('dup class:ok');
    except
      on E: Exception do
        RN('dup class:' + E.ClassName);
    end;
    try
      Sender.AddClass(Sender.FindClass('TObject'), TCaHand);
      RN('dup class2:ok');
    except
      on E: Exception do
        RN('dup class2:' + E.ClassName);
    end;
    Sender.AllowDuplicateRegister := True;
    RB(Sender.AddClass(Sender.FindClass('TObject'), TCaHand) = cl2);
    RB(Sender.AddClass(nil, TCaHand) = cl2);
    Sender.StrictPropertyRegistration := True;
    try
      cl.RegisterProperty('Strict', 'TCaNoSuch', iptRW);
      RN('strict:ok');
    except
      on E: Exception do
        RN('strict:' + E.ClassName);
    end;
    Sender.StrictPropertyRegistration := False;
  except
    on E: Exception do
      RN('dup interface:' + E.ClassName);
  end;
end;

{ an importer that goes with its executor, one that is looked through and emptied }
procedure CaP_importer;
var
  Data: TbtAnsiString;
  Obs: string;
  E: TPSExec;
  imp: TPSRuntimeClassImporter;
  old: TCompHook;
begin
  GCompHook := CaHandC;
  GExecHook := nil;
  if not CompileOnly('var o: TCaHand; begin o := CaMakeH; RI(o.SAdd(1)); end.', Data, Obs) then
    raise Exception.Create(Obs);
  E := TPSExec.Create;
  try
    CaSinks(E);
    E.RegisterDelphiFunction(@CaMakeH, 'CaMakeH', cdRegister);
    imp := TPSRuntimeClassImporter.CreateAndRegister(E, True);
    RIRegisterTObject(imp);
    RIRegisterTPersistent(imp);
    imp.Add(TCaHand).RegisterMethod(@TCaHand.SAdd, 'SAdd');
    RB(imp.FindClass('tcahand') <> nil);
    RB(imp.FindClass('nosuch') = nil);
    RB(imp.Add(TCaHand) = imp.FindClass('TCAHAND'));
    RB(E.LoadData(Data));
    E.RunScript;
  finally
    E.Free;
  end;
  imp := TPSRuntimeClassImporter.Create;
  try
    imp.Add(TCaHand);
    RB(imp.FindClass('TCaHand') <> nil);
    imp.Clear;
    RB(imp.FindClass('TCaHand') = nil);
  finally
    imp.Free;
  end;
end;

function CaOnUsesDup(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := True;
  if Name <> 'SYSTEM' then
    Exit;
  Sender.AllowDuplicateRegister := False;
  Sender.AddDelphiFunction('procedure Dup1');
  try
    Sender.AddDelphiFunction('procedure Dup1');
    RN('dup:ok');
  except
    on E: Exception do
      RN('dup:' + E.ClassName);
  end;
end;

procedure CaP_dup;
var
  C: TPSPascalCompiler;
begin
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := CaOnUsesDup;
    C.Compile('begin end.');
  finally
    C.Free;
  end;
end;

procedure CaP_uses2;
var
  Data: TbtAnsiString;
  C: TPSPascalCompiler;
begin
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := CaOnUses2;
    RB(C.Compile('begin end.'));
  finally
    C.Free;
  end;
end;

procedure PK(const Name: string; Fn: TTestProc; const Want: string);
begin
  if CaHandKnown(Name) or not CaRun then
    Exit;
  GCompHook := CaHandC;
  GExecHook := CaHandE;
  P(Name, Fn, Want);
end;

procedure CaVarConst(var a: array of const);
var
  i: Integer;
begin
  CaShowVR(a);
  for i := 0 to High(a) do
    case a[i].VType of
      vtInteger: a[i].VInteger := a[i].VInteger + 1;
      vtInt64: a[i].VInt64^ := a[i].VInt64^ + 1;
      vtExtended: a[i].VExtended^ := a[i].VExtended^ + 1;
      vtCurrency: a[i].VCurrency^ := a[i].VCurrency^ + 1;
      vtChar: a[i].VChar := 'q';
      vtWideChar: a[i].VWideChar := 'q';
      vtAnsiString: AnsiString(a[i].VAnsiString) := 'new';
      vtWideString: WideString(a[i].VWideString) := 'new';
      {$IF Declared(vtUnicodeString)}
      vtUnicodeString: UnicodeString(a[i].VUnicodeString) := 'new';
      {$IFEND}
      vtPChar: a[i].VPChar := CaPA('new');
      vtPWideChar: a[i].VPWideChar := CaPW('new');
      vtObject: a[i].VObject := nil;
    end;
end;

procedure CaVarConst2(var a: array of const; var b: array of const);
begin
  RB(@a[0] = @b[0]);
  CaVarConst(a);
  CaShowVR(b);
end;

procedure CaVarConstS(var a: array of const); stdcall;
begin
  CaVarConst(a);
end;

procedure CaVarConstC(S: TPSPascalCompiler);
begin
  S.AddDelphiFunction('procedure H(var a: array of const)');
  S.AddDelphiFunction('procedure H2(var a: array of const; var b: array of const)');
end;

procedure CaVarConstE(E: TPSExec);
begin
  E.RegisterDelphiFunction(@CaVarConst, 'H', cdRegister);
  E.RegisterDelphiFunction(@CaVarConst2, 'H2', cdRegister);
end;

{$IFDEF FPC}
{ Free Pascal has a cdecl open array as C varargs, which the routine cannot read as an array: it gets the data alone }
procedure CaFpcOpen(a: PInteger); cdecl;
begin
  RI(a^);
  Inc(a);
  RI(a^);
end;

procedure CaFpcOpen3(x: Integer; a: PInteger; z: Integer); cdecl;
begin
  RI(x);
  RI(a^);
  Inc(a);
  RI(a^);
  RI(z);
end;

procedure CaFpcConst(a: Pointer); cdecl;
begin
  RN('not called');
end;

procedure CaFpcC(S: TPSPascalCompiler);
begin
  S.AddDelphiFunction('procedure O1(const a: array of Integer)');
  S.AddDelphiFunction('procedure O3(x: Integer; const a: array of Integer; z: Integer)');
  S.AddDelphiFunction('procedure C1(const a: array of const)');
end;

procedure CaFpcE(E: TPSExec);
begin
  E.RegisterDelphiFunction(@CaFpcOpen, 'O1', cdCdecl);
  E.RegisterDelphiFunction(@CaFpcOpen3, 'O3', cdCdecl);
  E.RegisterDelphiFunction(@CaFpcConst, 'C1', cdCdecl);
end;
{$ENDIF}

procedure Sec_calls;
begin
  Section('calls');
  GCaQuiet := DirtyHeapOn or FindCmdLineSwitch('leaks', ['-'], False);
  GCompHook := CaVarConstC;
  GExecHook := CaVarConstE;
  H0('varconst.two', 'var a, b: array of ___Pointer; i: Integer; begin i := 1; a := [i]; b := [i, i]; H2(a, b); end.', 'F,0,i:1,1,i:1,i:1');
  H0('varconst.ctor', 'var i: Integer; begin i := 1; H([i]); RI(i); end.', '#C:ecVariableExpected@1:36');
  H0('varconst.var', 'var a: array of ___Pointer; begin H(a); RN(''x''); end.', '-1,x');
  H0('varconst.set', 'var a: array of ___Pointer; i: Integer; begin i := 1; SetLength(a, 1); a[0] := i; RN(''x''); H(a); RI(i); end.', '#R:erNullPointerException');
  H0('varconst.empty', 'var a: array of ___Pointer; i: Integer; begin i := 1; SetLength(a, 1); H(a); RI(i); end.', '0,P:nil,1');
  H0('varconst.twice', 'var a: array of ___Pointer; begin SetLength(a, 1); H2(a, a); RN(''y''); end.', 'T,0,P:nil,0,P:nil,y');
  H0('varconst.assign', 'var a: array of ___Pointer; i: Integer; begin i := 1; a := [i]; RN(''x''); H(a); RI(i); end.', 'x,0,i:1,1');
  H0('varconst.twice2', 'var a: array of ___Pointer; i: Integer; begin i := 1; a := [i, 5]; H2(a, a); RI(i); end.', 'T,1,i:1,i:5,1,i:2,i:6,1');
  {$IFDEF FPC}
  GCompHook := CaFpcC;
  GExecHook := CaFpcE;
  H0('fpc.cdecl.open', 'begin O1([5, 6]); end.', '5,6');
  H0('fpc.cdecl.open3', 'begin O3(1, [5, 6], 2); end.', '1,5,6,2');
  H0('fpc.cdecl.const', 'begin C1([5]); end.', '#R:erCouldNotCallProc');
  {$ENDIF}
  GCaHandObj := TCaHand.Create;
  GCaHandObj.FI := 40;

  { --- cannot import: what the script names and the host left out }
  H1('import.function', 'begin CaMissing(1); end.', '#L:erCannotImport', cmNoFunc);
  H1('import.nolibrary', 'var o: TCaHand; begin o := CaMakeH; RI(o.SAdd(1)); end.', '#L:erCannotImport', cmNoLibrary);
  H1('import.noclass', 'var o: TCaHand; begin o := CaMakeH; RI(o.SAdd(1)); end.', '#L:erCannotImport', cmNoClass);
  H1('import.nomethod', 'var o: TCaHand; begin o := CaMakeH; RI(o.SAdd(1)); end.', '#L:erCannotImport', cmNoMethod);
  H1('import.nilmethod', 'var o: TCaHand; begin o := CaMakeH; RI(o.SAdd(1)); end.', '#L:erCannotImport', cmNilMethod);
  H1('import.nilctor', 'var o: TCaHand; begin o := TCaHand.Make(1); end.', '#L:erCannotImport', cmNilCtor);
  H1('import.nilvctor', 'var o: TCaHand; begin o := TCaHand.VMake(1); end.', '#L:erCannotImport', cmNilVCtor);
  H1('import.badvctor', 'var o: TCaHand; begin o := TCaHand.VMake(1); end.', '#L:erCannotImport', cmBadVCtor);
  H1('import.badvirtual', 'var o: TCaHand; begin o := CaMakeH; RI(o.VAdd(1)); end.', '#L:erCannotImport', cmBadVirtual);
  H1('import.nilpropr', 'var o: TCaHand; begin o := CaMakeH; RI(o.H); end.', '#L:erCannotImport', cmNilPropR);
  H1('import.nilpropw', 'var o: TCaHand; begin o := CaMakeH; o.H := 1; end.', '#L:erCannotImport', cmNilPropW);
  H1('import.nilpropr.unused', 'var o: TCaHand; begin o := CaMakeH; o.H := 1; RN(''w''); end.', 'w', cmNilPropR);
  H1('import.nilevr', 'var o: TCaHand; e: TCaHandEv; begin o := CaMakeH; e := o.E; end.', '#L:erCannotImport', cmNilEvR);
  H1('import.nilevw', 'var o: TCaHand; begin o := CaMakeH; o.E := nil; end.', '#L:erCannotImport', cmNilEvW);
  H1('import.nilnamer', 'var o: TCaHand; begin o := CaMakeH; RI(o.N); end.', '#L:erCannotImport', cmNilNameR);
  H1('import.nilnamew', 'var o: TCaHand; begin o := CaMakeH; o.N := 1; end.', '#L:erCannotImport', cmNilNameW);
  H1('import.noprop', 'var o: TCaHand; begin o := CaMakeH; RI(o.Missing); end.', '#L:erCannotImport');
  H1('import.bareprop', 'var o: TCaHandBare; begin o := CaMakeBare; RI(o.B); end.', '#L:erCannotImport');
  H1('import.unusedmissing', 'begin RN(''fine''); end.', 'fine', cmNoFunc);

  { --- calling on nothing }
  H1('nil.method', 'var o: TCaHand; begin o := CaNilH; RN(''a''); o.SAdd(1); RN(''b''); end.', 'a#R:erNullPointerException');
  H1('nil.method.catch', 'var o: TCaHand; begin o := CaNilH; try o.SAdd(1); except RS(ExceptionToString(ExceptionType, ExceptionParam)); end; RN(''b''); end.', 'Null Pointer Exception,b');
  H1('nil.free', 'var o: TCaHand; begin o := CaNilH; o.Free; RN(''b''); end.', 'b');
  H1('nil.helper.read', 'var o: TCaHand; begin o := CaNilH; RI(o.H); end.', '#R:erCouldNotCallProc');
  H1('nil.helper.write', 'var o: TCaHand; begin o := CaNilH; o.H := 1; end.', '#R:erCouldNotCallProc');
  H1('nil.name.read', 'var o: TCaHand; begin o := CaNilH; RI(o.N); end.', '#R:erCouldNotCallProc');
  H1('nil.name.write', 'var o: TCaHand; begin o := CaNilH; o.N := 1; end.', '#R:erCouldNotCallProc');
  H1('nil.event.read', 'var o: TCaHand; e: TCaHandEv; begin o := CaNilH; e := o.E; end.', '#R:erCouldNotCallProc');
  H1('nil.event.write', 'var o: TCaHand; begin o := CaNilH; o.E := nil; end.', '#R:erCouldNotCallProc');
  H1('nil.rtti.read', 'var o: TCaHand; begin o := CaNilH; RI(o.PI); end.', '#R:erCouldNotCallProc');
  H1('nil.rtti.write', 'var o: TCaHand; begin o := CaNilH; o.PI := 1; end.', '#R:erCouldNotCallProc');
  H1('nil.interface', 'var i: ICaHand; begin i := nil; RI(i.Twice(1)); end.', '#R:erNullPointerException');

  { --- the forms a little off the matrix }
  H1('form.ctor.value', 'var o: TCaHand; begin o := TCaHand.Make(3); RI(o.PI); o.Free; end.', '3');
  H1('form.vctor.value', 'var o: TCaHand; begin o := TCaHand.VMake(3); RI(o.PI); o.Free; end.', '4');
  H1('form.ctor.unknownclass', 'var o: TCaHandDer; begin o := TCaHandDer.Make(3); RN(''x''); end.', '#R:erCouldNotCallProc');
  H1('form.vctor.unknownclass', 'var o: TCaHandDer; begin o := TCaHandDer.VMake(3); RN(''x''); end.', '#R:erCouldNotCallProc');
  H1('form.virtual', 'var o: TCaHand; begin o := CaMakeH; RI(o.VAdd(1)); end.', '1041');
  H1('form.dynamic', 'var o: TCaHand; begin o := CaMakeH; RI(o.DAdd(1)); end.', '2041');
  H1('form.twice', 'var o: TCaHand; begin o := CaMakeH; RI(o.SAdd(1)); RI(o.SAdd(2)); RI(o.VAdd(3)); RI(o.VAdd(4)); o.H := 1; o.H := 2; RI(o.H); RI(o.H); end.', '41,42,1043,1044,4,4');
  H1('form.named', 'var o: TCaHand; begin o := CaMakeH; o.Named; end.', 'named:NAMED,41');
  H1('form.namehelper', 'var o: TCaHand; begin o := CaMakeH; o.N := 5; RI(o.N); end.', 'N,5,N,9');
  H1('form.propnamehelper.one', 'var o: TCaHand; begin o := CaMakeH; o.NP := 5; RI(o.NP); end.', 'get,44,get,43,55');
  H1('form.propnamehelper.two', 'var o: TCaHand; begin o := CaMakeH; o.NQ := 5; RI(o.NQ); end.', 'set,46,get,45,55');
  H1('form.readonly', 'var o: TCaHand; begin o := CaMakeH; o.HR := 1; end.', '#C:ecReadOnlyProperty@1:46');
  H1('form.writeonly', 'var o: TCaHand; begin o := CaMakeH; RI(o.HW); end.', '#C:ecWriteOnlyProperty@1:44');
  H1('form.readonly.ok', 'var o: TCaHand; begin o := CaMakeH; RI(o.HR); end.', '41');
  H1('form.writeonly.ok', 'var o: TCaHand; begin o := CaMakeH; o.HW := 1; RN(''w''); end.', 'w');
  H1('form.rtti.readonly', 'var o: TCaHand; begin o := CaMakeH; o.PRO := 1; end.', '#C:ecReadOnlyProperty@1:47');
  H1('form.rtti.writeonly', 'var o: TCaHand; begin o := CaMakeH; RI(o.PWO); end.', '#C:ecWriteOnlyProperty@1:45');
  H1('form.rtti.ro.ok', 'var o: TCaHand; begin o := CaMakeH; RI(o.PRO); end.', '40');
  H1('form.rtti.wo.ok', 'var o: TCaHand; begin o := CaMakeH; o.PWO := 40; RN(''w''); RI(o.PI); end.', 'w,40');
  H1('form.rtti.string', 'var o: TCaHand; begin o := CaMakeH; o.PStr := ''s1''; RS(o.PStr); end.', 's1');
  H1('form.rtti.enum', 'var o: TCaHand; begin o := CaMakeH; o.PSm := chC; RI(Ord(o.PSm)); end.', '2');
  H1('form.rtti.set', 'var o: TCaHand; s: TCaHandSet; begin o := CaMakeH; o.PSet := [chA, chC]; s := o.PSet; RB(chA in s); RB(chB in s); RB(chC in s); end.', 'T,F,T');
  H1('form.rtti.object', 'var o: TCaHand; begin o := CaMakeH; o.PObj := o; RB(o.PObj = o); o.PObj := nil; RB(o.PObj = nil); end.', 'T,T');
  H1('form.rtti.bigset.write', 'var o: TCaHand; begin o := CaMakeH; o.PBig := [cb1]; RN(''x''); end.', '#R:ErOutOfRange');
  H1('form.rtti.bigset.read', 'var o: TCaHand; s: TCaHandBigS; begin o := CaMakeH; s := o.PBig; RN(''x''); end.', '#R:ErOutOfRange');
  H1('form.rtti.bigenum.ok', 'var o: TCaHand; begin o := CaMakeH; o.PBigE := cb2; RI(Ord(o.PBigE)); end.', '2');
  H1('form.rtti.bigenum.range', 'var o: TCaHand; begin o := CaMakeH; o.PBigE := cb3; RN(''x''); end.', '#R:ErOutOfRange');
  H1('form.rtti.word.range', 'var o: TCaHand; begin o := CaMakeH; o.PWordE := 3; RN(''x''); end.', '#R:ErOutOfRange');
  H1('form.rtti.word.ok', 'var o: TCaHand; begin o := CaMakeH; o.PWordE := 1; RI(o.PWordE); end.', '1');
  H1('form.rtti.card.range', 'var o: TCaHand; begin o := CaMakeH; o.PCardE := 3; RN(''x''); end.', '#R:ErOutOfRange');
  H1('form.rtti.card.ok', 'var o: TCaHand; begin o := CaMakeH; o.PCardE := 1; RI(o.PCardE); end.', '1');
  H1('form.rtti.byte.range', 'var o: TCaHand; begin o := CaMakeH; o.PSm8 := 3; RN(''x''); end.', '#R:ErOutOfRange');
  H1('form.rtti.pchar.write', 'var o: TCaHand; p: PChar; begin o := CaMakeH; p := ''viap''; o.PStrP := p; RS(o.PStr); end.', 'viap');
  H1('form.rtti.pchar.read', 'var o: TCaHand; p: PChar; begin o := CaMakeH; p := o.PStrP; RN(''x''); end.', 'x');
  H1('form.rtti.pansi.write', 'var o: TCaHand; p: PAnsiChar; begin o := CaMakeH; p := ''viaq''; o.PStrA := p; RS(o.PStr); end.', 'viaq');
  H1('form.rtti.number.ok', 'procedure Ev(a: Integer); begin RI(a + 9); end; var o: TCaHand; begin o := CaMakeH; o.PNum := 0; o.Fire(1); RI(o.PNum); end.', 'noev,0');
  H1('form.rtti.number.range', 'var o: TCaHand; begin o := CaMakeH; o.PNum := 100000; RN(''x''); end.', '#R:erOutOfProcRange');
  H1('form.namehelper.index', 'var o: TCaHand; begin o := CaMakeH; o.NI[4] := 5; RI(o.NI[6]); end.', 'NI,4,5,NI,6,19');
  H1('form.rtti.tbtstring', 'var o: TCaHand; t: tbtString; begin o := CaMakeH; t := ''viat''; o.PStrT := t; t := ''''; t := o.PStrT; RS(t); end.', 'viat');
  H1('form.ctor.twice', 'var o: TCaHand; begin o := TCaHand.Make(1); o.Free; o := TCaHand.Make(2); RI(o.PI); o.Free; end.', '2');
  H1('form.iface.directive', 'var d: ICaDir; begin d := CaMakeDir; RI(d.FReg(10)); RI(d.FPas(10)); RI(d.FCde(10)); RI(d.FStd(10)); RI(d.FSaf(10)); end.', '11,12,13,14,15');
  H1('form.named.false', 'begin CaFalseProc; RN(''x''); end.', '#R:erCouldNotCallProc');
  H1('form.named.false.catch', 'begin try CaFalseProc; except RN(''caught''); end; RN(''y''); end.', 'caught,y');
  H1('form.named.reports', 'begin CaErrProc; RN(''x''); end.', '#R:erCustomError:named');
  H1('form.named.reports.catch', 'begin try CaErrProc; except RS(ExceptionParam); end; RN(''y''); end.', 'named,y');
  H1('form.anytype', 'var i: Integer; d: Double; begin i := 1; d := 1; AnyT(i); AnyT(d); end.', '6,8');
  H1('rtti.result.noexport', 'var r: TCaHandNoExp; begin r := CaRecNoExp; RI(r.b); end.', '2');
  H1('rtti.result.notinunit', 'var r: TCaHandRec; begin r := CaRecNoRtti; RI(r.b); end.', '2');
  H1('rtti.result.dynarray.notinunit', 'var r: TCaHandRecs; begin r := CaRecsNoRtti; RI(r[0].b); end.', '22');
  H1('rtti.result.interface', 'var i: ICaNoExp; r: TCaHandNoExp; begin i := CaMakeNoExp; r := i.R; RN(''called''); end.', 'called');
  H1('form.alias', 'var o: TCaHandAlias; begin o := CaMakeAlias; RI(o.SAdd(2)); end.', '42');
  H1('form.virtual.notvirtual', 'var o: TCaHandV; begin o := CaMakeV; RI(o.NotV(1)); end.', '#L:erCannotImport');

  { --- what native code hands out is copied, and what it later does to its text does not reach the script }
  H1('keep.result', 'var p: PChar; begin p := CaRetPC; CaScribble; RS(p); end.', 'keep');
  H1('keep.var', 'var p: PChar; begin p := ''''; CaVarPC(p); CaScribble; RS(p); end.', 'keep');
  H1('keep.record.result', 'var r: TCaRcrp; begin r := CaRetRP; CaScribble; RS(r.f0); end.', 'keep');
  H1('keep.record.var', 'var r: TCaRcrp; begin r.f0 := ''''; CaVarRP(r); CaScribble; RS(r.f0); end.', 'keep');
  H1('keep.array.result', 'var r: TCaArap2; begin r := CaRetAP; CaScribble; RS(r[1]); end.', 'keep');
  H1('keep.open.var', 'var a: array of PChar; begin SetLength(a, 1); a[0] := ''''; CaOpenPC(a); CaScribble; RS(a[0]); end.', 'keep');

  { --- the ways of naming a member, in the compiler }
  H1('access.with', 'var o: TCaHand; begin o := CaMakeH; with o do begin H := 1; RI(H); RI(SAdd(1)); end; end.', '3,3');
  H1('access.with.intf', 'var i: ICaHand; begin i := CaMakeJ; with i do RI(Twice(1)); end.', '20');
  H1('access.with.outer', 'var o: TCaHand; x: Integer; begin o := CaMakeH; x := 2; with o do RI(x); end.', '2');
  H1('access.chain', 'var o: TCaHand; begin o := CaMakeH; RI(o.Me.SAdd(1)); o.Me.Me.H := 5; RI(o.Me.H); end.', '41,7');
  H1('access.noident', 'var o: TCaHand; begin o := CaMakeH; o.1; end.', '#C:ecIdentifierExpected@1:39');
  H1('access.unknown', 'var o: TCaHand; begin o := CaMakeH; o.NoSuch; end.', '#C:ecUnknownIdentifier@1:39');
  H1('access.intf.noident', 'var i: ICaHand; begin i := CaMakeJ; i.1; end.', '#C:ecIdentifierExpected@1:39');
  H1('access.intf.unknown', 'var i: ICaHand; begin i := CaMakeJ; i.NoSuch; end.', '#C:ecUnknownIdentifier@1:39');
  H1('access.intf.inherited', 'var i: ICaHand2; begin i := CaMakeI1; RI(i.Twice(5)); RI(i.Thrice(5)); RI(i.Twice(6)); end.', '10,15,12');
  H1('access.nodefault', 'var o: TCaHand; begin o := CaMakeH; RI(o[1]); end.', '#C:ecPeriodExpected@1:41');
  H1('access.default.readonly', 'var o: TCaHandDR; begin o[1] := 2; end.', '#C:ecReadOnlyProperty@1:34');
  H1('access.default.writeonly', 'var o: TCaHandDW; begin RI(o[1]); end.', '#C:ecWriteOnlyProperty@1:32');
  H1('access.default.inherited', 'var o: TCaHandDR2; begin o[1] := 2; end.', '#C:ecReadOnlyProperty@1:35');
  H1('access.class.unknown', 'begin TCaHand.NoSuch(1); end.', '#C:ecUnknownIdentifier@1:15');
  H1('access.class.noperiod', 'begin TCaHand; end.', '#C:ecVariableExpected@1:14');
  H1('access.class.notctor', 'begin TCaHand.SAdd(1); end.', '#C:ecUnknownIdentifier@1:15');
  H1('access.notaclass', 'begin Integer.Foo; end.', '#C:ecClassTypeExpected@1:14');
  H1('access.index.wrongtype', 'var o: TCaHand; x: TCaHandEv; begin o := CaMakeH; x := o.EI[''x'']; end.', '#C:ecTypeMismatch@1:65');
  H1('access.index.missing', 'var o: TCaHand; x: TCaHandEv; begin o := CaMakeH; x := o.EI; end.', '#C:ecInvalidnumberOfParameters@1:60');
  H1('access.index.onplain', 'var o: TCaHand; begin o := CaMakeH; RI(o.H[1]); end.', '#C:ecSemicolonExpected@1:43');
  H1('access.args.none', 'var o: TCaHand; begin o := CaMakeH; o.SAdd; end.', '#C:ecInvalidnumberOfParameters@1:43');
  H1('access.args.many', 'var o: TCaHand; begin o := CaMakeH; o.SAdd(1, 2); end.', '#C:ecInvalidnumberOfParameters@1:49');
  H1('access.args.type', 'var o: TCaHand; begin o := CaMakeH; o.SAdd(''x''); end.', '#C:ecTypeMismatch@1:48');
  H1('access.intf.args', 'var i: ICaHand; begin i := CaMakeJ; i.Twice; end.', '#C:ecInvalidnumberOfParameters@1:44');
  H1('access.assign.type', 'var o: TCaHand; begin o := CaMakeH; o.H := ''x''; end.', '#C:ecTypeMismatch@1:47');
  H1('access.noresult', 'var o: TCaHand; begin o := CaMakeH; RI(o.Fire(1)); end.', '#C:ecTypeMismatch@1:50');
  H1('access.var.property', 'procedure V(var a: Integer); begin a := 1; end; var o: TCaHand; begin o := CaMakeH; V(o.H); end.', '#C:ecVariableExpected@1:90');
  H1('access.cast.unclosed', 'var o: TCaHand; p: TPersistent; begin p := TPersistent(o; end.', '#C:ecCloseRoundExpected@1:57');
  H1('access.cast.fromint', 'var o: TCaHand; begin o := TCaHand(1); RN(''x''); end.', {$IFDEF CPUX64}'#C:ecTypeMismatch@1:37'{$ELSE}'#C:ecTypeMismatch@1:38'{$ENDIF});
  H1('access.cast.chain', 'var o: TCaHand; p: TPersistent; begin o := CaMakeH; p := o; RI(TCaHand(p).SAdd(1)); end.', '41');
  H1('access.free.twice', 'var o: TCaHand; begin o := TCaHand.Make(1); o.Free; o := nil; o.Free; RN(''ok''); end.', 'ok');

  { --- exceptions from native code, by convention and form }
  H1('raise.reg', 'begin CaBoomReg(0); RN(''not here''); end.', '#R:erException');
  H1('raise.pas', 'begin CaBoomPas(0); RN(''not here''); end.', '#R:erException');
  H1('raise.cde', 'begin CaBoomCde(0); RN(''not here''); end.', '#R:erException');
  H1('raise.std', 'begin CaBoomStd(0); RN(''not here''); end.', '#R:erException');
  H1('raise.saf', 'begin CaBoomSaf(0); RN(''not here''); end.', '#R:erException');
  H1('raise.catch.reg', 'begin try CaBoomReg(0); except RN(''c''); RS(ExceptionParam); end; RN(''after''); end.', 'c,boom,after');
  H1('raise.catch.pas', 'begin try CaBoomPas(0); except RN(''c''); RS(ExceptionParam); end; RN(''after''); end.', 'c,boom,after');
  H1('raise.catch.cde', 'begin try CaBoomCde(0); except RN(''c''); RS(ExceptionParam); end; RN(''after''); end.', 'c,boom,after');
  H1('raise.catch.std', 'begin try CaBoomStd(0); except RN(''c''); RS(ExceptionParam); end; RN(''after''); end.', 'c,boom,after');
  H1('raise.catch.saf', 'begin try CaBoomSaf(0); except RN(''c''); end; RN(''after''); end.', 'c,after');
  H1('raise.divbyzero', 'begin CaBoomReg(1); end.', '#R:ErDivideByZero');
  H1('raise.zerodivide', 'begin CaBoomStd(2); end.', '#R:ErDivideByZero');
  H1('raise.overflow', 'begin CaBoomCde(3); end.', '#R:ErMathError');
  H1('raise.psexception', 'begin CaBoomReg(4); end.', '#R:erCustomError:ps');
  H1('raise.tobject', 'begin CaBoomReg(5); end.', '#R:erException');
  H1('raise.mine', 'begin CaBoomPas(6); end.', '#R:erException');
  H1('raise.abort', 'begin CaBoomReg(7); end.', '#R:erException');
  H1('raise.method', 'var o: TCaHand; begin o := CaMakeH; o.Boom(0); end.', '#R:erException');
  H1('raise.method.catch', 'var o: TCaHand; begin o := CaMakeH; try o.Boom(6); except RS(ExceptionParam); end; RN(''after''); end.', 'mine,after');
  H1('raise.interface', 'var i: ICaHand2; begin i := CaMakeI1; i.BoomI; RN(''not here''); end.', '#R:erException');
  H1('raise.interface.catch', 'var i: ICaHand2; begin i := CaMakeI1; try i.BoomI; except RS(ExceptionParam); end; RN(''after''); end.', 'intf,after');

  {$IFDEF CA_NOHANDLER}
  H1('event.nohandler', 'procedure Ev(a: Integer); begin RI(a); end; begin CaFireFree(@Ev, 1); end.', '#R:erException');
  H1('event.nohandler.catch', 'procedure Ev(a: Integer); begin RI(a); end; begin try CaFireFree(@Ev, 1); except RS(ExceptionParam); end; end.',
    'A script method cannot be bound to a native event on this platform');
  {$ELSE}
  { --- a script's exception in an event, back through native code }
  H1('event.raise.caught', 'procedure Ev(a: Integer); begin RI(a); RaiseException(erCustomError, ''inside''); RN(''not here''); end; begin CaFireCatch(@Ev, 1); RN(''script goes on''); end.', '1,EPSException:inside,after,script goes on');
  H1('event.raise.through', 'procedure Ev(a: Integer); begin RaiseException(erCustomError, ''inside''); end; begin CaFireFree(@Ev, 1); RN(''not here''); end.', 'finally#R:erCustomError:inside');
  H1('event.raise.scriptcatch', 'procedure Ev(a: Integer); begin RaiseException(erCustomError, ''inside''); end; begin try CaFireFree(@Ev, 1); RN(''not here''); except RS(ExceptionParam); end; RN(''after''); end.', 'finally,inside,after');
  H1('event.raise.selfhandled', 'procedure Ev(a: Integer); begin try RaiseException(erCustomError, ''inside''); except RN(''handled''); end; RN(''on''); end; begin CaFireCatch(@Ev, 1); end.', 'handled,on,nothing raised,after');
  H1('event.raise.finally', 'procedure Ev(a: Integer); begin try RaiseException(erCustomError, ''inside''); finally RN(''sfinally''); end; end; begin CaFireCatch(@Ev, 1); end.', 'sfinally,EPSException:inside,after');
  H1('event.raise.divzero', 'procedure Ev(a: Integer); var z: Integer; begin z := 0; RI(a div z); end; begin CaFireCatch(@Ev, 1); end.', 'EDivByZero:Division by zero,after');
  H1('event.raise.nativeinside', 'procedure Ev(a: Integer); begin CaBoomReg(6); end; begin CaFireCatch(@Ev, 1); end.', 'ECaMine:mine,after');
  H1('event.raise.nativethrough', 'procedure Ev(a: Integer); begin CaBoomReg(6); end; begin try CaFireFree(@Ev, 1); except RS(ExceptionParam); end; end.', 'finally,mine');
  H1('event.raise.twice', 'var n: Integer; procedure Ev(a: Integer); begin n := n + 1; if a = 1 then RaiseException(erCustomError, ''first''); RI(n); end; begin CaFireTwice(@Ev); RI(n); end.', 'first:first,2,2');
  H1('event.nested', 'procedure Inner(a: Integer); begin RI(a); end; procedure Ev(a: Integer); begin RI(a); CaFireFree(@Inner, a + 1); end; begin CaFireFree(@Ev, 1); end.', '1,2,nothing raised,finally,nothing raised,finally');
  H1('event.recursive', 'procedure Ev(a: Integer); begin RI(a); if a < 3 then CaFireFree(@Ev, a + 1); end; begin CaFireFree(@Ev, 1); end.', '1,2,3,nothing raised,finally,nothing raised,finally,nothing raised,finally');
  H1('event.runproc.raises', 'function Nested(a: Integer): string; begin RaiseException(erCustomError, ''inner''); end; begin try CaRunNested(5); except RS(ExceptionParam); end; RN(''after''); end.', 'inner,after');
  H1('event.runproc.raises.through', 'function Nested(a: Integer): string; begin RaiseException(erCustomError, ''inner''); end; begin CaRunNested(5); RN(''not here''); end.', '#R:erCustomError:inner');
  H1('event.runproc.native', 'function Nested(a: Integer): string; begin CaBoomReg(6); end; begin try CaRunNested(5); except RS(ExceptionParam); end; RN(''after''); end.', 'mine,after');
  H1('event.method.shared', 'procedure Inner(a: Integer); begin RI(a + 100); end; procedure Ev(var a: TCaHandEv; var b: TCaHandEv); begin a := @Inner; b(5); end; begin CaFireSame(@Ev); end.', '105,109');
  H1('event.variant.badcopy', 'procedure Ev(const a: Variant); begin RN(''not here''); end; begin CaFireBadVar(@Ev); RN(''on''); end.', 'Invalid parameter,on');
  H1('event.kept', 'procedure Ev(a: Integer); begin RI(a); end; begin CaKeep(@Ev); end.', '');
  H1('event.byname', 'procedure Ev(a: Integer); begin RI(a + 100); end; begin CaCallNamed(''EV'', 1); CaCallNamed(''NOSUCH'', 1); end.', '101,no such routine');
  H1('event.bynumber', 'procedure Ev(a: Integer); begin RI(a + 100); end; begin CaCallNo(0, 1); CaCallNo(4294967295, 1); end.', 'no routine,no routine');
  H1('event.runproc.nested', 'function Nested(a: Integer): string; begin RI(a); Result := ''n''; end; begin CaRunNested(5); RN(''after''); end.', '5,n,after');

  { --- event properties }
  H1('eventprop.helper', 'procedure Ev(a: Integer); begin RI(a + 1); end; var o: TCaHand; begin o := CaMakeH; o.E := @Ev; o.Fire(1); o.E := nil; o.Fire(2); end.', '2,noev');
  H1('eventprop.helper.read', 'procedure Ev(a: Integer); begin RI(a + 1); end; var o: TCaHand; x: TCaHandEv; begin o := CaMakeH; o.E := @Ev; x := o.E; x(5); o.E := x; o.Fire(6); o.E := nil; x := o.E; RB(x = nil); end.', '6,7,T');
  H1('eventprop.helper.index', 'procedure Ev(a: Integer); begin RI(a + 1); end; var o: TCaHand; x: TCaHandEv; begin o := CaMakeH; o.EI[7] := @Ev; o.Fire(1); x := o.EI[8]; x(2); o.E := nil; end.', '7,2,8,3');
  H1('eventprop.rtti', 'procedure Ev(a: Integer); begin RI(a + 2); end; var o: TCaHand; x: TCaHandEv; begin o := CaMakeH; o.PEv := @Ev; o.Fire(1); x := o.PEv; x(5); o.PEv := nil; o.Fire(2); x := o.PEv; RB(x = nil); end.', '3,7,noev,T');
  H1('eventprop.fromanother', 'procedure Ev(a: Integer); begin RI(a + 3); end; var o: TCaHand; begin o := CaMakeH; o.E := @Ev; o.PEv := o.E; o.Fire(1); o.E := nil; end.', '4');

  {$ENDIF}

  {$IFDEF CA_HANDLER}
  H1('eventprop.number.read', 'procedure Ev(a: Integer); begin RI(a); end; var o: TCaHand; begin o := CaMakeH; RI(o.EN); o.E := @Ev; RB(o.EN <> 0); o.E := nil; end.', '0,T');
  {$ENDIF}
  H1('eventprop.number.write', 'var o: TCaHand; begin o := CaMakeH; o.EN := 1; RN(''x''); end.', '#R:ErTypeMismatch');
  H1('eventprop.string.read', 'var o: TCaHand; s: string; begin o := CaMakeH; s := o.ES; RN(''x''); end.', '#R:erNullPointerException');
  H1('eventprop.string.write', 'var o: TCaHand; begin o := CaMakeH; o.ES := ''x''; RN(''x''); end.', '#R:erNullPointerException');

  { --- casts and what they check }
  H1('cast.class.unknownclass', 'var p: TPersistent; d: TCaHandDer; begin p := CaMakeH; d := TCaHandDer(p); RN(''x''); end.', '#R:erCouldNotCallProc');
  H1('cast.class.twice', 'var o: TCaHand; p: TPersistent; begin o := CaMakeH; p := o; RB(TCaHand(p) = o); RB(TCaHand(p) = o); RB(TPersistent(o) = p); end.', 'T,T,T');
  H1('cast.intf.twice', 'var u: ICaHand; i: ICaHand2; begin u := CaMakeI1; i := ICaHand2(u); i := ICaHand2(u); RI(i.Thrice(1)); end.', '3');
  H1('assign.intf.fromint', 'var i: ICaHand; begin i := 5; end.', '#C:ecTypeMismatch@1:29');
  H1('cast.class.ok', 'var o: TCaHand; p: TPersistent; begin o := CaMakeH; p := o; RB(TCaHand(p) = o); end.', 'T');
  H1('cast.class.bad', 'var o: TCaHand; p: TPersistent; b: TCaHandBare; begin o := CaMakeH; p := o; b := TCaHandBare(p); RN(''x''); end.', '#R:erCustomError:Cannot cast an object');
  H1('cast.class.tointeger', 'var o: TCaHand; i: NativeInt; begin o := CaMakeH; i := NativeInt(o); RB(i <> 0); end.', 'T');
  H1('cast.intf.down.ok', 'var u: ICaHand; i: ICaHand2; begin u := CaMakeI1; i := ICaHand2(u); RI(i.Thrice(2)); RI(i.Twice(2)); end.', '6,4');
  H1('cast.intf.down.bad', 'var u: ICaHand; i: ICaHand2; begin u := CaMakeJ; i := ICaHand2(u); RN(''x''); end.', '#R:erCustomError:Cannot cast an interface {B7C43F10-29C1-4C7E-9E61-53C1D7A0E104}');
  H1('cast.intf.down.catch', 'var u: ICaHand; i: ICaHand2; begin u := CaMakeJ; try i := ICaHand2(u); except RN(''caught''); end; RN(''after''); end.', 'caught,after');
  H1('cast.intf.toclass', 'var u: ICaHand; o: TCaHand; begin u := CaMakeJ; o := TCaHand(u); end.', '#C:ecTypeMismatch@1:63');
  H1('cast.intf.nil', 'var u: ICaHand; i: ICaHand2; begin u := nil; i := ICaHand2(u); RB(i = nil); end.', 'T');
  H1('assign.intf.up', 'var u: ICaHand; i: ICaHand2; begin i := CaMakeI1; u := i; RI(u.Twice(4)); end.', '8');
  H1('assign.intf.down', 'var u: ICaHand; i: ICaHand2; begin u := CaMakeI1; i := u; end.', '#C:ecTypeMismatch@1:57');
  H1('assign.intf.unknown', 'var u: IUnknown; i: ICaHand2; begin i := CaMakeI1; u := i; RB(u <> nil); u := CaUnk; RB(u <> nil); u := nil; RB(u = nil); end.', 'T,T,T');
  H1('assign.intf.frominterface', 'var u: IInterface; i: ICaHand; begin i := CaMakeJ; u := i; RB(u <> nil); end.', 'T');
  H1('assign.class.up', 'var o: TCaHand; p: TPersistent; begin o := CaMakeH; p := o; RB(p <> nil); end.', 'T');
  H1('assign.class.down', 'var o: TCaHand; p: TPersistent; begin o := p; end.', '#C:ecTypeMismatch@1:45');
  H1('assign.class.nil', 'var o: TCaHand; begin o := CaMakeH; o := nil; RB(o = nil); end.', 'T');
  H1('assign.intf.frominstance', 'var i: ICaHand; begin i := CaMakeH; RN(''x''); end.', '#R:erInterfaceNotSupported');
  H1('assign.intf.fromobject', 'var i: ICaHand0; begin i := CaMakeIC; RI(i.Twice(1)); end.', '200');
  H1('cast.intf.fromobject', 'var i: ICaHand0; begin i := ICaHand0(CaMakeIC); RI(i.Twice(2)); end.', '400');
  H1('cast.intf.fromobject.bad', 'var o: TCaHand; i: ICaHand0; begin o := CaMakeH; i := ICaHand0(o); RN(''x''); end.', '#R:erCustomError:Cannot cast an interface {B7C43F10-29C1-4C7E-9E61-53C1D7A0E105}');
  M('hint.abstract', 'var o: TCaAbstract; begin o := TCaAbstract.Create; end.', 'ewAbstractClass@1:50');

  { --- native code runs the script }
  PK('runproc.order', CaP_order, '1,two,3.5,res');
  PK('runproc.noresult', CaP_noresult, '9,T,7');
  PK('runproc.unknown', CaP_unknown, '#X:Exception');
  PK('runproc.toofew', CaP_toofew, '#X:Exception');
  PK('runproc.toomany', CaP_toomany, '#X:Exception');
  PK('runproc.outofrange', CaP_outofrange, '#X:Exception');
  PK('runproc.invalid', CaP_invalid, '#X:Exception');
  PK('runproc.recres', CaP_recres, 'T');
  PK('runproc.raises', CaP_raises, 'EPSException:inside,2');
  PK('runproc.pvar', CaP_pvar, '3,old,4,T,11,new,4');
  PK('runproc.pvar.errors', CaP_pvarerr, 'EPSException:inside,Unknown procedure,Not enough parameters,Too many parameters');
  PK('runproc.list', CaP_list, 'T,9');
  PK('runproc.list.bad', CaP_listbad, 'F,F,F,erOutOfProcRange');
  PK('runproc.pvar.result', CaP_pvarres, '8,4,T');
  PK('runproc.stop', CaP_stop, 'stopping,T,0');
  PK('runproc.host.false', CaP_hostfalse, 'F,erCouldNotCallProc');
  PK('runproc.host.reports', CaP_hostreports, 'F,erCustomError');
  PK('runproc.notloaded', CaP_notloaded, 'F,T');
  PK('runproc.host.exception', CaP_host0, 'F,erException');
  PK('runproc.host.divbyzero', CaP_host1, 'F,ErDivideByZero');
  PK('runproc.host.zerodivide', CaP_host2, 'F,ErDivideByZero');
  PK('runproc.host.overflow', CaP_host3, 'F,ErMathError');
  PK('runproc.host.psexception', CaP_host4, 'F,erCustomError');
  PK('runproc.host.tobject', CaP_host5, 'F,erException');
  {$IFDEF CA_HANDLER}
  PK('method.afterscript', CaP_after, '501,A script routine cannot be called after its script has ended');
  PK('method.hostroutine', CaP_hostmethod, 'A host routine cannot be called as a native event');
  PK('method.none', CaP_nomethod, 'T,T,T,T,T,T');
  {$ENDIF}

  { --- the registration calls of the compiler }
  PK('importer', CaP_importer, 'T,T,T,T,41,T,T');
  PK('register.dup', CaP_dup, 'dup:EPSCompilerException');
  PK('register.tooearly', CaP_regerrors, 'early:EPSCompilerException');
  PK('register.errors', CaP_uses2,
    'added:procedure Told(a: Integer),bad:EPSCompilerException,good:ok,unknown type:EPSCompilerException,no colon:EPSCompilerException,no ident:EPSCompilerException,array no of:EPSCompi' +
    'lerException,array of unknown:EPSCompilerException,array of currency:EPSCompilerException,dup param:EPSCompilerException,open array of a set:EPSCompilerException,open array of an i' +
    'nterface:EPSCompilerException,open array of a dynamic array:EPSCompilerException,no comma:EPSCompilerException,no name after comma:EPSCompilerException,same name after comma:EPSCom' +
    'pilerException,T,F,1,GoodM,default on plain:EPSCompilerException,default on method:EPSCompilerException,default unknown:EPSCompilerException,default on indexed:ok,T,F,F,T,T,F,T,F,d' +
    'up interface:EPSCompilerException,dup allowed:ok,T,p1,T,0,p2,T,0,p3,T,0,p4,T,0,p5,T,0,p6,T,0,e1,F,1,e2,F,2,e3,F,3,e4,F,4,e5,F,5,e6,F,6,e7,F,7,e8,F,8,e9,F,9,e10,F,10,e11,F,11,e12,F,' +
    '12,e13,F,12,find:EPSCompilerException,T,dup class:EPSCompilerException,dup class2:EPSCompilerException,T,T,strict:EPSCompilerException,T');

  GCaHandObj.Free;
  GCaHandObj := nil;
end;
