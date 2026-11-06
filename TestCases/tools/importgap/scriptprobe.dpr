program scriptprobe;
{
  scriptprobe - which language constructs does the PascalScript COMPILER accept in a
  SCRIPT (as opposed to limits.dpr, which probes the registration API)?
  Each snippet is compiled only.  Exit text: OK or the first compiler message.
}
{$APPTYPE CONSOLE}
uses
  SysUtils, uPSUtils, uPSCompiler, uPSC_std, uPSC_classes, uPSC_SysUtils, uPSC_dateutils;

function OnUses(Sender: TPSPascalCompiler; const Name: tbtString): Boolean;
begin
  Result := True;
  if Name <> 'SYSTEM' then Exit;
  SIRegister_Std(Sender);
  SIRegister_Classes(Sender, True);
  RegisterDateTimeLibrary_C(Sender);
  RegisterSysUtilsLibrary_C(Sender);
end;

procedure Probe(const Name, Code: string);
var
  C: TPSPascalCompiler;
begin
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUses;
    if C.Compile(tbtString(Code)) then
      WriteLn('OK      ', Name)
    else
      WriteLn('REFUSED ', Name, '   -> ', Copy(C.Msg[0].MessageToString, 1, 70));
  finally
    C.Free;
  end;
end;

begin
  Probe('default parameter in a script routine',
    'procedure P(a: Integer = 5); begin end; begin P; end.');
  Probe('overloaded script routines',
    'function F(a: Integer): Integer; overload; begin Result := a; end; ' +
    'function F(a: string): Integer; overload; begin Result := 1; end; begin F(1); F(''x''); end.');
  Probe('record with method declared in the script',
    'type TR = record X: Integer; procedure P; end; begin end.');
  Probe('class declared in the script',
    'type TC = class X: Integer; end; begin end.');
  Probe('class of (class reference type)',
    'type TCC = class of TObject; begin end.');
  Probe('generic type instance',
    'var L: TArray<Integer>; begin end.');
  Probe('anonymous method type',
    'var P: reference to procedure; begin end.');
  Probe('interface declared in the script',
    'type IFoo = interface procedure P; end; begin end.');
  Probe('enum with explicit values',
    'type E = (eA = 1, eB = 5); begin end.');
  Probe('subrange type',
    'type R = 1..10; begin end.');
  Probe('typed pointer type',
    'type PI = ^Integer; begin end.');
  Probe('for ... in',
    'var i: Integer; a: array of Integer; begin for i in a do ; end.');
  Probe('try ... except on E: Exception',
    'begin try raise Exception.Create(''x''); except on E: Exception do ; end; end.');
  Probe('string helper (s.Trim)',
    'var s: string; begin s := s.Trim; end.');
  Probe('typed constant array',
    'const A: array[0..1] of Integer = (1, 2); begin end.');
  Probe('class method call on a class name (TObject.ClassName)',
    'var s: string; begin s := TObject.ClassName; end.');
  Probe('variant record',
    'type TV = record case Integer of 0: (A: Integer); 1: (B: Byte); end; begin end.');
end.
