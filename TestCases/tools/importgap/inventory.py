#!/usr/bin/env python3
"""inventory.py - unit inventory for the import gap analysis.

Joins: TMS unit NAMES (file names only, never contents), Delphi 12.3 sources,
Delphi 7 sources, installed-compiler dcu presence, and what this repo ships.
Scans the Delphi 12.3 interface sections with passcan.

    python inventory.py <outdir>

Writes <outdir>/inventory.tsv, d12_scan.json and prints a summary.
"""
import os
import re
import sys
import json
import glob

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import passcan  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
TMS = r'<PascalScript copy>\__TMSScript imports'
THIRD = r'<PascalScript copy>\ThirdParty'
IMPORT_OLD = r'<PascalScript copy>\__Unit-Importing\Import'
D12 = r'C:\Delphi\12.3'
D7 = r'C:\Delphi\7'
TMS_ORDER = ['delphi7', 'delphi2007', 'delphi2009', 'delphi2010', 'delphi2011',
             'delphixe2', 'delphixe3', 'delphixe5', 'delphixe7']
# installed compilers: (label, root, dcu-search glob relative to root)
COMPILERS = [
    ('D7', r'C:\Delphi\7', r'lib\*.dcu'),
    ('D2009', r'C:\Delphi\2009', r'lib\*.dcu'),
    ('D10', r'C:\Delphi\10', r'lib\win32\release\*.dcu'),
    ('D10.1', r'C:\Delphi\10.1', r'lib\win32\release\*.dcu'),
    ('D10.2', r'C:\Delphi\10.2', r'lib\win32\release\*.dcu'),
    ('D10.3', r'C:\Delphi\10.3', r'lib\win32\release\*.dcu'),
    ('D10.4', r'C:\Delphi\10.4', r'lib\win32\release\*.dcu'),
    ('D11.3', r'C:\Delphi\11.3', r'lib\win32\release\*.dcu'),
    ('D12.3', r'C:\Delphi\12.3', r'lib\win32\release\*.dcu'),
    ('D13.2', r'C:\Delphi\13.2', r'lib\win32\release\*.dcu'),
]

# namespace prefixes (longest first) that older Delphi versions did not have
PREFIXES = ['System.Win.', 'Vcl.Imaging.', 'Vcl.Samples.', 'Vcl.Shell.',
            'Vcl.Touch.', 'Data.Win.', 'Datasnap.Win.', 'Winapi.', 'System.',
            'Vcl.', 'Data.', 'Datasnap.', 'Xml.', 'Soap.', 'Web.', 'REST.']

# repo file -> Delphi unit(s) it covers
OURS_MAP = {
    'uPSC_std': 'System', 'uPSC_classes': 'Classes', 'uPSC_SysUtils': 'SysUtils',
    'uPSC_dateutils': 'DateUtils', 'uPSC_Math': 'Math', 'uPSC_StrUtils': 'StrUtils',
    'uPSC_graphics': 'Graphics', 'uPSC_controls': 'Controls',
    'uPSC_forms': 'Forms', 'uPSC_stdctrls': 'StdCtrls', 'uPSC_extctrls': 'ExtCtrls',
    'uPSC_buttons': 'Buttons', 'uPSC_menus': 'Menus', 'uPSC_DB': 'DB',
    'uPSC_comobj': 'ComObj', 'uPSC_dll': None,
    'uPSI_Dialogs': 'Dialogs', 'uPSI_IniFiles': 'IniFiles',
    'uPSI_Registry': 'Registry', 'uPSI_SynEdit': 'SynEdit',
}


def short_key(full):
    for p in PREFIXES:
        if full.lower().startswith(p.lower()):
            return full[len(p):]
    return full


def category(full):
    f = full.lower()
    if re.search(r'android|\.ios|ios\.|\.mac\.|linux|posix|osx|macapi|corefoundation', f):
        return 'foreign-platform'
    if re.search(r'pkghelper|\.internal\.|startupcopy|sharemem|sysinit|\.tsukiko|^system$', f):
        return 'internal'
    if re.search(r'winapi\.(d3d|dx|direct|dxgi|webview|winrt|vulkan|opengl|wmf|wincodec|msink|penin|tpc|manip|'
                 r'sensor|location|bluetooth|functiondisc|structuredq|portable|edgeutils|ms?ctf|d2d)', f):
        return 'winapi-exotic'
    if f.startswith('winapi.') or f in ('winapi',):
        return 'winapi'
    if re.search(r'^(data\.(db|fmtbcd|sqltimst)|data\.win\.ado|data\.db)', f):
        return 'db-core'
    if re.search(r'^(data\.|datasnap\.)|vcl\.(dbctrls|dbgrids|dbcgrids|dbactns|dbclient|dbole|dblog|dbpw|vdb|recerror)', f):
        return 'db-other'
    if f.startswith('vcl.'):
        return 'vcl'
    if f.startswith('system.net.') or f.startswith('system.bluetooth') or f.startswith('system.beacon'):
        return 'rtl-net'
    if f.startswith('system.win.'):
        return 'rtl-win'
    if f.startswith('system.'):
        return 'rtl'
    return 'other'


def file_list_d12():
    """(path, fullname, group) of candidate D12.3 units."""
    out = []
    src = os.path.join(D12, 'source')
    roots = [
        ('rtl-common', os.path.join(src, 'rtl', 'common')),
        ('rtl-sys', os.path.join(src, 'rtl', 'sys')),
        ('rtl-win', os.path.join(src, 'rtl', 'win')),
        ('rtl-net', os.path.join(src, 'rtl', 'net')),
        ('vcl', os.path.join(src, 'vcl')),
        ('data', os.path.join(src, 'data')),
        ('data-ado', os.path.join(src, 'data', 'ado')),
        ('data-dsnap', os.path.join(src, 'data', 'dsnap')),
        ('data-vclctrls', os.path.join(src, 'data', 'vclctrls')),
    ]
    for g, d in roots:
        for p in sorted(glob.glob(os.path.join(d, '*.pas'))):
            out.append((p, os.path.splitext(os.path.basename(p))[0], g))
    return out


def file_list_d7():
    out = []
    src = os.path.join(D7, 'source')
    for sub in ('RTL\\Common', 'RTL\\Sys', 'RTL\\Win', 'VCL', 'Internet', 'Soap', 'XML',
                'WebSnap', 'CLX', 'RTL\\Corba45'):
        for p in sorted(glob.glob(os.path.join(src, sub, '*.pas'))):
            out.append((p, os.path.splitext(os.path.basename(p))[0], sub))
    return out


def dcu_sets():
    res = {}
    for label, root, pat in COMPILERS:
        names = set()
        for p in glob.glob(os.path.join(root, pat)):
            names.add(os.path.splitext(os.path.basename(p))[0])
        res[label] = {short_key(n).lower() for n in names}
    return res


def tms_names():
    res = {}
    for v in TMS_ORDER:
        d = os.path.join(TMS, v)
        names = set()
        for fn in os.listdir(d):
            if not fn.lower().endswith('.pas'):
                continue
            n = fn[:-4]
            if n.lower().startswith('ap_'):
                n = n[3:]
            names.add(n)
        res[v] = names
    return res


def ours():
    res = {}
    for p in glob.glob(os.path.join(REPO, 'uPS[CRI]_*.pas')):
        b = os.path.splitext(os.path.basename(p))[0]
        res.setdefault(b[5:].lower(), []).append(b)
    return res


def main(outdir):
    os.makedirs(outdir, exist_ok=True)
    tms = tms_names()
    tms_union = {}
    for v, names in tms.items():
        for n in names:
            tms_union.setdefault(n.lower(), {'name': n, 'v': []})['v'].append(v)

    d12 = file_list_d12()
    d12_scan = {}
    rows = {}
    for p, full, g in d12:
        k = short_key(full).lower()
        u = passcan.scan_file(p)
        s = passcan.summarize(u)
        d12_scan[full] = {'path': p, 'group': g, 'summary': s, 'scan': u}
        r = rows.setdefault(k, {'key': short_key(full), 'd12': [], 'group': g})
        r['d12'].append(full)
        r['cat'] = category(full)
        r['sum'] = s
    d7 = file_list_d7()
    d7set = {}
    for p, n, g in d7:
        d7set.setdefault(n.lower(), []).append((n, g, p))
        rows.setdefault(n.lower(), {'key': n, 'd12': [], 'group': ''})
    for k, e in tms_union.items():
        rows.setdefault(k, {'key': e['name'], 'd12': [], 'group': ''})
    dcus = dcu_sets()

    # what we ship
    mine = ours()
    mine_by_unit = {}
    for f, unit in OURS_MAP.items():
        if unit:
            mine_by_unit[unit.lower()] = f
    for p in glob.glob(os.path.join(THIRD, 'uPSI_*.pas')):
        n = os.path.basename(p)[5:-4]
        mine_by_unit.setdefault(n.lower(), 'ThirdParty/' + os.path.basename(p))
    for p in glob.glob(os.path.join(IMPORT_OLD, 'IFSI_*.pas')):
        n = os.path.basename(p)[5:-4]
        mine_by_unit.setdefault(n.lower(), 'old IFPS3 ' + os.path.basename(p))

    head = ['unit', 'cat', 'd12_full', 'tms_versions', 'ours'] + \
           [c[0] for c in COMPILERS] + ['d7_src', 'lines', 'types', 'classes', 'routines',
                                         'consts', 'members_pub', 'generic', 'anon', 'recmeth',
                                         'classref', 'aoc', 'defparam', 'overload', 'ptrparam']
    lines = ['\t'.join(head)]
    for k in sorted(rows):
        r = rows[k]
        s = r.get('sum')
        row = [
            r['key'], r.get('cat', category(r['key'])) if r['d12'] else '(not in D12 source)',
            ','.join(r['d12']), ','.join(tms_union.get(k, {}).get('v', [])),
            mine_by_unit.get(k, ''),
        ]
        for label, _, _ in COMPILERS:
            row.append('Y' if k in dcus[label] else '')
        row.append('Y' if k in d7set else '')
        if s:
            row += [s['lines'], s['types'], s['kinds'].get('class', 0) + s['kinds'].get('interface', 0),
                    s['routines'], s['consts'], s['members_pub'],
                    s['generic_types'] + s['generic_routines'],
                    s['anonmethod_types'] + s['anon_params'],
                    s['record_methods'], s['classref'], s['aoc'], s['default_params'],
                    s['overload_routines'] + s['overload_methods'], s['ptr_params']]
        else:
            row += [''] * 14
        lines.append('\t'.join(str(x) for x in row))
    with open(os.path.join(outdir, 'inventory.tsv'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')
    with open(os.path.join(outdir, 'd12_scan.json'), 'w', encoding='utf-8') as f:
        json.dump(d12_scan, f)
    # summary numbers
    print('TMS names per folder:', {v: len(n) for v, n in tms.items()})
    print('TMS union:', len(tms_union))
    print('D12 candidate units scanned:', len(d12))
    cats = {}
    for r in rows.values():
        if r['d12']:
            cats[r.get('cat')] = cats.get(r.get('cat'), 0) + 1
    print('D12 categories:', cats)
    print('D7 source units:', len(d7set), '| per dir:',
          {g: sum(1 for x in d7 if x[2] == g) for g in sorted({x[2] for x in d7})})
    print('rows (union):', len(rows))
    print('dcu counts:', {k: len(v) for k, v in dcus.items()})


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'out')
