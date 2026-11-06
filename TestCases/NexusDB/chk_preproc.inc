{ uPSPreProcessor (b5e78a8) }

var
  GIncludes: TStringList; { name=text of what the finder supplies }
  GDirRow, GDirCol: Cardinal;

function PPNeedFile(Sender: TPSPreProcessor; const CallingFileName: TbtString;
  var FileName, Output: TbtString): Boolean;
var
  i: Integer;
begin
  Result := False;
  if GIncludes = nil then Exit;
  i := GIncludes.IndexOfName(string(FileName));
  if i < 0 then Exit;
  Output := TbtString(GIncludes.ValueFromIndex[i]);
  Result := True;
end;

procedure Inc2(const Name, Text: string);
begin
  if GIncludes = nil then GIncludes := TStringList.Create;
  GIncludes.Values[Name] := Q(Text);
end;

{ '' when refused: Err holds why }
function PP(const Main: string; var Err: string): string;
var
  Pr: TPSPreProcessor;
  Dest: TbtString;
begin
  Result := '';
  Err := '';
  Pr := TPSPreProcessor.Create;
  try
    Pr.OnNeedFile := PPNeedFile;
    Pr.MainFileName := 'main';
    Pr.MainFile := TbtString(Q(Main));
    try
      Pr.PreProcess('main', Dest);
      Result := string(Dest);
    except
      on E: EAccessViolation do raise;
      on E: Exception do Err := E.Message;
    end;
  finally
    Pr.Free;
  end;
end;

procedure WantRefused(const Main: string);
var
  Err, Res: string;
begin
  Res := PP(Main, Err);
  Want(Err <> '', 'accepted, gave "' + Esc(Res) + '"');
end;

procedure WantNoBad(const Main: string);
var
  Err, Res: string;
begin
  Res := PP(Main, Err);
  if Err <> '' then
    SkipBug('refused: ' + Esc(Err))
  else
    Want(Pos('bad', Res) = 0, 'gave "' + Esc(Res) + '"');
end;

procedure ChkDefineTwice;
begin
  { b5e78a8 "A symbol defined twice stayed defined after one UNDEF" }
  WantNoBad('{$DEFINE X}{$DEFINE X}{$UNDEF X}{$IFDEF X}bad{$ENDIF}ok');
end;

procedure ChkParenStar;
begin
  { b5e78a8 "and it read (*) as a whole comment, so a directive in what Delphi and the compiler read as a comment was acted on" }
  WantNoBad('(*) {$DEFINE X} *){$IFDEF X}bad{$ENDIF}ok');
end;

procedure ChkParenDirective;
begin
  // b5e78a8 "(*$...*) is a directive, as in Delphi ... so (*$IFDEF NEVER*)... (*$ENDIF*) let the code between them run"
  WantNoBad('(*$IFDEF NEVER*)bad(*$ENDIF*)ok');
end;

procedure ChkUnclosed;
begin
  // b5e78a8 "An unclosed directive is refused (its last character was cut as the })"
  WantRefused('{$IFDEF X');
end;

procedure ChkNoSymbol;
begin
  { b5e78a8 "a directive missing its symbol or file name is refused" }
  WantRefused('{$DEFINE}');
end;

procedure ChkNoFile;
begin
  { same line, the file name }
  WantRefused('{$I}');
end;

procedure ChkTabBlank;
var
  Err, Res: string;
begin
  { b5e78a8 "A blank in a directive is any character up to a space, as in Delphi" }
  Res := PP('{$DEFINE'#9'X}{$IFDEF X}yes{$ENDIF}', Err);
  Want((Err = '') and (Pos('yes', Res) > 0), 'gave "' + Esc(Res) + '" ' + Esc(Err));
end;

procedure ChkStateAfterRefusal;
var
  Pr: TPSPreProcessor;
  Dest: TbtString;
begin
  { b5e78a8 "PreProcess starts with no condition open -- one a refused call left open made the next call refuse or skip its text" }
  Pr := TPSPreProcessor.Create;
  try
    Pr.MainFileName := 'main';
    Pr.MainFile := '{$IFDEF X}unterminated';
    try
      Pr.PreProcess('main', Dest);
    except
    end;
    Pr.MainFile := 'text';
    try
      Pr.PreProcess('main', Dest);
      Want(Pos(TbtString('text'), Dest) > 0, 'the text was skipped');
    except
      on E: Exception do SkipBug('second call refused: ' + Esc(E.Message));
    end;
  finally
    Pr.Free;
  end;
end;

procedure ChkDefinesCopied;
var
  Pr: TPSPreProcessor;
  L: TStringList;
begin
  { b5e78a8 "Assigning the preprocessor's Defines took the caller's list" }
  Pr := TPSPreProcessor.Create;
  L := TStringList.Create;
  try
    Pr.Defines := L;
    L.Add('AFTER');
    Want(Pr.Defines <> L, 'the preprocessor keeps the caller''s list');
    if GVerdict <> vBug then
      Want(Pr.Defines.IndexOf('AFTER') < 0, 'the list was shared');
  finally
    if Pr.Defines = L then
      Pr.Defines := nil;
    L.Free;
    Pr.Free;
  end;
end;

procedure DirectiveSeen(Sender: TPSPreProcessor; Parser: TPSPascalPreProcessorParser;
  const Active: Boolean; const DirectiveName, DirectiveParam: TbtString; var Continue: Boolean);
begin
  GDirRow := Parser.Row;
  GDirCol := Parser.Col;
  Continue := False;
end;

function DirectivePos(const Text: string): Boolean;
var
  Pr: TPSPreProcessor;
  Dest: TbtString;
begin
  Result := True;
  Pr := TPSPreProcessor.Create;
  try
    Pr.MainFileName := 'main';
    Pr.MainFile := TbtString(Text);
    Pr.OnProcessDirective := DirectiveSeen;
    Pr.OnProcessUnknowDirective := DirectiveSeen;
    try
      Pr.PreProcess('main', Dest);
    except
      on E: EAccessViolation do raise;
      on E: Exception do Result := False;
    end;
  finally
    Pr.Free;
  end;
end;

procedure ChkDirectiveCol;
begin
  { b5e78a8 "The preprocessor's parser placed a token after a line break two columns right" + "reports each new row's start at column 1" }
  DirectivePos('x'#13#10'{$FOO}');
  Want((GDirRow = 2) and (GDirCol = 1), Format('directive at row %d col %d', [GDirRow, GDirCol]));
end;

procedure ChkDirectiveAfterLF;
begin
  { b5e78a8 "and lost the line break after a // comment in LF-only text" }
  DirectivePos('// c'#10'{$FOO}');
  Want(GDirRow = 2, Format('directive at row %d col %d', [GDirRow, GDirCol]));
end;

procedure ChkStringAtEnd;
var
  Pr: TPSPascalPreProcessorParser;
begin
  { b5e78a8 "A string the text ended inside took the terminating #0 into its length" }
  Pr := TPSPascalPreProcessorParser.Create;
  try
    Pr.SetText('''abc');
    Pr.Next;
    Want(Pr.Pos <= 4, 'the scanner stands at ' + IntToStr(Pr.Pos) + ' of 4');
  finally
    Pr.Free;
  end;
end;

procedure ChkCommentAtEndPP;
var
  Pr: TPSPascalPreProcessorParser;
begin
  { b5e78a8 "A brace comment the text ended inside took the terminating #0 into its length" }
  Pr := TPSPascalPreProcessorParser.Create;
  try
    Pr.SetText('{abc');
    Pr.Next;
    Want(Pr.Pos <= 4, 'the scanner stands at ' + IntToStr(Pr.Pos) + ' of 4');
  finally
    Pr.Free;
  end;
end;

{ compile the preprocessed text, place the first message }
procedure MessageAfterInclude(const Main: string; WantRow, WantCol: Cardinal; WantTwice: Boolean; WantPos: Integer = -1);
var
  Pr: TPSPreProcessor;
  C: TPSPascalCompiler;
  Dest: TbtString;
  Row, Col: Cardinal;
begin
  Pr := TPSPreProcessor.Create;
  C := TPSPascalCompiler.Create;
  try
    Pr.OnNeedFile := PPNeedFile;
    Pr.MainFileName := 'main';
    Pr.MainFile := TbtString(Q(Main));
    Pr.PreProcess('main', Dest);
    C.OnUses := OnUsesHost;
    if C.Compile(Dest) then
    begin
      SkipBug('compiled');
      Exit;
    end;
    Pr.AdjustMessages(C);
    Row := C.Msg[0].Row;
    Col := C.Msg[0].Col;
    if WantTwice then
    begin
      Pr.AdjustMessages(C);
      Want((C.Msg[0].Row = Row) and (C.Msg[0].Col = Col),
        Format('placed again: %d:%d -> %d:%d', [Row, Col, C.Msg[0].Row, C.Msg[0].Col]));
    end;
    Want((Row = WantRow) and (Col = WantCol), Format('message at %d:%d, file "%s", want %d:%d',
      [Row, Col, Esc(string(C.Msg[0].ModuleName)), WantRow, WantCol]));
    if WantPos >= 0 then
      Want(Integer(C.Msg[0].Pos) = WantPos, Format('message at position %d of the main text, want %d', [C.Msg[0].Pos, WantPos]));
  finally
    C.Free;
    Pr.Free;
  end;
end;

procedure ChkMsgAfterInclude;
begin
  { b5e78a8 "With the preprocessor on, a compiler message's or a debug position's Pos counted the text of the includes before it" }
  Inc2('a.inc', 'RI(1);|RI(2);|');
  MessageAfterInclude('begin|{$I a.inc}|  nope;|end.', 3, 3, False, 21);
end;

procedure ChkMsgOnDirectiveRow;
begin
  { b5e78a8 "and on the row of an include directive a column after the directive counted the include's text" }
  Inc2('a.inc', 'RI(1);|RI(2);');
  MessageAfterInclude('begin|{$I a.inc} nope;|end.', 2, 12, False);
end;

procedure ChkMsgPlacedOnce;
begin
  { b5e78a8 "AdjustMessages placed a message it had placed already a second time" }
  Inc2('a.inc', 'RI(1);|RI(2);|');
  MessageAfterInclude('begin|{$I a.inc}|  nope;|end.', 3, 3, True);
end;

procedure ChkEofAfterInclude;
begin
  { b5e78a8 "an unexpected end of file after an include was reported on the expanded text's row, counting the include's rows" }
  Inc2('a.inc', 'RI(1);|RI(2);|RI(3);|');
  MessageAfterInclude('begin|{$I a.inc}|RI(4);|', 4, 1, False);
end;

procedure ChkIncludeEndsInString;
begin
  { b5e78a8 "at an include's end a string or comment it ends inside is refused" }
  Inc2('a.inc', 'x := "abc');
  WantRefused('begin {$I a.inc} " end.');
end;

procedure ChkIncludeEndsInLineComment;
var
  Err, Res: string;
begin
  { b5e78a8 "and a // comment ends with the include -- each ran on into the including text" }
  Inc2('a.inc', 'RI(1); // c');
  Res := PP('begin {$I a.inc}RI(2); end.', Err);
  if Err <> '' then
    SkipBug('refused: ' + Esc(Err))
  else
    ExpectRun(Res, '1,2');
end;

procedure ChkIncludeNamedLikeMain;
var
  Err, Res: string;
begin
  { b5e78a8 "Below the top level an include named like the main file is the finder's to supply" }
  Inc2('a.inc', '{$I main}');
  Inc2('main', 'finder');
  Res := PP('{$I a.inc}', Err);
  if Err <> '' then
    SkipBug('refused: ' + Esc(Err))
  else
    Want(Pos('finder', Res) > 0, 'gave "' + Esc(Res) + '"');
end;

procedure TablePreproc;
begin
  Area('P', 'b5e78a8');
  P('UNDEF after two DEFINEs', ChkDefineTwice);
  P('(*) opens a comment for directives too', ChkParenStar);
  P('(*$IFDEF*) is a directive', ChkParenDirective);
  P('unclosed directive refused', ChkUnclosed);
  P('{$DEFINE} without a symbol refused', ChkNoSymbol);
  P('{$I} without a file name refused', ChkNoFile);
  P('tab as the blank of a directive', ChkTabBlank);
  P('refused PreProcess leaves no condition open', ChkStateAfterRefusal);
  P('Defines takes a copy', ChkDefinesCopied);
  P('directive after CR LF at column 1', ChkDirectiveCol);
  P('LF-only line break after a // comment', ChkDirectiveAfterLF);
  P('string at the end of the text keeps its length', ChkStringAtEnd);
  P('comment at the end of the text keeps its length', ChkCommentAtEndPP);
  P('message after an include on the main file''s row', ChkMsgAfterInclude);
  P('message after an include on the directive''s row', ChkMsgOnDirectiveRow);
  P('AdjustMessages places once', ChkMsgPlacedOnce);
  P('unexpected end after an include on the main file''s row', ChkEofAfterInclude);
  P('include ending inside a string refused', ChkIncludeEndsInString);
  P('// comment ends with the include', ChkIncludeEndsInLineComment);
  P('include below the top level named like the main file', ChkIncludeNamedLikeMain);
end;
