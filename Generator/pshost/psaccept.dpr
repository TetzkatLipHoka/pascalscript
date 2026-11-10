{ psaccept: which registrations does the PascalScript compiler take?

  Reads commands, one per line, and runs them in order on one compiler, while it asks for the unit SYSTEM;
  writes, per command, OK or FAIL with the compiler's message:

    T Name|Decl                 AddTypeS(Name, Decl)
    B Name|btDouble|btS64       AddType(Name, the base type), its name exported (TDateTime, Comp)
    F Decl|ImportName           AddDelphiFunction(Decl), ImportName set when given
    C Name|TypeName             AddConstantN(Name, TypeName)
    K Class|Parent              AddClassN(FindClass(Parent), Class)
    M Class|Decl|ImportName     RegisterMethod(Decl, ImportName) of Class
    P Class|Name|Type|Access    RegisterProperty(Name, Type, Access) of Class (Access: R, W, RW)
    L DateUtils|SysUtils|Math|StrUtils   the library's present compile side (a prelude)
    # ...                       a comment, echoed

    psaccept <commands file>
}
program psaccept;

{$APPTYPE CONSOLE}

uses
  { not uPSC_std nor uPSC_classes: the emitter writes them, with this host's answers }
  SysUtils, Classes, uPSUtils, uPSCompiler, uPSC_dateutils, uPSC_SysUtils, uPSC_Math, uPSC_StrUtils;

var
  GLines: TStringList;
  GOut: TStringList;

function Field(const S: string; N: Integer): string;
var
  i, k: Integer;
begin
  Result := '';
  k := 0;
  for i := 1 to Length(S) do
    if S[i] = '|' then
    begin
      Inc(k);
      if k > N then
        Exit;
    end
    else if k = N then
      Result := Result + S[i];
end;

function LastMsg(C: TPSPascalCompiler): string;
begin
  if C.MsgCount > 0 then
    Result := string(C.Msg[C.MsgCount - 1].MessageToString)
  else
    Result := '';
end;

procedure Run(C: TPSPascalCompiler; const Cmd: string);
var
  k: Char;
  a: string;
  r: TPSRegProc;
  cl: TPSCompileTimeClass;
  n0: Cardinal;
begin
  k := Cmd[1];
  a := Copy(Cmd, 3, MaxInt);
  n0 := C.MsgCount;
  try
    case k of
      'T':
        { the third field: an enum's flags, as the unit registers it (SysUtils' TUseBoolStrs = (False, True) is
          scoped: its False is not Boolean's) }
        begin
          C.ScopedEnums := Pos('scoped', Field(a, 2)) > 0;
          if Pos('minenum=', Field(a, 2)) > 0 then
            C.MinEnumSize := StrToInt(Copy(Field(a, 2), Pos('minenum=', Field(a, 2)) + 8, 1));
          try
            C.AddTypeS(tbtString(Field(a, 0)), tbtString(Field(a, 1)));
          finally
            C.ScopedEnums := False;
            C.MinEnumSize := 1;
          end;
        end;
      'B':
        if Field(a, 1) = 'btDouble' then
          C.AddType(tbtString(Field(a, 0)), btDouble).ExportName := True
        else if Field(a, 1) = 'btS64' then
          C.AddType(tbtString(Field(a, 0)), btS64).ExportName := True
        else
          raise Exception.Create('no base type ' + Field(a, 1));
      'F':
        begin
          r := C.AddDelphiFunction(tbtString(Field(a, 0)));
          if Field(a, 1) <> '' then
            r.ImportName := tbtString(Field(a, 1));
        end;
      'C': C.AddConstantN(tbtString(Field(a, 0)), tbtString(Field(a, 1)));
      'K': C.AddClassN(C.FindClass(tbtString(Field(a, 1))), tbtString(Field(a, 0)));
      'M':
        begin
          cl := C.FindClass(tbtString(Field(a, 0)));
          if cl = nil then
            raise Exception.Create('no class ' + Field(a, 0));
          if not cl.RegisterMethod(tbtString(Field(a, 1)), tbtString(Field(a, 2))) then
            raise Exception.Create('RegisterMethod refused');
        end;
      'P':
        begin
          cl := C.FindClass(tbtString(Field(a, 0)));
          if cl = nil then
            raise Exception.Create('no class ' + Field(a, 0));
          if Field(a, 3) = 'R' then
            cl.RegisterProperty(tbtString(Field(a, 1)), tbtString(Field(a, 2)), iptR)
          else if Field(a, 3) = 'W' then
            cl.RegisterProperty(tbtString(Field(a, 1)), tbtString(Field(a, 2)), iptW)
          else
            cl.RegisterProperty(tbtString(Field(a, 1)), tbtString(Field(a, 2)), iptRW);
        end;
      'L':
        if a = 'DateUtils' then RegisterDateTimeLibrary_C(C)
        else if a = 'SysUtils' then RegisterSysUtilsLibrary_C(C)
        else if a = 'Math' then RegisterMathLibrary_C(C)
        else if a = 'StrUtils' then RegisterStrUtilsLibrary_C(C)
        else raise Exception.Create('no library ' + a);
    else
      begin
        GOut.Add(Cmd);
        Exit;
      end;
    end;
    if C.MsgCount > n0 then
      GOut.Add('FAIL ' + LastMsg(C))
    else
      GOut.Add('OK');
  except
    on E: Exception do
      GOut.Add('FAIL ' + E.Message + ' / ' + LastMsg(C));
  end;
end;

function OnUses(Sender: TPSPascalCompiler; const Name: tbtString): Boolean;
var
  i: Integer;
begin
  Result := Name = 'SYSTEM';
  if not Result then
    Exit;
  for i := 0 to GLines.Count - 1 do
    if Trim(GLines[i]) <> '' then
      Run(Sender, GLines[i]);
end;

var
  C: TPSPascalCompiler;
begin
  GLines := TStringList.Create;
  GOut := TStringList.Create;
  GLines.LoadFromFile(ParamStr(1), TEncoding.UTF8);
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUses;
    { a property of a type the compiler does not know is refused, not left out without a word }
    C.StrictPropertyRegistration := True;
    C.Compile('begin end.');
  finally
    C.Free;
  end;
  GOut.WriteBOM := False;
  GOut.SaveToFile(ChangeFileExt(ParamStr(1), '.out'), TEncoding.UTF8);
end.
