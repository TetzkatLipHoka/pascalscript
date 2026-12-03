"""The routines of the VCL's class libraries (RIRegister_<Unit>_Routines of uPSR_graphics, controls, forms, menus,
extctrls, buttons, DB), one test per overload of Delphi 13.2 under the guard of the spaces it is in, against Delphi.
The host is sec_hostvcl's; the LCL's routines are sec_hostlclr's (gen_hostvcl.py), against Free Pascal. A routine that takes a method (TGetStrProc) is a
script test with its value by hand: Delphi writes a method of an object there."""
from libsig import finish, routines, unique_names
from megagen import N, S

SECTION = 'libs_vcl'
COMP = 'CompVclT'
EXEC = 'ExecVclT'
ORACLE_UNITS = ('SysUtils, Classes, Types, Math, StrUtils, DateUtils, Variants, Windows, Messages, Imm, Graphics, Controls, '
                'Forms, Menus, ExtCtrls, Buttons, StdCtrls, DB, MegaSink, MegaLibs0, MegaLibs')

UNITS = ['uPSC_graphics.pas', 'uPSC_controls.pas', 'uPSC_forms.pas', 'uPSC_menus.pas', 'uPSC_extctrls.pas', 'uPSC_buttons.pas',
         'uPSC_DB.pas', 'uPSC_grids.pas', 'uPSC_stdctrls.pas']
GUARDS = {}
for u in UNITS:
    for n, r in unique_names(routines(u)):
        assert n not in GUARDS, n
        GUARDS[n] = r.conds
TESTED = set()
TESTS = []


def R(name, body, decl='', kind=N, leak=0, **kw):
    """a routine of the VCL against Delphi, or by hand (kind S)"""
    TESTED.add(name)
    TESTS.append(kind('f.' + name, body, decl, guard=['!FPC'] + list(GUARDS[name]), **kw))
    TESTS[-1].leak = leak


def also(*names):
    """routines a test of another tests too"""
    for n in names:
        assert n in GUARDS, n
        TESTED.add(n)


# a method of the script handed to the VCL keeps its record, by design (uPSRuntime PFree)
CB = 'var n: Integer; s: string;\nprocedure H(const S: string);\nbegin\n  n := n + 1;\nend;\n'
BM = 'var b, c, m: TBitmap; h: HBITMAP; i, j: DWORD; r: TRect;'
FV = 'var f: TForm; p, q: TPanel; b: TBitmap; r: TRect; s: TShiftState; o: TObject;'

# ---- Graphics
R('ColorToRGB', 'RI(ColorToRGB(clRed)); RI(ColorToRGB($123456)); RI(ColorToRGB(clWindowText));')
R('ColorToString', 'RS(ColorToString(clRed)); RS(ColorToString($123456)); RS(ColorToString(clBtnFace));')
R('StringToColor', "RI(StringToColor('clBlue')); RI(StringToColor('$00FF00')); RI(StringToColor('255')); try RI(StringToColor('nonsense')); except RN('exc'); end;")
R('GetColorValues', 'n := 0; GetColorValues(@H); RB(n > 40);', CB, kind=S, want='T', leak=64)
R('ColorToIdent', 'RB(ColorToIdent(clRed, s)); RS(s); RB(ColorToIdent($123456, s));', 'var s: string;')
R('IdentToColor', "RB(IdentToColor('clRed', c)); RI(c); RB(IdentToColor('nonsense', c));", 'var c: Longint;')
R('GetCharsetValues', 'n := 0; GetCharsetValues(@H); RB(n > 10);', CB, kind=S, want='T', leak=64)
R('CharsetToIdent', 'RB(CharsetToIdent(0, s)); RS(s); RB(CharsetToIdent(12345, s));', 'var s: string;')
R('IdentToCharset', "RB(IdentToCharset('ANSI_CHARSET', c)); RI(c); RB(IdentToCharset('nonsense', c));", 'var c: Longint;')
R('GetDIBSizes', 'b := TBitmap.Create; b.Width := 4; b.Height := 2; b.PixelFormat := pf24bit; GetDIBSizes(b.Handle, i, j); RI(i); RI(j); b.Free;', BM)
R('CopyPalette', 'RB(CopyPalette(0) = 0);')
R('PaletteChanged', "PaletteChanged; RN('ok');")
R('FreeMemoryContexts', "FreeMemoryContexts; RN('ok');")
R('GetDefFontCharSet', 'RI(GetDefFontCharSet);')
R('TransparentStretchBlt', 'b := TBitmap.Create; b.Width := 4; b.Height := 4; m := TBitmap.Create; m.Monochrome := True; m.Width := 4; m.Height := 4; '
  'c := TBitmap.Create; c.Width := 4; c.Height := 4; RB(TransparentStretchBlt(c.Canvas.Handle, 0, 0, 4, 4, b.Canvas.Handle, 0, 0, 4, 4, m.Canvas.Handle, 0, 0)); '
  'b.Free; m.Free; c.Free;', BM)
R('CreateMappedBmp', 'b := TBitmap.Create; b.Width := 2; b.Height := 2; b.Canvas.Pixels[0, 0] := clRed; h := CreateMappedBmp(b.Handle, [clRed], [clBlue]); RB(h <> 0); '
  'c := TBitmap.Create; c.Handle := h; RI(c.Canvas.Pixels[0, 0]); c.Free; b.Free;', BM)
R('CreateMappedRes', "RB(CreateMappedRes(0, 'NOSUCHRES', [clRed], [clBlue]) = 0);")
R('CreateGrayMappedBmp', 'b := TBitmap.Create; b.Width := 2; b.Height := 2; b.Canvas.Pixels[0, 0] := clRed; h := CreateGrayMappedBmp(b.Handle); RB(h <> 0); '
  'c := TBitmap.Create; c.Handle := h; RI(c.Width); c.Free; b.Free;', BM)
R('CreateGrayMappedRes', "RB(CreateGrayMappedRes(0, 'NOSUCHRES') = 0);")
R('AllocPatternBitmap', 'b := AllocPatternBitmap(clRed, clBlue); RI(b.Width); RI(b.Height); RI(b.Canvas.Pixels[0, 0]); RI(b.Canvas.Pixels[1, 0]);', BM)
R('BytesPerScanline', 'RI(BytesPerScanline(10, 24, 32)); RI(BytesPerScanline(3, 1, 8)); RI(BytesPerScanline(7, 32, 16));')
R('TryStringToColor', "RB(TryStringToColor('clRed', c)); RI(c); RB(TryStringToColor('nonsense', c));", 'var c: TColor;')

# ---- Controls
for nm in ('IsPositiveResult', 'IsNegativeResult', 'IsAbortResult', 'IsAnAllResult'):
    R(nm, f'RB({nm}(mrOk)); RB({nm}(mrCancel)); RB({nm}(mrAbort)); RB({nm}(mrYesToAll)); RB({nm}(mrNoToAll)); RB({nm}(mrNone));')
R('StripAllFromResult', 'RI(StripAllFromResult(mrYesToAll)); RI(StripAllFromResult(mrNoToAll)); RI(StripAllFromResult(mrOk));')
# of nil Delphi reads the class of nothing (an access violation)
R('IsDragObject', 'o := TObject.Create; RB(IsDragObject(o)); o.Free; d := TDragObject.Create; RB(IsDragObject(d)); d.Free;', 'var o: TObject; d: TDragObject;')
# against the VCL's own answer in the process: its FindControl misses the program's own form in many runs (measured on 12.3 and 13.2)
R('FindControl', 'RB(FindControl(0) = nil); f := TForm.CreateNew(nil, 0); RB(FindControl(f.Handle) = LibFindControl(f.Handle)); f.Free;', FV)
R('FindVCLWindow', 'RB(FindVCLWindow(Point(-30000, -30000)) = nil);')
R('FindDragTarget', 'RB(FindDragTarget(Point(-30000, -30000), False) = nil);')
R('GetCaptureControl', 'RB(GetCaptureControl = nil);')
R('SetCaptureControl', 'SetCaptureControl(nil); RB(GetCaptureControl = nil);')
R('CancelDrag', "CancelDrag; RN('ok');")
R('CursorToString', 'RS(CursorToString(crHourGlass)); RS(CursorToString(crDefault)); RS(CursorToString(5));')
R('StringToCursor', "RI(StringToCursor('crHourGlass')); RI(StringToCursor('7')); try RI(StringToCursor('nonsense')); except RN('exc'); end;")
R('GetCursorValues', 'n := 0; GetCursorValues(@H); RB(n > 10);', CB, kind=S, want='T', leak=64)
R('CursorToIdent', 'RB(CursorToIdent(crHourGlass, s)); RS(s); RB(CursorToIdent(12345, s));', 'var s: string;')
R('IdentToCursor', "RB(IdentToCursor('crHandPoint', c)); RI(c); RB(IdentToCursor('nonsense', c));", 'var c: Longint;')
R('GetShortHint', "RS(GetShortHint('short|long')); RS(GetShortHint('only')); RS(GetShortHint(''));")
R('GetLongHint', "RS(GetLongHint('short|long')); RS(GetLongHint('only')); RS(GetLongHint(''));")
R('PerformEraseBackground', "f := TForm.CreateNew(nil, 0); p := TPanel.Create(f); p.Parent := f; b := TBitmap.Create; b.Width := 4; b.Height := 4; "
  "PerformEraseBackground(p, b.Canvas.Handle); RN('ok'); b.Free; f.Free;", FV)
R('ChangeBiDiModeAlignment', 'a := taLeftJustify; ChangeBiDiModeAlignment(a); RI(Ord(a)); a := taRightJustify; ChangeBiDiModeAlignment(a); RI(Ord(a)); '
  'a := taCenter; ChangeBiDiModeAlignment(a); RI(Ord(a));', 'var a: TAlignment;')
R('MoveWindowOrg', "b := TBitmap.Create; b.Width := 4; b.Height := 4; MoveWindowOrg(b.Canvas.Handle, 1, 1); RN('ok'); b.Free;", FV)
R('SetImeMode', "SetImeMode(0, imDontCare); RN('ok');")
R('SetImeName', "SetImeName(''); RN('ok');")
R('Win32NLSEnableIME', 'RB(Win32NLSEnableIME(0, True));')
R('Imm32GetContext', 'RB(Imm32GetContext(0) = 0);')
R('Imm32ReleaseContext', 'RB(Imm32ReleaseContext(0, 0));')
R('Imm32GetConversionStatus', 'RB(Imm32GetConversionStatus(0, i, j));', 'var i, j: DWORD;')
R('Imm32SetConversionStatus', 'RB(Imm32SetConversionStatus(0, 0, 0));')
R('Imm32SetOpenStatus', 'RB(Imm32SetOpenStatus(0, False));')
R('Imm32GetCompositionString', 'RI(Imm32GetCompositionString(0, 0, nil, 0));')
R('Imm32IsIME', 'RB(Imm32IsIME(0));')
R('Imm32NotifyIME', 'RB(Imm32NotifyIME(0, 0, 0, 0));')
R('Imm32SetCompositionWindow', 'RB(Imm32SetCompositionWindow(0, cf));', 'var cf: TCompositionForm;')
R('Imm32SetCompositionFont', 'RB(Imm32SetCompositionFont(0, lf));', 'var lf: LOGFONT;')
R('DragDone', "DragDone(False); RN('ok');")
R('IsVCLControl', 'RB(IsVCLControl(0)); f := TForm.CreateNew(nil, 0); RB(IsVCLControl(f.Handle) = (LibFindControl(f.Handle) <> nil)); f.Free;', FV)
R('PerformBufferedPrintClient', "PerformBufferedPrintClient(0, Rect(0, 0, 1, 1)); RN('ok');")
# a window procedure that takes over a window being made: called on none it fails, so only that it is there
R('InitWndProc', "if n < 0 then RI(InitWndProc(0, 0, 0, 0)); RN('declared');", 'var n: Integer;', kind=S, want='declared')
R('MouseOriginToShiftState', 's := MouseOriginToShiftState; RB(ssPen in s); RB(ssTouch in s);', FV)
R('SendAppMessage', 'RI(SendAppMessage(0, 0, 0));')
R('SetTextInputPanelStatus', "f := TForm.CreateNew(nil, 0); SetTextInputPanelStatus(f, False); RN('ok'); f.Free;", FV)
R('CheckPerMonitorV2SupportForWindow', 'RB(CheckPerMonitorV2SupportForWindow(0));')
R('GetSystemMetricsForWindow', 'RB(GetSystemMetricsForWindow(0, 0) > 0); RI(GetSystemMetricsForWindow(-1, 0));')
R('AdjustWindowRectExForWindow', 'r := Rect(0, 0, 100, 100); RB(AdjustWindowRectExForWindow(r, 0, False, 0, 0)); RI(r.Right - r.Left);', FV)
R('SystemParametersInfoForWindow', 'RB(SystemParametersInfoForWindow(0, 0, nil, 0, 0));')
R('GetBevelSizes', 'f := TForm.CreateNew(nil, 0); p := TPanel.Create(f); p.Parent := f; r := GetBevelSizes(p); RI(r.Left); RI(r.Top); RI(r.Right); RI(r.Bottom); f.Free;', FV)

# ---- Forms
R('IsAccel', "RB(IsAccel(Ord('A'), '&Abc')); RB(IsAccel(Ord('B'), '&Abc')); RB(IsAccel(Ord('A'), 'Abc'));")
R('Subclass3DWnd', 'RB(Subclass3DWnd(0));')
R('Subclass3DDlg', "Subclass3DDlg(0, 0); RN('ok');")
R('SetAutoSubClass', "SetAutoSubClass(False); RN('ok');")
R('InitCtl3D', "InitCtl3D; DoneCtl3D; RN('ok');")
also('DoneCtl3D')
R('KeysToShiftState', 's := KeysToShiftState(4); RB(ssShift in s); RB(ssCtrl in s); s := KeysToShiftState(8); RB(ssCtrl in s); s := KeysToShiftState(1); RB(ssLeft in s);', FV)
R('KeyDataToShiftState', 's := KeyDataToShiftState($20000000); RB(ssAlt in s); s := KeyDataToShiftState(0); RB(ssAlt in s);', FV)
R('KeyboardStateToShiftState(TKeyboardState)', 'for i := 0 to 255 do ks[i] := 0; ks[16] := $80; s := KeyboardStateToShiftState(ks); RB(ssShift in s); RB(ssCtrl in s); '
  'ks[16] := 0; ks[17] := $80; s := KeyboardStateToShiftState(ks); RB(ssShift in s); RB(ssCtrl in s);', 'var ks: TKeyboardState; i: Integer; s: TShiftState;')
R('KeyboardStateToShiftState()', 's := KeyboardStateToShiftState; RB(ssShift in s);', FV)
R('ForegroundTask', "x := ForegroundTask; RN('called');", 'var x: Boolean;')
R('SaveFocusState', "st := SaveFocusState; RestoreFocusState(st); RN('ok');", 'var st: TFocusState;')
also('RestoreFocusState')
R('GetParentForm', 'f := TForm.CreateNew(nil, 0); p := TPanel.Create(f); p.Parent := f; RB(GetParentForm(p, True) = f); RB(GetParentForm(f, True) = f); '
  'q := TPanel.Create(nil); RB(GetParentForm(q, True) = nil); q.Free; f.Free;', FV)
R('ValidParentForm', "f := TForm.CreateNew(nil, 0); p := TPanel.Create(f); p.Parent := f; RB(ValidParentForm(p, True) = f); q := TPanel.Create(nil); "
  "try ValidParentForm(q, True); RN('no exc'); except RN('exc'); end; q.Free; f.Free;", FV)
R('DisableTaskWindows', "w := DisableTaskWindows(0); EnableTaskWindows(w); RN('ok');", 'var w: TTaskWindowList;')
also('EnableTaskWindows')

# ---- Menus
MV = 'var k: Word; s: TShiftState; m: TMainMenu; pm: TPopupMenu; it: TMenuItem; b: TBitmap; t: string;'
R('ShortCut', "RI(ShortCut(65, [ssCtrl])); RI(ShortCut(Ord('Q'), [ssShift, ssAlt])); RI(ShortCut(112, []));")
R('ShortCutToKey', 'ShortCutToKey(16449, k, s); RI(k); RB(ssCtrl in s); RB(ssShift in s); ShortCutToKey(0, k, s); RI(k);', MV)
R('ShortCutToText', 'RS(ShortCutToText(16449)); RS(ShortCutToText(0)); RS(ShortCutToText(ShortCut(112, [ssShift])));')
R('TextToShortCut', "RI(TextToShortCut('Ctrl+A')); RI(TextToShortCut('Shift+F1')); RI(TextToShortCut('nonsense'));")
# an owner: without one Delphi names the menu in no owner's list (an access violation)
R('NewMenu', "c := TComponent.Create(nil); m := NewMenu(c, 'mm1', [NewItem('c1', 0, False, True, nil, 0, 'n1'), NewLine]); RI(m.Items.Count); RS(m.Items[0].Caption); "
  "RS(m.Name); RB(m.Owner = c); c.Free;", MV + ' c: TComponent;')
R('NewPopupMenu', "c := TComponent.Create(nil); pm := NewPopupMenu(c, 'pm1', paRight, False, [NewItem('c1', 0, False, True, nil, 0, 'n1')]); RI(pm.Items.Count); "
  "RI(Ord(pm.Alignment)); RB(pm.AutoPopup); c.Free;", MV + ' c: TComponent;')
R('NewSubMenu', "it := NewSubMenu('c1', 7, 'n1', [NewItem('c2', 0, False, True, nil, 0, 'n2')], True); RI(it.Count); RS(it.Items[0].Caption); RI(it.HelpContext); "
  "RB(it.Enabled); it.Free;", MV)
R('NewItem', "it := NewItem('c1', 16449, True, False, nil, 70000, 'n1'); RS(it.Caption); RI(it.ShortCut); RB(it.Checked); RB(it.Enabled); RI(it.HelpContext); "
  "RS(it.Name); it.Free;", MV)
R('NewLine', 'it := NewLine; RB(it.IsLine); RS(it.Caption); it.Free;', MV)
R('DrawMenuItem', "it := NewItem('c1', 0, False, True, nil, 0, 'n1'); b := TBitmap.Create; b.Width := 40; b.Height := 20; DrawMenuItem(it, b.Canvas, Rect(0, 0, 40, 20), []); "
  "RN('ok'); b.Free; it.Free;", MV)
R('StripHotkey', "RS(StripHotkey('&File')); RS(StripHotkey('a&&b')); RS(StripHotkey('none'));")
R('GetHotkey', "RS(GetHotkey('&File')); RS(GetHotkey('none')); RS(GetHotkey('Ex&it'));")
R('AnsiSameCaption', "RB(AnsiSameCaption('&File', 'File')); RB(AnsiSameCaption('&File', 'Edit')); RB(AnsiSameCaption('fi&le', 'FILE'));")
R('SameCaption', "RB(SameCaption('&File', 'File')); RB(SameCaption('&File', 'Edit')); RB(SameCaption('fi&le', 'FILE'));")
R('ShortCutFromMessage', 'wm.Msg := 0; wm.CharCode := 65; wm.KeyData := 0; RI(ShortCutFromMessage(wm));', 'var wm: TWMKey;')
R('IsAltGRPressed', 'RB(IsAltGRPressed);')
R('GetMenuKeyCap', 'RS(GetMenuKeyCap(mkcBkSp)); RS(GetMenuKeyCap(mkcEsc)); RS(GetMenuKeyCap(mkcDel));')
R('SetMenuKeyCap', "t := GetMenuKeyCap(mkcEsc); SetMenuKeyCap(mkcEsc, 'Escape!'); RS(GetMenuKeyCap(mkcEsc)); SetMenuKeyCap(mkcEsc, t); RS(GetMenuKeyCap(mkcEsc));", MV)

# ---- ExtCtrls, Buttons
R('Frame3D', 'b := TBitmap.Create; b.Width := 10; b.Height := 10; r := Rect(0, 0, 10, 10); Frame3D(b.Canvas, r, clRed, clBlue, 1); RI(r.Left); RI(r.Right); '
  'RI(b.Canvas.Pixels[0, 0]); RI(b.Canvas.Pixels[9, 9]); b.Free;', FV)
R('NotebookHandlesNeeded', 'f := TForm.CreateNew(nil, 0); nb := TNotebook.Create(f); nb.Parent := f; NotebookHandlesNeeded(nb); RB(nb.HandleAllocated); f.Free;',
  'var f: TForm; nb: TNotebook;')
R('DrawButtonFace', 'b := TBitmap.Create; b.Width := 20; b.Height := 20; r := DrawButtonFace(b.Canvas, Rect(0, 0, 20, 20), 1, bsNew, False, False, False); '
  'RI(r.Left); RI(r.Top); RI(r.Right); RI(r.Bottom); r := DrawButtonFace(b.Canvas, Rect(0, 0, 20, 20), 2, bsWin31, True, True, True); RI(r.Left); b.Free;', FV)

# ---- DB
R('ExtractFieldName', "i := 1; RS(ExtractFieldName('a;b;c', i)); RI(i); RS(ExtractFieldName('a;b;c', i)); RI(i); RS(ExtractFieldName('a;b;c', i)); RI(i);",
  'var i: Integer;')
R('DatabaseError', "try DatabaseError('msg', nil); RN('no exc'); except RN('exc'); end;")
R('DatabaseErrorFmt', "try DatabaseErrorFmt('a %d', [5], nil); RN('no exc'); except RN('exc'); end;")
R('BuffersEqual', "a := 'abc'; b := 'abc'; RB(BuffersEqual(Pointer(a), Pointer(b), 3)); b := 'abd'; RB(BuffersEqual(Pointer(a), Pointer(b), 3)); "
  "RB(BuffersEqual(Pointer(a), Pointer(b), 2));", 'var a, b: AnsiString;')
R('GetFieldProperty', "try GetFieldProperty(nil, nil, 'x'); RN('no exc'); except RN('exc'); end;")
R('VarTypeToDataType', 'RI(Ord(VarTypeToDataType(3))); RI(Ord(VarTypeToDataType(8))); RI(Ord(VarTypeToDataType(11))); RI(Ord(VarTypeToDataType(5)));')

UNTESTED = sorted(set(GUARDS) - TESTED)
assert not UNTESTED, f'routines of the VCL without a test: {UNTESTED}'

TESTS = finish(SECTION, TESTS)
