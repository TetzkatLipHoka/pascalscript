program ProbeNexusNonCore;
{ The rest of the NexusDB series (#325-#333) as this tree has it: import units, DLL, preprocessor, debugger,
  components.  Every place adapted for a script Char as wide as TbtChar, and the main fix groups of each area that
  run without a visible window, a database or a network.  ProbeNexusCore has the engine core.
  PASS / FAIL lines, exit code 1 on any FAIL.  Build with -DPS_NATIVESTRINGS, and -DPS_USECLASSICINVOKE for the
  classic call layer.  Compiles on Delphi 7 too: HostChar is a character beyond ANSI only where TbtChar is wide. }
{$APPTYPE CONSOLE}
uses
  SysUtils, Classes, Graphics, Controls, Forms, StdCtrls, ExtCtrls, Buttons, Menus, DB,
  uPSUtils, uPSCompiler, uPSRuntime, uPSDebugger, uPSPreProcessor, uPSDisassembly, uPSComponent, uPSComponentExt,
  uPSC_std, uPSR_std, uPSC_classes, uPSR_classes, uPSC_dateutils, uPSR_dateutils, uPSC_SysUtils, uPSR_SysUtils,
  uPSC_graphics, uPSR_graphics, uPSC_controls, uPSR_controls, uPSC_forms, uPSR_forms, uPSC_stdctrls, uPSR_stdctrls,
  uPSC_extctrls, uPSR_extctrls, uPSC_buttons, uPSR_buttons, uPSC_menus, uPSR_menus, uPSC_DB, uPSR_DB,
  uPSC_dll, uPSR_dll;

type
  { members virtual on every compiler here: a script must reach these overrides }
  TProbeStrings = class(TStringList)
  public
    function IndexOfName(const Name: string): Integer; override;
    procedure InsertObject(Index: Integer; const S: string; AObject: TObject); override;
  end;

  TProbeEdit = class(TEdit)
  public
    function GetSelTextBuf(Buffer: PChar; BufSize: Integer): Integer; override;
    procedure Clear; override;
  end;

  TProbeForm = class(TForm)
  public
    function ShowModal: Integer; override;
  end;

  TProbeDataSet = class(TDataSet)
  {$IF CompilerVersion >= 20}
  public
    { static on Delphi 7 }
    function MoveBy(Distance: Integer): Integer; override;
  {$IFEND}
  end;

  { a stream past 4 GB that holds nothing }
  TBigStream = class(TStream)
  private
    FPos: Int64;
  public
    function Read(var Buffer; Count: Longint): Longint; override;
    function Write(const Buffer; Count: Longint): Longint; override;
    function Seek(const Offset: Int64; Origin: TSeekOrigin): Int64; override;
  end;

  TWinControlAccess = class(TWinControl);

  TEvents = class
  public
    procedure CompImport(Sender: TObject; x: TPSPascalCompiler);
    procedure ExecImport(Sender: TObject; se: TPSExec; x: TPSRuntimeClassImporter);
    procedure Breakpoint(Sender: TObject; const FileName: tbtstring; Position, Row, Col: Cardinal);
    procedure LineInfo(Sender: TObject; const FileName: tbtstring; Position, Row, Col: Cardinal);
    function NeedFile(Sender: TObject; const OrginFileName: tbtstring; var FileName, Output: tbtstring): Boolean;
    function FindUnit(Sender: TObject; const OrginFileName: tbtstring; var FileName, Output: tbtstring): Boolean;
  end;

var
  Fails: Integer = 0;
  Passes: Integer = 0;
  Marks: array[0..31] of Integer;
  MarkCount: Integer = 0;
  HostFormObj: TProbeForm;
  HostEditObj: TProbeEdit;
  HostStringsObj: TProbeStrings;
  HostDataSetObj: TProbeDataSet;
  HostBigObj: TBigStream;
  OverrideCalls: Integer = 0;
  CurDebug: TPSDebugExec;
  CurScript: TPSScript;
  HookMode: Integer;
  HookRows: string;
  HookPosOk: Boolean;
  HostStack: string;
  HostStackCount: Cardinal;
  BreakHits: Integer;
  BreakVar: string;
  GuardRaised: Integer;
  LineLog: string;
  UnitBroken: Boolean;

function HostChar: TbtChar;
begin
  {$IF SizeOf(TbtChar) = 2}
  Result := TbtChar(Word($0141));
  {$ELSE}
  Result := TbtChar($E4);
  {$IFEND}
end;

function HostChar2: TbtChar;
begin
  {$IF SizeOf(TbtChar) = 2}
  Result := TbtChar(Word($0142));
  {$ELSE}
  Result := TbtChar($E5);
  {$IFEND}
end;

function HostCharSize: Integer;
begin
  Result := SizeOf(TbtChar);
end;

function TProbeStrings.IndexOfName(const Name: string): Integer;
begin
  Inc(OverrideCalls);
  Result := 77;
end;

procedure TProbeStrings.InsertObject(Index: Integer; const S: string; AObject: TObject);
begin
  Inc(OverrideCalls);
  inherited InsertObject(Index, S, AObject);
end;

function TProbeEdit.GetSelTextBuf(Buffer: PChar; BufSize: Integer): Integer;
begin
  Inc(OverrideCalls);
  Result := inherited GetSelTextBuf(Buffer, BufSize);
end;

procedure TProbeEdit.Clear;
begin
  Inc(OverrideCalls);
  inherited Clear;
end;

function TProbeForm.ShowModal: Integer;
begin
  Inc(OverrideCalls);
  Result := 42;
end;

{$IF CompilerVersion >= 20}
function TProbeDataSet.MoveBy(Distance: Integer): Integer;
begin
  Inc(OverrideCalls);
  Result := 99;
end;
{$IFEND}

function TBigStream.Read(var Buffer; Count: Longint): Longint;
begin
  Result := 0;
end;

function TBigStream.Write(const Buffer; Count: Longint): Longint;
begin
  Result := 0;
end;

function TBigStream.Seek(const Offset: Int64; Origin: TSeekOrigin): Int64;
begin
  case Origin of
    soBeginning: FPos := Offset;
    soCurrent: FPos := FPos + Offset;
    soEnd: FPos := Int64(5000000000) + Offset;
  end;
  Result := FPos;
end;

{ the import has each compiler's own forms: Delphi 7 and 2009 have no UTC parameter }
const
  cUTC = {$IF defined(FPC) or (CompilerVersion >= 30)}', True'{$ELSE}''{$IFEND};

procedure Report(Ok: Boolean; const Title: string; const Extra: string = '');
begin
  if Ok then
  begin
    Inc(Passes);
    WriteLn('PASS: ', Title);
  end
  else
  begin
    Inc(Fails);
    WriteLn('FAIL: ', Title, ' ', Extra);
  end;
end;

procedure ScrCheck(b: Boolean; const Msg: TbtString);
begin
  Report(b, string(Msg));
end;

procedure Mark(I: Integer);
begin
  if MarkCount <= High(Marks) then
    Marks[MarkCount] := I;
  Inc(MarkCount);
end;

function Marked(I: Integer): Boolean;
var
  J: Integer;
begin
  Result := False;
  for J := 0 to MarkCount - 1 do
    if Marks[J] = I then
      Result := True;
end;

function HostStrings: TStrings;
begin
  Result := HostStringsObj;
end;

function HostEdit: TEdit;
begin
  Result := HostEditObj;
end;

function HostForm: TForm;
begin
  Result := HostFormObj;
end;

function HostDataSet: TDataSet;
begin
  Result := HostDataSetObj;
end;

function HostBig: TStream;
begin
  Result := HostBigObj;
end;

function HostInst: THandle;
begin
  Result := THandle(HInstance);
end;

function HostFmCreate: Integer;
begin
  Result := fmCreate;
end;

function HostMr(I: Integer): Integer;
begin
  case I of
    0: Result := mrAll;
    1: Result := mrNoToAll;
  else
    Result := mrYesToAll;
  end;
end;

function HostSep(S: TStrings; I: Integer): Integer;
begin
  case I of
    0: Result := Ord(S.Delimiter);
    1: Result := Ord(S.NameValueSeparator);
  else
    Result := Ord(S.QuoteChar);
  end;
end;

{ the control's own key handling: the handler's key is what the control goes on with }
function HostFireKey(C: TWinControl; K: TbtChar): Integer;
var
  lKey: Char;
begin
  lKey := Char(Ord(K));
  TWinControlAccess(C).KeyPress(lKey);
  Result := Ord(lKey);
end;

function HostBlobLen(P: TParam): Integer;
begin
  Result := Length(P.AsBlob);
end;

procedure HostFireBeforeOpen(D: TDataSet);
begin
  if Assigned(D.BeforeOpen) then
    D.BeforeOpen(D);
end;

function HostOverrides: Integer;
begin
  Result := OverrideCalls;
end;

{ the call stack, asked for inside a script routine }
procedure HostCallStack;
begin
  HostStack := string(CurDebug.GetCallStack(HostStackCount));
end;

{ a script's running engine refuses a compile, and a load of compiled code }
procedure HostGuards;
var
  lData: TbtAnsiString;
begin
  lData := '';
  try
    CurScript.Compile;
  except
    on Exception do
      Inc(GuardRaised);
  end;
  try
    CurScript.SetCompiled(lData);
  except
    on Exception do
      Inc(GuardRaised);
  end;
end;

function ScriptUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := Name = 'SYSTEM';
  if not Result then
    Exit;
  SIRegister_Std(Sender);
  SIRegister_Classes(Sender, True);
  RegisterDateTimeLibrary_C(Sender);
  RegisterSysUtilsLibrary_C(Sender);
  SIRegister_Graphics(Sender, True);
  SIRegister_Controls(Sender);
  SIRegister_Forms(Sender);
  SIRegister_StdCtrls(Sender);
  SIRegister_ExtCtrls(Sender);
  SIRegister_Buttons(Sender);
  SIRegister_Menus(Sender);
  SIRegister_DB(Sender);
  RegisterDll_Compiletime(Sender);
  Sender.AddDelphiFunction('procedure Check(b: Boolean; const Msg: string)');
  Sender.AddDelphiFunction('procedure Mark(I: Integer)');
  Sender.AddDelphiFunction('function HostChar: Char');
  Sender.AddDelphiFunction('function HostChar2: Char');
  Sender.AddDelphiFunction('function HostCharSize: Integer');
  Sender.AddDelphiFunction('function HostStrings: TStrings');
  Sender.AddDelphiFunction('function HostEdit: TEdit');
  Sender.AddDelphiFunction('function HostForm: TForm');
  Sender.AddDelphiFunction('function HostDataSet: TDataSet');
  Sender.AddDelphiFunction('function HostBig: TStream');
  Sender.AddDelphiFunction('function HostInst: THandle');
  Sender.AddDelphiFunction('function HostFmCreate: Integer');
  Sender.AddDelphiFunction('function HostMr(I: Integer): Integer');
  Sender.AddDelphiFunction('function HostSep(S: TStrings; I: Integer): Integer');
  Sender.AddDelphiFunction('function HostFireKey(C: TWinControl; K: Char): Integer');
  Sender.AddDelphiFunction('function HostBlobLen(P: TParam): Integer');
  Sender.AddDelphiFunction('procedure HostFireBeforeOpen(D: TDataSet)');
  Sender.AddDelphiFunction('function HostOverrides: Integer');
  Sender.AddDelphiFunction('procedure HostCallStack');
end;

procedure RegisterHost(E: TPSExec; CI: TPSRuntimeClassImporter);
begin
  RIRegister_Std(CI);
  RIRegister_Classes(CI, True);
  RegisterDateTimeLibrary_R(E);
  RegisterSysUtilsLibrary_R(E);
  RIRegister_Graphics(CI, True);
  RIRegister_Controls(CI);
  RIRegister_StdCtrls(CI);
  RIRegister_ExtCtrls(CI);
  RIRegister_Buttons(CI);
  RIRegister_Forms(CI);
  RIRegister_Menus(CI);
  RIRegister_DB(CI);
  RegisterDLLRuntime(E);
  E.RegisterDelphiFunction(@ScrCheck, 'CHECK', cdRegister);
  E.RegisterDelphiFunction(@Mark, 'MARK', cdRegister);
  E.RegisterDelphiFunction(@HostChar, 'HOSTCHAR', cdRegister);
  E.RegisterDelphiFunction(@HostChar2, 'HOSTCHAR2', cdRegister);
  E.RegisterDelphiFunction(@HostCharSize, 'HOSTCHARSIZE', cdRegister);
  E.RegisterDelphiFunction(@HostStrings, 'HOSTSTRINGS', cdRegister);
  E.RegisterDelphiFunction(@HostEdit, 'HOSTEDIT', cdRegister);
  E.RegisterDelphiFunction(@HostForm, 'HOSTFORM', cdRegister);
  E.RegisterDelphiFunction(@HostDataSet, 'HOSTDATASET', cdRegister);
  E.RegisterDelphiFunction(@HostBig, 'HOSTBIG', cdRegister);
  E.RegisterDelphiFunction(@HostInst, 'HOSTINST', cdRegister);
  E.RegisterDelphiFunction(@HostFmCreate, 'HOSTFMCREATE', cdRegister);
  E.RegisterDelphiFunction(@HostMr, 'HOSTMR', cdRegister);
  E.RegisterDelphiFunction(@HostSep, 'HOSTSEP', cdRegister);
  E.RegisterDelphiFunction(@HostFireKey, 'HOSTFIREKEY', cdRegister);
  E.RegisterDelphiFunction(@HostBlobLen, 'HOSTBLOBLEN', cdRegister);
  E.RegisterDelphiFunction(@HostFireBeforeOpen, 'HOSTFIREBEFOREOPEN', cdRegister);
  E.RegisterDelphiFunction(@HostOverrides, 'HOSTOVERRIDES', cdRegister);
  E.RegisterDelphiFunction(@HostCallStack, 'HOSTCALLSTACK', cdRegister);
  RegisterClassLibraryRuntime(E, CI);
end;

function Messages(C: TPSPascalCompiler): string;
var
  I: Integer;
begin
  Result := '';
  for I := 0 to C.MsgCount - 1 do
    Result := Result + string(C.Msg[I].MessageToString) + ' ';
end;

{ compile + load + run }
function Run(const aTitle: string; const aSrc: TbtString): Boolean;
var
  C: TPSPascalCompiler;
  E: TPSExec;
  CI: TPSRuntimeClassImporter;
  D: TbtAnsiString;
begin
  Result := False;
  C := TPSPascalCompiler.Create;
  E := TPSExec.Create;
  CI := TPSRuntimeClassImporter.Create;
  try
    try
      C.OnUses := ScriptUses;
      if not C.Compile(aSrc) then
      begin
        Report(False, aTitle, 'compile: ' + Messages(C));
        Exit;
      end;
      C.GetOutput(D);
      RegisterHost(E, CI);
      if not E.LoadData(D) then
      begin
        Report(False, aTitle, 'load: ' + string(PSErrorToString(E.ExceptionCode, E.ExceptionString)));
        Exit;
      end;
      if not E.RunScript or (E.ExceptionCode <> erNoError) then
      begin
        Report(False, aTitle, 'run: ' + string(PSErrorToString(E.ExceptionCode, E.ExceptionString)));
        Exit;
      end;
      Result := True;
    except
      on Ex: Exception do
        Report(False, aTitle, 'exception ' + Ex.ClassName + ': ' + Ex.Message);
    end;
  finally
    E.Free;
    CI.Free;
    C.Free;
  end;
end;

{ --- import units: the places adapted for the width --- }

procedure RegistrationAll;
var
  C: TPSPascalCompiler;
begin
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := ScriptUses;
    { TFieldChars is 'set of Char' in the series, which a wide Char refuses: every script failed }
    Report(C.Compile('begin end.'), 'every import unit together compiles a script', Messages(C));
  finally
    C.Free;
  end;
  Run('every import unit together loads and runs', 'begin Check(True, ''an empty script runs''); end.');
end;

procedure WidthStringsChars;
begin
  Run('TStrings characters',
    'var sl: TStringList; begin sl := TStringList.Create; sl.Delimiter := HostChar; ' +
    'Check(Ord(sl.Delimiter) = Ord(HostChar), ''TStrings.Delimiter reads whole in the script''); ' +
    'Check(HostSep(sl, 0) = Ord(HostChar), ''TStrings.Delimiter arrives whole in Delphi''); ' +
    'sl.Add(''a''); sl.Add(''b''); ' +
    'Check(sl.DelimitedText = ''a'' + HostChar + ''b'', ''DelimitedText joins with that delimiter''); ' +
    'sl.Clear; sl.NameValueSeparator := HostChar; ' +
    'Check(Ord(sl.NameValueSeparator) = Ord(HostChar), ''TStrings.NameValueSeparator reads whole in the script''); ' +
    'Check(HostSep(sl, 1) = Ord(HostChar), ''TStrings.NameValueSeparator arrives whole in Delphi''); ' +
    'sl.Add(''k'' + HostChar + ''v''); ' +
    'Check(sl.Values[''k''] = ''v'', ''Values splits at that separator''); ' +
    'sl.QuoteChar := HostChar; ' +
    'Check(Ord(sl.QuoteChar) = Ord(HostChar), ''TStrings.QuoteChar reads whole in the script''); ' +
    'Check(HostSep(sl, 2) = Ord(HostChar), ''TStrings.QuoteChar arrives whole in Delphi''); ' +
    'sl.Free; end.');
end;

procedure WidthStringsPChar;
begin
  Run('TStrings PChar',
    'var sl: TStringList; s: string; p: PChar; begin sl := TStringList.Create; ' +
    's := ''x'' + HostChar + #13#10 + ''y'' + #13#10; p := s; sl.SetText(p); ' +
    'Check(sl.Count = 2, ''SetText splits a script PChar''); ' +
    'Check(sl.Strings[0] = ''x'' + HostChar, ''SetText keeps the whole text''); ' +
    'p := sl.GetText; s := p; ' +
    'Check(Copy(s, 1, 2) = ''x'' + HostChar, ''GetText gives the whole text''); ' +
    'sl.Free; end.');
  Run('TResourceStream PChar',
    'var rs: TResourceStream; p: PChar; begin p := ''#10''; rs := TResourceStream.Create(HostInst, ''DVCLAL'', p); ' +
    'Check(rs.Size > 0, ''TResourceStream takes a script PChar as the resource type''); rs.Free; end.');
end;

procedure WidthKeyPress;
begin
  Run('OnKeyPress on an edit',
    'var Seen: Integer; ' +
    'procedure KP(Sender: TObject; var Key: Char); begin Seen := Ord(Key); Key := HostChar2; end; ' +
    'procedure Keep(Sender: TObject; var Key: Char); begin Seen := Ord(Key); end; ' +
    'var e: TEdit; r: Integer; begin e := HostEdit; e.OnKeyPress := @KP; r := HostFireKey(e, HostChar); ' +
    'Check(Seen = Ord(HostChar), ''OnKeyPress: the handler sees the whole key''); ' +
    'Check(r = Ord(HostChar2), ''OnKeyPress: the handler''''s key reaches the control whole''); ' +
    'e.OnKeyPress := @Keep; r := HostFireKey(e, HostChar); ' +
    'Check(r = Ord(HostChar), ''OnKeyPress: a key left alone stays what it was''); ' +
    'e.OnKeyPress := nil; Seen := 0; r := HostFireKey(e, HostChar); ' +
    'Check((Seen = 0) and (r = Ord(HostChar)), ''OnKeyPress: nil takes the handler off''); end.');
  Run('OnKeyPress on a form',
    'var Seen: Integer; ' +
    'procedure KP(Sender: TObject; var Key: Char); begin Seen := Ord(Key); Key := HostChar2; end; ' +
    'var f: TForm; r: Integer; begin f := HostForm; f.OnKeyPress := @KP; r := HostFireKey(f, HostChar); ' +
    'Check((Seen = Ord(HostChar)) and (r = Ord(HostChar2)), ''OnKeyPress on a form, both ways whole''); ' +
    'f.OnKeyPress := nil; end.');
end;

procedure WidthTextBuf;
begin
  Run('TControl text buffers',
    'var l: TLabel; s: string; p: PChar; n: Integer; begin l := TLabel.Create(nil); ' +
    's := ''x'' + HostChar; p := s; l.SetTextBuf(p); ' +
    'Check(l.Caption = ''x'' + HostChar, ''SetTextBuf takes the whole text''); ' +
    'Check(l.GetTextLen = 2, ''GetTextLen counts characters''); ' +
    's := StringOfChar(''.'', 9); n := l.GetTextBuf(s, 10); ' +
    'Check(n = 2, ''GetTextBuf answers in characters''); ' +
    'Check(Copy(s, 1, 2) = ''x'' + HostChar, ''GetTextBuf fills the script''''s buffer whole''); ' +
    'l.Free; end.');
  Run('TCustomEdit selection buffers',
    'var e: TEdit; s: string; p: PChar; n, b: Integer; begin e := HostEdit; ' +
    'e.Text := ''x'' + HostChar; e.SelectAll; b := HostOverrides; ' +
    's := StringOfChar(''.'', 9); n := e.GetSelTextBuf(s, 10); ' +
    'Check(n = 2, ''GetSelTextBuf answers in characters''); ' +
    'Check(Copy(s, 1, 2) = ''x'' + HostChar, ''GetSelTextBuf fills the script''''s buffer whole''); ' +
    'Check(HostOverrides = b + 1, ''GetSelTextBuf reaches a descendant''''s override''); ' +
    's := HostChar + ''y''; p := s; e.SetSelTextBuf(p); ' +
    'Check(e.Text = HostChar + ''y'', ''SetSelTextBuf takes the whole text''); end.');
end;

procedure WidthParser;
begin
  Run('TParser',
    'var ss: TStringStream; p: TParser; begin ss := TStringStream.Create(''abc + 12''); p := TParser.Create(ss); ' +
    'Check(p.Token = toSymbol, ''TParser.Token reads a symbol''); ' +
    'Check(Ord(p.Token) = 1, ''TParser.Token has no noise above its low byte''); ' +
    'Check(p.TokenString = ''abc'', ''TParser.TokenString''); ' +
    'Check(p.NextToken = ''+'', ''TParser.NextToken''); ' +
    'Check(Ord(p.Token) = 43, ''TParser.Token after a move''); ' +
    'p.NextToken; Check(p.Token = toInteger, ''TParser reads an integer''); ' +
    'Check(p.TokenInt = 12, ''TParser.TokenInt''); p.Free; ss.Free; end.');
end;

procedure WidthDB;
begin
  Run('TFieldChars',
    'var f: TStringField; begin f := TStringField.Create(nil); f.ValidChars := [''a'', ''b'']; ' +
    'Check(''a'' in f.ValidChars, ''TField.ValidChars holds its members''); ' +
    'Check(not (''z'' in f.ValidChars), ''TField.ValidChars holds nothing else''); f.Free; end.');
  { TBlobData is Delphi's: a string before 2009, bytes from then on (the generated uPSC_DB declares it so) }
  {$IF defined(FPC) or (CompilerVersion < 20)}
  Run('TParam.AsBlob',
    'var ps: TParams; x: TParam; begin ps := TParams.Create; x := ps.CreateParam(ftBlob, ''b'', ptInput); ' +
    'x.AsBlob := ''abc''; Check(x.AsBlob = ''abc'', ''TParam.AsBlob reads what was written''); ' +
    'Check(HostBlobLen(x) = 3, ''TParam.AsBlob holds one byte a character''); ps.Free; end.');
  {$ELSE}
  Run('TParam.AsBlob',
    'var ps: TParams; x: TParam; b: TBlobData; begin ps := TParams.Create; x := ps.CreateParam(ftBlob, ''b'', ptInput); ' +
    'SetLength(b, 3); b[0] := 97; b[1] := 98; b[2] := 99; x.AsBlob := b; b := x.AsBlob; ' +
    'Check((Length(b) = 3) and (b[1] = 98), ''TParam.AsBlob reads what was written''); ' +
    'Check(HostBlobLen(x) = 3, ''TParam.AsBlob holds the bytes''); ps.Free; end.');
  {$IFEND}
end;

{ --- import units: fix groups --- }

procedure GroupClasses;
begin
  Run('overrides of TStrings',
    'var s: TStrings; b: Integer; begin s := HostStrings; b := HostOverrides; ' +
    'Check(s.IndexOfName(''x'') = 77, ''IndexOfName reaches a descendant''''s override''); ' +
    's.InsertObject(0, ''a'', nil); Check(HostOverrides = b + 2, ''InsertObject reaches a descendant''''s override''); end.');
  Run('streams',
    'var m, m2: TMemoryStream; s, t: string; n: Integer; begin m := TMemoryStream.Create; m2 := TMemoryStream.Create; ' +
    's := ''abcd''; n := Length(s) * HostCharSize; m.WriteBuffer(s, n); ' +
    'Check(m.Size = n, ''WriteBuffer writes the count''); m.Position := 0; ' +
    't := StringOfChar(''.'', 4); m.ReadBuffer(t, n); Check(t = ''abcd'', ''ReadBuffer reads it back''); ' +
    'm.Position := 0; Check(m2.CopyFrom(m, 0) = n, ''CopyFrom of everything''); ' +
    'Check(m2.Size = n, ''CopyFrom writes it''); m.SetSize(3); Check(m.Size = 3, ''SetSize''); ' +
    'm.Free; m2.Free; end.');
  Run('a stream past 4 GB',
    'var b: TStream; begin b := HostBig; Check(b.Size = 5000000000, ''TStream.Size past 4 GB''); ' +
    'b.Position := 4500000000; Check(b.Position = 4500000000, ''TStream.Position past 4 GB''); end.');
  Run('TStringStream', 'var ss: TStringStream; begin ss := TStringStream.Create(''hello''); ' +
    'Check(ss.Size = 5, ''TStringStream.Create(AString) holds the string''); ss.Free; end.');
  Run('constants of Classes', 'begin Check(fmCreate = HostFmCreate, ''fmCreate as this compiler has it''); end.');
  Run('TCollection.Create',
    'var c: TCollection; ok: Boolean; begin ok := False; try c := TCollection.Create; except ok := True; end; ' +
    'Check(ok, ''TCollection.Create refuses, it cannot pass an item class''); end.');
  Run('date of a negative TDateTime',
    'var d: TDateTime; begin Check(DateTimeToUnix(25569.5' + cUTC + ') = 43200, ''DateTimeToUnix after 1899''); ' +
    'Check(DateTimeToUnix(-1.5' + cUTC + ') = -2209204800, ''DateTimeToUnix before 30 December 1899''); ' +
    'd := UnixToDateTime(-2209204800' + cUTC + '); Check(Abs(d + 1.5) < 0.000001, ''UnixToDateTime before 30 December 1899''); end.');
end;

function NoStreamUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := Name = 'SYSTEM';
  if Result then
  begin
    SIRegister_Std(Sender);
    SIRegister_Classes(Sender, False);
  end;
end;

procedure GroupClassesNoStreams;
var
  C: TPSPascalCompiler;
  CI: TPSRuntimeClassImporter;
begin
  C := TPSPascalCompiler.Create;
  CI := TPSRuntimeClassImporter.Create;
  try
    C.OnUses := NoStreamUses;
    Report(not C.Compile('var p: TParser; begin end.') and (Pos('System(', Messages(C)) = 0),
      'without streams there is no TParser, and the registration holds', Messages(C));
    RIRegister_Std(CI);
    RIRegister_Classes(CI, False);
    Report(CI.FindClass('TParser') = nil, 'without streams the runtime has no TParser either');
  finally
    CI.Free;
    C.Free;
  end;
end;

procedure GroupControls;
begin
  Run('constants of Controls',
    'begin Check(mrAll = HostMr(0), ''mrAll as this compiler has it''); ' +
    'Check(mrNoToAll = HostMr(1), ''mrNoToAll as this compiler has it''); ' +
    'Check(mrYesToAll = HostMr(2), ''mrYesToAll as this compiler has it''); ' +
    'Check(Ord(alCustom) = 6, ''TAlign has alCustom''); end.');
  Run('TEdit.Clear', 'var e: TEdit; b: Integer; begin e := HostEdit; b := HostOverrides; e.Clear; ' +
    'Check(HostOverrides = b + 1, ''TCustomEdit.Clear reaches a descendant''''s override''); end.');
  Run('TForm',
    'var f: TForm; b: Integer; begin f := HostForm; f.Left := 11; f.Top := 12; f.ClientWidth := 300; f.ClientHeight := 200; ' +
    'Check((f.Left = 11) and (f.Top = 12), ''TForm.Left, Top''); ' +
    'Check((f.ClientWidth = 300) and (f.ClientHeight = 200), ''TForm.ClientWidth, ClientHeight''); ' +
    'b := HostOverrides; Check(f.ShowModal = 42, ''TForm.ShowModal reaches a descendant''''s override''); ' +
    'Check(HostOverrides = b + 1, ''and it ran once''); end.');
  Run('menu members',
    'var e: TEdit; l: TLabel; f: TForm; pm: TPopupMenu; mm: TMainMenu; ok: Boolean; begin pm := TPopupMenu.Create(nil); ' +
    'mm := TMainMenu.Create(nil); e := HostEdit; f := HostForm; l := TLabel.Create(nil); ' +
    'e.PopupMenu := pm; Check(e.PopupMenu = pm, ''TEdit.PopupMenu, registered before TPopupMenu''); e.PopupMenu := nil; ' +
    'l.PopupMenu := pm; Check(l.PopupMenu = pm, ''TLabel.PopupMenu''); l.Free; ' +
    'f.Menu := mm; Check(f.Menu = mm, ''TForm.Menu''); f.Menu := nil; ' +
    'ok := False; try mm.AutoHotkeys := TMenuAutoFlag(7); except ok := True; end; ' +
    'Check(ok, ''TMenu.AutoHotkeys refuses a value outside its type''); ' +
    'mm.AutoHotkeys := maManual; Check(mm.AutoHotkeys = maManual, ''TMenu.AutoHotkeys takes one of its own''); ' +
    'pm.Free; mm.Free; end.');
  Run('TCanvas',
    'var b: TBitmap; c: TCanvas; ok: Boolean; begin b := TBitmap.Create; b.Width := 8; b.Height := 8; ' +
    'b.Canvas.TextOut(0, 0, ''x'' + HostChar); Check(b.Canvas.TextWidth(''x'') > 0, ''TCanvas.TextOut, TextWidth''); ' +
    'b.Canvas.Rectangle(0, 0, 8, 8); ok := False; try b.Canvas.FloodFill(1, 1, 0, TFillStyle(5)); except ok := True; end; ' +
    'Check(ok, ''TCanvas.FloodFill refuses a style outside its type''); b.Free; ' +
    'c := TCanvas.Create; Check(c <> nil, ''TCanvas.Create''); c.Free; end.');
  {$IF CompilerVersion >= 18}
  Run('TPenStyle', 'begin Check(Ord(psAlternate) = ' + TbtString(IntToStr(Ord(psAlternate))) +
    ', ''TPenStyle as this compiler has it''); end.');
  {$IFEND}
end;

procedure GroupDB;
begin
  Run('TDataSet',
    'var Fired: Integer; procedure BO(DataSet: TDataSet); begin Inc(Fired); end; ' +
    'var d: TDataSet; b: Integer; begin d := HostDataSet; b := HostOverrides; ' +
    {$IF CompilerVersion >= 20}
    'Check(d.MoveBy(1) = 99, ''TDataSet.MoveBy reaches a descendant''''s override''); ' +
    'Check(HostOverrides = b + 1, ''and it ran once''); ' +
    {$IFEND}
    'Fired := 0; d.BeforeOpen := @BO; HostFireBeforeOpen(d); ' +
    'Check(Fired = 1, ''a script handler set through the event helper runs''); ' +
    'd.BeforeOpen := nil; HostFireBeforeOpen(d); Check(Fired = 1, ''nil takes it off''); end.');
  { from Delphi 2009 TLookupList is abstract, the list is a TDefaultLookupList (as in Delphi; the generated uPSC_DB) }
  {$IF defined(FPC) or (CompilerVersion < 20)}
  Run('TLookupList',
    'var l: TLookupList; begin l := TLookupList.Create; l.Add(''k'', ''v''); ' +
    'Check(l.ValueOfKey(''k'') = ''v'', ''TLookupList.Create makes one that works''); l.Free; end.');
  {$ELSE}
  Run('TLookupList',
    'var l: TLookupList; begin l := TDefaultLookupList.Create; l.Add(''k'', ''v''); ' +
    'Check(l.ValueOfKey(''k'') = ''v'', ''TDefaultLookupList.Create makes one that works''); l.Free; end.');
  {$IFEND}
end;

procedure GroupDll;
var
  C: TPSPascalCompiler;
  E: TPSExec;
  CI: TPSRuntimeClassImporter;
  D: TbtAnsiString;
const
  Src: TbtString =
    'function MD(a, b, c: Integer): Integer; external ''MulDiv@"kernel32.dll" stdcall''; ' +
    'function Bad: Integer; external ''Nope@ps_no_such_lib.dll stdcall delayload''; ' +
    'var ok: Boolean; begin Mark(1); Check(MD(6, 7, 2) = 21, ''a library name in quotes''); ' +
    'ok := False; try Bad; except ok := True; end; ' +
    'Check(ok, ''a missing library is an error a script catches''); ' +
    'Check(DLLGetLastError = 126, ''and DLLGetLastError says why''); end.';
begin
  C := TPSPascalCompiler.Create;
  E := TPSExec.Create;
  CI := TPSRuntimeClassImporter.Create;
  try
    C.OnUses := ScriptUses;
    if not C.Compile(Src) then
    begin
      Report(False, 'DLL script', 'compile: ' + Messages(C));
      Exit;
    end;
    C.GetOutput(D);
    RegisterHost(E, CI);
    if not E.LoadData(D) then
    begin
      Report(False, 'DLL script', 'load');
      Exit;
    end;
    Report(E.RunScript and (E.ExceptionCode = erNoError), 'DLL script runs',
      string(PSErrorToString(E.ExceptionCode, E.ExceptionString)));
    Report(UnloadAll(E), 'UnloadAll');
    MarkCount := 0;
    Report(E.RunScript and (E.ExceptionCode = erNoError) and Marked(1), 'the next run loads its library again',
      string(PSErrorToString(E.ExceptionCode, E.ExceptionString)));
  finally
    E.Free;
    CI.Free;
    C.Free;
  end;
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := ScriptUses;
    Report(C.Compile('function X: Integer; external ''Nope@"ps@no_lib.dll" stdcall delayload''; begin end.'),
      'an @ inside a quoted library name compiles', Messages(C));
  finally
    C.Free;
  end;
end;

{ --- preprocessor --- }

const
  CR = #13#10;

{ leaves freed blocks full of an invalid source character on the heap }
procedure DirtyHeap(MaxBytes: Integer);
var
  s: array[0..255] of TbtString;
  i, j, Len: Integer;
begin
  for i := Low(s) to High(s) do
  begin
    Len := (MaxBytes div SizeOf(TbtChar)) * (i + 1) div (High(s) + 1) + 16;
    SetLength(s[i], Len);
    for j := 1 to Len do
      s[i][j] := TbtChar(#1);
  end;
end;

function NeedFile(Sender: TPSPreProcessor; const CallingFileName: TbtString;
  var FileName, Output: TbtString): Boolean;
begin
  Result := True;
  if FileName = 'A.INC' then
    Output := TbtString('var i: Integer;' + CR)
  else if FileName = 'WIDE.INC' then
    Output := TbtString('{ ') + HostChar + TbtString(' }' + CR)
  else if FileName = 'OPEN.INC' then
    Output := TbtString('var s: string; const k = ''open')
  else if FileName = 'LINE.INC' then
    Output := TbtString('var i: Integer; // ends with the include')
  else
    Result := False;
end;

function PlainUses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := True;
end;

{ the first compiler message of Src through the preprocessor }
procedure Place(const Src: TbtString; out aName: string; out aRow, aCol, aPos: Cardinal);
var
  PP: TPSPreProcessor;
  C: TPSPascalCompiler;
  dta: TbtString;
begin
  aName := 'no message';
  aRow := 0;
  aCol := 0;
  aPos := 0;
  PP := TPSPreProcessor.Create;
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := PlainUses;
    PP.OnNeedFile := NeedFile;
    PP.MainFile := Src;
    PP.MainFileName := 'MAIN';
    PP.PreProcess('MAIN', dta);
    C.Compile(dta);
    PP.AdjustMessages(C);
    if C.MsgCount > 0 then
    begin
      aName := string(C.Msg[0].ModuleName);
      aRow := C.Msg[0].Row;
      aCol := C.Msg[0].Col;
      aPos := C.Msg[0].Pos;
    end;
  finally
    C.Free;
    PP.Free;
  end;
end;

{ '' when Src preprocesses and compiles, else what stopped it }
function Preprocessed(const Src: TbtString): string;
var
  PP: TPSPreProcessor;
  C: TPSPascalCompiler;
  dta: TbtString;
begin
  Result := '';
  PP := TPSPreProcessor.Create;
  C := TPSPascalCompiler.Create;
  try
    try
      C.OnUses := PlainUses;
      PP.OnNeedFile := NeedFile;
      PP.MainFile := Src;
      PP.MainFileName := 'MAIN';
      PP.PreProcess('MAIN', dta);
      if not C.Compile(dta) then
        Result := 'compile: ' + Messages(C);
    except
      on E: EPSPreProcessor do
        Result := E.Message;
    end;
  finally
    C.Free;
    PP.Free;
  end;
end;

procedure PreProcessPlaces;
var
  lName: string;
  lRow, lCol, lPos: Cardinal;
  lRound: Integer;
  Ok: Boolean;
  lPrefix: TbtString;
begin
  { the file before the error holds an include: its row, column and place are in the including file, in characters }
  Ok := True;
  for lRound := 1 to 10 do
  begin
    DirtyHeap(8192);
    Place(TbtString('{$I A.INC}' + CR + 'begin' + CR + '  i := ''x'';' + CR + 'end.' + CR), lName, lRow, lCol, lPos);
    if (lName <> 'MAIN') or (lRow <> 3) or (lPos - lCol + 1 <> 19) then
      Ok := False;
  end;
  Report(Ok, 'behind an include: the message''s row and place are the including file''s, on a dirty heap',
    lName + ' ' + IntToStr(lRow) + ':' + IntToStr(lCol) + ' pos ' + IntToStr(lPos));
  { the text before the error is wider than a byte a character }
  lPrefix := TbtString('{ ') + HostChar + TbtString(HostChar) + TbtString(' }' + CR + 'var i: Integer;' + CR + 'begin' + CR);
  Place(lPrefix + TbtString('  i := ''x'';' + CR + 'end.' + CR), lName, lRow, lCol, lPos);
  Report((lRow = 4) and (lPos - lCol + 1 = Cardinal(Length(lPrefix))), 'a place counts characters',
    IntToStr(lRow) + ' pos ' + IntToStr(lPos) + ' col ' + IntToStr(lCol));
  { line breaks of #10 alone and a // comment before them }
  Place(TbtString('var i: Integer;'#10'// c'#10'begin'#10'  i := ''x'';'#10'end.'#10), lName, lRow, lCol, lPos);
  Report(lRow = 4, 'rows behind a // comment and #10 line breaks', IntToStr(lRow));
end;

procedure PreProcessDirectives;
var
  s: string;
begin
  { a token that starts with a line break follows a // comment: the row start behind it }
  s := Preprocessed(TbtString('// c' + CR + '{$ENDIF}' + CR + 'begin end.'));
  Report(Pos(':1', Copy(s, Length(s) - 1, 2)) = 1, 'a directive''s column behind a // comment', s);
  s := Preprocessed(TbtString('(*$DEFINE X*){$IFDEF X}begin end.{$ENDIF}'));
  Report(s = '', '(*$ opens a directive', s);
  s := Preprocessed(TbtString('(*) begin *) begin end.'));
  Report(s = '', '(*) does not close the comment it opens', s);
  s := Preprocessed(TbtString('{$DEFINE X}{$DEFINE X}{$UNDEF X}{$IFDEF X}junk{$ENDIF}begin end.'));
  Report(s = '', '$UNDEF takes every entry of a symbol', s);
  s := Preprocessed(TbtString('{$IFDEF'#9'X}junk{$ENDIF}begin end.'));
  Report(s = '', 'a tab separates a directive from its operand', s);
  s := Preprocessed(TbtString('{$IFDEF}junk{$ENDIF}begin end.'));
  Report(Pos('Missing parameter', s) > 0, '$IFDEF without an operand is refused', s);
  s := Preprocessed(TbtString('{$I}begin end.'));
  Report(Pos('Missing parameter', s) > 0, '$I without an operand is refused', s);
  s := Preprocessed(TbtString('{$DEFINE X'));
  Report(Pos('Unexpected end', s) > 0, 'a directive the text ends inside is refused', s);
  s := Preprocessed(TbtString('{$I OPEN.INC}'''';begin end.'));
  Report(Pos('Unexpected end', s) > 0, 'a string an include ends inside is refused', s);
  s := Preprocessed(TbtString('{$I LINE.INC}begin i := 1; end.'));
  Report(s = '', 'a // comment ends with its include', s);
  s := Preprocessed(TbtString('{$I NOPE.INC}begin end.'));
  Report(Pos('NOPE.INC', s) > 0, 'an include not found names itself', s);
end;

procedure PreProcessText;
var
  PP: TPSPreProcessor;
  L: TStringList;
  Src, Output: TbtString;
  Res: TPSLineInfoResults;
begin
  PP := TPSPreProcessor.Create;
  L := TStringList.Create;
  try
    PP.OnNeedFile := NeedFile;
    { no directive: exactly the source, the character beyond ANSI too }
    Src := TbtString('{ ') + HostChar + TbtString(' }' + CR + 'begin end.' + CR);
    PP.MainFile := Src;
    PP.MainFileName := 'MAIN';
    DirtyHeap(8192);
    PP.PreProcess('MAIN', Output);
    Report(Output = Src, 'the output is exactly the source, in characters', IntToStr(Length(Output)));
    PP.Clear;
    { an include with that character: its text is in the output whole }
    PP.MainFile := TbtString('{$I WIDE.INC}' + CR + 'begin end.' + CR);
    PP.MainFileName := 'MAIN';
    DirtyHeap(8192);
    PP.PreProcess('MAIN', Output);
    Report(Pos(TbtString(HostChar), Output) = 3, 'an include''s text comes through whole');
    Report(Pos(TbtString('begin end.'), Output) > 0, 'and the including file goes on behind it');
    PP.Clear;
    { the unit's name: a module's own line information, found under it alone }
    PP.MainFile := TbtString('begin end.');
    PP.MainFileName := 'U.PAS';
    PP.PreProcess('U.PAS', Output, 'MyUnit');
    Report(PP.CurrentLineInfo[0].ModuleName = 'MYUNIT', 'a unit''s text keeps its module name');
    Report(PP.CurrentLineInfo.GetLineInfo('MYUNIT', 0, Res) and (Res.Name = 'U.PAS'), 'found under that module');
    Report(not PP.CurrentLineInfo.GetLineInfo('', 0, Res), 'and not as the main script');
    PP.Clear;
    { Defines holds its own copy }
    L.Add('Y');
    PP.Defines := L;
    L.Clear;
    PP.MainFile := TbtString('{$IFDEF Y}ok{$ENDIF}');
    PP.MainFileName := 'MAIN';
    PP.PreProcess('MAIN', Output);
    Report(Pos(TbtString('ok'), Output) > 0, 'Defines takes a copy of the list');
  finally
    L.Free;
    PP.Free;
  end;
end;

{ --- debugger --- }

procedure DebugLine(Sender: TPSDebugExec; const Name: tbtstring; Position, Row, Col: Cardinal);
begin
  HookRows := HookRows + IntToStr(Row) + ' ';
  if Sender.GetCurrentPosition <> Position then
    HookPosOk := False;
  if (HookMode = 1) and (Row = 15) then
    Sender.Stop;
  if (HookMode = 2) and (Row = 15) then
    Sender.Pause;
end;

const
  DebugSrc: TbtString =
    'var g: Integer;'#13#10 +             // 1
    'procedure Inner;'#13#10 +            // 2
    'begin'#13#10 +                       // 3
    '  HostCallStack;'#13#10 +            // 4
    'end;'#13#10 +                        // 5
    'procedure Outer;'#13#10 +            // 6
    'var local: Integer;'#13#10 +         // 7
    'begin'#13#10 +                       // 8
    '  local := 1;'#13#10 +               // 9
    '  Inner;'#13#10 +                    // 10
    'end;'#13#10 +                        // 11
    'begin'#13#10 +                       // 12
    '  Mark(13);'#13#10 +                 // 13
    '  Outer;'#13#10 +                    // 14
    '  Mark(15);'#13#10 +                 // 15
    '  Mark(16);'#13#10 +                 // 16
    'end.'#13#10;                         // 17

function DebugRun(aMode: Integer; out aStatus: TPSStatus): Boolean;
var
  C: TPSPascalCompiler;
  E: TPSDebugExec;
  CI: TPSRuntimeClassImporter;
  D: TbtAnsiString;
  lDebug: TbtString;
begin
  Result := False;
  aStatus := isNotLoaded;
  HookMode := aMode;
  HookRows := ' ';
  HookPosOk := True;
  MarkCount := 0;
  HostStack := '';
  HostStackCount := 0;
  C := TPSPascalCompiler.Create;
  E := TPSDebugExec.Create;
  CI := TPSRuntimeClassImporter.Create;
  try
    C.OnUses := ScriptUses;
    if not C.Compile(DebugSrc) then
    begin
      Report(False, 'debug script', 'compile: ' + Messages(C));
      Exit;
    end;
    C.GetOutput(D);
    RegisterHost(E, CI);
    if not E.LoadData(D) then
    begin
      Report(False, 'debug script', 'load');
      Exit;
    end;
    C.GetDebugOutput(lDebug);
    E.LoadDebugData(lDebug);
    E.DebugEnabled := True;
    E.OnSourceLine := DebugLine;
    CurDebug := E;
    E.RunScript;
    aStatus := E.Status;
    Result := True;
    if aStatus = isPaused then
      E.Stop;
  finally
    CurDebug := nil;
    E.Free;
    CI.Free;
    C.Free;
  end;
end;

procedure DebugChecks;
var
  lStatus: TPSStatus;
begin
  if not DebugRun(0, lStatus) then
    Exit;
  Report((Pos(' 4 ', HookRows) > 0) and (Pos(' 13 ', HookRows) > 0) and (Pos(' 16 ', HookRows) > 0), 'line hook gets the script''s rows', HookRows);
  Report(HookPosOk, 'GetCurrentPosition is the place the line hook gets');
  Report(Marked(13) and Marked(15) and Marked(16), 'a full run runs everything');
  Report(HostStackCount = 3, 'GetCallStack counts the routines, the entry routine too', IntToStr(HostStackCount) + ': ' + HostStack);
  Report(Pos('INNER', UpperCase(HostStack)) = 1, 'GetCallStack starts at the current routine', HostStack);
  Report(Pos('OUTER', UpperCase(HostStack)) > 0, 'and names its caller', HostStack);

  if not DebugRun(1, lStatus) then
    Exit;
  Report(Marked(13) and not Marked(15) and not Marked(16), 'a line hook that stops the script: the line does not run');

  if not DebugRun(2, lStatus) then
    Exit;
  Report(lStatus = isPaused, 'Pause without an idle call is the executor''s pause');
  Report(not Marked(15), 'and the line does not run', HookRows);
end;

{ --- components --- }

procedure TEvents.CompImport(Sender: TObject; x: TPSPascalCompiler);
begin
  SIRegister_Std(x);
  if x.FindType('TNOTIFYEVENT') = nil then
    x.AddTypeS('TNotifyEvent', 'procedure(Sender: TObject)');
  x.AddDelphiFunction('procedure Mark(I: Integer)');
  x.AddDelphiFunction('procedure HostGuards');
end;

procedure TEvents.ExecImport(Sender: TObject; se: TPSExec; x: TPSRuntimeClassImporter);
begin
  RIRegister_Std(x);
  { here and not by AddFunction: SetCompiled loads code without a compilation }
  se.RegisterDelphiFunction(@Mark, 'MARK', cdRegister);
  se.RegisterDelphiFunction(@HostGuards, 'HOSTGUARDS', cdRegister);
end;

procedure TEvents.Breakpoint(Sender: TObject; const FileName: tbtstring; Position, Row, Col: Cardinal);
var
  D: TPSScriptDebugger;
begin
  D := Sender as TPSScriptDebugger;
  Inc(BreakHits);
  BreakVar := string(D.GetVarContents('X'));
  D.Resume;
end;

procedure TEvents.LineInfo(Sender: TObject; const FileName: tbtstring; Position, Row, Col: Cardinal);
begin
  LineLog := LineLog + string(FileName) + ':' + IntToStr(Row) + ' ';
end;

function TEvents.NeedFile(Sender: TObject; const OrginFileName: tbtstring; var FileName, Output: tbtstring): Boolean;
begin
  Result := FileName = 'A.INC';
  if Result then
    Output := 'var i: Integer;'#13#10'procedure Step; begin i := 1; Mark(41); end;'#13#10;
end;

function TEvents.FindUnit(Sender: TObject; const OrginFileName: tbtstring; var FileName, Output: tbtstring): Boolean;
begin
  Result := True;
  Output := 'unit U1;'#13#10'interface'#13#10'procedure Foo;'#13#10'implementation'#13#10'procedure Foo;'#13#10 +
    'begin'#13#10;
  if UnitBroken then
    Output := Output + '  Mark(''x'');'#13#10
  else
    Output := Output + '  Mark(51);'#13#10;
  Output := Output + 'end;'#13#10'end.'#13#10;
end;

procedure SetupScript(S: TPSScript; Ev: TEvents);
begin
  S.OnCompImport := Ev.CompImport;
  S.OnExecImport := Ev.ExecImport;
end;

procedure ComponentChecks;
var
  S: TPSScriptDebugger;
  Ev: TEvents;
  lData: TbtAnsiString;
begin
  Ev := TEvents.Create;
  S := TPSScriptDebugger.Create(nil);
  try
    SetupScript(S, Ev);
    S.MainFileName := 'M';
    S.Script.Text := 'begin Mark(21); end.';
    { a property assigned from itself does not empty it }
    S.Script := S.Script;
    Report(S.Script.Count = 1, 'Script assigned from itself keeps its text');
    S.Defines := S.Defines;
    Report(S.Compile, 'TPSScript.Compile');
    S.GetCompiled(lData);
    Report(Length(lData) > 0, 'GetCompiled gives the byte buffer');
    MarkCount := 0;
    S.SetCompiled(lData);
    Report(S.Execute and Marked(21), 'SetCompiled takes it back and Execute runs it');

    { the row a run ended on is no repeat at the next: a breakpoint hits on each run }
    S.Script.Text := 'begin Mark(22); end.';
    S.OnBreakpoint := Ev.Breakpoint;
    S.SetBreakPoint(S.MainFileName, 1);
    Report(S.Compile, 'debugger script compiles');
    BreakHits := 0;
    S.Execute;
    S.Execute;
    Report(BreakHits = 2, 'a breakpoint hits on each run', IntToStr(BreakHits));
    S.ClearBreakPoints;

    { a name of the current routine ends the search, even before its value is on the stack }
    S.Script.Text :=
      'var x: Integer;'#13#10 +
      'procedure P;'#13#10 +
      'var x: string;'#13#10 +
      'begin'#13#10 +
      '  x := ''inner'';'#13#10 +
      '  Mark(23);'#13#10 +
      'end;'#13#10 +
      'begin'#13#10 +
      '  x := 5;'#13#10 +
      '  P;'#13#10 +
      'end.'#13#10;
    S.SetBreakPoint(S.MainFileName, 6);
    Report(S.Compile, 'watch script compiles');
    BreakVar := '';
    S.Execute;
    Report(Pos('inner', BreakVar) > 0, 'GetVarContents finds the routine''s own name, not the global', BreakVar);
    S.ClearBreakPoints;

    { nothing is compiled or loaded under a run }
    S.Script.Text := 'begin HostGuards; end.';
    Report(S.Compile, 'guard script compiles');
    GuardRaised := 0;
    CurScript := S;
    S.Execute;
    CurScript := nil;
    Report(GuardRaised = 2, 'Compile and SetCompiled refuse under a run', IntToStr(GuardRaised));
  finally
    S.Free;
    Ev.Free;
  end;
end;

{ the path a debugger host takes: TPSScript with the preprocessor, includes and units }
procedure PreProcessorPath;
var
  S: TPSScriptDebugger;
  Ev: TEvents;
begin
  Ev := TEvents.Create;
  S := TPSScriptDebugger.Create(nil);
  try
    SetupScript(S, Ev);
    S.UsePreProcessor := True;
    S.OnNeedFile := Ev.NeedFile;
    S.OnFindUnknownFile := Ev.FindUnit;
    S.OnLineInfo := Ev.LineInfo;
    S.MainFileName := 'M';

    S.Script.Text := '{$I A.INC}'#13#10'begin'#13#10'  Step;'#13#10'  Mark(42);'#13#10'end.'#13#10;
    Report(S.Compile, 'through the preprocessor: compiles');
    LineLog := ' ';
    MarkCount := 0;
    Report(S.Execute and Marked(41) and Marked(42), 'through the preprocessor: runs');
    Report(Pos(' A.INC:2 ', LineLog) > 0, 'a row in an include names the include', LineLog);
    Report(Pos(' M:3 ', LineLog) > 0, 'a row behind an include is the including file''s', LineLog);
    Report(Pos(' M:4 ', LineLog) > 0, 'and the next one too', LineLog);

    S.Script.Text := '{$I A.INC}'#13#10'begin'#13#10'  i := ''x'';'#13#10'end.'#13#10;
    Report(not S.Compile, 'through the preprocessor: an error stops the compile');
    Report((S.CompilerMessageCount > 0) and (S.CompilerMessages[0].ModuleName = 'M') and (S.CompilerMessages[0].Row = 3),
      'its message is placed in the including file', string(S.CompilerErrorToStr(0)));

    S.Script.Text := '{$I A.INC}'#13#10'begin'#13#10'  RaiseException(erCustomError, ''x'');'#13#10'end.'#13#10;
    Report(S.Compile, 'a script that raises compiles');
    Report(not S.Execute, 'and fails');
    Report((S.ExecErrorRow = 3) and (S.ExecErrorFileName = 'M'), 'the run''s error is placed in the including file',
      string(S.ExecErrorFileName) + ':' + IntToStr(S.ExecErrorRow));

    S.Script.Text := 'uses U1;'#13#10'begin'#13#10'  Foo;'#13#10'end.'#13#10;
    UnitBroken := False;
    Report(S.Compile, 'a script unit through the preprocessor compiles');
    LineLog := ' ';
    MarkCount := 0;
    Report(S.Execute and Marked(51), 'and runs');
    Report(Pos(':7 ', LineLog) > 0, 'a row in a unit is the unit''s own', LineLog);
    Report(Pos(' M:3 ', LineLog) > 0, 'a row of the main script stays its own, the unit''s text beside it', LineLog);

    UnitBroken := True;
    Report(not S.Compile, 'an error in a unit stops the compile');
    Report((S.CompilerMessageCount > 0) and (S.CompilerMessages[0].Row = 7), 'its message has the unit''s row',
      string(S.CompilerErrorToStr(0)));
    UnitBroken := False;
  finally
    S.Free;
    Ev.Free;
  end;
end;

procedure ExtensionChecks;
const
  cWithRoutine =
    'procedure BtnClick(Sender: TObject);'#13#10 +
    'begin'#13#10 +
    '  Mark(31);'#13#10 +
    'end;'#13#10 +
    'begin'#13#10 +
    '  Mark(32);'#13#10 +
    'end.'#13#10;
var
  X: TPSScriptExtension;
  Ev: TEvents;
  B: TButton;
  lData: TbtAnsiString;
  lBefore: Integer;
  lText: string;
begin
  Ev := TEvents.Create;
  X := TPSScriptExtension.Create(nil);
  B := TButton.Create(nil);
  try
    SetupScript(X, Ev);
    X.Script.Text := cWithRoutine;
    Report(X.Compile, 'TPSScriptExtension.Compile');
    X.ProcName[B, 'OnClick'] := 'BtnClick';
    Report(X.ProcName[B, 'OnClick'] = 'BtnClick', 'a binding names its routine');
    MarkCount := 0;
    Report(X.Execute and Marked(32), 'TPSScriptExtension.Execute');
    B.Click;
    Report(Marked(31), 'the bound event runs the script routine');

    { the code loaded stands in for the script, and fills the events (the buffer is bytes) }
    X.GetCompiled(lData);
    X.SetCompiled(lData);
    MarkCount := 0;
    B.Click;
    Report(Marked(31), 'SetCompiled fills the events from the code it loads');
    Report(X.NeedCompiling, 'NeedCompiling stays, the text''s compilation was dropped');
    MarkCount := 0;
    Report(X.Execute and Marked(32), 'Execute runs the code loaded without compiling over it');
    Report(X.LoadExec = False, 'LoadExec with nothing compiled loads nothing');
    MarkCount := 0;
    B.Click;
    Report(Marked(31), 'and leaves the code loaded in the events');

    { InsertMethod reads tokens: a comment or a string is no code, a character beyond ANSI is one character }
    X.Script.Text := string(TbtString('{ begin ') + HostChar + TbtString(' }'#13#10'const k = ''end'';'#13#10 +
      '// end'#13#10'procedure Old; begin end;'#13#10'begin'#13#10'end.'));
    X.MethodList.InsertMethod('procedure Added;'#13#10'begin'#13#10'end;');
    lText := X.Script.Text;
    Report((Pos('procedure Added', lText) > Pos('procedure Old', lText)) and (Pos('procedure Added', lText) < Pos('end.', lText)),
      'InsertMethod goes before the main block, past comments and strings that look like code', lText);
    Report(X.Compile, 'and the script compiles');
    lBefore := X.Script.Count;
    X.MethodList.InsertMethod('procedure Added;'#13#10'begin'#13#10'end;');
    Report(X.Script.Count = lBefore, 'a routine the script has is not put in again');
    X.Script.Text := 'procedure Old; begin end; begin'#13#10'end.';
    X.MethodList.InsertMethod('procedure Added;'#13#10'begin'#13#10'end;');
    Report(X.Compile, 'InsertMethod splits a line with code before the main begin', X.Script.Text);

    { the extension hears of a bound component's free, whoever owns either }
    X.Script.Text := cWithRoutine;
    Report(X.Compile, 'recompiled');
    X.ProcName[B, 'OnClick'] := 'BtnClick';
    Report(X.MethodList.MethodCount >= 1, 'bound again');
    FreeAndNil(B);
    Report(X.MethodList.MethodCount = 0, 'a freed component loses its bindings');
    Report(X.Execute, 'and the next run fills nothing freed');
  finally
    B.Free;
    X.Free;
    Ev.Free;
  end;
end;

procedure DisassemblyChecks;
var
  C: TPSPascalCompiler;
  D: TbtAnsiString;
  lText: string;
begin
  Report(not IFPS3DataToText('not a script', lText), 'IFPS3DataToText of junk is False, nothing escapes');
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := PlainUses;
    C.Compile('var s: string; begin s := ''abc''; end.');
    C.GetOutput(D);
    Report(IFPS3DataToText(D, lText) and (Pos('abc', lText) > 0), 'IFPS3DataToText of a script shows its string');
  finally
    C.Free;
  end;
end;

begin
  WriteLn('host: CompilerVersion ', {$IFDEF CONDITIONALEXPRESSIONS}CompilerVersion:0:1{$ELSE}0{$ENDIF},
    ', ptr=', SizeOf(Pointer) * 8, ' bit, SizeOf(TbtChar)=', SizeOf(TbtChar),
    {$IFDEF PS_USECLASSICINVOKE}', classic'{$ELSE}', rtti-or-classic by compiler'{$ENDIF});
  { never shown: their windows exist only as far as the checks need a handle }
  HostFormObj := TProbeForm.CreateNew(nil);
  HostEditObj := TProbeEdit.Create(nil);
  HostEditObj.Parent := HostFormObj;
  HostStringsObj := TProbeStrings.Create;
  HostDataSetObj := TProbeDataSet.Create(nil);
  HostBigObj := TBigStream.Create;
  try
    RegistrationAll;
    WidthStringsChars;
    WidthStringsPChar;
    WidthKeyPress;
    WidthTextBuf;
    WidthParser;
    WidthDB;
    GroupClasses;
    GroupClassesNoStreams;
    GroupControls;
    GroupDB;
    GroupDll;
    PreProcessPlaces;
    PreProcessDirectives;
    PreProcessText;
    DebugChecks;
    ComponentChecks;
    PreProcessorPath;
    ExtensionChecks;
    DisassemblyChecks;
  except
    on E: Exception do
      Report(False, 'unhandled', E.ClassName + ': ' + E.Message);
  end;
  HostBigObj.Free;
  HostDataSetObj.Free;
  HostStringsObj.Free;
  HostEditObj.Free;
  HostFormObj.Free;
  WriteLn;
  WriteLn('Passed: ', Passes, '  Failed: ', Fails);
  if Fails > 0 then
    Halt(1);
end.
