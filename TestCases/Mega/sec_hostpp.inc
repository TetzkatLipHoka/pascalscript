{ uPSPreProcessor: every directive, nesting, the errors with their place, the way back to the file a position came
  from, the parser's tokens.  A test reports the preprocessed text with its blanks collapsed, or #E:<message>. }

var
  HP_Names, HP_Texts: array[0..15] of string;
  HP_Count: Integer = 0;
  HP_Log: string = '';
  HP_LogNeed: Boolean = False;
  HP_LogDir: Boolean = False;
  HP_Swallow: Integer = 0; { 1: OnProcessDirective says stop, 2: OnProcessUnknowDirective says stop }
  HP_Rename: Boolean = False;
  HP_Main: string = '';
  HP_Defs: string = '';
  HP_MaxLevel: Integer = -1;

function HP_Q(const s: string): string;
var
  i: Integer;
begin
  Result := '';
  for i := 1 to Length(s) do
    if s[i] = '|' then
      Result := Result + #13#10
    else
      Result := Result + s[i];
end;

{ blanks collapsed, a line break as | }
function HP_Show(const s: TbtString): string;
var
  i: Integer;
  c: Char;
begin
  Result := '';
  for i := 1 to Length(s) do
  begin
    c := Char(Ord(s[i]));
    if c = #13 then
      Result := Result + '|'
    else if c = #10 then
    begin
      if (i = 1) or (s[i - 1] <> #13) then
        Result := Result + '|';
    end
    else if c <> ' ' then
      Result := Result + c
    else if (Result <> '') and (Result[Length(Result)] <> ' ') then
      Result := Result + ' ';
  end;
  if (Result <> '') and (Result[Length(Result)] = ' ') then
    SetLength(Result, Length(Result) - 1);
end;

procedure HP_Reset;
begin
  HP_Count := 0;
  HP_Log := '';
  HP_LogNeed := False;
  HP_LogDir := False;
  HP_Swallow := 0;
  HP_Rename := False;
  HP_Defs := '';
  HP_MaxLevel := -1;
end;

procedure HP_Inc(const Name, Text: string);
begin
  HP_Names[HP_Count] := Name;
  HP_Texts[HP_Count] := HP_Q(Text);
  Inc(HP_Count);
end;

function HP_Need(Sender: TPSPreProcessor; const CallingFileName: TbtString; var FileName, Output: TbtString): Boolean;
var
  i: Integer;
begin
  Result := False;
  if HP_LogNeed then
    HP_Log := HP_Log + '[' + string(CallingFileName) + '>' + string(FileName) + ']';
  for i := 0 to HP_Count - 1 do
    if HP_Names[i] = string(FileName) then
    begin
      Output := TbtString(HP_Texts[i]);
      if HP_Rename then
        FileName := TbtString('C:\x\' + string(FileName));
      Result := True;
      Exit;
    end;
end;

procedure HP_Dir(Sender: TPSPreProcessor; Parser: TPSPascalPreProcessorParser; const Active: Boolean;
  const DirectiveName, DirectiveParam: TbtString; var Continue: Boolean);
begin
  if HP_LogDir then
  begin
    HP_Log := HP_Log + '[' + string(DirectiveName) + '=' + string(DirectiveParam) + ',';
    if Active then
      HP_Log := HP_Log + 'on'
    else
      HP_Log := HP_Log + 'off';
    HP_Log := HP_Log + '@' + IntToStr(Parser.Row) + ':' + IntToStr(Parser.Col) + ']';
  end;
  if HP_Swallow = 1 then
    Continue := False;
end;

procedure HP_Unk(Sender: TPSPreProcessor; Parser: TPSPascalPreProcessorParser; const Active: Boolean;
  const DirectiveName, DirectiveParam: TbtString; var Continue: Boolean);
begin
  if HP_LogDir then
  begin
    HP_Log := HP_Log + '{' + string(DirectiveName) + '=' + string(DirectiveParam) + ',';
    if Active then
      HP_Log := HP_Log + 'on'
    else
      HP_Log := HP_Log + 'off';
    HP_Log := HP_Log + '@' + IntToStr(Parser.Row) + ':' + IntToStr(Parser.Col) + '}';
  end;
  if HP_Swallow = 2 then
    Continue := False;
end;

function HP_New: TPSPreProcessor;
begin
  Result := TPSPreProcessor.Create;
  Result.OnNeedFile := HP_Need;
  Result.MainFileName := 'main';
  Result.MainFile := TbtString(HP_Main);
  if HP_MaxLevel >= 0 then
    Result.MaxLevel := HP_MaxLevel;
  if HP_Defs <> '' then
    Result.Defines.Text := HP_Defs;
  if HP_LogDir or (HP_Swallow <> 0) then
  begin
    Result.OnProcessDirective := HP_Dir;
    Result.OnProcessUnknowDirective := HP_Unk;
  end;
end;

procedure HP_RunMain;
var
  Pr: TPSPreProcessor;
  Dest: TbtString;
begin
  Pr := HP_New;
  try
    try
      Pr.PreProcess('main', Dest);
      RN(HP_Show(Dest));
      { a directive or a skipped text is blanked: without includes the text keeps its length }
      if (HP_Count = 0) and (Length(Dest) <> Length(HP_Main)) then
        RN('#LEN:' + IntToStr(Length(Dest)) + '/' + IntToStr(Length(HP_Main)));
    except
      on E: EPSPreProcessor do
        RN('#E:' + E.Message);
    end;
    if HP_Log <> '' then
      RN(HP_Log);
  finally
    Pr.Free;
  end;
end;

procedure PPT(const Name, Main, Want: string);
begin
  HP_Main := HP_Q(Main);
  HP_Log := '';
  P(Name, HP_RunMain, Want);
end;

{ the same with the state of the helpers cleared before }
procedure PPC(const Name, Main, Want: string);
begin
  HP_Reset;
  PPT(Name, Main, Want);
end;

{ a condition over two symbols: for (A,B) = FF FT TF TT what the text gives, T or F }
procedure HP_TruthRun;
var
  a, b: Integer;
  Pr: TPSPreProcessor;
  Dest: TbtString;
  s: string;
begin
  s := '';
  for a := 0 to 1 do
    for b := 0 to 1 do
    begin
      Pr := TPSPreProcessor.Create;
      try
        Pr.MainFileName := 'main';
        Pr.MainFile := TbtString(HP_Main);
        if a = 1 then
          Pr.Defines.Add('A');
        if b = 1 then
          Pr.Defines.Add('B');
        try
          Pr.PreProcess('main', Dest);
          if Pos('yes', string(Dest)) > 0 then
            s := s + 'T'
          else
            s := s + 'F';
        except
          on E: EPSPreProcessor do
            s := s + 'E';
        end;
      finally
        Pr.Free;
      end;
    end;
  RN(s);
end;

procedure HP_Truth(const Name, Cond, Want: string);
begin
  HP_Main := '{$IF ' + Cond + '}yes{$ENDIF}';
  P(Name, HP_TruthRun, Want);
end;

{ ---- the parser ---- }

type
  THP_Lines = class
  public
    procedure NewLine(Sender: TPSPascalPreProcessorParser; Row, Col, Pos: Cardinal);
  end;

procedure THP_Lines.NewLine(Sender: TPSPascalPreProcessorParser; Row, Col, Pos: Cardinal);
begin
  HP_Log := HP_Log + '<' + IntToStr(Row) + ':' + IntToStr(Col) + ':' + IntToStr(Pos) + '>';
end;

procedure HP_TokensRun;
var
  Pr: TPSPascalPreProcessorParser;
  Lines: THP_Lines;
  s, k: string;
  n: Integer;
begin
  HP_Log := '';
  Pr := TPSPascalPreProcessorParser.Create;
  Lines := THP_Lines.Create;
  try
    Pr.OnNewLine := Lines.NewLine;
    Pr.SetText(TbtString(HP_Main));
    n := 0;
    s := '';
    while (Pr.TokenId <> ptEOF) and (n < 100) do
    begin
      case Pr.TokenId of
        ptDefine: k := 'D';
      else
        k := 'O';
      end;
      s := s + k + IntToStr(Pr.Row) + ':' + IntToStr(Pr.Col) + ':' + IntToStr(Pr.Pos) + '(' + HP_Show(Pr.Token) + ')';
      Pr.Next;
      Inc(n);
    end;
    RN(s + 'EOF' + IntToStr(Pr.Row) + ':' + IntToStr(Pr.Col) + ':' + IntToStr(Pr.Pos) + HP_Log);
  finally
    Lines.Free;
    Pr.Free;
  end;
end;

procedure PTK(const Name, Text, Want: string);
begin
  HP_Main := Text;
  P(Name, HP_TokensRun, Want);
end;

procedure HP_DefineStates;
var
  L: TPSDefineStates;
  d: TPSDefineState;
begin
  L := TPSDefineStates.Create;
  try
    RI(L.Count);
    RB(L.DoWrite);
    RB(L.DoPrevWrite);
    d := L.Add;
    d.DoWrite := False;
    RB(L.DoWrite);
    RB(L.DoPrevWrite);
    d := L.Add;
    d.DoWrite := True;
    d.InElse := True;
    RB(L.DoWrite);
    RB(L.DoPrevWrite);
    RB(L[1].InElse);
    RB(L[0].InElse);
    RB(L[0] <> d);
    L.Delete(1);
    RI(L.Count);
    L.Add;
    L.Clear;
    RI(L.Count);
    L.Add;
    L.Add; { left for the destructor }
  finally
    L.Free;
  end;
end;

{ ---- the way back to the file ---- }

function HP_Uses(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := Name = 'SYSTEM';
end;

{ compiles the preprocessed text and reports the first message as file:row:col:pos }
procedure HP_PlaceRun;
var
  Pr: TPSPreProcessor;
  C: TPSPascalCompiler;
  Dest: TbtString;
  m: TPSPascalCompilerMessage;
begin
  Pr := HP_New;
  C := TPSPascalCompiler.Create;
  try
    Pr.PreProcess('main', Dest);
    C.OnUses := HP_Uses;
    if C.Compile(Dest) then
    begin
      RN('compiled');
      Exit;
    end;
    Pr.AdjustMessages(C);
    m := C.Msg[0];
    RN(string(m.ModuleName) + ':' + IntToStr(m.Row) + ':' + IntToStr(m.Col) + ':' + IntToStr(m.Pos));
  finally
    C.Free;
    Pr.Free;
  end;
end;

procedure PLC(const Name, Main, Want: string);
begin
  HP_Main := HP_Q(Main);
  P(Name, HP_PlaceRun, Want);
end;

{ every position of the preprocessed text, as GetLineInfo places it }
procedure HP_MapRun;
var
  Pr: TPSPreProcessor;
  Dest: TbtString;
  i: Integer;
  Res: TPSLineInfoResults;
  s: string;
begin
  Pr := HP_New;
  try
    Pr.PreProcess('main', Dest);
    s := HP_Show(Dest) + '/' + IntToStr(Length(Dest)) + ':';
    for i := 0 to Length(Dest) do
      if Pr.CurrentLineInfo.GetLineInfo('', i, Res) then
        s := s + ' ' + IntToStr(i) + '=' + string(Res.Name) + ':' + IntToStr(Res.Row) + ':' + IntToStr(Res.Col) + ':' + IntToStr(Res.Pos)
      else
        s := s + ' ' + IntToStr(i) + '=-';
    RN(s);
  finally
    Pr.Free;
  end;
end;

procedure PMP(const Name, Main, Want: string);
begin
  HP_Main := HP_Q(Main);
  P(Name, HP_MapRun, Want);
end;

procedure HP_LineInfoList;
var
  Pr: TPSPreProcessor;
  Dest: TbtString;
  i, j: Integer;
  it: TPSLineInfo;
  Res: TPSLineInfoResults;
begin
  HP_Reset;
  HP_Inc('a.inc', 'x|y');
  HP_Main := HP_Q('p|{$I a.inc}|q');
  Pr := HP_New;
  try
    Pr.PreProcess('main', Dest, 'unit1');
    RI(Pr.CurrentLineInfo.Count);
    RI(Pr.CurrentLineInfo.Current);
    for i := 0 to Pr.CurrentLineInfo.Count - 1 do
    begin
      it := Pr.CurrentLineInfo[i];
      RN(string(it.FileName) + '/' + string(it.ModuleName));
      RI(it.StartPos);
      RI(it.EndPos);
      RI(it.LineOffsetCount);
      for j := 0 to it.LineOffsetCount - 1 do
        RI(it.LineOffset[j]);
    end;
    { its module's name in any case; another module's, or a position past all, is not found }
    RB(Pr.CurrentLineInfo.GetLineInfo('UNIT1', 0, Res));
    RB(Pr.CurrentLineInfo.GetLineInfo('unit1', 0, Res));
    RB(Pr.CurrentLineInfo.GetLineInfo('', 0, Res));
    RB(Pr.CurrentLineInfo.GetLineInfo('unit1', 100000, Res));
    Pr.CurrentLineInfo.Clear;
    RI(Pr.CurrentLineInfo.Count);
    RB(Pr.CurrentLineInfo.GetLineInfo('unit1', 0, Res));
  finally
    Pr.Free;
  end;
end;

procedure HP_ClearKeeps;
var
  Pr: TPSPreProcessor;
  Dest: TbtString;
begin
  { Clear empties the defines, the conditions, the line information and the text }
  HP_Reset;
  HP_Main := '{$DEFINE X}{$IFDEF X}a{$ENDIF}';
  Pr := HP_New;
  try
    Pr.Defines.Add('Y');
    Pr.PreProcess('main', Dest);
    RN(HP_Show(Dest));
    Pr.Clear;
    RI(Pr.Defines.Count);
    RI(Pr.CurrentLineInfo.Count);
    RS(string(Pr.MainFile));
    RN(string(Pr.MainFileName));
    Pr.MainFile := '{$IFDEF X}a{$ELSE}b{$ENDIF}{$IFDEF Y}c{$ELSE}d{$ENDIF}';
    Pr.PreProcess('main', Dest);
    RN(HP_Show(Dest));
  finally
    Pr.Free;
  end;
end;

procedure HP_Props;
var
  Pr: TPSPreProcessor;
  C: TPSPascalCompiler;
begin
  Pr := TPSPreProcessor.Create;
  C := TPSPascalCompiler.Create;
  try
    RI(Pr.MaxLevel);
    Pr.MaxLevel := 3;
    RI(Pr.MaxLevel);
    RB(Pr.ID = nil);
    Pr.ID := Pr;
    RB(Pr.ID = Pointer(Pr));
    RB(Pr.Compiler = nil);
    Pr.Compiler := C;
    RB(Pr.Compiler = C);
    RB(Assigned(Pr.OnNeedFile));
    Pr.OnNeedFile := HP_Need;
    RB(Assigned(Pr.OnNeedFile));
    RB(Assigned(Pr.OnProcessDirective));
    RB(Assigned(Pr.OnProcessUnknowDirective));
  finally
    C.Free;
    Pr.Free;
  end;
end;

procedure HP_SecondRun;
var
  Pr: TPSPreProcessor;
  Dest: TbtString;
begin
  { what a text defines is gone at the next run }
  HP_Reset;
  HP_Main := '{$DEFINE X}a';
  Pr := HP_New;
  try
    Pr.PreProcess('main', Dest);
    Pr.MainFile := '{$IFDEF X}defined{$ELSE}gone{$ENDIF}';
    Pr.PreProcess('main', Dest);
    RN(HP_Show(Dest));
  finally
    Pr.Free;
  end;
end;

procedure HP_NoMainText;
var
  Pr: TPSPreProcessor;
  Dest: TbtString;
begin
  { a name that is not the main file with no finder: the text comes from nowhere }
  Pr := TPSPreProcessor.Create;
  try
    Pr.MainFileName := 'main';
    Pr.MainFile := 'x';
    try
      Pr.PreProcess('other', Dest);
      RN('ran');
    except
      on E: EPSPreProcessor do
        RN(E.Message);
    end;
  finally
    Pr.Free;
  end;
end;

procedure HP_MainThroughFinder;
var
  Pr: TPSPreProcessor;
  Dest: TbtString;
begin
  { a main file by another name is the finder's to supply, at the top level too }
  HP_Reset;
  HP_Inc('other', 'from finder');
  HP_Main := 'ignored';
  Pr := HP_New;
  try
    Pr.PreProcess('other', Dest);
    RN(HP_Show(Dest));
    RN(string(Pr.CurrentLineInfo[0].FileName));
  finally
    Pr.Free;
  end;
end;

procedure HP_DefinesCopy;
var
  Pr: TPSPreProcessor;
  L: TStringList;
  Dest: TbtString;
begin
  Pr := TPSPreProcessor.Create;
  L := TStringList.Create;
  try
    L.Add('FROMLIST');
    Pr.Defines := L;
    Pr.Defines := Pr.Defines; { to itself }
    RI(Pr.Defines.Count);
    L.Clear;
    Pr.MainFileName := 'm';
    Pr.MainFile := '{$IFDEF fromlist}yes{$ENDIF}';
    Pr.PreProcess('m', Dest);
    RN(HP_Show(Dest));
  finally
    L.Free;
    Pr.Free;
  end;
end;

procedure HP_AdjustUnplaced;
var
  Pr: TPSPreProcessor;
  C: TPSPascalCompiler;
  Dest: TbtString;
  m: TPSPascalCompilerMessage;
begin
  { a message of a module the preprocessor did not see stays as it was; a placed one is left alone }
  Pr := TPSPreProcessor.Create;
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := HP_Uses;
    C.Compile('begin nope; end.');
    m := C.Msg[0];
    Pr.AdjustMessage(m); { nothing preprocessed: no line information at all }
    RB(m.Placed);
    RI(m.Row);
    RI(m.Col);
    Pr.MainFileName := 'm';
    Pr.MainFile := 'begin nope; end.';
    Pr.PreProcess('m', Dest);
    Pr.AdjustMessage(m);
    RB(m.Placed);
    RN(string(m.ModuleName));
    m.SetCustomPos(1, 77, 88);
    Pr.AdjustMessage(m);
    RI(m.Row);
    RI(m.Col);
  finally
    C.Free;
    Pr.Free;
  end;
end;

procedure HP_LongLines;
var
  Pr: TPSPreProcessor;
  Dest: TbtString;
  s: string;
  i: Integer;
  same: Boolean;
begin
  { 4 KB of text ending at every kind of token: the block ends right behind the text, under -dirty held to it }
  s := '';
  for i := 1 to 4000 do
    s := s + Chr(Ord('a') + i mod 26);
  same := True;
  Pr := TPSPreProcessor.Create;
  try
    Pr.MainFileName := 'm';
    for i := 0 to 5 do
    begin
      case i of
        0: Pr.MainFile := TbtString(s);
        1: Pr.MainFile := TbtString(s + '/');
        2: Pr.MainFile := TbtString(s + '(');
        3: Pr.MainFile := TbtString(s + #13);
        4: Pr.MainFile := TbtString(s + '//');
        5: Pr.MainFile := TbtString(s + #13#10);
      end;
      Pr.PreProcess('m', Dest);
      if Dest <> Pr.MainFile then
        same := False;
    end;
    RB(same);
  finally
    Pr.Free;
  end;
end;

procedure HP_EndsAtEveryPlace;
var
  Pr: TPSPreProcessor;
  Dest: TbtString;
  Full, Cut: string;
  i, Bad: Integer;
begin
  { every prefix of a text with all token kinds: a clean text or a clean refusal, never a read past the end }
  Full := 'a{$DEFINE X}''s''''t''(*c*)(*$IFDEF X*)b(*$ENDIF*){c}//d'#13#10'{$IFDEF X}e{$ELSE}f{$ENDIF}'#10'{$IF DEFINED(X) AND DEFINED(Y)}g{$ENDIF}';
  Bad := 0;
  Pr := TPSPreProcessor.Create;
  try
    Pr.MainFileName := 'm';
    for i := 0 to Length(Full) do
    begin
      Cut := Copy(Full, 1, i);
      Pr.MainFile := TbtString(Cut);
      try
        Pr.PreProcess('m', Dest);
        if Length(Dest) <> i then
          Inc(Bad);
      except
        on E: EPSPreProcessor do ;
      end;
    end;
    RI(Bad);
  finally
    Pr.Free;
  end;
end;

procedure HP_NoLeak;
var
  i: Integer;
  a: Int64;
begin
  { the hand-written tests pass -leaks by: a run accepted, a run refused, a parser, the third round must leave nothing }
  HP_Reset;
  HP_Inc('a.inc', 'x{$I b.inc}');
  HP_Inc('b.inc', 'y|z');
  a := 0;
  for i := 1 to 3 do
  begin
    if i = 3 then
      a := HeapBytes;
    HP_Main := 'p{$DEFINE X}{$IFDEF X}q{$ENDIF}{$I a.inc}';
    HP_RunMain;
    HP_Main := '{$I a.inc}{$IFDEF X}';
    HP_RunMain;
    HP_Main := '{$I a.inc}{$ENDIF}';
    HP_RunMain;
    HP_Main := '{$I none.inc}';
    HP_RunMain;
    HP_Main := 'begin nope; end.';
    HP_PlaceRun;
    HP_Main := '''a{b}(*c*)//d';
    HP_TokensRun;
    HP_DefineStates;
    HP_LineInfoList;
    HP_Main := '';
    GOut := '';
    HP_Log := '';
  end;
  RI(HeapBytes - a);
  HP_Reset;
end;

procedure HP_Tables;
var
  i: Integer;
  ver: string;
const
  Dummies: array[0..10] of string = ('UNSAFE_TYPE', 'UNSAFE_CODE', 'UNSAFE_CAST', 'SYMBOL_PLATFORM', 'GARBAGE', 'WARN',
    'RANGECHECKS', 'WEAKPACKAGEUNIT', 'EXTERNALSYM', 'NODEFINE', 'APPTYPE');
begin
  HP_Reset;
  { DEFINE, UNDEF, IFDEF, IFNDEF, ELSE, ENDIF }
  PPT('define: IFDEF on', '{$DEFINE X}{$IFDEF X}yes{$ENDIF}', 'yes');
  PPT('define: IFDEF off', '{$IFDEF X}no{$ENDIF}yes', 'yes');
  PPT('define: IFNDEF on', '{$IFNDEF X}yes{$ENDIF}', 'yes');
  PPT('define: IFNDEF off', '{$DEFINE X}{$IFNDEF X}no{$ENDIF}yes', 'yes');
  PPT('define: ELSE of IFDEF, not defined', '{$IFDEF X}a{$ELSE}b{$ENDIF}', 'b');
  PPT('define: ELSE of IFDEF, defined', '{$DEFINE X}{$IFDEF X}a{$ELSE}b{$ENDIF}', 'a');
  PPT('define: ELSE of IFNDEF, not defined', '{$IFNDEF X}a{$ELSE}b{$ENDIF}', 'a');
  PPT('define: ELSE of IFNDEF, defined', '{$DEFINE X}{$IFNDEF X}a{$ELSE}b{$ENDIF}', 'b');
  PPT('define: UNDEF', '{$DEFINE X}{$UNDEF X}{$IFDEF X}a{$ELSE}b{$ENDIF}', 'b');
  PPT('define: UNDEF of nothing', '{$UNDEF X}ok', 'ok');
  PPT('define: names in any case', '{$define x}{$ifdef X}a{$endif}{$undef X}{$IFNDEF x}b{$else}c{$ENDIF}', 'a b');
  PPT('define: IFEND closes', '{$IFDEF X}a{$IFEND}b', 'b');
  PPT('define: text after ENDIF is ignored', '{$IFDEF X}a{$ENDIF X}b', 'b');
  PPT('define: parenthesis form', '(*$DEFINE X*)(*$IFDEF X*)a(*$ELSE*)b(*$ENDIF*)', 'a');
  PPT('define: forms mixed', '(*$DEFINE X*){$IFDEF X}a(*$ELSE*)b{$ENDIF}', 'a');
  PPT('define: blanks around the operand', '{$DEFINE   X  }{$IFDEF  X }a{$ENDIF }', 'a');
  PPT('define: line break as the blank', '{$DEFINE'#13#10'X'#13#10'}{$IFDEF X}a{$ENDIF}', 'a');
  PPT('define: empty text', '', '');
  PPT('define: only a directive', '{$DEFINE X}', '');
  PPT('define: text kept', 'begin|  x;|end.|', 'begin| x;|end.|');
  PPT('define: skipped lines blanked', 'a|{$IFDEF X}|b|c|{$ENDIF}|d', 'a| |d');
  { nesting: every way a level is on or off }
  PPT('nest: on in on', '{$DEFINE A}{$DEFINE B}{$IFDEF A}1{$IFDEF B}2{$ENDIF}3{$ENDIF}', '1 2 3');
  PPT('nest: off in on', '{$DEFINE A}{$IFDEF A}1{$IFDEF B}2{$ENDIF}3{$ENDIF}', '1 3');
  PPT('nest: on in off', '{$DEFINE B}{$IFDEF A}1{$IFDEF B}2{$ENDIF}3{$ENDIF}4', '4');
  PPT('nest: ELSE in off stays off', '{$IFDEF A}1{$IFDEF B}2{$ELSE}3{$ENDIF}4{$ELSE}5{$ENDIF}', '5');
  PPT('nest: IFNDEF in off stays off', '{$IFDEF A}{$IFNDEF B}1{$ENDIF}{$ENDIF}2', '2');
  PPT('nest: ELSE of the outer holds the inner', '{$IFDEF A}1{$ELSE}2{$IFDEF B}3{$ELSE}4{$ENDIF}5{$ENDIF}', '2 4 5');
  PPT('nest: three deep', '{$DEFINE A}{$DEFINE B}{$IFDEF A}{$IFDEF B}{$IFDEF C}x{$ELSE}y{$ENDIF}{$ELSE}z{$ENDIF}{$ELSE}w{$ENDIF}', 'y');
  PPT('nest: DEFINE in off does nothing', '{$IFDEF A}{$DEFINE B}{$ENDIF}{$IFDEF B}x{$ELSE}y{$ENDIF}', 'y');
  PPT('nest: UNDEF in off does nothing', '{$DEFINE B}{$IFDEF A}{$UNDEF B}{$ENDIF}{$IFDEF B}x{$ELSE}y{$ENDIF}', 'x');
  PPT('nest: DEFINE in ELSE counts', '{$IFDEF A}{$ELSE}{$DEFINE B}{$ENDIF}{$IFDEF B}x{$ENDIF}', 'x');
  PPT('nest: an include in off is not read', '{$IFDEF A}{$I missing.inc}{$ENDIF}x', 'x');
  { what is no directive }
  PPT('text: in a string', '''{$DEFINE X}''{$IFDEF X}no{$ENDIF}', '''{$DEFINE X}''');
  PPT('text: in a brace comment', '{ {$DEFINE X}{$IFDEF X}no{$ENDIF}yes', '{ {$DEFINE X} yes');
  PPT('text: in a paren comment', '(* {$DEFINE X} *){$IFDEF X}no{$ENDIF}yes', '(* {$DEFINE X} *) yes');
  PPT('text: in a line comment', '// {$DEFINE X}|{$IFDEF X}no{$ENDIF}yes', '// {$DEFINE X}| yes');
  PPT('text: a dollar not first', '{ $DEFINE X}{$IFDEF X}no{$ENDIF}yes', '{ $DEFINE X} yes');
  PPT('text: string with a doubled quote', '''a''''{$DEFINE X}''{$IFDEF X}no{$ENDIF}', '''a''''{$DEFINE X}''');
  PPT('text: string ends at its line', '''a|{$DEFINE X}{$IFDEF X}yes{$ENDIF}', '''a| yes');
  PPT('text: comment closes at the first brace', '{a{b}c}', '{a{b}c}');
  PPT('text: paren not a comment', '(x)(*y*)z', '(x)(*y*)z');
  PPT('text: slash not a comment', 'a/b//c|d', 'a/b//c|d');
  { the errors, with their place }
  PPT('error: ENDIF without IFDEF', 'x|  {$ENDIF}', '#E:No IFDEF for ENDIF in ''main'' at 2:3');
  PPT('error: IFEND without IFDEF', '{$IFEND}', '#E:No IFDEF for ENDIF in ''main'' at 1:1');
  PPT('error: ELSE without IFDEF', ' {$ELSE}', '#E:No IFDEF for ELSE in ''main'' at 1:2');
  PPT('error: ELSE twice', '{$IFDEF X}|{$ELSE}|{$ELSE}|{$ENDIF}', '#E:Can''t use ELSE twice in ''main'' at 3:1');
  PPT('error: ELSE with an operand', '{$IFDEF X}{$ELSE Y}{$ENDIF}', '#E:Too many parameters in ''main'' at 1:11');
  PPT('error: not closed', '{$IFDEF X}', '#E:Define not closed');
  PPT('error: not closed, nested', '{$IFDEF X}{$IFDEF Y}{$ENDIF}', '#E:Define not closed');
  PPT('error: unknown', 'a|{$FOO}', '#E:Unknown compiler directives in ''main'' at 2:1');
  PPT('error: unknown with an operand', '{$FOO BAR}', '#E:Unknown compiler directives in ''main'' at 1:1');
  PPT('error: unknown in a skipped block passes', '{$IFDEF X}{$FOO}{$ENDIF}ok', 'ok');
  PPT('error: unreadable IF in a skipped block passes', '{$IFDEF X}{$IF FOO BAR}{$ENDIF}{$ENDIF}ok', 'ok');
  PPT('error: unknown, paren form', '(*$FOO*)', '#E:Unknown compiler directives in ''main'' at 1:1');
  PPT('error: nothing after the dollar', '{$}', '#E:Unknown compiler directives in ''main'' at 1:1');
  PPT('error: DEFINE without a symbol', '{$DEFINE}', '#E:Missing parameter in ''main'' at 1:1');
  PPT('error: DEFINE of two', '{$DEFINE A B}', '#E:Too many parameters in ''main'' at 1:1');
  PPT('error: UNDEF without a symbol', '{$UNDEF}', '#E:Missing parameter in ''main'' at 1:1');
  PPT('error: UNDEF of two', '{$UNDEF A B}', '#E:Too many parameters in ''main'' at 1:1');
  PPT('error: IFDEF without a symbol', '{$IFDEF}', '#E:Missing parameter in ''main'' at 1:1');
  PPT('error: IFDEF of two', '{$IFDEF A B}', '#E:Too many parameters in ''main'' at 1:1');
  PPT('error: IFNDEF without a symbol', '{$IFNDEF}', '#E:Missing parameter in ''main'' at 1:1');
  PPT('error: IFNDEF of two', '{$IFNDEF A B}', '#E:Too many parameters in ''main'' at 1:1');
  PPT('error: I without a file', '{$I}', '#E:Missing parameter in ''main'' at 1:1');
  PPT('error: INCLUDE without a file', '{$INCLUDE }', '#E:Missing parameter in ''main'' at 1:1');
  PPT('error: DEFINE of two in off passes', '{$IFDEF X}{$DEFINE A B}{$ENDIF}ok', 'ok');
  PPT('error: directive the text ends in', 'a{$IFDEF X', '#E:Unexpected end of file inside a comment, string or directive in ''main'' at 1:2');
  PPT('error: paren directive the text ends in', '(*$IFDEF X*', '#E:Unexpected end of file inside a comment, string or directive in ''main'' at 1:1');
  PPT('error: directive the text ends in, line 2', 'a|b{$', '#E:Unexpected end of file inside a comment, string or directive in ''main'' at 2:2');
  PPT('error: string the text ends in passes', 'a''b', 'a''b');
  PPT('error: comment the text ends in passes', 'a{b', 'a{b');
  PPT('error: paren comment the text ends in passes', 'a(*b', 'a(*b');
  { IF: DEFINED and the operators }
  PPT('if: DEFINED alone', '{$DEFINE X}{$IF DEFINED(X)}yes{$ENDIF}', 'yes');
  PPT('if: DEFINED with a blank before the parenthesis', '{$DEFINE X}{$IF DEFINED (X)}yes{$ENDIF}', 'yes');
  PPT('if: nothing', '{$IF}', '#E:Too less parameters in ''main'' at 1:1');
  PPT('if: in lower case', '{$DEFINE X}{$DEFINE Y}{$if defined(x) and defined(y)}yes{$ifend}', 'yes');
  HP_Truth('if: A AND B', 'DEFINED(A) AND DEFINED(B)', 'FFFT');
  HP_Truth('if: A OR B', 'DEFINED(A) OR DEFINED(B)', 'FTTT');
  HP_Truth('if: NOT A', 'NOT DEFINED(A)', 'TTFF');
  HP_Truth('if: NOT B', 'NOT DEFINED(B)', 'TFTF');
  HP_Truth('if: A AND NOT B', 'DEFINED(A) AND NOT DEFINED(B)', 'FFTF');
  HP_Truth('if: A OR NOT B', 'DEFINED(A) OR NOT DEFINED(B)', 'TFTT');
  HP_Truth('if: NOT A AND B', 'NOT DEFINED(A) AND DEFINED(B)', 'FTFF');
  HP_Truth('if: NOT A OR B', 'NOT DEFINED(A) OR DEFINED(B)', 'TTFT');
  HP_Truth('if: NOT A AND NOT B', 'NOT DEFINED(A) AND NOT DEFINED(B)', 'TFFF');
  HP_Truth('if: NOT A OR NOT B', 'NOT DEFINED(A) OR NOT DEFINED(B)', 'TTTF');
  HP_Truth('if: three terms, in order', 'DEFINED(A) AND DEFINED(B) OR DEFINED(B)', 'FTFT');
  HP_Truth('if: blanks inside the parentheses', 'DEFINED( A ) AND DEFINED( B )', 'FFFT');
  HP_Truth('if: blanks doubled', 'DEFINED(A)  AND  DEFINED(B)', 'FFFT');
  HP_Truth('if: names that hold an operator', 'DEFINED(A) AND NOT DEFINED(FOR)', 'FFTT');
  PPT('if: in off stays off, AND', '{$DEFINE A}{$DEFINE B}{$IFDEF N}{$IF DEFINED(A) AND DEFINED(B)}x{$ENDIF}{$ENDIF}y', 'y');
  PPT('if: in off stays off, OR', '{$DEFINE A}{$DEFINE B}{$IFDEF N}{$IF DEFINED(A) OR DEFINED(B)}x{$ENDIF}{$ENDIF}y', 'y');
  PPT('if: ELSE', '{$DEFINE A}{$IF DEFINED(N) AND DEFINED(A)}x{$ELSE}y{$ENDIF}', 'y');
  PPT('if: DEFINED without its parenthesis closed', '{$IF DEFINED(A AND B}', '#E:Invalid parameters in ''main'' at 1:1');
  PPT('if: rubbish behind a term', '{$IF DEFINED(A) XYZ}', '#E:Invalid parameters in ''main'' at 1:1');
  PPT('if: unknown expression', '{$IF FOO BAR}', '#E:Unknown compiler directives in ''main'' at 1:1');
  { Delphi's precedence: NOT, then AND, then OR and XOR, then a comparison }
  HP_Truth('if: parentheses', '(DEFINED(A)) AND (DEFINED(B))', 'FFFT');
  HP_Truth('if: parentheses change the order', 'DEFINED(A) AND (DEFINED(B) OR NOT DEFINED(B))', 'FFTT');
  HP_Truth('if: AND before OR', 'DEFINED(A) OR DEFINED(B) AND NOT DEFINED(A)', 'FTTT');
  HP_Truth('if: NOT of parentheses', 'NOT (DEFINED(A) OR DEFINED(B))', 'TFFF');
  HP_Truth('if: XOR', 'DEFINED(A) XOR DEFINED(B)', 'FTTF');
  HP_Truth('if: Booleans equal', 'DEFINED(A) = DEFINED(B)', 'TFFT');
  HP_Truth('if: Booleans unequal', 'DEFINED(A) <> DEFINED(B)', 'FTTF');
  PPT('if: True', '{$IF True}yes{$ELSE}no{$ENDIF}', 'yes');
  PPT('if: False', '{$IF False}yes{$ELSE}no{$ENDIF}', 'no');
  PPT('if: numbers compared', '{$IF 2 > 1}a{$ENDIF}{$IF 1.5 >= 1.25}b{$ENDIF}{$IF 1 <> 1}c{$ENDIF}{$IF 2 <= 2}d{$ENDIF}', 'a b d');
  PPT('if: a number is no condition', '{$IF 1}yes{$ENDIF}', '#E:Invalid parameters in ''main'' at 1:1');
  PPT('if: a Boolean against a number', '{$IF True = 1}yes{$ENDIF}', '#E:Invalid parameters in ''main'' at 1:1');
  PPT('if: a parenthesis not closed', '{$IF (DEFINED(A)}yes{$ENDIF}', '#E:Invalid parameters in ''main'' at 1:1');
  PPT('if: an operator at the end', '{$IF DEFINED(A) AND}yes{$ENDIF}', '#E:Invalid parameters in ''main'' at 1:1');
  { a name it does not know is the host's to answer, as an unknown directive is }
  PPT('if: DECLARED is not known', '{$IF DECLARED(X)}yes{$ENDIF}', '#E:Unknown compiler directives in ''main'' at 1:1');
  PPT('if: an unknown name among known ones', '{$DEFINE A}{$IF DEFINED(A) OR FOO}yes{$ENDIF}', '#E:Unknown compiler directives in ''main'' at 1:12');
  { ELSEIF: the first branch that holds, after IF, IFDEF or IFNDEF }
  PPT('elseif: the first that holds', '{$DEFINE B}{$IF DEFINED(A)}a{$ELSEIF DEFINED(B)}b{$ELSEIF True}c{$ELSE}d{$ENDIF}', 'b');
  PPT('elseif: none holds, ELSE', '{$IF DEFINED(A)}a{$ELSEIF DEFINED(B)}b{$ELSE}d{$ENDIF}', 'd');
  PPT('elseif: IF holds', '{$IF True}a{$ELSEIF True}b{$ELSE}d{$ENDIF}', 'a');
  PPT('elseif: after IFDEF', '{$DEFINE B}{$IFDEF A}a{$ELSEIF DEFINED(B)}b{$ENDIF}', 'b');
  PPT('elseif: after IFNDEF', '{$DEFINE A}{$IFNDEF A}a{$ELSEIF True}b{$ENDIF}', 'b');
  PPT('elseif: in lower case', '{$if false}a{$elseif true}b{$ifend}', 'b');
  PPT('elseif: an IF inside a branch', '{$IF False}a{$ELSEIF True}{$IF True}b{$ELSE}c{$ENDIF}{$ENDIF}', 'b');
  PPT('elseif: not read after a branch taken', '{$IF True}a{$ELSEIF FOO BAR}b{$ENDIF}', 'a');
  PPT('elseif: not read in a skipped block', '{$IFDEF N}{$IF False}a{$ELSEIF FOO}b{$ENDIF}{$ENDIF}c', 'c');
  PPT('elseif: in a skipped block stays off', '{$IFDEF N}{$IF False}a{$ELSEIF True}b{$ELSE}c{$ENDIF}{$ENDIF}d', 'd');
  PPT('error: ELSEIF without IF', '{$ELSEIF True}', '#E:No IFDEF for ELSE in ''main'' at 1:1');
  PPT('error: ELSEIF after ELSE', '{$IF True}{$ELSE}{$ELSEIF True}{$ENDIF}', '#E:Can''t use ELSE twice in ''main'' at 1:18');
  PPT('error: ELSEIF without a condition', '{$IF False}{$ELSEIF}{$ENDIF}', '#E:Too less parameters in ''main'' at 1:12');
  PPT('error: ELSEIF of an unknown name', '{$IF False}{$ELSEIF FOO}{$ENDIF}', '#E:Unknown compiler directives in ''main'' at 1:12');
  {$IFNDEF FPC}
  { COMPILERVERSION: Delphi's order, the constant on the left }
  ver := IntToStr(Trunc(CompilerVersion));
  PPT('compilerversion: >= 1', '{$IF COMPILERVERSION >= 1}yes{$ELSE}no{$ENDIF}', 'yes');
  PPT('compilerversion: <= 9999', '{$IF COMPILERVERSION <= 9999}yes{$ELSE}no{$ENDIF}', 'yes');
  PPT('compilerversion: > 1', '{$IF COMPILERVERSION > 1}yes{$ELSE}no{$ENDIF}', 'yes');
  PPT('compilerversion: < 9999', '{$IF COMPILERVERSION < 9999}yes{$ELSE}no{$ENDIF}', 'yes');
  PPT('compilerversion: = this', '{$IF COMPILERVERSION = ' + ver + '}yes{$ELSE}no{$ENDIF}', 'yes');
  PPT('compilerversion: = another', '{$IF COMPILERVERSION = 1}yes{$ELSE}no{$ENDIF}', 'no');
  PPT('compilerversion: against an unknown name', '{$IF COMPILERVERSION = x}yes{$ELSE}no{$ENDIF}', '#E:Unknown compiler directives in ''main'' at 1:1');
  PPT('compilerversion: a fraction', '{$IF COMPILERVERSION > ' + ver + '.5}yes{$ELSE}no{$ENDIF}', 'no');
  PPT('compilerversion: in an expression', '{$IF (COMPILERVERSION >= 1) AND NOT DEFINED(N)}yes{$ELSE}no{$ENDIF}', 'yes');
  PPT('rtlversion: >= 1', '{$IF RTLVERSION >= 1}yes{$ELSE}no{$ENDIF}', 'yes');
  PPT('compilerversion: no operator', '{$IF COMPILERVERSION 1}yes{$ENDIF}', '#E:Invalid parameters in ''main'' at 1:1');
  PPT('compilerversion: no blanks at all', '{$IF COMPILERVERSION>=1}yes{$ELSE}no{$ENDIF}', 'yes');
  PPT('compilerversion: in off stays off', '{$IFDEF N}{$IF COMPILERVERSION = ' + ver + '}x{$ENDIF}{$ENDIF}y', 'y');
  {$ENDIF}
  { what is blanked for compatibility }
  for i := Low(Dummies) to High(Dummies) do
    PPT('dummy: ' + Dummies[i], 'a{$' + Dummies[i] + ' ON}b', 'a b');
  { what the engine defines by itself }
  {$IFDEF MSWINDOWS}
  PPT('predefined: MSWINDOWS', '{$IFDEF MSWINDOWS}yes{$ELSE}no{$ENDIF}', 'yes');
  {$IFDEF WIN64}
  PPT('predefined: WIN64, not WIN32', '{$IFDEF WIN64}64{$ENDIF}{$IFDEF WIN32}32{$ENDIF}', '64');
  {$ELSE}
  PPT('predefined: WIN32, not WIN64', '{$IFDEF WIN64}64{$ENDIF}{$IFDEF WIN32}32{$ENDIF}', '32');
  {$ENDIF}
  PPT('predefined: VER', '{$IFDEF VER' + IntToStr(PSCurrentBuildNo) + '}yes{$ELSE}no{$ENDIF}', 'yes');
  {$ENDIF}
  { the host's defines }
  HP_Defs := 'HOSTA'#13#10'hostb';
  PPT('defines: from the host', '{$IFDEF HOSTA}a{$ENDIF}{$IFDEF HOSTB}b{$ENDIF}{$IFDEF HOSTC}c{$ENDIF}', 'a b');
  PPT('defines: UNDEF of the host''s', '{$UNDEF HOSTA}{$IFDEF HOSTA}a{$ELSE}b{$ENDIF}', 'b');
  HP_Defs := '';
  P('defines: Defines takes a copy, to itself too', HP_DefinesCopy, '1,yes');
  P('run: the next run starts anew', HP_SecondRun, 'gone');
  P('run: Clear', HP_ClearKeeps, 'a,0,0,,main,b d');
  P('run: properties', HP_Props, '20,3,T,T,T,T,F,T,F,F');
  P('run: main file nobody supplies', HP_NoMainText, 'Unable to find file ''other''');
  P('run: main file by another name', HP_MainThroughFinder, 'from finder,other');
  { includes }
  HP_Reset;
  HP_Inc('a.inc', 'A1|A2');
  HP_Inc('b.inc', 'B{$I a.inc}B');
  HP_Inc('e.inc', '');
  HP_Inc('blank.inc', '  |  ');
  HP_Inc('def.inc', '{$DEFINE FROMINC}');
  HP_Inc('open.inc', '{$IFDEF NO}open');
  HP_Inc('close.inc', 'close{$ENDIF}');
  HP_Inc('badend.inc', '{$ENDIF}');
  HP_Inc('badunk.inc', 'x|{$FOO}');
  HP_Inc('self.inc', '{$I self.inc}');
  HP_Inc('nf.inc', 'x|{$I nofile.inc}');
  HP_Inc('str.inc', 'x''abc');
  HP_Inc('com.inc', 'x{abc');
  HP_Inc('pcom.inc', 'x(*abc');
  HP_Inc('line.inc', 'x//abc');
  HP_Inc('dir.inc', 'x{$IFDEF Y');
  PPT('include: I', '{$I a.inc}', 'A1|A2');
  PPT('include: INCLUDE', '{$INCLUDE a.inc}', 'A1|A2');
  PPT('include: in any case', '{$include a.inc}', 'A1|A2');
  PPT('include: paren form', '(*$I a.inc*)', 'A1|A2');
  PPT('include: with text around', 'x{$I a.inc}y', 'xA1|A2 y');
  PPT('include: twice', '{$I a.inc}{$I a.inc}', 'A1|A2 A1|A2');
  PPT('include: nested', '{$I b.inc}', 'BA1|A2 B');
  PPT('include: empty file', 'x{$I e.inc}y', 'x y');
  PPT('include: blank file', 'x{$I blank.inc}y', 'x | y');
  PPT('include: DEFINE reaches the including text', '{$I def.inc}{$IFDEF FROMINC}yes{$ENDIF}', 'yes');
  PPT('include: an include in a block it opened is not read', '{$I open.inc}{$I close.inc}after', '#E:Define not closed');
  PPT('include: a condition opened in one file, closed in the next', '{$DEFINE NO}{$I open.inc}{$I close.inc}after', 'open close after');
  PPT('include: ENDIF names the include', '{$I badend.inc}', '#E:No IFDEF for ENDIF in ''badend.inc'' at 1:1');
  PPT('include: unknown names the include', '{$I badunk.inc}', '#E:Unknown compiler directives in ''badunk.inc'' at 2:1');
  PPT('include: not found', '{$I nofile.inc}', '#E:Unable to find file ''nofile.inc'' used from ''main''');
  PPT('include: not found, after others', '{$DEFINE X}{$I a.inc}{$I b.inc}{$I nofile.inc}', '#E:Unable to find file ''nofile.inc'' used from ''main''');
  PPT('include: not found, nested', '{$I nf.inc}', '#E:Unable to find file ''nofile.inc'' used from ''nf.inc''');
  PPT('include: recursion', '{$I self.inc}', '#E:Too many nested include files while processing ''self.inc'' from ''self.inc''');
  PPT('include: main names itself, no finder entry', '{$I main}', '#E:Too many nested include files while processing ''main'' from ''main''');
  PPT('include: string the include ends in', '{$I str.inc}''', '#E:Unexpected end of file inside a comment, string or directive in ''str.inc'' at 1:2');
  PPT('include: comment the include ends in', '{$I com.inc}}', '#E:Unexpected end of file inside a comment, string or directive in ''com.inc'' at 1:2');
  PPT('include: paren comment the include ends in', '{$I pcom.inc}*)', '#E:Unexpected end of file inside a comment, string or directive in ''pcom.inc'' at 1:2');
  PPT('include: line comment the include ends in', '{$I line.inc}y', 'x y');
  PPT('include: directive the include ends in', '{$I dir.inc}', '#E:Unexpected end of file inside a comment, string or directive in ''dir.inc'' at 1:2');
  HP_MaxLevel := 0;
  PPT('include: MaxLevel 0', '{$I a.inc}', '#E:Too many nested include files while processing ''a.inc'' from ''main''');
  HP_MaxLevel := 1;
  PPT('include: MaxLevel 1 takes one', '{$I a.inc}', 'A1|A2');
  PPT('include: MaxLevel 1 refuses two', '{$I b.inc}', '#E:Too many nested include files while processing ''a.inc'' from ''b.inc''');
  HP_MaxLevel := 2;
  PPT('include: MaxLevel 2 takes two', '{$I b.inc}', 'BA1|A2 B');
  HP_MaxLevel := -1;
  HP_LogNeed := True;
  PPT('include: the finder is told who asks', '{$I b.inc}', 'BA1|A2 B,[main>b.inc][b.inc>a.inc]');
  HP_LogNeed := False;
  { the host's handlers }
  HP_LogDir := True;
  PPT('handler: sees each directive', '{$DEFINE x y}', '#E:Too many parameters in ''main'' at 1:1,[DEFINE=x y,on@1:1]');
  PPT('handler: name upper, operand as written', '{$define Abc}{$ifdef aBC}x{$else}y{$endif}', 'x,[DEFINE=Abc,on@1:1][IFDEF=aBC,on@1:14][ELSE=,on@1:27][ENDIF=,off@1:35]');
  PPT('handler: told it is off', 'a|  {$IFDEF N}|{$DEFINE M}|{$ENDIF}', 'a|,[IFDEF=N,on@2:3][DEFINE=M,off@3:1][ENDIF=,off@4:1]');
  PPT('handler: unknown after directive', '{$FOO Bar}', '#E:Unknown compiler directives in ''main'' at 1:1,[FOO=Bar,on@1:1]{FOO=Bar,on@1:1}');
  HP_Swallow := 1;
  PPT('handler: Continue False skips the directive', '{$DEFINE X}{$IFDEF X}a{$ENDIF}b', 'a b,[DEFINE=X,on@1:1][IFDEF=X,on@1:12][ENDIF=,on@1:23]');
  PPT('handler: Continue False skips an unknown one', '{$FOO}a', 'a,[FOO=,on@1:1]');
  PPT('handler: Continue False skips a missing file', '{$I none.inc}a', 'a,[I=none.inc,on@1:1]');
  HP_Swallow := 2;
  PPT('handler: unknown swallowed', 'x{$FOO}y', 'x y,[FOO=,on@1:2]{FOO=,on@1:2}');
  PPT('handler: unknown swallowed, in off', '{$IFDEF N}{$FOO}{$ENDIF}y', 'y,[IFDEF=N,on@1:1][FOO=,off@1:11]{FOO=,off@1:11}[ENDIF=,off@1:17]');
  PPT('handler: unknown IF swallowed leaves no condition open', '{$IF FOO BAR}x', 'x,[IF=FOO BAR,on@1:1]{IF=FOO BAR,on@1:1}');
  HP_Swallow := 0;
  HP_LogDir := False;
  { positions in the file from positions in the text }
  HP_Reset;
  HP_Inc('a.inc', '// one|// two|');
  HP_Inc('bad.inc', '|  |nope;|');
  HP_Inc('n5.inc', '|{$I n2.inc}|');
  HP_Inc('n1.inc', '|{$I n2.inc}|nope;|');
  HP_Inc('n2.inc', '|||');
  HP_Inc('n3.inc', '{$I n4.inc}|');
  HP_Inc('n4.inc', '|nope;');
  PLC('place: no include', 'begin|  nope;|end.', 'main:2:3:9');
  PLC('place: first column', 'begin|nope;|end.', 'main:2:1:7');
  PLC('place: after a skipped block', '{$IFDEF N}|||{$ENDIF}|begin|  nope;|end.', 'main:6:3:35');
  PLC('place: after a skipped block on its line', '{$IFDEF N}|||{$ENDIF} nope;', 'main:4:10:25');
  PLC('place: after a comment over lines', '{a|b|c}|begin|  nope;|end.', 'main:5:3:20');
  PLC('place: after a paren comment over lines', '(*a|b|c*)|begin|  nope;|end.', 'main:5:3:22');
  PLC('place: after a directive over lines', '{$DEFINE|X|}|begin|  nope;|end.', 'main:5:3:25');
  PLC('place: LF only', 'begin'#10'  nope;'#10'end.', 'main:2:3:8');
  PLC('place: CR only', 'begin'#13'  nope;'#13'end.', 'main:2:3:8');
  PLC('place: after an include', 'begin|{$I a.inc}|  nope;|end.', 'main:3:3:21');
  PLC('place: in an include', 'begin|{$I bad.inc}|end.', 'bad.inc:3:1:6');
  PLC('place: in an include, the row after is not it', 'begin|{$I n2.inc}|  nope;|end.', 'main:3:3:22');
  PLC('place: after two includes', 'begin|{$I n2.inc}|{$I n2.inc}|  nope;|end.', 'main:4:3:35');
  PLC('place: after a nested include, in its parent', 'begin|{$I n1.inc}|end.', 'n1.inc:3:1:15');
  PLC('place: in a nested include', 'begin|{$I n3.inc}|end.', 'n4.inc:2:1:2');
  PLC('place: after the nested include, in the main file', 'begin|{$I n5.inc}|  x;|end.', 'main:3:3:22');
  PLC('place: on the include''s row, behind it', 'begin|{$I n2.inc} nope;|end.', 'main:2:13:19');
  PLC('place: an include over lines', 'begin|{$I'#13#10'n2.inc}'#13#10'nope;|end.', 'main:4:1:21');
  PLC('place: the end of the text', 'begin|', 'main:2:1:7');
  PLC('place: the end of the text, after an include', 'begin|{$I n2.inc}', 'main:2:12:18');
  HP_Rename := True;
  PLC('place: the name the finder gave', 'begin|{$I bad.inc}|end.', 'C:\x\bad.inc:3:1:6');
  HP_Rename := False;
  PMP('map: no include', 'ab|c', 'ab|c/5: 0=main:1:1:0 1=main:1:2:1 2=main:1:3:2 3=main:1:4:3 4=main:2:1:4 5=main:2:2:5');
  PMP('map: include', 'p|{$I n4.inc}|q', 'p||nope; |q/24: 0=main:1:1:0 1=main:1:2:1 2=main:1:3:2 3=n4.inc:1:1:0 4=n4.inc:1:2:1 5=n4.inc:2:1:2 6=n4.inc:2:2:3 7=n4.inc:2:3:4 8=n4.inc:2:4:5 9=n4.inc:2:5:6 10=main:2:1:3 11=mai' + 'n:2:2:4 12=main:2:3:5 13=main:2:4:6 14=main:2:5:7 15=main:2:6:8 16=main:2:7:9 17=main:2:8:10 18=main:2:9:11 19=main:2:10:12 20=main:2:11:13 21=main:2:12:14 22=main:2:13:15 23=main:' + '3:1:16 24=main:3:2:17');
  P('line info: the list', HP_LineInfoList, '2,0,main/UNIT1,0,20,3,0,3,19,a.inc/UNIT1,3,7,2,0,3,T,T,F,F,0,F');
  P('line info: AdjustMessage placed and unplaced', HP_AdjustUnplaced, 'F,1,7,T,m,77,88');
  { the parser }
  PTK('token: empty', '', 'EOF1:1:0<1:1:0>');
  PTK('token: plain', 'abc', 'O1:1:0(abc)EOF1:4:3<1:1:0>');
  PTK('token: string', '''a''''b''c', 'O1:1:0(''a''''b'')O1:7:6(c)EOF1:8:7<1:1:0>');
  PTK('token: empty string', '''''x', 'O1:1:0('''')O1:3:2(x)EOF1:4:3<1:1:0>');
  PTK('token: string to CR LF', '''abc'#13#10'd', 'O1:1:0(''abc|)O2:1:6(d)EOF2:2:7<1:1:0><2:1:6>');
  PTK('token: string to LF', '''abc'#10'd', 'O1:1:0(''abc|)O2:1:5(d)EOF2:2:6<1:1:0><2:1:5>');
  PTK('token: string to CR', '''abc'#13'd', 'O1:1:0(''abc|)O2:1:5(d)EOF2:2:6<1:1:0><2:1:5>');
  PTK('token: string to the end', '''abc', 'O1:1:0(''abc)EOF1:5:4<1:1:0>');
  PTK('token: lone quote', '''', 'O1:1:0('')EOF1:2:1<1:1:0>');
  PTK('token: paren', '(x', 'O1:1:0(()O1:2:1(x)EOF1:3:2<1:1:0>');
  PTK('token: paren at the end', 'x(', 'O1:1:0(x)O1:2:1(()EOF1:3:2<1:1:0>');
  PTK('token: paren comment', '(*a*)x', 'O1:1:0((*a*))O1:6:5(x)EOF1:7:6<1:1:0>');
  PTK('token: empty paren comment', '(**)x', 'O1:1:0((**))O1:5:4(x)EOF1:6:5<1:1:0>');
  PTK('token: paren comment (*)', '(*)x*)y', 'O1:1:0((*)x*))O1:7:6(y)EOF1:8:7<1:1:0>');
  PTK('token: paren comment over CR LF', '(*a'#13#10'b*)x', 'O1:1:0((*a|b*))O2:4:8(x)EOF2:5:9<1:1:0><2:1:5>');
  PTK('token: paren comment over LF', '(*a'#10'b*)x', 'O1:1:0((*a|b*))O2:4:7(x)EOF2:5:8<1:1:0><2:1:4>');
  PTK('token: paren comment over CR', '(*a'#13'b*)x', 'O1:1:0((*a|b*))O2:4:7(x)EOF2:5:8<1:1:0><2:1:4>');
  PTK('token: paren comment to the end', '(*a', 'O1:1:0((*a)EOF1:4:3<1:1:0>');
  PTK('token: paren directive', '(*$X*)y', 'D1:1:0((*$X*))O1:7:6(y)EOF1:8:7<1:1:0>');
  PTK('token: paren directive over lines', '(*$X'#13#10'*)y', 'D1:1:0((*$X|*))O2:3:8(y)EOF2:4:9<1:1:0><2:1:6>');
  PTK('token: slash', '/x', 'O1:1:0(/)O1:2:1(x)EOF1:3:2<1:1:0>');
  PTK('token: slash at the end', 'x/', 'O1:1:0(x)O1:2:1(/)EOF1:3:2<1:1:0>');
  PTK('token: line comment', '//a'#13#10'b', 'O1:1:0(//a)O1:4:3(|b)EOF2:2:6<1:1:0><2:1:5>');
  PTK('token: line comment to LF', '//a'#10'b', 'O1:1:0(//a)O1:4:3(|b)EOF2:2:5<1:1:0><2:1:4>');
  PTK('token: line comment to the end', '//a', 'O1:1:0(//a)EOF1:4:3<1:1:0>');
  PTK('token: brace comment', '{a}x', 'O1:1:0({a})O1:4:3(x)EOF1:5:4<1:1:0>');
  PTK('token: brace comment over CR LF', '{a'#13#10'b}x', 'O1:1:0({a|b})O2:3:6(x)EOF2:4:7<1:1:0><2:1:4>');
  PTK('token: brace comment over LF', '{a'#10'b}x', 'O1:1:0({a|b})O2:3:5(x)EOF2:4:6<1:1:0><2:1:3>');
  PTK('token: brace comment over CR', '{a'#13'b}x', 'O1:1:0({a|b})O2:3:5(x)EOF2:4:6<1:1:0><2:1:3>');
  PTK('token: brace comment to the end', '{a', 'O1:1:0({a)EOF1:3:2<1:1:0>');
  PTK('token: brace directive', '{$X}y', 'D1:1:0({$X})O1:5:4(y)EOF1:6:5<1:1:0>');
  PTK('token: brace directive over lines', '{$X'#10'}y', 'D1:1:0({$X|})O2:2:5(y)EOF2:3:6<1:1:0><2:1:4>');
  PTK('token: lines in plain text', 'a'#13#10'b'#10'c'#13'd', 'O1:1:0(a|b|c|d)EOF4:2:8<1:1:0><2:1:3><3:1:5><4:1:7>');
  PTK('token: a line break first', #13#10'a', 'O1:1:0(|a)EOF2:2:3<1:1:0><2:1:2>');
  P('define states', HP_DefineStates, '0,T,T,F,T,T,F,T,F,T,1,0');
  { the original fault was a read past the end of the buffer: these two matter under -dirty most }
  P('dirty: long text ending in each token', HP_LongLines, 'T');
  P('leak: nothing stays behind', HP_NoLeak, '0');
  P('dirty: every prefix of a text', HP_EndsAtEveryPlace, '0');
  HP_Reset;
end;

procedure Sec_hostpp;
begin
  Section('hostpp');
  HP_Tables;
end;
