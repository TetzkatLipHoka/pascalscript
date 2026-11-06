program ProbeInvokeSets;
{ #322: sets whose PS size differs from Delphi's (17..24 members everywhere, 33..56
  on Win64) must not write past the script variable.
  #321: a procedural result must be callable from the script.
  Rtti.Invoke path only, which is the default since Delphi 10.1. }
{$APPTYPE CONSOLE}
{$STRONGLINKTYPES ON} // the sets are found through RTTI: without this the linker drops them

uses
  SysUtils, uPSCompiler, uPSRuntime, uPSUtils, ProbeInvokeSetsTypes;

var
  Fails: Integer = 0;
  CbX, CbY: Integer;

procedure Check(b: Boolean; const Name: string);
begin
  if b then
    WriteLn('PASS ', Name)
  else
  begin
    WriteLn('FAIL ', Name);
    Inc(Fails);
  end;
end;

function Result20: TSet20;
begin
  Result := [e0, e19];
end;

function Result44: TSet44;
begin
  Result := [f0, f43];
end;

procedure Var20(var S: TSet20);
begin
  S := [e1, e18];
end;

procedure Var44(var S: TSet44);
begin
  S := [f1, f42];
end;

function Has20(S: TSet20): Boolean;
begin
  Result := S = [e0, e19];
end;

function Has44(S: TSet44): Boolean;
begin
  Result := S = [f0, f43];
end;

procedure Report(b: Boolean; const Name: TbtUnicodeString);
begin
  Check(b, string(Name));
end;

procedure DelphiCB(var x, y: Integer);
begin
  x := 600;
  y := 800;
end;

function GetCB: TMethod;
begin
  Result.Code := @DelphiCB;
  Result.Data := nil;
end;

function OnUsesH(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := Name = 'SYSTEM';
  if not Result then Exit;
  Sender.AddTypeS('TEnum20', '(e0,e1,e2,e3,e4,e5,e6,e7,e8,e9,e10,e11,e12,e13,e14,e15,e16,e17,e18,e19)').ExportName := True;
  Sender.AddTypeS('TSet20', 'set of TEnum20').ExportName := True;
  Sender.AddTypeS('TEnum44', '(f0,f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f11,f12,f13,f14,f15,f16,f17,f18,f19,' +
    'f20,f21,f22,f23,f24,f25,f26,f27,f28,f29,f30,f31,f32,f33,f34,f35,f36,f37,f38,f39,f40,f41,f42,f43)').ExportName := True;
  Sender.AddTypeS('TSet44', 'set of TEnum44').ExportName := True;
  Sender.AddTypeS('TCB', 'procedure(var x: Integer; var y: Integer)');
  Sender.AddDelphiFunction('function Result20: TSet20');
  Sender.AddDelphiFunction('function Result44: TSet44');
  Sender.AddDelphiFunction('procedure Var20(var S: TSet20)');
  Sender.AddDelphiFunction('procedure Var44(var S: TSet44)');
  Sender.AddDelphiFunction('function Has20(S: TSet20): Boolean');
  Sender.AddDelphiFunction('function Has44(S: TSet44): Boolean');
  Sender.AddDelphiFunction('function GetCB: TCB');
  Sender.AddDelphiFunction('procedure Report(b: Boolean; const Name: string)');
end;

const
  Script: TbtString =
    'type' + #13#10 +
    '  TR20 = record g1: Byte; s: TSet20; g2: Byte; g3: Byte; end;' + #13#10 +
    '  TR44 = record g1: Byte; s: TSet44; g2: Byte; g3: Byte; end;' + #13#10 +
    'var r20: TR20; r44: TR44; cb: TCB; x, y: Integer;' + #13#10 +
    'begin' + #13#10 +
    '  r20.g1 := 11; r20.g2 := 22; r20.g3 := 33;' + #13#10 +
    '  r44.g1 := 11; r44.g2 := 22; r44.g3 := 33;' + #13#10 +
    '  r20.s := Result20;' + #13#10 +
    '  Report((r20.s = [e0, e19]) and (r20.g2 = 22) and (r20.g3 = 33), ''result 20: value and guards'');' + #13#10 +
    '  r44.s := Result44;' + #13#10 +
    '  Report((r44.s = [f0, f43]) and (r44.g2 = 22) and (r44.g3 = 33), ''result 44: value and guards'');' + #13#10 +
    '  Var20(r20.s);' + #13#10 +
    '  Report((r20.s = [e1, e18]) and (r20.g2 = 22) and (r20.g3 = 33), ''var 20: value and guards'');' + #13#10 +
    '  Var44(r44.s);' + #13#10 +
    '  Report((r44.s = [f1, f42]) and (r44.g2 = 22) and (r44.g3 = 33), ''var 44: value and guards'');' + #13#10 +
    '  Report(Has20([e0, e19]), ''by value 20'');' + #13#10 +
    '  Report(Has44([f0, f43]), ''by value 44'');' + #13#10 +
    '  cb := GetCB;' + #13#10 +
    '  cb(x, y);' + #13#10 +
    '  Report((x = 600) and (y = 800), ''procedural result is callable'');' + #13#10 +
    'end.';

var
  C: TPSPascalCompiler;
  E: TPSExec;
  Data: TbtAnsiString;
  i: Integer;
begin
  C := TPSPascalCompiler.Create;
  E := TPSExec.Create;
  try
    C.OnUses := OnUsesH;
    if not C.Compile(Script) then
    begin
      for i := 0 to C.MsgCount - 1 do
        WriteLn('COMPILE: ', string(C.Msg[i].MessageToString));
      Halt(2);
    end;
    C.GetOutput(Data);
    E.RegisterDelphiFunction(@Result20, 'RESULT20', cdRegister);
    E.RegisterDelphiFunction(@Result44, 'RESULT44', cdRegister);
    E.RegisterDelphiFunction(@Var20, 'VAR20', cdRegister);
    E.RegisterDelphiFunction(@Var44, 'VAR44', cdRegister);
    E.RegisterDelphiFunction(@Has20, 'HAS20', cdRegister);
    E.RegisterDelphiFunction(@Has44, 'HAS44', cdRegister);
    E.RegisterDelphiFunction(@GetCB, 'GETCB', cdRegister);
    E.RegisterDelphiFunction(@Report, 'REPORT', cdRegister);
    if not E.LoadData(Data) then
    begin
      WriteLn('LOAD: ', string(TIFErrorToString(E.ExceptionCode, E.ExceptionString)));
      Halt(3);
    end;
    if not E.RunScript then
    begin
      WriteLn('RUN: ', string(TIFErrorToString(E.ExceptionCode, E.ExceptionString)));
      Inc(Fails);
    end;
  finally
    E.Free;
    C.Free;
  end;
  WriteLn('Fails: ', Fails);
  Halt(Ord(Fails > 0));
end.
