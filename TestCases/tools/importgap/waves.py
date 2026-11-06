#!/usr/bin/env python3
"""waves.py - the staged plan as data, joined with the measured feasibility.

    python waves.py <feasibility.tsv> [detail [versions.tsv]]

The wave assignment and the 'how' column are JUDGEMENT (see Docs/ImportAnalyse.md
section 5); everything else comes from feasibility.tsv.  Prints Markdown tables
and a summary per wave: units, declarations, estimated generated lines
(declarations x 3.85, the median of generator output measured on compile-OK
units; the hand-written repo units run at about 4.9 lines per registered entry).
"""
import os
import sys
import csv

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inventory  # noqa: E402

LINES_PER_DECL = 3.85

# wave -> (define, [(unit, how, note)])
# how: gen = importer is a plausible tool (flat classes, records, consts)
#      wrap = needs a hand-written flat wrapper (records/class methods/generics/overloads)
#      hand = hand-written registration, importer unusable
WAVES = {
    1: ('PS_STDLIB_RTLEXT / _MODERN', [
        ('Types', 'hand', 'TPoint/TRect/TSize exist in uPSC_std; TArray<T> aliases and record methods need hand work'),
        ('Variants', 'gen', 'routines only (VarToStr, VarArrayCreate ...); Variant itself is built in'),
        ('Contnrs', 'gen', 'TObjectList/TComponentList/TClassList/TStack/TQueue; 9 declarations dropped by the importer'),
        ('Masks', 'gen', 'proven end to end'),
        ('MaskUtils', 'gen', '13 routines'),
        ('UITypes', 'gen', 'consts and enums only (mr*, mb*, TMsgDlgBtn ...)'),
        ('ConvUtils', 'gen', 'Convert(), conversion families'),
        ('StdConvs', 'gen', 'consts (cu*)'),
        ('WideStrUtils', 'gen', '42 routines, many pointer parameters'),
        ('Character', 'wrap', 'TCharacter class functions -> flat IsDigit/IsLetter/ToUpper ...'),
        ('TimeSpan', 'wrap', 'record with operators -> methods as functions'),
        ('Diagnostics', 'wrap', 'TStopwatch record (StartNew) -> flat wrapper class'),
        ('IOUtils', 'wrap', 'TPath/TFile/TDirectory are class-function holders -> flat PathCombine/FileReadAllText ...'),
        ('JSON', 'wrap', 'TJSONObject/TJSONArray/TJSONValue; generics and anonymous methods dropped, overload names by hand'),
        ('NetEncoding', 'wrap', 'TNetEncoding.Base64/URL are class properties -> Base64Encode/URLEncode ...'),
        ('Hash', 'wrap', 'THashMD5/SHA1/SHA2 records with class functions -> MD5String/SHA256File ...'),
        ('RegularExpressions', 'wrap', 'TRegEx record with class functions and overloads -> RegExMatch/RegExReplace + TMatch/TGroup'),
        ('Zip', 'gen', 'TZipFile (class, a few overloads)'),
        ('ZLib', 'gen', 'TZCompressionStream/TZDecompressionStream, ZCompress'),
    ]),
    2: ('PS_STDLIB_THREADS / _VCLEXT', [
        ('SyncObjs', 'wrap', 'TCriticalSection works from the importer; TEvent family crashed at run time (virtual/overload)'),
        ('ImgList', 'gen', 'TImageList (needed by Menus/ComCtrls properties)'),
        ('ActnList', 'gen', 'TAction/TActionList (TBasicAction closes a Menus property loss)'),
        ('ComCtrls', 'gen', '83 classes; the importer survives with 14 declarations dropped, 16 compile errors'),
        ('Grids', 'gen', 'TStringGrid/TDrawGrid; 5 declarations dropped'),
        ('CheckLst', 'gen', ''), ('Clipbrd', 'gen', 'TClipboard'), ('Printers', 'gen', 'TPrinter'),
        ('ExtDlgs', 'gen', 'picture dialogs'), ('Mask', 'gen', 'TMaskEdit (ThirdParty/uPSI_Mask.pas exists)'),
        ('Spin', 'gen', 'TSpinEdit'), ('Gauges', 'gen', ''), ('Tabs', 'gen', ''), ('TabNotBk', 'gen', ''),
        ('ValEdit', 'gen', ''), ('ColorGrd', 'gen', ''), ('Calendar', 'gen', ''), ('ToolWin', 'gen', ''),
        ('AppEvnts', 'gen', 'TApplicationEvents'), ('FileCtrl', 'gen', 'DirectoryExists, SelectDirectory ...'),
        ('ButtonGroup', 'gen', ''), ('CategoryButtons', 'gen', ''),
        ('jpeg', 'gen', 'TJPEGImage'), ('pngimage', 'gen', 'TPngImage'), ('GIFImg', 'gen', 'TGIFImage'),
        ('Themes', 'wrap', 'TStyleManager class functions'),
        ('WinXCtrls', 'gen', 'TToggleSwitch, TSearchBox ...'),
    ]),
    3: ('PS_STDLIB_WINAPI', [
        ('Messages', 'gen', 'WM_* consts, TMessage records'),
        ('ShellAPI', 'wrap', 'ShellExecute, SHFileOperation: curate, stdcall'),
        ('ShlObj', 'wrap', 'SHGetFolderPath, CSIDL_*: curate (277 COM classes stay out)'),
        ('TlHelp32', 'gen', 'process snapshot API'),
        ('PsAPI', 'gen', ''), ('WinSvc', 'gen', 'service control'), ('WinInet', 'gen', ''),
        ('WinSock', 'gen', ''), ('MMSystem', 'gen', 'PlaySound, timeGetTime ...'),
        ('CommDlg', 'gen', ''), ('Windows', 'wrap', 'curated subset (about 300 of 3064 routines, 7768 consts)'),
        ('ActiveX', 'wrap', 'CoInitialize, OleVariant helpers only'),
    ]),
    4: ('PS_STDLIB_DB2', [
        ('FMTBcd', 'wrap', 'TBcd record + 47 routines; closes the TBCD property losses of DB'),
        ('SqlTimSt', 'gen', 'TSQLTimeStamp'),
        ('DBCommon', 'gen', ''), ('DBCtrls', 'gen', 'TDBEdit, TDBGrid companions'), ('DBGrids', 'gen', 'TDBGrid'),
        ('DBClient', 'gen', 'TClientDataSet'), ('Provider', 'gen', 'TDataSetProvider'),
        ('ADODB', 'gen', 'TADOConnection/TADOQuery/TADOTable: 276 members'),
        ('DBCGrids', 'gen', ''),
    ]),
    5: ('PS_STDLIB_NET (optional)', [
        ('ScktComp', 'gen', 'TClientSocket/TServerSocket'),
        ('Net.URLClient', 'hand', 'interfaces + anonymous methods'),
        ('Net.HttpClient', 'hand', 'THTTPClient: interfaces + anonymous methods'),
    ]),
}

# units that are curated rather than imported whole: declarations actually planned
CURATED = {'Windows': 600, 'ShlObj': 300, 'ActiveX': 150, 'ShellAPI': 200, 'MMSystem': 300,
           'WinInet': 300, 'Themes': 60, 'JSON': 200, 'IOUtils': 150}

# deliberately out
EXCLUDE = [
    ('platform units', 'rtl/android, ios, osx, linux, posix: 200 units, Windows scripting only'),
    ('DirectX/Direct3D/DXGI/Vulkan/OpenGL/WIC/WinRT/Sensors/Bluetooth', 'GPU and device APIs: pointer/COM heavy, no script use case'),
    ('Generics.Collections / Generics.Defaults', 'generics cannot be expressed; offer fixed instances if needed'),
    ('Rtti / TypInfo / ObjAuto', 'RTTI objects and raw pointers; the engine has its own AddType(PTypeInfo)'),
    ('Threading / Messaging', 'TTask/TParallel need anonymous methods and generics'),
    ('*Consts, SysConst, RTLConsts, StrHlpr, VarHlpr', 'resource-string units; no API'),
    ('Odbc, Sqlite, Curl, Zlib raw API', 'C-style pointer APIs; use DLL import from the script'),
    ('Styles internals (StyleAPI, SysStyles, StyleBitmap)', '296 default parameters, VCL-internal'),
    ('OleDB, ADOInt, msxml, InternetExplorer, ShlObj interfaces', '70-277 COM interfaces each; use ComObj late binding'),
    ('Skia, Direct2D, JumpList, Taskbar, Gestures, Keyboard', 'platform/touch infrastructure'),
]


def main(path, detail=False, versions=None):
    vers = {}
    if versions:
        for r in csv.DictReader(open(versions, encoding='utf-8'), delimiter=chr(9)):
            vers[inventory.short_key(r['unit']).lower()] = r
    rows = {r['unit'].lower(): r for r in csv.DictReader(open(path, encoding='utf-8'), delimiter=chr(9))}
    known = set(rows)
    tot_u = tot_d = 0
    for w, (define, units) in WAVES.items():
        print('\n### Wave %d  (%s)\n' % (w, define))
        if detail:
            print('| unit | how | decls | Spanne (Quellen) | API-Änderungen (neu/entfallen) | missing importers (deps) | gen/anon/recm/cref/defp/ovl |')
            print('|---|---|---|---|---|---|---|')
        else:
            print('| unit | how | decls | classes | note |')
            print('|---|---|---|---|---|')
        wu = wd = 0
        for u, how, note in units:
            r = rows.get(u.lower())
            if not r:
                print('| %s | %s | ? | | UNIT NOT FOUND |' % (u, how))
                continue
            d = int(r['decls'])
            planned = CURATED.get(u, d)
            wu += 1
            wd += planned
            dec = ('%d (plan %d)' % (d, planned)) if planned != d else str(d)
            if detail:
                deps = [x for x in r['deps_missing'].split(',') if x in known and x != u.lower()]
                v = vers.get(inventory.short_key(r['full']).lower(), {})
                span = ('D%s-%s%s' % (v['first'], v['last'], '' if v['contiguous'] == 'Y' else ' (Lücke)')) if v else r['first']
                chg = ('+%s/-%s' % (v['introduced_after_first'], v['removed_before_last'])) if v else ''
                print('| %s | %s | %s | %s | %s | %s | %s/%s/%s/%s/%s/%s |' % (
                    u, how, dec, span, chg, ', '.join(deps),
                    r['gen'], r['anon'], r['recm'], r['cref'], r['defp'], r['ovl']))
            else:
                print('| %s | %s | %s | %s | %s |' % (u, how, dec, r['classes'], note))
        print('\nWave %d: %d units, %d declarations, ~%d generated lines' % (w, wu, wd, wd * LINES_PER_DECL))
        tot_u += wu
        tot_d += wd
    print('\nTOTAL: %d units, %d declarations, ~%d lines' % (tot_u, tot_d, tot_d * LINES_PER_DECL))
    uncovered = [u for _, us in WAVES.values() for u, _, _ in us if u.lower() not in rows]
    if uncovered:
        print('UNKNOWN:', uncovered)


if __name__ == '__main__':
    main(sys.argv[1], len(sys.argv) > 2 and sys.argv[2] == 'detail', sys.argv[3] if len(sys.argv) > 3 else None)
