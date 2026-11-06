program ProbePropStrict;
{ RegisterProperty with an unregistered type: dropped by default, raises only
  with StrictPropertyRegistration; published-property helpers never raise. }
{$APPTYPE CONSOLE}
uses SysUtils, Classes, uPSCompiler, uPSUtils, uPSC_std, uPSC_classes;

type
  TProbeHost = class(TPersistent)
  private
    FKnown: Integer;
    FUnknown: TStrings;
  published
    property Known: Integer read FKnown write FKnown;
    property Unknown: TStrings read FUnknown write FUnknown;
  end;

var
  Mode: Integer;
  SingularKnown, SingularUnknown: Boolean;
  Fails: Integer = 0;

function OnUsesH(Sender: TPSPascalCompiler; const Name: tbtString): Boolean;
var
  Cl: TPSCompileTimeClass;
begin
  Result := Name = 'SYSTEM';
  if not Result then Exit;
  case Mode of
    0: begin SIRegister_Std(Sender); SIRegister_Classes(Sender, True); end;
    1: Sender.AddClassN(nil, 'TPropHost').RegisterProperty('BrokenProp', 'TUnknownType', iptRW);
    2: begin
         Sender.StrictPropertyRegistration := True;
         Sender.AddClassN(nil, 'TPropHost').RegisterProperty('BrokenProp', 'TUnknownType', iptRW);
       end;
    3: begin
         Sender.StrictPropertyRegistration := True;
         Sender.AddClass(nil, TProbeHost).RegisterPublishedProperties;
       end;
    4: begin
         Sender.StrictPropertyRegistration := True;
         Cl := Sender.AddClass(nil, TProbeHost);
         SingularKnown := Cl.RegisterPublishedProperty('Known');
         SingularUnknown := Cl.RegisterPublishedProperty('Unknown');
       end;
  end;
end;

function Compile(M: Integer; const Src: tbtString; out Msg: string): Boolean;
var
  C: TPSPascalCompiler;
  i: Integer;
begin
  Mode := M;
  Msg := '';
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUsesH;
    Result := C.Compile(Src);
    for i := 0 to C.MsgCount - 1 do
      Msg := Msg + string(C.Msg[i].MessageToString) + ' ';
  finally
    C.Free;
  end;
end;

procedure Check(b: Boolean; const Name, Detail: string);
begin
  if b then WriteLn('PASS ', Name) else begin WriteLn('FAIL ', Name, ' -> ', Detail); Inc(Fails); end;
end;

var
  m: string;
begin
  Check(Compile(0, 'begin end.', m), 'stock Std+Classes import compiles', m);
  Check(Compile(1, 'begin end.', m), 'unknown type: dropped by default', m);
  Check(not Compile(1, 'var h: TPropHost; begin h.BrokenProp := 0; end.', m) and (Pos('BROKENPROP', UpperCase(m)) > 0),
    'dropped property: script reports it', m);
  Check(not Compile(2, 'begin end.', m) and (Pos('BrokenProp: TUnknownType', m) > 0),
    'strict: raises naming property and type', m);
  Check(Compile(3, 'var h: TProbeHost; begin h.Known := 1; end.', m),
    'strict + RegisterPublishedProperties: known type exposed, no raise', m);
  Check(not Compile(3, 'var h: TProbeHost; begin h.Unknown := nil; end.', m),
    'strict + RegisterPublishedProperties: unknown type not exposed', m);
  Check(Compile(4, 'begin end.', m), 'strict + RegisterPublishedProperty: no raise', m);
  Check(SingularKnown and not SingularUnknown, 'RegisterPublishedProperty result reflects registration', m);
  WriteLn('Fails: ', Fails);
  Halt(Ord(Fails > 0));
end.
