program ovltest;
{
  ovltest - three ways to register ONE overload of an overloaded RTL routine.

    A  RegisterDelphiFunction(@DateToStr, ...)            what the repo importers do
    B  hand/generated typed wrapper function               calls DateToStr(D, FS) -> compiler picks the overload
    C  typed procedural variable assigned the routine      P := DateToStr -> compiler picks by the type of P

  The script calls each with a TFormatSettings that differs from the default
  and compares with the direct Delphi call.
}
{$APPTYPE CONSOLE}
uses
  SysUtils, uPSUtils, uPSCompiler, uPSRuntime, uPSC_SysUtils, uPSC_dateutils, uPSR_dateutils;

type
  TFmtFunc = function(const D: TDateTime; const FS: TFormatSettings): string;

function DateToStrB(const D: TDateTime; const FS: TFormatSettings): string;
begin
  Result := DateToStr(D, FS);
end;

var
  PC: TFmtFunc;
  Expected: string;
  Passed, Failed: Integer;

procedure GetFS(var FS: TFormatSettings);
begin
  FS := TFormatSettings.Create;
  FS.DateSeparator := '#';
  FS.ShortDateFormat := 'yyyy/mm/dd';
end;

procedure Check(const Got, Name: string);
begin
  if Got = Expected then
  begin Inc(Passed); WriteLn('PASS ', Name, '  "', Got, '"'); end
  else
  begin Inc(Failed); WriteLn('FAIL ', Name, '  got "', Got, '" expected "', Expected, '"'); end;
end;

function OnUses(Sender: TPSPascalCompiler; const Name: tbtString): Boolean;
var i, n: Integer;
begin
  Result := True;
  if Name <> 'SYSTEM' then Exit;
  RegisterDateTimeLibrary_C(Sender);
  {$IFDEF BOTH} RegisterSysUtilsLibrary_C(Sender); {$ENDIF}   // -DBOTH: two TFormatSettings types
  n := 0;
  for i := 0 to Sender.GetTypeCount - 1 do
    if SameText(string(Sender.GetType(i).Name), 'TFormatSettings') then Inc(n);
  WriteLn('types named TFormatSettings after registration: ', n);
  Sender.AddDelphiFunction('procedure GetFS(var FS: TFormatSettings)');
  Sender.AddDelphiFunction('procedure Check(const Got, Name: string)');
  Sender.AddDelphiFunction('function DateToStrA(const D: TDateTime; const FS: TFormatSettings): string');
  Sender.AddDelphiFunction('function DateToStrB(const D: TDateTime; const FS: TFormatSettings): string');
  Sender.AddDelphiFunction('function DateToStrC(const D: TDateTime; const FS: TFormatSettings): string');
end;

const
  Script =
    'var fs: TFormatSettings;'#13#10 +
    'begin'#13#10 +
    '  GetFS(fs);'#13#10 +
    '  Check(DateToStrA(EncodeDate(2024, 2, 29), fs), ''A  @DateToStr'');'#13#10 +
    '  Check(DateToStrB(EncodeDate(2024, 2, 29), fs), ''B  typed wrapper'');'#13#10 +
    '  Check(DateToStrC(EncodeDate(2024, 2, 29), fs), ''C  typed procedural variable'');'#13#10 +
    'end.';

var
  C: TPSPascalCompiler;
  X: TPSExec;
  Data: TbtAnsiString;
  i: Integer;
  FS: TFormatSettings;
begin
  GetFS(FS);
  Expected := DateToStr(EncodeDate(2024, 2, 29), FS);
  WriteLn('expected "', Expected, '"   ', {$IFDEF CPUX64}'Win64'{$ELSE}'Win32'{$ENDIF});
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUses;
    if not C.Compile(tbtString(Script)) then
    begin
      for i := 0 to C.MsgCount - 1 do WriteLn('COMPILE ', C.Msg[i].MessageToString);
      Halt(2);
    end;
    C.GetOutput(Data);
  finally
    C.Free;
  end;
  PC := DateToStr;                      // overload chosen by the type of PC
  X := TPSExec.Create;
  try
    RegisterDateTimeLibrary_R(X);
    X.RegisterDelphiFunction(@GetFS, 'GETFS', cdRegister);
    X.RegisterDelphiFunction(@Check, 'CHECK', cdRegister);
    X.RegisterDelphiFunction(@DateToStr, 'DATETOSTRA', cdRegister);     // A
    X.RegisterDelphiFunction(@DateToStrB, 'DATETOSTRB', cdRegister);    // B
    X.RegisterDelphiFunction(@PC, 'DATETOSTRC', cdRegister);            // C
    if not X.LoadData(Data) then begin WriteLn('LOAD ', TIFErrorToString(X.ExceptionCode, X.ExceptionString)); Halt(3); end;
    X.RunScript;
    if X.ExceptionCode <> erNoError then WriteLn('RUN ', TIFErrorToString(X.ExceptionCode, X.ExceptionString));
  finally
    X.Free;
  end;
  WriteLn('passed=', Passed, ' failed=', Failed);
end.
