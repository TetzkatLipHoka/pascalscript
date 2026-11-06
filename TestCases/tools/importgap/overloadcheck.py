#!/usr/bin/env python3
"""overloadcheck.py - "registered" is not "works": runtime registrations that
take the address of an OVERLOADED routine or method with @Name.

Delphi resolves `@Name` of an overload set to the first overload (measured by
the fork-workspace session for DateToStrS: Win32 empty string, Win64 settings
ignored).  The script counts, per runtime file of the repo, the entries whose
target is overloaded in the Delphi 12.3 unit.

    python overloadcheck.py <repo> <d12_scan.json>
"""
import os
import re
import sys
import json
import glob
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import depth  # noqa: E402

RE_FUNC = re.compile(r"RegisterDelphiFunction\(\s*@(\w+)\s*,\s*'(\w+)'", re.I)
RE_METH = re.compile(r"Register(?:Virtual|Constructor|Method|PropertyHelper)?(?:Method|Constructor)?\(\s*@(\w+)\.(\w+)\s*,\s*'(\w+)'", re.I)
FAMILY = {  # runtime file -> Delphi units whose routines it takes addresses from
    'uPSR_SysUtils': ['System.SysUtils', 'System.Types', 'System.Character'],
    'uPSR_dateutils': ['System.DateUtils', 'System.SysUtils'],
    'uPSR_Math': ['System.Math'],
    'uPSR_StrUtils': ['System.StrUtils', 'System.SysUtils'],
    'uPSR_classes': ['System.Classes'],
    'uPSR_graphics': ['Vcl.Graphics'], 'uPSR_controls': ['Vcl.Controls'], 'uPSR_forms': ['Vcl.Forms'],
    'uPSR_stdctrls': ['Vcl.StdCtrls'], 'uPSR_extctrls': ['Vcl.ExtCtrls'], 'uPSR_menus': ['Vcl.Menus'],
    'uPSR_DB': ['Data.DB'], 'uPSR_comobj': ['System.Win.ComObj'],
    'uPSI_Dialogs': ['Vcl.Dialogs'], 'uPSI_IniFiles': ['System.IniFiles'],
    'uPSI_Registry': ['System.Win.Registry'], 'uPSR_buttons': ['Vcl.Buttons'],
}


def main(repo, scanp):
    scan = json.load(open(scanp, encoding='utf-8'))
    tot = Counter()
    rows = []
    examples = defaultdict(list)
    for base, units in FAMILY.items():
        path = os.path.join(repo, base + '.pas')
        if not os.path.exists(path):
            continue
        rt = Counter()
        cls_members = {}
        for u in units:
            e = scan.get(u)
            if not e:
                continue
            for r in e['scan']['routines']:
                rt[r['name'].lower()] += 1
            types = []
            depth.flatten_types(e['scan']['types'], types)
            for t in types:
                c = Counter(m['name'].lower() for m in t['members'] if m['k'] in depth.ROUTINE_KW)
                cls_members.setdefault(t['name'].lower(), Counter()).update(c)
        text = open(path, encoding='latin-1').read()
        # drop commented-out lines
        lines = [l for l in text.split('\n') if not l.strip().startswith('//')]
        n_f = n_f_ovl = n_f_alias = 0
        n_m = n_m_ovl = 0
        for l in lines:
            for m in RE_FUNC.finditer(l):
                n_f += 1
                nm = m.group(1).lower()
                if rt.get(nm, 0) > 1:
                    n_f_ovl += 1
                    if m.group(2).lower() != nm:
                        n_f_alias += 1
                    if len(examples[base]) < 4:
                        examples[base].append('%s -> %s (%d overloads)' % (m.group(1), m.group(2), rt[nm]))
            for m in RE_METH.finditer(l):
                n_m += 1
                if cls_members.get(m.group(1).lower(), Counter()).get(m.group(2).lower(), 0) > 1:
                    n_m_ovl += 1
        rows.append((base, n_f, n_f_ovl, n_f_alias, n_m, n_m_ovl))
        tot['f'] += n_f
        tot['f_ovl'] += n_f_ovl
        tot['m'] += n_m
        tot['m_ovl'] += n_m_ovl
    print('file | @routine entries | of those overloaded in D12 | with S/alias name | @Class.Method entries | overloaded')
    for r in rows:
        print('%-15s %4d %4d %4d %5d %4d' % r)
    print('TOTAL', dict(tot))
    for k, v in examples.items():
        print(k, v)


if __name__ == '__main__':
    main(*sys.argv[1:3])
