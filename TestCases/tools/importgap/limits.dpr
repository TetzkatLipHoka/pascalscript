program limits;
{
  limits - which Delphi constructs does the PascalScript REGISTRATION accept?
  Each probe registers one declaration and prints OK or the refusal.  A probe
  that is accepted by the registration may still fail in a script; the script
  column of the doc was checked separately where it matters.
}
{$APPTYPE CONSOLE}
uses
  SysUtils, Classes, uPSUtils, uPSCompiler, uPSC_std, uPSC_classes;

procedure Probe(C: TPSPascalCompiler; const Name, Decl: string; Kind: Char);
var
  Cl: TPSCompileTimeClass;
begin
  try
    case Kind of
      'F': C.AddDelphiFunction(tbtString(Decl));
      'T': C.AddTypeS(tbtString(Name), tbtString(Decl));
      'M':
        begin
          Cl := C.FindClass('TProbeClass');
          if not Cl.RegisterMethod(tbtString(Decl)) then raise Exception.Create('RegisterMethod returned False');
        end;
      'P':
        begin
          C.StrictPropertyRegistration := True;
          Cl := C.FindClass('TProbeClass');
          Cl.RegisterProperty(tbtString(Name), tbtString(Decl), iptRW);
        end;
    end;
    WriteLn('OK      ', Name);
  except
    on E: Exception do
      WriteLn('REFUSED ', Name, '   -> ', Copy(E.Message, 1, 90));
  end;
end;

function OnUses(Sender: TPSPascalCompiler; const Name: tbtString): Boolean;
var n1: Integer;
begin
  Result := True;
  if Name <> 'SYSTEM' then Exit;
  SIRegister_Std(Sender);
  SIRegister_Classes(Sender, True);
  n1 := Sender.FindClass('TStrings').Count;
  try
    SIRegister_Classes(Sender, True);
    WriteLn('2nd SIRegister_Classes: no exception, TStrings items ', n1, ' -> ',
      Sender.FindClass('TStrings').Count);
  except
    on E: Exception do WriteLn('2nd SIRegister_Classes raises: ', E.Message);
  end;
  Sender.AddClassN(Sender.FindClass('TOBJECT'), 'TProbeClass');
  Probe(Sender, 'overload 1', 'function Ovl(A: Integer): Integer', 'F');
  Probe(Sender, 'overload 2 (same name, other signature)', 'function Ovl(A: string): Integer', 'F');
  Probe(Sender, 'default parameter', 'function Def(A: Integer = 5): Integer', 'F');
  Probe(Sender, 'array of const', 'function Fmt(const F: string; const Args: array of const): string', 'F');
  Probe(Sender, 'open array of Integer', 'function Sum(const A: array of Integer): Integer', 'F');
  Probe(Sender, 'anonymous method type', 'reference to procedure(A: Integer)', 'T');
  Probe(Sender, 'TProcRef', 'reference to procedure(A: Integer)', 'T');
  Probe(Sender, 'class reference', 'class of TProbeClass', 'T');
  Probe(Sender, 'generic instance', 'TArray<Integer>', 'T');
  Probe(Sender, 'pointer type', '^Integer', 'T');
  Probe(Sender, 'record with method', 'record X: Integer; procedure P; end', 'T');
  Probe(Sender, 'record plain', 'record X: Integer; Y: string; end', 'T');
  Probe(Sender, 'variant record', 'record case Integer of 0: (A: Integer); 1: (B: Byte); end', 'T');
  Probe(Sender, 'enum with values', '(eA = 1, eB = 5)', 'T');
  Probe(Sender, 'subrange', '1..10', 'T');
  Probe(Sender, 'set of enum', 'set of Byte', 'T');
  Probe(Sender, 'static array', 'array[0..3] of Integer', 'T');
  Probe(Sender, 'method pointer (of object)', 'procedure(Sender: TObject) of object', 'T');
  Probe(Sender, 'procedural type (plain)', 'procedure(A: Integer)', 'T');
  Probe(Sender, 'class function (static)', 'class function CF: Integer', 'M');
  Probe(Sender, 'constructor', 'constructor Create(A: Integer)', 'M');
  Probe(Sender, 'method with Pointer param', 'procedure Ptr(P: Pointer)', 'M');
  Probe(Sender, 'method with PChar param', 'procedure PCh(P: PChar)', 'M');
  Probe(Sender, 'method with var param', 'procedure V(var A: Integer)', 'M');
  Probe(Sender, 'method with out param', 'procedure O(out A: Integer)', 'M');
  Probe(Sender, 'overloaded method (2nd)', 'procedure V(A: string)', 'M');
  Probe(Sender, 'property of unknown type', 'UnknownProp', 'P');
end;

var C: TPSPascalCompiler; i: Integer;
begin
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUses;
    if not C.Compile('program p; begin end.') then
      for i := 0 to C.MsgCount - 1 do WriteLn('ERR: ', C.Msg[i].MessageToString);
  finally
    C.Free;
  end;
end.
