{ VCL import libraries (6a5f527): declarations and windowless objects only }

function OnUsesMenusFirst(Sender: TPSPascalCompiler; const Name: TbtString): Boolean;
begin
  Result := False;
  if Name <> 'SYSTEM' then Exit;
  SIRegister_Std(Sender);
  SIRegister_Classes(Sender, True);
  SIRegister_Graphics(Sender, True);
  SIRegister_Controls(Sender);
  SIRegister_Menus(Sender);
  SIRegister_stdctrls(Sender);
  Result := True;
end;

procedure ChkMenusBeforeStdCtrls;
var
  C: TPSPascalCompiler;
begin
  { 6a5f527 "TAdvancedMenuDrawItemEvent names TOwnerDrawState ... a host registering the menus before the standard controls compiled nothing" }
  C := TPSPascalCompiler.Create;
  try
    C.OnUses := OnUsesMenusFirst;
    try
      Want(C.Compile('var m: TMainMenu; e: TEdit; begin m := nil; e := nil; end.'), Esc(FirstMsg(C)));
    except
      on E: Exception do SkipBug(Esc(E.ClassName + ': ' + E.Message));
    end;
  finally
    C.Free;
  end;
end;

procedure ChkPasswordChar;
var
  Ed: TEdit;
begin
  { 42ab35c / 6a5f527 "A published property of Delphi type WideChar declared to scripts as Char -- TEdit.PasswordChar ... read and written ... as its low byte" }
  if GetACP <> 1252 then
  begin
    NotHere('needs code page 1252');
    Exit;
  end;
  GHosts := [hClasses, hVcl];
  Ed := TEdit.Create(nil);
  GHolder := TEvHolder(Pointer(Ed));
  GPreRun := PR_Holder;
  Ed.PasswordChar := #$20AC;
  ExpectRun('var H: TEdit; begin RS(H.PasswordChar); end.', '<20AC>');
end;

procedure KeyHandlerRun(const Src: string; var Key: Char);
var
  E: TPSExec;
  Ed: TEdit;
begin
  GHosts := [hClasses, hVcl];
  Ed := TEdit.Create(nil);
  GHolder := TEvHolder(Pointer(Ed));
  E := TPSExec.Create;
  try
    if not LoadExec(E, Src) then Exit;
    PR_Holder(E);
    E.RunScript;
    if E.ExceptionCode <> erNoError then
    begin
      SkipBug(Esc(string(TIFErrorToString(E.ExceptionCode, E.ExceptionString))));
      Exit;
    end;
    if not Assigned(Ed.OnKeyPress) then
    begin
      SkipBug('no handler');
      Exit;
    end;
    Ed.OnKeyPress(Ed, Key);
  finally
    E.Free;
    Ed.Free;
  end;
end;

procedure ChkKeyPress;
var
  Key: Char;
begin
  { 6a5f527 uPSR_controls "TKeyPressEvent is declared to scripts with var Key: Char -- one ANSI byte -- while Delphi's is a 16-bit Char" }
  if GetACP <> 1252 then
  begin
    NotHere('needs code page 1252');
    Exit;
  end;
  Key := #$20AC;
  KeyHandlerRun(Q('var H: TEdit; procedure KP(Sender: TObject; var Key: Char); begin RS(Key); Key := "x"; end; begin H.OnKeyPress := @KP; end.'), Key);
  if GVerdict <> vBug then
    Want((GOut = '<20AC>') and (Key = 'x'), Format('script read "%s", Delphi got U+%.4x', [GOut, Ord(Key)]));
end;

procedure ChkKeyPressZero;
var
  Key: Char;
begin
  { same line: "Key := #0 left U+0400 in place of U+0430" }
  Key := #$0430;
  KeyHandlerRun(Q('var H: TEdit; procedure KP(Sender: TObject; var Key: Char); begin Key := #0; end; begin H.OnKeyPress := @KP; end.'), Key);
  if GVerdict <> vBug then
    Want(Key = #0, Format('Delphi got U+%.4x', [Ord(Key)]));
end;

procedure TableVcl;
begin
  Area('V', '6a5f527');
  CurHosts := [hClasses, hVcl];
  // uPSC_controls "MrAll, mrNoToAll and mrYesToAll are 12, 13 and 14 from Delphi XE2"
  R('mrAll, mrNoToAll, mrYesToAll have Delphi''s values', 'begin RI(mrAll); RI(mrNoToAll); RI(mrYesToAll); end.', '12,13,14');
  // uPSC_controls "TAlign ends with alCustom"
  R('alCustom is declared', 'begin RI(Ord(alCustom)); end.', '6');
  // uPSC_controls "TShiftState has 9 members from Delphi 2010 (ssTouch, ssPen)"
  R('ssTouch and ssPen are declared', 'var s: TShiftState; begin s := [ssTouch]; RB(ssTouch in s); RB(ssPen in s); end.', 'True,False');
  // same line: "ShortCutToKey's var Shift wrote a byte past the script's variable"
  R('ShortCutToKey leaves the field after the shift state', 'type TR = record s: TShiftState; n: Byte; m: Byte; end; var r: TR; k: Word; begin r.n := 7; r.m := 8; ShortCutToKey(16449, k, r.s); RI(r.n); RI(r.m); RI(k); end.', '7,8,65');
  // uPSC_stdctrls "the default plugin order ... dropped PopupMenu on every control and form"
  CO('TEdit.PopupMenu is declared', 'var e: TEdit; p: TPopupMenu; begin e.PopupMenu := p; end.');
  CO('TLabel.PopupMenu is declared', 'var e: TLabel; p: TPopupMenu; begin e.PopupMenu := p; end.');
  // same line: "and TScrollBar's Kind / LargeChange / SmallChange"
  CO('TScrollBar.Kind and LargeChange are declared', 'var s: TScrollBar; begin s.Kind := sbVertical; s.LargeChange := 2; end.');
  // same line: "TForm's Menu / ObjectMenuItem / WindowMenu ... dropped in every host"
  CO('TForm.Menu is declared', 'var f: TForm; m: TMainMenu; begin f.Menu := m; end.');
  // uPSC_stdctrls / uPSC_graphics "An enumeration declared to scripts with fewer members than Delphi's"
  R('lbVirtualOwnerDraw and psUserStyle are declared', 'begin RI(Ord(lbVirtualOwnerDraw)); RI(Ord(psUserStyle)); end.', IntToStr(Ord(StdCtrls.lbVirtualOwnerDraw)) + ',' + IntToStr(Ord(Graphics.psUserStyle)));
  // uPSC_graphics "A script's TCanvas.Create runs TCanvas's constructor; it ran TObject's and left the canvas without its Font, Pen and Brush"
  R('TCanvas.Create sets up Font and Pen', 'var c: TCanvas; begin c := TCanvas.Create; RB(c.Font <> nil); RB(c.Pen <> nil); c.Free; end.', 'True,True');
  // uPSR_graphics "An event property bound with RegisterPropertyHelper -- a script could assign it and stopped reading it"
  R('TFont.OnChange can be read back', 'procedure H(Sender: TObject); begin end; var f: TFont; e: TNotifyEvent; begin f := TFont.Create; f.OnChange := @H; try e := f.OnChange; RI(1); except RI(2); end; f.Free; end.', '1');
  // uPSRuntime fallback, seen here: "so TEdit.BorderStyle := bsSizeable stored 2 and CreateParams then indexed BorderStyles[FBorderStyle]"
  R('TEdit.BorderStyle := bsSizeable refused', 'var e: TEdit; begin e := TEdit.Create(nil); try e.BorderStyle := bsSizeable; RI(1); except RI(2); end; e.Free; end.', '2');
  // uPSR_controls "SetTextBuf read the script's bytes as wide characters"
  R('TLabel.SetTextBuf through a PChar', 'var l: TLabel; begin l := TLabel.Create(nil); l.SetTextBuf("abc"); RS(l.Caption); l.Free; end.', 'abc');
  // uPSR_controls "HasParent ...: dynamic methods ... bound by address, so a script passed over a descendant's override"
  R('HasParent reaches TControl''s override', 'var l: TLabel; p: TPanel; begin p := TPanel.Create(nil); l := TLabel.Create(nil); l.Parent := p; RB(l.HasParent); l.Free; p.Free; end.', 'True');
  // uPSR_forms "PixelsPerInch: ... from Delphi 11 Alexandria TForm.PixelsPerInch is no longer published"
  R('TForm.PixelsPerInch is bound', 'var f: TForm; begin f := TForm.CreateNew(nil, 0); RB(f.PixelsPerInch > 0); f.Free; end.', 'True');
  // uPSR_menus "A property whose Delphi type is a subrange is declared to scripts with the whole enumeration"
  R('TMenu.AutoHotkeys := maParent refused', 'var m: TMainMenu; begin m := TMainMenu.Create(nil); try m.AutoHotkeys := maParent; RI(1); except RI(2); end; m.Free; end.', '2');
  // uPSC_menus "NewSubMenu / NewItem take THelpContext (32 bits ...) and were declared with Word"
  R('NewItem keeps a help context past 16 bits', 'var it: TMenuItem; begin it := NewItem("a", 0, False, True, nil, 70000, "n"); R6(it.HelpContext); it.Free; end.', '70000');
  // uPSC_controls "TSizeConstraints is created with its control, as Delphi declares its constructor"
  X('TSizeConstraints.Create without its control refused', 'var s: TSizeConstraints; begin s := TSizeConstraints.Create; end.');
  // uPSR_forms "A script's TForm.Visible, ClientWidth, ClientHeight, Left and Top reach the form's own setters"
  R('TForm.ClientWidth and Left reach the setters', 'var f: TForm; begin f := TForm.CreateNew(nil, 0); f.ClientWidth := 300; RI(f.ClientWidth); f.Left := 11; RI(f.Left); f.Free; end.', '300,11');
  P('menus registered before the standard controls', ChkMenusBeforeStdCtrls);
  P('TEdit.PasswordChar read through the code page', ChkPasswordChar);
  P('OnKeyPress: script reads the key, Delphi gets the script''s key', ChkKeyPress);
  P('OnKeyPress: Key := #0 clears the whole key', ChkKeyPressZero);
  CurHosts := [];
end;
