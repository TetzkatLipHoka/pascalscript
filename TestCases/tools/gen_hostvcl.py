"""Generates TestCases/Mega/sec_hostvcl.inc from the import units: every class the VCL imports declare, every property
read and written, the methods, each against the same statements compiled by the running compiler in the same process.
The members are those the hand-written units bound and those of the generated units' model (Generator/emitted), each
of the latter under the guard of the Delphi versions that have it.

usage: python TestCases/tools/gen_hostvcl.py

The tables say what a property cannot be told from its type alone. Runs without a compiler; the output is checked in.
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
MEGA = os.path.join(ROOT, 'TestCases', 'Mega')
UNITS = ['uPSC_classes', 'uPSC_std', 'uPSC_graphics', 'uPSC_controls', 'uPSC_forms', 'uPSC_stdctrls', 'uPSC_extctrls',
         'uPSC_buttons', 'uPSC_menus', 'uPSI_Dialogs']
TESTED = ['uPSC_graphics', 'uPSC_controls', 'uPSC_forms', 'uPSC_stdctrls', 'uPSC_extctrls', 'uPSC_buttons', 'uPSC_menus', 'uPSI_Dialogs']

rx_cls = re.compile(r"AddClassN?\s*\(\s*(?:\w+\.FindClass\s*\(\s*'(\w+)'\s*\)|\w+)\s*,\s*'(\w+)'\s*\)", re.I)
rx_prop = re.compile(r"RegisterProperty\s*\(\s*'(\w+)'\s*,\s*'([^']*)'\s*,\s*(\w+)", re.I)
rx_type = re.compile(r"AddTypeS\s*\(\s*'(\w+)'\s*,\s*'([^']*)'", re.I)


# the hand-written VCL units' last commit: the tests are made of the members they bound, which the generated units
# (Generator/emit.py) must keep; uPSI_Dialogs's is PLUGIN_BASE (Generator/legacy.py)
BASE = '515514a'
PLUGIN_BASE = '1ecc8dc'


def source(u):
    if u.startswith('uPSC_'):
        text = subprocess.run(['git', 'show', '%s:Source/%s.pas' % (BASE, u)], cwd=ROOT, capture_output=True,
                              check=True).stdout.decode('latin1')
    else:
        # uPSI_Dialogs at its last hand-written commit (Generator/legacy.py): the generated unit keeps its members
        text = subprocess.run(['git', 'show', '%s:Source/ThirdParty/%s.pas' % (PLUGIN_BASE, u)], cwd=ROOT,
                              capture_output=True, check=True).stdout.decode('latin1')
    # a declaration written over several lines, in pieces
    return re.sub(r"'\s*\n\s*\+\s*'", '', text.replace('\r\n', '\n'))


def parse():
    classes = []
    types = {}
    for u in UNITS:
        cur = None
        for line in source(u).splitlines():
            if line.lstrip().startswith('//'):
                continue
            if re.match(r'(procedure|function)\b', line, re.I):
                cur = None
            m = rx_type.search(line)
            if m:
                types.setdefault(m.group(1).upper(), m.group(2))
            if u not in TESTED:
                continue
            m = rx_cls.search(line)
            if m:
                cur = {'name': m.group(2), 'props': [], 'unit': u}
                classes.append(cur)
            m = rx_prop.search(line)
            if m and cur is not None:
                if not any(p[0].upper() == m.group(1).upper() for p in cur['props']):
                    cur['props'].append((m.group(1), m.group(2), m.group(3).lower()))
    return classes, types


# the generated units' members (Generator/emitted/<Lib>.txt) beside the hand-written units' above: every property of a
# class a test can make, under the guard of the Delphi versions that have it (sec_hostvcl runs on no Free Pascal)
MODEL_LIBS = ['Graphics', 'Controls', 'Forms', 'StdCtrls', 'ExtCtrls', 'Buttons', 'Menus', 'Grids']


def parse_model(classes, types, which='d', by_space=None, libs=None):
    """adds the model's classes and properties to those parse() found; returns the parents, NAME -> PARENT. which: the
    spaces, 'd' Delphi's, 'fpc' Free Pascal's (the LCL). by_space, if given, gets each type's declarations with their
    spaces, NAME -> [(spaces, declaration)], and each property's spaces, (CLASS, PROPERTY, TYPE) -> spaces"""
    rows = []
    for lib in libs or MODEL_LIBS:
        for line in open(os.path.join(ROOT, 'Generator', 'emitted', lib + '.txt'), encoding='utf-8'):
            if not line.startswith('#'):
                rows.append((lib, line.rstrip('\n').split('\t')))
    delphi = {sp for _, f in rows for sp in f[-1].split(',') if sp.startswith(which)}

    def guard(f):
        have = [sp for sp in f[-1].split(',') if sp in delphi]
        if not have:
            return False
        return None if len(have) == len(delphi) else '?' + f[1]

    by_name = {c['name'].upper(): c for c in classes}
    old = {(c['name'].upper(), p[0].upper()) for c in classes for p in c['props']}
    parents = {}
    model_types = {}
    for lib, f in rows:
        g = guard(f)
        if g is False:
            continue
        if f[0] == 'K':
            m = re.match(r'(\w+)\((\w+)\)', f[2])
            parents.setdefault(m.group(1).upper(), m.group(2).upper())
            if m.group(1).upper() not in by_name:
                c = {'name': m.group(1), 'props': [], 'unit': lib}
                classes.append(c)
                by_name[m.group(1).upper()] = c
        elif f[0] == 'T':
            n, decl = f[2].split('=', 1)
            # the declaration of the newest Delphi, where they differ
            if 'd13.2-w32' in f[-1] or n.strip().upper() not in model_types:
                model_types[n.strip().upper()] = decl.strip()
            if by_space is not None:
                by_space.setdefault(n.strip().upper(), []).append((set(f[-1].split(',')) & delphi, decl.strip(), f[1]))
        elif f[0] == 'P':
            cls, rest, acc = f[2].split('|')
            name, typ = rest.split(':', 1)
            name = name.strip()
            if (cls.upper(), name.upper()) in old or cls.upper() not in by_name:
                continue
            by_name[cls.upper()]['props'].append((name, typ.strip(), acc.lower(), g))
            if by_space is not None:
                by_space[(cls.upper(), name.upper(), typ.strip().upper())] = set(f[-1].split(',')) & delphi
    for k, v in model_types.items():
        types.setdefault(k, v)
    return parents


def is_a(parents, name, anc):
    n = name.upper()
    while n:
        if n == anc:
            return True
        n = parents.get(n)
    return False


# a class of the model a test makes as it makes its kind; the others, not components, only as MAKE has them
MODEL_SKIP = {'TScreen', 'TApplication', 'TTaskbarHandler', 'TCustomActiveForm', 'TCustomDockForm', 'TCustomHintShowHideThread'}


# what stands for a class: concrete class of the object, the statements making it. f is a form that owns it, set up
# by the template where 'form' is True
PANEL = 'o := TPanel.Create(f); o.Parent := f;'


def ctl(cls):
    return ('%s' % cls, 'o := %s.Create(f); o.Parent := f;' % cls, True)


def cmp_(cls):
    return ('%s' % cls, 'o := %s.Create(f);' % cls, True)


MAKE = {
    'TGraphicsObject': ('TFont', 'o := TFont.Create;', False, 'o.Free;'),
    'TFont': ('TFont', 'o := TFont.Create;', False, 'o.Free;'),
    'TPen': ('TPen', 'o := TPen.Create;', False, 'o.Free;'),
    'TBrush': ('TBrush', 'o := TBrush.Create;', False, 'o.Free;'),
    'TCanvas': ('TCanvas', 'b := TBitmap.Create; b.Width := 20; b.Height := 20; o := b.Canvas;', False, 'b.Free;', 'b: TBitmap;'),
    'TGraphic': ('TBitmap', 'o := TBitmap.Create;', False, 'o.Free;'),
    'TBitmap': ('TBitmap', 'o := TBitmap.Create; o.Width := 8; o.Height := 8;', False, 'o.Free;'),
    'TPicture': ('TPicture', 'o := TPicture.Create;', False, 'o.Free;'),
    'TControl': ctl('TPanel'),
    'TWinControl': ctl('TPanel'),
    'TCustomLabel': ctl('TLabel'),
    'TCustomEdit': ctl('TEdit'),
    'TCustomMemo': ctl('TMemo'),
    'TCustomComboBox': ctl('TComboBox'),
    'TCustomListBox': ctl('TListBox'),
    'TCustomLinkLabel': ctl('TLinkLabel'),
    'TScrollingWinControl': ctl('TScrollBox'),
    'TControlScrollBar': ('TControlScrollBar', 'o := f.HorzScrollBar;', True),
    'TSizeConstraints': ('TSizeConstraints', 'o := f.Constraints;', True),
    'TForm': ('TForm', 'o := f;', True),
    'TApplication': ('TApplication', 'o := HVApp;', False, ''),
    'TMenu': cmp_('TMainMenu'),
    'TMainMenu': cmp_('TMainMenu'),
    'TPopupMenu': cmp_('TPopupMenu'),
    'TMenuItem': cmp_('TMenuItem'),
    'TPopupList': ('TPopupList', 'o := HVPopups;', False, ''),
    'TTimer': cmp_('TTimer'),
    'TNotebook': ctl('TNotebook'),
    'THeader': ctl('THeader'),
    'TPage': ('TPage', 'n := TNotebook.Create(f); n.Parent := f; o := TPage(n.Pages.Objects[0]);', True, '', 'n: TNotebook;'),
    'TDragObject': ('TDragObject', 'o := TDragObject.Create;', False, 'o.Free;'),
    'TCommonDialog': cmp_('TOpenDialog'),
    'TOpenDialog': cmp_('TOpenDialog'),
    'TSaveDialog': cmp_('TSaveDialog'),
    'TFontDialog': cmp_('TFontDialog'),
    'TColorDialog': cmp_('TColorDialog'),
    'TPrintDialog': cmp_('TPrintDialog'),
    'TPrinterSetupDialog': cmp_('TPrinterSetupDialog'),
    'TPageSetupDialog': cmp_('TPageSetupDialog'),
    'TFindDialog': cmp_('TFindDialog'),
    'TReplaceDialog': cmp_('TReplaceDialog'),
    'TCustomForm': ('TForm', 'o := f;', True),
    'TCustomFrame': ctl('TFrame'),
    'TIcon': ('TIcon', 'o := TIcon.Create;', False, 'o.Free;'),
    'TMetafile': ('TMetafile', 'o := TMetafile.Create;', False, 'o.Free;'),
    'TControlCanvas': ('TControlCanvas', 'o := TControlCanvas.Create;', False, 'o.Free;'),
    'TCustomCanvas': ('TCanvas', 'b := TBitmap.Create; b.Width := 20; b.Height := 20; o := b.Canvas;', False, 'b.Free;', 'b: TBitmap;'),
    'TMargins': ('TMargins', 'o := f.Margins;', True),
    'TPadding': ('TPadding', 'o := f.Padding;', True),
    'TGlassFrame': ('TGlassFrame', 'o := f.GlassFrame;', True),
    # a base of the model by the class the VCL makes of it
    'TCustomCombo': ctl('TComboBox'),
    'TCustomListControl': ctl('TListBox'),
    'TCustomMultiSelectListControl': ctl('TListBox'),
    'TCustomStaticText': ctl('TStaticText'),
    'TCustomButton': ctl('TButton'),
    'TCustomSpeedButton': ctl('TSpeedButton'),
    'TCustomColorBox': ctl('TColorBox'),
    'TCustomColorListBox': ctl('TColorListBox'),
    'TCustomButtonedEdit': ctl('TButtonedEdit'),
    'TCustomLabeledEdit': ctl('TLabeledEdit'),
    'TCustomFlowPanel': ctl('TFlowPanel'),
    'TCustomGridPanel': ctl('TGridPanel'),
    'TCustomControlBar': ctl('TControlBar'),
    'TCustomDrawGrid': ctl('TDrawGrid'),
    'TCustomGrid': ctl('TStringGrid'),
    'TCustomCategoryPanelGroup': ctl('TCategoryPanelGroup'),
    'TCustomTrayIcon': cmp_('TTrayIcon'),
    'TCustomHint': cmp_('TBalloonHint'),
    'TBaseImageList': cmp_('TImageList'),
    'TCustomImageList': cmp_('TImageList'),
    'TDragImageList': cmp_('TImageList'),
    # a category panel lives in its group only (TCustomCategoryPanel.SetParent)
    'TCustomCategoryPanel': ('TCategoryPanel', 'n := TCategoryPanelGroup.Create(f); n.Parent := f; o := TCategoryPanel.Create(f); '
                             'o.Parent := n; o.PanelGroup := n;', True, '', 'n: TCategoryPanelGroup;'),
    'TCategoryPanel': ('TCategoryPanel', 'n := TCategoryPanelGroup.Create(f); n.Parent := f; o := TCategoryPanel.Create(f); '
                       'o.Parent := n; o.PanelGroup := n;', True, '', 'n: TCategoryPanelGroup;'),
}
NO_INSTANCE = {'TMenuItemStack', 'EMenuError', 'TMenuActionLink', 'TCustomGroupBox', 'TGraphicControl', 'TCustomControl', 'TCustomPanel',
               'TButtonControl', 'TCustomCheckBox', 'TCustomRadioGroup'}
# guards by class: a define of sec_host0.inc
CLASS_GUARD = {'TCustomLinkLabel': 'HOST2010UP', 'TLinkLabel': 'HOST2010UP'}

BOOL = {'BOOLEAN'}
STR = {'STRING', 'NATIVESTRING', 'TFILENAME', 'WIDESTRING', 'TCAPTION', 'TTRANSLATESTRING'}
INT = {'INTEGER', 'LONGINT', 'WORD', 'BYTE', 'CARDINAL', 'TCOLOR', 'TCURSOR', 'TCOPYMODE', 'TCONSTRAINTSIZE', 'TSCROLLBARINC', 'TBEVELWIDTH',
       'TBORDERWIDTH', 'THELPCONTEXT', 'TIMAGEINDEX', 'TSHORTCUT', 'LONGWORD', 'TMODALRESULT', 'TWIDTH', 'THEIGHT', 'TCOPYMODE'}
HANDLE = {'HWND', 'HDC', 'HBITMAP', 'HPALETTE', 'HFONT', 'HMENU', 'HACCEL', 'HICON', 'THANDLE', 'HKEY'}
CLASS_WRITE = {
    'TFONT': ("x := TFont.Create; x.Size := 33; o.{p} := x; x.Free; RI(o.{p}.Size);", 'x: TFont;'),
    'TSTRINGS': ("x := TStringList.Create; x.Add('l1'); x.Add('l2'); o.{p} := x; x.Free; RI(o.{p}.Count); RS(o.{p}[1]);", 'x: TStringList;'),
    'TBITMAP': ("x := TBitmap.Create; x.Width := 3; x.Height := 2; o.{p} := x; x.Free; RI(o.{p}.Width); RI(o.{p}.Height);", 'x: TBitmap;'),
    'TPICTURE': ("x := TPicture.Create; x.Bitmap.Width := 3; o.{p} := x; x.Free; RI(o.{p}.Bitmap.Width);", 'x: TPicture;'),
    'TPEN': ("x := TPen.Create; x.Width := 3; o.{p} := x; x.Free; RI(o.{p}.Width);", 'x: TPen;'),
    'TBRUSH': ("x := TBrush.Create; x.Color := clRed; o.{p} := x; x.Free; RI(o.{p}.Color);", 'x: TBrush;'),
    'TSIZECONSTRAINTS': ("o.{p}.MaxWidth := 90; RI(o.{p}.MaxWidth);", ''),
    'TCONTROLSCROLLBAR': ("o.{p}.Range := 50; RI(o.{p}.Range);", ''),
    'TPOPUPMENU': ("x := TPopupMenu.Create(nil); o.{p} := x; RB(o.{p} = x); o.{p} := nil; RB(o.{p} = nil); x.Free;", 'x: TPopupMenu;'),
    'TMAINMENU': ("x := TMainMenu.Create(f); o.{p} := x; RB(o.{p} = x); o.{p} := nil; RB(o.{p} = nil);", 'x: TMainMenu;'),
    'TMENUITEM': ("x := TMenuItem.Create(f); o.{p} := x; RB(o.{p} = x); o.{p} := nil; RB(o.{p} = nil);", 'x: TMenuItem;'),
    'TWINCONTROL': ("x := TPanel.Create(f); x.Parent := f; o.{p} := x; RB(o.{p} = x); o.{p} := nil; RB(o.{p} = nil);", 'x: TPanel;'),
    'TCOMPONENT': ("x := TPanel.Create(f); o.{p} := x; RB(o.{p} = x); o.{p} := nil; RB(o.{p} = nil);", 'x: TPanel;'),
}
# values where the type's plain one would not say much or is refused
INT_VALUE = {'Color': 'clRed', 'NumGlyphs': '2', 'Margin': '4', 'Spacing': '2', 'Interval': '250', 'Mode': '4', 'PixelsPerInch': '120', 'HintColor': 'clRed',
             'Cursor': 'crHourGlass', 'DragCursor': 'crHourGlass', 'ModalResult': 'mrCancel', 'ShortCut': '16449', 'Columns': '2', 'ItemHeight': '20',
             'TabWidth': '8', 'MaxLength': '5', 'DropDownCount': '4', 'Size': '12', 'Height': '30', 'Width': '40', 'CopyMode': 'cmSrcAnd', 'TabOrder': '0',
             'GroupIndex': '3', 'ImageIndex': '2', 'HelpContext': '70000', 'BevelWidth': '2', 'BorderWidth': '2', 'Position': '3', 'Min': '1', 'Max': '50',
             'LargeChange': '5', 'SmallChange': '2', 'Increment': '5', 'Range': '50', 'ClientWidth': '60', 'ClientHeight': '50', 'Left': '5', 'Top': '6',
             'MenuIndex': '0', 'TopIndex': '0', 'ItemIndex': '-1', 'PageIndex': '0', 'Copies': '2', 'FromPage': '2', 'ToPage': '3', 'MinPage': '1',
             'MaxPage': '9', 'FilterIndex': '2', 'MinFontSize': '8', 'MaxFontSize': '20', 'MinMarginLeft': '1', 'MinMarginTop': '1', 'MinMarginRight': '1',
             'MinMarginBottom': '1', 'MarginLeft': '2', 'MarginTop': '2', 'MarginRight': '2', 'MarginBottom': '2', 'PageWidth': '100', 'PageHeight': '200'}

# a body for one property, as it can be run; None: only that it compiles (it would wait for a user or leave the process)
OVERRIDE = {
    'TFont.Handle': "RB(o.Handle <> 0); o.Handle := o.Handle; RB(o.Handle <> 0);",
    'TFont.Name': "o.Name := 'Arial'; RS(o.Name);",
    # the brush keeps the bitmap it is given, it copies nothing: freed under it only after
    'TBrush.Bitmap': "RB(o.Bitmap = nil); x := TBitmap.Create; x.Width := 3; x.Height := 2; o.Bitmap := x; RB(o.Bitmap = x); RI(o.Bitmap.Width); o.Bitmap := nil; RB(o.Bitmap = nil); x.Free;|x: TBitmap;",
    'TCanvas.Handle': "RB(o.Handle <> 0); o.Handle := o.Handle; RB(o.Handle <> 0);",
    'TCanvas.Pixels': "o.Pixels[2, 3] := clRed; RI(o.Pixels[2, 3]); RI(o.Pixels[4, 4]);",
    'TCanvas.CopyMode': "o.CopyMode := 8913094; RI(o.CopyMode);",
    'TBitmap.Handle': "RB(o.Handle <> 0); x := TBitmap.Create; x.Handle := o.ReleaseHandle; RI(x.Width); x.Free;|x: TBitmap;",
    'TBitmap.Palette': "RB(o.Palette = 0); o.Palette := 0; RB(o.Palette = 0);",
    'TBitmap.TransparentColor': "o.Canvas.Pixels[0, 7] := clRed; RI(o.TransparentColor);",
    'TBitmap.Canvas': "RB(o.Canvas <> nil); o.Canvas.Pixels[1, 1] := clRed; RI(o.Canvas.Pixels[1, 1]);",
    'TBitmap.Monochrome': "o.Monochrome := True; RB(o.Monochrome); o.Monochrome := False; RB(o.Monochrome);",
    'TGraphic.Empty': "RB(o.Empty); o.Width := 1; o.Height := 1; RB(o.Empty);",
    'TGraphic.Height': "o.Height := 7; RI(o.Height);",
    'TGraphic.Width': "o.Width := 7; RI(o.Width);",
    'TGraphic.Modified': "o.Modified := True; RB(o.Modified); o.Modified := False; RB(o.Modified);",
    'TPicture.Bitmap': "RB(o.Bitmap <> nil); o.Bitmap.Width := 5; RI(o.Bitmap.Width); x := TBitmap.Create; x.Width := 9; o.Bitmap := x; x.Free; RI(o.Bitmap.Width);|x: TBitmap;",
    'TWinControl.Handle': "RB(o.Handle <> 0);",
    'TWinControl.Parent': "RB(o.Parent = f); o.Parent := nil; RB(o.Parent = nil); o.Parent := f; RB(o.Parent = f);",
    'TWinControl.Showing': "RB(o.Showing); f.Visible := False; RB(o.Showing);",
    'TWinControl.Controls': "x := TLabel.Create(f); x.Parent := o; RI(o.ControlCount); RB(o.Controls[0] = x); RB(o.Controls[5] = nil);|x: TLabel;",
    'TWinControl.ControlCount': "RI(o.ControlCount); x := TLabel.Create(f); x.Parent := o; RI(o.ControlCount);|x: TLabel;",
    'TWinControl.Brush': "RB(o.Brush <> nil); o.Brush.Color := clRed; RI(o.Brush.Color);",
    'TControl.Visible': "o.Visible := False; RB(o.Visible); o.Visible := True; RB(o.Visible);",
    'TForm.Visible': "RB(o.Visible); o.Visible := False; RB(o.Visible);",
    'TForm.Active': "RB(o.Active);",
    'TForm.ActiveControl': "RB(o.ActiveControl = nil); o.ActiveControl := nil; RB(o.ActiveControl = nil);",
    'TForm.ActiveOleControl': "RB(o.ActiveOleControl = nil); o.ActiveOleControl := nil; RB(o.ActiveOleControl = nil);",
    'TForm.FormStyle': "o.FormStyle := fsStayOnTop; RI(Ord(o.FormStyle)); o.FormStyle := fsNormal; RI(Ord(o.FormStyle));",
    'TForm.WindowState': "o.WindowState := wsNormal; RI(Ord(o.WindowState));",
    'TForm.BorderStyle': "o.BorderStyle := bsSingle; RI(Ord(o.BorderStyle)); o.BorderStyle := bsSizeable; RI(Ord(o.BorderStyle));",
    'TForm.ClientHandle': "RB(o.ClientHandle = 0);",
    'TForm.ActiveMDIChild': "RB(o.ActiveMDIChild = nil);",
    'TForm.MDIChildren': "RB(o.MDIChildren[0] = nil);",
    'TForm.MDIChildCount': "RI(o.MDIChildCount);",
    'TForm.Canvas': "RB(o.Canvas <> nil); RB(o.Canvas.Font <> nil);",
    'TForm.ModalResult': "o.ModalResult := mrOk; RI(o.ModalResult); o.ModalResult := 0; RI(o.ModalResult);",
    'TForm.PopupParent': "x := TForm.CreateNew(nil, 0); o.PopupParent := x; RB(o.PopupParent = x); o.PopupParent := nil; x.Free;|x: TForm;",
    'TForm.PixelsPerInch': "RB(o.PixelsPerInch > 0); o.PixelsPerInch := 120; RI(o.PixelsPerInch);",
    'TForm.Icon': "RB(o.Icon <> nil);",
    'TForm.Scaled': "o.Scaled := False; RB(o.Scaled); o.Scaled := True; RB(o.Scaled);",
    'TForm.TileMode': "o.TileMode := tbVertical; RI(Ord(o.TileMode));",
    'TForm.DropTarget': "o.DropTarget := True; RB(o.DropTarget); o.DropTarget := False; RB(o.DropTarget);",
    'TApplication.Handle': "RB(o.Handle <> 0); o.Handle := o.Handle; RB(o.Handle <> 0);",
    'TApplication.Active': "RB(o.Active = o.Active);",
    'TApplication.DialogHandle': "o.DialogHandle := o.DialogHandle; RI(o.DialogHandle);",
    'TApplication.ExeName': "RB(o.ExeName <> '');",
    'TApplication.MainForm': "RB(o.MainForm = nil);",
    'TApplication.Terminated': "RB(o.Terminated);",
    'TApplication.Icon': "RB(o.Icon <> nil);",
    'TApplication.Hint': "o.Hint := 'h1'; RS(o.Hint); o.Hint := '';",
    'TApplication.Title': "s := o.Title; o.Title := 't1'; RS(o.Title); o.Title := s;|s: string;",
    'TApplication.HelpFile': "o.HelpFile := 'a.hlp'; RS(o.HelpFile); o.HelpFile := '';",
    'TApplication.HintColor': "i := o.HintColor; o.HintColor := clRed; RI(o.HintColor); o.HintColor := i;|i: Integer;",
    'TApplication.HintPause': "i := o.HintPause; o.HintPause := 77; RI(o.HintPause); o.HintPause := i;|i: Integer;",
    'TApplication.HintShortPause': "i := o.HintShortPause; o.HintShortPause := 77; RI(o.HintShortPause); o.HintShortPause := i;|i: Integer;",
    'TApplication.HintHidePause': "i := o.HintHidePause; o.HintHidePause := 77; RI(o.HintHidePause); o.HintHidePause := i;|i: Integer;",
    'TApplication.ShowHint': "b := o.ShowHint; o.ShowHint := not b; RB(o.ShowHint = not b); o.ShowHint := b;|b: Boolean;",
    'TApplication.ShowMainForm': "b := o.ShowMainForm; o.ShowMainForm := not b; RB(o.ShowMainForm = not b); o.ShowMainForm := b;|b: Boolean;",
    'TApplication.UpdateFormatSettings': "b := o.UpdateFormatSettings; o.UpdateFormatSettings := not b; RB(o.UpdateFormatSettings = not b); o.UpdateFormatSettings := b;|b: Boolean;",
    'TCustomLabel.Canvas': "RB(o.Canvas <> nil);",
    'TCustomComboBox.Canvas': "RB(o.Canvas <> nil);",
    'TCustomListBox.Canvas': "RB(o.Canvas <> nil);",
    'TCustomComboBox.DroppedDown': "RB(o.DroppedDown); o.DroppedDown := False; RB(o.DroppedDown);",
    'TCustomComboBox.Items': "o.Items.Add('a'); o.Items.Add('b'); RI(o.Items.Count); x := TStringList.Create; x.Add('z'); o.Items := x; x.Free; RI(o.Items.Count); RS(o.Items[0]);|x: TStringList;",
    'TCustomComboBox.ItemIndex': "o.Items.Add('a'); o.Items.Add('b'); o.ItemIndex := 1; RI(o.ItemIndex); o.ItemIndex := -1; RI(o.ItemIndex); o.ItemIndex := 9; RI(o.ItemIndex);",
    'TCustomComboBox.SelLength': "TComboBox(o).Text := 'abcdef'; o.SelStart := 1; o.SelLength := 2; RI(o.SelLength);",
    'TCustomComboBox.SelStart': "TComboBox(o).Text := 'abcdef'; o.SelStart := 3; RI(o.SelStart);",
    'TCustomComboBox.SelText': "TComboBox(o).Text := 'abcdef'; o.SelStart := 1; o.SelLength := 2; RS(o.SelText); o.SelText := 'XY'; RS(TComboBox(o).Text);",
    'TCustomEdit.Modified': "RB(o.Modified); o.Modified := True; RB(o.Modified); o.Modified := False; RB(o.Modified);",
    'TCustomEdit.SelLength': "o.Text := 'abcdef'; o.SelStart := 1; o.SelLength := 2; RI(o.SelLength);",
    'TCustomEdit.SelStart': "o.Text := 'abcdef'; o.SelStart := 3; RI(o.SelStart);",
    'TCustomEdit.SelText': "o.Text := 'abcdef'; o.SelStart := 1; o.SelLength := 2; RS(o.SelText); o.SelText := 'XY'; RS(o.Text);",
    'TCustomEdit.Text': "o.Text := 'abc'; RS(o.Text); o.Text := ''; RS(o.Text);",
    'TCustomMemo.Lines': "o.Lines.Add('a'); o.Lines.Add('b'); RI(o.Lines.Count); x := TStringList.Create; x.Add('z'); o.Lines := x; x.Free; RI(o.Lines.Count); RS(o.Lines[0]);|x: TStringList;",
    'TCustomListBox.Items': "o.Items.Add('a'); RI(o.Items.Count); x := TStringList.Create; x.Add('z'); x.Add('y'); o.Items := x; x.Free; RI(o.Items.Count); RS(o.Items[1]);|x: TStringList;",
    'TCustomListBox.ItemIndex': "o.Items.Add('a'); o.Items.Add('b'); o.ItemIndex := 1; RI(o.ItemIndex); o.ItemIndex := -1; RI(o.ItemIndex);",
    'TCustomListBox.SelCount': "RI(o.SelCount); TListBox(o).MultiSelect := True; o.Items.Add('a'); o.Items.Add('b'); o.Selected[1] := True; RI(o.SelCount);",
    'TCustomListBox.Selected': "o.Items.Add('a'); o.Items.Add('b'); o.Selected[1] := True; RB(o.Selected[1]); RB(o.Selected[0]); o.Selected[1] := False; RB(o.Selected[1]);",
    'TCustomListBox.TopIndex': "o.Items.Add('a'); o.Items.Add('b'); o.TopIndex := 1; RI(o.TopIndex);",
    'TEdit.PasswordChar': "o.PasswordChar := '*'; RC(o.PasswordChar); o.PasswordChar := #0; RI(Ord(o.PasswordChar));",
    'TButton.Style': "o.Style := bsCommandLink; RI(Ord(o.Style));",
    'TButton.CommandLinkHint': "o.CommandLinkHint := 'h'; RS(o.CommandLinkHint);",
    'TBitBtn.Style': "o.Style := bsNew; RI(Ord(o.Style));",
    'TBitBtn.Kind': "o.Kind := bkOK; RI(Ord(o.Kind)); RI(o.ModalResult); o.Kind := bkCustom; RI(Ord(o.Kind));",
    'TCheckBox.State': "o.AllowGrayed := True; o.State := cbGrayed; RI(Ord(o.State)); RB(o.Checked); o.State := cbChecked; RB(o.Checked);",
    'TNotebook.ActivePage': "RS(o.ActivePage); o.Pages.Add('second'); o.ActivePage := 'second'; RS(o.ActivePage); RI(o.PageIndex);",
    'TNotebook.PageIndex': "o.Pages.Add('second'); o.PageIndex := 1; RI(o.PageIndex); o.PageIndex := 7; RI(o.PageIndex);",
    'TNotebook.Pages': "RI(o.Pages.Count); o.Pages.Add('second'); RI(o.Pages.Count); RS(o.Pages[1]);",
    'TPage.Caption': "o.Caption := 'c1'; RS(o.Caption);",
    'THeader.SectionWidth': "o.Sections.Add('a'); o.Sections.Add('b'); o.SectionWidth[1] := 44; RI(o.SectionWidth[1]); RI(o.SectionWidth[0]);",
    'THeader.Sections': "o.Sections.Add('a'); RI(o.Sections.Count); x := TStringList.Create; x.Add('z'); x.Add('y'); o.Sections := x; x.Free; RI(o.Sections.Count);|x: TStringList;",
    'TRadioGroup.Items': "o.Items.Add('a'); o.Items.Add('b'); RI(o.Items.Count); x := TStringList.Create; x.Add('z'); o.Items := x; x.Free; RI(o.Items.Count);|x: TStringList;",
    'TRadioGroup.ItemIndex': "o.Items.Add('a'); o.Items.Add('b'); o.ItemIndex := 1; RI(o.ItemIndex); o.ItemIndex := -1; RI(o.ItemIndex);",
    'TPanel.Locked': "o.Locked := True; RB(o.Locked); o.Locked := False; RB(o.Locked);",
    'TPanel.BevelKind': "o.BevelKind := bkTile; RI(Ord(o.BevelKind));",
    'TImage.Canvas': "RB(o.Canvas <> nil); RI(o.Canvas.Pixels[0, 0]);",
    'TPaintBox.Canvas': "RB(o.Canvas <> nil);",
    'TSpeedButton.Glyph': "x := TBitmap.Create; x.Width := 3; x.Height := 2; o.Glyph := x; x.Free; RI(o.Glyph.Width);|x: TBitmap;",
    'TSpeedButton.Down': "o.GroupIndex := 1; o.AllowAllUp := True; o.Down := True; RB(o.Down); o.Down := False; RB(o.Down);",
    'TMenu.Items': "RB(o.Items <> nil); RI(o.Items.Count);",
    'TMenu.Images': "RB(o.Images = nil); o.Images := nil; RB(o.Images = nil);",
    'TMenu.Handle': "RB(o.Handle <> 0);",
    'TMenu.WindowHandle': "RI(o.WindowHandle); o.WindowHandle := f.Handle; RB(o.WindowHandle = f.Handle); o.WindowHandle := 0;",
    'TMenu.AutoHotkeys': "o.AutoHotkeys := maManual; RI(Ord(o.AutoHotkeys));",
    'TMenu.AutoLineReduction': "o.AutoLineReduction := maManual; RI(Ord(o.AutoLineReduction)); o.AutoLineReduction := maAutomatic; RI(Ord(o.AutoLineReduction));",
    'TMenu.OwnerDraw': "o.OwnerDraw := True; RB(o.OwnerDraw); o.OwnerDraw := False; RB(o.OwnerDraw);",
    'TMenu.BiDiMode': "o.BiDiMode := bdRightToLeft; RI(Ord(o.BiDiMode));",
    'TMainMenu.AutoMerge': "o.AutoMerge := True; RB(o.AutoMerge); o.AutoMerge := False; RB(o.AutoMerge);",
    'TPopupMenu.PopupComponent': "RB(o.PopupComponent = nil); o.PopupComponent := f; RB(o.PopupComponent = f);",
    'TPopupMenu.HelpContext': "o.HelpContext := 70000; RI(o.HelpContext);",
    'TPopupMenu.TrackButton': "o.TrackButton := tbLeftButton; RI(Ord(o.TrackButton));",
    'TPopupMenu.Alignment': "o.Alignment := paRight; RI(Ord(o.Alignment));",
    'TPopupMenu.MenuAnimation': "o.MenuAnimation := [maNone]; RB(maNone in o.MenuAnimation); RB(maLeftToRight in o.MenuAnimation);",
    'TPopupList.Window': "RB(o.Window <> 0);",
    'TMenuItem.Command': "RB(o.Command <> 12345);",
    'TMenuItem.Handle': "RB(o.Handle <> 0);",
    'TMenuItem.Count': "RI(o.Count); x := TMenuItem.Create(f); o.Add(x); RI(o.Count);|x: TMenuItem;",
    'TMenuItem.Items': "x := TMenuItem.Create(f); x.Caption := 'c1'; o.Add(x); RB(o.Items[0] = x); RS(o.Items[0].Caption); try RB(o.Items[1] = nil); except RN('!'); end;|x: TMenuItem;",
    'TMenuItem.MenuIndex': "RI(o.MenuIndex); x := TMenuItem.Create(f); y := TMenuItem.Create(f); o.Add(x); o.Add(y); y.MenuIndex := 0; RI(y.MenuIndex); RI(x.MenuIndex);|x, y: TMenuItem;",
    'TMenuItem.Parent': "RB(o.Parent = nil); x := TMenuItem.Create(f); o.Add(x); RB(x.Parent = o);|x: TMenuItem;",
    'TMenuItem.Action': "RB(o.Action = nil); o.Action := nil; RB(o.Action = nil);",
    'TMenuItem.AutoHotkeys': "o.AutoHotkeys := maManual; RI(Ord(o.AutoHotkeys)); o.AutoHotkeys := maParent; RI(Ord(o.AutoHotkeys));",
    'TMenuItem.AutoLineReduction': "o.AutoLineReduction := maManual; RI(Ord(o.AutoLineReduction)); o.AutoLineReduction := maParent; RI(Ord(o.AutoLineReduction));",
    'TMenuItem.Bitmap': "RB(o.Bitmap <> nil); x := TBitmap.Create; x.Width := 16; x.Height := 16; o.Bitmap := x; x.Free; RI(o.Bitmap.Width);|x: TBitmap;",
    'TMenuItem.SubMenuImages': "RB(o.SubMenuImages = nil); o.SubMenuImages := nil; RB(o.SubMenuImages = nil);",
    'TCommonDialog.Handle': "RI(o.Handle);",
    'TOpenDialog.Files': "RI(o.Files.Count);",
    'TOpenDialog.HistoryList': "x := TStringList.Create; x.Add('z'); o.HistoryList := x; RI(o.HistoryList.Count); RS(o.HistoryList[0]); x.Free;|x: TStringList;",
    'TOpenDialog.FileName': "o.FileName := 'c:\\x.txt'; RS(o.FileName);",
    'TOpenDialog.Options': "o.Options := [ofReadOnly]; RB(ofReadOnly in o.Options); RB(ofHideReadOnly in o.Options);",
    'TOpenDialog.OptionsEx': "o.OptionsEx := [ofExNoPlacesBar]; RB(ofExNoPlacesBar in o.OptionsEx);",
    'TColorDialog.CustomColors': "x := TStringList.Create; x.Add('ColorA=FFFF'); o.CustomColors := x; x.Free; RI(o.CustomColors.Count);|x: TStringList;",
    'TFindDialog.Position': "p.X := 3; p.Y := 4; o.Position := p; p := o.Position; RI(p.X); RI(p.Y);|p: TPoint;",
    'TFindDialog.Left': "o.Left := 3; RI(o.Left);",
    'TFindDialog.Top': "o.Top := 4; RI(o.Top);",
    'TPageSetupDialog.PageSetupDlgRec': None,
    'TDragObject.DragPos': "p.X := 3; p.Y := 4; o.DragPos := p; p := o.DragPos; RI(p.X); RI(p.Y);|p: TPoint;",
    'TDragObject.DragTargetPos': "p.X := 3; p.Y := 4; o.DragTargetPos := p; p := o.DragTargetPos; RI(p.X); RI(p.Y);|p: TPoint;",
    'TDragObject.DragHandle': "o.DragHandle := 5; RI(o.DragHandle);",
    'TDragObject.Cancelling': "o.Cancelling := True; RB(o.Cancelling); o.Cancelling := False; RB(o.Cancelling);",
    'TDragObject.MouseDeltaX': "RF(o.MouseDeltaX);",
    'TDragObject.MouseDeltaY': "RF(o.MouseDeltaY);",
    'TControlScrollBar.Kind': "RI(Ord(o.Kind));",
    'TControlScrollBar.ScrollPos': "RI(o.ScrollPos);",
    'TControlScrollBar.Margin': "o.Margin := 4; RI(o.Margin);",
    'TSizeConstraints.MaxHeight': "o.MaxHeight := 90; RI(o.MaxHeight);",
}
# what is declared and cannot be read back the same way in Delphi; reason in the report
SKIP = {
    'TPageSetupDialog.PageSetupDlgRec',
}
# guards of single properties, from the builds of the old compilers
GUARD = {
    'TButton.Style': 'HOSTXE2UP', 'TButton.CommandLinkHint': 'HOSTXE2UP', 'TButton.ElevationRequired': 'HOSTXE2UP',
    'TForm.PopupMode': 'HOST10UP', 'TForm.PopupParent': 'HOST10UP',
    'TControl.StyleElements': 'HOSTXE2UP', 'TControl.StyleName': 'HOST11UP',
}
DROPPED = 'BUG: the import declares this member with a type nothing declares, so the compiler drops it without a word: '
# known faults of single members (TCustomImageList's members are imported now: ImgList's class is bare)
KNOWN = {}

# the methods: class, name of the test, statements (| separates extra declarations), guard
METHODS = [
    # TCanvas: draw into a bitmap, read a pixel
    ('TCanvas', 'Arc', "o.Arc(1, 1, 18, 18, 18, 9, 1, 9); RI(o.Pixels[9, 1]);"),
    ('TCanvas', 'Chord', "o.Chord(1, 1, 18, 18, 18, 9, 1, 9); RI(o.Pixels[9, 1]);"),
    ('TCanvas', 'Draw', "x := TBitmap.Create; x.Width := 4; x.Height := 4; x.Canvas.Pixels[1, 1] := clRed; o.Draw(5, 5, x); RI(o.Pixels[6, 6]); x.Free;|x: TBitmap;"),
    ('TCanvas', 'Ellipse', "o.Ellipse(1, 1, 18, 18); RI(o.Pixels[9, 1]);"),
    ('TCanvas', 'FillRect', "o.Brush.Color := clRed; r.Left := 2; r.Top := 2; r.Right := 6; r.Bottom := 6; o.FillRect(r); RI(o.Pixels[3, 3]); RI(o.Pixels[7, 7]);|r: TRect;"),
    ('TCanvas', 'LineTo', "o.MoveTo(0, 5); o.LineTo(10, 5); RI(o.Pixels[4, 5]);"),
    ('TCanvas', 'MoveTo', "o.Pen.Color := clRed; o.MoveTo(3, 3); o.LineTo(3, 9); RI(o.Pixels[3, 5]);"),
    ('TCanvas', 'Pie', "o.Pie(1, 1, 18, 18, 18, 9, 1, 9); RI(o.Pixels[9, 1]);"),
    ('TCanvas', 'Rectangle', "o.Pen.Color := clRed; o.Rectangle(1, 1, 8, 8); RI(o.Pixels[1, 4]);"),
    ('TCanvas', 'Refresh', "o.Refresh; RI(o.CopyMode);"),
    ('TCanvas', 'RoundRect', "o.Pen.Color := clRed; o.RoundRect(1, 1, 18, 18, 3, 3); RI(o.Pixels[9, 1]);"),
    ('TCanvas', 'TextHeight', "RB(o.TextHeight('abc') > 0); RI(o.TextHeight(''));"),
    ('TCanvas', 'TextWidth', "RB(o.TextWidth('abc') > 0); RI(o.TextWidth(''));"),
    ('TCanvas', 'TextOut', "o.Font.Color := clRed; o.TextOut(0, 0, 'WWW'); RB(o.Pixels[0, 0] = o.Pixels[0, 0]);"),
    ('TCanvas', 'FloodFill', "o.Brush.Color := clRed; o.FloodFill(1, 1, clWhite, fsSurface); RI(o.Pixels[1, 1]); o.FloodFill(1, 1, clBlue, fsBorder); RI(o.Pixels[1, 1]);"),
    ('TCanvas', 'Brush, Font, Pen', "o.Brush.Color := clRed; RI(o.Brush.Color); o.Font.Size := 11; RI(o.Font.Size); o.Pen.Width := 2; RI(o.Pen.Width);"),
    # TGraphic and TBitmap
    ('TBitmap', 'LoadFromFile, SaveToFile', "o.Canvas.Pixels[1, 1] := clRed; o.SaveToFile(HVTemp('m.bmp')); x := TBitmap.Create; x.LoadFromFile(HVTemp('m.bmp')); RI(x.Width); RI(x.Canvas.Pixels[1, 1]); x.Free;|x: TBitmap;"),
    ('TBitmap', 'LoadFromFile of no file', "o.LoadFromFile(HVTemp('none.bmp')); RN('loaded');"),
    ('TBitmap', 'LoadFromStream, SaveToStream', "m := TMemoryStream.Create; o.SaveToStream(m); RB(m.Size > 0); m.Position := 0; x := TBitmap.Create; x.LoadFromStream(m); RI(x.Height); x.Free; m.Free;|m: TMemoryStream; x: TBitmap;"),
    ('TBitmap', 'Dormant', "o.Dormant; RI(o.Width);"),
    ('TBitmap', 'FreeImage', "o.FreeImage; RI(o.Width);"),
    ('TBitmap', 'ReleaseHandle', "h := o.ReleaseHandle; RB(h <> 0); RB(o.Empty);|h: HBITMAP;"),
    ('TBitmap', 'ReleasePalette', "RB(o.ReleasePalette = 0);"),
    ('TBitmap', 'LoadFromResourceName of no resource', "o.LoadFromResourceName(HVInst, 'NOSUCH'); RN('loaded');"),
    ('TBitmap', 'LoadFromResourceID of no resource', "o.LoadFromResourceID(HVInst, 32000); RN('loaded');"),
    ('TBitmap', 'SaveToClipboardFormat, LoadFromClipboardFormat', "o.Canvas.Pixels[1, 1] := clRed; fm := 0; d := 0; pl := 0; o.SaveToClipboardFormat(fm, d, pl); RI(fm); RB(d <> 0); x := TBitmap.Create; x.LoadFromClipboardFormat(fm, d, pl); RI(x.Width); x.Free;|fm: Word; d: THandle; pl: HPALETTE; x: TBitmap;"),
    # TControl
    ('TControl', 'BringToFront, SendToBack', "o.BringToFront; o.SendToBack; RI(f.ControlCount);"),
    ('TControl', 'Hide, Show', "o.Hide; RB(o.Visible); o.Show; RB(o.Visible);"),
    ('TControl', 'Invalidate, Refresh, Repaint, Update', "o.Invalidate; o.Refresh; o.Repaint; o.Update; RB(o.Visible);"),
    ('TControl', 'SetBounds', "o.SetBounds(1, 2, 33, 44); RI(o.Left); RI(o.Top); RI(o.Width); RI(o.Height);"),
    ('TControl', 'Dragging, BeginDrag, EndDrag', "RB(o.Dragging); o.EndDrag(False); RB(o.Dragging); o.BeginDrag(False); RB(o.Dragging); o.EndDrag(False); RB(o.Dragging);"),
    ('TControl', 'HasParent', "RB(o.HasParent); o.Parent := nil; RB(o.HasParent);"),
    ('TControl', 'ClientToScreen, ScreenToClient', "p.X := 5; p.Y := 6; q := o.ScreenToClient(o.ClientToScreen(p)); RI(q.X); RI(q.Y);|p, q: TPoint;"),
    ('TControl', 'GetTextLen', "TPanel(o).Caption := 'abc'; RI(o.GetTextLen);"),
    ('TControl', 'Perform', "RI(o.Perform(0, 0, 0));"),
    ('TControl', 'GetTextBuf', "TPanel(o).Caption := 'abc'; s := 'xxxxxxxxxx' + TPanel(o).Caption; RI(o.GetTextBuf(PChar(s), 10)); RS(Copy(s, 1, 3));|s: string;"),
    ('TControl', 'SetTextBuf', "o.SetTextBuf('xyz'); RS(TPanel(o).Caption);"),
    # TWinControl
    ('TWinControl', 'CanFocus, Focused', "RB(o.CanFocus); RB(o.Focused);"),
    ('TWinControl', 'HandleAllocated, HandleNeeded', "o.HandleNeeded; RB(o.HandleAllocated);"),
    ('TWinControl', 'EnableAlign, DisableAlign, Realign', "o.DisableAlign; o.EnableAlign; o.Realign; RB(o.HandleAllocated);"),
    ('TWinControl', 'InsertControl, RemoveControl', "x := TLabel.Create(f); o.InsertControl(x); RI(o.ControlCount); o.RemoveControl(x); RI(o.ControlCount);|x: TLabel;"),
    ('TWinControl', 'ScaleBy', "o.Width := 100; o.ScaleBy(2, 1); RI(o.Width);"),
    ('TWinControl', 'ScrollBy', "x := TLabel.Create(f); x.Parent := o; x.Left := 3; o.ScrollBy(2, 0); RI(x.Left);|x: TLabel;"),
    ('TWinControl', 'PaintTo', "x := TBitmap.Create; x.Width := 5; x.Height := 5; o.PaintTo(x.Canvas.Handle, 0, 0); RI(x.Width); x.Free;|x: TBitmap;"),
    ('TWinControl', 'SetFocus refused on a hidden form', "o.SetFocus; RN('focused');"),
    ('TWinControl', 'ContainsControl', "x := TLabel.Create(f); RB(o.ContainsControl(x)); x.Parent := o; RB(o.ContainsControl(x));|x: TLabel;"),
    ('TWinControl', 'UpdateControlState', "o.UpdateControlState; RB(o.Showing);"),
    ('TWinControl', 'HelpContext', "o.HelpContext := 70000; RI(o.HelpContext);"),
    # TForm
    ('TForm', 'Close, Hide', "o.Close; RB(o.Visible); o.Hide; RB(o.Visible);"),
    ('TForm', 'Release', "o.Release; RB(o.Visible);"),
    ('TForm', 'ArrangeIcons, Cascade, Next, Previous, Tile', "o.ArrangeIcons; o.Cascade; o.Next; o.Previous; o.Tile; RB(o.Visible);"),
    ('TForm', 'SendCancelMode', "o.SendCancelMode(nil); RB(o.Visible);"),
    ('TForm', 'CloseQuery', "RB(o.CloseQuery);"),
    ('TForm', 'SetFocusedControl', "x := TPanel.Create(o); x.Parent := o; RB(o.SetFocusedControl(x)); RB(o.ActiveControl = x); o.DefocusControl(x, False); RB(o.ActiveControl = x); o.FocusControl(x); RB(o.ActiveControl = x);|x: TPanel;"),
    # TScrollingWinControl
    ('TScrollingWinControl', 'ScrollInView', "x := TPanel.Create(f); x.Parent := o; o.ScrollInView(x); RI(x.Left);|x: TPanel;"),
    # TApplication
    ('TApplication', 'BringToFront is declared', None),
    ('TApplication', 'ProcessMessages', "o.ProcessMessages; RB(o.Terminated);"),
    ('TApplication', 'ControlDestroyed', "o.ControlDestroyed(nil); RB(o.Terminated);"),
    ('TApplication', 'CancelHint, HideHint', "o.CancelHint; o.HideHint; RB(o.Terminated);"),
    ('TApplication', 'Initialize', "o.Initialize; RB(o.Terminated);"),
    ('TApplication', 'NormalizeTopMosts, RestoreTopMosts', "o.NormalizeTopMosts; o.RestoreTopMosts; RB(o.Terminated);"),
    ('TApplication', 'CreateHandle', "o.CreateHandle; RB(o.Handle <> 0);"),
    ('TApplication', 'HelpCommand, HelpContext, HelpJump without a viewer', "RB(o.HelpFile = '');"),
    # TCustomEdit
    ('TCustomEdit', 'Clear', "o.Text := 'abc'; o.Clear; RS(o.Text);"),
    ('TCustomEdit', 'GetSelTextBuf', "o.Text := 'abcdef'; o.SelStart := 1; o.SelLength := 3; s := 'xxxxxxxxxx' + o.Text; RI(o.GetSelTextBuf(PChar(s), 10)); RS(Copy(s, 1, 3));|s: string;"),
    ('TCustomEdit', 'SetSelTextBuf', "o.Text := 'abcdef'; o.SelStart := 1; o.SelLength := 3; o.SetSelTextBuf('X'); RS(o.Text);"),
    ('TCustomEdit', 'ClearSelection', "o.Text := 'abc'; o.SelStart := 1; o.SelLength := 1; o.ClearSelection; RS(o.Text);"),
    ('TCustomEdit', 'SelectAll', "o.Text := 'abc'; o.SelectAll; RI(o.SelLength);"),
    ('TCustomComboBox', 'Clear', "o.Items.Add('a'); TComboBox(o).Text := 'abc'; o.Clear; RI(o.Items.Count); RS(TComboBox(o).Text);"),
    ('TCustomComboBox', 'SelectAll', "TComboBox(o).Text := 'abc'; o.SelectAll; RI(o.SelLength);"),
    ('TCustomListBox', 'Clear', "o.Items.Add('a'); o.Clear; RI(o.Items.Count);"),
    ('TCustomListBox', 'ItemAtPos, ItemRect', "o.Items.Add('a'); p.X := 1; p.Y := 1; RI(o.ItemAtPos(p, True)); r := o.ItemRect(0); RB(r.Bottom > r.Top);|p: TPoint; r: TRect;"),
    ('TScrollBar', 'SetParams', "o.SetParams(3, 1, 10); RI(o.Position); RI(o.Min); RI(o.Max);"),
    ('TShape', 'StyleChanged', "o.StyleChanged(nil); RI(Ord(o.Shape));"),
    # the menus
    ('TMenu', 'DispatchCommand, DispatchPopup', "RB(o.DispatchCommand(0)); RB(o.DispatchPopup(0));"),
    ('TMenu', 'FindItem', "x := TMenuItem.Create(f); o.Items.Add(x); RB(o.FindItem(x.Command, fkCommand) = x); RB(o.FindItem(30000, fkCommand) = nil);|x: TMenuItem;"),
    ('TMenu', 'GetHelpContext', "x := TMenuItem.Create(f); x.HelpContext := 7; o.Items.Add(x); RI(o.GetHelpContext(x.Command, False));|x: TMenuItem;"),
    ('TMenu', 'IsRightToLeft', "RB(o.IsRightToLeft);"),
    ('TMenu', 'ParentBiDiModeChanged', "o.ParentBiDiModeChanged(f); o.ParentBiDiMode := False; RB(o.ParentBiDiMode); o.ParentBiDiMode := True; RB(o.ParentBiDiMode);"),
    ('TMainMenu', 'Merge, Unmerge', "x := TMainMenu.Create(f); o.Merge(x); o.Unmerge(x); RI(o.Items.Count);|x: TMainMenu;"),
    ('TMainMenu', 'SetOle2MenuHandle', "o.SetOle2MenuHandle(0); RI(o.Items.Count);"),
    ('TMenuItem', 'InitiateAction', "o.InitiateAction; RB(o.Enabled);"),
    ('TMenuItem', 'Insert, Delete, Clear', "x := TMenuItem.Create(f); y := TMenuItem.Create(f); o.Insert(0, x); o.Insert(0, y); RI(o.IndexOf(x)); o.Delete(0); RI(o.Count); o.Clear; RI(o.Count);|x, y: TMenuItem;"),
    ('TMenuItem', 'Click', "o.Click; RB(o.Enabled);"),
    ('TMenuItem', 'Find', "x := TMenuItem.Create(f); x.Caption := 'abc'; o.Add(x); RB(o.Find('abc') = x); RB(o.Find('nope') = nil);|x: TMenuItem;"),
    ('TMenuItem', 'IsLine', "RB(o.IsLine); o.Caption := '-'; RB(o.IsLine);"),
    ('TMenuItem', 'GetImageList', "RB(o.GetImageList = nil);"),
    ('TMenuItem', 'GetParentComponent, HasParent', "RB(o.HasParent); RB(o.GetParentComponent = nil); x := TMainMenu.Create(f); x.Items.Add(o); RB(o.HasParent); RB(o.GetParentComponent = x);|x: TMainMenu;"),
    ('TMenuItem', 'GetParentMenu', "RB(o.GetParentMenu = nil); x := TMainMenu.Create(f); x.Items.Add(o); RB(o.GetParentMenu = x);|x: TMainMenu;"),
    ('TMenuItem', 'NewTopLine, NewBottomLine', "RI(o.NewTopLine); RI(o.NewBottomLine); RI(o.Count);"),
    ('TMenuItem', 'InsertNewLineBefore, InsertNewLineAfter', "x := TMenuItem.Create(f); o.Add(x); RI(o.InsertNewLineBefore(x)); RI(o.InsertNewLineAfter(x)); RI(o.Count);|x: TMenuItem;"),
    ('TMenuItem', 'Add, Remove', "x := TMenuItem.Create(f); o.Add(x); RI(o.Count); o.Remove(x); RI(o.Count);|x: TMenuItem;"),
    ('TMenuItem', 'RethinkHotkeys, RethinkLines', "x := TMenuItem.Create(f); x.Caption := 'abc'; o.Add(x); RB(o.RethinkHotkeys); RB(o.RethinkLines);|x: TMenuItem;"),
    ('TPopupList', 'Add, Remove', "x := TPopupMenu.Create(nil); o.Add(x); o.Remove(x); x.Free; RB(o.Window <> 0);|x: TPopupMenu;"),
    ('TDragObject', 'HideDragImage, ShowDragImage', "o.HideDragImage; o.ShowDragImage; RB(o.Cancelling);"),
    ('TDragObject', 'GetName', "RB(o.GetName <> '');"),
    ('TDragObject', 'Instance', "RB(o.Instance <> 0);"),
    ('TDragObject', 'Assign', "x := TDragObject.Create; o.DragHandle := 5; x.Assign(o); RI(x.DragHandle); x.Free;|x: TDragObject;"),
    ('TSizeConstraints', 'Create with its control', "x := TSizeConstraints.Create(f); x.MaxWidth := 5; RI(x.MaxWidth); x.Free;|x: TSizeConstraints;"),
    # routines of the menu unit
    ('TMenuItem', 'NewItem, NewLine', "x := NewItem('c1', 0, False, True, nil, 70000, 'n1'); RS(x.Caption); RI(x.HelpContext); y := NewLine; RB(y.IsLine); o.Add(x); o.Add(y);|x, y: TMenuItem;"),
    ('TMenuItem', 'NewSubMenu', "x := NewSubMenu('c1', 7, 'n1', [NewItem('c2', 0, False, True, nil, 0, 'n2')], True); RI(x.Count); RS(x.Items[0].Caption); o.Add(x);|x: TMenuItem;"),
    ('TMenuItem', 'NewMenu, NewPopupMenu', "m := NewMenu(f, 'mm1', [NewItem('c2', 0, False, True, nil, 0, 'n2')]); RI(m.Items.Count); q := NewPopupMenu(f, 'mm2', paLeft, True, [NewItem('c3', 0, False, True, nil, 0, 'n3')]); RI(q.Items.Count);|m: TMainMenu; q: TPopupMenu;"),
    ('TMenuItem', 'ShortCut, ShortCutToKey, ShortCutToText, TextToShortCut', "w := ShortCut(65, [ssCtrl]); RI(w); ShortCutToKey(w, k, st); RI(k); RB(ssCtrl in st); RS(ShortCutToText(w)); RI(TextToShortCut('Ctrl+A'));|w: Word; k: Word; st: TShiftState;"),
    ('TMenuItem', 'DrawMenuItem', "x := TBitmap.Create; x.Width := 40; x.Height := 40; r.Left := 0; r.Top := 0; r.Right := 40; r.Bottom := 20; o.Caption := 'c1'; DrawMenuItem(o, x.Canvas, r, []); RI(x.Width); x.Free;|x: TBitmap; r: TRect;"),
]
METHOD_GUARD = {
    'TCanvas.Refresh': None,
}
# compile only: it would wait for a user or end the process's message loop
DECLARED = [
    ('TForm', 'Show', 'o.Show;'), ('TForm', 'ShowModal', 'RI(o.ShowModal);'), ('TForm', 'Print', 'o.Print;'),
    ('TApplication', 'Run', 'o.Run;'), ('TApplication', 'HandleMessage', 'o.HandleMessage;'), ('TApplication', 'Terminate', 'o.Terminate;'),
    ('TApplication', 'Minimize, Restore', 'o.Minimize; o.Restore;'), ('TApplication', 'BringToFront', 'o.BringToFront;'),
    ('TApplication', 'MessageBox', "RI(o.MessageBox('a', 'b', 0));"), ('TApplication', 'HelpCommand', "RB(o.HelpCommand(0, 0));"),
    ('TApplication', 'HelpContext', "RB(o.HelpContext(0));"), ('TApplication', 'HelpJump', "RB(o.HelpJump('a'));"),
    ('TPopupMenu', 'Popup', 'o.Popup(0, 0);'),
    ('TCustomEdit', 'CopyToClipboard, CutToClipboard, PasteFromClipboard', 'o.CopyToClipboard; o.CutToClipboard; o.PasteFromClipboard;'),
    ('TCommonDialog', 'Execute', 'RB(o.Execute);'), ('TFindDialog', 'CloseDialog', 'o.CloseDialog;'),
    ('TPageSetupDialog', 'GetDefaults', 'RB(o.GetDefaults);'),
]
# the type of a variable a test declares in the script only, where Delphi's differs
ROUTINE_DECLARED = [
    "RI(MessageDlg('a', mtInformation, [mbOK], 0));",
    "RI(MessageDlgPos('a', mtInformation, [mbOK], 0, 1, 1));",
    "RI(MessageDlgPosHelp('a', mtInformation, [mbOK], 0, 1, 1, 'h'));",
    "ShowMessage('a');",
    "ShowMessagePos('a', 1, 1);",
    "RS(InputBox('a', 'b', 'c'));",
]

HANDLER_EVENTS = {}
PAS_KEYWORDS = {}


def pas_str(s):
    if s == '':
        return "''"
    parts = []
    cur = ''
    for ch in s:
        o = ord(ch)
        if o < 32 or o > 126:
            if cur:
                parts.append("'" + cur + "'")
                cur = ''
            parts.append(f'#{o}')
        else:
            cur += "''" if ch == "'" else ch
            if len(cur) >= 180:
                parts.append("'" + cur + "'")
                cur = ''
    if cur:
        parts.append("'" + cur + "'")
    lines = []
    line = ''
    for p in parts:
        if len(line) + len(p) > 200:
            lines.append(line)
            line = ''
        line += (' + ' if line else '') + p
    lines.append(line)
    return ' +\n    '.join(lines)


class Gen:
    def __init__(self):
        self.tests = []
        self.compile_only = []
        self.compile_only_known = []

    def both(self, name, decl_s, decl_d, setup, stmts, teardown, form, guard=None, known=None):
        fv = 'f: TForm;' if form else ''
        decl_s = 'var ' + decl_s + ' ' + fv
        decl_d = 'var ' + decl_d + ' ' + fv
        inner = '    ' + setup + '\n    try\n      ' + stmts + '\n    except\n      RN(\'!\');\n    end;'
        if teardown:
            inner = '    try\n  ' + inner + '\n    finally\n      ' + teardown + '\n    end;'
        if form:
            body = "  f := TForm.CreateNew(nil, 0);\n  try\n" + inner + "\n  finally\n    f.Free;\n  end;"
        else:
            body = inner
        self.tests.append(dict(kind='B', name=name, decl_s=decl_s, decl_d=decl_d, body=body, guard=guard, known=known))

    def script_only(self, name, src, want, guard=None, known=None):
        self.tests.append(dict(kind='S', name=name, src=src, want=want, guard=guard, known=known))


def maker(cls):
    m = MAKE.get(cls)
    if m is None:
        m = ctl(cls)
    con, setup, form = m[0], m[1], m[2]
    teardown = m[3] if len(m) > 3 else ''
    extra = m[4] if len(m) > 4 else ''
    return con, setup, form, teardown, extra


def enum_members(types, t):
    d = types.get(t.upper())
    if not d or not d.strip().startswith('('):
        return None
    return [x.strip() for x in d.strip().strip('()').split(',') if x.strip()]


def stmts_for(cls, prop, typ, access, types):
    """statements and extra declarations for a property, or None"""
    key = cls + '.' + prop
    if key in OVERRIDE:
        v = OVERRIDE[key]
        if v is None:
            return None
        if '|' in v:
            a, b = v.rsplit('|', 1)
            return a, b
        return v, ''
    t = typ.upper()
    p = PAS_KEYWORDS.get(prop, prop)
    wr = 'w' in access
    if ' ' in typ:
        return None  # indexed: only by override
    if t in BOOL:
        if wr:
            return f"RB(o.{p}); o.{p} := True; RB(o.{p}); o.{p} := False; RB(o.{p});", ''
        return f"RB(o.{p});", ''
    if t in STR:
        if wr:
            return f"RS(o.{p}); o.{p} := 'abc'; RS(o.{p}); o.{p} := ''; RS(o.{p});", ''
        return f"RS(o.{p});", ''
    if t in INT:
        if wr:
            v = INT_VALUE.get(prop, '7')
            return f"RI(o.{p}); o.{p} := {v}; RI(o.{p});", ''
        return f"RI(o.{p});", ''
    if t in HANDLE:
        return f"RB(o.{p} <> 0);", ''
    d = types.get(t)
    if d is not None and d.strip().upper() in types:
        d = types[d.strip().upper()]
    if d is not None:
        ds = d.strip()
        if ds.startswith('('):
            mem = [x.strip() for x in ds.strip('()').split(',') if x.strip()]
            if wr and len(mem) > 1:
                return f"RI(Ord(o.{p})); o.{p} := {mem[1]}; RI(Ord(o.{p})); o.{p} := {mem[0]}; RI(Ord(o.{p}));", ''
            return f"RI(Ord(o.{p}));", ''
        low = ds.lower()
        if low.startswith('set of'):
            el = ds.split()[-1].rstrip(';')
            mem = enum_members(types, el)
            if mem and wr:
                extra = f" RB({mem[1]} in o.{p});" if len(mem) > 1 else ''
                return f"o.{p} := [{mem[0]}]; RB({mem[0]} in o.{p});{extra} o.{p} := []; RB({mem[0]} in o.{p});", ''
            return None
        if low.startswith('procedure') or low.startswith('function'):
            return 'EVENT', ds
    if t in CLASS_WRITE and wr:
        s, x = CLASS_WRITE[t]
        return s.replace('{p}', p), x
    # a class: that there is one; a write of nil is no value to read back
    return f"RB(o.{p} <> nil);", ''


FLOAT = {'SINGLE', 'DOUBLE', 'EXTENDED', 'REAL'}
# a handle is one of this instance: that there is one
HANDLE_MODEL = HANDLE | {'HBRUSH', 'HPEN', 'HRGN', 'HMETAFILE', 'HENHMETAFILE', 'HGDIOBJ', 'HMONITOR', 'HINST', 'HMODULE', 'HCURSOR',
                         'HGLOBAL', 'HIMAGELIST', 'HTHEME', 'TLCLHANDLE'}
CHAR = {'CHAR', 'WIDECHAR'}
INT_MODEL = INT | {'SHORTINT', 'SMALLINT', 'NATIVEINT', 'NATIVEUINT', 'UINT'}


def model_kind(typ, types, classes):
    """what a type of the model is, through its aliases: bool, str, int, float, char, enum, set, event, class, or
    None for what a test cannot tell (a record, a pointer, an Int64)"""
    t = typ.strip().upper()
    for _ in range(10):
        if t in HANDLE_MODEL:
            return 'handle'
        if t in BOOL:
            return 'bool'
        if t in STR:
            return 'str'
        if t in INT_MODEL:
            return 'int'
        if t in FLOAT:
            return 'float'
        if t in CHAR:
            return 'char'
        if t in classes:
            return 'class'
        d = types.get(t)
        if d is None:
            return None
        ds = d.strip()
        low = ds.lower()
        if ds.startswith('('):
            return 'enum'
        if low.startswith('set of'):
            return 'set'
        if low.startswith('procedure') or low.startswith('function'):
            return 'event'
        if '..' in ds and not low.startswith('array'):
            return 'int'
        if low.startswith('type '):
            ds = ds[5:].strip()
        if not ds.replace('.', '').replace('_', '').isalnum():
            return None
        t = ds.split('.')[-1].upper()
    return None


def model_stmts(prop, typ, access, types, classes):
    """statements for a property of the model: no value of its type by name (an enumeration may be scoped, its unit
    not in the uses); None where the kind does not say what to do"""
    k = model_kind(typ, types, classes)
    p = PAS_KEYWORDS.get(prop, prop)
    wr = 'w' in access
    if 'r' not in access:
        # write-only (SynEdit's TSynEditSearchCustom.Options): written, a mark that it took it
        val = {'bool': 'True', 'str': "'abc'", 'int': INT_VALUE.get(prop, '7'), 'float': '1.5', 'char': "'x'",
               'set': '[]'}.get(k)
        return (f"o.{p} := {val}; RN('w');", '') if val else None
    if k == 'handle':
        return f"RB(o.{p} <> 0);", ''
    if k == 'bool':
        return (f"RB(o.{p}); o.{p} := True; RB(o.{p}); o.{p} := False; RB(o.{p});" if wr else f"RB(o.{p});"), ''
    if k == 'str':
        return (f"RS(o.{p}); o.{p} := 'abc'; RS(o.{p}); o.{p} := ''; RS(o.{p});" if wr else f"RS(o.{p});"), ''
    if k == 'int':
        return (f"RI(o.{p}); o.{p} := {INT_VALUE.get(prop, '7')}; RI(o.{p});" if wr else f"RI(o.{p});"), ''
    if k == 'float':
        return (f"RF(o.{p}); o.{p} := 1.5; RF(o.{p});" if wr else f"RF(o.{p});"), ''
    if k == 'char':
        return (f"RI(Ord(o.{p})); o.{p} := 'x'; RI(Ord(o.{p}));" if wr else f"RI(Ord(o.{p}));"), ''
    if k == 'enum':
        return (f"RI(Ord(o.{p})); o.{p} := o.{p}; RI(Ord(o.{p}));" if wr else f"RI(Ord(o.{p}));"), ''
    if k == 'set':
        return (f"RB(o.{p} = []); o.{p} := []; RB(o.{p} = []);" if wr else f"RB(o.{p} = []);"), ''
    if k == 'event':
        t = typ.strip().upper()
        d = types.get(t)
        while d is not None and d.strip().upper() in types:
            d = types[d.strip().upper()]
        return 'EVENT', d.strip()
    if k == 'class':
        t = typ.strip().upper()
        if t in CLASS_WRITE and wr:
            st, x = CLASS_WRITE[t]
            return st.replace('{p}', p), x
        return f"RB(o.{p} <> nil);", ''
    return None


def build():
    classes, types = parse()
    parents = parse_model(classes, types)
    known_classes = set(parents) | {c['name'].upper() for c in classes} | {
        'TSTRINGS', 'TSTRINGLIST', 'TCOMPONENT', 'TPERSISTENT', 'TOBJECT', 'TLIST', 'TCOLLECTION', 'TBASICACTION'}
    types.setdefault('TNOTIFYEVENT', 'procedure (Sender: TObject)')
    types['THELPEVENT'] = 'function (Command: Word; Data: NativeInt; var CallHelp: Boolean): Boolean'
    g = Gen()
    seen = set()
    for c in classes:
        name = c['name']
        if name in NO_INSTANCE or name in seen or name in MODEL_SKIP:
            continue
        seen.add(name)
        if not c['props']:
            continue
        if name not in MAKE and not is_a(parents, name, 'TCONTROL'):
            if not is_a(parents, name, 'TCOMPONENT'):
                continue
            MAKE[name] = cmp_(name)
        con, setup, form, teardown, extra = maker(name)
        for prop, typ, access, *mg in c['props']:
            key = name + '.' + prop
            if key in SKIP:
                continue
            if mg and key not in OVERRIDE:
                r = model_stmts(prop, typ, access, types, known_classes)
            else:
                r = stmts_for(name, prop, typ, access, types)
            if r is None:
                continue
            s, x = r
            guard = GUARD.get(key) or CLASS_GUARD.get(name)
            if mg and mg[0]:
                guard = ([guard] if guard else []) + [mg[0]]
            if s == 'EVENT':
                # an event of the model may be public, which RTTI does not see: that it is set and read back
                add_event(g, name, prop, typ, x, con, setup, form, teardown, extra, guard, rtti=not mg)
                continue
            decls = f'o: {name}; {extra} {x}'.strip()
            decld = f'o: {con}; {extra} {x}'.strip()
            g.both(key, decls, decld, setup, s, teardown, form, guard=guard, known=KNOWN.get(key))
    for cls, title, body in METHODS:
        if body is None:
            continue
        con, setup, form, teardown, extra = maker(cls)
        s = body
        x = ''
        if '|' in body:
            s, x = body.rsplit('|', 1)
        key = cls + '.' + title
        guard = METHOD_GUARD.get(key) or CLASS_GUARD.get(cls)
        g.both(key + '()', f'o: {cls}; {extra} {x}'.strip(), f'o: {con}; {extra} {x}'.strip(), setup, s, teardown, form, guard=guard, known=KNOWN.get(key))
    g.compile_only.append(('TMainMenu.GetOle2AcceleratorTable is declared', "var o: TMainMenu; h: HACCEL; n: Integer; begin o.GetOle2AcceleratorTable(h, n, [0]); end.", None))
    g.compile_only.append(('TMainMenu.PopulateOle2Menu is declared', "var o: TMainMenu; w: array of LongInt; begin o.PopulateOle2Menu(0, [0], w); end.", None))
    for cls, title, body in DECLARED:
        con, setup, form, teardown, extra = maker(cls)
        src = f"var o: {cls}; {extra} f: TForm; begin {body} end."
        g.compile_only.append((cls + '.' + title + ' is declared', src, CLASS_GUARD.get(cls)))
    for body in ROUTINE_DECLARED:
        g.compile_only.append((body[:30] + ' is declared', f'begin {body} end.', None))
    add_fired(g)
    add_ini(g)
    return g


NO_RTTI = {'TApplication', 'TGraphicsObject', 'TGraphic'}

# an event of each signature, fired by Delphi: what the script's handler is given, what Delphi gets back
FIRED = [
    ('key', 'TEdit', 'OnKeyDown', 1, 'procedure H(Sender: TObject; var Key: Word; Shift: TShiftState);',
     'RB(Sender = o); RI(Key); RB(ssCtrl in Shift); RB(ssAlt in Shift); RB(ssShift in Shift); Key := 99;', 'T,65,T,T,F,99'),
    ('key press', 'TEdit', 'OnKeyPress', 2, 'procedure H(Sender: TObject; var Key: Char);', "RC(Key); Key := 'z';", 'c:a,c:z'),
    ('mouse', 'TEdit', 'OnMouseDown', 3, 'procedure H(Sender: TObject; Button: TMouseButton; Shift: TShiftState; X, Y: Integer);',
     'RI(Ord(Button)); RB(ssShift in Shift); RB(ssAlt in Shift); RI(X); RI(Y);', '1,T,F,3,4'),
    ('mouse move', 'TEdit', 'OnMouseMove', 4, 'procedure H(Sender: TObject; Shift: TShiftState; X, Y: Integer);', 'RB(ssAlt in Shift); RI(X); RI(Y);', 'T,5,6'),
    ('drag drop', 'TEdit', 'OnDragDrop', 5, 'procedure H(Sender, Source: TObject; X, Y: Integer);', 'RB(Source = o); RI(X); RI(Y);', 'T,7,8'),
    ('drag over', 'TEdit', 'OnDragOver', 6, 'procedure H(Sender, Source: TObject; X, Y: Integer; State: TDragState; var Accept: Boolean);',
     'RI(X); RI(Y); RI(Ord(State)); RB(Accept); Accept := True;', '1,2,2,F,T'),
    ('end drag', 'TEdit', 'OnEndDrag', 7, 'procedure H(Sender, Target: TObject; X, Y: Integer);', 'RB(Target = o); RI(X); RI(Y);', 'T,1,2'),
    ('start drag', 'TEdit', 'OnStartDrag', 8, 'procedure H(Sender: TObject; var DragObject: TDragObject);', 'RB(DragObject = nil);', 'T,T'),
    ('draw item', 'TListBox', 'OnDrawItem', 9, 'procedure H(Control: TWinControl; Index: Integer; Rect: TRect; State: TOwnerDrawState);',
     'RB(Control = o); RI(Index); RI(Rect.Left); RI(Rect.Bottom); RB(odSelected in State); RB(odFocused in State); RB(odGrayed in State);', 'T,1,1,4,T,T,F'),
    ('measure item', 'TListBox', 'OnMeasureItem', 10, 'procedure H(Control: TWinControl; Index: Integer; var Height: Integer);', 'RI(Index); RI(Height); Height := 7;', '1,5,7'),
    ('close', 'TForm', 'OnClose', 11, 'procedure H(Sender: TObject; var Action: TCloseAction);', 'RI(Ord(Action)); Action := caNone;', '1,0'),
    ('close query', 'TForm', 'OnCloseQuery', 12, 'procedure H(Sender: TObject; var CanClose: Boolean);', 'RB(CanClose); CanClose := False;', 'T,F'),
    ('scroll', 'TScrollBar', 'OnScroll', 13, 'procedure H(Sender: TObject; ScrollCode: TScrollCode; var ScrollPos: Integer);', 'RI(Ord(ScrollCode)); RI(ScrollPos); ScrollPos := 8;', '0,3,8'),
    ('section', 'THeader', 'OnSizing', 14, 'procedure H(Sender: TObject; ASection, AWidth: Integer);', 'RI(ASection); RI(AWidth);', '1,2'),
    ('menu draw', 'TMenuItem', 'OnDrawItem', 15, 'procedure H(Sender: TObject; ACanvas: TCanvas; ARect: TRect; Selected: Boolean);', 'RB(ACanvas <> nil); RI(ARect.Right); RB(Selected);', 'T,3,T'),
    ('menu measure', 'TMenuItem', 'OnMeasureItem', 16, 'procedure H(Sender: TObject; ACanvas: TCanvas; var Width, Height: Integer);', 'RI(Width); RI(Height); Width := 9; Height := 8;', '5,6,9,8'),
    ('menu advanced draw', 'TMenuItem', 'OnAdvancedDrawItem', 17, 'procedure H(Sender: TObject; ACanvas: TCanvas; ARect: TRect; State: TOwnerDrawState);', 'RI(ARect.Top); RB(odFocused in State); RB(odSelected in State);', '2,T,F'),
    ('idle', 'TApplication', 'OnIdle', 19, 'procedure H(Sender: TObject; var Done: Boolean);', 'RB(Done); Done := True;', 'F,T'),
    ('help', 'TApplication', 'OnHelp', 20, 'function H(Command: Word; Data: NativeInt; var CallHelp: Boolean): Boolean;', 'RI(Command); RI(Data); RB(CallHelp); CallHelp := True; Result := True;', '3,4,F,T,T'),
]


# what only a script can get wrong: a value Delphi's type would not take
REFUSED = [
    ('TCanvas.FloodFill style out of range', "var o: TBitmap; begin o := TBitmap.Create; o.Width := 2; o.Height := 2; try o.Canvas.FloodFill(0, 0, 0, TFillStyle(2)); RN('filled'); except RN('!'); end; o.Free; end.", '!', None),
    ('TMenu.AutoHotkeys := maParent', "var o: TMenu; begin o := TMainMenu.Create(nil); try o.AutoHotkeys := maParent; RN('set'); except RN('!'); end; o.Free; end.", '!', None),
    ('TMenu.AutoLineReduction := maParent', "var o: TMenu; begin o := TMainMenu.Create(nil); try o.AutoLineReduction := maParent; RN('set'); except RN('!'); end; o.Free; end.", '!', None),
    ('TCustomLinkLabel.Alignment out of range', "var o: TCustomLinkLabel; f: TForm; begin f := TForm.CreateNew(nil, 0); o := TLinkLabel.Create(f); try o.Alignment := TAlignment(7); RN('set'); except RN('!'); end; f.Free; end.", '!', 'HOST2010UP'),
    ('PChar(s): a host writes to the script\'s string', "var s, t: string; begin t := 'a'; s := 'xxxxx' + t; HVPoke(PChar(s), 5); RS(Copy(s, 1, 3)); end.", 'xyz', None),
    ('PChar(s) of a string that begins with #0', "var s, t: string; begin t := 'a'; s := 'xxxxx' + t; s[1] := #0; HVPoke(PChar(s), 5); RS(Copy(s, 1, 3)); end.", 'xyz', None),
    ('TForm.ShowModal reaches an override', "var o: TForm; begin o := HVModal; RI(o.ShowModal); o.Free; end.", '42', None),
    ('TCollection.Create refused', "var o: TCollection; begin try o := TCollection.Create; RN('made'); o.Free; except RN('!'); end; end.", '!', None),
]


def add_fired(g):
    for name, src, want, guard in REFUSED:
        g.script_only(name, src, want, guard=guard, known=KNOWN.get(name))
    for title, cls, prop, kind, head, body, want in FIRED:
        con, setup, form, teardown, extra = maker(cls)
        src = f"var o: {cls}; {extra} f: TForm;\n{head}\nbegin\n  {body}\nend;\nbegin\n"
        if form:
            src += "  f := TForm.CreateNew(nil, 0);\n"
        src += f"  {setup}\n  o.{prop} := @H;\n  HVFireK(o, '{prop}', {kind});\n  o.{prop} := nil;\n"
        if form:
            src += "  f.Free;\n"
        src += "end."
        g.script_only('fired: ' + title, src, want)


# the same statements on a file in the temporary folder
INI_SHARED = [
    ('strings', "o.WriteString('s', 'k', 'v1'); RS(o.ReadString('s', 'k', 'd')); RS(o.ReadString('s', 'none', 'd')); RS(o.ReadString('none', 'k', 'd')); o.WriteString('s', 'k', ''); RS(o.ReadString('s', 'k', 'd'));"),
    ('integers', "o.WriteInteger('s', 'k', -5); RI(o.ReadInteger('s', 'k', 9)); RI(o.ReadInteger('s', 'none', 9)); o.WriteInteger('s', 'k', 0); RI(o.ReadInteger('s', 'k', 9));"),
    ('integers from text', "o.WriteString('s', 'g', 'x'); RI(o.ReadInteger('s', 'g', 9)); o.WriteString('s', 'h', '$10'); RI(o.ReadInteger('s', 'h', 9));"),
    ('booleans', "o.WriteBool('s', 'k', True); RB(o.ReadBool('s', 'k', False)); o.WriteBool('s', 'k', False); RB(o.ReadBool('s', 'k', True)); RB(o.ReadBool('s', 'none', True));"),
    ('floats', "o.WriteFloat('s', 'k', 2.5); RF(o.ReadFloat('s', 'k', 1)); RF(o.ReadFloat('s', 'none', 1));"),
    ('floats from text', "o.WriteString('s', 'g', 'x'); RF(o.ReadFloat('s', 'g', 1));"),
    ('dates', "o.WriteDate('s', 'k', 36526); RF(o.ReadDate('s', 'k', 0)); RF(o.ReadDate('s', 'none', 1));"),
    ('dates from text', "o.WriteString('s', 'g', 'x'); RF(o.ReadDate('s', 'g', 1));"),
    ('times', "o.WriteTime('s', 'k', 0.5); RF(o.ReadTime('s', 'k', 0)); RF(o.ReadTime('s', 'none', 1));"),
    ('date times', "o.WriteDateTime('s', 'k', 36526.5); RF(o.ReadDateTime('s', 'k', 0)); RF(o.ReadDateTime('s', 'none', 1));"),
    ('exists', "RB(o.SectionExists('s')); RB(o.ValueExists('s', 'a')); o.WriteInteger('s', 'a', 1); RB(o.SectionExists('s')); RB(o.ValueExists('s', 'a')); RB(o.ValueExists('s', 'x'));"),
    ('sections', "o.WriteInteger('s', 'a', 1); o.WriteInteger('s', 'b', 2); o.WriteInteger('t', 'c', 3); L := TStringList.Create; o.ReadSection('s', L); RS(L.Text); o.ReadSections(L); RS(L.Text); o.ReadSectionValues('s', L); RS(L.Text); L.Free;|L: TStringList;"),
    ('erase, delete', "o.WriteInteger('s', 'a', 1); o.WriteInteger('s', 'b', 2); o.DeleteKey('s', 'a'); RB(o.ValueExists('s', 'a')); RB(o.ValueExists('s', 'b')); o.DeleteKey('s', 'none'); o.EraseSection('s'); RB(o.SectionExists('s')); o.EraseSection('none');"),
    ('update file', "o.WriteInteger('s', 'a', 1); o.UpdateFile; RB(o.FileName = HVTemp('a.ini'));"),
    ('file name', "RB(o.FileName = HVTemp('a.ini'));"),
    ('binary', "x := TStringStream.Create('abc'); o.WriteBinaryStream('s', 'b', x); x.Free; m := TMemoryStream.Create; RI(o.ReadBinaryStream('s', 'b', m)); RI(m.Size); RI(o.ReadBinaryStream('s', 'none', m)); m.Free;|x: TStringStream; m: TMemoryStream;"),
]
INI_MEM = [
    ('Clear', "o.WriteInteger('s', 'a', 1); o.Clear; RB(o.SectionExists('s'));"),
    ('GetStrings, SetStrings', "o.WriteInteger('s', 'a', 1); L := TStringList.Create; o.GetStrings(L); RS(L.Text); L.Text := '[t]'#13#10'b=2'; o.SetStrings(L); RI(o.ReadInteger('t', 'b', 9)); RB(o.SectionExists('s')); L.Free;|L: TStringList;"),
    ('Rename', "o.WriteInteger('s', 'a', 1); o.Rename(HVTemp('b.ini'), False); RB(o.FileName = HVTemp('b.ini')); RI(o.ReadInteger('s', 'a', 9)); o.Rename(HVTemp('b.ini'), True); RI(o.ReadInteger('s', 'a', 9));"),
    ('CaseSensitive', "RB(o.CaseSensitive); o.WriteInteger('s', 'a', 1); RI(o.ReadInteger('S', 'A', 9)); o.CaseSensitive := True; RB(o.CaseSensitive); RI(o.ReadInteger('S', 'A', 9)); o.CaseSensitive := False;"),
    ('a second object reads what the first wrote', "o.WriteInteger('s', 'a', 1); o.UpdateFile; x := TMemIniFile.Create(HVTemp('a.ini')); RI(x.ReadInteger('s', 'a', 9)); x.Free;|x: TMemIniFile;"),
]
OTHER_INI = [
    ('THashedStringList', 'o: THashedStringList;', 'o: THashedStringList;', 'o := THashedStringList.Create;', "o.Add('a=1'); o.Add('b=2'); RI(o.IndexOf('b=2')); RI(o.IndexOfName('b')); RS(o.Values['a']); o.Clear; RI(o.IndexOfName('a'));", 'o.Free;'),
    ('TStringHash', 'o: TStringHash;', 'o: TStringHash;', 'o := TStringHash.Create(16);', "RI(o.ValueOf('a')); o.Add('a', 7); RI(o.ValueOf('a')); RB(o.Modify('a', 8)); RI(o.ValueOf('a')); RB(o.Modify('b', 8)); o.Remove('a'); RI(o.ValueOf('a')); o.Add('c', 1); o.Clear; RI(o.ValueOf('c'));", 'o.Free;'),
]
# only the suite's own key
REG_SETUP = "HVRegGone; o := TRegistry.Create; o.RootKey := HVHKCU;"
REG_DOWN = "o.CloseKey; o.Free; HVRegGone;"
REG_OPEN = "RB(o.OpenKey(HVRegKey, True)); "
REG = [
    ('OpenKey, CloseKey', "RB(o.OpenKey(HVRegKey + '\\none', False)); RB(o.OpenKey(HVRegKey, True)); RS(o.CurrentPath); RB(o.CurrentKey <> 0); o.CloseKey; RB(o.CurrentKey = 0); RB(o.OpenKeyReadOnly(HVRegKey));"),
    ('CreateKey, KeyExists, DeleteKey', "RB(o.KeyExists(HVRegKey)); RB(o.CreateKey(HVRegKey)); RB(o.KeyExists(HVRegKey)); RB(o.CreateKey(HVRegKey + '\\sub')); RB(o.DeleteKey(HVRegKey + '\\sub')); RB(o.KeyExists(HVRegKey + '\\sub')); RB(o.DeleteKey(HVRegKey + '\\sub'));"),
    ('strings', REG_OPEN + "o.WriteString('v', 'abc'); RS(o.ReadString('v')); RS(o.ReadString('none')); o.WriteString('v', ''); RS(o.ReadString('v'));"),
    ('expand strings', REG_OPEN + "o.WriteExpandString('v', 'abc'); RS(o.ReadString('v')); RI(Ord(o.GetDataType('v')));"),
    ('integers', REG_OPEN + "o.WriteInteger('v', -5); RI(o.ReadInteger('v')); try RI(o.ReadInteger('none')); except RN('none'); end;"),
    ('booleans', REG_OPEN + "o.WriteBool('v', True); RB(o.ReadBool('v')); o.WriteBool('v', False); RB(o.ReadBool('v'));"),
    ('floats', REG_OPEN + "o.WriteFloat('v', 2.5); RF(o.ReadFloat('v')); o.WriteCurrency('c', 1.25); RF(o.ReadCurrency('c'));"),
    ('dates', REG_OPEN + "o.WriteDate('v', 36526); RF(o.ReadDate('v')); o.WriteTime('t', 0.5); RF(o.ReadTime('t')); o.WriteDateTime('d', 36526.5); RF(o.ReadDateTime('d'));"),
    ('values', REG_OPEN + "RB(o.ValueExists('v')); o.WriteInteger('v', 1); RB(o.ValueExists('v')); RI(o.GetDataSize('v')); RI(o.GetDataSize('none')); RI(Ord(o.GetDataType('v'))); RB(o.GetDataInfo('v', i)); RI(Ord(i.RegData)); RI(i.DataSize); RB(o.GetDataInfo('none', i)); o.RenameValue('v', 'w'); RB(o.ValueExists('v')); RB(o.ValueExists('w')); RB(o.DeleteValue('w')); RB(o.DeleteValue('w'));|i: TRegDataInfo;"),
    ('key info, names', REG_OPEN + "o.WriteInteger('v', 1); o.CreateKey('sub'); RB(o.HasSubKeys); RB(o.GetKeyInfo(k)); RI(k.NumSubKeys); RI(k.NumValues); L := TStringList.Create; o.GetKeyNames(L); RS(L.Text); o.GetValueNames(L); RS(L.Text); L.Free;|k: TRegKeyInfo; L: TStringList;"),
    ('MoveKey', "RB(o.OpenKey(HVRegKey + '\\a', True)); o.WriteInteger('v', 3); o.CloseKey; RB(o.OpenKey(HVRegKey, False)); o.MoveKey('a', 'b', True); RB(o.KeyExists('a')); RB(o.KeyExists('b')); RB(o.OpenKey('b', False)); RI(o.ReadInteger('v'));"),
    ('LazyWrite, RootKey, Access', "RB(o.LazyWrite); o.LazyWrite := False; RB(o.LazyWrite); o.LazyWrite := True; RB(o.RootKey = HVHKCU); o.RootKey := 1; RB(o.RootKey = HVHKCU); o.RootKey := HVHKCU; RI(o.Access); o.Access := 1; RI(o.Access);"),
    ('the root key constants', "RI(HKEY_CURRENT_USER); RB(HKEY_CURRENT_USER = HVHKCU); RB(HKEY_LOCAL_MACHINE <> HVHKCU); o.RootKey := HKEY_CURRENT_USER; RB(o.RootKey = HVHKCU);"),
    ('an unknown value raises', REG_OPEN + "o.WriteString('v', 'x'); RI(o.ReadInteger('v'));"),
    ('binary data', REG_OPEN + "b := 7; n := 4; o.WriteBinaryData('v', b, n); c := 0; RI(o.ReadBinaryData('v', c, n)); RI(c);|b, c, n: Integer;"),
]
REG_OTHER = [
    ('TRegistry.Create with an access', 'o: TRegistry;', 'o: TRegistry;', "HVRegGone; o := TRegistry.{{Create1~Create}}(983103);", "RI(o.Access); RB(o.RootKey = HVHKCU);", "o.Free; HVRegGone;"),
    ('TRegIniFile', 'o: TRegIniFile;', 'o: TRegIniFile;', "HVRegGone; o := TRegIniFile.Create(HVRegKey);",
     "o.WriteString('s', 'k', 'v1'); RS(o.ReadString('s', 'k', 'd')); RS(o.ReadString('s', 'none', 'd')); o.WriteInteger('s', 'i', 5); RI(o.ReadInteger('s', 'i', 9)); RI(o.ReadInteger('s', 'none', 9)); o.WriteBool('s', 'b', True); RB(o.ReadBool('s', 'b', False)); RB(o.ReadBool('s', 'none', True)); L := TStringList.Create; o.ReadSection('s', L); RS(L.Text); o.ReadSections(L); RS(L.Text); o.ReadSectionValues('s', L); RS(L.Text); L.Free; o.DeleteKey('s', 'k'); RS(o.ReadString('s', 'k', 'd')); o.EraseSection('s'); RS(o.ReadString('s', 'i', 'gone')); RS(o.FileName);|L: TStringList;", "o.Free; HVRegGone;"),
    ('TRegIniFile with an access', 'o: TRegIniFile;', 'o: TRegIniFile;', "HVRegGone; o := TRegIniFile.{{Create1~Create}}(HVRegKey, 983103);", "RI(o.Access); RS(o.FileName);", "o.Free; HVRegGone;"),
    ('TRegistryIniFile', 'o: TRegistryIniFile;', 'o: TRegistryIniFile;', "HVRegGone; o := TRegistryIniFile.Create(HVRegKey);",
     "o.WriteInteger('s', 'i', 5); RI(o.ReadInteger('s', 'i', 9)); RB(o.SectionExists('s')); RB(o.RegIniFile <> nil); RS(o.FileName);", "o.Free; HVRegGone;"),
    ('TRegistryIniFile strings', 'o: TRegistryIniFile;', 'o: TRegistryIniFile;', "HVRegGone; o := TRegistryIniFile.Create(HVRegKey);",
     "o.WriteString('s', 'k', 'v1'); RS(o.ReadString('s', 'k', 'd')); o.EraseSection('s'); RB(o.SectionExists('s'));", "o.Free; HVRegGone;"),
    ('TRegistryIniFile with an access', 'o: TRegistryIniFile;', 'o: TRegistryIniFile;', "HVRegGone; o := TRegistryIniFile.{{Create1~Create}}(HVRegKey, 983103);", "RS(o.FileName);", "o.Free; HVRegGone;"),
]
REG_DECLARED = ["var o: TRegistry; begin RB(o.LoadKey('a', 'b')); end.", "var o: TRegistry; begin RB(o.UnLoadKey('a')); end.", "var o: TRegistry; begin RB(o.SaveKey('a', 'b')); end.",
                "var o: TRegistry; begin RB(o.RestoreKey('a', 'b')); end.", "var o: TRegistry; begin RB(o.ReplaceKey('a', 'b', 'c')); end.", "var o: TRegistry; begin RB(o.RegistryConnect('a')); end."]


CLASSES = [
    # TStrings
    ('TStrings', 'Add, Delete, Clear, Count', "o.Add('a'); o.Add('b'); RI(o.Count); o.Delete(0); RS(o[0]); o.Clear; RI(o.Count);"),
    ('TStrings', 'Capacity', "o.Capacity := 20; RB(o.Capacity >= 20);"),
    ('TStrings', 'Delimiter, DelimitedText', "o.Delimiter := ';'; RC(o.Delimiter); o.DelimitedText := 'a;b c;' + '\"d e\"'; RI(o.Count); RS(o[1]); RS(o.DelimitedText);"),
    ('TStrings', 'StrictDelimiter', "RB(o.StrictDelimiter); o.StrictDelimiter := True; RB(o.StrictDelimiter); o.Delimiter := ';'; o.DelimitedText := 'a;b c'; RI(o.Count); o.StrictDelimiter := False;", 'HOST2009UP'),
    ('TStrings', 'NameValueSeparator', "o.NameValueSeparator := ':'; RC(o.NameValueSeparator); o.Add('a:1'); RS(o.Values['a']);"),
    ('TStrings', 'QuoteChar', "o.QuoteChar := ''''; RC(o.QuoteChar); o.Add('a b'); RS(o.DelimitedText);"),
    ('TStrings', 'Text', "o.Text := 'a'#13#10'b'; RI(o.Count); RS(o.Text);"),
    ('TStrings', 'CommaText', "o.CommaText := 'a,b c,d'; RI(o.Count); RS(o.CommaText);"),
    ('TStrings', 'Strings', "o.Add('a'); RS(o.Strings[0]); o.Strings[0] := 'b'; RS(o[0]);"),
    ('TStrings', 'Objects', "o.Add('a'); RB(o.Objects[0] = nil); o.Objects[0] := o; RB(o.Objects[0] = o); o.Objects[0] := nil; RB(o.Objects[0] = nil);"),
    ('TStrings', 'Names, Values, ValueFromIndex', "o.Add('a=1'); o.Add('b=2'); RS(o.Names[1]); RS(o.Values['a']); o.Values['a'] := '9'; RS(o[0]); o.Values['c'] := '3'; RI(o.Count); RS(o.ValueFromIndex[1]); o.ValueFromIndex[1] := '7'; RS(o[1]); o.Values['c'] := ''; RI(o.Count);"),
    ('TStrings', 'AddStrings, Equals', "x := TStringList.Create; x.Add('a'); RB(o.Equals(x)); o.AddStrings(x); RB(o.Equals(x)); x.Free;|x: TStringList;"),
    ('TStrings', 'BeginUpdate, EndUpdate, Exchange, Move', "o.BeginUpdate; o.Add('a'); o.Add('b'); o.Add('c'); o.EndUpdate; o.Exchange(0, 2); RS(o[0]); o.Move(0, 1); RS(o[0]); RS(o[1]);"),
    ('TStrings', 'IndexOf, IndexOfName, IndexOfObject', "o.Add('a=1'); RI(o.IndexOf('a=1')); RI(o.IndexOf('x')); RI(o.IndexOfName('a')); RI(o.IndexOfName('x')); o.Objects[0] := o; RI(o.IndexOfObject(o)); RI(o.IndexOfObject(nil));"),
    ('TStrings', 'InsertObject', "o.Add('a'); o.InsertObject(0, 'b', o); RS(o[0]); RB(o.Objects[0] = o); RI(o.Count);"),
    ('TStrings', 'LoadFromStream, SaveToStream', "o.Add('a'); m := TMemoryStream.Create; o.SaveToStream(m); RB(m.Size > 0); m.Position := 0; o.Clear; o.LoadFromStream(m); RS(o[0]); m.Free;|m: TMemoryStream;"),
    ('TStrings', 'SetText', "o.SetText('a'#13#10'b'); RI(o.Count); RS(o[1]);"),
    # TStringList
    ('TStringList', 'Sort', "o.Add('b'); o.Add('a'); o.Sort; RS(o[0]);"),
    ('TStringList', 'CaseSensitive', "RB(o.CaseSensitive); o.Add('a'); RI(o.IndexOf('A')); o.CaseSensitive := True; RB(o.CaseSensitive); RI(o.IndexOf('A'));"),
    ('TStringList', 'Duplicates, Sorted', "RI(Ord(o.Duplicates)); RB(o.Sorted); o.Sorted := True; RB(o.Sorted); o.Duplicates := dupIgnore; RI(Ord(o.Duplicates)); o.Add('a'); o.Add('a'); RI(o.Count); o.Duplicates := dupError; o.Add('a'); RN('added');"),
    # TBits
    ('TBits', 'Size, Bits, OpenBit', "RI(o.Size); o.Size := 9; RI(o.Size); o.Bits[3] := True; RB(o.Bits[3]); RB(o.Bits[2]); RI(o.OpenBit); o.Bits[0] := True; RI(o.OpenBit); o.Bits[99] := True; RI(o.Size);"),
    ('TBits', 'past the size', "RB(o.Bits[50]); RN('read');"),
    # the streams
    ('TMemoryStream', 'Position, Size, Seek', "o.Size := 10; RI(o.Size); o.Position := 3; RI(o.Position); RI(o.Seek(1, 1)); RI(o.Seek(0, 2)); RI(o.Seek(-2, 2)); RI(o.Seek(2, 0));"),
    ('TMemoryStream', 'WriteBuffer, ReadBuffer', "s := 'abc'; n := Length(s) * HVCharSize; o.WriteBuffer({{s~s[1]}}, n); RI(o.Size div HVCharSize); o.Position := 0; SetLength(t, 3); o.ReadBuffer({{t~t[1]}}, n); RS(t);|s, t: string; n: Integer;"),
    ('TMemoryStream', 'Write, Read', "s := 'abc'; n := Length(s) * HVCharSize; RI(o.Write({{s~s[1]}}, n) div HVCharSize); o.Position := 0; SetLength(t, 3); RI(o.Read({{t~t[1]}}, n) div HVCharSize); RS(t); RI(o.Read({{t~t[1]}}, n));|s, t: string; n: Integer;"),
    ('TMemoryStream', 'ReadBuffer past the end', "SetLength(t, 3); o.ReadBuffer({{t~t[1]}}, 1); RN('read');|t: string;"),
    ('TMemoryStream', 'SetSize, Clear', "o.SetSize(5); RI(o.Size); o.Clear; RI(o.Size); RI(o.Position);"),
    ('TMemoryStream', 'CopyFrom, SaveToStream, LoadFromStream', "x := TStringStream.Create('abcd'); RI(o.CopyFrom(x, 0)); RI(o.Size); y := TMemoryStream.Create; o.SaveToStream(y); RI(y.Size); y.Size := 2; o.LoadFromStream(y); RI(o.Size); y.Free; x.Free;|x: TStringStream; y: TMemoryStream;"),
    ('TStringStream', 'Create, Size', "x := TStringStream.Create('abc'); RB(x.Size > 0); x.Free;|x: TStringStream;"),
    ('TFileStream', 'Create, Handle', "RB(o.Handle <> 0); o.Size := 4; RI(o.Size); o.Position := 1; RI(o.Position);"),
    ('TResourceStream', 'of no resource', "x := TResourceStream.Create(HVInst, 'NOSUCH', 'X'); RN('made'); x.Free;|x: TResourceStream;"),
    ('TResourceStream', 'CreateFromID of no resource', "x := TResourceStream.CreateFromID(HVInst, 32000, 'X'); RN('made'); x.Free;|x: TResourceStream;"),
    # TParser
    ('TParser', 'tokens', "RC(o.Token); RS(o.TokenString); RI(o.SourceLine); RB(o.SourcePos >= 0); RC(o.NextToken); RS(o.TokenString); RI(o.TokenInt); RC(o.NextToken); RF(o.TokenFloat); RC(o.NextToken); RS(o.TokenString); RC(o.NextToken);"),
    ('TParser', 'CheckToken', "o.CheckToken(o.Token); RN('fine'); o.CheckToken('x'); RN('passed');"),
    # TCollection, TCollectionItem over TParams
    ('TCollection', 'Add, Count, Items, Delete, Clear', "x := o.Add; RI(o.Count); RB(o.Items[0] = x); o.Items[0] := o.Items[0]; y := o.Insert(0); RB(o.Items[0] = y); o.Delete(0); RI(o.Count); o.BeginUpdate; o.Clear; o.EndUpdate; RI(o.Count);|x, y: TCollectionItem;"),
    ('TCollection', 'FindItemID, Owner, ItemClass', "x := o.Add; RB(o.FindItemID(x.ID) = x); RB(o.FindItemID(999) = nil); RB(o.Owner = nil);|x: TCollectionItem;"),
    ('TCollectionItem', 'Collection, Index, ID, DisplayName', "RB(o.Collection = c); y := c.Add; RI(o.Index); RI(y.Index); y.Index := 0; RI(y.Index); RI(o.ID); RB(y.ID <> o.ID); RS(o.DisplayName); o.DisplayName := 'd1'; RS(o.DisplayName); o.Collection := nil; RB(o.Collection = nil); RI(c.Count); o.Collection := c; RI(c.Count);|y: TCollectionItem;"),
    ('TCollectionItem', 'Create of the collection', "y := TParam.Create(c); RI(c.Count); RB(y.Collection = c);|y: TCollectionItem;"),
    # TObject, TPersistent, TComponent
    ('TComponent', 'Owner, Components, ComponentCount, ComponentIndex', "x := TComponent.Create(o); x.Name := 'C1'; RB(x.Owner = o); RI(o.ComponentCount); RB(o.Components[0] = x); RI(x.ComponentIndex); y := TComponent.Create(o); y.ComponentIndex := 0; RI(y.ComponentIndex); RI(x.ComponentIndex);|x, y: TComponent;"),
    ('TComponent', 'Components past the end', "RB(o.Components[1] = nil); RN('read');"),
    ('TComponent', 'Name, Tag, DesignInfo', "o.Name := 'N1'; RS(o.Name); o.Name := ''; RS(o.Name); o.Tag := 7; RI(o.Tag); o.DesignInfo := 8; RI(o.DesignInfo);"),
    ('TComponent', 'a name that is no identifier', "o.Name := '1 2'; RN('named');"),
    ('TComponent', 'ComponentState', "RB(csLoading in o.ComponentState);"),
    ('TComponent', 'DestroyComponents', "x := TComponent.Create(o); o.DestroyComponents; RI(o.ComponentCount);|x: TComponent;"),
    ('TComponent', 'Assign refused', "x := TComponent.Create(nil); try o.Assign(x); RN('assigned'); except RN('!'); end; x.Free;|x: TComponent;"),
    ('TComponent', 'ClassName', "RS(o.ClassName);"),
    ('TComponent', 'Destroy', "x := TComponent.Create(nil); x.Destroy; RN('gone');|x: TComponent;"),
]
CLASS_MAKE = {
    'TStrings': ('TStrings', 'o := TStringList.Create;', 'o.Free;', ''),
    'TStringList': ('TStringList', 'o := TStringList.Create;', 'o.Free;', ''),
    'TBits': ('TBits', 'o := TBits.Create;', 'o.Free;', ''),
    'TMemoryStream': ('TMemoryStream', 'o := TMemoryStream.Create;', 'o.Free;', ''),
    'TStringStream': ('TStream', 'o := nil;', '', ''),
    'TResourceStream': ('TStream', 'o := nil;', '', ''),
    'TFileStream': ('TFileStream', "HVDel('f.bin'); o := TFileStream.Create(HVTemp('f.bin'), HVFmCreate);", "o.Free; HVDel('f.bin');", ''),
    'TParser': ('TParser', "z := TStringStream.Create('abc 12 1.5 ''s'' x'); o := TParser.Create(z);", 'o.Free; z.Free;', 'z: TStringStream;'),
    'TCollection': ('TCollection', 'o := TParams.Create;', 'o.Free;', ''),
    'TCollectionItem': ('TCollectionItem', 'c := TParams.Create; o := c.Add;', 'c.Free;', 'c: TCollection;'),
    'TComponent': ('TComponent', 'o := TComponent.Create(nil);', 'o.Free;', ''),
}
FIRED_CLASSES = [
    # a script cannot StrDispose what it returns: uPSR_classes binds it directly, so each call leaves its text on the heap
    ('TStrings: GetText', "var o: TStrings; s: string;\nbegin\n  o := TStringList.Create;\n  o.Add('a');\n  s := o.GetText;\n  RS(s);\n  o.Free;\nend.", 'a\\0D\\0A'),
    ('TStringList.OnChange, OnChanging', "var o: TStringList; e: TNotifyEvent;\nprocedure H(Sender: TObject);\nbegin\n  RI(TStringList(Sender).Count);\nend;\nbegin\n  o := TStringList.Create;\n  o.OnChange := @H;\n  e := o.OnChange;\n  o.OnChange := e;\n  o.OnChanging := @H;\n  e := o.OnChanging;\n  o.OnChanging := e;\n  o.Add('a');\n  o.OnChange := nil;\n  o.OnChanging := nil;\n  o.Free;\nend.", '0,1'),
]


def add_classes(g):
    g.tests.append(dict(kind='SECTION', name='hostclasses'))
    for row in CLASSES:
        cls, title, body = row[0], row[1], row[2]
        guard = row[3] if len(row) > 3 else None
        con, setup, down, extra = CLASS_MAKE[cls]
        st, x = (body.rsplit('|', 1) + [''])[:2]
        var = con if cls in ('TStringStream', 'TResourceStream') else cls
        g.both(f'{cls}: {title}', f'o: {var}; {extra} {side(x, 1)}', f'o: {var}; {extra} {side(x, 2)}', setup, st, down, False, guard=guard, known=CLASS_KNOWN.get(f'{cls}: {title}'))
    for name, src, want in FIRED_CLASSES:
        g.script_only(name, src, want)


CLASS_KNOWN = {}

# uPSC_grids (generated, no hand-written unit before it): a TStringGrid on a form, a CSV text in its cells
GRIDS = [
    ('ColCount, RowCount, Cells', "o.ColCount := 3; o.RowCount := 4; o.Cells[1, 2] := 'x'; RS(o.Cells[1, 2]); RS(o.Cells[0, 0]); RI(o.ColCount); RI(o.RowCount);"),
    ('a CSV text in the cells', "x := TStringList.Create; y := TStringList.Create; x.Text := 'name,qty' + #13#10 + 'apple,3' + #13#10 + '\"pear, ripe\",5'; o.RowCount := x.Count; o.ColCount := 2; o.FixedRows := 1; for i := 0 to x.Count - 1 do begin y.CommaText := x[i]; for j := 0 to y.Count - 1 do o.Cells[j, i] := y[j]; end; RS(o.Cells[0, 2]); RS(o.Cells[1, 1]); RS(o.Rows[2].CommaText); RS(o.Cols[0].CommaText); RI(o.RowCount); x.Free; y.Free;|x, y: TStringList; i, j: Integer;"),
    ('Rows and Cols', "o.ColCount := 2; o.RowCount := 2; o.Rows[0].CommaText := 'a,b'; RS(o.Cells[1, 0]); RS(o.Cols[1].CommaText); o.Cols[0].Text := 'c' + #13#10 + 'd'; RS(o.Cells[0, 1]); RI(o.Rows[1].Count);"),
    ('Objects', "o.Objects[1, 1] := o; RB(o.Objects[1, 1] = o); RB(o.Objects[0, 0] = nil);"),
    ('FixedCols, FixedRows, Col, Row', "o.ColCount := 4; o.RowCount := 4; o.FixedCols := 1; o.FixedRows := 2; RI(o.FixedCols); RI(o.FixedRows); o.Col := 2; o.Row := 3; RI(o.Col); RI(o.Row);"),
    ('ColWidths, RowHeights', "o.DefaultColWidth := 40; RI(o.ColWidths[1]); o.ColWidths[1] := 70; RI(o.ColWidths[1]); o.DefaultRowHeight := 20; RI(o.RowHeights[0]); o.RowHeights[0] := 30; RI(o.RowHeights[0]);"),
    ('Options', "o.Options := o.Options + [goEditing]; RB(goEditing in o.Options); o.Options := o.Options - [goEditing]; RB(goEditing in o.Options);"),
    ('CellRect, MouseToCell', "o.DefaultColWidth := 40; o.DefaultRowHeight := 20; r := o.CellRect(1, 1); RI(r.Left); RI(r.Top); RB(r.Right > r.Left); o.MouseToCell(r.Left + 2, r.Top + 2, c, w); RI(c); RI(w);|r: TRect; c, w: Integer;"),
    ('Selection', "o.ColCount := 4; o.RowCount := 4; s.Left := 1; s.Top := 1; s.Right := 2; s.Bottom := 3; o.Selection := s; s := o.Selection; RI(s.Left); RI(s.Top); RI(s.Right); RI(s.Bottom);|s: TGridRect;"),
    ('Cells past the end', "RS(o.Cells[10, 10]); RN('read');"),
]


# the example Block C was to pass: a form made by code that shows a CSV file in a grid and a memo
CSV_FORM = (
    "x := TStringList.Create; y := TStringList.Create; x.Add('name,qty,price'); x.Add('apple,3,1.20'); "
    "x.Add('\"pear, ripe\",5,0.80'); x.Add('plum,12,2.05'); x.SaveToFile(HVTemp('fruit.csv')); x.Clear; "
    "fm := TForm.CreateNew(nil, 0);",
    "fm.Caption := 'fruit.csv'; fm.ClientWidth := 360; fm.ClientHeight := 240; "
    "m := TMemo.Create(fm); m.Parent := fm; m.Align := alBottom; m.Height := 80; "
    "gr := TStringGrid.Create(fm); gr.Parent := fm; gr.Align := alClient; "
    "x.LoadFromFile(HVTemp('fruit.csv')); m.Lines := x; "
    "gr.RowCount := x.Count; gr.ColCount := 3; gr.FixedCols := 0; gr.FixedRows := 1; "
    "for i := 0 to x.Count - 1 do begin y.CommaText := x[i]; for j := 0 to y.Count - 1 do gr.Cells[j, i] := y[j]; end; "
    "RS(gr.Cells[0, 2]); RS(gr.Cells[2, 3]); RS(gr.Rows[0].CommaText); RI(gr.RowCount); RI(m.Lines.Count); RS(m.Lines[2]); "
    "RI(m.Top); RI(gr.Width); RI(gr.Height); RI(fm.ControlCount);",
    "fm.Free; x.Free; y.Free; HVDel('fruit.csv');")


def add_grids(g):
    g.tests.append(dict(kind='SECTION', name='hostgrids'))
    for title, body in GRIDS:
        st, x = (body.rsplit('|', 1) + [''])[:2]
        g.both(f'TStringGrid: {title}', f'o: TStringGrid; {x}', f'o: TStringGrid; {x}',
               'o := TStringGrid.Create(f); o.Parent := f;', st, '', True)
    decl = 'fm: TForm; gr: TStringGrid; m: TMemo; x, y: TStringList; i, j: Integer;'
    g.both('a form made by code: a CSV file in a grid and a memo', decl, decl, CSV_FORM[0], CSV_FORM[1], CSV_FORM[2], False)


def add_ini(g):
    add_classes(g)
    add_grids(g)
    g.tests.append(dict(kind='SECTION', name='hostini'))
    for cls in ('TIniFile', 'TMemIniFile', 'TCustomIniFile'):
        con = 'TMemIniFile' if cls == 'TCustomIniFile' else cls
        setup = f"HVDel('a.ini'); o := {con}.Create(HVTemp('a.ini'));"
        for title, body in INI_SHARED:
            st, x = (body.rsplit('|', 1) + [''])[:2]
            g.both(f'{cls}: {title}', f'o: {cls}; {x}', f'o: {con}; {x}', setup, st, "o.Free; HVDel('a.ini');", False)
    setup = "HVDel('a.ini'); HVDel('b.ini'); o := TMemIniFile.Create(HVTemp('a.ini'));"
    for title, body in INI_MEM:
        st, x = (body.rsplit('|', 1) + [''])[:2]
        g.both(f'TMemIniFile: {title}', f'o: TMemIniFile; {x}', f'o: TMemIniFile; {x}', setup, st, "o.Free; HVDel('a.ini'); HVDel('b.ini');", False)
    for title, ds, dd, setup, st, down in OTHER_INI:
        g.both(title, ds, dd, setup, st, down, False)
    g.tests.append(dict(kind='SECTION', name='hostreg'))
    for title, body in REG:
        st, x = (body.rsplit('|', 1) + [''])[:2]
        g.both(f'TRegistry: {title}', f'o: TRegistry; {x}', f'o: TRegistry; {x}', REG_SETUP, st, REG_DOWN, False, known=REG_KNOWN.get(title))
    for title, ds, dd, setup, st, down in REG_OTHER:
        st, x = (st.rsplit('|', 1) + [''])[:2]
        g.both(title, f'{ds} {x}', f'{dd} {x}', setup, st, down, False)
    for i, src in enumerate(REG_DECLARED):
        g.compile_only.append((f'hostreg: declared {i}', src, None))
    g.tests.append(dict(kind='SECTION', name='hostdlg'))
    g.both('CreateMessageDialog', 'o: TForm;', 'o: TForm;', "o := nil;", "o := CreateMessageDialog('m', mtInformation, [mbOK, mbCancel]); RS(o.Caption); RI(o.ComponentCount); RB(o.Visible); o.Free;", '', False)
    g.both('CreateMessageDialog without buttons', 'o: TForm;', 'o: TForm;', "o := nil;", "o := CreateMessageDialog('m', mtError, []); RB(o.ComponentCount > 0); o.Free;", '', False)


REG_KNOWN = {}


def add_event(g, cls, prop, typ, sig, con, setup, form, teardown, extra, guard, rtti=True):
    key = cls + '.' + prop
    # script only: Delphi needs another syntax for a method; the value is judged by RTTI or by reading it back
    sig = sig.strip().rstrip(';').strip()
    is_fn = sig.lower().startswith('function')
    head = re.sub(r'^(procedure|function)\s*', '', sig, flags=re.I)
    h = ('function H' if is_fn else 'procedure H') + head + ';\nbegin\n  RN(\'fired\');\nend;\n'
    fv = 'f: TForm;' if form else ''
    decl = f"var o: {cls}; {extra} {fv} e: {typ};\n"
    p = prop
    body = f"o.{p} := @H; e := o.{p}; o.{p} := nil; o.{p} := e; RN('set');"
    rtti = rtti and cls not in NO_RTTI
    if rtti:
        body += f" RB(HVEv(o, '{p}')); o.{p} := nil; RB(HVEv(o, '{p}'));"
    else:
        body += f" o.{p} := nil;"
    if typ.upper() == 'TNOTIFYEVENT' and rtti:
        body += f" o.{p} := @H; HVFire(o, '{p}'); o.{p} := nil;"
    inner = setup + '\n' + body
    if teardown:
        inner += '\n' + teardown
    if form:
        src = decl + h + "begin\n  f := TForm.CreateNew(nil, 0);\n" + inner + "\n  f.Free;\nend."
    else:
        src = decl + h + "begin\n" + inner + "\nend."
    want = 'set'
    if rtti:
        want += ',T,F'
    if typ.upper() == 'TNOTIFYEVENT' and rtti:
        want += ',fired'
    g.script_only(key, src, want, guard=guard, known=KNOWN.get(key))


# ---------- uPSC_DB ----------

def dfld(cls, name):
    return (cls, f"d := HVDSOpen; d.Edit; o := {cls}(d.FieldByName('{name}'));", False, 'd.Free;', 'd: TDataSet;')


def dfree(cls, make=None):
    return (cls, make or f'o := {cls}.Create(nil);', False, 'o.Free;')


DB_MAKE = {
    'TDataSet': ('TDataSet', 'o := HVDSOpen;', False, 'o.Free;'),
    'TField': dfld('TField', 'NAME'),
    'TStringField': dfld('TStringField', 'NAME'),
    'TWideStringField': dfld('TWideStringField', 'WS'),
    'TNumericField': dfld('TNumericField', 'ID'),
    'TIntegerField': dfld('TIntegerField', 'ID'),
    'TSmallintField': dfld('TSmallintField', 'SM'),
    'TWordField': dfld('TWordField', 'WD'),
    'TAutoIncField': dfld('TAutoIncField', 'AI'),
    'TLargeintField': dfld('TLargeintField', 'BIG'),
    'TFloatField': dfld('TFloatField', 'QTY'),
    'TCurrencyField': dfld('TCurrencyField', 'CUR'),
    'TBooleanField': dfld('TBooleanField', 'FLAG'),
    'TDateTimeField': dfld('TDateTimeField', 'WHN'),
    'TDateField': dfld('TDateField', 'DT'),
    'TTimeField': dfld('TTimeField', 'TM'),
    'TBinaryField': dfld('TBinaryField', 'BY'),
    'TBytesField': dfld('TBytesField', 'BY'),
    'TVarBytesField': dfld('TVarBytesField', 'VB'),
    'TBCDField': dfld('TBCDField', 'BC'),
    'TFMTBCDField': dfld('TFMTBCDField', 'FB'),
    'TBlobField': dfld('TBlobField', 'BLB'),
    'TMemoField': dfld('TMemoField', 'NOTE'),
    'TGraphicField': dfld('TGraphicField', 'GR'),
    'TGuidField': dfld('TGuidField', 'GD'),
    'TVariantField': dfree('TVariantField'),
    'TObjectField': dfree('TADTField'),
    'TADTField': dfree('TADTField'),
    'TArrayField': dfree('TArrayField'),
    'TDataSetField': dfree('TDataSetField'),
    'TReferenceField': dfree('TReferenceField'),
    'TFields': ('TFields', 'd := HVDSOpen; o := d.Fields;', False, 'd.Free;', 'd: TDataSet;'),
    'TFieldList': ('TFieldList', 'd := HVDSOpen; o := d.FieldList;', False, 'd.Free;', 'd: TDataSet;'),
    'TFieldDefList': ('TFieldDefList', 'd := HVDSOpen; o := d.FieldDefList;', False, 'd.Free;', 'd: TDataSet;'),
    'TFlatList': ('TFieldList', 'd := HVDSOpen; o := d.FieldList;', False, 'd.Free;', 'd: TDataSet;'),
    'TFieldDefs': ('TFieldDefs', 'd := HVDSOpen; o := d.FieldDefs;', False, 'd.Free;', 'd: TDataSet;'),
    'TDefCollection': ('TDefCollection', 'd := HVDSOpen; o := d.FieldDefs;', False, 'd.Free;', 'd: TDataSet;'),
    'TFieldDef': ('TFieldDef', "d := HVDSOpen; o := d.FieldDefs.Items[1];", False, 'd.Free;', 'd: TDataSet;'),
    'TNamedItem': ('TFieldDef', "d := HVDSOpen; o := d.FieldDefs.Items[1];", False, 'd.Free;', 'd: TDataSet;'),
    'TIndexDefs': ('TIndexDefs', 'd := HVDSOpen; o := TIndexDefs.Create(d);', False, 'o.Free; d.Free;', 'd: TDataSet;'),
    'TIndexDef': ('TIndexDef', 'd := HVDSOpen; x := TIndexDefs.Create(d); o := x.AddIndexDef;', False, 'x.Free; d.Free;', 'd: TDataSet; x: TIndexDefs;'),
    'TParams': ('TParams', 'o := TParams.Create;', False, 'o.Free;'),
    'TParam': ('TParam', "x := TParams.Create; o := x.CreateParam(ftInteger, 'P1', ptInput);", False, 'x.Free;', 'x: TParams;'),
    'TLookupList': ('TLookupList', 'o := TLookupList.Create;', False, 'o.Free;'),
}
DB_CLASS_GUARD = {'TLookupList': None}
DB_INT = INT | {'LARGEINT', 'INT64', 'TFIELDKIND_INT'}
DB_OVERRIDE = {
    'TDataSet.Active': "RB(o.Active); o.Active := False; RB(o.Active); o.Active := True; RB(o.Active);",
    'TDataSet.AggFields': "RB(o.AggFields <> nil); RI(o.AggFields.Count);",
    'TDataSet.BOF': "RB(o.BOF); o.Next; RB(o.BOF); o.First; RB(o.BOF);",
    'TDataSet.EOF': "RB(o.EOF); o.Last; o.Next; RB(o.EOF);",
    'TDataSet.CanModify': "RB(o.CanModify);",
    'TDataSet.DataSetField': "RB(o.DataSetField = nil); o.Active := False; o.DataSetField := nil; RB(o.DataSetField = nil);",
    'TDataSet.DataSource': "RB(o.DataSource = nil);",
    'TDataSet.DefaultFields': "RB(o.DefaultFields);",
    'TDataSet.Designer': "RB(o.Designer = nil);",
    'TDataSet.BlockReadSize': "RI(o.BlockReadSize); o.BlockReadSize := 2; RI(o.BlockReadSize); o.BlockReadSize := 0; RI(o.BlockReadSize);",
    'TDataSet.FieldCount': "RI(o.FieldCount);",
    'TDataSet.FieldDefs': "RI(o.FieldDefs.Count); o.Active := False; o.FieldDefs := o.FieldDefs; RI(o.FieldDefs.Count);",
    'TDataSet.FieldDefList': "RI(o.FieldDefList.Count); RS(o.FieldDefList.Strings[1]);",
    'TDataSet.Fields': "RI(o.Fields.Count); RS(o.Fields.Fields[1].FieldName);",
    'TDataSet.FieldList': "RI(o.FieldList.Count); RS(o.FieldList.Strings[1]);",
    'TDataSet.FieldValues': "v := o.FieldValues['NAME']; s := v; RS(s); o.Edit; v := 'zz'; o.FieldValues['NAME'] := v; RS(o.FieldByName('NAME').AsString); o.Cancel;|v: Variant; s: string;",
    'TDataSet.Found': "RB(o.Found); RB(o.FindFirst); RB(o.Found); RB(o.FindNext); RB(o.Found); RB(o.FindLast); RB(o.FindNext); RB(o.Found); RB(o.FindPrior);",
    'TDataSet.IsUnidirectional': "RB(o.IsUnidirectional);",
    'TDataSet.Modified': "RB(o.Modified); o.Edit; RB(o.Modified); o.FieldByName('ID').AsInteger := 5; RB(o.Modified); o.Cancel; RB(o.Modified);",
    'TDataSet.ObjectView': "RB(o.ObjectView); o.Active := False; o.ObjectView := True; RB(o.ObjectView); o.ObjectView := False; RB(o.ObjectView);",
    'TDataSet.RecordCount': "RI(o.RecordCount); o.Append; o.Post; RI(o.RecordCount); o.Delete; RI(o.RecordCount);",
    'TDataSet.RecNo': "RI(o.RecNo); o.RecNo := 2; RI(o.RecNo); o.RecNo := 77; RI(o.RecNo); o.Edit; RI(o.RecNo);",
    'TDataSet.RecordSize': "RB(o.RecordSize > 0);",
    'TDataSet.SparseArrays': "RB(o.SparseArrays); o.Active := False; o.SparseArrays := True; RB(o.SparseArrays); o.SparseArrays := False; RB(o.SparseArrays);",
    'TDataSet.State': "RI(Ord(o.State)); o.Edit; RI(Ord(o.State)); o.Cancel; o.Insert; RI(Ord(o.State)); o.Cancel; o.Close; RI(Ord(o.State));",
    'TDataSet.Filter': "RS(o.Filter); o.Filter := 'a=1'; RS(o.Filter);",
    'TDataSet.Filtered': "RB(o.Filtered); o.Filtered := True; RB(o.Filtered); o.Filtered := False; RB(o.Filtered);",
    'TDataSet.FilterOptions': "o.FilterOptions := [foCaseInsensitive]; RB(foCaseInsensitive in o.FilterOptions); RB(foNoPartialCompare in o.FilterOptions);",
    'TDataSet.AutoCalcFields': "RB(o.AutoCalcFields); o.AutoCalcFields := False; RB(o.AutoCalcFields); o.AutoCalcFields := True; RB(o.AutoCalcFields);",
    # TField on NAME, a string
    'TField.AsBCD': None,
    'TField.AsBoolean': "RB(TField(d.FieldByName('FLAG')).AsBoolean); TField(d.FieldByName('FLAG')).AsBoolean := False; RB(d.FieldByName('FLAG').AsBoolean); o.AsBoolean := True; RS(o.AsString);",
    'TField.AsCurrency': "RF(d.FieldByName('CUR').AsCurrency); d.FieldByName('CUR').AsCurrency := 1.5; RF(d.FieldByName('CUR').AsCurrency); RF(o.AsCurrency);",
    'TField.AsDateTime': "RF(d.FieldByName('WHN').AsDateTime); d.FieldByName('WHN').AsDateTime := 36526.5; RF(d.FieldByName('WHN').AsDateTime); RF(o.AsDateTime);",
    'TField.AsFloat': "RF(d.FieldByName('QTY').AsFloat); d.FieldByName('QTY').AsFloat := 2.5; RF(d.FieldByName('QTY').AsFloat); RF(o.AsFloat);",
    'TField.AsInteger': "RI(d.FieldByName('ID').AsInteger); d.FieldByName('ID').AsInteger := 9; RI(d.FieldByName('ID').AsInteger); RI(o.AsInteger);",
    'TField.AsString': "RS(o.AsString); o.AsString := 'abc'; RS(o.AsString); RS(d.FieldByName('ID').AsString); d.FieldByName('ID').AsString := '12'; RI(d.FieldByName('ID').AsInteger);",
    'TField.AsVariant': "v := o.AsVariant; s := v; RS(s); v := 'abc'; o.AsVariant := v; RS(o.AsString);|v: Variant; s: string;",
    'TField.Value': "v := o.Value; s := v; RS(s); v := 'abc'; o.Value := v; RS(o.AsString);|v: Variant; s: string;",
    'TField.AttributeSet': "RS(o.AttributeSet); o.AttributeSet := 'A1'; RS(o.AttributeSet);",
    'TField.Calculated': "RB(o.Calculated); o.Calculated := False; RB(o.Calculated);",
    'TField.CanModify': "RB(o.CanModify);",
    'TField.Dataset': "RB(o.Dataset = d);",
    'TField.DataSize': "RI(o.DataSize);",
    'TField.DataType': "RI(Ord(o.DataType));",
    'TField.DisplayName': "RS(o.DisplayName);",
    'TField.DisplayText': "RS(o.DisplayText);",
    'TField.EditMask': "RS(o.EditMask); o.EditMask := '999'; RS(o.EditMask);",
    'TField.EditMaskPtr': "o.EditMask := '999'; RS(o.EditMaskPtr);",
    'TField.FieldNo': "RI(o.FieldNo);",
    'TField.FullName': "RS(o.FullName);",
    'TField.IsIndexField': "RB(o.IsIndexField);",
    'TField.IsNull': "RB(o.IsNull); o.Clear; RB(o.IsNull);",
    'TField.Lookup': "RB(o.Lookup); o.Lookup := False; RB(o.Lookup);",
    'TField.LookupList': "RB(o.LookupList <> nil);",
    'TField.NewValue': "o.AsString := 'abc'; s := o.NewValue; RS(s);|s: string;",
    'TField.Offset': "RI(o.Offset);",
    'TField.OldValue': "s := o.OldValue; RS(s);|s: string;",
    'TField.ParentField': "RB(o.ParentField = nil); o.ParentField := nil; RB(o.ParentField = nil);",
    'TField.Size': "RI(o.Size);",
    'TField.Text': "RS(o.Text); o.Text := 'abc'; RS(o.Text);",
    'TField.ValidChars': "RB('a' in o.ValidChars);",
    'TField.FieldKind': "RI(Ord(o.FieldKind));",
    'TField.FieldName': "RS(o.FieldName);",
    'TField.Index': "RI(o.Index); o.Index := 0; RI(o.Index);",
    'TField.HasConstraints': "RB(o.HasConstraints);",
    'TField.LookupDataSet': "RB(o.LookupDataSet = nil); o.LookupDataSet := nil; RB(o.LookupDataSet = nil);",
    'TField.ReadOnly': "RB(o.ReadOnly); o.ReadOnly := True; RB(o.ReadOnly); RB(o.CanModify); o.ReadOnly := False;",
    'TField.Required': "o.Required := True; RB(o.Required); o.Required := False; RB(o.Required);",
    'TField.Visible': "o.Visible := False; RB(o.Visible); o.Visible := True; RB(o.Visible);",
    'TField.Alignment': "o.Alignment := taCenter; RI(Ord(o.Alignment));",
    'TField.AutoGenerateValue': "o.AutoGenerateValue := arDefault; RI(Ord(o.AutoGenerateValue));",
    'TField.DisplayWidth': "RI(o.DisplayWidth); o.DisplayWidth := 7; RI(o.DisplayWidth);",
    'TField.ProviderFlags': "o.ProviderFlags := [pfInKey]; RB(pfInKey in o.ProviderFlags); RB(pfInWhere in o.ProviderFlags);",
    'TField.Origin': "o.Origin := 'T1'; RS(o.Origin);",
    # the classes of a value
    'TStringField.Value': "RS(o.Value); o.Value := 'xy'; RS(o.Value);",
    'TStringField.FixedChar': "o.FixedChar := True; RB(o.FixedChar); o.FixedChar := False; RB(o.FixedChar);",
    'TStringField.Transliterate': "o.Transliterate := False; RB(o.Transliterate); o.Transliterate := True; RB(o.Transliterate);",
    'TWideStringField.Value': "RS(o.Value); o.Value := 'xy'; RS(o.Value);",
    'TNumericField.DisplayFormat': "o.DisplayFormat := '0.00'; RS(o.DisplayFormat); RS(o.DisplayText);",
    'TNumericField.EditFormat': "o.EditFormat := '0.00'; RS(o.EditFormat); RS(o.Text);",
    'TIntegerField.Value': "RI(o.Value); o.Value := 7; RI(o.Value);",
    'TIntegerField.MaxValue': "o.MaxValue := 7; RI(o.MaxValue); o.Value := 9; RI(o.Value);",
    'TIntegerField.MinValue': "o.MinValue := 2; RI(o.MinValue); o.Value := 1; RI(o.Value);",
    'TLargeintField.AsLargeInt': "RI(o.AsLargeInt); o.AsLargeInt := 7000000000; RI(o.AsLargeInt);",
    'TLargeintField.Value': "RI(o.Value); o.Value := 7000000000; RI(o.Value);",
    'TLargeintField.MaxValue': "o.MaxValue := 7000000000; RI(o.MaxValue);",
    'TLargeintField.MinValue': "o.MinValue := -7000000000; RI(o.MinValue);",
    'TFloatField.Value': "RF(o.Value); o.Value := 2.5; RF(o.Value);",
    'TFloatField.Currency': "o.Currency := True; RB(o.Currency); o.Currency := False; RB(o.Currency);",
    'TFloatField.MaxValue': "o.MaxValue := 2.5; RF(o.MaxValue);",
    'TFloatField.MinValue': "o.MinValue := 0.5; RF(o.MinValue);",
    'TFloatField.Precision': "RI(o.Precision); o.Precision := 5; RI(o.Precision);",
    'TBooleanField.Value': "RB(o.Value); o.Value := False; RB(o.Value);",
    'TBooleanField.DisplayValues': "o.DisplayValues := 'yes;no'; RS(o.DisplayValues); RS(o.DisplayText);",
    'TDateTimeField.Value': "RF(o.Value); o.Value := 36526.5; RF(o.Value);",
    'TDateTimeField.DisplayFormat': "o.DisplayFormat := 'yyyy'; RS(o.DisplayFormat); RS(o.DisplayText);",
    'TBCDField.Value': "RF(o.Value); o.Value := 2.5; RF(o.Value);",
    'TBCDField.Currency': "o.Currency := True; RB(o.Currency); o.Currency := False; RB(o.Currency);",
    'TBCDField.MaxValue': "o.MaxValue := 2.5; RF(o.MaxValue);",
    'TBCDField.MinValue': "o.MinValue := 0.5; RF(o.MinValue);",
    'TBCDField.Precision': "RI(o.Precision); o.Precision := 5; RI(o.Precision);",
    'TFMTBCDField.Value': None,
    'TFMTBCDField.Currency': "o.Currency := True; RB(o.Currency); o.Currency := False; RB(o.Currency);",
    'TFMTBCDField.MaxValue': "o.MaxValue := '9'; RS(o.MaxValue);",
    'TFMTBCDField.MinValue': "o.MinValue := '1'; RS(o.MinValue);",
    'TFMTBCDField.Precision': "RI(o.Precision); o.Precision := 5; RI(o.Precision);",
    'TBlobField.BlobSize': "RI(o.BlobSize);",
    'TBlobField.Modified': "RB(o.Modified); o.Modified := True; RB(o.Modified); o.Modified := False; RB(o.Modified);",
    'TBlobField.Value': "RS(o.AsString); o.AsString := 'blobby'; RS(o.AsString); RI(o.BlobSize);",
    'TBlobField.Transliterate': "o.Transliterate := True; RB(o.Transliterate); o.Transliterate := False; RB(o.Transliterate);",
    'TBlobField.BlobType': "RI(Ord(o.BlobType)); o.BlobType := ftMemo; RI(Ord(o.BlobType));",
    'TBlobField.GraphicHeader': "o.GraphicHeader := False; RB(o.GraphicHeader); o.GraphicHeader := True; RB(o.GraphicHeader);",
    'TObjectField.FieldCount': "RI(o.FieldCount);",
    'TObjectField.Fields': "RB(o.Fields <> nil); RI(o.Fields.Count);",
    'TObjectField.FieldValues': "v := 7; try o.FieldValues[0] := v; RN('w'); except RN('!w'); end; try v := o.FieldValues[0]; RN('r'); except RN('!r'); end;|v: Variant;",
    'TObjectField.UnNamed': "RB(o.UnNamed);",
    'TObjectField.ObjectType': "o.ObjectType := 'T1'; RS(o.ObjectType);",
    'TDataSetField.NestedDataSet': "RB(o.NestedDataSet <> nil);",
    'TDataSetField.IncludeObjectField': "o.IncludeObjectField := True; RB(o.IncludeObjectField); o.IncludeObjectField := False; RB(o.IncludeObjectField);",
    'TReferenceField.ReferenceTableName': "o.ReferenceTableName := 'T1'; RS(o.ReferenceTableName);",
    # the rest
    'TFields.Count': "RI(o.Count);",
    'TFields.Dataset': "RB(o.Dataset = d);",
    'TFields.Fields': "RS(o.Fields[1].FieldName); o.Fields[0] := o.Fields[0]; RB(o.Fields[99] = nil);",
    'TFieldList.Fields': "RS(o.Fields[1].FieldName);",
    'TFieldDefList.FieldDefs': "RS(o.FieldDefs[1].Name);",
    'TFieldDefs.HiddenFields': "o.HiddenFields := True; RB(o.HiddenFields); o.HiddenFields := False; RB(o.HiddenFields);",
    'TFieldDefs.Items': "RS(o.Items[1].Name); RI(o.Count); o.Items[1] := o.Items[1]; RS(o.Items[1].Name);",
    'TFieldDefs.ParentDef': "RB(o.ParentDef = nil);",
    'TFieldDef.FieldClass': None,
    'TFieldDef.FieldNo': "RI(o.FieldNo); o.FieldNo := 9; RI(o.FieldNo);",
    'TFieldDef.InternalCalcField': "o.InternalCalcField := True; RB(o.InternalCalcField); o.InternalCalcField := False; RB(o.InternalCalcField);",
    'TFieldDef.ParentDef': "RB(o.ParentDef = nil);",
    'TFieldDef.Required': "o.Required := True; RB(o.Required); o.Required := False; RB(o.Required);",
    'TFieldDef.Attributes': "o.Attributes := [faRequired]; RB(faRequired in o.Attributes); RB(faReadonly in o.Attributes);",
    'TFieldDef.ChildDefs': "RB(o.ChildDefs <> nil); RI(o.ChildDefs.Count); o.ChildDefs := o.ChildDefs;",
    'TFieldDef.DataType': "RI(Ord(o.DataType)); o.DataType := ftInteger; RI(Ord(o.DataType));",
    'TFieldDef.Precision': "o.Precision := 3; RI(o.Precision);",
    'TFieldDef.Size': "RI(o.Size); o.Size := 9; RI(o.Size);",
    'TDefCollection.Dataset': "RB(o.Dataset = d);",
    'TDefCollection.Updated': "RB(o.Updated); o.Updated := True; RB(o.Updated); o.Updated := False; RB(o.Updated);",
    'TNamedItem.Name': "RS(o.Name); o.Name := 'XX'; RS(o.Name);",
    'TIndexDefs.Items': "x := o.AddIndexDef; x.Name := 'I1'; RS(o.Items[0].Name); o.Items[0] := x;|x: TIndexDef;",
    'TIndexDef.FieldExpression': "o.Fields := 'ID'; RS(o.FieldExpression);",
    'TIndexDef.Options': "o.Options := [ixUnique]; RB(ixUnique in o.Options); RB(ixPrimary in o.Options);",
    'TParams.Items': "x := o.CreateParam(ftInteger, 'P1', ptInput); RB(o.Items[0] = x); o.Items[0] := x;|x: TParam;",
    'TParams.ParamValues': "o.CreateParam(ftInteger, 'P1', ptInput); v := 7; o.ParamValues['P1'] := v; v := o.ParamValues['P1']; s := v; RS(s);|v: Variant; s: string;",
    'TParam.AsBCD': "o.AsBCD := 2.5; RF(o.AsBCD);",
    'TParam.AsFMTBCD': None,
    'TParam.AsBlob': "{{o.AsBlob := 'abc'; RS(o.AsBlob);~RS('abc');}}",
    'TParam.AsBoolean': "o.AsBoolean := True; RB(o.AsBoolean);",
    'TParam.AsCurrency': "o.AsCurrency := 2.5; RF(o.AsCurrency);",
    'TParam.AsDate': "o.AsDate := 36526; RF(o.AsDate);",
    'TParam.AsDateTime': "o.AsDateTime := 36526.5; RF(o.AsDateTime);",
    'TParam.AsFloat': "o.AsFloat := 2.5; RF(o.AsFloat);",
    'TParam.AsInteger': "o.AsInteger := 7; RI(o.AsInteger);",
    'TParam.AsSmallInt': "o.AsSmallInt := 7; RI(o.AsSmallInt);",
    'TParam.AsMemo': "o.AsMemo := 'abc'; RS(o.AsMemo);",
    'TParam.AsString': "o.AsString := 'abc'; RS(o.AsString);",
    'TParam.AsTime': "o.AsTime := 0.5; RF(o.AsTime);",
    'TParam.AsWord': "o.AsWord := 7; RI(o.AsWord);",
    'TParam.Bound': "RB(o.Bound); o.Bound := True; RB(o.Bound);",
    'TParam.IsNull': "RB(o.IsNull); o.AsInteger := 7; RB(o.IsNull); o.Clear; RB(o.IsNull);",
    'TParam.NativeStr': "o.AsString := 'abc'; RS(o.NativeStr); o.NativeStr := 'xy'; RS(o.NativeStr);",
    'TParam.Text': "o.Text := '12'; RS(o.Text);",
    'TParam.DataType': "RI(Ord(o.DataType)); o.DataType := ftString; RI(Ord(o.DataType));",
    'TParam.Precision': "o.Precision := 3; RI(o.Precision);",
    'TParam.NumericScale': "o.NumericScale := 3; RI(o.NumericScale);",
    'TParam.Size': "o.Size := 3; RI(o.Size);",
    'TParam.Name': "RS(o.Name); o.Name := 'P2'; RS(o.Name);",
    'TParam.ParamType': "RI(Ord(o.ParamType)); o.ParamType := ptOutput; RI(Ord(o.ParamType));",
    'TParam.Value': "v := 7; o.Value := v; v := o.Value; s := v; RS(s);|v: Variant; s: string;",
}
DB_METHODS = [
    ('TDataSet', 'ActiveBuffer', "{{o.ActiveBuffer; RB(True);~RB(Pointer(o.ActiveBuffer) <> nil);}}"),
    ('TDataSet', 'Append, Post', "o.Append; RI(Ord(o.State)); o.FieldByName('ID').AsInteger := 9; o.Post; RI(o.RecordCount); RI(o.FieldByName('ID').AsInteger);"),
    ('TDataSet', 'AppendRecord', "o.AppendRecord([9, 'abc']); RI(o.RecordCount); RS(o.FieldByName('NAME').AsString);"),
    ('TDataSet', 'InsertRecord', "o.Next; o.InsertRecord([9, 'abc']); RI(o.RecordCount); RS(o.FieldByName('NAME').AsString); o.First; RS(o.FieldByName('NAME').AsString);"),
    ('TDataSet', 'SetFields', "o.Edit; o.SetFields([9, 'abc']); RI(Ord(o.State)); RS(o.FieldByName('NAME').AsString);"),
    ('TDataSet', 'Cancel', "o.Edit; o.FieldByName('NAME').AsString := 'zz'; o.Cancel; RS(o.FieldByName('NAME').AsString); RI(Ord(o.State));"),
    ('TDataSet', 'CheckBrowseMode', "o.Edit; o.FieldByName('NAME').AsString := 'zz'; o.CheckBrowseMode; RI(Ord(o.State)); RS(o.FieldByName('NAME').AsString);"),
    ('TDataSet', 'ClearFields', "o.Edit; o.ClearFields; RB(o.FieldByName('NAME').IsNull); o.Cancel;"),
    ('TDataSet', 'Close, Open', "o.Close; RB(o.Active); o.Open; RB(o.Active); RI(o.RecordCount);"),
    ('TDataSet', 'ControlsDisabled, DisableControls, EnableControls', "RB(o.ControlsDisabled); o.DisableControls; RB(o.ControlsDisabled); o.EnableControls; RB(o.ControlsDisabled);"),
    ('TDataSet', 'CreateBlobStream', "o.Edit; x := o.CreateBlobStream(o.FieldByName('NOTE'), bmWrite); x.Free; o.Post; x := o.CreateBlobStream(o.FieldByName('NOTE'), bmRead); RI(x.Size); x.Free;|x: TStream;"),
    ('TDataSet', 'CursorPosChanged, UpdateCursorPos', "o.Next; o.CursorPosChanged; o.UpdateCursorPos; RI(o.RecNo);"),
    ('TDataSet', 'Delete', "o.Delete; RI(o.RecordCount); RI(o.FieldByName('ID').AsInteger);"),
    ('TDataSet', 'Edit, Post', "o.Edit; o.FieldByName('NAME').AsString := 'zz'; o.Post; o.First; RS(o.FieldByName('NAME').AsString);"),
    ('TDataSet', 'FieldByName', "RS(o.FieldByName('name').FieldName); RS(o.FieldByName('NOSUCH').FieldName);"),
    ('TDataSet', 'FindField', "RB(o.FindField('name') <> nil); RB(o.FindField('NOSUCH') = nil);"),
    ('TDataSet', 'First, Last, Next, Prior, MoveBy', "o.Last; RI(o.RecNo); o.Prior; RI(o.RecNo); o.First; RI(o.RecNo); o.Next; RI(o.RecNo); RI(o.MoveBy(1)); RI(o.RecNo); RI(o.MoveBy(5)); RI(o.MoveBy(-5)); RI(o.MoveBy(0));"),
    ('TDataSet', 'GetFieldNames', "x := TStringList.Create; o.GetFieldNames(x); RI(x.Count); RS(x[1]); x.Free;|x: TStringList;"),
    ('TDataSet', 'Insert', "o.Next; o.Insert; RI(Ord(o.State)); o.FieldByName('ID').AsInteger := 9; o.Post; RI(o.RecordCount);"),
    ('TDataSet', 'IsEmpty', "RB(o.IsEmpty); o.Delete; o.Delete; o.Delete; RB(o.IsEmpty); RB(o.EOF); RB(o.BOF);"),
    ('TDataSet', 'IsLinkedTo', "RB(o.IsLinkedTo(nil));"),
    ('TDataSet', 'IsSequenced', "RB(o.IsSequenced);"),
    ('TDataSet', 'Refresh', "o.Next; o.Refresh; RI(o.RecNo);"),
    ('TDataSet', 'UpdateRecord', "o.Edit; o.UpdateRecord; RI(Ord(o.State));"),
    ('TDataSet', 'UpdateStatus', "RI(Ord(o.UpdateStatus));"),
    ('TDataSet', 'Post out of an edit', "o.Post; RN('posted');"),
    ('TDataSet', 'Edit on a closed data set', "o.Close; o.Edit; RN('edited');"),
    ('TDataSet', 'a field on a closed data set', "o.Close; RN(o.FieldByName('ID').FieldName);"),
    ('TField', 'Clear', "o.Clear; RB(o.IsNull);"),
    ('TField', 'CurValue', "s := o.CurValue; RS(s);|s: string;"),
    ('TField', 'NewValue write', "v := 'abc'; o.NewValue := v; RS(o.AsString);|v: Variant;"),
    ('TField', 'ValidChars write', "o.ValidChars := ['a', 'b']; RB('a' in o.ValidChars); RB('c' in o.ValidChars); RB(o.IsValidChar('c'));"),
    ('TField', 'on its own', "x := TStringField.Create(nil); x.FieldName := 'NN'; RS(x.FieldName); x.Size := 5; RI(x.Size); x.Dataset := nil; RB(x.Dataset = nil); x.ReadOnly := True; RB(x.ReadOnly); RS(x.DisplayName); RB(x.CanModify); try RS(x.AsString); except RN('no data set'); end; x.Free;|x: TField;"),
    ('TField', 'lookup keys', "x := TStringField.Create(nil); RS(x.LookupKeyFields); x.LookupKeyFields := 'ID'; RS(x.LookupKeyFields); RS(x.LookupResultField); x.LookupResultField := 'NAME'; RS(x.LookupResultField); RS(x.KeyFields); x.KeyFields := 'ID'; RS(x.KeyFields); x.Free;|x: TField;"),
    ('TField', 'lookup cache', "RB(o.LookupCache); o.LookupCache := True; RB(o.LookupCache); o.LookupCache := False;"),
    ('TField', 'FocusControl', "o.FocusControl; RB(o.IsNull);"),
    ('TField', 'IsValidChar', "RB(o.IsValidChar('a')); RB(d.FieldByName('ID').IsValidChar('a')); RB(d.FieldByName('ID').IsValidChar('1'));"),
    ('TField', 'RefreshLookupList', "o.RefreshLookupList; RB(o.IsNull);"),
    ('TField', 'SetFieldType', "o.SetFieldType(ftString); RI(Ord(o.DataType));"),
    ('TField', 'Assign', "o.Assign(d.FieldByName('NAME')); RS(o.AsString);"),
    ('TBlobField', 'LoadFromStream, SaveToStream', "x := TStringStream.Create('abc'); o.LoadFromStream(x); x.Free; RI(o.BlobSize); m := TMemoryStream.Create; o.SaveToStream(m); RI(m.Size); m.Free;|x: TStringStream; m: TMemoryStream;"),
    ('TMemoField', 'text', "RS(o.AsString); o.AsString := 'memo'; RS(o.AsString); RS(o.DisplayText); RS(o.Value);"),
    ('TGraphicField', 'the kind', "RI(Ord(o.BlobType)); RI(o.BlobSize);"),
    ('TGuidField', 'a guid', "o.AsString := '{00000000-0000-0000-0000-000000000000}'; RS(o.AsString); RI(o.Size);"),
    ('TVariantField', 'unbound', "RI(Ord(o.DataType));"),
    ('TFields', 'Add, Remove, IndexOf, Clear', "RI(o.IndexOf(o.Fields[1])); x := o.Fields[1]; o.Remove(x); RI(o.Count); RI(o.IndexOf(x)); o.Add(x); RI(o.Count);|x: TField;"),
    ('TFields', 'Create', "x := TFields.Create(d); RI(x.Count); RB(x.Dataset = d); x.Free;|x: TFields;"),
    ('TFields', 'FieldByNumber', "RS(o.FieldByNumber(2).FieldName); RB(o.FieldByNumber(99) = nil);"),
    ('TFields', 'GetFieldNames', "x := TStringList.Create; o.GetFieldNames(x); RI(x.Count); RS(x[1]); x.Free;|x: TStringList;"),
    ('TFieldList', 'FieldByName, Find', "RS(o.FieldByName('NAME').FieldName); RB(o.Find('NAME') <> nil); RB(o.Find('NOSUCH') = nil);"),
    ('TFieldDefList', 'FieldByName', "RS(o.FieldByName('NAME').Name);"),
    ('TFlatList', 'Create, Update', "o.Update; RI(o.Count); x := TFieldList.Create(d); RI(x.Count); x.Free; RB(o.Dataset = d);|x: TFieldList;"),
    ('TIndexDefs', 'Create, AddIndexDef, Update', "o.Update; RI(o.Count); x := o.AddIndexDef; x.Name := 'I1'; RI(o.Count);|x: TIndexDef;"),
    ('TIndexDef', 'the strings', "o.CaseInsFields := 'A'; RS(o.CaseInsFields); o.DescFields := 'B'; RS(o.DescFields); o.Expression := 'C'; RS(o.Expression); o.Fields := 'D'; RS(o.Fields); o.Source := 'E'; RS(o.Source); o.GroupingLevel := 2; RI(o.GroupingLevel);"),
    ('TFieldDefs', 'Create, AddFieldDef, Add, Update', "x := TFieldDefs.Create(d); y := x.AddFieldDef; y.Name := 'F1'; RI(x.Count); x.Add('F2', ftInteger, 0, True); RI(x.Count); RB(x.Items[1].Required); x.Update; x.Free;|x: TFieldDefs; y: TFieldDef;"),
    ('TFieldDef', 'Create, AddChild, HasChildDefs', "RB(o.HasChildDefs); x := o.AddChild; x.Name := 'C1'; RB(o.HasChildDefs); RI(o.ChildDefs.Count); RB(x.ParentDef = o);|x: TFieldDef;"),
    ('TFieldDef', 'Create of the collection', "RI(d.FieldDefs.Count); x := TFieldDef.Create(d.FieldDefs); x.Name := 'F9'; RS(x.Name); RI(d.FieldDefs.Count);|x: TFieldDef;"),
    ('TDefCollection', 'GetItemNames, Find, IndexOf', "x := TStringList.Create; o.GetItemNames(x); RI(x.Count); RS(x[1]); x.Free; RB(o.Find('NAME') <> nil); RB(o.Find('NOSUCH') = nil); RI(o.IndexOf('NAME')); RI(o.IndexOf('NOSUCH'));|x: TStringList;"),
    ('TFieldDefs', 'Find', "RS(o.Find('NAME').Name); RS(o.Find('NOSUCH').Name);"),
    ('TIndexDefs', 'Add, Find, FindIndexForFields, GetIndexForFields', "o.Add('I1', 'ID', [ixUnique]); RI(o.Count); RS(o.Find('I1').Fields); RS(o.FindIndexForFields('ID').Name); RB(o.GetIndexForFields('NAME', False) = nil); RS(o.Find('NOSUCH').Name);"),
    ('TIndexDef', 'Create in full', "y := TIndexDef.Create(x, 'I2', 'ID', [ixUnique]); RS(y.Name); RS(y.Fields);|y: TIndexDef;"),
    ('TParams', 'CreateParam, FindParam, ParamByName', "x := o.CreateParam(ftString, 'P1', ptInput); RB(o.FindParam('P1') = x); RB(o.FindParam('P2') = nil); RB(o.ParamByName('P1') = x); RB(o.ParamByName('P2') = nil);|x: TParam;"),
    ('TParams', 'ParseSQL', "RS(o.ParseSQL('select :a, :b from t', True)); RI(o.Count); RS(o.Items[1].Name);"),
    ('TParams', 'AssignValues, AddParam, RemoveParam, IsEqual', "x := TParams.Create; y := x.CreateParam(ftInteger, 'P1', ptInput); y.AsInteger := 3; RB(o.IsEqual(x)); o.CreateParam(ftInteger, 'P1', ptInput); RB(o.IsEqual(x)); o.AssignValues(x); RI(o.Items[0].AsInteger); x.RemoveParam(y); RI(x.Count); o.AddParam(y); RI(o.Count); x.Free;|x: TParams; y: TParam;"),
    ('TParams', 'GetParamList', "RI(o.Count);"),
    ('TParam', 'AssignField, AssignFieldValue', "d := HVDSOpen; o.AssignField(d.FieldByName('NAME')); RS(o.AsString); RI(Ord(o.DataType)); v := 'abc'; o.AssignFieldValue(d.FieldByName('ID'), v); RI(Ord(o.DataType)); d.Free;|d: TDataSet; v: Variant;"),
    ('TParam', 'Clear, GetDataSize', "o.AsInteger := 7; RI(o.GetDataSize); o.Clear; RB(o.IsNull);"),
    ('TParam', 'LoadFromStream', "m := TStringStream.Create('abc'); o.LoadFromStream(m, ftBlob); m.Free; RI(o.GetDataSize);|m: TStringStream;"),
]
# events of the data set: the action that fires it; script only, Delphi needs another syntax for a method
DS_EVENTS = {
    'BeforeOpen': ('o.Close; o.Open;', 'fired'), 'AfterOpen': ('o.Close; o.Open;', 'fired'),
    'BeforeClose': ('o.Close;', 'fired'), 'AfterClose': ('o.Close;', 'fired'),
    'BeforeInsert': ('o.Insert; o.Cancel;', 'fired'), 'AfterInsert': ('o.Insert; o.Cancel;', 'fired'),
    'BeforeEdit': ('o.Edit; o.Cancel;', 'fired'), 'AfterEdit': ('o.Edit; o.Cancel;', 'fired'),
    'BeforePost': ('o.Edit; o.Post;', 'fired'), 'AfterPost': ('o.Edit; o.Post;', 'fired'),
    'BeforeCancel': ('o.Edit; o.Cancel;', 'fired'), 'AfterCancel': ('o.Edit; o.Cancel;', 'fired'),
    'BeforeDelete': ('o.Delete;', 'fired'), 'AfterDelete': ('o.Delete;', 'fired'),
    'BeforeScroll': ('o.Next;', 'fired'), 'AfterScroll': ('o.Next;', 'fired'),
    'BeforeRefresh': ('o.Refresh;', 'fired'), 'AfterRefresh': ('o.Refresh;', 'fired'),
    'OnNewRecord': ('o.Insert; o.Cancel;', 'fired'),
    'OnCalcFields': ('RN(\'nothing to calculate\');', 'nothing to calculate'),
}


def add_db_events(g, cls):
    for name, (act, want) in DS_EVENTS.items():
        src = (f"var o: TDataSet; e: TDataSetNotifyEvent;\nprocedure H(Dataset: TDataSet);\nbegin\n  RN('fired');\nend;\n"
               f"begin\n  o := HVDSOpen;\n  o.{name} := @H;\n  e := o.{name};\n  o.{name} := nil;\n  o.{name} := e;\n  {act}\n  o.{name} := nil;\n  o.Free;\nend.")
        g.script_only(f'TDataSet.{name}', src, want)
    g.script_only('TDataSet.OnFilterRecord',
                  "var o: TDataSet; e: TFilterRecordEvent;\nprocedure H(Dataset: TDataSet; var Accept: Boolean);\nbegin\n  Accept := Dataset.FieldByName('ID').AsInteger <> 2;\nend;\n"
                  "begin\n  o := HVDSOpen;\n  o.OnFilterRecord := @H;\n  e := o.OnFilterRecord;\n  o.OnFilterRecord := e;\n  o.Filtered := True;\n  o.First;\n  RI(o.FieldByName('ID').AsInteger);\n  o.Next;\n  RI(o.FieldByName('ID').AsInteger);\n  o.Filtered := False;\n  o.OnFilterRecord := nil;\n  o.Free;\nend.", '1,3')
    for name, fail, act in (('OnPostError', 'True, False', 'o.Edit; o.Post;'), ('OnDeleteError', 'False, True', 'o.Delete;')):
        g.script_only(f'TDataSet.{name}',
                      f"var o: TDataSet; e: TDataSetErrorEvent;\nprocedure H(Dataset: TDataSet; E: TObject; var Action: TDataAction);\nbegin\n  RB(E <> nil);\n  RI(Ord(Action));\n  Action := daAbort;\nend;\n"
                      f"begin\n  o := HVDSOpen;\n  o.{name} := @H;\n  e := o.{name};\n  o.{name} := e;\n  HVDSFail(o, {fail});\n  try\n    {act}\n    RN('no raise');\n  except\n    RN('aborted');\n  end;\n  HVDSFail(o, False, False);\n  o.{name} := nil;\n  o.Free;\nend.", 'T,0,aborted')
    g.script_only('TDataSet.OnEditError',
                  "var o: TDataSet; e: TDataSetErrorEvent;\nprocedure H(Dataset: TDataSet; E: TObject; var Action: TDataAction);\nbegin\nend;\nbegin\n  o := HVDSOpen;\n  o.OnEditError := @H;\n  e := o.OnEditError;\n  o.OnEditError := e;\n  RN('set');\n  o.OnEditError := nil;\n  o.Free;\nend.", 'set')
    # the field's
    g.script_only('TLookupList.Add, ValueOfKey, Clear', "var o: TLookupList; v: Variant; s: string;\nbegin\n  o := TLookupList.Create;\n  o.Add('a', 1);\n  o.Add('b', 2);\n  v := o.ValueOfKey('b');\n  s := v;\n  RS(s);\n  o.Clear;\n  v := o.ValueOfKey('a');\n  RB(VarIsNull(v));\n  o.Free;\nend.", '2,T', guard='!HOST2009UP')
    g.script_only('TDefaultLookupList.Add, ValueOfKey, Clear', "var o: TLookupList; v: Variant; s: string;\nbegin\n  o := TDefaultLookupList.Create;\n  o.Add('a', 1);\n  o.Add('b', 2);\n  v := o.ValueOfKey('b');\n  s := v;\n  RS(s);\n  o.Clear;\n  v := o.ValueOfKey('a');\n  RB(VarIsNull(v));\n  o.Free;\nend.", '2,T', guard='HOST2009UP')
    g.script_only('TLookupList is abstract', "var o: TLookupList;\nbegin\n  o := TLookupList.Create;\n  try\n    o.Add('a', 1);\n    RN('added');\n  except\n    RN('!');\n  end;\n  o.Free;\nend.", '!', guard='HOST2009UP')
    g.script_only('TField.OnChange',
                  "var o: TDataSet; f: TField; e: TFieldNotifyEvent;\nprocedure H(Sender: TField);\nbegin\n  RS(Sender.FieldName);\nend;\nbegin\n  o := HVDSOpen;\n  f := o.FieldByName('NAME');\n  f.OnChange := @H;\n  e := f.OnChange;\n  f.OnChange := e;\n  o.Edit;\n  f.AsString := 'x';\n  o.Cancel;\n  f.OnChange := nil;\n  o.Free;\nend.", 'NAME')
    g.script_only('TField.OnValidate',
                  "var o: TDataSet; f: TField; e: TFieldNotifyEvent;\nprocedure H(Sender: TField);\nbegin\n  RS(Sender.AsString);\n  RaiseException(erCustomError, 'no');\nend;\nbegin\n  o := HVDSOpen;\n  f := o.FieldByName('NAME');\n  f.OnValidate := @H;\n  e := f.OnValidate;\n  f.OnValidate := e;\n  o.Edit;\n  try\n    f.AsString := 'x';\n    RN('no raise');\n  except\n    RN('refused');\n  end;\n  RS(f.AsString);\n  o.Cancel;\n  f.OnValidate := nil;\n  o.Free;\nend.", 'x,refused,alpha')
    g.script_only('TField.OnGetText',
                  "var o: TDataSet; f: TField; e: TFieldGetTextEvent;\nprocedure H(Sender: TField; var Text: string; DisplayText: Boolean);\nbegin\n  RB(DisplayText);\n  Text := 'shown';\nend;\nbegin\n  o := HVDSOpen;\n  f := o.FieldByName('NAME');\n  f.OnGetText := @H;\n  e := f.OnGetText;\n  f.OnGetText := e;\n  RS(f.DisplayText);\n  RS(f.Text);\n  HVFieldText(f);\n  f.OnGetText := nil;\n  o.Free;\nend.", 'T,shown,F,shown,T,shown')
    g.script_only('TField.OnSetText',
                  "var o: TDataSet; f: TField; e: TFieldSetTextEvent;\nprocedure H(Sender: TField; const Text: string);\nbegin\n  Sender.AsString := Text + '!';\nend;\nbegin\n  o := HVDSOpen;\n  f := o.FieldByName('NAME');\n  f.OnSetText := @H;\n  e := f.OnSetText;\n  f.OnSetText := e;\n  o.Edit;\n  f.Text := 'abc';\n  RS(f.AsString);\n  o.Cancel;\n  f.OnSetText := nil;\n  o.Free;\nend.", 'abc!')


def parse_db():
    text = source('uPSC_DB')
    rx = re.compile(r"RegClassS\(cl,\s*(?:\{\$IFDEF FPC\}'\w+'\{\$ELSE\})?'(\w+)'(?:\{\$ENDIF\})?\s*,\s*'(\w+)'\)\s*do", re.I)
    classes = {}
    order = []
    cur = None
    types = {}
    for line in text.splitlines():
        if line.lstrip().startswith('//'):
            continue
        m = rx_type.search(line)
        if m:
            types.setdefault(m.group(1).upper(), m.group(2))
        if re.match(r'(procedure|function)\b', line, re.I):
            cur = None
        m = rx.search(line)
        if m:
            cur = m.group(2)
            if cur not in classes:
                classes[cur] = []
                order.append(cur)
            continue
        m = rx_prop.search(line)
        if m and cur is not None and not any(p[0].upper() == m.group(1).upper() for p in classes[cur]):
            classes[cur].append((m.group(1), m.group(2), m.group(3).lower()))
    return order, classes, types


def build_db():
    order, classes, types = parse_db()
    _, vcl_types = parse()
    for k, v in vcl_types.items():
        types.setdefault(k, v)
    g = Gen()
    known_classes = {c.upper() for c in order}
    for name in order:
        if name not in DB_MAKE:
            continue
        m = DB_MAKE[name]
        con, setup, form = m[0], m[1], m[2]
        teardown = m[3] if len(m) > 3 else ''
        extra = m[4] if len(m) > 4 else ''
        for prop, typ, access in classes[name]:
            key = name + '.' + prop
            if key in DB_OVERRIDE:
                v = DB_OVERRIDE[key]
                if v is None:
                    continue
                st, x = (v.rsplit('|', 1) + [''])[:2]
            else:
                r = db_stmts(prop, typ, access, types, known_classes)
                if r is None:
                    print('  without a test:', key, typ)
                    continue
                st, x = r
            if typ.upper().endswith('EVENT'):
                continue
            g.both(key, f'o: {name}; {extra} {x}'.strip(), f'o: {con}; {extra} {x}'.strip(), setup, st, teardown, False,
                   guard=DB_GUARD.get(key) or DB_GUARD.get(name), known=DB_KNOWN.get(key))
    for cls, title, body in DB_METHODS:
        m = DB_MAKE[cls]
        con, setup, teardown = m[0], m[1], (m[3] if len(m) > 3 else '')
        extra = m[4] if len(m) > 4 else ''
        st, x = (body.rsplit('|', 1) + [''])[:2]
        key = cls + '.' + title
        g.both(key + '()', f'o: {cls}; {extra} {x}'.strip(), f'o: {con}; {extra} {x}'.strip(), setup, st, teardown, False,
               guard=DB_GUARD.get(key) or DB_GUARD.get(cls), known=DB_KNOWN.get(key))
    add_db_events(g, 'TDataSet')
    for name, src in DB_DECLARED:
        g.compile_only.append((name, src, None))
    for name, src, why in DB_DROPPED:
        g.compile_only_known.append((name, src, NO_CLASSREF + why))
    return g


# what the hand-written uPSC_DB declared with a type nothing declared (the compiler dropped it): the generated
# unit has the type
DB_DECLARED = [
    ('TField.AsBCD', "var o: TField; begin o.AsBCD := o.AsBCD; end."),
    ('TFMTBCDField.Value', "var o: TFMTBCDField; x: TBCD; begin x := o.Value; end."),
    ('TParam.AsFMTBCD', "var o: TParam; begin o.AsFMTBCD := o.AsFMTBCD; end."),
]
NO_CLASSREF = 'LIMIT: a class reference type is not imported yet (Generator/loss): '
DB_DROPPED = [
    ('TCollection.ItemClass', "var o: TCollection; begin if o.ItemClass = nil then o := nil; end.", 'TCollectionItemClass'),
    ('TFieldDef.FieldClass', "var o: TFieldDef; x: TObject; begin if o.FieldClass = nil then x := nil; end.", 'TFieldClass'),
]
DB_GUARD = {'TWideStringField': 'HOST2009UP'}
# known faults of single members of DB (the generated unit declares TDataSet.Designer's and TField.FieldKind's
# types, which the hand-written one named and nothing declared)
DB_KNOWN = {
    'TDataSet.ActiveBuffer': 'LIMIT: a pointer type is not imported yet: TRecordBuffer of Delphi 2009 is PByte',
}


def db_stmts(prop, typ, access, types, known_classes):
    t = typ.upper()
    wr = 'w' in access
    p = prop
    if ' ' in typ:
        return None
    if t.endswith('EVENT'):
        return '', ''
    if t in BOOL:
        return (f"RB(o.{p}); o.{p} := True; RB(o.{p}); o.{p} := False; RB(o.{p});" if wr else f"RB(o.{p});"), ''
    if t in STR:
        return (f"RS(o.{p}); o.{p} := 'abc'; RS(o.{p}); o.{p} := ''; RS(o.{p});" if wr else f"RS(o.{p});"), ''
    if t in INT or t in ('LARGEINT', 'INT64'):
        return (f"RI(o.{p}); o.{p} := 7; RI(o.{p});" if wr else f"RI(o.{p});"), ''
    if t in ('DOUBLE', 'CURRENCY', 'TDATETIME', 'EXTENDED'):
        return (f"RF(o.{p}); o.{p} := 2.5; RF(o.{p});" if wr else f"RF(o.{p});"), ''
    if t == 'VARIANT':
        if wr:
            return f"v := 7; o.{p} := v; s := o.{p}; RS(s);", 'v: Variant; s: string;'
        return f"s := o.{p}; RS(s);", 's: string;'
    d = types.get(t)
    if d is not None and d.strip().startswith('('):
        mem = [x.strip() for x in d.strip().strip('()').split(',') if x.strip()]
        if wr and len(mem) > 1:
            return f"o.{p} := {mem[1]}; RI(Ord(o.{p})); o.{p} := {mem[0]}; RI(Ord(o.{p}));", ''
        return f"RI(Ord(o.{p}));", ''
    if t in known_classes:
        return f"RB(o.{p} <> nil);", ''
    return None


# known only on the compilers that have the fault
KNOWN_ONLY_IF = {'TDataSet.ActiveBuffer()': ['HOST2009UP', '!HOST2010UP']}

# what does not build on an old compiler: Delphi's class lacks the member there, measured
AUTO_GUARD = {
# AUTOGUARD
    'TPanel.BevelKind': 'HOST2009UP',
}

HEAD = """{ GENERATED by TestCases/tools/gen_hostvcl.py, do not edit.  The VCL import units: every class they declare, every
  property read and written, the methods, against the same statements compiled by the running compiler. }

"""


def wrap_guard(guard, text):
    if not guard:
        return text
    gs = [guard] if isinstance(guard, str) else guard
    for g in reversed(gs):
        if g.startswith('?'):  # a condition of the generated units, as it stands
            text = '{$IF ' + g[1:] + '}\n' + text + '\n{$IFEND}'
            continue
        d = '{$IFNDEF ' + g[1:] + '}' if g.startswith('!') else '{$IFDEF ' + g + '}'
        text = d + '\n' + text + '\n{$ENDIF}'
    return text


def side(text, which):
    return re.sub(r'\{\{(.*?)~(.*?)\}\}', lambda m: m.group(which), text)


def write(g):
    write_to(g, HEAD, 'HV', 'hostvcl', 'sec_hostvcl.inc')


def write_db(g):
    write_to(g, HEAD_DB, 'HB', 'hostdb', 'sec_hostdb.inc')


def write_to(g, head, pre, section, fname, hooks=('HV_Comp', 'HV_Exec', 'HV_Free'), only='{$IFNDEF FPC}'):
    out = [head, only, '']
    calls = []
    for i, t in enumerate(g.tests):
        if t.get('name') in AUTO_GUARD:
            t['guard'] = AUTO_GUARD[t['name']]
        if t['kind'] == 'SECTION':
            calls.append(f"  Section('{t['name']}', {hooks[0]}, {hooks[1]});")
            continue
        if t['kind'] == 'B':
            src = t['decl_s'] + '\nbegin\n' + side(t['body'], 1) + '\nend.'
            proc = f'{pre}P_{i}'
            text = f"{{ T: {t['name']} }}\nprocedure {proc};\n{t['decl_d']}\nbegin\n{side(t['body'], 2)}\nend;\n"
            out.append(wrap_guard(t['guard'], text))
            call = f"B({pas_str(t['name'])}, {proc}, {pas_str(src)});"
        else:
            # a routine bound to a host event keeps its method record for good, by design (uPSRuntime.pas:13619): no leak check
            fn = 'TE' if ('@H' in t['src'] or 'GetText' in t['name']) else 'T'
            call = f"{fn}({pas_str(t['name'])}, {pas_str(t['src'])}, {pas_str(t['want'])});"
        if t.get('name') in KNOWN_ONLY_IF:
            call = wrap_guard(KNOWN_ONLY_IF[t['name']], f"K({pas_str(t['known'])});") + '\n  ' + call
        elif t.get('known'):
            call = f"K({pas_str(t['known'])}); " + call
        calls.append(wrap_guard(t['guard'], '  ' + call))
    for name, src, guard in g.compile_only:
        calls.append(wrap_guard(guard, f"  HV_Declared({pas_str(name)}, {pas_str(src)});"))
    for name, src, why in g.compile_only_known:
        calls.append(f"  K({pas_str(why)}); HV_Declared({pas_str(name)}, {pas_str(src)});")
    procs = []
    # Delphi 7 takes few string constants per routine
    for k in range(0, len(calls), 25):
        procs.append(f'{pre}B_{k}')
        out.append(f'procedure {pre}B_{k};\nbegin\n' + '\n'.join(calls[k:k + 25]) + '\nend;\n')
    out.append('{$ENDIF}\n')
    out.append(f"procedure Sec_{section};\nbegin\n  {only}\n  Section('{section}', {hooks[0]}, {hooks[1]});")
    out.extend(f'  {p};' for p in procs)
    out.append(f'  {hooks[2]};\n  {{$ENDIF}}\nend;')
    path = os.path.join(MEGA, fname)
    open(path, 'w', encoding='ascii', newline='\n').write('\n'.join(out) + '\n')
    print(len(g.tests), 'tests', len(g.compile_only), 'declared', len(procs), 'procs')


# ---------- the LCL (Free Pascal) ----------

HEAD_LCL = """{ GENERATED by TestCases/tools/gen_hostvcl.py, do not edit.  The generated VCL libraries on Free Pascal, which are the
  LCL's there: every property of the model's classes of the Free Pascal spaces read and written, against the same
  statements compiled by the running compiler (its LCL is the judge), as sec_hostvcl does for Delphi. }

{$IFDEF FPC}
var
  HL_RT: TPSRuntimeClassImporter = nil;

procedure HL_Comp(Sender: TPSPascalCompiler);
begin
  SIRegister_Std(Sender);
  SIRegister_Classes(Sender, True);
  RegisterDateTimeLibrary_C(Sender);
  SIRegister_Graphics(Sender, True);
  SIRegister_Controls(Sender);
  SIRegister_Forms(Sender);
  SIRegister_StdCtrls(Sender);
  SIRegister_ExtCtrls(Sender);
  SIRegister_Buttons(Sender);
  SIRegister_Menus(Sender);
  SIRegister_Grids(Sender);
  SIRegister_DB(Sender);
end;

procedure HL_Exec(Exec: TPSExec);
begin
  if HL_RT = nil then
  begin
    HL_RT := TPSRuntimeClassImporter.Create;
    RIRegister_Std(HL_RT);
    RIRegister_Classes(HL_RT, True);
    RIRegister_Graphics(HL_RT, True);
    RIRegister_Controls(HL_RT);
    RIRegister_StdCtrls(HL_RT);
    RIRegister_ExtCtrls(HL_RT);
    RIRegister_Buttons(HL_RT);
    RIRegister_Forms(HL_RT);
    RIRegister_Menus(HL_RT);
    RIRegister_Grids(HL_RT);
    RIRegister_DB(HL_RT);
  end;
  RegisterClassLibraryRuntime(Exec, HL_RT);
  RegisterDateTimeLibrary_R(Exec);
  RIRegister_Classes_Routines(Exec);
  RIRegister_Graphics_Routines(Exec);
  RIRegister_Controls_Routines(Exec);
  RIRegister_Forms_Routines(Exec);
  RIRegister_StdCtrls_Routines(Exec);
  RIRegister_ExtCtrls_Routines(Exec);
  RIRegister_Buttons_Routines(Exec);
  RIRegister_Menus_Routines(Exec);
  RIRegister_Grids_Routines(Exec);
  RIRegister_DB_Routines(Exec);
end;

procedure HL_Free;
begin
  FreeAndNil(HL_RT);
end;
{$ENDIF}

"""

# a property of the LCL whose test Free Pascal does not compile (on a platform at least): filled in from the compiler's
# errors, the message beside it (hostlcl_native.py)
LCL_REFUSED = {
# LCLREFUSED
    'TWinControl.DesignerDeleting': 'w32: No member is provided to access property',
}
# a class the LCL tests do not make: the makers of the VCL's tests that need a host routine of sec_host0; one whose
# properties are the global Application's (TApplicationProperties writes them through)
LCL_SKIP = {'TApplication', 'TPopupList', 'TScreen', 'TApplicationProperties'}
# a maker of the LCL where the VCL's does not compile there or makes another thing
LCL_MAKE = {
    'TDragObject': ('TDragObject', 'o := TDragObject.Create(nil);', False, 'o.Free;'),  # the LCL's takes the control
    # the LCL's notebook starts without a page
    'TPage': ('TPage', "n := TNotebook.Create(f); n.Parent := f; n.Pages.Add('p1'); o := n.Page[0];", True, '', 'n: TNotebook;'),
    # the LCL's font is no graphics object, its region is
    'TGraphicsObject': ('TRegion', 'o := TRegion.Create;', False, 'o.Free;'),
}


def build_model(section, which, make, skip, refused, libs=None, only=None, lib_guard=None):
    """the tests of a section from the model alone: the classes of the spaces which ('d' Delphi's, 'fpc' Free Pascal's)
    of libs, those of library only if given; make, skip, refused: the section's makers, the classes it does not make
    and the properties the compiler does not take there; lib_guard: a define the tests of a library's classes need"""
    classes, types, by_space = [], {}, {}
    parents = parse_model(classes, types, which=which, by_space=by_space, libs=libs)
    known_classes = set(parents) | {'TSTRINGS', 'TSTRINGLIST', 'TCOMPONENT', 'TPERSISTENT', 'TOBJECT', 'TLIST', 'TCOLLECTION'}
    g = Gen()
    g.tests.append(dict(kind='SECTION', name=section))
    for c in classes:
        name = c['name']
        if only and c['unit'] not in ([only] if isinstance(only, str) else only):
            continue
        if name in NO_INSTANCE or name in skip or name in MODEL_SKIP or not c['props']:
            continue
        m = make.get(name) or MAKE.get(name)
        if m is not None and 'HV' in m[1]:
            continue
        if m is None and not is_a(parents, name, 'TCONTROL'):
            if not is_a(parents, name, 'TCOMPONENT'):
                continue
            m = cmp_(name)
        con, setup, form, teardown, extra = (m[0], m[1], m[2], m[3] if len(m) > 3 else '', m[4] if len(m) > 4 else '') if m \
            else maker(name)
        for prop, typ, access, mg in c['props']:
            key = name + '.' + prop
            if key in refused:
                continue
            # the declaration of its type on its spaces, where the platforms differ
            ty = types
            sp = by_space.get((name.upper(), prop.upper(), typ.strip().upper()))
            decls = [v for v in by_space.get(typ.strip().upper(), []) if sp and v[0] & sp]
            for tsp, d, _ in decls:
                if sp and sp <= tsp and types.get(typ.strip().upper()) != d:
                    ty = dict(types)
                    ty[typ.strip().upper()] = d
            r = model_stmts(prop, typ, access, ty, known_classes)
            if r is None:
                continue
            st, x = r
            guard = ([lib_guard[c['unit']]] if lib_guard and c['unit'] in lib_guard else []) + ([mg] if mg else [])
            if st == 'EVENT':
                if len({d for _, d, _ in decls}) > 1 and not any(sp <= tsp for tsp, _, _ in decls):
                    # one property, its event type declared otherwise in the lines (SynEdit's TReplaceTextEvent:
                    # Integer in the classic one, TSynNativeInt in the fork): a test per declaration, under its guard
                    for tsp, d, tg in decls:
                        ty = dict(types)
                        ty[typ.strip().upper()] = d
                        r = model_stmts(prop, typ, access, ty, known_classes)
                        add_event(g, name, prop, typ, r[1], con, setup, form, teardown, extra,
                                  guard + (['?' + tg] if tg else []) or None, rtti=False)
                    continue
                add_event(g, name, prop, typ, x, con, setup, form, teardown, extra, guard or None, rtti=False)
                continue
            g.both(key, f'o: {name}; {extra} {x}'.strip(), f'o: {con}; {extra} {x}'.strip(), setup, st, teardown, form,
                   guard=guard or None)
    return g


def build_lcl():
    return build_model('hostlcl', 'fpc', LCL_MAKE, LCL_SKIP, LCL_REFUSED)


def write_lcl(g):
    write_to(g, HEAD_LCL, 'HL', 'hostlcl', 'sec_hostlcl.inc', hooks=('HL_Comp', 'HL_Exec', 'HL_Free'), only='{$IFDEF FPC}')


HEAD_DB = """{ GENERATED by TestCases/tools/gen_hostvcl.py, do not edit.  uPSC_DB and uPSR_DB over THD of sec_host0.inc, a data set
  in memory: every property and method of TDataSet and the fields, against the same statements compiled by the running
  compiler. }

"""


# ---------- the LCL's routines (Free Pascal) ----------

HEAD_LCLR = """{ GENERATED by TestCases/tools/gen_hostvcl.py, do not edit.  The routines of the generated VCL libraries on Free
  Pascal, the LCL's: each called by a script and by the same statements compiled by the running compiler (its LCL is
  the judge), a callback by a script alone; the hooks are sec_hostlcl.inc's. }

"""

# (name, statements, declarations, on a form, the native declarations where they differ): the same statements on both
# sides, {{script~native}} where they differ (Point and Rect are hidden in the suite's scope on Free Pascal: Classes' there)
XLFD = "'-adobe-helvetica-bold-r-normal--12-120-75-75-p-70-iso8859-1'"
MENU_I = "NewItem('a', 0, False, True, nil, 0, 'i1')"
LCL_ROUTINES = [
    # Graphics
    ('ColorToRGB', 'RI(ColorToRGB(clRed)); RI(ColorToRGB($123456)); RI(ColorToRGB(clWindowText));', 'i: Integer;', False),
    ('GetDefFontCharSet', 'RI(GetDefFontCharSet);', 'i: Integer;', False),
    ('AllocPatternBitmap', 'b := AllocPatternBitmap(clRed, clBlue); RB(b <> nil); RI(b.Width); RI(b.Height);', 'b: TBitmap;', False),
    ('IdentEntry', 'RB(IdentEntry(0, m)); RI(m.Value); RS(m.Name); RB(IdentEntry(100000, m));', 'm: TIdentMapEntry;', False),
    ('ColorToIdent', 'RB(ColorToIdent(clRed, s)); RS(s); RB(ColorToIdent($123456, s));', 's: string;', False),
    ('IdentToColor', "RB(IdentToColor('clRed', c)); RI(c); RB(IdentToColor('nonsense', c));", 'c: Longint;', False),
    ('ColorIndex', 'RB(ColorIndex(clRed, i)); RI(i); RB(ColorIndex($123456, i));', 'i: Integer;', False),
    ('SysColorToSysColorIndex', 'RI(SysColorToSysColorIndex(clBtnFace)); RI(SysColorToSysColorIndex(clRed));', 'i: Integer;', False),
    ('ColorToString', 'RS(ColorToString(clRed)); RS(ColorToString($123456)); RS(ColorToString(clBtnFace));', 'i: Integer;', False),
    ('InvertColor', 'RI(InvertColor(clRed)); RI(InvertColor($123456));', 'i: Integer;', False),
    ('DecColor', 'RI(DecColor($808080, 16)); RI(DecColor($050505, 16));', 'i: Integer;', False),
    ('IncColor', 'RI(IncColor($808080, 16)); RI(IncColor($FAFAFA, 16));', 'i: Integer;', False),
    ('RGBToColor', 'RI(RGBToColor(1, 2, 3)); RI(RGBToColor(255, 0, 128));', 'i: Integer;', False),
    ('FPColorToTColor', 'p.red := $FFFF; p.green := $8000; p.blue := 0; p.alpha := $FFFF; RI(FPColorToTColor(p));',
     'p: TFPColor;', False),
    ('TColorToFPColor', 'p := TColorToFPColor($123456); RI(p.red); RI(p.green); RI(p.blue); RI(p.alpha);', 'p: TFPColor;', False),
    ('CharsetToIdent', 'RB(CharsetToIdent(0, s)); RS(s); RB(CharsetToIdent(12345, s));', 's: string;', False),
    ('IdentToCharset', "RB(IdentToCharset('ANSI_CHARSET', c)); RI(c); RB(IdentToCharset('nonsense', c));", 'c: Longint;', False),
    ('IsFontNameXLogicalFontDesc', f"RB(IsFontNameXLogicalFontDesc({XLFD})); RB(IsFontNameXLogicalFontDesc('Arial'));", 'i: Integer;', False),
    ('XLFDNameToLogFont', f'RI(XLFDNameToLogFont({XLFD}).lfHeight); RI(XLFDNameToLogFont({XLFD}).lfWeight);', 'i: Integer;', False),
    ('ExtractXLFDItem', f'RS(ExtractXLFDItem({XLFD}, 1)); RS(ExtractXLFDItem({XLFD}, 3));', 'i: Integer;', False),
    ('ExtractFamilyFromXLFDName', f'RS(ExtractFamilyFromXLFDName({XLFD}));', 'i: Integer;', False),
    ('ClearXLFDItem', f'RS(ClearXLFDItem({XLFD}, 3));', 'i: Integer;', False),
    ('ClearXLFDHeight', f'RS(ClearXLFDHeight({XLFD}));', 'i: Integer;', False),
    ('ClearXLFDPitch', f'RS(ClearXLFDPitch({XLFD}));', 'i: Integer;', False),
    ('ClearXLFDStyle', f'RS(ClearXLFDStyle({XLFD}));', 'i: Integer;', False),
    ('XLFDHeightIsSet', f"RB(XLFDHeightIsSet({XLFD})); RB(XLFDHeightIsSet('-*-*-*-*-*-*-*-*-*-*-*-*-*-*'));", 'i: Integer;', False),
    ('FontNameToPangoFontDescStr', "FontNameToPangoFontDescStr('Arial', a, b, i, x); RS(a); RS(b); RI(i); RB(x);",
     'a, b: string; i: Integer; x: Boolean;', False),
    ('TestStreamIsBMP', 'm := TMemoryStream.Create; RB(TestStreamIsBMP(m)); b := TBitmap.Create; b.Width := 2; b.Height := 2; '
     'b.SaveToStream(m); m.Position := 0; RB(TestStreamIsBMP(m)); b.Free; m.Free;', 'm: TMemoryStream; b: TBitmap;', False),
    ('TestStreamIsXPM', 'm := TMemoryStream.Create; b := TBitmap.Create; b.Width := 2; b.Height := 2; b.SaveToStream(m); '
     'm.Position := 0; RB(TestStreamIsXPM(m)); b.Free; m.Free;', 'm: TMemoryStream; b: TBitmap;', False),
    ('TestStreamIsIcon', 'm := TMemoryStream.Create; b := TBitmap.Create; b.Width := 2; b.Height := 2; b.SaveToStream(m); '
     'm.Position := 0; RB(TestStreamIsIcon(m)); b.Free; m.Free;', 'm: TMemoryStream; b: TBitmap;', False),
    ('TestStreamIsCursor', 'm := TMemoryStream.Create; b := TBitmap.Create; b.Width := 2; b.Height := 2; b.SaveToStream(m); '
     'm.Position := 0; RB(TestStreamIsCursor(m)); b.Free; m.Free;', 'm: TMemoryStream; b: TBitmap;', False),
    ('LoadCursorFromLazarusResource', "RB(LoadCursorFromLazarusResource('no such cursor') = 0);", 'i: Integer;', False),
    ('LoadBitmapFromLazarusResource', "b := LoadBitmapFromLazarusResource('no such bitmap'); RB(b = nil); b.Free;", 'b: TBitmap;', False),
    ('LoadBitmapFromLazarusResourceHandle', "b := LoadBitmapFromLazarusResourceHandle(nil); RB(b = nil); b.Free;", 'b: TBitmap;', False),
    ('CreateGraphicFromResourceName', "g := CreateGraphicFromResourceName(0, 'no such resource'); RB(g = nil); g.Free;", 'g: TGraphic;', False),
    ('CreateBitmapFromResourceName', "b := CreateBitmapFromResourceName(0, 'no such resource'); RB(b = nil); b.Free;", 'b: TCustomBitmap;', False),
    ('CreateBitmapFromLazarusResource', "b := CreateBitmapFromLazarusResource('no such resource'); RB(b = nil); b.Free;", 'b: TCustomBitmap;', False),
    ('CreateBitmapFromFPImage', 'b := CreateBitmapFromFPImage(nil); RB(b = nil); b.Free;', 'b: TBitmap;', False),
    ('DbgS of TFontStyles', 'RS(DbgS([fsBold, fsItalic])); t := []; RS(DbgS(t));', 't: TFontStyles;', False),
    ('ScaleX', 'RI(ScaleX(100, 96)); RI(ScaleX(100, 192));', 'i: Integer;', False),
    ('ScaleY', 'RI(ScaleY(100, 96)); RI(ScaleY(100, 48));', 'i: Integer;', False),
    ('UpdateHandleObjects', "UpdateHandleObjects; RN('ok');", 'i: Integer;', False),
    # Controls
    ('FindControl', 'RB(FindControl(f.Handle) = f); RB(FindControl(0) = nil);', 'i: Integer;', True),
    ('FindDragTarget', 'RB(FindDragTarget({{Point~Classes.Point}}(-10000, -10000), False) = nil);', 'i: Integer;', False),
    ('GetCaptureControl', 'RB(GetCaptureControl = nil);', 'i: Integer;', False),
    ('SetCaptureControl', 'SetCaptureControl(nil); RB(GetCaptureControl = nil); SetCaptureControl(nil, {{Point~Classes.Point}}(0, 0)); RB(GetCaptureControl = nil);',
     'i: Integer;', False),
    ('CancelDrag', "CancelDrag; RN('ok');", 'i: Integer;', False),
    ('CursorToString', 'RS(CursorToString(crHandPoint)); RS(CursorToString(77));', 'i: Integer;', False),
    ('StringToCursor', "RI(StringToCursor('crHandPoint')); RI(StringToCursor('77')); RI(StringToCursor('nonsense'));", 'i: Integer;', False),
    ('CursorToIdent', 'RB(CursorToIdent(crHandPoint, s)); RS(s); RB(CursorToIdent(12345, s));', 's: string;', False),
    ('IdentToCursor', "RB(IdentToCursor('crHandPoint', c)); RI(c); RB(IdentToCursor('nonsense', c));", 'c: Longint;', False),
    ('ChangeBiDiModeAlignment', 'a := taLeftJustify; ChangeBiDiModeAlignment(a); RI(Ord(a)); a := taCenter; ChangeBiDiModeAlignment(a); RI(Ord(a));',
     'a: TAlignment;', False),
    ('MoveWindowOrg', "b := TBitmap.Create; b.Width := 4; b.Height := 4; MoveWindowOrg(b.Canvas.Handle, 1, 1); RN('ok'); b.Free;", 'b: TBitmap;', False),
    ('FindControlAtPosition', 'RB(FindControlAtPosition({{Point~Classes.Point}}(-10000, -10000), False) = nil);', 'i: Integer;', False),
    ('FindLCLWindow', 'RB(FindLCLWindow({{Point~Classes.Point}}(-10000, -10000)) = nil); RB(FindLCLWindow({{Point~Classes.Point}}(-10000, -10000), False) = nil);', 'i: Integer;', False),
    ('FindOwnerControl', 'RB(FindOwnerControl(f.Handle) = f); RB(FindOwnerControl(0) = nil);', 'i: Integer;', True),
    ('FindLCLControl', 'RB(FindLCLControl({{Point~Classes.Point}}(-10000, -10000)) = nil);', 'i: Integer;', False),
    ('SendAppMessage', "i := SendAppMessage(0, 0, 0); RN('sent');", 'i: Integer;', False),     # its result is no fixed value
    ('RecreateWnd', 'p := TPanel.Create(f); p.Parent := f; RecreateWnd(p); RB(p.Parent = f);', 'p: TPanel;', True),
    ('CheckTransparentWindow', 'h := 0; w := nil; CheckTransparentWindow(h, w); RB(h = 0); RB(w = nil);',
     'h: TLCLHandle; w: TWinControl;', False, 'h: PtrUInt; w: TWinControl;'),
    ('CheckMouseButtonDownUp', 'm.WinHandle := 0; m.WinControl := nil; m.MousePos := {{Point~Classes.Point}}(0, 0); m.Time := 0; m.ClickCount := 0; m.Button := 0; '
     'm.Down := False; RI(CheckMouseButtonDownUp(0, nil, m, {{Point~Classes.Point}}(1, 1), 1, True)); RI(m.ClickCount); RI(m.Button); RB(m.Down);',
     'm: TLastMouseInfo;', False),
    ('GetKeyShiftState', 'RB(GetKeyShiftState = []);', 'i: Integer;', False),
    ('AdjustBorderSpace', 'r := {{Rect~Classes.Rect}}(0, 0, 100, 100); t := {{Rect~Classes.Rect}}(0, 0, 0, 0); AdjustBorderSpace(r, t, 1, 2, 3, 4); '
     'RI(r.Left); RI(r.Top); RI(r.Right); RI(r.Bottom); RI(t.Left); RI(t.Bottom); AdjustBorderSpace(r, t, {{Rect~Classes.Rect}}(5, 5, 5, 5)); '
     'RI(r.Left); RI(r.Bottom); RI(t.Left); RI(t.Bottom);', 'r, t: TRect;', False),
    ('IsColorDefault', 'p := TPanel.Create(f); RB(IsColorDefault(p)); p.Color := clRed; RB(IsColorDefault(p));', 'p: TPanel;', True),
    ('BidiFlipAlignment', 'RI(Ord(BidiFlipAlignment(taLeftJustify))); RI(Ord(BidiFlipAlignment(taRightJustify, False))); '
     'RI(Ord(BidiFlipAlignment(taCenter, True)));', 'i: Integer;', False),
    ('BidiFlipAnchors', 'p := TPanel.Create(f); p.Anchors := [akLeft, akTop]; RB(BidiFlipAnchors(p, True) = [akRight, akTop]); '
     'RB(BidiFlipAnchors(p, False) = [akLeft, akTop]);', 'p: TPanel;', True),
    ('BidiFlipRect', 'r := BidiFlipRect({{Rect~Classes.Rect}}(10, 0, 20, 5), {{Rect~Classes.Rect}}(0, 0, 100, 10), True); RI(r.Left); RI(r.Right); '
     'r := BidiFlipRect({{Rect~Classes.Rect}}(10, 0, 20, 5), {{Rect~Classes.Rect}}(0, 0, 100, 10), False); RI(r.Left);', 'r: TRect;', False),
    ('DbgS of TAnchorKind', 'RS(DbgS(akLeft)); RS(DbgS(akBottom));', 'i: Integer;', False),
    ('DbgS of TAnchors', 'RS(DbgS([akLeft, akTop])); a := []; RS(DbgS(a));', 'a: TAnchors;', False),
    ('DbgS of TAlign', 'RS(DbgS(alClient)); RS(DbgS(alNone));', 'i: Integer;', False),
    ('DbgS of TAnchorKind and TAnchorSideReference', 'RS(DbgS(akLeft, asrTop)); RS(DbgS(akRight, asrCenter));', 'i: Integer;', False),
    ('DbgS of TControlAutoSizePhase', 'RS(DbgS(caspNone)); RS(DbgS(caspShowing));', 'i: Integer;', False),
    ('DbgS of TControlAutoSizePhases', 'RS(DbgS([caspShowing, caspComputingBounds]));', 'i: Integer;', False),
    ('DbgS of TControlStyleType', 'RS(DbgS(csAcceptsControls));', 'i: Integer;', False),
    ('DbgS of TControlStyle', 'RS(DbgS([csAcceptsControls, csOpaque]));', 'i: Integer;', False),
    ('DbgS of TFormStyle', 'RS(DbgS(fsNormal)); RS(DbgS(fsStayOnTop));', 'i: Integer;', False),
    # Forms
    ('IsAccel', "RB(IsAccel(Ord('A'), '&Abc')); RB(IsAccel(Ord('B'), '&Abc')); RB(IsAccel(Ord('A'), 'Abc'));", 'i: Integer;', False),
    ('KeyboardStateToShiftState', 'RB(KeyboardStateToShiftState = []);', 'i: Integer;', False),
    ('SaveFocusState and RestoreFocusState', "x := SaveFocusState; RestoreFocusState(x); RN('ok');", 'x: TFocusState;', False),
    ('GetParentForm', 'p := TPanel.Create(f); p.Parent := f; RB(GetParentForm(p) = f); RB(GetParentForm(p, False) = f); '
     'q := TPanel.Create(f); RB(GetParentForm(q) = nil);', 'p, q: TPanel;', True),
    ('ValidParentForm', 'p := TPanel.Create(f); p.Parent := f; RB(ValidParentForm(p) = f); RB(ValidParentForm(p, False) = f); '
     'q := TPanel.Create(f); RB(ValidParentForm(q) = nil);', 'p, q: TPanel;', True),
    ('KeysToShiftState', 'RB(KeysToShiftState(4) = [ssShift]); RB(KeysToShiftState(8) = [ssCtrl]); RB(KeysToShiftState(0) = []);', 'i: Integer;', False),
    ('KeyDataToShiftState', 'RB(KeyDataToShiftState(0) = []); RB(KeyDataToShiftState($20000000) = [ssAlt]);', 'i: Integer;', False),
    ('ShiftStateToKeys', 'RI(ShiftStateToKeys([ssShift])); RI(ShiftStateToKeys([ssCtrl, ssLeft])); RI(ShiftStateToKeys([]));', 'i: Integer;', False),
    ('WindowStateToStr', 'RS(WindowStateToStr(wsMaximized)); RS(WindowStateToStr(wsNormal));', 'i: Integer;', False),
    ('StrToWindowState', "RI(Ord(StrToWindowState('wsMinimized'))); RI(Ord(StrToWindowState('wsMaximized')));", 'i: Integer;', False),
    ('dbgs of TWindowState', 'RS(dbgs(wsNormal)); RS(dbgs(wsFullScreen));', 'i: Integer;', False),
    ('dbgs of TCloseAction', 'RS(dbgs(caFree)); RS(dbgs(caNone));', 'i: Integer;', False),
    ('dbgs of TScrollBarKind', 'RS(dbgs(sbVertical)); RS(dbgs(sbHorizontal));', 'i: Integer;', False),
    ('GetDesignerForm', 'p := TPanel.Create(f); p.Parent := f; RB(GetDesignerForm(p) = f); t := TFont.Create; RB(GetDesignerForm(t) = nil); t.Free;',
     'p: TPanel; t: TFont;', True),
    ('GetFirstParentForm', 'p := TPanel.Create(f); p.Parent := f; RB(GetFirstParentForm(p) = f);', 'p: TPanel;', True),
    ('GetTopFormSkipNonDocked', 'p := TPanel.Create(f); p.Parent := f; RB(GetTopFormSkipNonDocked(p) = f);', 'p: TPanel;', True),
    ('FindRootDesigner', 'p := TPanel.Create(f); p.Parent := f; RB(FindRootDesigner(p) = nil);', 'p: TPanel;', True),
    ('GetParentDesignControl', 'p := TPanel.Create(f); p.Parent := f; RB(GetParentDesignControl(p) = f);', 'p: TPanel;', True),
    ('NeedParentDesignControl', 'p := TPanel.Create(f); p.Parent := f; RB(NeedParentDesignControl(p) = f);', 'p: TPanel;', True),
    ('NotifyApplicationUserInput', "p := TPanel.Create(f); p.Parent := f; NotifyApplicationUserInput(p, 0); RN('ok');", 'p: TPanel;', True),
    ('GetShortHint', "RS(GetShortHint('short|long')); RS(GetShortHint('plain'));", 'i: Integer;', False),
    ('GetLongHint', "RS(GetLongHint('short|long')); RS(GetLongHint('plain'));", 'i: Integer;', False),
    # Menus
    ('NewMenu', f"m := NewMenu(f, 'mm', [{MENU_I}]); RI(m.Items.Count); RS(m.Name); RS(m.Items[0].Caption);", 'm: TMainMenu;', True),
    ('NewPopupMenu', "m := NewPopupMenu(f, 'pm', paLeft, True, [NewLine]); RI(m.Items.Count); RS(m.Name); RB(m.AutoPopup);", 'm: TPopupMenu;', True),
    ('NewSubMenu', f"i := NewSubMenu('s', 3, 'sm', [{MENU_I}]); RI(i.Count); RS(i.Caption); RB(i.Enabled); i.Free; "
     f"i := NewSubMenu('t', 0, 'tm', [], False); RB(i.Enabled); i.Free;", 'i: TMenuItem;', False),
    ('NewItem', "i := NewItem('&File', ShortCut(Ord('F'), [ssCtrl]), True, False, nil, 7, 'fi'); RS(i.Caption); RI(i.ShortCut); "
     "RB(i.Checked); RB(i.Enabled); RI(i.HelpContext); RS(i.Name); i.Free;", 'i: TMenuItem;', False),
    ('NewLine', 'i := NewLine; RS(i.Caption); RB(i.IsLine); i.Free;', 'i: TMenuItem;', False),
    ('StripHotkey', "RS(StripHotkey('&File')); RS(StripHotkey('a&&b')); RS(StripHotkey('x'));", 'i: Integer;', False),
    ('ShortCut', "RI(ShortCut(Ord('A'), [ssCtrl, ssShift])); RI(ShortCut(112, []));", 'i: Integer;', False),
    ('ShortCutToKey', "ShortCutToKey(ShortCut(Ord('A'), [ssCtrl]), k, t); RI(k); RB(t = [ssCtrl]);", 'k: Word; t: TShiftState;', False),
    # ExtCtrls
    ('Frame3D', 'b := TBitmap.Create; b.Width := 10; b.Height := 10; r := {{Rect~Classes.Rect}}(0, 0, 10, 10); Frame3D(b.Canvas, r, clRed, clBlue, 2); '
     'RI(r.Left); RI(r.Top); RI(r.Right); RI(r.Bottom); b.Free;', 'b: TBitmap; r: TRect;', False),
    # Buttons
    ('GetLCLDefaultBtnGlyph', 'g := GetLCLDefaultBtnGlyph(bkOK); RB(g <> nil); RI(g.Width); g.Free; g := GetLCLDefaultBtnGlyph(bkCustom); RB(g = nil);',
     'g: TGraphic;', False),
    ('GetButtonCaption', 'RS(GetButtonCaption(1)); RS(GetButtonCaption(2)); RS(GetButtonCaption(-5));', 'i: Integer;', False),
    ('GetDefaultButtonIcon', 'b := GetDefaultButtonIcon(1); RB(b <> nil); RI(b.Width); b.Free; b := GetDefaultButtonIcon(1, 200); RI(b.Width); b.Free; '
     'b := GetDefaultButtonIcon(-5); RB(b = nil);', 'b: TCustomBitmap;', False),
    ('GetButtonIcon', 'b := GetButtonIcon(1); RB(b <> nil); RI(b.Width); b.Free;', 'b: TCustomBitmap;', False),
    ('BidiAdjustButtonLayout', 'RI(Ord(BidiAdjustButtonLayout(True, blGlyphLeft))); RI(Ord(BidiAdjustButtonLayout(False, blGlyphLeft)));',
     'i: Integer;', False),
    ('dbgs of TBitBtnKind', 'RS(dbgs(bkOK)); RS(dbgs(bkCustom));', 'i: Integer;', False),
    # StdCtrls
    ('CreateEmulatedTextHintFont', 'e := TEdit.Create(f); e.Parent := f; t := CreateEmulatedTextHintFont(e); RB(t <> nil); RI(t.Color); t.Free;',
     'e: TEdit; t: TFont;', True),
    # Grids
    ('GetWorkingCanvas and FreeWorkingCanvas', 'c := GetWorkingCanvas(nil); RB(c <> nil); FreeWorkingCanvas(c); b := TBitmap.Create; '
     'b.Width := 2; b.Height := 2; RB(b.Canvas.HandleAllocated); c := GetWorkingCanvas(b.Canvas); RB(c = b.Canvas); '
     'if c <> b.Canvas then FreeWorkingCanvas(c); b.Free;',     # a canvas with no handle: a new one, which is the caller's
     'c: TCanvas; b: TBitmap;', False),
    # DB
    ('ExtractFieldName', "i := 1; RS(ExtractFieldName('a;b;c', i)); RI(i); RS(ExtractFieldName('a;b;c', i)); RI(i); RS(ExtractFieldName('a;b;c', i)); RI(i);",
     'i: Integer;', False),
    ('DatabaseError', "try DatabaseError('boom'); except RN('caught'); end; c := TComponent.Create(nil); c.Name := 'cmp'; "
     "try DatabaseError('boom', c); except RN('caught'); end; c.Free;", 'c: TComponent;', False),
    ('DatabaseErrorFmt', "try DatabaseErrorFmt('x %d', [3]); except RN('caught'); end; c := TComponent.Create(nil); "
     "try DatabaseErrorFmt('y %s', ['z'], c); except RN('caught'); end; c.Free;", 'c: TComponent;', False),
    ('BuffersEqual', "a := 'abc'; b := 'abd'; RB(BuffersEqual(Pointer(a), Pointer(b), 2)); RB(BuffersEqual(Pointer(a), Pointer(b), 3));",
     'a, b: string;', False),
    ('DateTimeRecToDateTime', 'r.DateTime := 1000.5; RF(DateTimeRecToDateTime(ftDateTime, r)); r.Date := 730000; '
     'RF(DateTimeRecToDateTime(ftDate, r)); r.Time := 3600000; RF(DateTimeRecToDateTime(ftTime, r));', 'r: TDateTimeRec;', False),
    ('DateTimeToDateTimeRec', 'r := DateTimeToDateTimeRec(ftDate, 45000.5); RI(r.Date); r := DateTimeToDateTimeRec(ftTime, 0.25); RI(r.Time); '
     'r := DateTimeToDateTimeRec(ftDateTime, 45000.5); RF(r.DateTime);', 'r: TDateTimeRec;', False),
    ('SkipComments', "p := '/* c */x'; RB(SkipComments(p, True, True)); RS(p); p := 'plain'; RB(SkipComments(p, False, False)); RS(p);",
     'p: PChar;', False),
]
# a routine that takes a method: a script alone, its value by hand (native code would need an object's method)
LCL_ROUTINE_SCRIPT = [
    ('GetCharsetValues', 'var n: Integer;\nprocedure H(const S: string);\nbegin\n  n := n + 1;\nend;\nbegin\n  n := 0; '
     'GetCharsetValues(@H); RB(n > 5);\nend.', 'T'),
    ('GetColorValues', 'var n: Integer;\nprocedure H(const S: AnsiString);\nbegin\n  n := n + 1;\nend;\nbegin\n  n := 0; '
     'GetColorValues(@H); RB(n > 20);\nend.', 'T'),
    ('GetCursorValues', 'var n: Integer;\nprocedure H(const S: string);\nbegin\n  n := n + 1;\nend;\nbegin\n  n := 0; '
     'GetCursorValues(@H); RB(n > 10);\nend.', 'T'),
]
# a routine the import has in some of the Free Pascal spaces only (loss/<Lib>.txt says why not in the others)
LCL_ROUTINE_GUARD = {'XLFDNameToLogFont': ['?(defined(LINUX))']}
# the routines the tests leave out, and why
LCL_ROUTINE_SKIP = {
    'Register': "the IDE's: it registers the unit's components with the component palette",
    'FreeWidgetSet': "frees the LCL's widgetset: no control after it, in the rest of the program",
    'LoadGlyphFromResourceName': 'TButtonGlyph is the buttons\' own, no public member hands it out',
    'LoadGlyphFromLazarusResource': 'TButtonGlyph is the buttons\' own, no public member hands it out',
    'LoadGlyphFromStock': 'TButtonGlyph is the buttons\' own, no public member hands it out',
    'LoadGlyphFromResource': 'TButtonGlyph is the buttons\' own, no public member hands it out',
    'CompareLazAccessibleObjectsByDataObject': "an AVL tree's compare callback over TLazAccessibleObject, which no script makes",
    'CompareDataObjectWithLazAccessibleObject': "an AVL tree's compare callback over TLazAccessibleObject, which no script makes",
}


def lcl_routine_names():
    """the routines of the generated VCL libraries in the Free Pascal spaces, by name"""
    out = set()
    for lib in MODEL_LIBS + ['DB']:
        for line in open(os.path.join(ROOT, 'Generator', 'emitted', lib + '.txt'), encoding='utf-8'):
            f = line.rstrip('\n').split('\t')
            if f[0] == 'F' and 'fpc-' in f[-1]:
                m = re.match(r'(?:function|procedure)\s+(\w+)', f[2])
                out.add(m.group(1).upper())
    return out


def build_lclr():
    g = Gen()
    g.tests.append(dict(kind='SECTION', name='hostlclr'))
    tested = set()
    for t in LCL_ROUTINES:
        name, st, decl, form = t[:4]
        g.both(name, decl, t[4] if len(t) > 4 else decl, '', st, '', form, guard=LCL_ROUTINE_GUARD.get(name))
        tested |= {w.upper() for w in re.findall(r'(\w+)\(', st)} | {w.upper() for w in re.findall(r'\b(\w+)\b', name)}
    for name, src, want in LCL_ROUTINE_SCRIPT:
        g.script_only(name, src, want)
        tested.add(name.upper())
    tested |= {n.upper() for n in LCL_ROUTINE_SKIP}
    missing = sorted(lcl_routine_names() - tested)
    assert not missing, 'LCL routines with no test and no reason: ' + ', '.join(missing)
    return g


def write_lclr(g):
    write_to(g, HEAD_LCLR, 'HR', 'hostlclr', 'sec_hostlclr.inc', hooks=('HL_Comp', 'HL_Exec', 'HL_Free'), only='{$IFDEF FPC}')


# ---------- SynEdit, its three lines ----------

HEAD_SYN = """{ GENERATED by TestCases/tools/gen_hostvcl.py, do not edit.  SynEdit's generated import (uPSC_SynEdit, uPSR_SynEdit)
  in its three lines: every property of the model's SynEdit classes read and written, against the same statements
  compiled by the running compiler, as sec_hostvcl does for the VCL; the Delphi lines here, Lazarus' in
  sec_hostsynl.inc. Built with MEGA_SYNEDIT, the compiler's line of SynEdit on the path (matrix.py, linux_subset.sh). }

{$IFDEF MEGA_SYNEDIT}
  {$IFDEF FPC}{$DEFINE MEGA_SYNL}{$ELSE}{$DEFINE MEGA_SYND}{$ENDIF}
var
  HS_RT: TPSRuntimeClassImporter = nil;

procedure HS_Comp(Sender: TPSPascalCompiler);
begin
  SIRegister_Std(Sender);
  SIRegister_Classes(Sender, True);
  RegisterDateTimeLibrary_C(Sender);
  SIRegister_Graphics(Sender, True);
  SIRegister_Controls(Sender);
  SIRegister_Forms(Sender);
  SIRegister_StdCtrls(Sender);
  SIRegister_ExtCtrls(Sender);
  SIRegister_Buttons(Sender);
  SIRegister_Menus(Sender);
  SIRegister_SynEdit(Sender);
end;

procedure HS_Exec(Exec: TPSExec);
begin
  if HS_RT = nil then
  begin
    HS_RT := TPSRuntimeClassImporter.Create;
    RIRegister_Std(HS_RT);
    RIRegister_Classes(HS_RT, True);
    RIRegister_Graphics(HS_RT, True);
    RIRegister_Controls(HS_RT);
    RIRegister_StdCtrls(HS_RT);
    RIRegister_ExtCtrls(HS_RT);
    RIRegister_Buttons(HS_RT);
    RIRegister_Forms(HS_RT);
    RIRegister_Menus(HS_RT);
    RIRegister_SynEdit(HS_RT);
  end;
  RegisterClassLibraryRuntime(Exec, HS_RT);
  RegisterDateTimeLibrary_R(Exec);
  RIRegister_Classes_Routines(Exec);
  RIRegister_Graphics_Routines(Exec);
  RIRegister_Controls_Routines(Exec);
  RIRegister_Forms_Routines(Exec);
  RIRegister_StdCtrls_Routines(Exec);
  RIRegister_ExtCtrls_Routines(Exec);
  RIRegister_Buttons_Routines(Exec);
  RIRegister_Menus_Routines(Exec);
  RIRegister_SynEdit_Routines(Exec);
end;

procedure HS_Free;
begin
  FreeAndNil(HS_RT);
end;
{$ENDIF}

"""

HEAD_SYNL = """{ GENERATED by TestCases/tools/gen_hostvcl.py, do not edit.  SynEdit's generated import in Lazarus' line: every
  property of the model's SynEdit classes of the Free Pascal spaces read and written, against the same statements
  compiled by the running compiler; the hooks are sec_hostsyn.inc's. }

"""

# a class of SynEdit the tests make: the editor, and what it owns, from one on a form (se: an event's test names its
# variable e)
SYN_E = 'se := TSynEdit.Create(f); se.Parent := f; '


def syn_sub(cls, prop):
    return (cls, SYN_E + 'o := se.%s;' % prop, True, '', 'se: TSynEdit;')


SYN_MAKE = {
    'TCustomSynEdit': ctl('TSynEdit'),
    'TSynEditBase': ctl('TSynEdit'),
    'TSynGutter': syn_sub('TSynGutter', 'Gutter'),
    'TSynSelectedColor': syn_sub('TSynSelectedColor', 'SelectedColor'),
    'TSynBookMarkOpt': syn_sub('TSynBookMarkOpt', 'BookMarkOptions'),
    'TSynEditKeyStrokes': syn_sub('TSynEditKeyStrokes', 'Keystrokes'),
    'TSynEditMarkList': syn_sub('TSynEditMarkList', 'Marks'),
    'TSynIndentGuides': syn_sub('TSynIndentGuides', 'IndentGuides'),
    'TSynCodeFolding': syn_sub('TSynCodeFolding', 'CodeFolding'),
    'TSynDisplayFlowControl': syn_sub('TSynDisplayFlowControl', 'DisplayFlowControl'),
    'TSynScrollbarAnnotations': syn_sub('TSynScrollbarAnnotations', 'ScrollbarAnnotations'),
    'TSynEditMouseActions': syn_sub('TSynEditMouseActions', 'MouseActions'),
    # Lazarus' gutter parts, which the gutter owns (made with another owner they fail natively too)
    'TSynObjectList': syn_sub('TSynObjectList', 'Gutter.Parts'),
    'TSynObjectListItem': syn_sub('TSynObjectListItem', 'Gutter.Parts.Part[0]'),
    'TSynGutterPartBase': syn_sub('TSynGutterPartBase', 'Gutter.Parts.Part[0]'),
    'TSynGutterSeparator': syn_sub('TSynGutterSeparator', 'Gutter.SeparatorPart(0)'),
}
SYN_SKIP = set()
# a property of SynEdit whose test the compiler does not take (in a line at least): the message beside it
SYN_REFUSED = {
# SYNREFUSED
}


def build_syn(which):
    return build_model('hostsyn' if which == 'd' else 'hostsynl', which, SYN_MAKE, SYN_SKIP, SYN_REFUSED,
                       libs=MODEL_LIBS + ['SynEdit'], only='SynEdit')


def write_syn():
    write_to(build_syn('d'), HEAD_SYN, 'HS', 'hostsyn', 'sec_hostsyn.inc', hooks=('HS_Comp', 'HS_Exec', 'HS_Free'),
             only='{$IFDEF MEGA_SYND}')
    write_to(build_syn('fpc'), HEAD_SYNL, 'HT', 'hostsynl', 'sec_hostsynl.inc', hooks=('HS_Comp', 'HS_Exec', 'HS_Free'),
             only='{$IFDEF MEGA_SYNL}')


# ---------- the late libraries: the hand-written uPSI_ plugins before, generated now ----------

sys.path.insert(0, os.path.join(ROOT, 'Generator'))
import legacy  # noqa: E402  what the hand-written plugins' compile sides declared (Generator/legacy.py)

# the libraries (Generator/emitted) and their plugins of old, in the order a compile side registers them
PLUG_LIBS = ['IniFiles', 'Registry', 'Mask', 'Dialogs']
PLUG_FILES = ['uPSI_IniFiles.pas', 'uPSI_Registry.pas', 'uPSI_Mask.pas', 'uPSI_Dialogs.pas']
# a plugin the suite registers, and a library's classes it tests, only where a define is (the registry is Windows':
# Free Pascal's of Linux is an XML file in the user's folder)
PLUG_GUARD = {'Registry': 'MSWINDOWS'}

HEAD_PLUG = """{ GENERATED by TestCases/tools/gen_hostvcl.py, do not edit.  The late libraries, hand-written uPSI_ plugins before and
  generated now (%s): every property of the model's classes read and written and the methods the
  tables name, against the same statements compiled by the running compiler: Delphi's here, Free Pascal's in
  sec_hostplugl.inc; in sec_hostplugo.inc what the plugins' compile sides of old declared, compiled with them and loaded
  by the generated run time side, as bytecode of those plugins is. A test's files are in the section's own temporary
  folder, which it deletes. }

var
  HK_RT: TPSRuntimeClassImporter = nil;
  HK_Dir: string = '';

{ a file in the section's own temporary folder }
function HKTemp(const Name: string): string;
{$IFNDEF FPC}
var
  Buf: array[0..511] of Char;
{$ENDIF}
begin
  if HK_Dir = '' then
  begin
    {$IFDEF FPC}
    HK_Dir := IncludeTrailingPathDelimiter(GetTempDir(False)) + 'PascalScriptTests' + IntToStr(GetProcessID) + PathDelim;
    {$ELSE}
    GetTempPath(512, Buf);
    HK_Dir := string(Buf) + 'PascalScriptTests' + IntToStr(GetCurrentProcessId) + '\\';
    {$ENDIF}
    ForceDirectories(HK_Dir);
  end;
  Result := HK_Dir + Name;
end;

procedure HKDel(const Name: string);
begin
  SysUtils.DeleteFile(HKTemp(Name));
end;

{ the folder gone, and what a test left in it }
procedure HKTempGone;
var
  R: TSearchRec;
begin
  if HK_Dir = '' then
    Exit;
  if FindFirst(HK_Dir + '*', faAnyFile, R) = 0 then
  begin
    repeat
      if (R.Attr and faDirectory) = 0 then
        SysUtils.DeleteFile(HK_Dir + R.Name);
    until FindNext(R) <> 0;
    SysUtils.FindClose(R);
  end;
  RemoveDir(HK_Dir);
  HK_Dir := '';
end;

{$IFDEF MSWINDOWS}
{ the section's own key under HKEY_CURRENT_USER\\Software\\PascalScriptTests; suites that run at once keep apart }
function HKRegKey: string;
begin
  Result := 'Software\\PascalScriptTests\\Plug' + IntToStr({$IFDEF FPC}GetProcessID{$ELSE}GetCurrentProcessId{$ENDIF});
end;

{ a key and its subkeys gone: Free Pascal's DeleteKey leaves a key that has a subkey (a TRegIniFile's section) }
procedure HKRegDel(R: TRegistry; const Key: string);
var
  L: TStringList;
  i: Integer;
begin
  if R.OpenKey(Key, False) then
  begin
    L := TStringList.Create;
    try
      R.GetKeyNames(L);
      R.CloseKey;
      for i := 0 to L.Count - 1 do
        HKRegDel(R, Key + '\\' + L[i]);
    finally
      L.Free;
    end;
  end;
  R.DeleteKey(Key);
end;

{ the section's key gone, whatever a test left, and PascalScriptTests too where nothing else is in it (RegDeleteKey
  leaves a key that has a subkey) }
procedure HKRegGone;
var
  R: TRegistry;
begin
  R := TRegistry.Create;
  try
    R.RootKey := HKEY_CURRENT_USER;
    HKRegDel(R, HKRegKey);
  finally
    R.Free;
  end;
  RegDeleteKey(HKEY_CURRENT_USER, 'Software\\PascalScriptTests');
end;

function HKHKCU: HKEY;
begin
  Result := HKEY_CURRENT_USER;
end;
{$ENDIF}

procedure HK_Base(Sender: TPSPascalCompiler);
begin
  SIRegister_Std(Sender);
  SIRegister_Classes(Sender, True);
  RegisterDateTimeLibrary_C(Sender);
  { the VCL, the LCL on Free Pascal: Mask's TCustomMaskEdit is StdCtrls' TCustomEdit }
  SIRegister_Graphics(Sender, True);
  SIRegister_Controls(Sender);
  SIRegister_Forms(Sender);
  SIRegister_StdCtrls(Sender);
  SIRegister_Menus(Sender);
  { the LCL's TColorButton of Dialogs is Buttons' TCustomSpeedButton }
  SIRegister_Buttons(Sender);
  Sender.AddDelphiFunction('function HKTemp(const Name: string): string');
  Sender.AddDelphiFunction('procedure HKDel(const Name: string)');
end;

{ the helpers that name the libraries' types }
procedure HK_Helpers(Sender: TPSPascalCompiler);
begin
  {$IFDEF MSWINDOWS}
  Sender.AddDelphiFunction('function HKRegKey: string');
  Sender.AddDelphiFunction('procedure HKRegGone');
  Sender.AddDelphiFunction('function HKHKCU: HKEY');
  {$ENDIF}
end;

{ the plugins' entry points (uPSI_), which register the generated libraries }
procedure HK_Comp(Sender: TPSPascalCompiler);
begin
  HK_Base(Sender);
%s
  HK_Helpers(Sender);
end;

procedure HK_Exec(Exec: TPSExec);
begin
  if HK_RT = nil then
  begin
    HK_RT := TPSRuntimeClassImporter.Create;
    RIRegister_Std(HK_RT);
    RIRegister_Classes(HK_RT, True);
    RIRegister_Graphics(HK_RT, True);
    RIRegister_Controls(HK_RT);
    RIRegister_Forms(HK_RT);
    RIRegister_StdCtrls(HK_RT);
    RIRegister_Menus(HK_RT);
    RIRegister_Buttons(HK_RT);
%s
  end;
  RegisterClassLibraryRuntime(Exec, HK_RT);
  RegisterDateTimeLibrary_R(Exec);
  RIRegister_Classes_Routines(Exec);
%s
  Exec.RegisterDelphiFunction(@HKTemp, 'HKTEMP', cdRegister);
  Exec.RegisterDelphiFunction(@HKDel, 'HKDEL', cdRegister);
  {$IFDEF MSWINDOWS}
  Exec.RegisterDelphiFunction(@HKRegKey, 'HKREGKEY', cdRegister);
  Exec.RegisterDelphiFunction(@HKRegGone, 'HKREGGONE', cdRegister);
  Exec.RegisterDelphiFunction(@HKHKCU, 'HKHKCU', cdRegister);
  {$ENDIF}
end;

procedure HK_Free;
begin
  FreeAndNil(HK_RT);
  HKTempGone;
end;

{$IFNDEF FPC}
{ the plugins' compile sides at their last hand-written commit (%s), renamed HKO_: what declared the members of
  the bytecode of their time }
%s

procedure HKO_Comp(Sender: TPSPascalCompiler);
begin
  HK_Base(Sender);
  { uPSI_Dialogs names TFileName, uPSC_SysUtils declares it }
  Sender.AddTypeS('TFileName', 'string');
%s
  HK_Helpers(Sender);
end;
{$ENDIF}

"""
HEAD_PLUGL = """{ GENERATED by TestCases/tools/gen_hostvcl.py, do not edit.  The late libraries on Free Pascal: the hooks are
  sec_hostplug.inc's. }

"""
HEAD_PLUGO = """{ GENERATED by TestCases/tools/gen_hostvcl.py, do not edit.  What the hand-written plugins' compile sides declared:
  each member of each class, compiled with them (HKO_Comp) and loaded by the generated run time side (HK_Exec), as
  bytecode of their time is: the run time knows each member by the class and the name that compile side gave it. }

"""


def old_compile_side(fn):
    """the compile side of hand-written plugin fn at its last commit, its procedures renamed HKO_"""
    text = legacy.source(fn).replace('\r\n', '\n')
    a = text.index('(* === compile-time registration functions === *)')
    b = text.index('(* === run-time registration functions === *)')
    return re.sub(r'\b(SIRegister_|AddRootKey\b)', r'HKO_\1', text[a:b].strip())


def plug_lines(fmt, ind, which=None):
    """a line of each plugin (fmt of its entry), under the guard of its define"""
    out = []
    for f in PLUG_FILES:
        e = os.path.splitext(f)[0][len('uPSI_'):]
        if which is not None and e not in which:
            continue
        line = ind + fmt % e
        out.append('%s{$IFDEF %s}\n%s\n%s{$ENDIF}' % (ind, PLUG_GUARD[e], line, ind) if e in PLUG_GUARD else line)
    return '\n'.join(out)


def plug_head():
    return HEAD_PLUG % (', '.join(PLUG_LIBS), plug_lines('SIRegister_%s(Sender);', '  '),
                        plug_lines('RIRegister_%s(HK_RT);', '    '),
                        plug_lines('RIRegister_%s_Routines(Exec);', '  ', PLUG_ROUTINES),
                        legacy.PLUGIN_BASE, '\n\n'.join(old_compile_side(f) for f in PLUG_FILES),
                        plug_lines('HKO_SIRegister_%s(Sender);', '  '))


# the libraries with routines, which RIRegister_<x>_Routines registers
PLUG_ROUTINES = {'Mask', 'Dialogs'}


def hp(text):
    """a test of hostini or hostreg on the section's temporary folder and registry key"""
    for a, b in (('HVTemp', 'HKTemp'), ('HVDel', 'HKDel'), ('HVRegGone', 'HKRegGone'), ('HVRegKey', 'HKRegKey'),
                 ('HVHKCU', 'HKHKCU')):
        text = text.replace(a, b)
    return text


INI_FILE = "HKDel('a.ini'); o := %s.Create(HKTemp('a.ini'));"
PLUG_MAKE = {
    'TRegistry': ('TRegistry', 'HKRegGone; o := TRegistry.Create; o.RootKey := HKHKCU;', False, 'o.CloseKey; o.Free; HKRegGone;'),
    'TCustomMaskEdit': ctl('TMaskEdit'),
    'TCustomFileDialog': cmp_('TFileOpenDialog'),
    'TFileOpenDialog': cmp_('TFileOpenDialog'),
    'TTaskDialog': cmp_('TTaskDialog'),
    'TCustomFileOpenDialog': cmp_('TFileOpenDialog'),
    'TCustomFileSaveDialog': cmp_('TFileSaveDialog'),
    'TCustomTaskDialog': cmp_('TTaskDialog'),
    'TFileDialog': cmp_('TOpenDialog'),
    'TCustomPrinterSetupDialog': cmp_('TCustomPrinterSetupDialog'),
    'TFileTypeItems': ('TFileTypeItems', 'd := TFileOpenDialog.Create(f); o := d.FileTypes;', True, '', 'd: TFileOpenDialog;'),
    'TFileTypeItem': ('TFileTypeItem', 'd := TFileOpenDialog.Create(f); o := d.FileTypes.Add;', True, '', 'd: TFileOpenDialog;'),
    'TFavoriteLinkItems': ('TFavoriteLinkItems', 'd := TFileOpenDialog.Create(f); o := d.FavoriteLinks;', True, '', 'd: TFileOpenDialog;'),
    'TFavoriteLinkItem': ('TFavoriteLinkItem', 'd := TFileOpenDialog.Create(f); o := d.FavoriteLinks.Add;', True, '', 'd: TFileOpenDialog;'),
    'TTaskDialogButtons': ('TTaskDialogButtons', 'd := TTaskDialog.Create(f); o := d.Buttons;', True, '', 'd: TTaskDialog;'),
    'TTaskDialogBaseButtonItem': ('TTaskDialogButtonItem', 'd := TTaskDialog.Create(f); o := TTaskDialogButtonItem(d.Buttons.Add);', True, '',
                                  'd: TTaskDialog;'),
    'TTaskDialogButtonItem': ('TTaskDialogButtonItem', 'd := TTaskDialog.Create(f); o := TTaskDialogButtonItem(d.Buttons.Add);', True, '',
                              'd: TTaskDialog;'),
    'TTaskDialogRadioButtonItem': ('TTaskDialogRadioButtonItem', 'd := TTaskDialog.Create(f); o := TTaskDialogRadioButtonItem(d.RadioButtons.Add);',
                                   True, '', 'd: TTaskDialog;'),
    'TTaskDialogProgressBar': ('TTaskDialogProgressBar', 'd := TTaskDialog.Create(f); o := d.ProgressBar;', True, '', 'd: TTaskDialog;'),
    'TFavoriteLinkItemsEnumerator': ('TFavoriteLinkItemsEnumerator', 'd := TFileOpenDialog.Create(f); d.FavoriteLinks.Add; '
                                     'o := d.FavoriteLinks.GetEnumerator; o.MoveNext;', True, 'o.Free;', 'd: TFileOpenDialog;'),
    'TTaskDialogButtonsEnumerator': ('TTaskDialogButtonsEnumerator', 'd := TTaskDialog.Create(f); d.Buttons.Add; '
                                     'o := d.Buttons.GetEnumerator; o.MoveNext;', True, 'o.Free;', 'd: TTaskDialog;'),
    'TMaskEdit': ctl('TMaskEdit'),
    'TRegIniFile': ('TRegIniFile', 'HKRegGone; o := TRegIniFile.Create(HKRegKey);', False, 'o.Free; HKRegGone;'),
    'TRegistryIniFile': ('TRegistryIniFile', 'HKRegGone; o := TRegistryIniFile.Create(HKRegKey);', False, 'o.Free; HKRegGone;'),
    'TCustomIniFile': ('TMemIniFile', INI_FILE % 'TMemIniFile', False, "o.Free; HKDel('a.ini');"),
    'TMemIniFile': ('TMemIniFile', INI_FILE % 'TMemIniFile', False, "o.Free; HKDel('a.ini');"),
    'TIniFile': ('TIniFile', INI_FILE % 'TIniFile', False, "o.Free; HKDel('a.ini');"),
    'TStringHash': ('TStringHash', 'o := TStringHash.Create(16);', False, 'o.Free;'),
    'THashedStringList': ('THashedStringList', 'o := THashedStringList.Create;', False, 'o.Free;'),
    'TIniFileKey': ('TIniFileKey', "o := TIniFileKey.Create('k', 'v');", False, 'o.Free;'),
    'TIniFileSection': ('TIniFileSection', "o := TIniFileSection.Create('s');", False, 'o.Free;'),
    'TIniFileKeyList': ('TIniFileKeyList', 'o := TIniFileKeyList.Create;', False, 'o.Free;'),
    'TIniFileSectionList': ('TIniFileSectionList', 'o := TIniFileSectionList.Create;', False, 'o.Free;'),
}
# the members the hand-written plugins did not have, and what Free Pascal's classes have beside Delphi's: (the spaces,
# d or fpc or both; class; title; statements, | the extra declarations; guard, a condition of the model)
PLUG_METHODS = [
    ('both', 'TMemIniFile', 'ReadInt64, WriteInt64', "o.WriteInt64('s', 'k', 5000000000); RB(o.ReadInt64('s', 'k', 0) = 5000000000); "
     "RI(o.ReadInt64('s', 'none', -1)); o.WriteInteger('s', 'i', 7); RI(o.ReadInt64('s', 'i', 0));", '?defined(FPC) or (CompilerVersion >= 34)'),
    ('d', 'TMemIniFile', 'ReadSections of a section', "o.WriteInteger('a\\b', 'k', 1); o.WriteInteger('a\\c', 'k', 1); o.WriteInteger('d', 'k', 1); "
     "L := TStringList.Create; o.ReadSections('a', L); RS(L.Text); o.ReadSections(L); RI(L.Count); L.Free;|L: TStringList;", '?CompilerVersion >= 20'),
    ('d', 'TMemIniFile', 'ReadSubSections', "o.WriteInteger('a\\b\\c', 'k', 1); o.WriteInteger('a\\d', 'k', 1); L := TStringList.Create; "
     "o.ReadSubSections('a', L); RS(L.Text); o.ReadSubSections('a', L, True); RS(L.Text); L.Free;|L: TStringList;", '?CompilerVersion >= 30'),
    ('d', 'TMemIniFile', 'Create of a stream', "m := TStringStream.Create('[s]' + #13#10 + 'k=v' + #13#10); x := TMemIniFile.Create(m); "
     "RS(x.ReadString('s', 'k', 'd')); x.WriteString('s', 'k', 'w'); RS(x.ReadString('s', 'k', 'd')); x.Free; m.Free;|m: TStringStream; x: TMemIniFile;",
     '?CompilerVersion >= 33'),
    ('d', 'TMemIniFile', 'Modified, UpdateFile', "RB(o.Modified); o.WriteInteger('s', 'k', 1); RB(o.Modified); o.UpdateFile; RB(o.Modified);",
     '?CompilerVersion >= 31'),
    ('fpc', 'TMemIniFile', 'SetBoolStringValues', "o.SetBoolStringValues(True, ['yes', 'on']); o.SetBoolStringValues(False, ['no']); "
     "o.WriteBool('s', 'k', True); RS(o.ReadString('s', 'k', '')); o.WriteString('s', 'j', 'on'); RB(o.ReadBool('s', 'j', False)); "
     "o.WriteString('s', 'n', 'no'); RB(o.ReadBool('s', 'n', True));", None),
    ('fpc', 'TMemIniFile', 'ReadSectionValues with options', "o.WriteString('s', 'a', 'x'); L := TStringList.Create; "
     "o.ReadSectionValues('s', L, [svoIncludeQuotes]); RS(L.Text); o.ReadSectionValues('s', L, []); RS(L.Text); L.Free;|L: TStringList;", None),
    ('fpc', 'TIniFile', 'Create of a stream, ReadSectionRaw, Stream', "m := TStringStream.Create('[s]' + #10 + 'a=1' + #10 + ';c' + #10); "
     "x := TIniFile.Create(m); L := TStringList.Create; x.ReadSectionRaw('s', L); RS(L.Text); RB(x.Stream = m); x.Free; L.Free; m.Free;"
     "|m: TStringStream; x: TIniFile; L: TStringList;", None),
    ('fpc', 'TIniFile', 'Create with options', "HKDel('c.ini'); x := TIniFile.Create(HKTemp('c.ini'), [ifoCaseSensitive]); "
     "RB(ifoCaseSensitive in x.Options); RB(x.CaseSensitive); x.Free; HKDel('c.ini');|x: TIniFile;", None),
    ('fpc', 'TIniFile', 'Create with line feeds escaped', "HKDel('c.ini'); x := TIniFile.Create(HKTemp('c.ini'), True); RB(x.EscapeLineFeeds); "
     "x.Free; HKDel('c.ini');|x: TIniFile;", None),
    ('fpc', 'TIniFile', 'CacheUpdates', "o.CacheUpdates := True; RB(o.CacheUpdates); o.WriteInteger('s', 'k', 1); o.CacheUpdates := False; RB(o.CacheUpdates); RI(o.ReadInteger('s', 'k', 0));", None),
    ('fpc', 'TIniFileSection', 'Empty', "RB(o.Empty); RS(o.Name); RI(o.KeyList.Count);", None),
    # Mask: a TMaskEdit on a form
    ('both', 'TMaskEdit', 'EditMask, Text, EditText, IsMasked', "RB(o.IsMasked); o.EditMask := '000;1;_'; RB(o.IsMasked); o.Text := '12'; "
     "RS(o.Text); RS(o.EditText); o.EditText := '345'; RS(o.Text); o.EditMask := ''; RB(o.IsMasked); RS(o.Text);", None),
    ('both', 'TMaskEdit', 'ValidateEdit of a full text', "o.EditMask := '00;1;_'; o.Text := '12'; o.ValidateEdit; RS(o.Text); "
     "o.EditMask := ''; o.Text := 'free'; o.ValidateEdit; RS(o.Text);", None),
    ('d', 'TMaskEdit', 'GetTextLen', "o.Text := 'abc'; RI(o.GetTextLen); o.EditMask := '000;1;_'; o.Text := '1'; RI(o.GetTextLen);", None),
    ('fpc', 'TMaskEdit', 'Clear', "o.EditMask := '000;1;_'; o.Text := '12'; o.Clear; RS(o.Text); RS(o.EditText);", None),
    ('fpc', 'TMaskEdit', 'SpaceChar', "o.EditMask := '000;1;_'; RC(o.SpaceChar); o.SpaceChar := '*'; RC(o.SpaceChar); RS(o.EditText);", None),
    # Dialogs: none shown (Execute is build.py's only, and libs_dialogs' under if False)
    ('d', 'TFileOpenDialog', 'FileTypes, FavoriteLinks', "x := o.FileTypes.Add; x.DisplayName := 'Text'; x.FileMask := '*.txt'; "
     "RI(o.FileTypes.Count); RS(o.FileTypes.Items[0].FileMask); y := o.FavoriteLinks.Add; y.Location := 'c:\\'; RI(o.FavoriteLinks.Count); "
     "RS(o.FavoriteLinks.Items[0].Location);|x: TFileTypeItem; y: TFavoriteLinkItem;", '?CompilerVersion >= 20'),
    ('both', 'TTaskDialog', 'Buttons, RadioButtons, ProgressBar', "b := o.Buttons.Add; b.Caption := 'x'; RI(o.Buttons.Count); "
     "RS(o.Buttons.Items[0].Caption); b := o.RadioButtons.Add; b.Caption := 'y'; RI(o.RadioButtons.Count); o.ProgressBar.Max := 10; "
     "o.ProgressBar.Position := 5; RI(o.ProgressBar.Position);|b: TTaskDialogBaseButtonItem;", '?defined(FPC) or (CompilerVersion >= 20)'),
    ('d', 'TFindDialog', 'CloseDialog of one not shown', "o.FindText := 'a'; o.CloseDialog; RS(o.FindText);", None),
    # the filters' bars as #124: a bar of the table ends the statements. A filter ends with a bar: the LCL's
    # ExtractAllFilterMasks reads on past the #0 of one ending with a mask (Lazarus 4.8, filedialog.inc:184), and
    # takes what the heap has there for more masks
    ('fpc', 'TOpenDialog', 'ExtractAllFilterMasks, FindMaskInFilter', "s := 'Text' + #124 + '*.txt' + #124 + 'All' + #124 + '*.*' + #124; "
     "RS(o.ExtractAllFilterMasks(s)); RS(o.ExtractAllFilterMasks(s, False)); "
     "RI(o.FindMaskInFilter('Text' + #124 + '*.txt;*.text' + #124 + 'Pas' + #124 + '*.pas', '*.pas'));|s: string;", None),
    # Registry, on the section's key (Windows: PLUG_GUARD)
    ('d', 'TRegistry', 'GetDataAsString', REG_OPEN + "o.WriteString('v', 'abc'); RS(o.GetDataAsString('v')); RS(o.GetDataAsString('v', True)); "
     "o.WriteInteger('i', 5); RS(o.GetDataAsString('i')); RS(o.GetDataAsString('i', True));", '?CompilerVersion >= 20'),
    ('both', 'TRegistry', 'ReadInt64, WriteInt64', REG_OPEN + "o.WriteInt64('v', 5000000000); RB(o.ReadInt64('v') = 5000000000); "
     "RI(Ord(o.GetDataType('v'))); RI(o.GetDataSize('v'));", '?defined(FPC) or (CompilerVersion >= 36)'),
    ('d', 'TRegistry', 'ReadUInt64, WriteUInt64, ReadNone, WriteNone', REG_OPEN + "o.WriteUInt64('u', 7); RU(o.ReadUInt64('u')); "
     "o.WriteNone('n'); RB(o.ReadNone('n')); RB(o.ValueExists('n')); RI(o.GetDataSize('n'));", '?CompilerVersion >= 37'),
    ('d', 'TRegistry', 'LastError, LastErrorMsg', "RB(o.OpenKey(HKRegKey + '\\none', False)); RB(o.LastError <> 0); RB(o.LastErrorMsg <> ''); "
     "RS(o.RootKeyName);", '?CompilerVersion >= 30'),
    ('d', 'TRegistry', 'ReadBinaryData, WriteBinaryData of a string', REG_OPEN + "s := 'abcd'; o.WriteBinaryData('v', {{s~s[1]}}, 4); "
     "RI(o.GetDataSize('v')); t := 'xxxx'; RI(o.ReadBinaryData('v', {{t~t[1]}}, 4)); RS(t);|s, t: AnsiString;", None),
    ('fpc', 'TRegistry', 'WriteStringList, ReadStringList', REG_OPEN + "L := TStringList.Create; L.Add('a'); L.Add('b'); "
     "o.WriteStringList('m', L); L.Clear; o.ReadStringList('m', L); RS(L.Text); RI(Ord(o.GetDataType('m'))); L.Free;|L: TStringList;", None),
    ('both', 'TRegIniFile', 'ReadInteger, WriteInteger', "o.WriteInteger('s', 'i', -3); RI(o.ReadInteger('s', 'i', 9)); "
     "RI(o.ReadInteger('s', 'none', 9));", None),
    ('fpc', 'TRegIniFile', 'the dates and floats', "o.WriteFloat('s', 'f', 2.5); RF(o.ReadFloat('s', 'f', 1)); o.WriteDate('s', 'd', 36526); "
     "RF(o.ReadDate('s', 'd', 0)); o.WriteTime('s', 't', 0.5); RF(o.ReadTime('s', 't', 0)); o.WriteDateTime('s', 'x', 36526.5); "
     "RF(o.ReadDateTime('s', 'x', 0));", None),
    ('both', 'TRegistryIniFile', 'the strings and numbers of TCustomIniFile', "o.WriteString('s', 'k', 'v'); RS(o.ReadString('s', 'k', 'd')); "
     "o.WriteFloat('s', 'f', 2.5); RF(o.ReadFloat('s', 'f', 1)); o.DeleteKey('s', 'f'); "
     "L := TStringList.Create; o.ReadSection('s', L); RS(L.Text); o.ReadSections(L); RS(L.Text); L.Free;|L: TStringList;", None),
    # Free Pascal's ValueExists of a TRegistryIniFile leaves its result undefined where it opens no section
    ('d', 'TRegistryIniFile', 'ValueExists', "o.WriteFloat('s', 'f', 2.5); RB(o.ValueExists('s', 'f')); o.DeleteKey('s', 'f'); "
     "RB(o.ValueExists('s', 'f')); RB(o.ValueExists('none', 'f'));", None),
]


# a class the tests do not make: the LCL's dialog form of Dialogs, a form of its own
PLUG_SKIP = {'TCustomCopyToClipboardDialog'}
# the classes of each late library that a test names (PLUG_GUARD)
PLUG_CLASSES = {'Registry': {'TRegistry', 'TRegIniFile', 'TRegistryIniFile'}}
# what the script's compiler takes otherwise than the running one: section -> {test: the reason}
PLUG_KNOWN = {'hostplug': {}, 'hostplugl': {}}


def plug_methods(g, which):
    for w, cls, title, body, guard in PLUG_METHODS:
        if w not in (which, 'both'):
            continue
        con, setup, form, teardown, extra = (lambda m: (m[0], m[1], m[2], m[3] if len(m) > 3 else '', m[4] if len(m) > 4 else ''))(PLUG_MAKE.get(cls) or MAKE[cls])
        st, x = (hp(body).rsplit('|', 1) + [''])[:2]
        lg = next((PLUG_GUARD[lib] for lib, names in PLUG_CLASSES.items() if cls in names and lib in PLUG_GUARD), None)
        guards = ([lg] if lg else []) + ([guard] if guard else [])
        g.both(f'{cls}.{title}()', f'o: {cls}; {extra} {x}'.strip(), f'o: {con}; {extra} {x}'.strip(), setup, st,
               teardown, form, guard=guards or None,
               known=PLUG_KNOWN.get('hostplug' if which == 'd' else 'hostplugl', {}).get(f'{cls}.{title}()'))


def plug_fpc_ini(g):
    """hostini's tests on Free Pascal, where sec_hostvcl does not run"""
    for cls in ('TIniFile', 'TMemIniFile', 'TCustomIniFile'):
        con = 'TMemIniFile' if cls == 'TCustomIniFile' else cls
        setup = f"HKDel('a.ini'); o := {con}.Create(HKTemp('a.ini'));"
        for title, body in INI_SHARED:
            st, x = (hp(body).rsplit('|', 1) + [''])[:2]
            g.both(f'{cls}: {title}', f'o: {cls}; {x}', f'o: {con}; {x}', setup, st, "o.Free; HKDel('a.ini');", False,
                   known=PLUG_KNOWN['hostplugl'].get(f'{cls}: {title}'))
    setup = "HKDel('a.ini'); HKDel('b.ini'); o := TMemIniFile.Create(HKTemp('a.ini'));"
    for title, body in INI_MEM:
        st, x = (hp(body).rsplit('|', 1) + [''])[:2]
        g.both(f'TMemIniFile: {title}', f'o: TMemIniFile; {x}', f'o: TMemIniFile; {x}', setup, st, "o.Free; HKDel('a.ini'); HKDel('b.ini');", False)
    for title, ds, dd, setup, st, down in OTHER_INI:
        g.both(title, ds, dd, setup, st, down, False)
    # hostreg's, on the section's key: the registry is Windows'
    for title, body in REG:
        st, x = (hp(body).rsplit('|', 1) + [''])[:2]
        g.both(f'TRegistry: {title}', f'o: TRegistry; {x}', f'o: TRegistry; {x}', hp(REG_SETUP), st, hp(REG_DOWN), False,
               guard='MSWINDOWS', known=PLUG_KNOWN['hostplugl'].get(f'TRegistry: {title}'))
    for title, ds, dd, setup, st, down in REG_OTHER:
        st, x = (hp(st).rsplit('|', 1) + [''])[:2]
        g.both(title, f'{ds} {x}', f'{dd} {x}', hp(setup), st, hp(down), False, guard='MSWINDOWS')


# the routines of the LCL's MaskEdit, against Free Pascal (Delphi's are libs_mask's, against Delphi)
PLUG_ROUTINE_TESTS = [
    ('fpc', 'MaskEdit: FormatMaskText', "RS(FormatMaskText('!99/99/00;1;_', '123456')); RS(FormatMaskText('000;0;_', '12')); "
     "RS(FormatMaskText('>LL;1;_', 'ab')); RS(FormatMaskText('[abc]0;1;_', 'b1', True));", 'i: Integer;'),
    ('fpc', 'MaskEdit: SplitEditMask', "SplitEditMask('!99/99/00;1;_', m, b, c); RS(m); RB(b); RC(c); SplitEditMask('000;0;*', m, b, c); RS(m); RB(b); RC(c); "
     "SplitEditMask('000', m, b, c); RS(m); RB(b); RC(c);", 'm: string; b: Boolean; c: Char;'),
    ('fpc', 'MaskEdit: the constants', "RC(DefaultBlank); RC(MaskFieldSeparator); RC(MaskNoSave); RC(cMask_Number); RC(cMask_SetStart);", 'i: Integer;'),
    # the LCL's Dialogs: the routines that open no window (the others are build.py's only)
    ('fpc', 'Dialogs: CreateMessageDialog', "f2 := CreateMessageDialog('m', mtInformation, [mbOK, mbCancel]); RS(f2.Caption); RB(f2.ComponentCount > 0); "
     "RB(f2.Visible); f2.Free; f2 := CreateMessageDialog('c', 'm', mtError, [mbOK]); RS(f2.Caption); f2.Free;", 'f2: TForm;'),
    ('fpc', 'Dialogs: ExtractColorIndexAndColor', "L := TStringList.Create; L.Add('ColorA=FF00'); L.Add('ColorQ=12'); L.Add('Other=1'); "
     "RB(ExtractColorIndexAndColor(L, 0, i, c)); RI(i); RI(c); RB(ExtractColorIndexAndColor(L, 1, i, c)); RI(i); "
     "RB(ExtractColorIndexAndColor(L, 2, i, c)); L.Free;", 'L: TStringList; i: Integer; c: TColor;'),
    ('fpc', 'Dialogs: dbgs, GetDialogCaption', "RS(dbgs(ofReadOnly)); RS(dbgs([ofReadOnly, ofHideReadOnly])); RS(DbgS(tfAllowDialogCancellation)); "
     "RS(DbgS([tfAllowDialogCancellation])); RS(GetDialogCaption(1));", 'i: Integer;'),
    ('fpc', 'Dialogs: the constants', "RB(mbYesNoCancel = [mbYes, mbNo, mbCancel]); RB(mbOKCancel = [mbOK, mbCancel]); RB(mbYesNo = [mbYes, mbNo]); "
     "RB(mbAbortRetryIgnore = [mbAbort, mbRetry, mbIgnore]); RB(ofReadOnly in DefaultOpenDialogOptions); RI(PB_DEFMAX);", 'i: Integer;'),
]


def build_plug(which):
    g = build_model('hostplug' if which == 'd' else 'hostplugl', which, PLUG_MAKE, PLUG_SKIP, {}, libs=MODEL_LIBS + PLUG_LIBS,
                    only=PLUG_LIBS, lib_guard=PLUG_GUARD)
    plug_methods(g, which)
    for w, title, body, decl in PLUG_ROUTINE_TESTS:
        if w in (which, 'both'):
            g.both(title, decl, decl, '', body, '', False)
    if which == 'fpc':
        plug_fpc_ini(g)
    return g


# the members of the plugins of old a script cannot name: their type is none the old compile side declared
PLUG_OLD_SKIP = {('TPageSetupDialog', 'PageSetupDlgRec')}


def build_plug_old():
    """each class of the plugins of old: its members as their compile side declared them, called under if False: the
    bytecode loads where the run time side has each under the class and the name that compile side gave it; so the
    routines, by the names that compile side gave them"""
    g = Gen()
    g.tests.append(dict(kind='SECTION', name='hostplugo'))
    for fn in PLUG_FILES:
        rs = legacy.load(fn)
        if rs:
            vars_ = {}
            calls = []
            for name, imp, types in rs:
                args = ['[]' if t == 'arrayofconst' else vars_.setdefault(t, 'v%d' % (len(vars_) + 1)) for t in types]
                calls.append(name + ('(%s)' % ', '.join(args) if args else '') + ';')
            decl = ''.join(f' {v}: {t};' for t, v in vars_.items())
            src = f"var{decl}\nbegin\n  if False then\n  begin\n" + ''.join(f'    {x}\n' for x in calls) + \
                "  end;\n  RN('loaded');\nend."
            g.script_only(f'{os.path.splitext(fn)[0]}: the routines', src, 'loaded')
        rows = legacy.load_members(fn)
        for cls in [r[0] for r in rows if r[1] == 'K']:
            vars_, lines = {}, []

            def var(t):
                return vars_.setdefault(t.lower(), 'v%d' % (len(vars_) + 1))
            for c, kind, name, decl in rows:
                if c != cls or kind == 'K' or (c, name) in PLUG_OLD_SKIP:
                    continue
                if kind == 'P':
                    typ, acc = decl.split('|')
                    if 'r' in acc[3:]:
                        lines.append(f'{var(typ)} := o.{name};')
                    if 'w' in acc[3:]:
                        lines.append(f'o.{name} := {var(typ)};')
                    continue
                n, types = legacy.param_types(decl)
                if types is None:
                    continue
                call = name + ('(%s)' % ', '.join(var(t) for t in types) if types else '')
                lines.append(f'o := {cls}.{call};' if decl.lower().startswith('constructor') else f'o.{call};')
            decl = ''.join(f' {v}: {t};' for t, v in vars_.items())
            src = f"var o: {cls};{decl}\nbegin\n  if False then\n  begin\n" + ''.join(f'    {x}\n' for x in lines) + \
                "  end;\n  RN('loaded');\nend."
            g.script_only(f'{os.path.splitext(fn)[0]}: {cls}', src, 'loaded')
    return g


def write_plug():
    write_to(build_plug('d'), plug_head(), 'HK', 'hostplug', 'sec_hostplug.inc', hooks=('HK_Comp', 'HK_Exec', 'HK_Free'),
             only='{$IFNDEF FPC}')
    write_to(build_plug('fpc'), HEAD_PLUGL, 'HJ', 'hostplugl', 'sec_hostplugl.inc', hooks=('HK_Comp', 'HK_Exec', 'HK_Free'),
             only='{$IFDEF FPC}')
    write_to(build_plug_old(), HEAD_PLUGO, 'HI', 'hostplugo', 'sec_hostplugo.inc', hooks=('HKO_Comp', 'HK_Exec', 'HK_Free'),
             only='{$IFNDEF FPC}')


if __name__ == '__main__':
    write(build())
    write_db(build_db())
    write_lcl(build_lcl())
    write_lclr(build_lclr())
    write_syn()
    write_plug()
